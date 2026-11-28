// The OpenAI client with a fake fetch: no network calls and no credit spent.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { ApiError } from '../api/client.ts';
import { createOpenAiChat, type ChatRequest, type UsageEntry } from './openai.ts';

const request: ChatRequest = {
  purpose: 'turn',
  messages: [{ role: 'system', content: 'Rules' }, { role: 'user', content: 'Secret question about my cough' }],
  schemaName: 'patient_turn',
  schema: { type: 'object' },
  maxOutputTokens: 50,
};

function setup(respond: () => Promise<Response>) {
  const logFile = path.join(mkdtempSync(path.join(tmpdir(), 'vip-log-')), 'usage.log');
  const calls: { url: string; init?: RequestInit }[] = [];
  const entries: UsageEntry[] = [];
  const chat = createOpenAiChat({
    apiKey: 'sk-test-key',
    model: 'gpt-4.1-mini',
    logFile,
    fetchImpl: async (input, init) => {
      calls.push({ url: String(input), init });
      return respond();
    },
    onUsage: entry => entries.push(entry),
  });
  return { chat, calls, entries, logFile };
}

const json = (status: number, body: unknown) =>
  async () => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', 'x-request-id': 'req_1' } });
const completion = (content: string, finish = 'stop') => ({
  id: 'chatcmpl_1',
  choices: [{ finish_reason: finish, message: { content } }],
  usage: { prompt_tokens: 1200, completion_tokens: 40, prompt_tokens_details: { cached_tokens: 1024 } },
});

test('sends the model, schema and token limit, and returns the parsed JSON', async () => {
  const { chat, calls } = setup(json(200, completion('{"intent":"answer"}')));
  assert.deepEqual(await chat(request), { intent: 'answer' });
  assert.equal(calls[0].url, 'https://api.openai.com/v1/chat/completions');
  const body = JSON.parse(String(calls[0].init?.body));
  assert.equal(body.model, 'gpt-4.1-mini');
  assert.equal(body.max_completion_tokens, 50);
  assert.equal(body.response_format.json_schema.name, 'patient_turn');
  assert.equal(body.response_format.json_schema.strict, true);
  assert.equal((calls[0].init?.headers as Record<string, string>).Authorization, 'Bearer sk-test-key');
});

test('logs usage without conversation text or the key', async () => {
  const { chat, entries, logFile } = setup(json(200, completion('{"intent":"answer"}')));
  await chat(request);
  const logged = readFileSync(logFile, 'utf8');
  assert.doesNotMatch(logged, /Secret question|sk-test-key|intent/);
  assert.equal(entries.length, 1);
  assert.deepEqual(
    { ...entries[0], time: 'x', latencyMs: 0 },
    {
      time: 'x', purpose: 'turn', model: 'gpt-4.1-mini', endpoint: '/v1/chat/completions', status: 200, ok: true,
      requestId: 'req_1', responseId: 'chatcmpl_1', latencyMs: 0, inputTokens: 1200, cachedInputTokens: 1024, outputTokens: 40, error: null,
    },
  );
});

test('an HTTP error becomes a retryable service_unavailable error and is logged', async () => {
  const { chat, entries } = setup(json(429, { error: { code: 'rate_limit_exceeded', message: 'Slow down' } }));
  await assert.rejects(chat(request), (error: unknown) => error instanceof ApiError && error.code === 'service_unavailable' && error.retryable);
  assert.equal(entries[0].status, 429);
  assert.equal(entries[0].error, 'rate_limit_exceeded');
  assert.equal(entries[0].ok, false);
});

test('a cut-off answer is an error, but its usage is still recorded', async () => {
  const { chat, entries } = setup(json(200, completion('{"intent":', 'length')));
  await assert.rejects(chat(request), ApiError);
  assert.equal(entries[0].error, 'finish_length');
  assert.equal(entries[0].outputTokens, 40);
});

test('a failed connection is logged with unknown usage, not zero', async () => {
  const { chat, entries } = setup(async () => {
    throw new TypeError('fetch failed');
  });
  await assert.rejects(chat(request), ApiError);
  assert.equal(entries[0].error, 'TypeError');
  assert.equal(entries[0].status, null);
  assert.equal(entries[0].inputTokens, null);
});
