// Serves synthetic cases and AI responses through the app's interview routes.

import { statSync } from 'node:fs';
import path from 'node:path';
import { ApiError, type InterviewApi } from '../api/client.ts';
import { createLocalApi } from '../api/local-backend.ts';
import type { CaseDraft, CaseSummary } from '../api/contract.ts';
import { caseToDraft, deleteCustomCase, loadCustomCases, saveCustomCase, summarize, updateCustomCase, validateDraft } from './custom-cases.ts';
import { hasDataset, loadDatasetCases, type DatasetCase } from './dataset.ts';
import { createLlmResponder } from './llm-patient.ts';
import { createOpenAiChat } from './openai.ts';

/** Fast, inexpensive, and reliable with JSON schemas. Override with OPENAI_MODEL. */
export const DEFAULT_MODEL = 'gpt-4.1-mini';

// Bump when the Backend shape changes, so a running dev server rebuilds instead of reusing an old object.
const BACKEND_VERSION = 2;
type Backend = { api: InterviewApi; settings: string; dir: string; cases: DatasetCase[]; customIds: Set<string> };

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
  const settings = [BACKEND_VERSION, dir, statSync(path.join(dir, 'patients.json')).mtimeMs,
    statSync(path.join(dir, 'assessment.json')).mtimeMs, model, apiKey.slice(-6)].join('|');
  if (store.__vipDemoBackend?.settings === settings) return store.__vipDemoBackend;

  const generated = loadDatasetCases(dir);
  const custom = loadCustomCases(dir);
  // One shared list: cases saved later are pushed here and join the random choice.
  const cases = [...generated, ...custom];
  const api = createLocalApi(cases, {
    delayMs: 0,
    replySource: 'llm',
    responder: createLlmResponder(createOpenAiChat({ apiKey, model, logFile: usageLogFile() })),
  });
  console.log(`Demo backend: ${generated.length} Synthea patients and ${custom.length} teacher cases from ${dir}; replies: AI (${model})`);
  store.__vipDemoBackend = { api, settings, dir, cases, customIds: new Set(custom.map(item => item.caseId)) };
  return store.__vipDemoBackend;
}

/** Teacher cases first (newest first), then the generated patients. */
export function listCases(): CaseSummary[] {
  const { cases, customIds } = getBackend();
  const custom = cases.filter(item => customIds.has(item.caseId)).reverse().map(item => summarize(item, true));
  return [...custom, ...cases.filter(item => !customIds.has(item.caseId)).map(item => summarize(item, false))];
}

/** The editable facts of any case, as a starting point for a new one. */
export function getCaseDraft(caseId: string): CaseDraft {
  const found = getBackend().cases.find(item => item.caseId === caseId);
  if (!found) throw new ApiError('invalid_request', 'No case exists with this ID.', false, 404);
  return caseToDraft(found);
}

/** Checks and saves a teacher's case; it can be practised right away. */
export function createCase(body: unknown): CaseSummary {
  const backend = getBackend();
  const created = saveCustomCase(backend.dir, validateDraft(body));
  backend.cases.push(created);
  backend.customIds.add(created.caseId);
  return summarize(created, true);
}

function teacherCase(backend: Backend, caseId: string): number {
  const index = backend.cases.findIndex(item => item.caseId === caseId);
  if (index < 0 || !backend.customIds.has(caseId)) {
    throw new ApiError('invalid_request', 'Only cases made in the case creator can be changed.', false, 404);
  }
  return index;
}

/** Saves changes to a teacher's case. Interviews already running keep the old version. */
export function updateCase(caseId: string, body: unknown): CaseSummary {
  const backend = getBackend();
  const index = teacherCase(backend, caseId);
  const updated = updateCustomCase(backend.dir, caseId, validateDraft(body));
  backend.cases[index] = updated;
  return summarize(updated, true);
}

/** Removes a teacher's case from the pool and from custom-cases.json. */
export function deleteCase(caseId: string): { deleted: true } {
  const backend = getBackend();
  const index = teacherCase(backend, caseId);
  deleteCustomCase(backend.dir, caseId);
  backend.cases.splice(index, 1);
  backend.customIds.delete(caseId);
  return { deleted: true };
}

/** Runs one API call and turns the result or error into a contract response. */
export async function respond(call: (api: InterviewApi) => Promise<unknown>, successStatus = 200): Promise<Response> {
  return respondWith(() => call(getBackend().api), successStatus);
}

/** Like respond, for calls that don't go through the interview API. */
export async function respondWith(call: () => unknown, successStatus = 200): Promise<Response> {
  try {
    return Response.json(await call(), { status: successStatus });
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
