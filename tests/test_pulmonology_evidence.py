import unittest

from pulmonology_ds_creation import pulmonology_evidence as evidence


DIAGNOSES = {
    "asthma": "195967001",
    "copd": "13645005",
    "acute-bronchitis": "10509002",
    "cystic-fibrosis": "190905008",
    "lung-cancer": "254637007",
}


def observation(value, units=""):
    return {"value": str(value), "units": units}


class PulmonologyEvidenceTest(unittest.TestCase):
    def observations(self, diagnosis, diagnosis_code=None, seed=0):
        self.assertTrue(callable(getattr(evidence, "clinical_observations", None)))
        values = evidence.clinical_observations(
            diagnosis, diagnosis_code or DIAGNOSES[diagnosis], seed
        )
        return {
            code: observation(value, evidence.PANEL_FIELDS[code][2])
            for code, value in values.items()
        }

    def test_every_diagnosis_has_the_same_test_panel(self):
        expected_abnormal = {
            "asthma": {"spirometry"},
            "copd": {"spirometry"},
            "acute-bronchitis": set(),
            "cystic-fibrosis": {"sweat_chloride"},
            "lung-cancer": {"chest_ct", "lung_pathology"},
        }
        for diagnosis, code in DIAGNOSES.items():
            with self.subTest(diagnosis=diagnosis):
                results = evidence.checked_clinical_results(
                    self.observations(diagnosis), diagnosis, code
                )
                self.assertEqual(
                    {key: result["category"] for key, result in results.items()},
                    {
                        "spirometry": "procedure",
                        "temperature": "vital-signs",
                        "heart_rate": "vital-signs",
                        "respiratory_rate": "vital-signs",
                        "oxygen_saturation": "vital-signs",
                        "lung_exam": "exam",
                        "sweat_chloride": "laboratory",
                        "chest_ct": "imaging",
                        "lung_pathology": "pathology",
                    },
                )
                self.assertEqual(results["spirometry"]["unit"], "L")
                self.assertEqual(
                    {key for key, item in results.items() if item["status"] == "abnormal"},
                    expected_abnormal[diagnosis],
                )
                if diagnosis != "lung-cancer":
                    self.assertEqual(results["lung_pathology"]["status"], "not_indicated")
                if diagnosis == "cystic-fibrosis":
                    self.assertGreaterEqual(results["sweat_chloride"]["value"], 60)
                else:
                    self.assertLess(results["sweat_chloride"]["value"], 30)

    def test_seeded_values_keep_the_expected_spirometry_pattern(self):
        for diagnosis, code in DIAGNOSES.items():
            for seed in range(12):
                with self.subTest(diagnosis=diagnosis, seed=seed):
                    results = evidence.checked_clinical_results(
                        self.observations(diagnosis, seed=seed), diagnosis, code
                    )
                    pre = results["spirometry"]["value"]["pre_bronchodilator"]
                    post = results["spirometry"]["value"]["post_bronchodilator"]
                    if diagnosis == "asthma":
                        self.assertGreaterEqual(post["fev1_l"] - pre["fev1_l"], 0.20)
                        self.assertGreaterEqual(post["fev1_l"] / pre["fev1_l"], 1.12)
                    elif diagnosis == "copd":
                        self.assertLess(post["fev1_l"] / post["fvc_l"], 0.60)
                    else:
                        self.assertGreaterEqual(pre["fev1_l"] / pre["fvc_l"], 0.70)
                        self.assertGreaterEqual(post["fev1_l"] / post["fvc_l"], 0.70)
        self.assertEqual(self.observations("asthma", seed=42), self.observations("asthma", seed=42))
        self.assertNotEqual(
            self.observations("asthma", seed=42), self.observations("asthma", seed=43)
        )

    def test_missing_malformed_and_unexplained_findings_are_rejected(self):
        invalid_observations = (
            ("8310-5", observation("38", "Cel")),
            ("8310-5", observation("0", "Cel")),
            ("8867-4", observation("100", "/min")),
            ("8867-4", observation("86", "mmHg")),
            ("9279-1", observation("24", "/min")),
            ("59408-5", observation("94.9", "%")),
            ("59408-5", observation("100.1", "%")),
            ("20157-4", observation("4.5", "L")),
            ("20155-8", observation("NaN", "L")),
            ("19874-7", None),
            ("2077-6", observation("30", "mmol/L")),
            ("2077-6", observation("86", "mmol/L")),
            ("lung-exam", observation("")),
            ("lung-exam", observation("Focal crackles over the right lower lobe.")),
            ("chest-ct", observation("A 2.8 cm spiculated right upper lobe mass.")),
            ("lung-pathology", observation("Biopsy confirms adenocarcinoma.")),
        )
        baseline = self.observations("acute-bronchitis")
        for code, row in invalid_observations:
            with self.subTest(code=code, row=row), self.assertRaises(ValueError):
                observations = dict(baseline)
                if row is None:
                    del observations[code]
                else:
                    observations[code] = row
                evidence.checked_clinical_results(observations, "acute-bronchitis", "10509002")

    def test_bronchitis_accepts_sourced_nonfocal_rhonchi(self):
        observations = self.observations("acute-bronchitis")
        observations["lung-exam"] = observation(
            "Scattered rhonchi clear after coughing. No focal crackles or egophony."
        )
        result = evidence.checked_clinical_results(observations, "acute-bronchitis", "10509002")
        self.assertEqual(result["lung_exam"]["status"], "abnormal")
        self.assertEqual(result["lung_exam"]["value"], observations["lung-exam"]["value"])

    def test_chart_accepts_commas_removed_by_synthea_csv_export(self):
        diagnosis = "asthma"
        observations = self.observations(diagnosis)
        observations.update({
            "lung-exam": observation("Clear breath sounds bilaterally  with no focal crackles or egophony."),
            "chest-ct": observation("No focal consolidation  suspicious pulmonary lesion  or pleural effusion."),
        })

        results = evidence.checked_clinical_results(observations, diagnosis, DIAGNOSES[diagnosis])

        for field, code in (("lung_exam", "lung-exam"), ("chest_ct", "chest-ct")):
            self.assertEqual(results[field]["status"], "normal")
            self.assertEqual(results[field]["value"], observations[code]["value"])

    def test_normal_spirometry_rejects_a_substantial_fvc_response_or_drop(self):
        baseline = self.observations("acute-bronchitis")
        for changes in (
            {"20157-4": 2.7, "19876-2": 3.0, "20155-8": 2.7, "19874-7": 3.5},
            {"20157-4": 3.3, "19876-2": 4.0, "20155-8": 2.4, "19874-7": 3.0},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                observations = {
                    **baseline, **{code: observation(value, "L") for code, value in changes.items()}
                }
                evidence.checked_clinical_results(observations, "acute-bronchitis", "10509002")

    def test_cystic_fibrosis_requires_sweat_chloride_at_or_above_sixty(self):
        diagnosis = "cystic-fibrosis"
        baseline = self.observations(diagnosis)
        for value in (60, 160):
            with self.subTest(value=value):
                observations = {**baseline, "2077-6": observation(value, "mmol/L")}
                result = evidence.checked_clinical_results(observations, diagnosis, DIAGNOSES[diagnosis])
                self.assertEqual(
                    result["sweat_chloride"],
                    {
                        "category": "laboratory",
                        "label": "Sweat chloride",
                        "status": "abnormal",
                        "value": value,
                        "unit": "mmol/L",
                    },
                )
        for value, unit in (
            ("59.9", "mmol/L"),
            ("160.00000000000001", "mmol/L"),
            ("NaN", "mmol/L"),
            ("inf", "mmol/L"),
            ("elevated", "mmol/L"),
            ("88", "mg/dL"),
        ):
            with self.subTest(value=value, unit=unit), self.assertRaises(ValueError):
                observations = {**baseline, "2077-6": observation(value, unit)}
                evidence.checked_clinical_results(observations, diagnosis, DIAGNOSES[diagnosis])

    def test_lung_cancer_reports_ct_and_pathology_for_each_subtype(self):
        for code, pathology in (
            ("254637007", "CT-guided biopsy shows pulmonary adenocarcinoma."),
            ("424132000", "Biopsy confirms squamous cell carcinoma."),
            ("254632001", "Biopsy confirms small cell carcinoma."),
            ("67831000119107", "Biopsy confirms small-cell lung carcinoma."),
        ):
            with self.subTest(code=code):
                observations = self.observations("lung-cancer", code)
                observations["lung-pathology"] = observation(pathology)
                result = evidence.checked_clinical_results(observations, "lung-cancer", code)
                self.assertEqual(result["chest_ct"]["status"], "abnormal")
                self.assertEqual(
                    result["lung_pathology"],
                    {
                        "category": "pathology",
                        "label": "Lung pathology",
                        "status": "abnormal",
                        "value": pathology,
                    },
                )

    def test_lung_cancer_rejects_normal_or_negated_ct(self):
        baseline = self.observations("lung-cancer")
        for finding in ("", "No lung mass or suspicious pulmonary nodule.", "Normal chest CT."):
            with self.subTest(finding=finding), self.assertRaises(ValueError):
                observations = {**baseline, "chest-ct": observation(finding)}
                evidence.checked_clinical_results(observations, "lung-cancer", "254637007")

    def test_lung_cancer_requires_affirmative_pathology_matching_the_subtype(self):
        baseline = self.observations("lung-cancer")
        for code, pathology in (
            ("254637007", "Biopsy shows small cell carcinoma."),
            ("254632001", "Biopsy shows non-small cell carcinoma."),
            ("254632001", "Biopsy shows no evidence of small cell carcinoma."),
            ("254632001", "Biopsy sample is insufficient to exclude small cell carcinoma."),
            ("254632001", "Biopsy shows possible small cell carcinoma."),
            (
                "254632001",
                "Biopsy confirms small cell carcinoma. Pathology is negative for small cell carcinoma.",
            ),
            ("254637007", "Benign respiratory tissue."),
            ("254637007", "Specimen insufficient for histology."),
            ("999999999", "Biopsy confirms adenocarcinoma."),
        ):
            with self.subTest(code=code, pathology=pathology), self.assertRaises(ValueError):
                observations = {**baseline, "lung-pathology": observation(pathology)}
                evidence.checked_clinical_results(observations, "lung-cancer", code)


if __name__ == "__main__":
    unittest.main()
