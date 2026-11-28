# HackaTum — Avelios project context

This file preserves the product brief, current implementation status, and open decisions for future repository work. See [repository setup](README.md) and [web app setup](vip-practice-web/README.md).

## User's intended product

- A medical education app where students interview simulated patients and practice diagnosis and patient recommendations.
- Use Synthea-generated synthetic patient records as the clinical foundation for pulmonology interviews.
- Proposed difficulties: easy patients give clear answers and may use medical terminology; medium patients use everyday language; hard patients give short, initially vague everyday-language answers that require appropriate follow-up questions. Drop medium if the hackathon scope requires it.
- Use a pretrained LLM to produce patient dialogue, including translating medical facts into everyday language for hard mode.
- Students click End session, then submit their diagnosis and patient recommendations.
- A separate evaluation chatbot assesses the submission and provides actionable feedback on weaknesses. The initial proposal mentions feedback below 100% accuracy; this scoring approach remains subject to review.
- The user requested candid feasibility and realism feedback before incorporating the proposal into README.md.
- Keep the implementation aligned with the HackaTum — Avelios challenge presentations.

## Recommendations pending agreement

- Start with easy and hard, one clinical area, and a few curated cases. Medium is feasible but optional.
- Keep clinical facts fixed across difficulty levels; vary organization, vocabulary, spontaneous disclosure, and the need for follow-up. Hard must remain answerable and must not equate low health literacy with low intelligence.
- Use Synthea records as the source for clinical findings. Verify symptom coverage when working with a new Synthea sample and label reviewed narrative details when adding them.
- Select one patient episode and simulation date. Keep relevant prior history, medications, allergies, and observations; exclude unrelated administrative data. Normalize dates and units, preserve source references, and treat missing data as unknown rather than a negative finding.
- Freeze the case at the encounter being simulated. Prevent access to future diagnoses, outcomes, and treatments that reveal the answer.
- Separate patient-visible facts from the hidden diagnosis and grading rubric. Enforce these boundaries in application code.
- Use an existing pretrained model with structured prompts; custom model training is outside the proposed MVP.
- Assess history-taking, reasoning, diagnosis, and recommendations separately against a case rubric. A rubric score is not a probability of clinical correctness.
- Cite transcript evidence for feedback. Describe demonstrated omissions rather than claiming to know what knowledge a student lacks. Permit reasonable alternative diagnoses and acknowledge insufficient evidence.
- Prioritize clinical review, consistency, reproducible grading, and a reliable end-to-end demonstration over more difficulty modes.

## Current repository status

- `python -m pulmonology_ds_creation generate 5` generates five patients each with asthma, COPD, acute bronchitis, cystic fibrosis, or lung cancer. The generator combines compatible interview details and exports a shared clinical panel. The sample filter lists matching diagnoses and encounter IDs from a Synthea CSV export.
- Each run writes its own directory under `data/pulmonology-run-*`. The five interview topics have at least two truthful answers in both modes. The CLI reads the optional replies only in Hard mode. Each reply has a follow-up question and an accurate answer taken from the same case history. The CLI opens the latest completed timestamped run by default. Local generated cohorts are ignored by Git and can be recreated using the commands in the README.
- `vip-practice-web/` contains a Next.js/React/TypeScript demo with specialty selection, Easy/Hard interview modes, diagnosis submission, feedback, and a demo profile.
- Patient replies and diagnosis checks use local keyword matching in `vip-practice-web/lib/patient.ts`. There is no connected LLM, Synthea integration, backend session service, or persistent storage; sessions reset on refresh.
- Only Pulmonology is selectable, but the current demo case expects stable angina. Specialty/case alignment and reliable assessment remain open work.
- README.md currently lists voice conversations, hints, learning goals, and examination history as out of scope. Earlier voice-demo backlog proposals need reconciliation with this scope before implementation.
- The Avelios presentation PDFs are available in the parent workspace folder, outside this repository.
- Clinical review of the teaching cases and integration with the web interview and assessment remain open work.

## Synthea references

- Project: https://github.com/synthetichealth/synthea
- CSV tables: https://github.com/synthetichealth/synthea/wiki/CSV-File-Data-Dictionary
- Separate symptom export: https://github.com/synthetichealth/synthea/wiki/Symptoms-Export
