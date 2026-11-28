// Serves synthetic cases and AI responses through the app's interview routes.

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
  if (!apiKey) {
    throw new ApiError(
      'service_unavailable', 'The AI patient needs a server API key before you can start an interview.', true, 503,
    );
  }
  const model = process.env.OPENAI_MODEL?.trim() || DEFAULT_MODEL;
  // Rebuild when the dataset is regenerated or the key or model changes (sessions in progress are dropped).
  const settings = [dir, statSync(path.join(dir, 'patients.json')).mtimeMs,
    statSync(path.join(dir, 'assessment.json')).mtimeMs, model, apiKey.slice(-6)].join('|');
  if (store.__vipDemoBackend?.settings === settings) return store.__vipDemoBackend;

  const cases = loadDatasetCases(dir);
  const api = createLocalApi(cases, {
    delayMs: 0,
    replySource: 'llm',
    responder: createLlmResponder(createOpenAiChat({ apiKey, model, logFile: usageLogFile() })),
  });
  console.log(`Demo backend: ${cases.length} Synthea patients from ${dir}; replies: AI (${model})`);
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
