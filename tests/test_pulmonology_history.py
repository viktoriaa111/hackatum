import re
import unittest
from collections import defaultdict

from pulmonology_ds_creation.pulmonology_history import generate_histories, history_answers


DIAGNOSES = ("asthma", "copd", "acute-bronchitis", "cystic-fibrosis", "lung-cancer")
HISTORY_KEYS = ("complaint", "courses", "triggers", "impacts", "exposures", "associated")


def answers(history, topic):
    return tuple(entry["answer"] for entry in history[topic])


class PulmonologyHistoryTest(unittest.TestCase):
    def test_diagnoses_have_distinct_histories_with_complete_fields(self):
        minimum_ages = {"copd": 40, "lung-cancer": 50}
        for diagnosis in DIAGNOSES:
            with self.subTest(diagnosis=diagnosis):
                cases = generate_histories(diagnosis, 100, seed=12)
                self.assertEqual(len(cases), 100)
                unique = {tuple(answers(history, topic) for topic in HISTORY_KEYS) for _, history in cases}
                self.assertEqual(len(unique), 100)
                for age, history in cases:
                    self.assertEqual(tuple(history), HISTORY_KEYS)
                    for field in HISTORY_KEYS:
                        texts = answers(history, field)
                        self.assertTrue(all(value.strip() for value in texts))
                        self.assertGreaterEqual(len(set(texts)), 2)
                        self.assertEqual(history[field], history_answers(field, texts))
                    self.assertGreaterEqual(age, minimum_ages.get(diagnosis, 18))
                    self.assertLessEqual(age, 60)
                for field in HISTORY_KEYS:
                    values = {answers(history, field) for _, history in cases}
                    self.assertGreaterEqual(len(values), 3, field)

    def test_answer_ids_follow_category_and_position(self):
        self.assertEqual(history_answers("courses", ("First sentence.", "Next sentence.")), [
            {"id": "courses-1", "answer": "First sentence."},
            {"id": "courses-2", "answer": "Next sentence."},
        ])

    def test_seed_controls_sampling(self):
        cases = generate_histories("asthma", 10, seed=6)
        self.assertEqual(cases, generate_histories("asthma", 10, seed=6))
        self.assertNotEqual(cases, generate_histories("asthma", 10, seed=7))
        self.assertEqual(cases[:4], generate_histories("asthma", 4, seed=6))

    def test_small_cohorts_cover_multiple_presentations(self):
        for diagnosis in DIAGNOSES:
            with self.subTest(diagnosis=diagnosis):
                cases = generate_histories(diagnosis, 5, seed=12)
                self.assertGreaterEqual(len({answers(history, "complaint")[0] for _, history in cases}), 3)

    def test_each_presentation_has_varied_detailed_interview_answers(self):
        for diagnosis in DIAGNOSES:
            by_complaint = defaultdict(list)
            for _, history in generate_histories(diagnosis, 240, seed=12):
                by_complaint[answers(history, "complaint")[0]].append(history)

            for complaint, histories in by_complaint.items():
                with self.subTest(diagnosis=diagnosis, complaint=complaint):
                    for field, minimum_choices, minimum_words in (
                        ("courses", 8, 25),
                        ("triggers", 9, 15),
                        ("impacts", 9, 15),
                        ("exposures", 3, 9),
                        ("associated", 3, 9),
                    ):
                        values = {answers(history, field) for history in histories}
                        self.assertGreaterEqual(len(values), minimum_choices, field)
                        for value in values:
                            self.assertGreaterEqual(len(" ".join(value).split()), minimum_words, field)
                            self.assertGreaterEqual(len(set(value)), 2, (field, value))

    def test_patient_history_avoids_diagnosis_and_workup_vocabulary(self):
        spoilers = re.compile(
            r"\b(?:asthma|copd|bronchitis|cystic fibrosis|lung cancer|malignancy|"
            r"spirometry|bronchodilator|sweat chloride|biopsy|ct scan)\b",
            re.IGNORECASE,
        )
        for diagnosis in DIAGNOSES:
            with self.subTest(diagnosis=diagnosis):
                for _, history in generate_histories(diagnosis, 100, seed=12):
                    self.assertNotRegex(" ".join(text for topic in HISTORY_KEYS for text in answers(history, topic)), spoilers)

    def test_chief_complaints_and_triggers_overlap_across_labels(self):
        cases = {diagnosis: generate_histories(diagnosis, 100, seed=12) for diagnosis in DIAGNOSES}
        for field in ("complaint", "triggers"):
            values = {
                diagnosis: {answers(history, field)[0] for _, history in histories}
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
                    exposure = " ".join(answers(history, "exposures"))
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
