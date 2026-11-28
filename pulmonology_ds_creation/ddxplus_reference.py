"""Build an offline interview-authoring reference from the English DDXPlus release."""

import argparse
import json
from pathlib import Path

SOURCE = "https://doi.org/10.6084/m9.figshare.22687585"
TOPICS = {
    "asthma": "Bronchospasm / acute asthma exacerbation",
    "acute-bronchitis": "Bronchitis",
    "copd": "Acute COPD exacerbation / infection",
    "lung-cancer": "Pulmonary neoplasm",
    "pulmonary-embolism": "Pulmonary embolism",
}


def build_reference(evidences, conditions):
    by_name = {entry["condition_name"]: entry for entry in conditions.values()}
    themes = {}
    for topic, name in TOPICS.items():
        condition = by_name[name]
        themes[topic] = {
            "reference_label": name,
            **{
                group: [
                    {"id": key, "question": evidences[key]["question_en"]}
                    for key in sorted(condition[group])
                    if evidences[key].get("question_en", "").strip()
                ]
                for group in ("symptoms", "antecedents")
            },
        }
    return {"source": SOURCE, "license": "CC BY 4.0", "use": "Reference questions only", "topics": themes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path, help="Directory containing the two release JSON files")
    parser.add_argument("--output", type=Path, default=Path("data/ddxplus-reference.json"))
    args = parser.parse_args()
    data = build_reference(
        json.loads((args.release / "release_evidences.json").read_text(encoding="utf-8")),
        json.loads((args.release / "release_conditions.json").read_text(encoding="utf-8")),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved DDXPlus questions for {len(data['topics'])} topics to {args.output}")


if __name__ == "__main__":
    main()
