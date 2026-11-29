// The switch between the real backend and the demo backend.
// Unset (default): the app calls its own demo backend at /api, which serves random Synthea patients
// with AI-generated replies (lib/server/demo-backend.ts).
// Set NEXT_PUBLIC_API_BASE_URL (for example in .env.local) to use the real backend, then restart `npm run dev`.

import { createHttpApi, createHttpCaseApi, type CaseApi, type InterviewApi } from './client.ts';

// Next.js inlines this at build time, so it must be written out in full here.
const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL;

/** True while the app uses the demo backend. The screens must show a visible "Demo data" label whenever this is true. */
export const usingDemoBackend = !baseUrl;

export const api: InterviewApi = createHttpApi(baseUrl || '/api');
export const fixedDemoApi: InterviewApi = usingDemoBackend ? api : createHttpApi('/api');

/** The case creator's calls. Only the demo backend serves them, so the creator is hidden otherwise. */
export const caseApi: CaseApi = createHttpCaseApi(baseUrl || '/api');

export { ApiError, type CaseApi, type InterviewApi } from './client.ts';
export * from './contract.ts';
