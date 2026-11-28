"""Sample patient-reported histories from disease-specific interview banks."""

import re
from collections.abc import Iterable
from itertools import islice, product, zip_longest
from random import Random

from .history_banks import acute_bronchitis, asthma, copd, cystic_fibrosis, lung_cancer


HISTORY_FIELDS = {
    "complaint": "Chief complaint",
    "courses": "Respiratory symptom history",
    "triggers": "Respiratory symptom triggers",
    "impacts": "Impact on daily activities",
    "exposures": "Tobacco and occupational exposure history",
    "associated": "Associated symptoms",
}

_PRESENTATIONS = {
    "asthma": asthma.PRESENTATIONS,
    "copd": copd.PRESENTATIONS,
    "acute-bronchitis": acute_bronchitis.PRESENTATIONS,
    "cystic-fibrosis": cystic_fibrosis.PRESENTATIONS,
    "lung-cancer": lung_cancer.PRESENTATIONS,
}

_MINIMUM_AGE = {"copd": 40, "lung-cancer": 50}


def split_history_answers(text: str) -> list[str]:
    """Preserve authored sentence boundaries in the generated history."""
    return re.split(r"(?<=[.!?])\s+", text.strip())


def history_answers(topic: str, texts: Iterable[str]) -> list[dict[str, str]]:
    """Give each answer a stable identifier within the patient's history."""
    return [{"id": f"{topic}-{position}", "answer": text} for position, text in enumerate(texts, 1)]


def generate_histories(
    diagnosis: str, count: int, seed: int
) -> list[tuple[int, dict[str, list[dict[str, str]]]]]:
    """Sample distinct histories, cycling through presentations for any cohort size."""
    if diagnosis not in _PRESENTATIONS:
        raise ValueError(f"Unknown diagnosis {diagnosis!r}.")
    if count < 0:
        raise ValueError("History count must be nonnegative.")

    rng = Random(seed)
    presentations = list(_PRESENTATIONS[diagnosis])
    rng.shuffle(presentations)
    groups = []
    for presentation in presentations:
        choices = list(product(
            (presentation.complaint,), presentation.courses, presentation.triggers,
            presentation.impacts, presentation.exposures, presentation.associated,
        ))
        rng.shuffle(choices)
        groups.append(choices)

    available = sum(len(group) for group in groups)
    if count > available:
        raise ValueError(f"Requested {count} unique histories for {diagnosis}, but only {available} are available.")

    in_order = (choice for row in zip_longest(*groups) for choice in row if choice is not None)
    minimum_age = _MINIMUM_AGE.get(diagnosis, 18)
    histories = []
    for complaint, course, trigger, impact, exposure, associated in islice(in_order, count):
        age = rng.randint(max(minimum_age, exposure.minimum_age), 60)
        history = {
            "complaint": history_answers("complaint", complaint),
            "courses": history_answers("courses", split_history_answers(course)),
            "triggers": history_answers("triggers", split_history_answers(trigger)),
            "impacts": history_answers("impacts", split_history_answers(impact)),
            "exposures": history_answers("exposures", split_history_answers(exposure.history)),
            "associated": history_answers("associated", split_history_answers(associated)),
        }
        histories.append((age, history))
    return histories
