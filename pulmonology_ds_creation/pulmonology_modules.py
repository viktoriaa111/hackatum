"""Build a Synthea run from sampled pulmonology interview histories."""

import base64
import json
import random
from datetime import date, timedelta

from .pulmonology_context import generate_hard_context
from .pulmonology_evidence import LUNG_CANCER_CODES, PANEL_FIELDS, clinical_observations
from .pulmonology_history import HISTORY_FIELDS, generate_histories


DIAGNOSIS_CODES = {
    "asthma": {"195967001", "233678006"},
    "copd": {"13645005", "185086009", "87433001"},
    "acute-bronchitis": {"10509002"},
    "cystic-fibrosis": {"190905008"},
    "lung-cancer": LUNG_CANCER_CODES,
}
CASE_DIAGNOSES = {
    "asthma": (("195967001", "Asthma"),),
    "copd": (("13645005", "Chronic obstructive lung disease"),),
    "acute-bronchitis": (("10509002", "Acute bronchitis"),),
    "cystic-fibrosis": (("190905008", "Cystic fibrosis"),),
    "lung-cancer": (
        ("254637007", "Non-small cell lung cancer"),
        ("254632001", "Small cell carcinoma of lung"),
    ),
}
LOCAL_SYSTEM = "urn:hackatum:pulmonology"
SPIROMETRY_PROCEDURE = "127783003"
ENCOUNTER = "Pulmonology_Visit"
HARD_CONTEXT_CODES = {f"hard-context-{topic}": topic for topic in HISTORY_FIELDS}

FIRST_NAMES = {
    "F": (
        "Alexandra", "Amelia", "Anna", "Audrey", "Clara", "Elena", "Ella", "Emma",
        "Hannah", "Isabel", "Julia", "Laura", "Leila", "Lucia", "Maya", "Naomi",
        "Nina", "Nora", "Olivia", "Priya", "Rachel", "Sarah", "Sofia", "Zoe",
    ),
    "M": (
        "Adam", "Amir", "Benjamin", "Daniel", "David", "Eli", "Ethan", "Felix",
        "Hugo", "Isaac", "Jacob", "James", "Jonah", "Leo", "Lucas", "Martin",
        "Mateo", "Nathan", "Omar", "Paul", "Samir", "Simon", "Thomas", "Victor",
    ),
}
LAST_NAMES = (
    "Bennett", "Brooks", "Campbell", "Chan", "Chen", "Diaz", "Evans", "Flores",
    "Garcia", "Haddad", "Hayes", "Jensen", "Khan", "Kim", "Lee", "Martin",
    "Miller", "Morgan", "Nguyen", "Ortiz", "Patel", "Parker", "Ramirez", "Reed",
    "Rivera", "Shah", "Singh", "Soto", "Stewart", "Turner", "Walker", "Young",
)


def _synthetic_name(seed_id, gender, used_names):
    first_names = FIRST_NAMES[gender]
    name_count = len(first_names) * len(LAST_NAMES)
    # A separate seed preserves all clinical and demographic draws in build_inputs.
    name_index = random.Random(seed_id).randrange(name_count)
    while len(used_names) < name_count and name_index in used_names:
        name_index = (name_index + 1) % name_count
    used_names.add(name_index)
    first_index, last_index = divmod(name_index, len(LAST_NAMES))
    return first_names[first_index], LAST_NAMES[last_index]


def encode_interview_answers(answers):
    # The Synthea CSV writer replaces commas in text observations.
    payload = json.dumps(answers, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return base64.b64encode(payload).decode("ascii")


def decode_interview_answers(value):
    return json.loads(base64.b64decode(value, validate=True).decode("utf-8"))


def _observations(history, panel, context):
    for code, label in HISTORY_FIELDS.items():
        category = "social-history" if code == "exposures" else "survey"
        yield code, label, category, "", encode_interview_answers(history[code])
    for code, (label, category, unit) in PANEL_FIELDS.items():
        yield code, label, category, unit, panel[code]
    for code, topic in HARD_CONTEXT_CODES.items():
        yield code, f"Hard-mode {HISTORY_FIELDS[topic]}", "survey", "", encode_interview_answers(context[topic])


def build_inputs(diagnosis, count, seed, reference_date):
    """Return a GMF module and its one-to-one Synthea fixed-record assignments."""
    histories = generate_histories(diagnosis, count, seed)
    rng = random.Random(seed)
    variants = list(CASE_DIAGNOSES[diagnosis])
    rng.shuffle(variants)
    assignments, records = [], []
    used_names = {gender: set() for gender in FIRST_NAMES}
    states = {
        "Initial": {"type": "Initial", "conditional_transition": assignments},
        "End_Interview": {"type": "EncounterEnd", "direct_transition": "Terminal"},
        "Terminal": {"type": "Terminal"},
    }

    for index, (age, history) in enumerate(histories):
        prefix = f"Case_{index}"
        seed_id = f"{diagnosis}-{seed}-{index}"
        code, description = variants[index % len(variants)]
        panel = clinical_observations(diagnosis, code, rng.getrandbits(32))
        birth = date(reference_date.year - age - 1, 1, 1) + timedelta(days=rng.randrange(365))
        birthdate = birth.isoformat()
        gender = rng.choice(("F", "M"))
        given_name, family_name = _synthetic_name(seed_id, gender, used_names[gender])
        records.append({
            "individualId": seed_id,
            "gender": gender,
            "dateOfBirth": birthdate,
            "seeds": [{
                "seedId": seed_id,
                "period": {"start": birthdate},
                "givenName": given_name,
                "familyName": family_name,
                "phone": "555-0100",
                "addressLines": ["1 Example St"],
                "city": "Boston",
                "state": "Massachusetts",
                "zipCode": "02108",
                "variants": [],
            }],
        })
        assignments.append({
            "condition": {
                "condition_type": "Attribute",
                "attribute": "identifier_seed_id",
                "operator": "==",
                "value": seed_id,
            },
            "transition": f"{prefix}_Wait",
        })

        visit = f"{prefix}_{ENCOUNTER}"
        sequence = [
            (f"{prefix}_Wait", {
                "type": "Guard",
                "allow": {
                    "condition_type": "Age", "operator": ">=", "quantity": age, "unit": "years",
                },
            }),
            (visit, {
                "type": "Encounter",
                "encounter_class": "outpatient",
                "codes": [{
                    "system": "SNOMED-CT", "code": "185387006", "display": "New patient consultation",
                }],
            }),
            (f"{prefix}_Spirometry", {
                "type": "Procedure",
                "codes": [{
                    "system": "SNOMED-CT", "code": SPIROMETRY_PROCEDURE, "display": "Spirometry",
                }],
            }),
        ]
        attribute = "pulmonology_observation"
        context = generate_hard_context(diagnosis, history, rng.getrandbits(32))
        for observation_code, label, category, unit, value in _observations(history, panel, context):
            observation = {
                "type": "Observation",
                "category": category,
                "codes": [{
                    "system": "LOINC" if unit else LOCAL_SYSTEM,
                    "code": observation_code,
                    "display": label,
                }],
            }
            if unit:
                observation["unit"] = unit
                observation["exact"] = {"quantity": value}
            else:
                sequence.append((f"{prefix}_Set_{observation_code}", {
                    "type": "SetAttribute", "attribute": attribute, "value": value,
                }))
                observation["attribute"] = attribute
            sequence.append((f"{prefix}_Read_{observation_code}", observation))
        sequence.append((f"{prefix}_Diagnosis", {
            "type": "ConditionOnset",
            "target_encounter": visit,
            "codes": [{"system": "SNOMED-CT", "code": code, "display": description}],
        }))
        destinations = [name for name, _ in sequence[1:]] + ["End_Interview"]
        states.update({
            name: {**state, "direct_transition": destination}
            for (name, state), destination in zip(sequence, destinations)
        })

    assignments.append({"transition": "Terminal"})
    module = {
        "name": "Pulmonology interview",
        "specialty": "PULMONARY DISEASE",
        "gmf_version": 2,
        "states": states,
    }
    return module, {"records": records}
