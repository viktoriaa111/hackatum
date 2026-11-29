# VIP Practice web

A separate Next.js App Router, React, and TypeScript version of the VIP Practice SwiftUI demo. The iPhone project is unchanged.

## Run locally

Use Node.js 22 or newer and run these commands from the repository root.

```sh
cd vip-practice-web
npm install
npm run dev
```

Open http://localhost:3000 in your browser. Stop with Control-C.

## Checks and production

```sh
npm test
npm run typecheck
npm run build
npm start
```

## Included

Responsive pastel specialty grid, Pulmonology preparation and Easy/Hard selection, patient chat, a visit note laid out like a pulmonology outpatient note (history, findings from requested tests, working diagnosis with certainty and differentials, assessment, plan), feedback, demo profile, keyboard focus styles, reduced-motion support, and a leave-examination confirmation. Only Pulmonology is clickable.

## Demo backend

The screens call the interview API described in [`docs/api-contract.md`](../docs/api-contract.md). Until the real backend exists, the app answers those routes itself. Each new examination gets a random patient from the generated dataset in `data/`; generate it first with `python -m pulmonology_ds_creation generate 1` from the repository root. A newly generated dataset is picked up at the next examination.

### AI patient (with an OpenAI key)

Copy `.env.example` to `.env.local` and set `OPENAI_API_KEY`. `.env.local` is ignored by Git, and the key is only used on the server. Optionally set `OPENAI_MODEL` (default `gpt-4.1-mini`).

- The patient generates a reply from case facts, the latest three exchanges, and the facts already disclosed. Easy gives fuller answers.
- Each Hard patient uses everyday language and has a consistent style of downplaying or emphasizing how much symptoms bother them. A broad question about an established symptom may draw a brief impression. The underlying case detail stays undisclosed and earns no credit for that turn. A focused follow-up can recover the detail, even if the question is short and relies on the conversation for context. Feedback can suggest a more precise question.
- Unrelated questions get “This is not on topic.” Gaps in the case are treated as unknown; a yes/no question about a gap gets “I don’t want to disclose this information.” A deliberately repeated question is answered in context. Retries with the same turn ID reuse the original request.
- In the chat, use **Order test** to choose an available current test for the patient. Its recorded result appears directly in the chat without a model call. Final feedback lists the results shown during the interview and uses them to evaluate the assessment.
- Prior examinations are dated and separate from tests ordered in the interview. Ask for an earlier result by naming the examination, or compare the same test across visits when both dates are recorded. Results are shown only for examinations the student names explicitly; a general request such as “run some tests” gets “Which examination would you like to do?”. Each question selects a bounded set of historical facts locally before the existing model call. Results come directly from the dataset. The patient model receives test names and can request them by key. The grading answer and test values stay out of its prompt.
- The generation command keeps earlier Synthea conditions, medication and allergy records, procedures, and selected results when available. New cohorts can also include symptoms from the separate Synthea export where an earlier age is documented. Missing history stays unknown. Older cohorts still work with their existing symptom facts. To add chart history, generate a fresh cohort or point `VIP_DATA_DIR` at a separate generated one.
- **Case creator** (sidebar, for teachers): build a patient from a name, age, sex, diagnosis, main complaint (Easy and optional Hard wording), facts by topic and the nine test results, or copy an existing patient and edit it. Saved cases go to `custom-cases.json` in the data directory (ignored by Git), join the random patient pool, and can be started directly with **Practice this case**. The AI patient answers only from these facts, so the existing interview, test and feedback rules apply unchanged. Shown only with the demo backend.
- The default model is `gpt-4.1-mini` unless you set `OPENAI_MODEL`. Allow at most one model call per question and one for completed-interview feedback, 300 output tokens for a patient turn, and no automatic retries. The interview limit is 40 questions.

Calls are logged locally in `logs/openai-usage.log` with model, status, usage, and timing. Use `npm run usage` to estimate logged spend. `npm run try:live` makes up to 11 paid text calls. Confirm budget and model before running it. Dialogue and teaching cases still need clinical and conversation review.

The browser demo requires a server key. `npm run try:api` remains a separate offline tool with mock replies and spends no API credits. Sessions reset when the server restarts. To use another backend, set `NEXT_PUBLIC_API_BASE_URL` in `.env.local` and restart.

## Patient voice

The student types; the patient's reply is read aloud, and its words appear in the chat as they are spoken (synced subtitles). The text-to-speech only reads the reply text it is given; it never writes its own answer.

### Turn it on

1. Copy `.env.example` to `.env.local` in this folder and add the OpenAI API key. The key stays on the server; `.env.local` is git-ignored.
2. Restart `npm run dev`. The terminal prints `Patient voice on (gpt-4o-mini-tts).`

The same key runs the AI patient and voice. A spoken model reply can use one chat call and one voice call. Replays reuse the audio. `VIP_VOICE=off` keeps the AI patient and disables voice. `OPENAI_TTS_MODEL` picks another voice model. `OPENAI_BASE_URL` points the voice service at a compatible proxy or local mock.

### How it works

- `POST /turns` returns the text at once with an `audioUrl`. The browser shows the text, then requests `GET /api/sessions/{id}/audio/{replyId}`.
- The server makes one TTS call per reply and streams the MP3 as it arrives, so playback starts on the first chunk. It keeps a copy, so replays, repeated turns and double requests don't pay again.
- The voice depends on the patient: marin (woman under 50), shimmer (woman 50+), ash (man under 50) or cedar (man 50+).
- Limits: 10 s to first audio, 30 s per call, 1,500 characters (longer replies stay text only and are never cut), 60 calls per interview. Nothing is retried automatically.

### What the student sees

- **Synced subtitles:** words appear as the patient says them. TTS gives no word timings, so the timing is estimated from word length and punctuation, starting at 14 characters per second and corrected after each reply that plays to the end. The audio is never delayed for this. The whole reply appears at once when the audio is stopped, blocked, failed, muted, or has not started after 2 seconds, and screen readers always get the full text. The subtitles button next to the mute button switches to showing the text instantly (useful in a loud room).
- **Test results** that the student requests appear as their own messages and are not read aloud. A reply with only test results and no patient words stays silent.
- **Speaking… / Stop** while a reply plays, and **Replay** afterwards.
- A new question stops the current reply at once. Audio from older replies never plays late.
- **Play reply** if the browser blocks autoplay. **Audio unavailable / Try again** if TTS fails; the text stays and the interview continues.
- A mute button next to the difficulty badge. Ending or leaving the interview stops the audio and cancels calls still running on the server.

### Logs

`logs/voice.log` (git-ignored) gets one JSON line per TTS call (model, voice, status, characters, bytes, first-byte and total time, request ID, token usage) and per measured reply (question → text shown, text shown → first sound). It never contains text, audio or keys.

Microphone input (asking out loud) is a possible later extension.

## Main files

- `app/page.tsx`: screens and navigation
- `app/case-creator.tsx`: the case creator screen; `lib/server/custom-cases.ts` checks, saves and converts its cases
- `app/globals.css`: responsive design and card press feedback
- `app/layout.tsx`: page metadata and root layout
- `lib/api/`: API contract types, HTTP client and the session engine with mock replies
- `lib/server/`: dataset loader, AI patient and feedback (`llm-patient.ts`), OpenAI client and usage log (`openai.ts`), text-to-speech (`speech.ts`), and the demo backend used by `app/api/sessions/` and `app/api/cases/`
- `lib/voice/`: browser audio player and the latency report


## Optional datasets

**DDXPlus for case writing.** Download the two English JSON files from the [DDXPlus release](https://doi.org/10.6084/m9.figshare.22687585). Then run `python3 -m pulmonology_ds_creation.ddxplus_reference /path/to/release` from the repository root. This creates `data/ddxplus-reference.json` with symptom and antecedent questions grouped by reference condition. DDXPlus is CC BY 4.0. Use the report to check what students can reasonably ask about, with clinical review before adding facts to a synthetic case. The app does not import DDXPlus patient rows or send the reference questions to the patient model.
