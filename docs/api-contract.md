# Interview API contract

**Status: draft v0.5 (issue #6 adds the patient voice).** The frontend proposed this draft, and whoever builds the backend needs to agree to it. None of these routes are implemented yet. Until the backend exists, the web app uses temporary fixtures with these same shapes and shows a visible "Demo data" label. The TypeScript copy of these types lives in `vip-practice-web/lib/api/contract.ts`. Change both files together.

## How the interview works

The student types; the patient speaks.

1. The student types a question in the browser.
2. The backend loads the case facts for this session from the Synthea database. These are filtered records with LLM-added symptom details.
3. The backend sends the facts, the conversation so far and the difficulty to the LLM. Easy patients answer clearly and fully; hard patients give short, vague answers in everyday language that need follow-up questions.
4. The backend returns the reply text at once.
5. The browser requests the reply's audio. The backend reads exactly that text aloud with text-to-speech (TTS) and streams it, so playback starts as soon as the first audio arrives.
6. The chat shows the words as they are spoken, with timing estimated in the browser (TTS gives no word timings). Whenever the audio is not playing normally, the whole text is shown at once.

Students only type. Speaking to the patient with a microphone is a possible later extension.

## Basics

- All requests and responses use JSON (`Content-Type: application/json`).
- **API keys stay on the backend.** The LLM and TTS API keys are never sent to the browser or stored in the web app.
- The base URL is configurable in the web app through `NEXT_PUBLIC_API_BASE_URL`, for example `http://127.0.0.1:8000`. If the backend runs on a different origin from the web app (`http://127.0.0.1:3000`), it must allow that origin through CORS.
- IDs are opaque strings. The frontend never parses them.
- Timestamps use ISO 8601 in UTC, for example `2026-11-28T14:05:00Z`.
- `difficulty` is `"easy"` or `"hard"`.
- A session moves through these states: `active` → `ended` → `assessed`.
- **The student never chooses a case.** The backend picks one at random when a session starts, so the student cannot tell the diagnosis from the case they picked.
- **Hidden data stays on the server until the assessment.** No response includes the diagnosis, the answer key, chart findings, or the grading rubric before the student submits the assessment. Only the assessment response reveals the expected diagnosis and key findings, as part of the feedback.

## Patient replies

Every patient reply, including the opening line, has this shape:

```json
{ "text": "About three weeks ago, I think.", "audioUrl": "/api/sessions/ses_8f2c1a/audio/turn_3" }
```

- `text` is exactly what the audio says. The chat reveals it word by word during playback, or in full straight away when there is no audio, and the feedback step uses it too. The backend sends no word timings.
- `audioUrl` is where the browser streams the spoken reply (MP3), as a same-origin path or an absolute URL. Requesting it starts the TTS call, so the text never waits for audio. Requesting it again (replay) returns the same audio without a new TTS call.
- `audioUrl` is `null` when the reply is text only: the voice is off (no API key), or the text is empty or too long to read aloud. The interview carries on as normal.
- If the audio request fails, it returns an error (for example `503 audio_unavailable`). The text stays visible, the browser shows "Audio unavailable" with a Try again button, and the student can keep asking questions. Nothing is retried automatically.

### `GET /sessions/{sessionId}/audio/{replyId}`

Streams the spoken version of one reply that the backend already returned (`replyId` is `opening` or the turn ID). It never reads text sent by the browser.

- `200` with `Content-Type: audio/mpeg`, streamed as it is generated.
- `404 audio_not_found`: no such session or reply, or the session has ended.
- `429 audio_limit_reached`: the interview reached its TTS call limit.
- `503 audio_unavailable`: TTS failed or produced no audio in time.

## Routes

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/sessions` | Start an interview with a random case at the chosen difficulty |
| `POST` | `/sessions/{sessionId}/turns` | Send one typed question and get the patient's reply text and audio URL |
| `GET` | `/sessions/{sessionId}/audio/{replyId}` | Stream the spoken reply |
| `POST` | `/sessions/{sessionId}/end` | End the interview |
| `POST` | `/sessions/{sessionId}/assessment` | Submit the working diagnosis, rationale and next step, and get feedback |

### `POST /sessions`

Request:

```json
{ "difficulty": "hard" }
```

Response `201`. `patient` holds only the information shown in the interview header. `opening` is the patient's first line, which the browser plays before the student asks anything.

```json
{
  "sessionId": "ses_8f2c1a",
  "status": "active",
  "difficulty": "hard",
  "patient": { "displayName": "Anna", "age": 47, "sex": "female" },
  "opening": { "text": "Hi. My daughter said I should come in.", "audioUrl": "/api/sessions/ses_8f2c1a/audio/opening" },
  "createdAt": "2026-11-28T14:05:00Z"
}
```

Errors: `invalid_request`, `service_unavailable`.

### `POST /sessions/{sessionId}/turns`

The browser creates a new `clientTurnId` (a UUID) for each question. A retry of the same question reuses the same ID.

Request:

```json
{ "clientTurnId": "0b6f2e7a-3c1d-4e59-9a0f-1d2c3b4a5e6f", "text": "When did the cough start?" }
```

`text` is 1–1,000 characters after trimming.

Response `200`:

```json
{
  "turnId": "turn_3",
  "clientTurnId": "0b6f2e7a-3c1d-4e59-9a0f-1d2c3b4a5e6f",
  "patient": { "text": "About three weeks ago, I think.", "audioUrl": "/api/sessions/ses_8f2c1a/audio/turn_3" }
}
```

Errors: `invalid_request`, `session_not_found`, `session_ended`, `turn_in_progress`, `service_unavailable`.

### `POST /sessions/{sessionId}/end`

Request: no body.

Response `200`. Ending an already ended session returns the same response.

```json
{ "sessionId": "ses_8f2c1a", "status": "ended", "turnCount": 7, "endedAt": "2026-11-28T14:19:30Z" }
```

Errors: `session_not_found`, `turn_in_progress`.

### `POST /sessions/{sessionId}/assessment`

The session must be `ended` first. All three fields are required and must not be empty after trimming.

Request:

```json
{
  "workingDiagnosis": "Asthma",
  "rationale": "Episodic wheeze and cough triggered by cold air and exercise, with symptom-free periods.",
  "nextStep": "Spirometry with bronchodilator reversibility testing."
}
```

Limits: `workingDiagnosis` up to 300 characters, `rationale` up to 2,000, `nextStep` up to 1,000.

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
    "improvements": ["Ask about a family history of asthma or allergies"]
  }
}
```

Errors: `invalid_request`, `session_not_found`, `session_not_ended`, `assessment_already_submitted`, `service_unavailable`.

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
