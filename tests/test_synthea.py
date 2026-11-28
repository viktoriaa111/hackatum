import csv
import json
import tempfile
import unittest
from pathlib import Path

from synthea import export_cases


HISTORY = {
    "chief-complaint": "My chest feels tight when I run.",
    "symptom-history": "I have had episodes of wheezing this month.",
    "triggers": "Running makes it worse.",
    "daily-impact": "I stop and rest when walking uphill.",
    "exposure-history": "I have never smoked.",
    "associated-symptoms": "I also have a dry cough.",
}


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
        self.observations.append(("2026-05-12T10:34:00Z", "p1", "e1", "2345-7", "112", "mg/dL"))

    def write_csv(self, name, header, rows):
        with (self.csv_dir / name).open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(header.split(","))
            writer.writerows(rows)

    def export(
        self, diagnosis="asthma", expected_count=1, *, pre_fev1=2.0, post_fev1=2.4, spirometry=True
    ):
        observations = self.observations.copy()
        if spirometry:
            observations.extend([
                ("2026-05-12T10:35:00Z", "p1", "e1", "20157-4", pre_fev1, "L"),
                ("2026-05-12T10:35:00Z", "p1", "e1", "20155-8", post_fev1, "L"),
                ("2026-05-12T10:35:00Z", "p1", "e1", "19876-2", 3.6, "L"),
                ("2026-05-12T10:35:00Z", "p1", "e1", "19874-7", 4.0, "L"),
            ])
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
        patients, _ = self.export()

        self.assertEqual(patients, [{
            "id": "p1",
            "age": 37,
            "gender": "F",
            "history": {code.replace("-", "_"): value for code, value in HISTORY.items()},
        }])

    def test_assessment_contains_only_the_target_diagnosis_and_spirometry(self):
        _, assessments = self.export()

        self.assertEqual(len(assessments), 1)
        assessment = assessments[0]
        self.assertEqual(assessment["id"], "p1")
        self.assertEqual(assessment["encounter_id"], "e1")
        self.assertEqual(assessment["diagnosis"], {"code": "195967001", "description": "Asthma"})
        self.assertEqual(
            assessment["spirometry"]["pre_bronchodilator"], {"fev1_l": 2.0, "fvc_l": 3.6}
        )
        self.assertEqual(
            assessment["spirometry"]["post_bronchodilator"], {"fev1_l": 2.4, "fvc_l": 4.0}
        )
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
                    self.export(pre_fev1=pre_fev1, post_fev1=post_fev1)

    def test_copd_requires_post_bronchodilator_ratio_below_point_six(self):
        self.conditions[0] = ("2026-05-12", "", "p1", "e1", "SNOMED-CT", "13645005", "COPD")

        with self.assertRaises(ValueError):
            self.export("copd")

        _, assessments = self.export("copd", post_fev1=2.1)
        self.assertEqual([case["diagnosis"]["code"] for case in assessments], ["13645005"])

    def test_export_requires_the_requested_number_of_qualifying_patients(self):
        with self.assertRaises(ValueError):
            self.export(expected_count=2)

    def test_sample_filter_keeps_resolved_bronchitis_and_excludes_unconfirmed_cancer(self):
        from synthea import filter_sample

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
        self.procedures.clear()
        self.observations.append(("2026-04-12T10:35:00Z", "p1", "e2", "2077-6", 96, "mmol/L"))
        with self.assertRaises(ValueError):
            self.export("cystic-fibrosis", spirometry=False)

        self.observations.append(("2026-05-12T10:35:00Z", "p1", "e1", "2077-6", 82, "mmol/L"))
        patients, assessments = self.export("cystic-fibrosis", spirometry=False)

        self.assertNotIn("diagnosis", patients[0])
        assessment = assessments[0]
        self.assertEqual(assessment["diagnosis"]["code"], "190905008")
        self.assertNotIn("spirometry", assessment)
        results = assessment["clinical_results"]
        self.assertEqual(set(results), {"sweat_chloride"})
        sweat_chloride = results["sweat_chloride"]
        self.assertTrue(sweat_chloride["category"])
        self.assertTrue(sweat_chloride["label"])
        self.assertEqual(sweat_chloride["value"], 82)
        self.assertEqual(sweat_chloride["unit"], "mmol/L")

    def test_lung_cancer_assessment_copies_chest_ct_and_positive_pathology(self):
        self.conditions[0] = (
            "2026-05-12", "", "p1", "e1", "SNOMED-CT", "254637007", "Non-small cell lung cancer"
        )
        self.procedures.clear()
        self.observations.extend([
            ("2026-05-12T10:35:00Z", "p1", "e1", "chest-ct",
             "Chest CT shows a spiculated right upper lobe mass.", ""),
            ("2026-05-12T10:36:00Z", "p1", "e1", "lung-pathology",
             "Lung biopsy confirms invasive adenocarcinoma.", ""),
        ])

        patients, assessments = self.export("lung-cancer", spirometry=False)

        self.assertEqual(set(patients[0]), {"id", "age", "gender", "history"})
        self.assertNotIn("254637007", json.dumps(patients))
        assessment = assessments[0]
        self.assertEqual(assessment["diagnosis"]["code"], "254637007")
        self.assertNotIn("spirometry", assessment)
        results = assessment["clinical_results"]
        self.assertEqual(set(results), {"chest_ct", "lung_pathology"})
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
