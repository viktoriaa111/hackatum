import unittest

from pulmonology.evidence import checked_clinical_results


def observation(value, units=""):
    return {"value": value, "units": units}


class PulmonologyEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.bronchitis = {
            "8310-5": observation("37.4", "Cel"),
            "8867-4": observation("86", "/min"),
            "9279-1": observation("18", "/min"),
            "59408-5": observation("95", "%"),
            "lung-exam": observation("Clear to auscultation without focal crackles."),
        }
        self.cancer = {"chest-ct": observation("A 2.8 cm spiculated right upper lobe mass.")}

    def test_bronchitis_reports_sourced_vital_signs_and_exam(self):
        self.assertEqual(
            checked_clinical_results(self.bronchitis, "acute-bronchitis", "10509002"),
            {
                "temperature": {
                    "category": "vital-signs", "label": "Temperature", "value": 37.4, "unit": "Cel"
                },
                "heart_rate": {
                    "category": "vital-signs", "label": "Heart rate", "value": 86, "unit": "/min"
                },
                "respiratory_rate": {
                    "category": "vital-signs", "label": "Respiratory rate", "value": 18, "unit": "/min"
                },
                "oxygen_saturation": {
                    "category": "vital-signs", "label": "Oxygen saturation", "value": 95, "unit": "%"
                },
                "lung_exam": {
                    "category": "exam",
                    "label": "Lung exam",
                    "value": "Clear to auscultation without focal crackles.",
                },
            },
        )

    def test_bronchitis_rejects_invalid_or_missing_findings(self):
        invalid_observations = (
            ("8310-5", observation("38", "Cel")),
            ("8310-5", observation("0", "Cel")),
            ("8867-4", observation("100", "/min")),
            ("8867-4", observation("86", "mmHg")),
            ("9279-1", observation("24", "/min")),
            ("59408-5", observation("94.9", "%")),
            ("59408-5", observation("100.1", "%")),
            ("lung-exam", observation("   ")),
            ("lung-exam", None),
        )
        for code, row in invalid_observations:
            with self.subTest(code=code, row=row):
                observations = dict(self.bronchitis)
                if row is None:
                    del observations[code]
                else:
                    observations[code] = row
                with self.assertRaises(ValueError):
                    checked_clinical_results(observations, "acute-bronchitis", "10509002")

    def test_cystic_fibrosis_reports_sweat_chloride_at_both_limits(self):
        for value in (60, 160):
            with self.subTest(value=value):
                self.assertEqual(
                    checked_clinical_results(
                        {"2077-6": observation(str(value), "mmol/L")},
                        "cystic-fibrosis",
                        "190905008",
                    ),
                    {
                        "sweat_chloride": {
                            "category": "laboratory",
                            "label": "Sweat chloride",
                            "value": value,
                            "unit": "mmol/L",
                        }
                    },
                )

    def test_cystic_fibrosis_rejects_invalid_sweat_chloride(self):
        for value, unit in (
            ("59.9", "mmol/L"),
            ("160.00000000000001", "mmol/L"),
            ("NaN", "mmol/L"),
            ("inf", "mmol/L"),
            ("elevated", "mmol/L"),
            ("88", "mg/dL"),
        ):
            with self.subTest(value=value, unit=unit), self.assertRaises(ValueError):
                checked_clinical_results(
                    {"2077-6": observation(value, unit)}, "cystic-fibrosis", "190905008"
                )

    def test_lung_cancer_reports_ct_and_pathology_for_each_subtype(self):
        for code, pathology in (
            ("254637007", "CT-guided biopsy shows pulmonary adenocarcinoma."),
            ("424132000", "Biopsy confirms squamous cell carcinoma."),
            ("254632001", "Biopsy confirms small cell carcinoma."),
            ("67831000119107", "Biopsy confirms small-cell lung carcinoma."),
        ):
            with self.subTest(code=code):
                self.assertEqual(
                    checked_clinical_results(
                        {**self.cancer, "lung-pathology": observation(pathology)},
                        "lung-cancer",
                        code,
                    ),
                    {
                        "chest_ct": {
                            "category": "imaging",
                            "label": "Chest CT",
                            "value": "A 2.8 cm spiculated right upper lobe mass.",
                        },
                        "lung_pathology": {
                            "category": "pathology", "label": "Lung pathology", "value": pathology
                        },
                    },
                )

    def test_lung_cancer_requires_pathology_consistent_with_the_diagnosis_code(self):
        for code, pathology in (
            ("254637007", "Biopsy shows small cell carcinoma."),
            ("254632001", "Biopsy shows non-small cell carcinoma."),
            ("254632001", "Biopsy shows no evidence of small cell carcinoma."),
            ("254637007", "Benign respiratory tissue."),
            ("254637007", "Specimen insufficient for histology."),
            ("999999999", "Biopsy confirms adenocarcinoma."),
        ):
            with self.subTest(code=code, pathology=pathology), self.assertRaises(ValueError):
                checked_clinical_results(
                    {**self.cancer, "lung-pathology": observation(pathology)}, "lung-cancer", code
                )

    def test_lung_cancer_requires_a_ct_finding(self):
        with self.assertRaises(ValueError):
            checked_clinical_results(
                {"lung-pathology": observation("Biopsy confirms adenocarcinoma.")},
                "lung-cancer",
                "254637007",
            )


if __name__ == "__main__":
    unittest.main()
