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

## Demo backend

The screens call the interview API described in [`docs/api-contract.md`](../docs/api-contract.md). Until the real backend exists, the app answers those routes itself. Each new examination gets a random patient from the generated dataset in `data/`; generate it first with `python -m pulmonology_ds_creation generate 1` from the repository root. A newly generated dataset is picked up at the next examination.

### AI patient (with an OpenAI key)

Copy `.env.example` to `.env.local` and set `OPENAI_API_KEY`. `.env.local` is ignored by Git, and the key is only used on the server. Optionally set `OPENAI_MODEL` (default `gpt-4.1-mini`).

- **One model call per question** classifies it, picks the best answers from the patient's answer bank and rephrases them. The patient never adds facts.
- **Fixed replies:** "Can't you tell?" (age, sex), "Shouldn't you tell me?" (the diagnosis), "I don't understand the question." (unclear or unrelated), "I don't know." (not covered by the case). Direct diagnosis and age questions are recognised in code without a model call.
- **Hard mode:** a vague question gets the vague Hard-mode version of the fact; a precise question gets the fact.
- **Test requests** ("Can we do spirometry?") show results copied from `assessment.json`. The model never sees the diagnosis or any test values.
- **Feedback:** one more call after the assessment writes the summary, strengths and improvements. The expected diagnosis and key findings come from the case record.
- **Limits:** 40 questions per interview, 220 output tokens per reply, 20-second timeout, no automatic retries. A failed call shows an error, and the student can try again.

Every call is logged to `logs/openai-usage.log` (ignored by Git) with time, model, status, token counts and latency, never conversation text or the key. `npm run usage` summarises the log and estimates the spend. `npm run try:live` (or `npm run try:live -- hard`) runs a scripted interview against the real model: about 10 paid calls, under $0.01.

This is a prototype: replies and feedback are AI-generated and not clinically reviewed. The screens say so.

### Mock replies (without a key)

Each question gets a **random** answer from the patient's history, whatever was asked, and feedback only shows the expected diagnosis and abnormal results. `npm run try:api` runs one mock examination in the terminal. No OpenAI calls are made.

Patient first names are chosen by the app because Synthea's are placeholders. Sessions live in server memory and reset on restart. To use a real backend instead, set `NEXT_PUBLIC_API_BASE_URL` in `.env.local` and restart.

## Main files

- `app/page.tsx`: screens and navigation
- `app/globals.css`: responsive design and card press feedback
- `app/layout.tsx`: page metadata and root layout
- `lib/api/`: API contract types, HTTP client and the session engine with mock replies
- `lib/server/`: dataset loader, AI patient and feedback (`llm-patient.ts`), OpenAI client and usage log (`openai.ts`), and the demo backend used by `app/api/sessions/`
