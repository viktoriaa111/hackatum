import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile


SCRIPT = Path(__file__).resolve().parents[1] / "synthea.py"


class SyntheaCliTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.data_dir = self.root / "data"
        self.archive = self.root / "sample.zip"

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args, "--data-dir", str(self.data_dir)],
            capture_output=True,
            text=True,
            timeout=10,
        )

    def create_archive(self, prefix=""):
        with ZipFile(self.archive, "w") as archive:
            archive.writestr(
                prefix + "patients.csv",
                "Id,FIRST,LAST,BIRTHDATE\np1,Jo,Sample,1980-01-01\np2,Lee,Example,1995-05-02\n",
            )
            archive.writestr(
                prefix + "conditions.csv",
                'PATIENT,ENCOUNTER,DESCRIPTION,START\np1,e1,"Sprain, ankle",2024-02-01\n'
                "p2,e2,Asthma,2024-03-01\np1,e3,Back pain,2024-04-01\n",
            )

    def test_download_unpacks_nested_csv_and_reuses_it(self):
        self.create_archive("csv/")
        result = self.run_cli("download", "--archive", str(self.archive))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            sorted(path.name for path in self.data_dir.iterdir()),
            ["conditions.csv", "patients.csv"],
        )
        self.archive.unlink()
        result = self.run_cli("download", "--archive", str(self.archive))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_download_does_not_publish_an_invalid_dataset(self):
        with ZipFile(self.archive, "w") as archive:
            archive.writestr("patients.csv", "FIRST,LAST\nJo,Sample\n")
        result = self.run_cli("download", "--archive", str(self.archive))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("id column", result.stderr.lower())
        self.assertFalse(self.data_dir.exists())

    def test_download_rejects_a_table_without_a_header(self):
        self.create_archive()
        with ZipFile(self.archive, "a") as archive:
            archive.writestr("encounters.csv", "")

        result = self.run_cli("download", "--archive", str(self.archive))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("encounters.csv", result.stderr)
        self.assertFalse(self.data_dir.exists())

    def test_inspect_counts_csv_rows_and_filters_patient_records(self):
        self.create_archive()
        result = self.run_cli("download", "--archive", str(self.archive))
        self.assertEqual(result.returncode, 0, result.stderr)

        result = self.run_cli("inspect", "--limit", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("patients.csv: 2", result.stdout)
        self.assertIn("conditions.csv: 3", result.stdout)
        self.assertIn("p1", result.stdout)
        self.assertNotIn("p2", result.stdout)

        result = self.run_cli("inspect", "--patient", "p1", "--limit", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("conditions.csv: 2", result.stdout)
        self.assertIn("Sprain, ankle", result.stdout)
        self.assertNotIn("Asthma", result.stdout)
        self.assertNotIn("Back pain", result.stdout)

        result = self.run_cli("inspect", "--patient", "missing")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing", result.stderr)


if __name__ == "__main__":
    unittest.main()
