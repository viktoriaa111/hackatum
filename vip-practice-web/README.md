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

- Each new examination gets a random patient from the generated dataset in `data/`. Generate it first with `python -m pulmonology_ds_creation generate 1` from the repository root. A newly generated dataset is picked up at the next examination; sessions already in progress are dropped.
- Each question gets a **random** answer from that patient's history, whatever was asked. Easy uses the truthful answers; Hard adds the patient's Hard-mode replies. There is no LLM and no voice yet.
- Feedback shows the expected diagnosis and abnormal results. The interview is not graded.
- Patient first names are chosen by the app because Synthea's are placeholders. Sessions live in server memory and reset on restart.

The screens show a "Demo data" label while the demo backend is in use. To use a real backend, set `NEXT_PUBLIC_API_BASE_URL` in `.env.local` and restart.

`npm run try:api` (or `npm run try:api -- hard`) runs one demo examination in the terminal.

## Main files

- `app/page.tsx`: screens and navigation
- `app/globals.css`: responsive design and card press feedback
- `app/layout.tsx`: page metadata and root layout
- `lib/api/`: API contract types, HTTP client and the random-reply engine
- `lib/server/`: dataset loader and demo backend used by `app/api/sessions/`
