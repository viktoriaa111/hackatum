import re
import unittest
from collections import defaultdict

from pulmonology_ds_creation.pulmonology_history import generate_histories


DIAGNOSES = ("asthma", "copd", "acute-bronchitis", "cystic-fibrosis", "lung-cancer")
HISTORY_KEYS = {
    "chief-complaint", "symptom-history", "triggers", "daily-impact",
    "exposure-history", "associated-symptoms",
}


class PulmonologyHistoryTest(unittest.TestCase):
    def test_diagnoses_have_distinct_histories_with_complete_fields(self):
        minimum_ages = {"copd": 40, "lung-cancer": 50}
        for diagnosis in DIAGNOSES:
            with self.subTest(diagnosis=diagnosis):
                cases = generate_histories(diagnosis, 100, seed=12)
                self.assertEqual(len(cases), 100)
                self.assertEqual(len({tuple(sorted(history.items())) for _, history in cases}), 100)
                for age, history in cases:
                    self.assertEqual(history.keys(), HISTORY_KEYS)
                    self.assertTrue(all(value.strip() for value in history.values()))
                    self.assertGreaterEqual(age, minimum_ages.get(diagnosis, 18))
                    self.assertLessEqual(age, 60)
                for field in HISTORY_KEYS:
                    values = {history[field] for _, history in cases}
                    self.assertGreaterEqual(len(values), 3, field)

    def test_seed_controls_sampling(self):
        cases = generate_histories("asthma", 10, seed=6)
        self.assertEqual(cases, generate_histories("asthma", 10, seed=6))
        self.assertNotEqual(cases, generate_histories("asthma", 10, seed=7))
        self.assertEqual(cases[:4], generate_histories("asthma", 4, seed=6))

    def test_small_cohorts_cover_multiple_presentations(self):
        for diagnosis in DIAGNOSES:
            with self.subTest(diagnosis=diagnosis):
                cases = generate_histories(diagnosis, 5, seed=12)
                self.assertGreaterEqual(len({history["chief-complaint"] for _, history in cases}), 3)

    def test_each_presentation_has_varied_detailed_interview_answers(self):
        for diagnosis in DIAGNOSES:
            by_complaint = defaultdict(list)
            for _, history in generate_histories(diagnosis, 240, seed=12):
                by_complaint[history["chief-complaint"]].append(history)

            for complaint, histories in by_complaint.items():
                with self.subTest(diagnosis=diagnosis, complaint=complaint):
                    for field, minimum_choices, minimum_words in (
                        ("symptom-history", 8, 25),
                        ("triggers", 9, 15),
                        ("daily-impact", 9, 15),
                        ("exposure-history", 3, 9),
                        ("associated-symptoms", 3, 9),
                    ):
                        values = {history[field] for history in histories}
                        self.assertGreaterEqual(len(values), minimum_choices, field)
                        for value in values:
                            self.assertGreaterEqual(len(value.split()), minimum_words, field)
                            answers = re.split(r"(?<=[.!?])\s+", value.strip())
                            self.assertGreaterEqual(len(set(answers)), 2, (field, value))

    def test_patient_history_avoids_diagnosis_and_workup_vocabulary(self):
        spoilers = re.compile(
            r"\b(?:asthma|copd|bronchitis|cystic fibrosis|lung cancer|malignancy|"
            r"spirometry|bronchodilator|sweat chloride|biopsy|ct scan)\b",
            re.IGNORECASE,
        )
        for diagnosis in DIAGNOSES:
            with self.subTest(diagnosis=diagnosis):
                for _, history in generate_histories(diagnosis, 100, seed=12):
                    self.assertNotRegex(" ".join(history.values()), spoilers)

    def test_chief_complaints_and_triggers_overlap_across_labels(self):
        cases = {diagnosis: generate_histories(diagnosis, 100, seed=12) for diagnosis in DIAGNOSES}
        for field in ("chief-complaint", "triggers"):
            values = {
                diagnosis: {history[field] for _, history in histories}
                for diagnosis, histories in cases.items()
            }
            for diagnosis in DIAGNOSES:
                with self.subTest(field=field, diagnosis=diagnosis):
                    self.assertTrue(any(
                        values[diagnosis] & values[other] for other in DIAGNOSES if other != diagnosis
                    ))

    def test_exposure_durations_fit_patient_age(self):
        for diagnosis in DIAGNOSES:
            with self.subTest(diagnosis=diagnosis):
                for age, history in generate_histories(diagnosis, 100, seed=12):
                    exposure = history["exposure-history"]
                    duration = re.search(r"for (\d+) years", exposure)
                    quit_time = re.search(r"quit (\d+) years ago", exposure)
                    if duration:
                        elapsed = int(duration[1]) + (int(quit_time[1]) if quit_time else 0)
                        self.assertGreaterEqual(age - elapsed, 16, exposure)

    def test_invalid_requests_report_why_they_cannot_be_met(self):
        self.assertEqual(generate_histories("asthma", 0, seed=6), [])
        with self.assertRaisesRegex(ValueError, "Unknown diagnosis"):
            generate_histories("unknown", 1, seed=6)
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            generate_histories("asthma", -1, seed=6)
        with self.assertRaisesRegex(ValueError, "unique histories"):
            generate_histories("asthma", 1_000_000, seed=6)


if __name__ == "__main__":
    unittest.main()
