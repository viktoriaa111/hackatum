"""Generate and inspect Synthea cases for pulmonology interviews."""

import argparse
import csv
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from .pulmonology_context import HARD_CONTEXT_FIELDS, clarification_for
from .pulmonology_evidence import PANEL_FIELDS, checked_clinical_results
from .pulmonology_history import HISTORY_FIELDS
from .pulmonology_modules import CSV_COMMA_PLACEHOLDER, DIAGNOSIS_CODES, SPIROMETRY_PROCEDURE, build_inputs


PACKAGE_DIR = Path(__file__).resolve().parent
DATA_ROOT = PACKAGE_DIR.parent / "data"
JAR_PATH = PACKAGE_DIR / "synthea-with-dependencies.jar"
REFERENCE_DATE = date(2026, 11, 28)
CODE_FAMILIES = {
    code: diagnosis for diagnosis, codes in DIAGNOSIS_CODES.items() for code in codes
}
HISTORY_CODES = tuple(HISTORY_FIELDS)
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


def split_history_answers(history):
    return re.split(r"(?<=[.!?])\s+", history.strip())


def export_cases(csv_dir, diagnosis, expected_count):
    """Export clinical interviews, assessments, and separate Hard-mode context."""
    diagnosis_codes = DIAGNOSIS_CODES[diagnosis]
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
    procedure_visits = {
        (row["patient"], row["encounter"])
        for row in read_rows(csv_dir, "procedures")
        if row["code"] == SPIROMETRY_PROCEDURE
    }
    required_codes = PANEL_FIELDS.keys() | set(HISTORY_CODES) | HARD_CONTEXT_FIELDS.keys()
    observation_rows = defaultdict(list)
    for row in read_rows(csv_dir, "observations"):
        if row["code"] in required_codes:
            observation_rows[(row["patient"], row["encounter"])].append(row)

    interviews, assessments, hard_context = [], [], []
    for patient in sorted(patients, key=lambda row: row["id"]):
        patient_id = patient["id"]
        matches = conditions[patient_id]
        if patient["deathdate"] or len(matches) != 1:
            raise ValueError(f"{patient_id} must be alive with one qualifying {diagnosis} diagnosis")
        condition = matches[0]
        visit = (patient_id, condition["encounter"])
        if visit not in encounters:
            raise ValueError(f"{patient_id} is missing the diagnosis visit")
        if visit not in procedure_visits:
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

        history = {
            code: by_code[code]["value"].replace(CSV_COMMA_PLACEHOLDER, ",")
            for code in HISTORY_CODES
        }
        for topic, value in history.items():
            if topic != "chief-complaint" and len(set(split_history_answers(value))) < 2:
                raise ValueError(f"{patient_id} {topic} needs at least two accurate answers")

        interviews.append({
            "id": patient_id,
            "age": age,
            "gender": patient["gender"],
            "history": {topic.replace("-", "_"): value for topic, value in history.items()},
        })
        assessments.append({
            "id": patient_id,
            "encounter_id": condition["encounter"],
            "diagnosis": {"code": condition["code"], "description": condition["description"]},
            "clinical_results": checked_clinical_results(
                by_code, diagnosis, condition["code"]
            ),
        })
        context_answers = defaultdict(list)
        clarifications = defaultdict(list)
        for code, (topic, _) in HARD_CONTEXT_FIELDS.items():
            key = topic.replace("-", "_")
            value = by_code[code]["value"].replace(CSV_COMMA_PLACEHOLDER, ",")
            try:
                clarification = clarification_for(topic, value, history[topic])
            except ValueError as error:
                raise ValueError(f"{patient_id} {topic} needs an accurate clarification: {error}") from error
            context_answers[key].append(value)
            clarifications[key].append({"reply": value, **clarification})
        hard_context.append({
            "id": patient_id,
            "answers": dict(context_answers),
            "clarifications": dict(clarifications),
        })
    if len({tuple(patient["history"].values()) for patient in interviews}) != expected_count:
        raise ValueError(f"Synthea exported duplicate interview histories for {diagnosis}")
    return interviews, assessments, hard_context


def java_executable():
    java_home = os.environ.get("JAVA_HOME")
    executable = "java.exe" if os.name == "nt" else "java"
    if java_home:
        candidate = Path(java_home) / "bin" / executable
        if candidate.is_file():
            return str(candidate)
    installed = shutil.which("java")
    if installed:
        return installed
    candidates = sorted((Path.home() / ".jdks").glob(f"*/bin/{executable}"))
    if candidates:
        return str(candidates[-1])
    raise ValueError("Java 17 or later is required. Set JAVA_HOME or pass --java.")


def generate_cases(data_dir, jar_path, java, count, seed):
    if data_dir.exists():
        raise ValueError(f"{data_dir} already exists. Choose a new --data-dir for a fresh run.")
    if not jar_path.is_file():
        raise ValueError(f"Synthea JAR not found at {jar_path}. Pass its location with --jar.")
    seeds = {diagnosis: seed + index for index, diagnosis in enumerate(DIAGNOSIS_CODES)}
    definitions = {
        diagnosis: build_inputs(diagnosis, count, diagnosis_seed, REFERENCE_DATE)
        for diagnosis, diagnosis_seed in seeds.items()
    }

    jar_hasher = hashlib.sha256()
    with jar_path.open("rb") as jar_file:
        for block in iter(lambda: jar_file.read(1024 * 1024), b""):
            jar_hasher.update(block)

    data_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".pulmonology-", dir=data_dir.parent) as temporary:
        staging = Path(temporary)
        interviews, assessments, hard_context = [], [], []
        module_hashes = {}
        for diagnosis, diagnosis_seed in seeds.items():
            print(f"Generating {count} {diagnosis} cases with Synthea", flush=True)
            modules = staging / diagnosis / "modules"
            modules.mkdir(parents=True)
            module, assignments = definitions[diagnosis]
            definition = json.dumps(module).encode("utf-8")
            (modules / "pulmonology_interview.json").write_bytes(definition)
            fixed_record = staging / diagnosis / "assignments.json"
            fixed_record.write_text(json.dumps(assignments), encoding="utf-8")
            module_hashes[diagnosis] = hashlib.sha256(definition).hexdigest()
            raw = staging / diagnosis / "raw"
            csv_files = ",".join(f"{table}.csv" for table in SOURCE_TABLES)
            reference = REFERENCE_DATE.strftime("%Y%m%d")
            result = subprocess.run(
                [
                    java, "-jar", str(jar_path),
                    "-s", str(diagnosis_seed), "-cs", str(diagnosis_seed),
                    "-r", reference, "-e", reference, "-f", str(fixed_record),
                    "-d", str(modules), "-m", "pulmonology_interview",
                    "--generate.only_alive_patients=true",
                    "--generate.thread_pool_size=1",
                    "--exporter.csv.export=true",
                    f"--exporter.csv.included_files={csv_files}",
                    "--exporter.csv.include_quality_of_life_observations=false",
                    "--exporter.fhir.export=false", "--exporter.years_of_history=0",
                    f"--exporter.baseDirectory={raw}",
                ],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=max(180, count * 30),
            )
            if result.returncode:
                details = "\n".join((result.stdout + result.stderr).splitlines()[-20:])
                raise ValueError(f"Synthea failed generating {diagnosis}\n{details}")
            new_interviews, new_assessments, new_context = export_cases(raw / "csv", diagnosis, count)
            interviews.extend(new_interviews)
            assessments.extend(new_assessments)
            hard_context.extend(new_context)

        if len({patient["id"] for patient in interviews}) != len(interviews):
            raise ValueError("Synthea produced duplicate patient IDs across diagnosis runs")
        random.Random(seed).shuffle(interviews)
        metadata = {
            "engine": "Synthea",
            "jar_sha256": jar_hasher.hexdigest(),
            "reference_date": REFERENCE_DATE.isoformat(),
            "patients_per_disease": count,
            "seeds": seeds,
            "module_sha256": module_hashes,
        }
        published = staging / "dataset"
        published.mkdir()
        for name, cases in (
            ("patients", interviews), ("assessment", assessments), ("hard_context", hard_context)
        ):
            (published / f"{name}.json").write_text(
                json.dumps({"generation": metadata, "cases": cases}, indent=2) + "\n",
                encoding="utf-8",
            )
        published.rename(data_dir)
    print(f"Saved {len(interviews)} verified cases in {data_dir}")


def load_cases(data_dir, filename):
    with (data_dir / filename).open(encoding="utf-8") as source:
        return json.load(source)["cases"]


def interview_view(patient, data_dir, difficulty, topic):
    context = {}
    if difficulty == "hard" and (data_dir / "hard_context.json").is_file():
        context = next(
            (row for row in load_cases(data_dir, "hard_context.json")
             if row["id"] == patient["id"]),
            {},
        )
    result = patient.copy()
    if topic is not None:
        answer, *follow_ups = split_history_answers(patient["history"][topic])
        result = {"topic": topic, "answer": answer, "follow_up_answers": follow_ups}
    for key, field in (("answers", "hard_only_answers"), ("clarifications", "hard_only_clarifications")):
        values = context.get(key, {})
        selection = values if topic is None else values.get(topic)
        if selection:
            result[field] = selection
    return result


def latest_cohort():
    runs = sorted(DATA_ROOT.glob("pulmonology-run-*"), reverse=True)
    return next(
        (run for run in runs if all((run / name).is_file() for name in ("patients.json", "assessment.json"))),
        DATA_ROOT / "pulmonology-expanded",
    )


def positive_count(value):
    count = int(value)
    if count < 1:
        raise argparse.ArgumentTypeError("the count must be at least 1")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate", help="Generate a specified number of patients per disease")
    generate.add_argument("count", type=positive_count, nargs="?", default=5, help="Patients per disease")
    generate.add_argument("--seed", type=int, default=42, help="Seed for a reproducible cohort")
    generate.add_argument("--jar", type=Path, default=JAR_PATH, help="Path to Synthea's official JAR")
    generate.add_argument("--java", help="Java executable or path")
    cohort = commands.add_parser("cohort", help="List the generated patient IDs and demographics")
    case = commands.add_parser("case", help="Show the interview, chart, or assessment for a case")
    case.add_argument("--patient", required=True, help="Patient ID from the cohort list")
    case.add_argument("--view", choices=("patient", "chart", "assessment"))
    case.add_argument("--test", help="Show a single chart result, such as spirometry or chest_ct")
    case.add_argument("--difficulty", choices=("easy", "hard"), type=str.lower, default="easy",
                      help="Hard includes optional nonmedical answers")
    case.add_argument("--topic", choices=[code.replace("-", "_") for code in HISTORY_CODES],
                      help="Show a patient answer and follow-ups for one history topic")
    sample = commands.add_parser("filter", help="Find supported diagnoses in a Synthea CSV sample")
    sample.add_argument("--data-dir", type=Path, required=True, help="Directory with conditions.csv")
    for command in (generate, cohort, case):
        command.add_argument("--data-dir", type=Path, help="Dataset directory")
    args = parser.parse_args()
    if args.command == "case" and args.test and args.view not in (None, "chart"):
        case.error("--test can only be used with the chart view")
    if args.command == "case" and args.topic and (args.test or args.view not in (None, "patient")):
        case.error("--topic can only be used with the patient view")

    try:
        if args.command == "generate":
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            data_dir = args.data_dir or DATA_ROOT / f"pulmonology-run-{timestamp}"
            generate_cases(data_dir.resolve(), args.jar.resolve(), args.java or java_executable(),
                           args.count, args.seed)
            return 0
        data_dir = (args.data_dir or latest_cohort()).resolve()
        if args.command == "filter":
            result = filter_sample(data_dir)
        elif args.command == "cohort":
            patients = load_cases(data_dir, "patients.json")
            result = [{key: patient[key] for key in ("id", "age", "gender")} for patient in patients]
        else:
            view = args.view or ("chart" if args.test else "patient")
            filename = "patients.json" if view == "patient" else "assessment.json"
            result = next(
                (row for row in load_cases(data_dir, filename) if row["id"] == args.patient), None
            )
            if result is None:
                raise ValueError(f"Patient ID {args.patient!r} was not found in {data_dir}")
            if view == "patient":
                result = interview_view(result, data_dir, args.difficulty, args.topic)
            if view == "chart":
                del result["diagnosis"]
            if args.test:
                findings = result.get("clinical_results", result)
                if args.test not in findings or args.test in {"id", "encounter_id"}:
                    raise ValueError(f"No chart result {args.test!r} for this patient")
                result = findings[args.test]
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, csv.Error, KeyError, subprocess.TimeoutExpired) as error:
        print(f"Synthea {args.command} failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
