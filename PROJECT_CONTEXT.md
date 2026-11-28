# HackaTum — Avelios project context

Updated on 2026-11-28. This file preserves the product brief, current implementation status, and open decisions for future repository work. It is documentation, not application configuration. See README.md and vip-practice-web/README.md for setup instructions.

## User's intended product

- A medical education app where students interview simulated patients and practice diagnosis and patient recommendations.
- Use Synthea-generated synthetic patient records as the clinical foundation, with a focused medical specialty or condition family. The specific field is not yet selected; the phrase “spSyntheamedical field” in the brief needs clarification.
- Proposed difficulties: easy patients give clear answers and may use medical terminology; medium patients use everyday language; hard patients give short, initially vague everyday-language answers that require appropriate follow-up questions. Drop medium if the hackathon scope requires it.
- Use a pretrained LLM to produce patient dialogue, including translating medical facts into everyday language for hard mode.
- Students click End session, then submit their diagnosis and patient recommendations.
- A separate evaluation chatbot assesses the submission and provides actionable feedback on weaknesses. The initial proposal mentions feedback below 100% accuracy; this scoring approach remains subject to review.
- The user requested candid feasibility and realism feedback before incorporating the proposal into README.md.
- Keep the implementation aligned with the HackaTum — Avelios challenge presentations.

## Recommendations pending agreement

- Start with easy and hard, one clinical area, and a few curated cases. Medium is feasible but optional.
- Keep clinical facts fixed across difficulty levels; vary organization, vocabulary, spontaneous disclosure, and the need for follow-up. Hard must remain answerable and must not equate low health literacy with low intelligence.
- Use Synthea records and its separate symptom export where available. Verify symptom coverage in the downloaded archive; add and label reviewed narrative details only where needed.
- Select one patient episode and simulation date. Keep relevant prior history, medications, allergies, and observations; exclude unrelated administrative data. Normalize dates and units, preserve source references, and treat missing data as unknown rather than a negative finding.
- Freeze the case at the encounter being simulated. Prevent access to future diagnoses, outcomes, and treatments that reveal the answer.
- Separate patient-visible facts from the hidden diagnosis and grading rubric. Enforce these boundaries in application code.
- Use an existing pretrained model with structured prompts; custom model training is outside the proposed MVP.
- Assess history-taking, reasoning, diagnosis, and recommendations separately against a case rubric. A rubric score is not a probability of clinical correctness.
- Cite transcript evidence for feedback. Describe demonstrated omissions rather than claiming to know what knowledge a student lacks. Permit reasonable alternative diagnoses and acknowledge insufficient evidence.
- Prioritize clinical review, consistency, reproducible grading, and a reliable end-to-end demonstration over more difficulty modes.

## Current repository status

- `synthea.py` downloads a static CSV ZIP or imports a local archive, validates basic structure, and previews patient-linked records. It does not yet select a clinical episode or prepare chatbot case data.
- No downloaded `data/` directory was present in this checkout when inspected. Actual dataset quality and symptom coverage remain unverified.
- `vip-practice-web/` contains a Next.js/React/TypeScript demo with specialty selection, Easy/Hard interview modes, diagnosis submission, feedback, and a demo profile.
- Patient replies and diagnosis checks use local keyword matching in `vip-practice-web/lib/patient.ts`. There is no connected LLM, Synthea integration, backend session service, or persistent storage; sessions reset on refresh.
- Only Pulmonology is selectable, but the current demo case expects stable angina. Specialty/case alignment and reliable assessment remain open work.
- README.md currently lists voice conversations, hints, learning goals, and examination history as out of scope. Earlier voice-demo backlog proposals need reconciliation with this scope before implementation.
- The Avelios presentation PDFs are available in the parent workspace folder, outside this repository.
- Clinical validation has not been established. Recommended next step: prepare three filtered, reviewed cases before connecting patient dialogue and assessment.

## Synthea references

- Project: https://github.com/synthetichealth/synthea
- CSV tables: https://github.com/synthetichealth/synthea/wiki/CSV-File-Data-Dictionary
- Separate symptom export: https://github.com/synthetichealth/synthea/wiki/Symptoms-Export
