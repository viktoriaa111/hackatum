// The demo backend behind app/api/sessions/**. It serves random patients from the generated
// Synthea dataset in data/. With OPENAI_API_KEY set (in .env.local), an AI model understands each
// question and writes the replies and feedback (lib/server/llm-patient.ts). Without a key, replies are
// MOCK random answers (lib/api/local-backend.ts). Set NEXT_PUBLIC_API_BASE_URL to use a real backend instead.

import { statSync } from 'node:fs';
import path from 'node:path';
import { ApiError, type InterviewApi } from '../api/client.ts';
import { createLocalApi } from '../api/local-backend.ts';
import { hasDataset, loadDatasetCases } from './dataset.ts';
import { createLlmResponder } from './llm-patient.ts';
import { createOpenAiChat } from './openai.ts';

/** Fast, inexpensive, and reliable with JSON schemas. Override with OPENAI_MODEL. */
export const DEFAULT_MODEL = 'gpt-4.1-mini';

type Backend = { api: InterviewApi; settings: string };

// Kept on globalThis so every route file shares one set of sessions, even in development.
const store = globalThis as typeof globalThis & { __vipDemoBackend?: Backend };

function dataRoot() {
  return process.env.VIP_DATA_DIR ?? path.resolve(process.cwd(), '..', 'data');
}

/** Usage log for every OpenAI call (ignored by Git). Summarise it with `npm run usage`. */
export function usageLogFile() {
  return process.env.VIP_OPENAI_LOG ?? path.resolve(process.cwd(), 'logs', 'openai-usage.log');
}

function getBackend(): Backend {
  const dir = dataRoot();
  if (!hasDataset(dir)) {
    throw new ApiError(
      'service_unavailable',
      'No generated patients found. Run `python -m pulmonology_ds_creation generate 1` in the repository root, then try again.',
      true,
      503,
    );
  }
  const apiKey = process.env.OPENAI_API_KEY?.trim();
  const model = process.env.OPENAI_MODEL?.trim() || DEFAULT_MODEL;
  // Rebuild when the dataset is regenerated or the key or model changes (sessions in progress are dropped).
  const settings = [dir, statSync(path.join(dir, 'patients.json')).mtimeMs, apiKey ? `${model}:${apiKey.slice(-6)}` : 'random'].join('|');
  if (store.__vipDemoBackend?.settings === settings) return store.__vipDemoBackend;

  const cases = loadDatasetCases(dir);
  const api = apiKey
    ? createLocalApi(cases, {
        delayMs: 0,
        replySource: 'llm',
        responder: createLlmResponder(createOpenAiChat({ apiKey, model, logFile: usageLogFile() })),
      })
    : createLocalApi(cases, { replySource: 'random' });
  console.log(`Demo backend: ${cases.length} Synthea patients from ${dir}; replies: ${apiKey ? `AI (${model})` : 'random mock (no OPENAI_API_KEY)'}`);
  store.__vipDemoBackend = { api, settings };
  return store.__vipDemoBackend;
}

/** Runs one API call and turns the result or error into a contract response. */
export async function respond(call: (api: InterviewApi) => Promise<unknown>, successStatus = 200): Promise<Response> {
  try {
    return Response.json(await call(getBackend().api), { status: successStatus });
  } catch (error) {
    if (error instanceof ApiError && error.status) {
      return Response.json({ error: { code: error.code, message: error.message, retryable: error.retryable } }, { status: error.status });
    }
    console.error('Demo backend error:', error);
    return Response.json(
      { error: { code: 'internal_error', message: 'Something went wrong on the server. Try again.', retryable: true } },
      { status: 500 },
    );
  }
}

/** The request body as JSON, or null when it is missing or not JSON (the engine then reports invalid_request). */
export async function readBody<T>(request: Request): Promise<T> {
  return (await request.json().catch(() => null)) as T;
}
