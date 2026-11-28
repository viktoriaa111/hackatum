"""Validate clinical observations for the custom Synthea teaching cases."""

import re
from decimal import Decimal, InvalidOperation


CLINICAL_FIELDS = {
    "acute-bronchitis": {
        "8310-5": ("temperature", "Temperature", "vital-signs", "Cel"),
        "8867-4": ("heart_rate", "Heart rate", "vital-signs", "/min"),
        "9279-1": ("respiratory_rate", "Respiratory rate", "vital-signs", "/min"),
        "59408-5": ("oxygen_saturation", "Oxygen saturation", "vital-signs", "%"),
        "lung-exam": ("lung_exam", "Lung exam", "exam", ""),
    },
    "cystic-fibrosis": {
        "2077-6": ("sweat_chloride", "Sweat chloride", "laboratory", "mmol/L"),
    },
    "lung-cancer": {
        "chest-ct": ("chest_ct", "Chest CT", "imaging", ""),
        "lung-pathology": ("lung_pathology", "Lung pathology", "pathology", ""),
    },
}

_BOUNDED_VITAL_SIGNS = {
    "temperature": 38,
    "heart_rate": 100,
    "respiratory_rate": 24,
}
_INCLUSIVE_RANGES = {"oxygen_saturation": (95, 100), "sweat_chloride": (60, 160)}

_NSCLC_CODES = frozenset({"254637007", "424132000", "425048006", "422968005", "423121009"})
_SCLC_CODES = frozenset({
    "254632001", "67811000119102", "67821000119109", "67831000119107", "67841000119103",
})
LUNG_CANCER_CODES = _NSCLC_CODES | _SCLC_CODES

_PATHOLOGY_SUBTYPE = re.compile(
    r"\b(?:(?P<nsclc>non\s+small\s+cell|nsclc|adenocarcinoma|squamous\s+cell\s+carcinoma)"
    r"|(?P<sclc>sclc|small\s+cell\s+(?:(?:lung|neuroendocrine)\s+)?carcinoma"
    r"|small\s+cell\s+lung\s+cancer))\b"
)
_NEGATED_PATHOLOGY = re.compile(
    r"\b(?:no(?: evidence of)?|negative for|without(?: evidence of)?|cannot exclude|rule out)"
    r"(?: pulmonary)?\s*$"
)


def _checked_number(value, field, label):
    try:
        number = Decimal(value)
    except InvalidOperation as error:
        raise ValueError(f"invalid {label} value") from error
    if not number.is_finite():
        raise ValueError(f"invalid {label} value")
    if field in _BOUNDED_VITAL_SIGNS:
        in_range = 0 < number < _BOUNDED_VITAL_SIGNS[field]
    else:
        lower, upper = _INCLUSIVE_RANGES[field]
        in_range = lower <= number <= upper
    if not in_range or float(number) == 0:
        raise ValueError(f"{label} falls outside the teaching cohort range")
    return float(number)


def _check_lung_pathology(pathology, diagnosis_code):
    if diagnosis_code not in LUNG_CANCER_CODES:
        raise ValueError(f"unknown lung cancer diagnosis code {diagnosis_code}")

    expected_subtype = "nsclc" if diagnosis_code in _NSCLC_CODES else "sclc"
    normalized = re.sub(r"[-\u2010-\u2015]", " ", pathology.casefold())
    subtype_mentions = list(_PATHOLOGY_SUBTYPE.finditer(normalized))
    if {match.lastgroup for match in subtype_mentions} != {expected_subtype} or any(
        _NEGATED_PATHOLOGY.search(normalized[:match.start()]) for match in subtype_mentions
    ):
        raise ValueError(f"lung pathology is inconsistent with diagnosis code {diagnosis_code}")


def checked_clinical_results(observations, diagnosis, diagnosis_code):
    """Return assessment findings from the qualifying encounter's CSV observations."""
    results = {}
    for code, (field, label, category, unit) in CLINICAL_FIELDS[diagnosis].items():
        row = observations.get(code, {})
        value = (row.get("value") or "").strip()
        if not value:
            raise ValueError(f"missing {label} observation ({code})")
        if row.get("units") != unit:
            raise ValueError(f"unexpected units for {label} ({code})")

        result = {"category": category, "label": label, "value": value}
        if unit:
            result["value"] = _checked_number(value, field, label)
            result["unit"] = unit
        results[field] = result

    if diagnosis == "lung-cancer":
        _check_lung_pathology(results["lung_pathology"]["value"], diagnosis_code)
    return results
