"""Generate and inspect Synthea cases for pulmonology interviews."""

import argparse
import csv
import hashlib
import json
import random
import subprocess
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import TemporaryDirectory

from pulmonology_evidence import CLINICAL_FIELDS, checked_clinical_results
from pulmonology_modules import DIAGNOSIS_CODES, HISTORY_FIELDS, build_module


REPO_DIR = Path(__file__).resolve().parent
DATA_DIR = REPO_DIR / "data" / "pulmonology-expanded"
JAR_PATH = REPO_DIR / "synthea-with-dependencies.jar"
REFERENCE_DATE = "20261128"
PATIENTS_PER_DIAGNOSIS = 5
SEEDS = {
    "asthma": 42,
    "copd": 43,
    "acute-bronchitis": 44,
    "cystic-fibrosis": 45,
    "lung-cancer": 46,
}
CODE_FAMILIES = {
    code: diagnosis for diagnosis, codes in DIAGNOSIS_CODES.items() for code in codes
}
HISTORY_CODES = tuple(HISTORY_FIELDS)
SPIROMETRY_CODES = {
    "pre_bronchodilator": {"fev1_l": "20157-4", "fvc_l": "19876-2"},
    "post_bronchodilator": {"fev1_l": "20155-8", "fvc_l": "19874-7"},
}
SPIROMETRY_PROCEDURE = "127783003"
SOURCE_TABLES = ("patients", "encounters", "conditions", "observations", "procedures")


def read_rows(csv_dir, table):
    path = csv_dir / f"{table}.csv"
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames:
            raise ValueError(f"{path.name} is missing a CSV header")
        reader.fieldnames = [name.strip().casefold() for name in reader.fieldnames]
        return list(reader)


def filter_sample(csv_dir):
    """Find confirmed pulmonary diagnoses in a Synthea CSV sample."""
    records = []
    for row in read_rows(csv_dir, "conditions"):
        family = CODE_FAMILIES.get(row["code"])
        system = row.get("system", "SNOMED-CT")
        if family and system == "SNOMED-CT" and row["patient"] and row["encounter"]:
            records.append({
                "diagnosis": family,
                "patient_id": row["patient"],
                "encounter_id": row["encounter"],
                "code": row["code"],
                "description": row["description"],
                "start": row["start"],
                "stop": row["stop"],
            })
    return records


def checked_spirometry(observations, diagnosis):
    spirometry = {}
    for phase, fields in SPIROMETRY_CODES.items():
        values = {}
        for field, code in fields.items():
            raw = observations[code]
            try:
                value = Decimal(raw["value"])
            except InvalidOperation as error:
                raise ValueError(f"invalid spirometry value for {code}") from error
            if raw["units"] != "L" or not value.is_finite() or value <= 0:
                raise ValueError(f"spirometry {code} must be a positive volume in liters")
            values[field] = value
        if values["fev1_l"] > values["fvc_l"]:
            raise ValueError(f"FEV1 exceeds FVC for {phase}")
        spirometry[phase] = values

    pre = spirometry["pre_bronchodilator"]
    post = spirometry["post_bronchodilator"]
    if diagnosis == "asthma":
        improvement = post["fev1_l"] - pre["fev1_l"]
        if improvement < Decimal("0.20") or improvement < pre["fev1_l"] * Decimal("0.12"):
            raise ValueError("asthma requires an FEV1 response of at least 0.20 L and 12%")
    elif post["fev1_l"] / post["fvc_l"] >= Decimal("0.60"):
        raise ValueError("the focused COPD cohort requires post-bronchodilator FEV1/FVC below 0.60")

    return {
        phase: {field: float(value) for field, value in fields.items()}
        for phase, fields in spirometry.items()
    }


def export_cases(csv_dir, diagnosis, expected_count):
    """Build interview and assessment records from one validated Synthea run."""
    diagnosis_codes = DIAGNOSIS_CODES[diagnosis]
    clinical_fields = CLINICAL_FIELDS.get(diagnosis)
    patients = read_rows(csv_dir, "patients")
    patient_ids = {row["id"] for row in patients}
    if len(patients) != expected_count or len(patient_ids) != expected_count or "" in patient_ids:
        raise ValueError(f"{diagnosis} generation must produce {expected_count} distinct patients")

    conditions = defaultdict(list)
    for row in read_rows(csv_dir, "conditions"):
        if (
            row["code"] in diagnosis_codes and row["system"] == "SNOMED-CT"
            and (not row["stop"] or diagnosis == "acute-bronchitis")
        ):
            conditions[row["patient"]].append(row)

    encounters = {
        (row["patient"], row["id"]): row for row in read_rows(csv_dir, "encounters")
    }
    required_codes = set(HISTORY_CODES)
    if clinical_fields is None:
        procedure_visits = {
            (row["patient"], row["encounter"])
            for row in read_rows(csv_dir, "procedures")
            if row["code"] == SPIROMETRY_PROCEDURE
        }
        for fields in SPIROMETRY_CODES.values():
            required_codes.update(fields.values())
    else:
        required_codes.update(clinical_fields)
    observation_rows = defaultdict(list)
    for row in read_rows(csv_dir, "observations"):
        if row["code"] in required_codes:
            observation_rows[(row["patient"], row["encounter"])].append(row)

    interviews, assessments = [], []
    for patient in sorted(patients, key=lambda row: row["id"]):
        patient_id = patient["id"]
        matches = conditions[patient_id]
        if patient["deathdate"] or len(matches) != 1:
            raise ValueError(f"{patient_id} must be alive with one qualifying {diagnosis} diagnosis")
        condition = matches[0]
        visit = (patient_id, condition["encounter"])
        if visit not in encounters:
            raise ValueError(f"{patient_id} is missing the diagnosis visit")
        if clinical_fields is None and visit not in procedure_visits:
            raise ValueError(f"{patient_id} is missing the spirometry procedure")
        observed = observation_rows[visit]
        by_code = {row["code"]: row for row in observed}
        if len(observed) != len(required_codes) or by_code.keys() != required_codes:
            raise ValueError(f"{patient_id} needs one value for every required interview and chart field")
        if any(not row["value"].strip() for row in observed):
            raise ValueError(f"{patient_id} has an empty interview or chart value")

        birth = date.fromisoformat(patient["birthdate"])
        seen = date.fromisoformat(encounters[visit]["start"][:10])
        age = seen.year - birth.year - ((seen.month, seen.day) < (birth.month, birth.day))
        if age < 18:
            raise ValueError(f"{patient_id} is younger than 18 at the diagnosis visit")

        interviews.append({
            "id": patient_id,
            "age": age,
            "gender": patient["gender"],
            "history": {code.replace("-", "_"): by_code[code]["value"] for code in HISTORY_CODES},
        })
        assessment = {
            "id": patient_id,
            "encounter_id": condition["encounter"],
            "diagnosis": {"code": condition["code"], "description": condition["description"]},
        }
        if clinical_fields is None:
            assessment["spirometry"] = checked_spirometry(by_code, diagnosis)
        else:
            assessment["clinical_results"] = checked_clinical_results(
                by_code, diagnosis, condition["code"]
            )
        assessments.append(assessment)
    return interviews, assessments


def generate_cases(data_dir, jar_path, java):
    if data_dir.exists():
        raise ValueError(f"{data_dir} already exists. Choose a new --data-dir for a fresh run.")
    if not jar_path.is_file():
        raise ValueError(f"Synthea JAR not found at {jar_path}. Pass its location with --jar.")

    jar_hasher = hashlib.sha256()
    with jar_path.open("rb") as jar_file:
        for block in iter(lambda: jar_file.read(1024 * 1024), b""):
            jar_hasher.update(block)

    data_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".pulmonology-", dir=data_dir.parent) as temporary:
        staging = Path(temporary)
        interviews, assessments = [], []
        module_hashes = {}
        for diagnosis, seed in SEEDS.items():
            print(f"Generating {PATIENTS_PER_DIAGNOSIS} {diagnosis} cases with Synthea", flush=True)
            modules = staging / diagnosis / "modules"
            modules.mkdir(parents=True)
            definition = json.dumps(build_module(diagnosis)).encode("utf-8")
            (modules / "pulmonology_interview.json").write_bytes(definition)
            module_hashes[diagnosis] = hashlib.sha256(definition).hexdigest()
            raw = staging / diagnosis / "raw"
            csv_files = ",".join(f"{table}.csv" for table in SOURCE_TABLES)
            result = subprocess.run(
                [
                    java, "-jar", str(jar_path),
                    "-p", str(PATIENTS_PER_DIAGNOSIS), "-s", str(seed), "-cs", str(seed),
                    "-r", REFERENCE_DATE, "-e", REFERENCE_DATE,
                    "-a", "64-78" if diagnosis == "lung-cancer" else "48-70",
                    "-d", str(modules), "-m", "pulmonology_interview",
                    "--generate.only_alive_patients=true",
                    "--exporter.csv.export=true",
                    f"--exporter.csv.included_files={csv_files}",
                    "--exporter.csv.include_quality_of_life_observations=false",
                    "--exporter.fhir.export=false", "--exporter.years_of_history=0",
                    f"--exporter.baseDirectory={raw}",
                ],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=180,
            )
            if result.returncode:
                details = "\n".join((result.stdout + result.stderr).splitlines()[-20:])
                raise ValueError(f"Synthea failed generating {diagnosis}\n{details}")
            new_interviews, new_assessments = export_cases(
                raw / "csv", diagnosis, PATIENTS_PER_DIAGNOSIS
            )
            interviews.extend(new_interviews)
            assessments.extend(new_assessments)

        if len({patient["id"] for patient in interviews}) != len(interviews):
            raise ValueError("Synthea produced duplicate patient IDs across diagnosis runs")
        random.Random(42).shuffle(interviews)
        metadata = {
            "engine": "Synthea",
            "jar_sha256": jar_hasher.hexdigest(),
            "reference_date": REFERENCE_DATE,
            "seeds": SEEDS,
            "module_sha256": module_hashes,
        }
        published = staging / "dataset"
        published.mkdir()
        for name, cases in (("patients", interviews), ("assessment", assessments)):
            (published / f"{name}.json").write_text(
                json.dumps({"generation": metadata, "cases": cases}, indent=2) + "\n",
                encoding="utf-8",
            )
        published.rename(data_dir)
    print(f"Saved {len(interviews)} verified cases in {data_dir}")


def load_cases(data_dir, filename):
    with (data_dir / filename).open(encoding="utf-8") as source:
        return json.load(source)["cases"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate", help="Generate a fresh 25-patient pulmonology cohort")
    generate.add_argument("--jar", type=Path, default=JAR_PATH, help="Path to Synthea's official JAR")
    generate.add_argument("--java", default="java", help="Java executable or path")
    cohort = commands.add_parser("cohort", help="List the generated patient IDs and demographics")
    case = commands.add_parser("case", help="Show the interview, chart, or assessment for a case")
    case.add_argument("--patient", required=True, help="Patient ID from the cohort list")
    case.add_argument("--view", choices=("patient", "chart", "assessment"), default="patient")
    sample = commands.add_parser("filter", help="Find supported diagnoses in a Synthea CSV sample")
    sample.add_argument("--data-dir", type=Path, required=True, help="Directory with conditions.csv")
    for command in (generate, cohort, case):
        command.add_argument("--data-dir", type=Path, default=DATA_DIR, help="Dataset directory")
    args = parser.parse_args()

    try:
        data_dir = args.data_dir.resolve()
        if args.command == "generate":
            generate_cases(data_dir, args.jar.resolve(), args.java)
            return 0
        if args.command == "filter":
            result = filter_sample(data_dir)
        elif args.command == "cohort":
            patients = load_cases(data_dir, "patients.json")
            result = [{key: patient[key] for key in ("id", "age", "gender")} for patient in patients]
        else:
            filename = "patients.json" if args.view == "patient" else "assessment.json"
            result = next(
                (row for row in load_cases(data_dir, filename) if row["id"] == args.patient), None
            )
            if result is None:
                raise ValueError(f"Patient ID {args.patient!r} was not found in {data_dir}")
            if args.view == "chart":
                del result["diagnosis"]
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, csv.Error, KeyError, subprocess.TimeoutExpired) as error:
        print(f"Synthea {args.command} failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
