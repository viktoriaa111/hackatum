// The demo backend behind app/api/sessions/**. It serves random patients from the generated
// Synthea dataset in data/, using the random-answer engine in lib/api/local-backend.ts.
// Set NEXT_PUBLIC_API_BASE_URL to use the real backend instead; these routes are then unused.

import { statSync } from 'node:fs';
import path from 'node:path';
import { ApiError, type InterviewApi } from '../api/client.ts';
import { createLocalApi } from '../api/local-backend.ts';
import { hasDataset, loadDatasetCases } from './dataset.ts';

/** `version` is the dataset's modification time, so a newly generated dataset is loaded automatically. */
type Backend = { api: InterviewApi; dir: string; version: number };

// Kept on globalThis so every route file shares one set of sessions, even in development.
const store = globalThis as typeof globalThis & { __vipDemoBackend?: Backend };

function dataRoot() {
  return process.env.VIP_DATA_DIR ?? path.resolve(process.cwd(), '..', 'data');
}

function getBackend(): Backend {
  const dir = dataRoot();
  const cached = store.__vipDemoBackend;
  if (cached?.dir === dir && hasDataset(dir) && cached.version === statSync(path.join(dir, 'patients.json')).mtimeMs) {
    return cached;
  }
  if (!hasDataset(dir)) {
    throw new ApiError(
      'service_unavailable',
      'No generated patients found. Run `python -m pulmonology_ds_creation generate 1` in the repository root, then try again.',
      true,
      503,
    );
  }
  const version = statSync(path.join(dir, 'patients.json')).mtimeMs;
  const cases = loadDatasetCases(dir);
  console.log(`Demo backend: ${cases.length} Synthea patients from ${dir}`);
  store.__vipDemoBackend = { api: createLocalApi(cases), dir, version };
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
