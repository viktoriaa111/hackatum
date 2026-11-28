import csv
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from pulmonology_ds_creation.pulmonology_context import generate_hard_context
from pulmonology_ds_creation.pulmonology_evidence import PANEL_FIELDS, clinical_observations
from pulmonology_ds_creation.pulmonology_history import history_answers
from pulmonology_ds_creation.pulmonology_modules import HARD_CONTEXT_CODES, build_inputs, encode_interview_answers
from pulmonology_ds_creation.synthea import export_cases


HISTORY = {
    topic: history_answers(topic, texts)
    for topic, texts in {
        "complaint": ("My chest feels tight when I run.", "I get winded when I try to run."),
        "courses": ("I have had episodes of wheezing this month.", "They settle after I rest."),
        "triggers": ("Running makes it worse.", "It happens sooner if the air is cold."),
        "impacts": ("I stop and rest when walking uphill.", "I can keep going once I catch my breath."),
        "exposures": ("I have never smoked.", "Nobody smokes inside my home."),
        "associated": ("I also have a dry cough.", "I do not bring up any phlegm."),
    }.items()
}


class PulmonologyExportTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.csv_dir = Path(temporary.name) / "csv"
        self.csv_dir.mkdir()
        self.patients = [("p1", "1988-06-18", "", "F")]
        self.encounters = [
            ("e1", "2026-05-12T10:30:00Z", "p1", "outpatient", "195967001"),
            ("e2", "2026-04-12T10:30:00Z", "p1", "wellness", ""),
        ]
        self.conditions = [
            ("2026-05-12", "", "p1", "e1", "SNOMED-CT", "195967001", "Asthma"),
            ("2026-05-12", "", "p1", "e1", "SNOMED-CT", "44054006", "Diabetes mellitus type 2"),
        ]
        self.procedures = [
            ("2026-05-12T10:35:00Z", "p1", "e1", "127783003", "Spirometry"),
        ]
        self.observations = [
            ("2026-05-12T10:30:00Z", "p1", "e1", code, encode_interview_answers(value), "")
            for code, value in HISTORY.items()
        ]
        self.hard_answers = generate_hard_context("asthma", HISTORY, seed=3)
        self.observations.extend(
            ("2026-05-12T10:30:00Z", "p1", "e1", code, encode_interview_answers(self.hard_answers[topic]), "")
            for code, topic in HARD_CONTEXT_CODES.items()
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
        self.write_csv("encounters.csv", "Id,START,PATIENT,ENCOUNTERCLASS,REASONCODE", self.encounters)
        self.write_csv(
            "conditions.csv", "START,STOP,PATIENT,ENCOUNTER,SYSTEM,CODE,DESCRIPTION", self.conditions
        )
        self.write_csv("procedures.csv", "START,PATIENT,ENCOUNTER,CODE,DESCRIPTION", self.procedures)
        self.write_csv(
            "observations.csv", "DATE,PATIENT,ENCOUNTER,CODE,VALUE,UNITS", observations,
        )
        return export_cases(self.csv_dir, diagnosis, expected_count)

    def test_patient_view_contains_sourced_history_and_encounter_without_diagnosis(self):
        patients, assessments, context = self.export()

        self.assertEqual(patients, [{
            "id": "p1",
            "age": 37,
            "gender": "F",
            "history": HISTORY,
            "synthea_context": {
                "encounter": {"id": "e1", "start": "2026-05-12T10:30:00Z", "class": "outpatient"},
            },
            "past_symptoms": [],
            "chart_history": [],
        }])
        self.assertNotIn("hard_answers", assessments[0])
        self.assertEqual(context, [{"id": "p1", "hard_answers": self.hard_answers}])

    def test_patient_history_uses_optional_imaging_and_symptom_exports_alongside_providers(self):
        self.write_csv("providers.csv", "Id,NAME,SPECIALITY", [("pr1", "Example Provider", "GENERAL PRACTICE")])
        self.write_csv("imaging_studies.csv", "Id,DATE,PATIENT,ENCOUNTER,MODALITY_DESCRIPTION,BODYSITE_DESCRIPTION", [
            ("img1", "2026-04-12T10:45:00Z", "p1", "e2", "X-ray", "Chest"),
        ])
        symptoms_dir = self.csv_dir.parent / "symptoms" / "csv"
        symptoms_dir.mkdir(parents=True)
        (symptoms_dir / "symptoms.csv").write_text(
            "PATIENT,AGE_BEGIN,PATHOLOGY,SYMPTOMS\np1,35,Sinusitis,headache:40;runny_nose:20\n",
            encoding="utf-8",
        )

        patients, _, _ = self.export()

        self.assertEqual(patients[0]["past_symptoms"], [{"age": 35, "symptoms": ["headache", "runny nose"]}])
        self.assertEqual(patients[0]["chart_history"], [{
            "topic": "prior_exam", "date": "2026-04-12", "detail": "X-ray Chest",
            "source": {"table": "imaging_studies", "encounter_id": "e2", "code": None},
        }])

    def test_context_uses_latest_recognized_vaccine_per_group_on_or_before_visit(self):
        self.encounters.extend([
            ("e3", "2025-11-01T09:00:00Z", "p1", "wellness", ""),
            ("e4", "2026-05-12T09:00:00Z", "p2", "wellness", ""),
        ])
        self.write_csv("immunizations.csv", "DATE,PATIENT,ENCOUNTER,CODE,DESCRIPTION,BASE_COST", [
            ("2026-05-12T10:31:00Z", "p1", "e1", "140", "Future influenza shot", ""),
            ("2026-04-12T11:30:00+01:00", "p1", "e2", "140", "Influenza", ""),
            ("2025-11-01T09:00:00Z", "p1", "e3", "140", "Older influenza shot", ""),
            ("2026-05-12T10:30:00Z", "p1", "e1", "208", "COVID-19 vaccine", ""),
            ("2026-04-12T10:30:00Z", "p1", "e2", "113", "Td without pertussis", ""),
            ("2026-05-12T09:00:00Z", "p2", "e4", "133", "Other patient's pneumococcal shot", ""),
            ("2026-05-12T09:00:00Z", "p1", "e4", "115", "Encounter belongs to a different patient", ""),
        ])
        patients, _, _ = self.export()
        self.assertEqual(patients[0]["synthea_context"]["respiratory_immunizations"], {
            "influenza": {"system": "CVX", "code": "140", "date": "2026-04-12T10:30:00Z", "encounter_id": "e2"},
            "covid_19": {"system": "CVX", "code": "208", "date": "2026-05-12T10:30:00Z", "encounter_id": "e1"},
        })

    def test_each_category_has_unique_easy_ids_and_exactly_one_hard_reply_per_id(self):
        patients, _, context = self.export()
        history = patients[0]["history"]
        paired = context[0].get("hard_answers")
        self.assertEqual(set(history), {"complaint", "courses", "triggers", "impacts", "exposures", "associated"})
        self.assertEqual(history.keys(), paired.keys())
        for topic, entries in history.items():
            ids = [entry["id"] for entry in entries]
            self.assertGreaterEqual(len(set(ids)), 2)
            self.assertEqual(ids, [reply["history_answer_id"] for reply in paired[topic]])

    def test_pair_references_survive_reordered_replies(self):
        reordered = list(reversed(self.hard_answers["triggers"]))
        self.observations = [
            (recorded, patient, visit, code, encode_interview_answers(reordered), units)
            if code == "hard-context-triggers" else (recorded, patient, visit, code, value, units)
            for recorded, patient, visit, code, value, units in self.observations
        ]
        _, _, context = self.export()
        self.assertEqual(context[0]["hard_answers"]["triggers"], reordered)

    def test_interview_punctuation_survives_synthea_csv(self):
        story = history_answers("courses", ('After a cold, I heard a “whistle”.', 'It eased when I rested.'))
        with patch("pulmonology_ds_creation.pulmonology_modules.generate_histories",
                   return_value=[(37, {**HISTORY, "courses": story})]):
            module, _ = build_inputs("asthma", 1, 42, date(2026, 11, 28))
        observation_values = {
            code: module["states"][f"Case_0_Set_{code}"]["value"].replace(",", " ")
            for code in (*HARD_CONTEXT_CODES, "courses")
        }
        self.observations = [
            (recorded, patient, visit, code, observation_values.get(code, value), units)
            for recorded, patient, visit, code, value, units in self.observations
        ]
        patients, _, _ = self.export()
        self.assertEqual(patients[0]["history"]["courses"], story)

    def test_case_shares_history_but_loads_hard_answers_only_in_hard_mode(self):
        patients, _, context = self.export()
        for filename, cases in (("patients.json", patients), ("hard_context.json", context)):
            (self.csv_dir / filename).write_text(json.dumps({"cases": cases}), encoding="utf-8")
        whole_case = [
            sys.executable, "-B", "-m", "pulmonology_ds_creation", "case", "--patient", "p1",
            "--data-dir", str(self.csv_dir),
        ]
        hard_case = json.loads(subprocess.check_output([*whole_case, "--difficulty", "hard"], text=True))
        self.assertEqual(hard_case, {**patients[0], "hard_answers": self.hard_answers})
        command = [*whole_case, "--topic", "courses"]
        easy = json.loads(subprocess.check_output(command, text=True))
        hard = json.loads(subprocess.check_output([*command, "--difficulty", "hard"], text=True))
        self.assertEqual(easy, {"topic": "courses", "history": {"courses": HISTORY["courses"]}})
        self.assertEqual(hard.pop("hard_answers"), {"courses": self.hard_answers["courses"]})
        self.assertEqual(easy, hard)
        old_topic = json.loads(subprocess.check_output([*whole_case, "--topic", "symptom_history"], text=True))
        self.assertEqual(old_topic, easy)
        (self.csv_dir / "hard_context.json").write_text("invalid JSON", encoding="utf-8")
        self.assertEqual(json.loads(subprocess.check_output(command, text=True)), easy)

    def test_previous_cohort_topic_keeps_legacy_interview_format(self):
        patient = {"id": "p1", "history": {"symptom_history": "I cough at night. It started three weeks ago."}}
        context = {"id": "p1", "answers": {"symptom_history": ["I thought it was my routine."]}}
        for filename, case in (("patients.json", patient), ("hard_context.json", context)):
            (self.csv_dir / filename).write_text(json.dumps({"cases": [case]}), encoding="utf-8")
        command = [
            sys.executable, "-B", "-m", "pulmonology_ds_creation", "case", "--patient", "p1",
            "--topic", "courses", "--data-dir", str(self.csv_dir), "--difficulty", "hard",
        ]
        self.assertEqual(json.loads(subprocess.check_output(command, text=True)), {
            "topic": "symptom_history", "answer": "I cough at night.",
            "follow_up_answers": ["It started three weeks ago."],
            "hard_only_answers": ["I thought it was my routine."],
        })

    def test_hard_context_requires_the_same_encounter(self):
        self.observations = [
            ("2026-04-12T10:30:00Z", "p1", "e2", code, value, units)
            if code == "hard-context-triggers" else (recorded, patient, visit, code, value, units)
            for recorded, patient, visit, code, value, units in self.observations
        ]
        with self.assertRaisesRegex(ValueError, "required interview and chart field"):
            self.export()

    def test_export_rejects_a_topic_with_only_one_accurate_answer(self):
        self.observations = [
            (recorded, patient, visit, code, encode_interview_answers(HISTORY["complaint"][:1]), units)
            if code == "complaint" else (recorded, patient, visit, code, value, units)
            for recorded, patient, visit, code, value, units in self.observations
        ]
        with self.assertRaisesRegex(ValueError, "complaint.*at least two"):
            self.export()

    def test_export_rejects_missing_duplicate_or_cross_category_hard_references(self):
        initial_observations = self.observations.copy()
        first, second = self.hard_answers["triggers"]
        for incorrect_id in ("triggers-3", first["history_answer_id"], "courses-2"):
            with self.subTest(incorrect_id=incorrect_id):
                replacement = encode_interview_answers([first, {**second, "history_answer_id": incorrect_id}])
                self.observations = [
                    (recorded, patient, visit, code, replacement if code == "hard-context-triggers" else value, units)
                    for recorded, patient, visit, code, value, units in initial_observations
                ]
                with self.assertRaisesRegex(ValueError, "triggers.*accurate answer ID"):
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
            row for row in self.observations if row[3] != "complaint"
        ]
        self.observations.extend([
            ("2026-04-12T10:30:00Z", "p1", "e2", "complaint", encode_interview_answers(HISTORY["complaint"]), ""),
            ("2026-05-12T10:30:00Z", "p2", "e1", "complaint", encode_interview_answers(HISTORY["complaint"]), ""),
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

        self.assertEqual(set(patients[0]), {
            "id", "age", "gender", "history", "synthea_context", "past_symptoms", "chart_history",
        })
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
