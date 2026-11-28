import unittest

from pulmonology_ds_creation.longitudinal import patient_history
from pulmonology_ds_creation.synthea import historical_symptoms


class LongitudinalHistoryTest(unittest.TestCase):
    def test_record_uses_only_this_patients_pre_visit_events_and_hides_case_diagnosis(self):
        def condition(encounter, start, code, *, stop="", patient="p"):
            return {
                "patient": patient, "encounter": encounter, "start": start, "stop": stop,
                "code": code, "description": code,
            }

        tables = {
            "conditions": [
                condition("e1", "2024-03-01", "resolved", stop="2024-04-01"),
                condition("e2", "2024-05-01", "resolved", stop="2024-06-01"),
                condition("e2", "2024-05-01", "resolved", stop="2024-06-01"),
                condition("e3", "2024-08-01", "ongoing", stop="2026-01-01"),
                condition("e4", "2024-07-01", "hidden"),
                condition("e5", "2025-03-01", "same-date"),
                condition("e6", "2025-03-02", "future"),
                condition("e7", "2024-01-01", "other-patient", patient="other"),
            ],
            "observations": [
                {"patient": "p", "encounter": visit, "date": timestamp, "code": "flow", "category": "exam",
                 "description": "Peak flow", "type": "numeric", "value": value, "units": "L/min"}
                for visit, timestamp, value in [
                    ("e1", "2024-03-01T14:00:00Z", "315"),
                    ("e4", "2024-07-01T14:00:00Z", "430"),
                    ("current", "2025-03-01T12:00:00Z", "410"),
                    ("e6", "2025-03-02T12:00:00Z", "485"),
                ]
            ],
        }
        history = patient_history(tables, "p", "current", "2025-03-01T12:00:00Z", {"hidden"}, set())
        self.assertEqual(len(history), 3)
        self.assertEqual([(row["detail"], row["topic"]) for row in history[:2]],
                         [("ongoing", "ongoing_condition"), ("resolved", "past_illness")])
        self.assertEqual(history[1]["documented_visits"], 2)
        self.assertEqual(history[1]["prior_dates"], ["2024-05-01", "2024-03-01"])
        prior_result = next(row for row in history if row["topic"] == "prior_result")
        self.assertEqual(prior_result["result"], "315 L/min")
        self.assertEqual(prior_result["source"]["encounter_id"], "e1")

    def test_symptoms_do_not_reveal_current_or_post_visit_events(self):
        rows = [
            {"age_begin": "40", "pathology": "Sinusitis", "symptoms": "runny_nose:20:30;headache:40"},
            {"age_begin": "41", "pathology": "Sinusitis", "symptoms": "same_age:20"},
            {"age_begin": "42", "pathology": "Sinusitis", "symptoms": "future:20"},
            {"age_begin": "30", "pathology": "Asthma", "symptoms": "wheeze:50"},
        ]
        self.assertEqual(historical_symptoms(rows, 41, "asthma"), [
            {"age": 40, "symptoms": ["headache", "runny nose"]},
        ])
