import io
import json
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from pulmonology_ds_creation import synthea


DATASET_FILES = ("patients.json", "assessment.json", "hard_context.json", "records.json")


class SyntheaGenerationTest(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name).resolve()
        self.data = self.workspace / "data"
        self.jar = self.workspace / "synthea.jar"
        self.jar.write_bytes(b"fake Synthea jar for mocked Java")

    def write_previous_cohort(self):
        self.data.mkdir(parents=True, exist_ok=True)
        for filename in DATASET_FILES:
            (self.data / filename).write_text(f"previous {filename}", encoding="utf-8")

    def read_dataset(self):
        return {filename: (self.data / filename).read_bytes() for filename in DATASET_FILES}

    @staticmethod
    def fake_exports(label):
        for diagnosis in synthea.DIAGNOSIS_CODES:
            patient_id = f"{label}-{diagnosis}"
            yield (
                [{"id": patient_id, "age": 41, "gender": "F", "history": {}, "synthea_context": {}}],
                [{"id": patient_id, "diagnosis": diagnosis, "clinical_results": {}}],
                [{"id": patient_id, "hard_answers": {}}],
            )

    def run_generation(self, label, seed, *, java_results=None, exports=None):
        success = subprocess.CompletedProcess([], 0, stdout="", stderr="")
        with (
            patch.object(synthea, "build_inputs", return_value=({}, {})),
            patch.object(synthea.subprocess, "run", return_value=success, side_effect=java_results),
            patch.object(synthea, "export_cases", side_effect=exports or self.fake_exports(label)),
            patch.object(synthea, "build_patient_records", side_effect=lambda _, assessments: {
                case["id"]: {"demographics": {"full_name": "Test Patient"}} for case in assessments
            }),
            redirect_stdout(io.StringIO()),
        ):
            return synthea.generate_cases(self.data, self.jar, "java", 1, seed)

    def test_generate_command_defaults_to_data_and_prints_patient_table(self):
        patients = [
            {"id": "first-patient", "age": 41, "gender": "F", "history": {}},
            {"id": "second-patient", "age": 62, "gender": "M", "history": {}},
        ]
        stdout = io.StringIO()
        with (
            patch.object(synthea, "DATA_ROOT", self.data),
            patch.object(synthea.sys, "argv", ["synthea", "generate", "1", "--java", "java"]),
            patch.object(synthea, "generate_cases", return_value=patients) as generate,
            redirect_stdout(stdout),
        ):
            self.assertEqual(synthea.main(), 0)

        destination, _, _, count, _ = generate.call_args.args
        self.assertEqual(destination, self.data)
        self.assertEqual(count, 1)
        rows = [line.lower().split() for line in stdout.getvalue().splitlines()]
        self.assertIn(["id", "age", "gender"], rows)
        self.assertIn(["first-patient", "41", "f"], rows)
        self.assertIn(["second-patient", "62", "m"], rows)

    def test_default_reader_prefers_completed_direct_dataset_and_preserves_legacy_fallback(self):
        legacy = self.data / "pulmonology-run-20261128-160000-000000"
        legacy.mkdir(parents=True)
        for name in ("patients.json", "assessment.json"):
            (legacy / name).write_text("{}", encoding="utf-8")

        with patch.object(synthea, "DATA_ROOT", self.data):
            self.assertEqual(synthea.latest_cohort(), legacy)
            self.write_previous_cohort()
            (self.data / "records.json").unlink()
            self.assertEqual(synthea.latest_cohort(), self.data)
            (self.data / "hard_context.json").unlink()
            self.assertEqual(synthea.latest_cohort(), legacy)

    def test_repeated_generation_publishes_four_matching_files_and_keeps_unrelated_files(self):
        self.data.mkdir()
        legacy = self.data / "pulmonology-run-20261128-160000-000000"
        legacy.mkdir()
        legacy_file = legacy / "patients.json"
        legacy_file.write_text("archived cohort", encoding="utf-8")
        note = self.data / "notes.txt"
        note.write_text("keep this note", encoding="utf-8")

        first = self.run_generation("first", 42)
        self.assertEqual(len(first), 5)
        latest = self.run_generation("second", 43)
        expected_ids = {synthea.readable_patient_id(f"second-{diagnosis}") for diagnosis in synthea.DIAGNOSIS_CODES}
        self.assertEqual({patient["id"] for patient in latest}, expected_ids)
        generations = []
        for name, content in self.read_dataset().items():
            payload = json.loads(content)
            generations.append(payload["generation"])
            if name == "records.json":
                self.assertEqual(list(payload["diseases"]), list(synthea.DIAGNOSIS_CODES))
                for diagnosis, (row,) in payload["diseases"].items():
                    self.assertEqual(row["synthea_id"], f"second-{diagnosis}")
                    self.assertEqual(row["id"], synthea.readable_patient_id(row["synthea_id"]))
                    self.assertEqual(row["diagnosis"], diagnosis)
                    self.assertRegex(row["id"], r"^PT-(?:[0-9A-F]{4}-){2}[0-9A-F]{4}$")
            else:
                self.assertEqual({case["id"] for case in payload["cases"]}, expected_ids)
                if name == "patients.json":
                    self.assertTrue(all("diagnosis" not in case for case in payload["cases"]))
                    self.assertTrue(all(case["demographics"]["full_name"] == "Test Patient" for case in payload["cases"]))
        self.assertTrue(all(generation == generations[0] for generation in generations))
        self.assertEqual(note.read_text(encoding="utf-8"), "keep this note")
        self.assertEqual(legacy_file.read_text(encoding="utf-8"), "archived cohort")
        self.assertEqual({item.name for item in self.data.iterdir()}, set(DATASET_FILES) | {note.name, legacy.name})

    def test_synthea_failure_preserves_previous_completed_files(self):
        self.write_previous_cohort()
        previous = self.read_dataset()
        success = subprocess.CompletedProcess([], 0, stdout="", stderr="")
        failure = subprocess.CompletedProcess([], 1, stdout="", stderr="Synthea failed")

        with self.assertRaisesRegex(ValueError, "Synthea failed generating"):
            self.run_generation("incomplete", 43, java_results=[success, failure])

        self.assertEqual(self.read_dataset(), previous)

    def test_late_serialization_failure_preserves_previous_completed_files(self):
        self.write_previous_cohort()
        previous = self.read_dataset()
        exports = list(self.fake_exports("incomplete"))
        exports[-1][2][0]["hard_answers"] = object()

        with self.assertRaisesRegex(TypeError, "not JSON serializable"):
            self.run_generation("incomplete", 43, exports=exports)

        self.assertEqual(self.read_dataset(), previous)

    def test_partial_publication_failure_restores_the_previous_cohort(self):
        self.write_previous_cohort()
        previous = self.read_dataset()
        published = self.workspace / "published"
        published.mkdir()
        for filename in DATASET_FILES:
            (published / filename).write_text(f"replacement {filename}", encoding="utf-8")

        original_replace = synthea.os.replace
        publication_attempts = []

        def replace_until_second_publication(source, target):
            if Path(source).parent == published and Path(target).parent == self.data:
                publication_attempts.append(Path(target).name)
                if len(publication_attempts) == 2:
                    raise PermissionError("injected second replacement failure")
            return original_replace(source, target)

        with patch.object(synthea.os, "replace", side_effect=replace_until_second_publication):
            with self.assertRaisesRegex(OSError, "injected second replacement failure"):
                synthea.publish_dataset(published, self.data)

        self.assertEqual(len(publication_attempts), 2)
        self.assertEqual(self.read_dataset(), previous)
        self.assertEqual({item.name for item in self.data.iterdir()}, set(DATASET_FILES))

    def test_case_refuses_mismatched_runs_in_hard_mode_but_easy_still_works(self):
        self.write_previous_cohort()
        patient = {"id": "p1", "age": 40, "gender": "F", "history": {}}
        for filename, run_id, case in (
            ("patients.json", "run-1", patient),
            ("hard_context.json", "run-2", {"id": "p1", "hard_answers": {}}),
        ):
            payload = {"generation": {"run_id": run_id}, "cases": [case]}
            (self.data / filename).write_text(json.dumps(payload), encoding="utf-8")

        command = ["synthea", "case", "--patient", "p1", "--data-dir", str(self.data)]
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            patch.object(synthea.sys, "argv", [*command, "--difficulty", "hard"]),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            self.assertEqual(synthea.main(), 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("belong to different runs", stderr.getvalue())

        with patch.object(synthea.sys, "argv", command), redirect_stdout(stdout):
            self.assertEqual(synthea.main(), 0)
        self.assertEqual(json.loads(stdout.getvalue()), patient)

    def test_case_can_open_disease_grouped_records_by_display_id_or_source_uuid(self):
        self.data.mkdir()
        patient = {"id": synthea.readable_patient_id("source-uuid"), "history": {}}
        record = {**patient, "synthea_id": "source-uuid", "diagnosis": {"description": "Asthma"}}
        (self.data / "records.json").write_text(json.dumps({"diseases": {"asthma": [record]}}), encoding="utf-8")
        (self.data / "patients.json").write_text(json.dumps({"cases": [patient]}), encoding="utf-8")
        for patient_id in (record["id"], record["synthea_id"]):
            for view, expected in (("record", record), ("patient", patient)):
                command = ["synthea", "case", "--patient", patient_id, "--view", view, "--data-dir", str(self.data)]
                stdout = io.StringIO()
                with patch.object(synthea.sys, "argv", command), redirect_stdout(stdout):
                    self.assertEqual(synthea.main(), 0)
                self.assertEqual(json.loads(stdout.getvalue()), expected)


if __name__ == "__main__":
    unittest.main()
