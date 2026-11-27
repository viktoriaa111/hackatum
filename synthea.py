"""Download and inspect the official Synthea CSV sample."""

import argparse
import csv
import shutil
import sys
from contextlib import contextmanager
from itertools import islice
from pathlib import Path, PurePosixPath
from re import fullmatch
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile


SAMPLE_URL = (
    "https://synthetichealth.github.io/synthea-sample-data/downloads/latest/"
    "synthea_sample_data_csv_latest.zip"
)
DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data" / "synthea"
PATIENT_FIELDS = ("id", "first", "last", "birthdate", "deathdate", "gender", "city", "state")
RECORD_FIELDS = (
    "id", "start", "date", "start_date", "servicedate", "fromdate", "stop", "end_date",
    "encounterclass", "description", "bodysite_description", "reasondescription",
    "code", "diagnosis1", "value", "units", "type", "encounter", "appointmentid",
)


@contextmanager
def read_table(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames:
            raise ValueError(f"{path.name} is missing a CSV header")
        reader.fieldnames = [name.strip().casefold() for name in reader.fieldnames]
        if path.name == "patients.csv" and "id" not in reader.fieldnames:
            raise ValueError("patients.csv is missing its Id column")
        yield reader


def validate_download(data_dir):
    patients_path = data_dir / "patients.csv"
    if not patients_path.is_file():
        raise ValueError(f"No patients.csv in {data_dir}. Choose a new --data-dir for the download.")
    for path in data_dir.glob("*.csv"):
        with read_table(path) as table:
            if path == patients_path and not next(table, {}).get("id"):
                raise ValueError("patients.csv has no patient ID in its first record")


def unpack_csv(archive_path, destination):
    with ZipFile(archive_path) as archive:
        members = [
            (member, PurePosixPath(member.filename))
            for member in archive.infolist()
            if not member.is_dir()
        ]
        patient_tables = [path for _, path in members if path.name.casefold() == "patients.csv"]
        if len(patient_tables) != 1:
            raise ValueError("Expected exactly one patients.csv in the Synthea ZIP")

        table_folder = patient_tables[0].parent
        for member, path in members:
            name = path.name.casefold()
            if path.parent == table_folder and fullmatch(r"[a-z0-9_-]+\.csv", name):
                with archive.open(member) as source, (destination / name).open("xb") as output:
                    shutil.copyfileobj(source, output)


def download(data_dir, archive_path):
    if data_dir.exists():
        validate_download(data_dir)
        print(f"Synthea CSV files already exist in {data_dir}")
        return

    data_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".synthea-", dir=data_dir.parent) as staging_dir:
        staging = Path(staging_dir)
        if archive_path is None:
            archive_path = staging / "synthea.zip"
            print(f"Downloading the Synthea CSV sample from {SAMPLE_URL}", flush=True)
            with urlopen(SAMPLE_URL, timeout=60) as response, archive_path.open("wb") as output:
                shutil.copyfileobj(response, output)

        extracted = staging / "csv"
        extracted.mkdir()
        unpack_csv(archive_path, extracted)
        validate_download(extracted)
        try:
            extracted.rename(data_dir)
        except OSError:
            if not data_dir.exists():
                raise
            validate_download(data_dir)
            print(f"Synthea CSV files already exist in {data_dir}")
            return

    print(f"Synthea CSV files are ready in {data_dir}")


def print_record(row, fields):
    print("  " + " | ".join(f"{field}={row[field]}" for field in fields if row.get(field)))


def inspect_records(data_dir, patient_id, limit):
    patients_path = data_dir / "patients.csv"
    if not patients_path.is_file():
        raise ValueError(f"No patients.csv in {data_dir}. Run the download command first.")

    with read_table(patients_path) as patients:
        if patient_id is None:
            sample = list(islice(patients, limit))
            patient_count = len(sample) + sum(1 for _ in patients)
        else:
            patient = next((row for row in patients if row["id"] == patient_id), None)
            if patient is None:
                raise ValueError(f"Patient ID {patient_id!r} was not found in patients.csv")
            print("Patient")
            print_record(patient, PATIENT_FIELDS)

    print("\nCSV row counts" if patient_id is None else "\nLinked records")
    for path in sorted(data_dir.glob("*.csv")):
        if path == patients_path:
            if patient_id is None:
                print(f"  {path.name}: {patient_count:,}")
            continue

        with read_table(path) as table:
            if patient_id is None:
                print(f"  {path.name}: {sum(1 for _ in table):,}")
                continue

            patient_column = next(
                (name for name in ("patient", "patientid", "patient id") if name in table.fieldnames),
                None,
            )
            if patient_column is None:
                continue
            matching = (row for row in table if row[patient_column] == patient_id)
            records = list(islice(matching, limit))
            total = len(records) + sum(1 for _ in matching)
            print(f"  {path.name}: {total:,}")
            for record in records:
                print_record(record, RECORD_FIELDS)

    if patient_id is None and sample:
        print(f"\nSample patients (showing {len(sample)} of {patient_count:,})")
        for row in sample:
            print_record(row, PATIENT_FIELDS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    download_parser = commands.add_parser("download", help="Download and extract the Synthea CSV ZIP")
    download_parser.add_argument("--archive", type=Path, help="Use an existing Synthea CSV ZIP")
    inspect_parser = commands.add_parser("inspect", help="Count CSV rows and preview patient records")
    inspect_parser.add_argument("--patient", help="Patient ID from patients.csv")
    inspect_parser.add_argument("--limit", type=int, default=5, help="Maximum preview rows per table")
    for command in (download_parser, inspect_parser):
        command.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="CSV directory")

    args = parser.parse_args()
    if args.command == "inspect" and args.limit < 0:
        inspect_parser.error("--limit must be zero or greater")
    try:
        data_dir = args.data_dir.resolve()
        if args.command == "download":
            download(data_dir, args.archive)
        else:
            inspect_records(data_dir, args.patient, args.limit)
    except (OSError, ValueError, BadZipFile, csv.Error) as error:
        print(f"Synthea {args.command} failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
