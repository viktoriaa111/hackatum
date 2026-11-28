"""Synthea modules for focused adult pulmonology interviews."""

from dataclasses import dataclass

from pulmonology_additional import ADDITIONAL_SCENARIOS
from pulmonology_evidence import CLINICAL_FIELDS, LUNG_CANCER_CODES


@dataclass(frozen=True)
class InterviewScenario:
    age: int
    chief_complaint: str
    symptom_history: str
    triggers: str
    daily_impact: str
    exposure_history: str
    associated_symptoms: str
    # Each pair is (FEV1, FVC) in litres.
    pre_bronchodilator: tuple[float, float]
    post_bronchodilator: tuple[float, float]


SCENARIOS = {
    "asthma": {
        "Seasonal_Wheeze": InterviewScenario(
            age=45,
            chief_complaint="I keep waking up wheezing and coughing.",
            symptom_history=(
                "Over the last two springs I've had spells of dry coughing with wheezing and "
                "a tight chest. This spring it's been happening a few nights a week. "
                "I breathe normally between spells."
            ),
            triggers="It's worse after mowing the lawn or leaving my bedroom window open on windy nights.",
            daily_impact="I lose sleep on bad nights and I've started asking someone else to mow.",
            exposure_history="I've never smoked or vaped. I work in an office away from dust and fumes.",
            associated_symptoms=(
                "My eyes itch and I sneeze a lot in spring. I haven't had a fever or coughed up any blood."
            ),
            pre_bronchodilator=(1.95, 3.15),
            post_bronchodilator=(2.57, 3.28),
        ),
        "Exertional_Chest_Tightness": InterviewScenario(
            age=46,
            chief_complaint="My chest tightens when I try to keep up on a bike ride.",
            symptom_history=(
                "Over the last six months I've had bouts of chest tightness and shortness of breath. "
                "I hear a whistling sound when I breathe out. The spells usually let up within "
                "half an hour. I have days with no symptoms at all."
            ),
            triggers="Hard uphill rides and cold air set it off most often.",
            daily_impact="I've stopped joining the weekend group rides because I can't predict when it will happen.",
            exposure_history="I never smoked regularly or vaped. I haven't worked around dust or fumes.",
            associated_symptoms=(
                "Sometimes I cough after the ride. I haven't been bringing up mucus or had chest pain at rest."
            ),
            pre_bronchodilator=(2.34, 3.54),
            post_bronchodilator=(2.88, 3.66),
        ),
        "Postviral_Cough": InterviewScenario(
            age=47,
            chief_complaint="The cough hangs on after a cold and I start to wheeze.",
            symptom_history=(
                "I've had three bouts of dry cough with wheezing and breathlessness over the past year. "
                "The cough has lingered for a few weeks at a time after a cold. I feel fine for "
                "weeks between bouts. The current one is worse early in the morning."
            ),
            triggers="Colds start it. Strong perfume and dusty rooms can bring on the wheeze during a spell.",
            daily_impact="I sometimes stop halfway through vacuuming to catch my breath when it's flaring up.",
            exposure_history="I've never smoked. I smelled cleaning products at my old job but left it years ago.",
            associated_symptoms="I have a stuffy nose during colds. I haven't had a fever since this last cold passed.",
            pre_bronchodilator=(1.76, 2.76),
            post_bronchodilator=(2.22, 2.89),
        ),
    },
    "copd": {
        "Daily_Productive_Cough": InterviewScenario(
            age=45,
            chief_complaint="I cough up phlegm most mornings and I'm getting more winded.",
            symptom_history=(
                "I've had a wet morning cough most days for three years. Over the last year "
                "I've also started getting short of breath on walks that used to be easy. "
                "Even on a better day I still cough in the morning."
            ),
            triggers="I notice the breathlessness most when I walk uphill or carry anything heavy.",
            daily_impact="I stop to rest on the way back from the shops and carry fewer bags at a time.",
            exposure_history="I still smoke about a pack a day and have for 24 years. I don't work around dust.",
            associated_symptoms="Most days the phlegm is clear or white. I haven't had a fever or coughed up blood.",
            pre_bronchodilator=(1.70, 3.22),
            post_bronchodilator=(1.79, 3.32),
        ),
        "Former_Smoker_Dyspnea": InterviewScenario(
            age=46,
            chief_complaint="I'm out of breath by the time I reach the top of the stairs.",
            symptom_history=(
                "My breathing has slowly gotten worse over four years. At first it was just "
                "steep hills. Now I get winded most days on a single flight of stairs. "
                "I also cough most days and bring up a little mucus."
            ),
            triggers="Stairs and walking fast bring it on. It eases when I stop and rest.",
            daily_impact="I walk more slowly than my family and plan errands around places with an elevator.",
            exposure_history=(
                "I smoked about three quarters of a pack a day for 28 years and quit three years ago. "
                "I haven't had a dusty job."
            ),
            associated_symptoms=(
                "I sometimes wheeze when I'm walking hard. My ankles haven't been swelling and "
                "I sleep comfortably lying flat."
            ),
            pre_bronchodilator=(1.39, 2.91),
            post_bronchodilator=(1.49, 2.99),
        ),
        "Workplace_Dust_Exposure": InterviewScenario(
            age=47,
            chief_complaint="My cough won't go away and I'm slowing down on the job.",
            symptom_history=(
                "I've had a cough with mucus and shortness of breath on exertion for a few years. "
                "It's gradually gotten worse over the past 18 months. It used to be hard to breathe "
                "only on the busiest shifts. Now it happens at home and on days off too."
            ),
            triggers="Carrying tools or walking uphill brings on the breathlessness. Dust makes me cough more.",
            daily_impact="I take more breaks at work and need to pause when I carry the laundry upstairs.",
            exposure_history=(
                "I've never smoked. I worked around stone and concrete dust for 23 years. "
                "I wore a mask only some of the time early on."
            ),
            associated_symptoms=(
                "I bring up some mucus most mornings. I haven't noticed blood in it or lost weight."
            ),
            pre_bronchodilator=(1.91, 3.58),
            post_bronchodilator=(2.01, 3.67),
        ),
    },
}

DIAGNOSES = {
    "asthma": ("195967001", "Asthma"),
    "copd": ("13645005", "Chronic obstructive lung disease"),
    "acute-bronchitis": ("10509002", "Acute bronchitis"),
    "cystic-fibrosis": ("190905008", "Cystic fibrosis"),
    "lung-cancer": ("254637007", "Non-small cell lung cancer"),
}
DIAGNOSIS_CODES = {
    "asthma": {"195967001", "233678006"},
    "copd": {"13645005", "185086009", "87433001"},
    "acute-bronchitis": {"10509002"},
    "cystic-fibrosis": {"190905008"},
    "lung-cancer": LUNG_CANCER_CODES,
}

HISTORY_FIELDS = {
    "chief-complaint": "Chief complaint",
    "symptom-history": "Respiratory symptom history",
    "triggers": "Respiratory symptom triggers",
    "daily-impact": "Impact on daily activities",
    "exposure-history": "Tobacco and occupational exposure history",
    "associated-symptoms": "Associated symptoms",
}

SPIROMETRY_FIELDS = {
    "20157-4": "FEV1 before bronchodilator",
    "19876-2": "FVC before bronchodilator",
    "20155-8": "FEV1 after bronchodilator",
    "19874-7": "FVC after bronchodilator",
}

HISTORY_SYSTEM = "urn:hackatum:pulmonology"


def _interview_states(name, scenario, diagnosis):
    history_attribute = "pulmonology_interview_response"
    additional = diagnosis in ADDITIONAL_SCENARIOS
    sequence = []
    for code, display in HISTORY_FIELDS.items():
        field_name = code.replace("-", "_")
        history = scenario["history"][code] if additional else getattr(scenario, field_name)
        sequence.append((f"{name}_Set_{field_name}", {
            "type": "SetAttribute",
            "attribute": history_attribute,
            "value": history,
        }))
        sequence.append((f"{name}_Record_{field_name}", {
            "type": "Observation",
            "category": "social-history" if code == "exposure-history" else "survey",
            "attribute": history_attribute,
            "codes": [{"system": HISTORY_SYSTEM, "code": code, "display": display}],
        }))

    if additional:
        for code, (_, label, category, unit) in CLINICAL_FIELDS[diagnosis].items():
            value = scenario["results"][code]
            system = "LOINC" if unit else HISTORY_SYSTEM
            observation = {
                "type": "Observation",
                "category": category,
                "codes": [{"system": system, "code": code, "display": label}],
            }
            if unit:
                observation.update({"unit": unit, "exact": {"quantity": value}})
            else:
                sequence.append((f"{name}_Set_{code}", {
                    "type": "SetAttribute",
                    "attribute": history_attribute,
                    "value": value,
                }))
                observation["attribute"] = history_attribute
            sequence.append((f"{name}_Record_{code}", observation))
        destination = f"{name}_Record_Diagnosis"
    else:
        sequence.extend(_spirometry_states(name, scenario))
        destination = "Record_Diagnosis"

    destinations = [state_name for state_name, _ in sequence[1:]] + [destination]
    return {
        state_name: {**state, "direct_transition": following}
        for (state_name, state), following in zip(sequence, destinations)
    }


def _spirometry_states(name, scenario):
    sequence = [(f"{name}_Spirometry", {
        "type": "Procedure",
        "codes": [{"system": "SNOMED-CT", "code": "127783003", "display": "Spirometry"}],
    })]

    # These ranges preserve the intended patterns even after CSV rounding to one decimal.
    volumes = scenario.pre_bronchodilator + scenario.post_bronchodilator
    for (code, display), volume in zip(SPIROMETRY_FIELDS.items(), volumes):
        sequence.append((f"{name}_Record_{code}", {
            "type": "Observation",
            "category": "procedure",
            "unit": "L",
            "codes": [{"system": "LOINC", "code": code, "display": display}],
            "distribution": {
                "kind": "UNIFORM",
                "parameters": {"low": round(volume - 0.02, 2), "high": round(volume + 0.02, 2)},
            },
        }))

    return sequence


def _record_diagnosis(coding, encounter):
    code, display = coding
    return {
        "type": "ConditionOnset",
        "target_encounter": encounter,
        "codes": [{"system": "SNOMED-CT", "code": code, "display": display}],
        "direct_transition": "End_Interview",
    }


def build_module(diagnosis: str) -> dict:
    """Build the GMF v2 definition for one diagnosis cohort."""
    if diagnosis not in DIAGNOSES:
        raise ValueError(f"Unsupported pulmonology diagnosis {diagnosis!r}")

    additional = diagnosis in ADDITIONAL_SCENARIOS
    scenarios = ADDITIONAL_SCENARIOS[diagnosis] if additional else SCENARIOS[diagnosis]
    scenario_attribute = "pulmonology_interview_scenario"
    interview = "Pulmonology_Interview"
    choose_scenario = []
    enter_scenario = []
    states = {
        "Initial": {"type": "Initial", "distributed_transition": choose_scenario},
        interview: {
            "type": "Encounter",
            "encounter_class": "outpatient",
            "codes": [{
                "system": "SNOMED-CT", "code": "185387006", "display": "New patient consultation"
            }],
            "conditional_transition": enter_scenario,
        },
        "End_Interview": {"type": "EncounterEnd", "direct_transition": "Terminal"},
        "Terminal": {"type": "Terminal"},
    }
    if not additional:
        states["Record_Diagnosis"] = _record_diagnosis(DIAGNOSES[diagnosis], interview)

    for name, scenario in scenarios.items():
        wait = f"Wait_For_{name}"
        remember = f"Choose_{name}"
        choose_scenario.append({"distribution": 1 / len(scenarios), "transition": wait})
        states[wait] = {
            "type": "Guard",
            "allow": {
                "condition_type": "Age",
                "operator": ">=",
                "quantity": scenario["age"] if additional else scenario.age,
                "unit": "years",
            },
            "direct_transition": remember,
        }
        states[remember] = {
            "type": "SetAttribute",
            "attribute": scenario_attribute,
            "value": name,
            "direct_transition": interview,
        }
        interview_states = _interview_states(name, scenario, diagnosis)
        enter_scenario.append({
            "condition": {
                "condition_type": "Attribute",
                "attribute": scenario_attribute,
                "operator": "==",
                "value": name,
            },
            "transition": next(iter(interview_states)),
        })
        states.update(interview_states)
        if additional:
            states[f"{name}_Record_Diagnosis"] = _record_diagnosis(scenario["diagnosis"], interview)

    return {
        "name": "Pulmonology interview",
        "specialty": "PULMONARY DISEASE",
        "gmf_version": 2,
        "states": states,
    }
