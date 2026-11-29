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

- `python -m pulmonology_ds_creation generate 1` generates one patient per disease across asthma, COPD, acute bronchitis, cystic fibrosis, and lung cancer. It combines compatible interview details, exports a shared clinical panel, and prints a patient table. The sample filter lists matching diagnoses and encounter IDs from a Synthea CSV export.
- Each disease has an answer bank under `pulmonology_ds_creation/history_banks/`. Every new case has at least two truthful answers with patient-scoped IDs in each category (`complaint`, `courses`, `triggers`, `impacts`, `exposures`, and `associated`).
- New patient records include `synthea_context` with the index visit and any supported respiratory vaccinations recorded by that visit, with source encounter IDs. The web adapter retains this as structured server-side context for later API use.
- By default, a successful run writes or replaces `patients.json`, `assessment.json`, `hard_context.json`, and `records.json` directly under `data/`. The CLI looks there first. Pass `--data-dir` to open an earlier timestamped run or another directory. Hard mode joins `hard_context.json` to `patients.json` by patient ID. Every `hard_answers` entry has a follow-up question and points to one distinct truthful answer in the same category. A future LLM can vary dialogue wording while preserving those facts and links. Local generated cohorts are ignored by Git and can be recreated using the commands in the README.
- The generated files share readable `PT-XXXX-XXXX-XXXX` IDs. `records.json` groups complete records by disease and preserves the original Synthea UUID as `synthea_id`. The local `case --view record` view includes demographics, longitudinal encounters with providers and reasons, conditions, treatments, allergies, and immunizations through the selected visit. The full review record contains the diagnosis, and the web interview uses the core case files.
- `vip-practice-web/` contains a Next.js/React/TypeScript demo with specialty selection, Easy/Hard interview modes, a visit-note assessment laid out like a German pulmonology outpatient note (Anamnese, Befund, Diagnose, Beurteilung, Procedere), feedback, and a demo profile. The API between the interview screens and the backend is drafted in `docs/api-contract.md`.
- The **Demo** sidebar entry opens a repeatable interview with Anna, the hand-written synthetic patient bundled with the app. It uses the same AI interview, test ordering, and feedback as Practice and can run without a generated cohort. [Presenter script](docs/demo-script.md)
- **AI patient prototype:** with a server-side `OPENAI_API_KEY`, the web backend generates natural replies in one call using the patient's case facts, recent exchanges, and disclosed fact IDs. Easy is more forthcoming. Hard uses ordinary language and sometimes needs follow-up. Unrelated questions get “This is not on topic.” The browser backend requires a key. The CLI keeps a separate offline mock.
- **Hard-mode symptom reporting.** Each model-backed Hard patient has a consistent style of downplaying or emphasizing how much symptoms bother them. Broad questions about established symptoms can draw a brief impression without earning credit for the underlying case detail. Focused follow-ups can recover case facts, including brief questions whose meaning is clear in context. Feedback can suggest a more precise question.
- **Longitudinal history:** new Synthea runs export earlier conditions, medications, allergies, procedures and selected results with provenance. The case's diagnostic visit and later events are excluded from this history. Previous results and current results are retrieved from the server when requested, and the expected diagnosis is reserved for feedback. Existing cohorts still load and can be regenerated for expanded history.
- **Clinical test picker.** Students can order a specific available current test in the patient chat. The server returns the recorded result, adds it to the interview transcript, and includes it in the final diagnostic review.
- **Patient voice (issue #6):** the web app reads every patient reply aloud with OpenAI text-to-speech, with synced subtitles. Requested test results are shown but not spoken. See "Patient voice" below.
- The Avelios presentation PDFs are available in the parent workspace folder, outside this repository.
- Clinical review of the teaching cases and integration with the web interview and assessment remain open work.

## Synthea references

- Project: https://github.com/synthetichealth/synthea
- CSV tables: https://github.com/synthetichealth/synthea/wiki/CSV-File-Data-Dictionary
- Separate symptom export: https://github.com/synthetichealth/synthea/wiki/Symptoms-Export

## Patient voice (issue #6)

- Students type; microphone input is a possible later extension. The patient engine (#5, teammates) decides the words; the voice only reads that exact text.
- Flow: the turn response returns the reply text at once with an `audioUrl` (`/api/sessions/{id}/audio/{replyId}`). The browser shows the text, then requests the audio. The server makes one `gpt-4o-mini-tts` call (MP3, server-sent events) and streams the audio to the browser as it arrives, so playback starts on the first chunk.
- Voices from the #2 comparison: marin (woman under 50), shimmer (woman 50+), ash (man under 50), cedar (man 50+). One voice per session.
- Each reply costs at most one TTS call: replay, double requests and repeated turns reuse the stored audio. No automatic retries; "Try again" is a student click. Limits: 10 s to first audio, 30 s per call, 1,500 characters (longer replies stay text-only, never cut), 60 calls per session.
- Synced subtitles: words appear as they are spoken. Timing is estimated (word length + punctuation pauses, 14 chars/s to start, recalibrated from each finished reply; live replies measured 13–17 chars/s). Full text at once if audio stops, fails, is blocked or muted, or has not started within 2 s. A toggle shows text instantly instead.
- Live test 2026-11-28 (4 calls, shimmer): first TTS byte 0.9–1.2 s, text shown → first sound 1.2–1.6 s, 167–198 tokens per call.
- Handled in the browser: a new question stops the old audio, late events from older replies are ignored, blocked autoplay shows a Play button, failures show "Audio unavailable" with Try again, mute toggle, and leaving or ending the interview stops audio. Ending the session also cancels TTS calls still running on the server.
- `vip-practice-web/logs/voice.log` (git-ignored) records each TTS call (model, voice, status, characters, bytes, first-byte and total time, request ID, token usage) and each measured playback (question → text, text → first sound). Never text, audio or keys.
- Mocked tests cover the server and player. A live run with a working key is still needed to report real latency; the key in the old voice test returned `invalid_api_key` on 2026-11-28.
- History: the earlier standalone Realtime test (`tools/voice-smoke/`, issue #2) was removed because the Realtime model writes its own answer and cannot reliably read a given text.

## Clinical notes

- The clipboard button beside the patient name opens a Vitals panel. It uses only structured vital results already received in the current interview, updates repeated values, and resets for a new examination. The same button sits on the visit-note step (2 of 3). No extra API calls or hidden case data are used.
- "Assess patient" only opens the visit note; the session stays active, so "Back to interview" lets the student ask more questions. The app ends the session (`POST /end`) right before it submits the note.
