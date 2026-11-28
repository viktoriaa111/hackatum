"""Prepare dated Synthea records for local case review."""

import csv
from collections import defaultdict
from datetime import datetime, time, timezone


EXTRA_SOURCE_TABLES = ("medications", "careplans", "devices", "supplies", "allergies", "providers")

# Systems are fixed by the Synthea CSV schema when the table has no system column.
EVENT_TABLES = (
    ("conditions", "conditions", "start", "SNOMED-CT"),
    ("medications", "medications", "start", "RxNorm"),
    ("procedures", "procedures", "start", "SNOMED-CT"),
    ("careplans", "care_plans", "start", "SNOMED-CT"),
    ("devices", "devices", "start", "SNOMED-CT"),
    ("supplies", "supplies", "date", "SNOMED-CT"),
    ("allergies", "allergies", "start", None),
    ("immunizations", "immunizations", "date", "CVX"),
)


def read_rows(csv_dir, table):
    path = csv_dir / f"{table}.csv"
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames:
            raise ValueError(f"{path.name} is missing a CSV header")
        reader.fieldnames = [name.strip().casefold() for name in reader.fieldnames]
        return list(reader)


def parse_csv_time(value):
    timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return timestamp.astimezone(timezone.utc) if timestamp.tzinfo else timestamp.replace(tzinfo=timezone.utc)


def utc_string(timestamp):
    return timestamp.isoformat().replace("+00:00", "Z")


def _optional_rows(csv_dir, table):
    try:
        return read_rows(csv_dir, table)
    except FileNotFoundError:
        return []


def _on_or_before(value, cutoff):
    if not value:
        return None
    timestamp = parse_csv_time(value)
    if timestamp > cutoff:
        return None
    return value if len(value) == 10 else utc_string(timestamp)


def _demographics(row):
    full_name = " ".join(row.get(field, "").strip() for field in ("first", "middle", "last", "suffix") if row.get(field))
    marital_status = row.get("marital") or None
    return {
        "birth_date": row.get("birthdate") or None,
        "full_name": full_name or None,
        "race": row.get("race") or None,
        "ethnicity": row.get("ethnicity") or None,
        "marital_status": {"M": "married", "S": "single"}.get(marital_status, marital_status),
    }


def _coding(row, prefix=""):
    return {"code": row.get(f"{prefix}code") or None, "description": row.get(f"{prefix}description") or None}


def _reason(row):
    reason = _coding(row, "reason")
    return reason if any(reason.values()) else None


def _review_encounter(row, providers, cutoff):
    provider_id = row.get("provider")
    return {
        "id": row["id"],
        "start": _on_or_before(row["start"], cutoff),
        "stop": _on_or_before(row.get("stop"), cutoff),
        "type": row.get("encounterclass") or None,
        **_coding(row),
        "provider": providers.get(provider_id, {"id": provider_id}) if provider_id else None,
        "reason": _reason(row),
    }


def _reactions(row):
    reactions = []
    for suffix in ("1", "2"):
        reaction = {
            "code": row.get(f"reaction{suffix}") or None,
            "description": row.get(f"description{suffix}") or None,
            "severity": row.get(f"severity{suffix}") or None,
        }
        if any(reaction.values()):
            reactions.append(reaction)
    return reactions


def _review_event(row, table, field, event_date, system, cutoff):
    event = {
        "encounter_id": row["encounter"],
        "system": row.get("system") or system,
        **_coding(row),
        field: event_date,
    }
    if field == "start":
        event["stop"] = _on_or_before(row.get("stop"), cutoff)
    if table in ("medications", "procedures", "careplans"):
        event["reason"] = _reason(row)
    if table == "careplans":
        event["id"] = row.get("id") or None
    if table == "devices":
        event["udi"] = row.get("udi") or None
    if table == "supplies":
        event["quantity"] = float(row["quantity"]) if row.get("quantity") else None
    if table == "allergies":
        event.update(type=row.get("type") or None, category=row.get("category") or None, reactions=_reactions(row))
    return event


def build_patient_records(csv_dir, assessments):
    """Return full review records keyed by the original Synthea patient ID."""
    patients = {row["id"]: row for row in read_rows(csv_dir, "patients")}
    encounters_by_patient = defaultdict(dict)
    for encounter in read_rows(csv_dir, "encounters"):
        encounters_by_patient[encounter["patient"]][encounter["id"]] = encounter
    providers = {
        row["id"]: {
            "id": row["id"],
            "name": row.get("name") or None,
            "specialty": row.get("speciality") or row.get("specialty") or None,
        }
        for row in _optional_rows(csv_dir, "providers")
    }

    records = {}
    windows = {}
    for assessment in assessments:
        patient_id, index_id = assessment["id"], assessment["encounter_id"]
        encounters = encounters_by_patient[patient_id]
        index = encounters[index_id]
        cutoff = parse_csv_time(index.get("stop") or index["start"])
        visits = sorted(encounters.values(), key=lambda row: parse_csv_time(row["start"]))
        known_visits = [row for row in visits if parse_csv_time(row["start"]) <= cutoff]
        windows[patient_id] = (cutoff, index_id, bool(index.get("stop")), {row["id"] for row in known_visits})
        records[patient_id] = {
            "demographics": _demographics(patients[patient_id]),
            "index_encounter_id": index_id,
            "encounters": [_review_encounter(row, providers, cutoff) for row in known_visits],
            **{key: [] for _, key, _, _ in EVENT_TABLES},
        }

    for table, key, field, system in EVENT_TABLES:
        for row in _optional_rows(csv_dir, table):
            patient_id, encounter_id = row.get("patient"), row.get("encounter")
            if patient_id not in windows:
                continue
            cutoff, index_id, has_visit_end, known_encounters = windows[patient_id]
            if encounter_id not in known_encounters:
                continue
            # Keep same-visit events on that date when the CSV has no visit end.
            if encounter_id == index_id and not has_visit_end:
                cutoff = datetime.combine(cutoff.date(), time.max, timezone.utc)
            value = row.get(field) or (row.get("date") if table == "procedures" else None)
            event_date = _on_or_before(value, cutoff)
            if event_date:
                records[patient_id][key].append(_review_event(row, table, field, event_date, system, cutoff))
        for record in records.values():
            record[key].sort(key=lambda event: parse_csv_time(event[field]))
    return records
