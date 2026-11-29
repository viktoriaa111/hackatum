# Interview API contract

**Status — draft v0.6 for issue #3.** The demo backend in `vip-practice-web/app/api/sessions/` implements these routes and uses a server-side OpenAI key for patient dialogue and feedback. The CLI has a separate offline mock. Issue #6 adds spoken patient replies. The TypeScript types are in `vip-practice-web/lib/api/contract.ts`. Update both files when changing the contract.

## How the interview works

The student types; the patient speaks.

1. The student types a question in the browser.
2. The backend loads the case facts for this session from the Synthea database. These are filtered records with LLM-added symptom details.
3. The backend sends the facts, the conversation so far and the difficulty to the LLM. Easy patients answer clearly and fully; hard patients give short, vague answers in everyday language that need follow-up questions.
4. The backend returns the reply text at once.
5. The browser requests the reply's audio. The backend reads exactly that text aloud with text-to-speech (TTS) and streams it, so playback starts as soon as the first audio arrives.
6. The chat shows the words as they are spoken, with timing estimated in the browser (TTS gives no word timings). Whenever the audio is not playing normally, the whole text is shown at once.

Students can also select **Order test** in the chat to retrieve a specific clinical result.

## Basics

- All requests and responses use JSON (`Content-Type: application/json`).
- **API keys stay on the backend.** The LLM and TTS API keys are never sent to the browser or stored in the web app.
- The base URL is configurable in the web app through `NEXT_PUBLIC_API_BASE_URL`, for example `http://127.0.0.1:8000`. If the backend runs on a different origin from the web app (`http://127.0.0.1:3000`), it must allow that origin through CORS.
- IDs are opaque strings. The frontend never parses them.
- Timestamps use ISO 8601 in UTC, for example `2026-11-28T14:05:00Z`.
- `difficulty` is `"easy"` or `"hard"`.
- A session moves through these states: `active` → `ended` → `assessed`.
- **The student never chooses a case.** The backend picks one at random when a session starts, so the student cannot tell the diagnosis from the case they picked.
- **Hidden data stays on the server until the assessment.** No response includes the diagnosis, the answer key or the grading rubric before the student submits the assessment. A test result appears only when the student requests that test. The assessment response reveals the expected diagnosis and key findings, as part of the feedback.
- **The patient model never sees hidden data.** It gets only the patient's answer bank and the names of the available tests. Test results are copied from the case record, never written by the model.

## Patient replies

Every patient reply, including the opening line, has this shape:

```json
{ "text": "About three weeks ago, I think.", "audioUrl": "/api/sessions/ses_8f2c1a/audio/turn_3" }
```

- `text` is exactly what the audio says. The chat reveals it word by word during playback, or in full straight away when there is no audio, and the feedback step uses it too. The backend sends no word timings.
- `audioUrl` is where the browser streams the spoken reply (MP3), as a same-origin path or an absolute URL. Requesting it starts the TTS call, so the text never waits for audio. Requesting it again (replay) returns the same audio without a new TTS call.
- `results` (test results the student asked for) are shown as separate messages and never spoken.
- `audioUrl` is `null` when the reply is text only: the voice is off (no API key), or the text is empty or too long to read aloud. The interview carries on as normal.
- If the audio request fails, it returns an error (for example `503 audio_unavailable`). The text stays visible, the browser shows "Audio unavailable" with a Try again button, and the student can keep asking questions. Nothing is retried automatically.

### `GET /sessions/{sessionId}/audio/{replyId}`

Streams the spoken version of one reply that the backend already returned (`replyId` is `opening` or the turn ID). It never reads text sent by the browser.

- `200` with `Content-Type: audio/mpeg`, streamed as it is generated.
- `404 audio_not_found`: no such session or reply, or the session has ended.
- `429 audio_limit_reached`: the interview reached its TTS call limit.
- `503 audio_unavailable`: TTS failed or produced no audio in time.

## What the patient says

The patient answers only from the facts in its case. The model picks the answer that best fits the question and rephrases it naturally; it never adds facts. Some questions always get a fixed reply:

| The student… | Patient reply |
| --- | --- |
| asks the patient's age, sex or appearance | "Can't you tell?" |
| asks for the diagnosis, or whether the patient has a named disease | "Shouldn't you tell me?" |
| writes something unclear, illogical or unrelated to the consultation | "I don't understand the question." |
| asks a sensible question that the case doesn't cover | "I don't know." |
| asks a yes/no question that the case doesn't cover | "I don't want to disclose this information." |

In Hard mode, a vague question ("Tell me more") gets the vague Hard-mode version of the matching fact, so the student has to ask more precisely. A precise question gets the fact itself.

## Clinical results

The student can request an examination or test in a normal message, for example "Can we check your vital signs and do spirometry?". The patient acknowledges it, and the turn response lists the results in `results`, copied from the case record. Results appear only for examinations the student names explicitly: a general request ("Can we run some tests?", "Show me your results") returns no `results` and the patient asks which examination is meant. Available tests: spirometry, temperature, heart rate, respiratory rate, oxygen saturation, lung exam, sweat chloride, chest CT and lung biopsy (pathology). A test that the case doesn't have returns one `results` entry with `test: "unavailable"`.

The student can also select a specific current test with **Order test**. The picker uses the `availableTests` list for the session and contains IDs and labels for orderable recorded results. A structured order returns the selected result directly from the case record as a silent chat card. Earlier dated results can still be requested through a typed question.

## Routes

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/sessions` | Start an interview with a random case at the chosen difficulty |
| `POST` | `/sessions/{sessionId}/turns` | Send a typed question or order a specific clinical test |
| `GET` | `/sessions/{sessionId}/audio/{replyId}` | Stream the spoken reply |
| `POST` | `/sessions/{sessionId}/end` | End the interview |
| `POST` | `/sessions/{sessionId}/assessment` | Submit the working diagnosis, rationale and next step, and get feedback |
| `GET` | `/cases` | Case creator (demo backend): list every case with its diagnosis, teacher cases first |
| `GET` | `/cases/{caseId}` | Case creator: the editable facts of one case, to start a new case from it |
| `POST` | `/cases` | Case creator: save a teacher's case; it joins the random patient pool |

### `POST /sessions`

Request:

```json
{ "difficulty": "hard" }
```

Optional `caseId` selects a specific patient. Use a case ID from **Case creator**, a `replayId` from an earlier session, or `vip-demo` on the built-in API for the bundled Demo patient. The bundled patient works without a generated cohort. An unknown ID returns `400 invalid_request` when the selected pool is available.

Response `201`. `patient` holds only the information shown in the interview header. `opening` is the patient's first line, which the browser plays before the student asks anything.

```json
{
  "sessionId": "ses_8f2c1a",
  "status": "active",
  "difficulty": "hard",
  "patient": { "displayName": "Anna", "age": 47, "sex": "female" },
  "opening": { "text": "Hi. My daughter said I should come in.", "audioUrl": "/api/sessions/ses_8f2c1a/audio/opening" },
  "createdAt": "2026-11-28T14:05:00Z",
  "availableTests": [{ "test": "spirometry", "label": "Spirometry" }],
  "replySource": "llm"
}
```

`availableTests` is optional for older backends. An empty list means the session offers no tests through the picker.

`replayId` is an optional opaque case selector for starting a new session with the same patient.

`replySource` is optional and only sent by the demo backend: `"llm"` when an AI model writes the replies, `"random"` when they are mock random answers. The screens use it to label the demo.

Errors: `invalid_request`, `service_unavailable`.

### `POST /sessions/{sessionId}/turns`

The browser creates a `clientTurnId` (a UUID) for each question or order. A retry of the same turn reuses the same ID. Send exactly one of `text` and `testKey`.

Request:

```json
{ "clientTurnId": "0b6f2e7a-3c1d-4e59-9a0f-1d2c3b4a5e6f", "text": "Can we do spirometry and check my temperature?" }
```

`text` is 1–1,000 characters after trimming. A specific order uses a key from the current session's `availableTests`.

```json
{ "clientTurnId": "0b6f2e7a-3c1d-4e59-9a0f-1d2c3b4a5e70", "testKey": "spirometry" }
```

Questions and orders share the 40-turn limit. An unknown or unavailable `testKey` returns `invalid_request`. A successful order returns one `results` entry and `{ "text": "", "audioUrl": null }` for `patient`. The backend records the order and result in the same transcript used for the assessment.

This typed request can return both recorded results:

```json
{
  "turnId": "turn_3",
  "clientTurnId": "0b6f2e7a-3c1d-4e59-9a0f-1d2c3b4a5e6f",
  "patient": { "text": "Sure, go ahead.", "audioUrl": "/api/sessions/ses_8f2c1a/audio/turn_3" },
  "results": [
    { "test": "spirometry", "label": "Spirometry", "text": "FEV₁ 2.6 L and FVC 4.0 L before bronchodilator (FEV₁/FVC 0.65); FEV₁ 3.1 L and FVC 4.1 L after (FEV₁/FVC 0.76)." },
    { "test": "temperature", "label": "Temperature", "text": "36.8 °C" }
  ]
}
```

Errors: `invalid_request`, `session_not_found`, `session_ended`, `turn_in_progress`, `turn_limit_reached`, `service_unavailable`.

### `POST /sessions/{sessionId}/end`

Request: no body.

Response `200`. Ending an already ended session returns the same response.

```json
{ "sessionId": "ses_8f2c1a", "status": "ended", "turnCount": 7, "endedAt": "2026-11-28T14:19:30Z" }
```

Errors: `session_not_found`, `turn_in_progress`.

### `POST /sessions/{sessionId}/assessment`

The session must be `ended` first. The request is the student's visit note, laid out like a German pulmonology outpatient note: history (Anamnese), diagnosis (Diagnose), assessment (Beurteilung) and plan (Procedere). Findings (Befund) are not sent, because the backend already knows which results the student saw.

`workingDiagnosis`, `rationale` (the assessment) and `nextStep` (the plan) are required and must not be empty after trimming. `history`, `diagnosisCertainty` (`"suspected"` or `"confirmed"`) and `differentials` are optional, so clients that send only the three required fields still work. Empty optional fields are ignored.

Request:

```json
{
  "history": "Episodic wheeze and cough for 6 months, worse with cold air and exercise. Never smoked. Office worker.",
  "workingDiagnosis": "Asthma",
  "diagnosisCertainty": "suspected",
  "differentials": "COPD, vocal cord dysfunction",
  "rationale": "Episodic wheeze and cough triggered by cold air and exercise, with symptom-free periods.",
  "nextStep": "Spirometry with bronchodilator reversibility testing."
}
```

Limits: `workingDiagnosis` up to 300 characters, `rationale` up to 2,000, `nextStep` up to 1,000, `history` up to 2,000, `differentials` up to 500.

Response `201`. The feedback fields below were agreed on 2026-11-28. The backend creates the feedback with the LLM by comparing the transcript and the assessment with the case record. Feedback can take several seconds, so the frontend shows the processing state while it waits.

```json
{
  "assessmentId": "asm_51d0",
  "sessionId": "ses_8f2c1a",
  "status": "assessed",
  "submittedAt": "2026-11-28T14:22:10Z",
  "feedback": {
    "expectedDiagnosis": "Asthma",
    "keyFindings": ["FEV₁ rose by 15% (0.32 L) after bronchodilator"],
    "summary": "You explored triggers and symptom variability well. You did not ask about family history.",
    "strengths": ["Asked about triggers such as cold air and exercise"],
    "improvements": ["Ask about a family history of asthma or allergies"],
    "testsReviewed": [{ "test": "spirometry", "label": "Spirometry", "text": "FEV₁ rose by 15% (0.32 L) after bronchodilator." }],
    "diagnosisMatches": true
  }
}
```

`diagnosisMatches` is `true` when the feedback model judges the working diagnosis to be the expected one or a clinically equivalent name. The feedback box is then shown in teal. It is missing in mock feedback and when no questions were asked.

`testsReviewed` lists the distinct recorded results shown during the interview, whether requested in chat or ordered through the picker. The feedback model uses those same results when evaluating the assessment. Older backends can omit this field.

Errors: `invalid_request`, `session_not_found`, `session_not_ended`, `assessment_already_submitted`, `service_unavailable`. If writing the feedback fails (`service_unavailable`), the session stays `ended`, so the student can submit the same assessment again. A second submission while the feedback is still being written gets the same result.

## Errors

Every non-2xx response has this body:

```json
{ "error": { "code": "session_not_found", "message": "No session exists with this ID.", "retryable": false } }
```

`message` is short, plain English that is safe to show to a student. It never contains stack traces, API keys or hidden case data. `retryable` tells the frontend whether to offer a "Try again" button.

| Code | HTTP | Retryable | When |
| --- | --- | --- | --- |
| `invalid_request` | 400 | no | A field is missing, empty, too long or has the wrong type |
| `session_not_found` | 404 | no | The `sessionId` does not exist |
| `session_ended` | 409 | no | A turn was sent after the session ended |
| `turn_in_progress` | 409 | yes | Another turn in this session is still being processed |
| `turn_limit_reached` | 409 | no | The interview already has 40 questions; end it to continue |
| `session_not_ended` | 409 | no | The assessment was sent before the session ended |
| `assessment_already_submitted` | 409 | no | An assessment for this session already exists |
| `service_unavailable` | 503 | yes | The LLM failed or timed out while writing a patient reply or feedback |
| `internal_error` | 500 | yes | Any other server error |

A TTS failure is not an error. The reply still arrives, with `audioUrl: null`.

The frontend adds one code of its own, `network_error`, for when no response arrives within 30 seconds or the connection fails. The backend returns `service_unavailable` before that 30-second limit when it cannot finish a request.

## Duplicate submissions

- The frontend sends one turn at a time and disables sending while a turn is processing.
- If the backend receives the same `clientTurnId` again, it returns the original response and does not generate a second patient reply.
- If a turn with a new `clientTurnId` arrives while another turn is still processing, the backend returns `turn_in_progress`.

## Frontend states

These states exist only in the browser and need no API calls.

| State | Meaning |
| --- | --- |
| Idle | Waiting for the student to type |
| Processing | A request is in progress (the patient is "thinking") |
| Speaking | The patient's reply is playing and its words appear in the chat one by one. Stop ends playback in the browser only and shows the rest of the text. |
| Error | The last request failed. The app shows `message` and offers "Try again" when `retryable` is true. |

## Open questions for the backend

1. **Audio format:** Will TTS audio come as a URL served by the backend or as a `data:` URL, and in which format (for example MP3)?
2. **Hosting:** Which port will the backend use, and will it enable CORS, or should the web app proxy requests to it?
3. **Word timings:** Does your TTS service return the start time of each word? If it does, we can add an optional field for exact word-by-word sync. Without it, the frontend estimates the timing from playback progress.

## Case creator

The demo backend lets teachers build cases from the same parameters as the generated patients. The `/cases` responses include the diagnosis, so only the teacher screen calls them; the student flow still never receives it before the feedback.

`POST /cases` body (`CaseDraft` in `lib/api/contract.ts`):

```json
{
  "displayName": "Greta", "age": 67, "sex": "female",
  "diagnosis": "Chronic obstructive lung disease",
  "complaint": { "easy": "I get breathless on the stairs.", "hard": "Stairs are hard lately." },
  "facts": [{ "category": "exposures", "text": "I smoked for forty years.", "hardText": "" }],
  "tests": { "spirometry": { "text": "FEV₁/FVC 0.55 after bronchodilator.", "abnormal": true } }
}
```

Name, diagnosis and the Easy complaint are required. Fact topics come from `factCategories`, test keys from `caseTests`; blank facts and tests are dropped, and a missing test is unavailable in the interview. Response `201`: `{ "caseId", "displayName", "age", "sex", "diagnosis", "custom": true }`. Saved cases are stored in `custom-cases.json` in the data directory.
