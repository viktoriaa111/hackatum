"""Generate and inspect Synthea cases for pulmonology interviews."""

import argparse
import csv
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from .longitudinal import patient_history
from .pulmonology_evidence import PANEL_FIELDS, checked_clinical_results
from .pulmonology_history import HISTORY_FIELDS, history_answers, split_history_answers
from .pulmonology_modules import (
    DIAGNOSIS_CODES, HARD_CONTEXT_CODES, SPIROMETRY_PROCEDURE, build_inputs, decode_interview_answers,
)
from .record_export import EXTRA_SOURCE_TABLES, build_patient_records, parse_csv_time, read_rows, utc_string


PACKAGE_DIR = Path(__file__).resolve().parent
DATA_ROOT = PACKAGE_DIR.parent / "data"
JAR_PATH = PACKAGE_DIR / "synthea-with-dependencies.jar"
REFERENCE_DATE = date(2026, 11, 28)
CODE_FAMILIES = {
    code: diagnosis for diagnosis, codes in DIAGNOSIS_CODES.items() for code in codes
}
LEGACY_TOPIC_KEYS = {
    "complaint": "chief_complaint",
    "courses": "symptom_history",
    "triggers": "triggers",
    "impacts": "daily_impact",
    "exposures": "exposure_history",
    "associated": "associated_symptoms",
}
TOPIC_ALIASES = {old: topic for topic, old in LEGACY_TOPIC_KEYS.items() if old != topic}
REQUIRED_HISTORY_TABLES = ("encounters", "conditions", "observations", "procedures")
OPTIONAL_HISTORY_TABLES = ("medications", "allergies", "imaging_studies")
SOURCE_TABLES = tuple(dict.fromkeys((
    "patients", *REQUIRED_HISTORY_TABLES, "immunizations", *EXTRA_SOURCE_TABLES, *OPTIONAL_HISTORY_TABLES,
)))
CASE_DATASET_FILES = ("patients.json", "assessment.json", "hard_context.json")
DATASET_FILES = (*CASE_DATASET_FILES, "records.json")
# Background conditions that do not duplicate the five diagnoses being taught.
BACKGROUND_MODULES = (
    "wellness_encounters", "allergies", "allergic_rhinitis", "ear_infections",
    "sore_throat", "sinusitis", "hypertension", "osteoarthritis",
)
RESPIRATORY_VACCINE_GROUPS = {
    "140": "influenza",
    "208": "covid_19",
    "33": "pneumococcal",
    "133": "pneumococcal",
    "20": "pertussis",
    "115": "pertussis",
}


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


def respiratory_immunizations(csv_dir, encounters):
    by_patient = defaultdict(list)
    try:
        rows = read_rows(csv_dir, "immunizations")
    except FileNotFoundError:
        return by_patient
    for row in rows:
        code = row.get("code")
        group = RESPIRATORY_VACCINE_GROUPS.get(code)
        patient_id, encounter_id = row.get("patient"), row.get("encounter")
        if not group or (patient_id, encounter_id) not in encounters or not row.get("date"):
            continue
        try:
            administered = parse_csv_time(row["date"])
        except ValueError:
            continue
        by_patient[patient_id].append((administered, group, {
            "system": "CVX", "code": code, "date": utc_string(administered), "encounter_id": encounter_id,
        }))
    return by_patient


def check_answer_pairs(patient_id, topic, history, hard):
    if (
        not isinstance(history, list) or len(history) < 2
        or any(not isinstance(entry, dict) or not isinstance(entry.get("answer"), str)
               or not entry["answer"].strip() for entry in history)
    ):
        raise ValueError(f"{patient_id} {topic} needs at least two accurate answers")
    texts = [entry["answer"] for entry in history]
    accurate_texts = {answer.strip().casefold() for answer in texts}
    expected_ids = {entry["id"] for entry in history_answers(topic, texts)}
    if (
        len(accurate_texts) != len(history)
        or any(entry.keys() != {"id", "answer"} or not isinstance(entry["id"], str) for entry in history)
        or {entry["id"] for entry in history} != expected_ids
    ):
        raise ValueError(f"{patient_id} {topic} needs distinct accurate answers with stable IDs")

    fields = {"answer", "history_answer_id", "follow_up_question"}
    if (
        not isinstance(hard, list) or len(hard) != len(history)
        or any(not isinstance(entry, dict) or entry.keys() != fields
               or not all(isinstance(value, str) and value.strip() for value in entry.values()) for entry in hard)
        or {entry["history_answer_id"] for entry in hard} != expected_ids
    ):
        raise ValueError(f"{patient_id} {topic} needs one Hard reply for each accurate answer ID")
    hard_texts = {entry["answer"].strip().casefold() for entry in hard}
    if len(hard_texts) != len(hard) or hard_texts & accurate_texts:
        raise ValueError(f"{patient_id} {topic} needs distinct Hard replies")


def export_cases(csv_dir, diagnosis, expected_count):
    """Export clinical interviews, assessments, and separate Hard-mode context."""
    diagnosis_codes = DIAGNOSIS_CODES[diagnosis]
    patients = read_rows(csv_dir, "patients")
    patient_ids = {row["id"] for row in patients}
    if len(patients) != expected_count or len(patient_ids) != expected_count or "" in patient_ids:
        raise ValueError(f"{diagnosis} generation must produce {expected_count} distinct patients")

    tables = {table: read_rows(csv_dir, table) for table in REQUIRED_HISTORY_TABLES}
    tables.update({
        table: read_rows(csv_dir, table)
        for table in OPTIONAL_HISTORY_TABLES
        if (csv_dir / f"{table}.csv").is_file()
    })
    by_patient = defaultdict(lambda: defaultdict(list))
    for table, rows in tables.items():
        for row in rows:
            by_patient[row["patient"]][table].append(row)

    conditions = defaultdict(list)
    for row in tables["conditions"]:
        if (
            row["code"] in diagnosis_codes and row["system"] == "SNOMED-CT"
            and (not row["stop"] or diagnosis == "acute-bronchitis")
        ):
            conditions[row["patient"]].append(row)

    encounters = {
        (row["patient"], row["id"]): row for row in tables["encounters"]
    }
    vaccines_by_patient = respiratory_immunizations(csv_dir, encounters)
    procedure_visits = {
        (row["patient"], row["encounter"])
        for row in tables["procedures"]
        if row["code"] == SPIROMETRY_PROCEDURE
    }
    required_codes = PANEL_FIELDS.keys() | HISTORY_FIELDS.keys() | HARD_CONTEXT_CODES.keys()
    observation_rows = defaultdict(list)
    for row in tables["observations"]:
        if row["code"] in required_codes:
            observation_rows[(row["patient"], row["encounter"])].append(row)

    symptoms_by_patient = defaultdict(list)
    symptom_dir = csv_dir.parent / "symptoms" / "csv"
    if (symptom_dir / "symptoms.csv").is_file():
        for row in read_rows(symptom_dir, "symptoms"):
            symptoms_by_patient[row["patient"]].append(row)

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

        encounter = encounters[visit]
        visit_start = parse_csv_time(encounter["start"])
        birth = date.fromisoformat(patient["birthdate"])
        seen = visit_start.date()
        age = seen.year - birth.year - ((seen.month, seen.day) < (birth.month, birth.day))
        if age < 18:
            raise ValueError(f"{patient_id} is younger than 18 at the diagnosis visit")

        history = {topic: decode_interview_answers(by_code[topic]["value"]) for topic in HISTORY_FIELDS}
        hard_answers = {
            topic: decode_interview_answers(by_code[code]["value"])
            for code, topic in HARD_CONTEXT_CODES.items()
        }
        for topic in history:
            check_answer_pairs(patient_id, topic, history[topic], hard_answers[topic])

        visit_details = {"id": visit[1], "start": utc_string(visit_start)}
        if encounter.get("encounterclass"):
            visit_details["class"] = encounter["encounterclass"]
        synthea_context = {"encounter": visit_details}
        vaccines = {
            group: item
            for administered, group, item in sorted(vaccines_by_patient[patient_id], key=lambda record: record[0])
            if administered <= visit_start
        }
        if vaccines:
            synthea_context["respiratory_immunizations"] = vaccines

        interviews.append({
            "id": patient_id,
            "age": age,
            "gender": patient["gender"],
            "history": history,
            "synthea_context": synthea_context,
            "past_symptoms": historical_symptoms(symptoms_by_patient[patient_id], age, diagnosis),
            "chart_history": patient_history(
                by_patient[patient_id], patient_id, visit[1], encounter["start"],
                diagnosis_codes, HISTORY_FIELDS.keys() | HARD_CONTEXT_CODES.keys(),
            ),
        })
        assessments.append({
            "id": patient_id,
            "encounter_id": condition["encounter"],
            "diagnosis": {"code": condition["code"], "description": condition["description"]},
            "clinical_results": checked_clinical_results(
                by_code, diagnosis, condition["code"]
            ),
        })
        hard_context.append({"id": patient_id, "hard_answers": hard_answers})
    if len({json.dumps(patient["history"], sort_keys=True) for patient in interviews}) != expected_count:
        raise ValueError(f"Synthea exported duplicate interview histories for {diagnosis}")
    return interviews, assessments, hard_context


def historical_symptoms(rows, age_at_visit, target):
    """Synthea provides whole-year ages only. Exclude the index age and hide pathology names."""
    prior = []
    target = target.replace("-", " ").casefold()
    for row in rows:
        onset = row["age_begin"]
        if not onset.isdecimal() or int(onset) >= age_at_visit or target in row["pathology"].casefold():
            continue
        symptoms = sorted({
            label.replace("_", " ").strip()
            for item in row["symptoms"].split(";")
            for label, separator, values in [item.partition(":")]
            if separator and label.strip() and values
        })
        if symptoms:
            prior.append({"age": int(onset), "symptoms": symptoms[:6]})
    return sorted(prior, key=lambda row: row["age"], reverse=True)[:8]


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


def publish_dataset(published, data_dir):
    backup = data_dir / ".pulmonology-publish"
    try:
        backup.mkdir()
    except FileExistsError as error:
        raise ValueError(f"A dataset update already holds {backup}") from error

    replaced = []
    cleanup = True
    try:
        for name in DATASET_FILES:
            target = data_dir / name
            if target.is_symlink() or (target.exists() and not target.is_file()):
                raise ValueError(f"{target} must be a regular file to replace it")
            if target.is_file():
                shutil.copyfile(target, backup / name)
        for name in DATASET_FILES:
            (published / name).replace(data_dir / name)
            replaced.append(name)
    except (OSError, ValueError, KeyboardInterrupt):
        try:
            for name in reversed(replaced):
                old_file = backup / name
                if old_file.is_file():
                    old_file.replace(data_dir / name)
                else:
                    (data_dir / name).unlink()
        except OSError as error:
            cleanup = False
            raise OSError(f"Dataset restoration failed. Previous files are in {backup}") from error
        raise
    finally:
        if cleanup:
            for name in DATASET_FILES:
                (backup / name).unlink(missing_ok=True)
            backup.rmdir()


def readable_patient_id(source_id):
    token = hashlib.sha256(source_id.casefold().encode("utf-8")).hexdigest()[:12].upper()
    return f"PT-{token[:4]}-{token[4:8]}-{token[8:]}"


def generate_cases(data_dir, jar_path, java, count, seed):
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

    data_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".pulmonology-", dir=data_dir) as temporary:
        staging = Path(temporary)
        interviews, assessments, hard_context = [], [], []
        by_disease = {}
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
                    "-d", str(modules), "-m", os.pathsep.join(("pulmonology_interview", *BACKGROUND_MODULES)),
                    "--generate.only_alive_patients=true",
                    "--generate.thread_pool_size=1",
                    "--exporter.csv.export=true",
                    f"--exporter.csv.included_files={csv_files}",
                    "--exporter.csv.include_quality_of_life_observations=false",
                    "--exporter.fhir.export=false", "--exporter.years_of_history=0",
                    "--exporter.symptoms.csv.export=true", "--exporter.symptoms.mode=1",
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
            csv_dir = raw / "csv"
            new_interviews, new_assessments, new_context = export_cases(csv_dir, diagnosis, count)
            source_records = build_patient_records(csv_dir, new_assessments)
            disease_records = []
            for patient, assessment, hard in zip(new_interviews, new_assessments, new_context):
                source_id = patient["id"]
                record = source_records[source_id]
                patient_id = readable_patient_id(source_id)
                patient.update(id=patient_id, demographics=record["demographics"])
                assessment["id"] = patient_id
                hard["id"] = patient_id
                disease_records.append({
                    **patient,
                    "synthea_id": source_id,
                    **record,
                    "diagnosis": assessment["diagnosis"],
                    "clinical_results": assessment["clinical_results"],
                })
            by_disease[diagnosis] = sorted(disease_records, key=lambda record: record["id"])
            interviews.extend(new_interviews)
            assessments.extend(new_assessments)
            hard_context.extend(new_context)

        if len({patient["id"] for patient in interviews}) != len(interviews):
            raise ValueError("The generated cohort contains duplicate patient IDs across diseases")
        random.Random(seed).shuffle(interviews)
        metadata = {
            "engine": "Synthea",
            "interview_schema_version": 3,
            "chart_history_schema_version": 2,
            "background_modules": list(BACKGROUND_MODULES),
            "run_id": uuid4().hex,
            "jar_sha256": jar_hasher.hexdigest(),
            "reference_date": REFERENCE_DATE.isoformat(),
            "patients_per_disease": count,
            "seeds": seeds,
            "module_sha256": module_hashes,
        }
        published = staging / "dataset"
        published.mkdir()
        datasets = {
            "patients.json": {"cases": interviews},
            "assessment.json": {"cases": assessments},
            "hard_context.json": {"cases": hard_context},
            "records.json": {"diseases": by_disease},
        }
        for name, data in datasets.items():
            (published / name).write_text(
                json.dumps({"generation": metadata, **data}, indent=2) + "\n",
                encoding="utf-8",
            )
        publish_dataset(published, data_dir)
    print(f"Saved {len(interviews)} verified cases in {data_dir}")
    return interviews


def load_dataset(data_dir, filename):
    with (data_dir / filename).open(encoding="utf-8") as source:
        return json.load(source)


def load_cases(data_dir, filename):
    return load_dataset(data_dir, filename)["cases"]


def interview_view(patient, data_dir, difficulty, topic, *, generation=None):
    context = {}
    if difficulty == "hard" and (data_dir / "hard_context.json").is_file():
        hard_dataset = load_dataset(data_dir, "hard_context.json")
        if generation is not None and generation.get("run_id") != hard_dataset.get("generation", {}).get("run_id"):
            raise ValueError("The patient history and Hard replies belong to different runs. Try reading the case again.")
        context = next(
            (row for row in hard_dataset["cases"] if row["id"] == patient["id"]),
            {},
        )

    topic = TOPIC_ALIASES.get(topic, topic)
    history = patient["history"]
    if "complaint" in history:
        selected = tuple(history) if topic is None else (topic,)
        result = patient.copy() if topic is None else {"topic": topic, "history": {topic: history[topic]}}
        if "hard_answers" in context:
            paired = context["hard_answers"]
            if not isinstance(paired, dict) or paired.keys() != history.keys():
                raise ValueError(f"{patient['id']} needs Hard replies for all history categories")
            for key in selected:
                check_answer_pairs(patient["id"], key, history[key], paired[key])
            result["hard_answers"] = {key: paired[key] for key in selected}
        return result

    # Published cohorts using the old sentence and clarification format remain readable.
    topic = LEGACY_TOPIC_KEYS.get(topic)
    result = patient.copy()
    if topic is not None:
        answer, *follow_ups = split_history_answers(history[topic])
        result = {"topic": topic, "answer": answer, "follow_up_answers": follow_ups}
    for key, field in (("answers", "hard_only_answers"), ("clarifications", "hard_only_clarifications")):
        values = context.get(key, {})
        selection = values if topic is None else values.get(topic)
        if selection:
            result[field] = selection
    return result


def latest_cohort():
    if all((DATA_ROOT / name).is_file() for name in CASE_DATASET_FILES):
        return DATA_ROOT
    runs = sorted(DATA_ROOT.glob("pulmonology-run-*"), reverse=True)
    older_default = DATA_ROOT / "pulmonology-expanded"
    return next(
        (run for run in [*runs, older_default] if all((run / name).is_file() for name in DATASET_FILES[:2])),
        DATA_ROOT,
    )


def print_cohort_table(patients):
    id_width = max(len(patient["id"]) for patient in patients)
    print(f"{'id':<{id_width}}  {'age':>3}  gender")
    print(f"{'-' * id_width}  ---  ------")
    for patient in patients:
        print(f"{patient['id']:<{id_width}}  {patient['age']:>3}  {patient['gender']}")


def positive_count(value):
    count = int(value)
    if count < 1:
        raise argparse.ArgumentTypeError("the count must be at least 1")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate", help="Replace the saved cohort and list the generated patients")
    generate.add_argument("count", type=positive_count, nargs="?", default=5, help="Patients per disease")
    generate.add_argument("--seed", type=int, default=42, help="Seed for a reproducible cohort")
    generate.add_argument("--jar", type=Path, default=JAR_PATH, help="Path to Synthea's official JAR")
    generate.add_argument("--java", help="Java executable or path")
    cohort = commands.add_parser("cohort", help="List the generated patient IDs and demographics")
    case = commands.add_parser("case", help="Show a patient interview, chart, assessment, or full local record")
    case.add_argument("--patient", required=True, help="Patient ID from the cohort list")
    case.add_argument("--view", choices=("patient", "chart", "assessment", "record"))
    case.add_argument("--test", help="Show a single chart result, such as spirometry or chest_ct")
    case.add_argument("--difficulty", choices=("easy", "hard"), type=str.lower, default="easy",
                      help="Hard includes paired misleading replies")
    case.add_argument("--topic", choices=[*HISTORY_FIELDS, *TOPIC_ALIASES],
                      help="Show the answers for one history category")
    sample = commands.add_parser("filter", help="Find supported diagnoses in a Synthea CSV sample")
    sample.add_argument("--data-dir", type=Path, required=True, help="Directory with conditions.csv")
    generate.add_argument("--data-dir", type=Path, help="Output directory for the dataset files (default: data)")
    for command in (cohort, case):
        command.add_argument("--data-dir", type=Path, help="Dataset directory")
    args = parser.parse_args()
    if args.command == "case" and args.test and args.view not in (None, "chart"):
        case.error("--test can only be used with the chart view")
    if args.command == "case" and args.topic and (args.test or args.view not in (None, "patient")):
        case.error("--topic can only be used with the patient view")

    try:
        if args.command == "generate":
            data_dir = (args.data_dir or DATA_ROOT).resolve()
            patients = generate_cases(data_dir, args.jar.resolve(), args.java or java_executable(), args.count, args.seed)
            print_cohort_table(patients)
            return 0
        data_dir = (args.data_dir or latest_cohort()).resolve()
        if args.command == "filter":
            result = filter_sample(data_dir)
        elif args.command == "cohort":
            patients = load_cases(data_dir, "patients.json")
            result = [{key: patient[key] for key in ("id", "age", "gender")} for patient in patients]
        else:
            view = args.view or ("chart" if args.test else "patient")
            filename = {"patient": "patients.json", "record": "records.json"}.get(view, "assessment.json")
            dataset = load_dataset(data_dir, filename)
            rows = (row for cases in dataset["diseases"].values() for row in cases) if view == "record" else dataset["cases"]
            lookup_ids = {args.patient.casefold(), readable_patient_id(args.patient).casefold()}
            result = next(
                (row for row in rows if row["id"].casefold() in lookup_ids
                 or row.get("synthea_id", "").casefold() in lookup_ids),
                None,
            )
            if result is None:
                raise ValueError(f"Patient ID {args.patient!r} was not found in {data_dir}")
            if view == "patient":
                result = interview_view(result, data_dir, args.difficulty, args.topic,
                                        generation=dataset.get("generation", {}))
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
