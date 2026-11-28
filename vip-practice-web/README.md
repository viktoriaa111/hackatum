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

Responsive pastel specialty grid, Pulmonology preparation and Easy/Hard selection, patient chat, a three-field assessment (working diagnosis, rationale, recommended next step), feedback, demo profile, keyboard focus styles, reduced-motion support, and a leave-examination confirmation. Only Pulmonology is clickable.

## Demo backend (mock replies)

The screens call the interview API described in [`docs/api-contract.md`](../docs/api-contract.md). Until the real backend exists, the app answers those routes itself:

- Each new examination gets a random patient from the generated dataset in `data/`. Generate it first with `python -m pulmonology_ds_creation generate 5` from the repository root. A newly generated dataset is picked up at the next examination; sessions already in progress are dropped.
- Each question gets a **random** answer from that patient's history, whatever was asked. Easy uses the truthful answers; Hard adds the patient's Hard-mode replies. There is no LLM yet. Replies are read aloud when the patient voice is on (see below).
- Feedback shows the expected diagnosis and abnormal results. The interview is not graded.
- Patient first names are chosen by the app because Synthea's are placeholders. Sessions live in server memory and reset on restart.

The screens show a "Demo data" label while the demo backend is in use. To use a real backend, set `NEXT_PUBLIC_API_BASE_URL` in `.env.local` and restart.

`npm run try:api` (or `npm run try:api -- hard`) runs one demo examination in the terminal.

## Patient voice

The student types; the patient's reply is read aloud, and its words appear in the chat as they are spoken (synced subtitles). The text-to-speech only reads the reply text it is given; it never writes its own answer.

### Turn it on

1. Copy `.env.example` to `.env.local` in this folder and add the OpenAI API key. The key stays on the server; `.env.local` is git-ignored.
2. Restart `npm run dev`. The terminal prints `Patient voice on (gpt-4o-mini-tts).`

Without a key the terminal prints `Patient voice off` and the interview shows text only. `OPENAI_TTS_MODEL` picks another model, `VIP_VOICE=off` turns the voice off, and `OPENAI_BASE_URL` points at a compatible proxy or a local fake TTS server for free browser tests. **Every spoken reply is a paid API call.** Replays are free.

### How it works

- `POST /turns` returns the text at once with an `audioUrl`. The browser shows the text, then requests `GET /api/sessions/{id}/audio/{replyId}`.
- The server makes one TTS call per reply and streams the MP3 as it arrives, so playback starts on the first chunk. It keeps a copy, so replays, repeated turns and double requests don't pay again.
- The voice depends on the patient: marin (woman under 50), shimmer (woman 50+), ash (man under 50) or cedar (man 50+).
- Limits: 10 s to first audio, 30 s per call, 1,500 characters (longer replies stay text only and are never cut), 60 calls per interview. Nothing is retried automatically.

### What the student sees

- **Synced subtitles:** words appear as the patient says them. TTS gives no word timings, so the timing is estimated from word length and punctuation, starting at 14 characters per second and corrected after each reply that plays to the end. The audio is never delayed for this. The whole reply appears at once when the audio is stopped, blocked, failed, muted, or has not started after 2 seconds, and screen readers always get the full text. The subtitles button next to the mute button switches to showing the text instantly (useful in a loud room).
- **Speaking… / Stop** while a reply plays, and **Replay** afterwards.
- A new question stops the current reply at once. Audio from older replies never plays late.
- **Play reply** if the browser blocks autoplay. **Audio unavailable / Try again** if TTS fails; the text stays and the interview continues.
- A mute button next to the difficulty badge. Ending or leaving the interview stops the audio and cancels calls still running on the server.

### Logs

`logs/voice.log` (git-ignored) gets one JSON line per TTS call (model, voice, status, characters, bytes, first-byte and total time, request ID, token usage) and per measured reply (question → text shown, text shown → first sound). It never contains text, audio or keys.

Microphone input (asking out loud) is a possible later extension.

## Main files

- `app/page.tsx`: screens and navigation
- `app/globals.css`: responsive design and card press feedback
- `app/layout.tsx`: page metadata and root layout
- `lib/api/`: API contract types, HTTP client and the random-reply engine
- `lib/server/`: dataset loader, demo backend, and text-to-speech (`speech.ts`) used by `app/api/sessions/`
- `lib/voice/`: browser audio player and the latency report
