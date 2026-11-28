"""Generate and validate the shared test panel for the Synthea teaching cases."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from random import Random


def _normalize_text(value):
    # Synthea's CSV exporter replaces commas and line breaks with spaces.
    return " ".join(value.replace(",", " ").casefold().split())


PANEL_FIELDS = {
    "20157-4": ("FEV1 before bronchodilator", "procedure", "L"),
    "19876-2": ("FVC before bronchodilator", "procedure", "L"),
    "20155-8": ("FEV1 after bronchodilator", "procedure", "L"),
    "19874-7": ("FVC after bronchodilator", "procedure", "L"),
    "8310-5": ("Temperature", "vital-signs", "Cel"),
    "8867-4": ("Heart rate", "vital-signs", "/min"),
    "9279-1": ("Respiratory rate", "vital-signs", "/min"),
    "59408-5": ("Oxygen saturation", "vital-signs", "%"),
    "lung-exam": ("Lung exam", "exam", ""),
    "2077-6": ("Sweat chloride", "laboratory", "mmol/L"),
    "chest-ct": ("Chest CT", "imaging", ""),
    "lung-pathology": ("Lung pathology", "pathology", ""),
}

_SPIROMETRY_CODES = {
    "pre_bronchodilator": {"fev1_l": "20157-4", "fvc_l": "19876-2"},
    "post_bronchodilator": {"fev1_l": "20155-8", "fvc_l": "19874-7"},
}
_VITAL_SIGNS = {
    "temperature": ("8310-5", Decimal("36"), Decimal("37.9")),
    "heart_rate": ("8867-4", 60, 99),
    "respiratory_rate": ("9279-1", 12, 20),
    "oxygen_saturation": ("59408-5", 95, 100),
}

_DIAGNOSES = frozenset({"asthma", "copd", "acute-bronchitis", "cystic-fibrosis", "lung-cancer"})
_NSCLC_CODES = frozenset({"254637007", "424132000", "425048006", "422968005", "423121009"})
_SCLC_CODES = frozenset({
    "254632001", "67811000119102", "67821000119109", "67831000119107", "67841000119103",
})
LUNG_CANCER_CODES = _NSCLC_CODES | _SCLC_CODES

_NORMAL_LUNG_EXAM = "Clear breath sounds bilaterally, with no focal crackles or egophony."
_NORMAL_LUNG_EXAMS = frozenset(
    _normalize_text(finding) for finding in (
        _NORMAL_LUNG_EXAM,
        "Clear to auscultation without focal crackles.",
        "Equal air entry on both sides, with no focal crackles or increased fremitus.",
    )
)
_BRONCHITIS_RHONCHI = "scattered rhonchi clear after coughing. no focal crackles or egophony."
_NORMAL_CHEST_CT = "No focal consolidation, suspicious pulmonary lesion, or pleural effusion."
_PATHOLOGY_NOT_INDICATED = "Not indicated in this scenario."
_PATHOLOGY_SUBTYPE = re.compile(
    r"\b(?:(?P<nsclc>non\s+small\s+cell|nsclc|adenocarcinoma|squamous\s+cell\s+carcinoma)"
    r"|(?P<sclc>sclc|small\s+cell\s+(?:(?:lung|neuroendocrine)\s+)?carcinoma"
    r"|small\s+cell\s+lung\s+cancer))\b"
)
_POSITIVE_PATHOLOGY = re.compile(
    r"\b(?:biopsy|histology|pathology|specimen)\b.*?\b(?:shows?|confirms?|reveals?|demonstrates?)\b"
)
_CT_LESION = re.compile(r"\b(?:mass|nodule)\b")
_NONAFFIRMATIVE = re.compile(
    r"\b(?:no|not|absent|negative|without|exclude[ds]?|rule[ds]? out|possible|suspicion of|"
    r"indeterminate|insufficient|inadequate|equivocal|unclear|uncertain)\b"
)
_FINDING_BREAK = re.compile(r"[.!?;](?:\s+|$)")


def clinical_observations(diagnosis: str, subtype_code: str, seed: int) -> dict[str, float | str]:
    """Build plausible findings for a stable outpatient teaching scenario."""
    if diagnosis not in _DIAGNOSES:
        raise ValueError(f"unsupported pulmonology diagnosis {diagnosis!r}")

    rng = Random(seed)
    # Keep the paired measurements coherent after Synthea rounds the CSV to one decimal.
    pre_fvc = rng.uniform(3.0, 4.1)
    pre_ratio, fev1_gain = (0.80, 0.05)
    if diagnosis == "asthma":
        pre_ratio, fev1_gain = (0.64, 0.55)
    elif diagnosis == "copd":
        pre_ratio, fev1_gain = (0.50, 0.10)
    pre_fev1 = pre_fvc * pre_ratio
    sweat_chloride = rng.randint(65, 98) if diagnosis == "cystic-fibrosis" else rng.randint(12, 26)
    values = {
        "20157-4": round(pre_fev1, 1),
        "19876-2": round(pre_fvc, 1),
        "20155-8": round(pre_fev1 + fev1_gain, 1),
        "19874-7": round(pre_fvc + 0.10, 1),
        "8310-5": round(rng.uniform(36.5, 37.3), 1),
        "8867-4": rng.randint(66, 92),
        "9279-1": rng.randint(13, 19),
        "59408-5": rng.randint(96, 99),
        "lung-exam": _NORMAL_LUNG_EXAM,
        "2077-6": sweat_chloride,
        "chest-ct": _NORMAL_CHEST_CT,
        "lung-pathology": _PATHOLOGY_NOT_INDICATED,
    }
    if diagnosis == "lung-cancer":
        if _cancer_subtype(subtype_code) == "sclc":
            values["chest-ct"] = "A left hilar mass narrows the left main bronchus."
            values["lung-pathology"] = "Bronchoscopic biopsy shows small cell carcinoma."
        else:
            values["chest-ct"] = "A spiculated solid nodule is present in the right upper lobe."
            values["lung-pathology"] = "CT-guided biopsy shows invasive non-small cell carcinoma."
    return values


def _cancer_subtype(diagnosis_code):
    if diagnosis_code not in LUNG_CANCER_CODES:
        raise ValueError(f"unknown lung cancer diagnosis code {diagnosis_code}")
    return "nsclc" if diagnosis_code in _NSCLC_CODES else "sclc"


def _read_observation(observations, code):
    label, _, unit = PANEL_FIELDS[code]
    row = observations.get(code) or {}
    raw = row.get("value")
    value = "" if raw is None else str(raw).strip()
    if not value:
        raise ValueError(f"missing {label} observation ({code})")
    if row.get("units") != unit:
        raise ValueError(f"unexpected units for {label} ({code})")
    return value


def _number(value, label):
    try:
        number = Decimal(value)
    except InvalidOperation as error:
        raise ValueError(f"invalid {label} value") from error
    if not number.is_finite():
        raise ValueError(f"invalid {label} value")
    return number


def _checked_spirometry(values, diagnosis):
    spirometry = {}
    for phase, fields in _SPIROMETRY_CODES.items():
        volumes = {
            field: _number(values[code], PANEL_FIELDS[code][0]) for field, code in fields.items()
        }
        if not Decimal("0.2") <= volumes["fev1_l"] <= volumes["fvc_l"] <= Decimal("8"):
            raise ValueError(f"invalid spirometry volumes for {phase}")
        spirometry[phase] = volumes

    pre = spirometry["pre_bronchodilator"]
    post = spirometry["post_bronchodilator"]
    changes = {field: post[field] - pre[field] for field in pre}
    substantial_changes = {
        field for field, change in changes.items()
        if abs(change) >= Decimal("0.20") and abs(change) >= pre[field] * Decimal("0.12")
    }
    if any(changes[field] < 0 for field in substantial_changes):
        raise ValueError("spirometry has an unexpected drop after bronchodilator")

    pre_ratio = pre["fev1_l"] / pre["fvc_l"]
    post_ratio = post["fev1_l"] / post["fvc_l"]
    status = "abnormal"
    if diagnosis == "asthma":
        if "fev1_l" not in substantial_changes:
            raise ValueError("asthma requires an FEV1 response of at least 0.20 L and 12%")
    elif diagnosis == "copd":
        if pre_ratio >= Decimal("0.70") or post_ratio >= Decimal("0.60"):
            raise ValueError("the focused COPD cohort requires post-bronchodilator FEV1/FVC below 0.60")
    else:
        if substantial_changes or min(pre_ratio, post_ratio) < Decimal("0.70"):
            raise ValueError(f"unexpected spirometry abnormality for {diagnosis}")
        status = "normal"

    return {
        "category": "procedure",
        "label": "Spirometry",
        "status": status,
        "unit": "L",
        "value": {
            phase: {field: float(value) for field, value in fields.items()}
            for phase, fields in spirometry.items()
        },
    }


def _result(code, value, status="normal"):
    label, category, unit = PANEL_FIELDS[code]
    result = {"category": category, "label": label, "status": status, "value": value}
    if unit:
        result["unit"] = unit
    return result


def _check_lung_pathology(pathology, diagnosis_code):
    expected = _cancer_subtype(diagnosis_code)
    normalized = re.sub(r"[-\u2010-\u2015]", " ", _normalize_text(pathology))
    reported_subtypes = set()
    confirmed = False
    for finding in _FINDING_BREAK.split(normalized):
        for match in _PATHOLOGY_SUBTYPE.finditer(finding):
            reported_subtypes.add(match.lastgroup)
            if _NONAFFIRMATIVE.search(finding):
                raise ValueError(f"lung pathology is inconsistent with diagnosis code {diagnosis_code}")
            if _POSITIVE_PATHOLOGY.search(finding[:match.start()]):
                confirmed = True
    if reported_subtypes != {expected} or not confirmed:
        raise ValueError(f"lung pathology is inconsistent with diagnosis code {diagnosis_code}")


def checked_clinical_results(observations, diagnosis, diagnosis_code):
    """Return the visit's complete panel after checking its teaching scenario."""
    if diagnosis not in _DIAGNOSES:
        raise ValueError(f"unsupported pulmonology diagnosis {diagnosis!r}")
    values = {code: _read_observation(observations, code) for code in PANEL_FIELDS}
    results = {"spirometry": _checked_spirometry(values, diagnosis)}
    for field, (code, minimum, maximum) in _VITAL_SIGNS.items():
        label = PANEL_FIELDS[code][0]
        number = _number(values[code], label)
        if not minimum <= number <= maximum:
            raise ValueError(f"{label} falls outside the teaching cohort range")
        results[field] = _result(code, float(number))

    lung_exam = values["lung-exam"]
    normalized_exam = _normalize_text(lung_exam)
    if normalized_exam in _NORMAL_LUNG_EXAMS:
        results["lung_exam"] = _result("lung-exam", lung_exam)
    elif diagnosis == "acute-bronchitis" and normalized_exam == _BRONCHITIS_RHONCHI:
        results["lung_exam"] = _result("lung-exam", lung_exam, "abnormal")
    else:
        raise ValueError(f"unexpected lung exam finding for {diagnosis}")

    chloride = _number(values["2077-6"], PANEL_FIELDS["2077-6"][0])
    if diagnosis == "cystic-fibrosis":
        if not 60 <= chloride <= 160:
            raise ValueError("sweat chloride must be between 60 and 160 mmol/L for cystic fibrosis")
        results["sweat_chloride"] = _result("2077-6", float(chloride), "abnormal")
    else:
        if not 0 < chloride < 30:
            raise ValueError(f"unexpected sweat chloride result for {diagnosis}")
        results["sweat_chloride"] = _result("2077-6", float(chloride))

    chest_ct, pathology = values["chest-ct"], values["lung-pathology"]
    if diagnosis == "lung-cancer":
        if not any(
            _CT_LESION.search(finding) and not _NONAFFIRMATIVE.search(finding)
            for finding in _FINDING_BREAK.split(_normalize_text(chest_ct))
        ):
            raise ValueError("lung cancer requires a chest CT lesion")
        _check_lung_pathology(pathology, diagnosis_code)
        results["chest_ct"] = _result("chest-ct", chest_ct, "abnormal")
        results["lung_pathology"] = _result("lung-pathology", pathology, "abnormal")
    else:
        if _normalize_text(chest_ct) != _normalize_text(_NORMAL_CHEST_CT):
            raise ValueError(f"unexpected chest CT finding for {diagnosis}")
        if _normalize_text(pathology) != _normalize_text(_PATHOLOGY_NOT_INDICATED):
            raise ValueError(f"lung pathology is not indicated for {diagnosis}")
        results["chest_ct"] = _result("chest-ct", chest_ct)
        results["lung_pathology"] = _result("lung-pathology", pathology, "not_indicated")
    return results
