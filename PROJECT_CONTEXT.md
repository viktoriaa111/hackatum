# HackaTum — Avelios project context

Recorded from the user's project brief on 2026-11-27. This file preserves context for future repository work; it does not describe implemented features.

## User's intended product

- A medical education app where students interview simulated patients and practice diagnosis and patient recommendations.
- Use Synthea-generated synthetic patient records as the clinical foundation, with a focused medical specialty or condition family. The specific field is not yet selected; the phrase “spSyntheamedical field” in the brief needs clarification.
- Proposed difficulties: easy patients give clear answers and may use medical terminology; medium patients use everyday language; hard patients give short, initially vague everyday-language answers that require appropriate follow-up questions. Drop medium if the hackathon scope requires it.
- Use a pretrained LLM to produce patient dialogue, including translating medical facts into everyday language for hard mode.
- Students click End session, then submit their diagnosis and patient recommendations.
- A separate evaluation chatbot assesses the submission and provides actionable feedback on weaknesses. The initial proposal mentions feedback below 100% accuracy; this scoring approach remains subject to review.
- The user requested candid feasibility and realism feedback before incorporating the proposal into README.md.
- Compare the plan against the HackaTum — Avelios presentation once available.

## Recommendations pending agreement

- Start with easy and hard, one clinical area, and a few curated cases. Medium is feasible but optional.
- Keep clinical facts fixed across difficulty levels; vary organization, vocabulary, spontaneous disclosure, and the need for follow-up. Hard must remain answerable and must not equate low health literacy with low intelligence.
- Treat Synthea as a record generator, not a ready-made conversational patient or validated teaching-case library. Add reviewed symptom narratives, timelines, relevant negatives, and assessment rubrics.
- Freeze the case at the encounter being simulated. Prevent access to future diagnoses, outcomes, and treatments that reveal the answer.
- Separate patient-visible facts from the hidden diagnosis and grading rubric. Enforce these boundaries in application code.
- Use an existing pretrained model with structured prompts; custom model training is outside the proposed MVP.
- Assess history-taking, reasoning, diagnosis, and recommendations separately against a case rubric. A rubric score is not a probability of clinical correctness.
- Cite transcript evidence for feedback. Describe demonstrated omissions rather than claiming to know what knowledge a student lacks. Permit reasonable alternative diagnoses and acknowledge insufficient evidence.
- Prioritize clinical review, consistency, reproducible grading, and a reliable end-to-end demonstration over more difficulty modes.

## Verified repository and source status

- README.md contained only `# hackatum` when inspected.
- No presentation was found in the repository; the connected ChatGPT Space listing returned no accessible Spaces. Alignment has not been verified. Request the deck in this folder or as an attachment.
- Synthea's official repository describes synthetic longitudinal health records, disease modules, and FHIR/CSV exports: https://github.com/synthetichealth/synthea
- No app implementation or clinical validation has been inspected or completed in this task.
