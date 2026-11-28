import unittest
from datetime import date

from pulmonology_ds_creation.pulmonology_modules import DIAGNOSIS_CODES, build_inputs


class PulmonologyModuleTest(unittest.TestCase):
    def test_fixed_record_names_are_synthetic_distinct_and_reproducible(self):
        reference = date(2026, 11, 28)
        cohort_names = set()

        for seed, disease in enumerate(DIAGNOSIS_CODES, 42):
            with self.subTest(disease=disease):
                _, first = build_inputs(disease, 1, seed, reference)
                _, more = build_inputs(disease, 10, seed, reference)
                self.assertEqual(first["records"][0], more["records"][0])
                names = {
                    (seed_data["givenName"], seed_data["familyName"])
                    for record in more["records"]
                    for seed_data in record["seeds"]
                }
                self.assertEqual(len(names), 10)
                for given_name, family_name in names:
                    self.assertNotEqual(given_name, "Sample")
                    self.assertFalse(family_name.startswith("Patient"))
                    self.assertTrue(given_name and family_name)
                first_seed = first["records"][0]["seeds"][0]
                cohort_names.add((first_seed["givenName"], first_seed["familyName"]))

        self.assertEqual(len(cohort_names), len(DIAGNOSIS_CODES))
