// Serves synthetic cases and AI responses through the app's interview routes.

import { statSync } from 'node:fs';
import path from 'node:path';
import { ApiError, type InterviewApi } from '../api/client.ts';
import { fixedDemoCaseId, type CaseDraft, type CaseSummary, type CreateSessionRequest } from '../api/contract.ts';
import { sampleCase } from '../api/fixtures.ts';
import { createLocalApi, replayId } from '../api/local-backend.ts';
import { caseToDraft, deleteCustomCase, loadCustomCases, saveCustomCase, summarize, updateCustomCase, validateDraft } from './custom-cases.ts';
import { hasDataset, loadDatasetCases, type DatasetCase } from './dataset.ts';
import { createLlmResponder } from './llm-patient.ts';
import { createOpenAiChat } from './openai.ts';

/** Fast, inexpensive, and reliable with JSON schemas. Override with OPENAI_MODEL. */
export const DEFAULT_MODEL = 'gpt-4.1-mini';

// Bump when the Backend shape changes, so a running dev server rebuilds instead of reusing an old object.
const BACKEND_VERSION = 2;
const FIXED_DEMO_ID_PREFIX = 'fixed-demo-';
type Backend = { api: InterviewApi; settings: string; dir: string; cases: DatasetCase[]; customIds: Set<string> };

// Kept on globalThis so every route file shares one set of sessions, even in development.
const store = globalThis as typeof globalThis & {
  __vipDemoBackend?: Backend;
  __vipFixedDemo?: Pick<Backend, 'api' | 'settings'>;
};

function dataRoot() {
  return process.env.VIP_DATA_DIR ?? path.resolve(process.cwd(), '..', 'data');
}

/** Usage log for every OpenAI call (ignored by Git). Summarise it with `npm run usage`. */
export function usageLogFile() {
  return process.env.VIP_OPENAI_LOG ?? path.resolve(process.cwd(), 'logs', 'openai-usage.log');
}

function getAiSettings() {
  const apiKey = process.env.OPENAI_API_KEY?.trim();
  if (!apiKey) {
    throw new ApiError(
      'service_unavailable', 'The AI patient needs a server API key before you can start an interview.', true, 503,
    );
  }
  return { apiKey, model: process.env.OPENAI_MODEL?.trim() || DEFAULT_MODEL };
}

function createInterviewApi(cases: DatasetCase[], { apiKey, model }: ReturnType<typeof getAiSettings>, idPrefix?: string) {
  return createLocalApi(cases, {
    delayMs: 0,
    replySource: 'llm',
    responder: createLlmResponder(createOpenAiChat({ apiKey, model, logFile: usageLogFile() })),
    idPrefix,
  });
}

function getFixedDemoApi() {
  const ai = getAiSettings();
  const settings = [BACKEND_VERSION, ai.model, ai.apiKey.slice(-6)].join('|');
  if (store.__vipFixedDemo?.settings === settings) return store.__vipFixedDemo.api;

  const idPrefix = FIXED_DEMO_ID_PREFIX + crypto.randomUUID();
  const api = createInterviewApi([{ ...sampleCase, caseId: fixedDemoCaseId }], ai, idPrefix);
  store.__vipFixedDemo = { api, settings };
  return api;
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
  const ai = getAiSettings();
  // Rebuild when the dataset is regenerated or the key or model changes (sessions in progress are dropped).
  const settings = [BACKEND_VERSION, dir, statSync(path.join(dir, 'patients.json')).mtimeMs,
    statSync(path.join(dir, 'assessment.json')).mtimeMs, ai.model, ai.apiKey.slice(-6)].join('|');
  if (store.__vipDemoBackend?.settings === settings) return store.__vipDemoBackend;

  const generated = loadDatasetCases(dir);
  const custom = loadCustomCases(dir);
  // One shared list: cases saved later are pushed here and join the random choice.
  const cases = [...generated, ...custom];
  const api = createInterviewApi(cases, ai);
  console.log(`Demo backend: ${generated.length} Synthea patients and ${custom.length} teacher cases from ${dir}; replies: AI (${ai.model})`);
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

/** The bundled patient has its own pool, so it can start without a generated dataset. */
export function createInterview(request: CreateSessionRequest) {
  const caseId = request?.caseId;
  const fixedDemo = caseId === fixedDemoCaseId || caseId === replayId(fixedDemoCaseId);
  return (fixedDemo ? getFixedDemoApi() : getBackend().api).createSession(request);
}

/** Routes a turn, end, or assessment to the engine that created the session. */
export function respondToSession(sessionId: string, call: (api: InterviewApi) => Promise<unknown>, successStatus = 200) {
  return respondWith(() => call(sessionId.startsWith(FIXED_DEMO_ID_PREFIX) ? getFixedDemoApi() : getBackend().api), successStatus);
}

/** Runs one API call and turns the result or error into a contract response. */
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
