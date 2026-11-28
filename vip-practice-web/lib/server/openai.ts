// Minimal OpenAI Chat Completions client for the demo backend (server only; the key never reaches the browser).
// Each call asks for JSON that matches a schema, has a time limit and is never retried automatically.
// Every call is appended to a local usage log (ignored by Git) without conversation text or credentials.

import { appendFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { ApiError } from '../api/client.ts';

export type ChatMessage = { role: 'system' | 'user'; content: string };

export type ChatRequest = {
  purpose: 'turn' | 'evaluation';
  /** Put content that stays the same first, so OpenAI can reuse it from its prompt cache. */
  messages: ChatMessage[];
  schemaName: string;
  schema: Record<string, unknown>;
  maxOutputTokens: number;
};

/** Sends one request and returns the parsed JSON answer. */
export type ChatClient = (request: ChatRequest) => Promise<unknown>;

/** One line of the usage log. Token counts are null when OpenAI didn't report them. */
export type UsageEntry = {
  time: string;
  purpose: ChatRequest['purpose'];
  model: string;
  endpoint: string;
  status: number | null;
  ok: boolean;
  requestId: string | null;
  responseId: string | null;
  latencyMs: number;
  inputTokens: number | null;
  cachedInputTokens: number | null;
  outputTokens: number | null;
  error: string | null;
};

type ChatBody = {
  id?: string;
  choices?: { finish_reason?: string; message?: { content?: string | null; refusal?: string | null } }[];
  usage?: { prompt_tokens?: number; completion_tokens?: number; prompt_tokens_details?: { cached_tokens?: number } };
  error?: { code?: string | null; type?: string };
};

const ENDPOINT = '/v1/chat/completions';

type Options = {
  apiKey: string;
  model: string;
  /** Where to append the usage log, or null for no file. */
  logFile: string | null;
  timeoutMs?: number;
  fetchImpl?: typeof fetch;
  onUsage?: (entry: UsageEntry) => void;
};

export function createOpenAiChat({ apiKey, model, logFile, timeoutMs = 20_000, fetchImpl = (input, init) => fetch(input, init), onUsage }: Options): ChatClient {
  const unavailable = () =>
    new ApiError('service_unavailable', 'The AI patient is unavailable right now. Try again in a moment.', true, 503);

  return async request => {
    const started = Date.now();
    const entry: UsageEntry = {
      time: new Date(started).toISOString(),
      purpose: request.purpose,
      model,
      endpoint: ENDPOINT,
      status: null,
      ok: false,
      requestId: null,
      responseId: null,
      latencyMs: 0,
      inputTokens: null,
      cachedInputTokens: null,
      outputTokens: null,
      error: null,
    };
    try {
      const response = await fetchImpl(`https://api.openai.com${ENDPOINT}`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${apiKey}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model,
          messages: request.messages,
          max_completion_tokens: request.maxOutputTokens,
          response_format: { type: 'json_schema', json_schema: { name: request.schemaName, strict: true, schema: request.schema } },
        }),
        signal: AbortSignal.timeout(timeoutMs),
      });
      entry.status = response.status;
      entry.requestId = response.headers.get('x-request-id');
      const body = (await response.json().catch(() => null)) as ChatBody | null;
      entry.responseId = body?.id ?? null;
      entry.inputTokens = body?.usage?.prompt_tokens ?? null;
      entry.cachedInputTokens = body?.usage?.prompt_tokens_details?.cached_tokens ?? null;
      entry.outputTokens = body?.usage?.completion_tokens ?? null;
      if (!response.ok) {
        entry.error = body?.error?.code ?? body?.error?.type ?? `http_${response.status}`;
        throw unavailable();
      }
      const choice = body?.choices?.[0];
      if (choice?.finish_reason !== 'stop' || typeof choice.message?.content !== 'string') {
        entry.error = choice?.message?.refusal ? 'refusal' : `finish_${choice?.finish_reason ?? 'missing'}`;
        throw unavailable();
      }
      const parsed: unknown = JSON.parse(choice.message.content);
      entry.ok = true;
      return parsed;
    } catch (error) {
      // Only the error type is recorded, never a message that could contain conversation text.
      entry.error ??= error instanceof Error ? error.name : 'unknown_error';
      throw error instanceof ApiError ? error : unavailable();
    } finally {
      entry.latencyMs = Date.now() - started;
      writeUsage(logFile, entry);
      onUsage?.(entry);
    }
  };
}

function writeUsage(logFile: string | null, entry: UsageEntry) {
  if (!logFile) return;
  try {
    mkdirSync(path.dirname(logFile), { recursive: true });
    appendFileSync(logFile, `${JSON.stringify(entry)}\n`);
  } catch (error) {
    console.error('Could not write the OpenAI usage log:', error instanceof Error ? error.message : error);
  }
}
