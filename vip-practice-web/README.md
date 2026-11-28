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

- The patient generates a reply from case facts, the latest three exchanges, and the facts already disclosed. Easy gives fuller answers. Hard uses everyday language, may hesitate on broad questions, and gives the requested detail after a focused follow-up.
- Unrelated questions get “This is not on topic.” Gaps in the case are treated as unknown. A deliberately repeated question is answered in context. Retries with the same turn ID reuse the original request.
- Prior examinations are dated and separate from tests ordered in the interview. Ask for earlier results or compare the same test across visits when both dates are recorded. Each question selects a bounded set of historical facts locally before the existing model call. Results come directly from the dataset. The patient model receives test names and can request them by key. The grading answer and test values stay out of its prompt.
- The generation command keeps earlier Synthea conditions, medication and allergy records, procedures, and selected results when available. New cohorts can also include symptoms from the separate Synthea export where an earlier age is documented. Missing history stays unknown. Older cohorts still work with their existing symptom facts. To add chart history, generate a fresh cohort or point `VIP_DATA_DIR` at a separate generated one.
- The default model is `gpt-4.1-mini` unless you set `OPENAI_MODEL`. Allow at most one model call per question and one for completed-interview feedback, 300 output tokens for a patient turn, and no automatic retries. The interview limit is 40 questions.

Calls are logged locally in `logs/openai-usage.log` with model, status, usage, and timing. Use `npm run usage` to estimate logged spend. `npm run try:live` makes up to 11 paid text calls. Confirm budget and model before running it. Dialogue and teaching cases still need clinical and conversation review.

The browser demo requires a server key. `npm run try:api` remains a separate offline tool with mock replies and spends no API credits. Sessions reset when the server restarts. To use another backend, set `NEXT_PUBLIC_API_BASE_URL` in `.env.local` and restart.

## Main files

- `app/page.tsx`: screens and navigation
- `app/globals.css`: responsive design and card press feedback
- `app/layout.tsx`: page metadata and root layout
- `lib/api/`: API contract types, HTTP client and the session engine with mock replies
- `lib/server/`: dataset loader, AI patient and feedback (`llm-patient.ts`), OpenAI client and usage log (`openai.ts`), and the demo backend used by `app/api/sessions/`


## Optional datasets

**DDXPlus for case writing.** Download the two English JSON files from the [DDXPlus release](https://doi.org/10.6084/m9.figshare.22687585). Then run `python3 -m pulmonology_ds_creation.ddxplus_reference /path/to/release` from the repository root. This creates `data/ddxplus-reference.json` with symptom and antecedent questions grouped by reference condition. DDXPlus is CC BY 4.0. Use the report to check what students can reasonably ask about, with clinical review before adding facts to a synthetic case. The app does not import DDXPlus patient rows or send the reference questions to the patient model.
