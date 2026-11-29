import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ApiError, createHttpApi, createHttpCaseApi } from './client.ts';

type Call = { url: string; init?: RequestInit };

function fakeFetch(status: number, body: unknown, calls: Call[] = []): typeof fetch {
  return async (input, init) => {
    calls.push({ url: String(input), init });
    const text = typeof body === 'string' ? body : JSON.stringify(body);
    return new Response(text, { status, headers: { 'Content-Type': 'application/json' } });
  };
}

test('sends JSON to the contract route and returns the response', async () => {
  const calls: Call[] = [];
  const api = createHttpApi('http://127.0.0.1:8000/', fakeFetch(200, { turnId: 't1', clientTurnId: 'c1', patient: { text: 'Hi', audioUrl: null } }, calls));
  const reply = await api.sendTurn('ses 1', { clientTurnId: 'c1', text: 'Hello' });
  assert.equal(reply.patient.text, 'Hi');
  assert.equal(calls[0].url, 'http://127.0.0.1:8000/sessions/ses%201/turns');
  assert.equal(calls[0].init?.method, 'POST');
  assert.equal(calls[0].init?.body, JSON.stringify({ clientTurnId: 'c1', text: 'Hello' }));
});

test('orders an exact clinical test as a structured chat turn', async () => {
  const calls: Call[] = [];
  const result = { test: 'spirometry', label: 'Spirometry', text: 'FEV₁/FVC 0.65' };
  const api = createHttpApi('http://api.test', fakeFetch(200, {
    turnId: 't2', clientTurnId: 'c2', patient: { text: '', audioUrl: null }, results: [result],
  }, calls));
  const reply = await api.sendTurn('s1', { clientTurnId: 'c2', testKey: 'spirometry' });
  assert.equal(calls[0].url, 'http://api.test/sessions/s1/turns');
  assert.equal(calls[0].init?.body, JSON.stringify({ clientTurnId: 'c2', testKey: 'spirometry' }));
  assert.deepEqual(reply.results, [result]);
});

test('ending a session sends no body', async () => {
  const calls: Call[] = [];
  const api = createHttpApi('http://api.test', fakeFetch(200, { sessionId: 's1', status: 'ended', turnCount: 0, endedAt: '' }, calls));
  await api.endSession('s1');
  assert.equal(calls[0].url, 'http://api.test/sessions/s1/end');
  assert.equal(calls[0].init?.body, undefined);
});

test('turns a contract error body into an ApiError', async () => {
  const api = createHttpApi('http://api.test', fakeFetch(409, { error: { code: 'turn_in_progress', message: 'Still answering.', retryable: true } }));
  await assert.rejects(api.endSession('s1'), (error: unknown) => {
    assert.ok(error instanceof ApiError);
    assert.equal(error.code, 'turn_in_progress');
    assert.equal(error.message, 'Still answering.');
    assert.equal(error.retryable, true);
    assert.equal(error.status, 409);
    return true;
  });
});

test('reports an unexpected error page as internal_error', async () => {
  const api = createHttpApi('http://api.test', fakeFetch(502, '<html>Bad gateway</html>'));
  await assert.rejects(api.endSession('s1'), (error: unknown) => error instanceof ApiError && error.code === 'internal_error' && error.retryable);
});

test('reports a failed connection as network_error', async () => {
  const api = createHttpApi('http://api.test', async () => {
    throw new TypeError('fetch failed');
  });
  await assert.rejects(api.createSession({ difficulty: 'easy' }), (error: unknown) => error instanceof ApiError && error.code === 'network_error' && error.retryable);
});

test('the case creator lists and reads cases with GET and saves one with POST', async () => {
  const calls: Call[] = [];
  const cases = createHttpCaseApi('http://api.test', fakeFetch(200, { cases: [] }, calls));
  await cases.listCases();
  await cases.getCase('custom 1');
  await cases.createCase({ displayName: 'Greta', age: 67, sex: 'female', diagnosis: 'COPD', complaint: { easy: 'Breathless.', hard: '' }, facts: [], tests: {} });
  assert.deepEqual(calls.map(call => [call.init?.method, call.url]), [
    ['GET', 'http://api.test/cases'], ['GET', 'http://api.test/cases/custom%201'], ['POST', 'http://api.test/cases'],
  ]);
  assert.equal(calls[0].init?.body, undefined);
});
