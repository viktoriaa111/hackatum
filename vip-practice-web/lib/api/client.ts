// The one place where the web app talks to the interview backend.
// Both the real HTTP client below and the fixtures in fixtures.ts follow this shape,
// so the screens work the same way with either.

import {
  limits,
  type ApiErrorBody,
  type ApiErrorCode,
  type AssessmentRequest,
  type AssessmentResponse,
  type CaseDraft,
  type CaseListResponse,
  type CaseSummary,
  type ClientErrorCode,
  type CreateSessionRequest,
  type CreateSessionResponse,
  type EndSessionResponse,
  type TurnRequest,
  type TurnResponse,
} from './contract.ts';

export type InterviewApi = {
  createSession(request: CreateSessionRequest): Promise<CreateSessionResponse>;
  sendTurn(sessionId: string, request: TurnRequest): Promise<TurnResponse>;
  endSession(sessionId: string): Promise<EndSessionResponse>;
  submitAssessment(sessionId: string, request: AssessmentRequest): Promise<AssessmentResponse>;
};

/** The case creator's calls (demo backend). */
export type CaseApi = {
  listCases(): Promise<CaseListResponse>;
  getCase(caseId: string): Promise<CaseDraft>;
  createCase(draft: CaseDraft): Promise<CaseSummary>;
  updateCase(caseId: string, draft: CaseDraft): Promise<CaseSummary>;
  deleteCase(caseId: string): Promise<{ deleted: true }>;
};

/** Every failed call rejects with this error, whether it came from the backend or the connection. */
export class ApiError extends Error {
  code: ApiErrorCode | ClientErrorCode;
  retryable: boolean;
  /** HTTP status, or null when no response arrived. */
  status: number | null;

  constructor(code: ApiErrorCode | ClientErrorCode, message: string, retryable: boolean, status: number | null = null) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.retryable = retryable;
    this.status = status;
  }
}

function isApiErrorBody(value: unknown): value is ApiErrorBody {
  const error = (value as ApiErrorBody | null)?.error;
  return typeof error?.code === 'string' && typeof error.message === 'string' && typeof error.retryable === 'boolean';
}

type Send = <T>(path: string, body?: unknown, method?: 'GET' | 'POST' | 'PUT' | 'DELETE') => Promise<T>;
const defaultFetch: typeof fetch = (input, init) => fetch(input, init);

function createSender(baseUrl: string, fetchImpl: typeof fetch): Send {
  const root = baseUrl.replace(/\/+$/, '');

  return async function send<T>(path: string, body?: unknown, method: 'GET' | 'POST' | 'PUT' | 'DELETE' = 'POST'): Promise<T> {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), limits.requestTimeoutMs);
    let response: Response;
    let data: unknown;
    try {
      response = await fetchImpl(root + path, {
        method,
        headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
        body: body === undefined ? undefined : JSON.stringify(body),
        signal: controller.signal,
      });
      data = await response.json().catch(() => null);
    } catch {
      throw new ApiError('network_error', 'The server did not respond. Check your connection and try again.', true);
    } finally {
      clearTimeout(timer);
    }

    if (!response.ok) {
      if (isApiErrorBody(data)) {
        throw new ApiError(data.error.code, data.error.message, data.error.retryable, response.status);
      }
      throw new ApiError('internal_error', 'The server sent an unexpected response. Try again.', response.status >= 500, response.status);
    }
    if (data === null || typeof data !== 'object') {
      throw new ApiError('internal_error', 'The server sent an unexpected response. Try again.', true, response.status);
    }
    return data as T;
  };
}

export function createHttpApi(baseUrl: string, fetchImpl: typeof fetch = defaultFetch): InterviewApi {
  const post = createSender(baseUrl, fetchImpl);
  const session = (sessionId: string) => `/sessions/${encodeURIComponent(sessionId)}`;
  return {
    createSession: request => post('/sessions', request),
    sendTurn: (sessionId, request) => post(`${session(sessionId)}/turns`, request),
    endSession: sessionId => post(`${session(sessionId)}/end`),
    submitAssessment: (sessionId, request) => post(`${session(sessionId)}/assessment`, request),
  };
}

export function createHttpCaseApi(baseUrl: string, fetchImpl: typeof fetch = defaultFetch): CaseApi {
  const send = createSender(baseUrl, fetchImpl);
  return {
    listCases: () => send('/cases', undefined, 'GET'),
    getCase: caseId => send(`/cases/${encodeURIComponent(caseId)}`, undefined, 'GET'),
    createCase: draft => send('/cases', draft),
    updateCase: (caseId, draft) => send(`/cases/${encodeURIComponent(caseId)}`, draft, 'PUT'),
    deleteCase: caseId => send(`/cases/${encodeURIComponent(caseId)}`, undefined, 'DELETE'),
  };
}
