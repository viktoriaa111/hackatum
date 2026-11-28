"""Build a small, provenance-bearing patient history from dated Synthea records."""

from collections import defaultdict
import re
from datetime import date, datetime, timezone


def _before_visit(value, visit_start):
    """Date-only records on the visit date cannot safely be ordered before it."""
    if len(value) == 10:
        return date.fromisoformat(value) < date.fromisoformat(visit_start[:10])

    def dated(value):
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return timestamp if timestamp.tzinfo else timestamp.replace(tzinfo=timezone.utc)

    return dated(value) < dated(visit_start)


def patient_history(tables, patient_id, encounter_id, visit_start, target_codes, interview_codes):
    """Preserve prior conditions, tests and relevant background, excluding the hidden condition."""
    rows = []
    excluded_visits = {
        row["encounter"] for row in tables.get("conditions", ())
        if row["patient"] == patient_id and row["code"] in target_codes
    } | {encounter_id}
    prior_visits_by_code = defaultdict(dict)

    def add(topic, table, row, timestamp, detail, **extra):
        rows.append({
            "topic": topic,
            "date": timestamp[:10],
            "detail": detail,
            "source": {"table": table, "encounter_id": row.get("encounter") or row.get("id"), "code": row.get("code")},
            **extra,
        })

    for row in tables.get("conditions", ()):
        if (row["patient"] != patient_id or row["encounter"] in excluded_visits
                or not _before_visit(row["start"], visit_start)):
            continue
        resolved = row.get("stop") or ""
        if resolved and _before_visit(resolved, visit_start):
            add("past_illness", "conditions", row, row["start"], row["description"], resolved_on=resolved[:10])
        else:
            add("ongoing_condition", "conditions", row, row["start"], row["description"])
        if row["encounter"]:
            prior_visits_by_code[row["code"]][row["encounter"]] = row["start"][:10]

    for row in tables.get("encounters", ()):
        if (row["patient"] == patient_id and row["id"] not in excluded_visits
                and row.get("description")
                and _before_visit(row["start"], visit_start)):
            add("prior_visit", "encounters", row, row["start"], row["description"])

    for table, base_topic in (("allergies", "allergy"), ("medications", "medication"), ("procedures", "prior_exam"),
                         ("imaging_studies", "prior_exam"), ("observations", "prior_result")):
        for row in tables.get(table, ()):
            timestamp = row.get("date") or row.get("start")
            if (row["patient"] != patient_id or row["encounter"] in excluded_visits
                    or row.get("reasoncode") in target_codes or row.get("code") in interview_codes
                    or not timestamp or not _before_visit(timestamp, visit_start)):
                continue
            extra = {}
            topic = base_topic
            if table == "imaging_studies":
                modality = row.get("modality_description") or row.get("modality description")
                site = row.get("bodysite_description") or row.get("body site description")
                detail = " ".join(filter(None, (modality, site)))
            else:
                detail = row.get("description", "")
            if not detail:
                continue
            if table == "observations":
                category = row.get("category", "").lower()
                if category not in {"laboratory", "exam", "imaging", "vital-signs", "procedure"} or not row.get("value"):
                    continue
                if row.get("type", "").lower() != "numeric" and category not in {"exam", "imaging"}:
                    continue
                if category == "vital-signs":
                    topic = "prior_vital"
                extra["result"] = f'{row["value"]} {row.get("units", "")}'.strip()
            if table in {"allergies", "medications"}:
                stop = row.get("stop") or ""
                if table == "allergies":
                    reactions = [row.get(f"description{index}") for index in (1, 2) if row.get(f"reaction{index}")]
                    if any(reactions):
                        extra["reaction"] = ", ".join(reaction for reaction in reactions if reaction)
                if stop and _before_visit(stop, visit_start):
                    extra["resolved_on"] = stop[:10]
                extra["status"] = "ended" if stop and _before_visit(stop, visit_start) else "active_at_visit"
            add(topic, table, row, timestamp, detail, **extra)

    distinct = {}
    for row in sorted(rows, key=lambda row: row["date"], reverse=True):
        source = row["source"]
        distinct.setdefault((row["topic"], row["date"], row["detail"], source["encounter_id"]), row)
        if source["table"] == "conditions" and len(prior_visits_by_code[source["code"]]) > 1:
            visits = prior_visits_by_code[source["code"]]
            row["documented_visits"] = len(visits)
            row["prior_dates"] = sorted(set(visits.values()), reverse=True)[:5]
    return compact_history(distinct.values())


_LUNG_RELATED = re.compile(
    r"spirometr|bronch|lung|pulmon|peak flow|oxygen|respirat|chest|hemoglobin|blood pressure",
    re.IGNORECASE,
)
_ROUTINE_ADMIN = re.compile(r"screening|patient referral|social care needs|assessment of substance use", re.IGNORECASE)


def compact_history(rows):
    """Keep distinct, useful history items so routine screening doesn't bury medical history."""
    groups = defaultdict(list)
    for row in rows:
        topic, detail = row["topic"], row["detail"]
        if topic in {"past_illness", "ongoing_condition"} and detail.endswith("(finding)") and not _LUNG_RELATED.search(detail):
            continue
        if topic == "prior_exam" and _ROUTINE_ADMIN.search(detail):
            continue
        groups[topic].append(row)

    selected = []
    for topic, entries in groups.items():
        seen = set()
        retained = defaultdict(int)
        ranked = sorted(
            entries,
            key=lambda entry: (
                (entry.get("status") == "active_at_visit") if topic == "medication" else bool(_LUNG_RELATED.search(entry["detail"])),
                entry["date"],
            ),
            reverse=True,
        )
        for entry in ranked:
            detail = entry["detail"].casefold()
            dated_result = topic in {"prior_exam", "prior_result", "prior_vital", "prior_visit"}
            match_key = (detail, entry["date"]) if dated_result else (detail, entry.get("status"))
            if match_key in seen or retained[detail] >= (3 if dated_result else 2):
                continue
            seen.add(match_key)
            retained[detail] += 1
            selected.append(entry)
            if len(seen) == (30 if dated_result else 12):
                break
    return selected
