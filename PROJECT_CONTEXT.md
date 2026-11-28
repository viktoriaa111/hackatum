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
- `tools/voice-smoke/` contains the standalone typed-input Realtime voice diagnostic and four voice comparison profiles. Text appears before buffered playback. Integration with patient cases and the web interview remains pending.
- The Avelios presentation PDFs are available in the parent workspace folder, outside this repository.
- Clinical review of the teaching cases and integration with the web interview and assessment remain open work.

## Synthea references

- Project: https://github.com/synthetichealth/synthea
- CSV tables: https://github.com/synthetichealth/synthea/wiki/CSV-File-Data-Dictionary
- Separate symptom export: https://github.com/synthetichealth/synthea/wiki/Symptoms-Export

## Latest voice direction

- Student input is typed; microphone input is no longer required.
- `tools/voice-smoke/` now tests typed text → generated spoken reply with matching
  transcript displayed in the browser. It remains separate from the interview UI.
- Uses the existing Realtime model, receive-only WebRTC audio, one attempt,
  bounded output, timeout and no automatic retries. Five offline checks pass.
- The user supplied screenshots of a successful previous audio-input live call:
  response completed, 174 tokens, 1056 ms commit-to-playback-start event timing.
  The revised typed-input test has not been live-verified.

## Buffered Realtime test

- User chose complete transcript first, then buffered Realtime playback, without
  a separate TTS call. The standalone test silently records remote audio in memory.
- Keeps per-turn messages, skips stale audio, and allows another typed question
  after audio playback/buffering failures. Incomplete replies are labelled.
- Up to three UI turns within one 30-second connection; server watchdog unchanged.
- Nine mocked/offline voice tests pass. No paid call was made for this change.
  Browser recording/playback and added buffering latency need a live check.
- This is still the separate diagnostic, not the main patient interview UI.

- User's first buffered live test returned completed text but no playable audio.
  Revised capture to use a resumed Web Audio graph, explicit record/play-compatible
  MIME type, a 300 ms packet tail, and detailed playback/buffering errors.
  Offline tests pass; actual browser playback is still unverified.

- User requests saving diagnostic logs after every test. Server now appends
  allowlisted metadata to ignored `tools/voice-smoke/logs/voice-test.log`; client
  posts usage, buffering, playback and decoded audio signal diagnostics. Restart
  server/refresh required. Last user-reported silent run had a closed tab and its
  browser log was unavailable; saved as user report, not API evidence.

- Latest persisted live diagnostics: 140 tokens, 2197-byte WebM, peak/rms about
  2e-34 (silent), playback started after 4347 ms; user heard the free beep.
- Added active zero-volume HTML sink for the remote WebRTC track before recording
  or sending a question. Free local Chromium WebRTC loopback capture passed:
  peak 0.10155, 28731 bytes. Result appended to local diagnostic log.
- `/audio-check` serves the synthetic check with no OpenAI requests. Live OpenAI
  playback is still unverified after this latest change; do not claim it succeeded.

## Voice profile comparison

- Added four standalone test profiles: woman/man under 50 or 50 and over.
  Age 50 is included in the latter group. Acting ages 35 and 65 are approximate.
- Uses marin/shimmer/ash/cedar respectively. No clinical data or difficulty changes.
- One identical short sentence, one paid UI turn per connection, 128 output-token
  cap, no retries. Restart server and refresh to test another profile.
- Local replay and explicit sample download are free. Completed samples survive
  stopping the connection; refresh discards them unless downloaded.
- Logs include model/profile/voice plus response ID and text/audio usage fields.
- 13 offline tests pass; no paid profile tests were run by the agent.
