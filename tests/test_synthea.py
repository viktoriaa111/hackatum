import csv
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from pulmonology_ds_creation.pulmonology_context import HARD_CONTEXT_FIELDS, generate_hard_context
from pulmonology_ds_creation.pulmonology_evidence import PANEL_FIELDS, clinical_observations
from pulmonology_ds_creation.pulmonology_modules import build_inputs
from pulmonology_ds_creation.synthea import export_cases


HISTORY = {
    "chief-complaint": "My chest feels tight when I run.",
    "symptom-history": "I have had episodes of wheezing this month. They settle after I rest.",
    "triggers": "Running makes it worse. It happens sooner if the air is cold.",
    "daily-impact": "I stop and rest when walking uphill. I can keep going once I catch my breath.",
    "exposure-history": "I have never smoked. Nobody smokes inside my home.",
    "associated-symptoms": "I also have a dry cough. I do not bring up any phlegm.",
}
HARD_TOPICS = ("symptom-history", "triggers", "daily-impact", "exposure-history", "associated-symptoms")


class PulmonologyExportTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.csv_dir = Path(temporary.name)
        self.patients = [("p1", "1988-06-18", "", "F")]
        self.encounters = [
            ("e1", "2026-05-12T10:30:00Z", "p1"),
            ("e2", "2026-04-12T10:30:00Z", "p1"),
        ]
        self.conditions = [
            ("2026-05-12", "", "p1", "e1", "SNOMED-CT", "195967001", "Asthma"),
            ("2026-05-12", "", "p1", "e1", "SNOMED-CT", "44054006", "Diabetes mellitus type 2"),
        ]
        self.procedures = [
            ("2026-05-12T10:35:00Z", "p1", "e1", "127783003", "Spirometry"),
        ]
        self.observations = [
            ("2026-05-12T10:30:00Z", "p1", "e1", code, value, "")
            for code, value in HISTORY.items()
        ]
        self.hard_answers = generate_hard_context(HISTORY, seed=3)
        self.observations.extend(
            ("2026-05-12T10:30:00Z", "p1", "e1", code, value, "")
            for code, value in self.hard_answers.items()
        )
        self.observations.append(("2026-05-12T10:34:00Z", "p1", "e1", "2345-7", "112", "mg/dL"))

    def write_csv(self, name, header, rows):
        with (self.csv_dir / name).open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(header.split(","))
            writer.writerows(rows)

    def export(self, diagnosis="asthma", expected_count=1, *, changes=None, omit=()):
        observations = self.observations.copy()
        panel = clinical_observations(diagnosis, self.conditions[0][5], seed=3)
        panel.update(changes or {})
        observations.extend(
            ("2026-05-12T10:35:00Z", "p1", "e1", code, value, PANEL_FIELDS[code][2])
            for code, value in panel.items() if code not in omit
        )
        self.write_csv("patients.csv", "Id,BIRTHDATE,DEATHDATE,GENDER", self.patients)
        self.write_csv("encounters.csv", "Id,START,PATIENT", self.encounters)
        self.write_csv(
            "conditions.csv", "START,STOP,PATIENT,ENCOUNTER,SYSTEM,CODE,DESCRIPTION", self.conditions
        )
        self.write_csv("procedures.csv", "START,PATIENT,ENCOUNTER,CODE,DESCRIPTION", self.procedures)
        self.write_csv(
            "observations.csv", "DATE,PATIENT,ENCOUNTER,CODE,VALUE,UNITS", observations,
        )
        return export_cases(self.csv_dir, diagnosis, expected_count)

    def test_patient_view_contains_only_sourced_interview_history(self):
        patients, assessments, context = self.export()

        self.assertEqual(patients, [{
            "id": "p1",
            "age": 37,
            "gender": "F",
            "history": {code.replace("-", "_"): value for code, value in HISTORY.items()},
        }])
        self.assertNotIn("hard_only_answers", assessments[0])
        self.assertEqual(len(context), 1)
        self.assertEqual(context[0]["id"], "p1")
        self.assertEqual(context[0]["answers"], {
            topic.replace("-", "_"): [self.hard_answers[f"hard-context-{topic}-{index}"]
                                      for index in range(1, 5)]
            for topic in HARD_TOPICS
        })
        self.assertEqual(context[0]["clarifications"].keys(), context[0]["answers"].keys())

    def test_interview_punctuation_survives_synthea_csv(self):
        story = "After a cold, I wheezed again. It eased when I rested."
        with patch("pulmonology_ds_creation.pulmonology_modules.generate_histories",
                   return_value=[(37, {**HISTORY, "symptom-history": story})]):
            module, _ = build_inputs("asthma", 1, 42, date(2026, 11, 28))
        observation_values = {
            code: module["states"][f"Case_0_Set_{code}"]["value"].replace(",", " ")
            for code in (*HARD_CONTEXT_FIELDS, "symptom-history")
        }
        self.observations = [
            (recorded, patient, visit, code, observation_values.get(code, value), units)
            for recorded, patient, visit, code, value, units in self.observations
        ]
        patients, _, _ = self.export()
        self.assertEqual(patients[0]["history"]["symptom_history"], story)

    def test_case_topic_shares_follow_ups_but_loads_context_only_in_hard_mode(self):
        patients, _, context = self.export()
        for filename, cases in (("patients.json", patients), ("hard_context.json", context)):
            (self.csv_dir / filename).write_text(json.dumps({"cases": cases}), encoding="utf-8")
        command = [
            sys.executable, "-B", "-m", "pulmonology_ds_creation", "case", "--patient", "p1",
            "--topic", "symptom_history", "--data-dir", str(self.csv_dir),
        ]
        easy = json.loads(subprocess.check_output(command, text=True))
        hard = json.loads(subprocess.check_output([*command, "--difficulty", "hard"], text=True))
        self.assertEqual(easy, {
            "topic": "symptom_history",
            "answer": "I have had episodes of wheezing this month.",
            "follow_up_answers": ["They settle after I rest."],
        })
        replies = hard.pop("hard_only_answers")
        self.assertEqual(replies, context[0]["answers"]["symptom_history"])
        clarifications = hard.pop("hard_only_clarifications")
        self.assertEqual([entry["reply"] for entry in clarifications], replies)
        for entry in clarifications:
            self.assertTrue(entry["question"].endswith("?"))
            self.assertIn(entry["answer"], HISTORY["symptom-history"])
        self.assertEqual(easy, hard)
        (self.csv_dir / "hard_context.json").write_text("invalid JSON", encoding="utf-8")
        self.assertEqual(json.loads(subprocess.check_output(command, text=True)), easy)

    def test_hard_context_requires_the_same_encounter(self):
        self.observations = [
            ("2026-04-12T10:30:00Z", "p1", "e2", code, value, units)
            if code == "hard-context-triggers-1" else (recorded, patient, visit, code, value, units)
            for recorded, patient, visit, code, value, units in self.observations
        ]
        with self.assertRaisesRegex(ValueError, "required interview and chart field"):
            self.export()

    def test_export_rejects_a_topic_with_only_one_accurate_answer(self):
        self.observations = [
            (recorded, patient, visit, code, "I have never smoked.", units)
            if code == "exposure-history" else (recorded, patient, visit, code, value, units)
            for recorded, patient, visit, code, value, units in self.observations
        ]
        with self.assertRaisesRegex(ValueError, "exposure.history.*at least two"):
            self.export()

    def test_export_rejects_a_hard_reply_without_an_accurate_clarification(self):
        self.observations = [
            (recorded, patient, visit, code, "I always write with a blue pen.", units)
            if code == "hard-context-triggers-1" else (recorded, patient, visit, code, value, units)
            for recorded, patient, visit, code, value, units in self.observations
        ]
        with self.assertRaisesRegex(ValueError, "triggers.*clarification"):
            self.export()

    def test_assessment_contains_target_diagnosis_and_complete_panel(self):
        _, assessments, _ = self.export(changes={
            "20157-4": 2.0, "20155-8": 2.7, "19876-2": 3.4, "19874-7": 3.5,
        })

        self.assertEqual(len(assessments), 1)
        assessment = assessments[0]
        self.assertEqual(assessment["id"], "p1")
        self.assertEqual(assessment["encounter_id"], "e1")
        self.assertEqual(assessment["diagnosis"], {"code": "195967001", "description": "Asthma"})
        results = assessment["clinical_results"]
        self.assertEqual(set(results), {
            "spirometry", "temperature", "heart_rate", "respiratory_rate", "oxygen_saturation",
            "lung_exam", "sweat_chloride", "chest_ct", "lung_pathology",
        })
        self.assertEqual(results["spirometry"]["value"]["pre_bronchodilator"],
                         {"fev1_l": 2.0, "fvc_l": 3.4})
        self.assertEqual(results["spirometry"]["value"]["post_bronchodilator"],
                         {"fev1_l": 2.7, "fvc_l": 3.5})
        self.assertEqual(results["lung_pathology"]["status"], "not_indicated")
        serialized = json.dumps(assessment)
        self.assertNotIn("44054006", serialized)
        self.assertNotIn("2345-7", serialized)

    def test_history_requires_the_qualifying_patient_and_encounter(self):
        self.observations = [
            row for row in self.observations if row[3] != "chief-complaint"
        ]
        self.observations.extend([
            ("2026-04-12T10:30:00Z", "p1", "e2", "chief-complaint", "Earlier chest tightness.", ""),
            ("2026-05-12T10:30:00Z", "p2", "e1", "chief-complaint", "Other patient's wheeze.", ""),
        ])

        with self.assertRaises(ValueError):
            self.export()

    def test_assessment_requires_a_spirometry_procedure_at_the_diagnosis_visit(self):
        self.procedures = [
            ("2026-04-12T10:35:00Z", "p1", "e2", "127783003", "Spirometry"),
        ]

        with self.assertRaises(ValueError):
            self.export()

    def test_asthma_requires_both_spirometry_response_thresholds(self):
        for pre_fev1, post_fev1 in [(1.0, 1.15), (2.5, 2.75)]:
            with self.subTest(pre_fev1=pre_fev1, post_fev1=post_fev1):
                with self.assertRaises(ValueError):
                    self.export(changes={"20157-4": pre_fev1, "20155-8": post_fev1})

    def test_copd_requires_post_bronchodilator_ratio_below_point_six(self):
        self.conditions[0] = ("2026-05-12", "", "p1", "e1", "SNOMED-CT", "13645005", "COPD")

        with self.assertRaises(ValueError):
            self.export("copd", changes={"20155-8": 2.5, "19874-7": 4.0})

        _, assessments, _ = self.export("copd")
        self.assertEqual([case["diagnosis"]["code"] for case in assessments], ["13645005"])

    def test_export_requires_the_requested_number_of_qualifying_patients(self):
        with self.assertRaises(ValueError):
            self.export(expected_count=2)

    def test_sample_filter_keeps_resolved_bronchitis_and_excludes_unconfirmed_cancer(self):
        from pulmonology_ds_creation.synthea import filter_sample

        self.write_csv("conditions.csv", "START,STOP,PATIENT,ENCOUNTER,SYSTEM,CODE,DESCRIPTION", [
            ("2026-04-12", "2026-04-26", "p1", "e2", "SNOMED-CT", "10509002", "Acute bronchitis"),
            ("2026-05-12", "", "p2", "e3", "SNOMED-CT", "162573006", "Suspected lung cancer"),
            ("2026-05-12", "", "p2", "e3", "SNOMED-CT", "254637007", "Non-small cell lung cancer"),
            ("2026-05-12", "", "p1", "e1", "SNOMED-CT", "44054006", "Diabetes mellitus type 2"),
        ])

        self.assertCountEqual(filter_sample(self.csv_dir), [
            {
                "diagnosis": "acute-bronchitis", "patient_id": "p1", "encounter_id": "e2",
                "code": "10509002", "description": "Acute bronchitis",
                "start": "2026-04-12", "stop": "2026-04-26",
            },
            {
                "diagnosis": "lung-cancer", "patient_id": "p2", "encounter_id": "e3",
                "code": "254637007", "description": "Non-small cell lung cancer",
                "start": "2026-05-12", "stop": "",
            },
        ])

    def test_cystic_fibrosis_uses_sweat_chloride_from_the_diagnosis_visit(self):
        self.conditions[0] = (
            "2026-05-12", "", "p1", "e1", "SNOMED-CT", "190905008", "Cystic fibrosis"
        )
        self.observations.append(("2026-04-12T10:35:00Z", "p1", "e2", "2077-6", 96, "mmol/L"))
        with self.assertRaises(ValueError):
            self.export("cystic-fibrosis", omit={"2077-6"})

        patients, assessments, _ = self.export("cystic-fibrosis", changes={"2077-6": 82})

        self.assertNotIn("diagnosis", patients[0])
        assessment = assessments[0]
        self.assertEqual(assessment["diagnosis"]["code"], "190905008")
        results = assessment["clinical_results"]
        self.assertIn("spirometry", results)
        sweat_chloride = results["sweat_chloride"]
        self.assertTrue(sweat_chloride["category"])
        self.assertTrue(sweat_chloride["label"])
        self.assertEqual(sweat_chloride["value"], 82)
        self.assertEqual(sweat_chloride["unit"], "mmol/L")

    def test_lung_cancer_assessment_copies_chest_ct_and_positive_pathology(self):
        self.conditions[0] = (
            "2026-05-12", "", "p1", "e1", "SNOMED-CT", "254637007", "Non-small cell lung cancer"
        )
        patients, assessments, _ = self.export("lung-cancer", changes={
            "chest-ct": "Chest CT shows a spiculated right upper lobe mass.",
            "lung-pathology": "Lung biopsy confirms invasive adenocarcinoma.",
        })

        self.assertEqual(set(patients[0]), {"id", "age", "gender", "history"})
        self.assertNotIn("254637007", json.dumps(patients))
        assessment = assessments[0]
        self.assertEqual(assessment["diagnosis"]["code"], "254637007")
        results = assessment["clinical_results"]
        self.assertIn("spirometry", results)
        expected = {
            "chest_ct": "Chest CT shows a spiculated right upper lobe mass.",
            "lung_pathology": "Lung biopsy confirms invasive adenocarcinoma.",
        }
        for key, value in expected.items():
            with self.subTest(key=key):
                self.assertTrue(results[key]["category"])
                self.assertTrue(results[key]["label"])
                self.assertEqual(results[key]["value"], value)


if __name__ == "__main__":
    unittest.main()
