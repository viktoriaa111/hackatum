# VIP Practice web

Next.js App Router, React, and TypeScript prototype for patient interview practice.

## Run locally

Use Node.js 22 or newer. From the repository root:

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

Responsive pastel specialty grid, Pulmonology preparation and Easy/Hard selection, simulated patient chat, diagnosis and feedback, demo profile, keyboard focus styles, reduced-motion support, and a leave-examination confirmation.

Only Pulmonology is clickable. Patient conversation and cardiac diagnosis feedback intentionally retain the original SwiftUI demo content. Responses use local keyword matching, not an AI API. Session data lives in React state and resets on refresh. No backend, account registration, or patient data storage is connected.

## Main files

- `app/page.tsx`: screens and navigation
- `app/globals.css`: responsive design and card press feedback
- `lib/patient.ts`: original patient replies and evaluation rules
- `app/layout.tsx`: page metadata and root layout
