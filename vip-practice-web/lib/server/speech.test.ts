// Mocked tests for the patient voice: no network, no API credits.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import type { CreateSessionResponse, PatientInfo, TurnResponse } from '../api/contract.ts';
import { createSpeech, voiceFor, type SpeechLogEntry, type SpeechOptions } from './speech.ts';

const patient: PatientInfo = { displayName: 'Anna', age: 47, sex: 'female' };
const created = (sessionId = 'ses_1', openingText = 'Hi. My daughter said I should come in.'): CreateSessionResponse => ({
  sessionId, status: 'active', difficulty: 'easy', patient, opening: { text: openingText, audioUrl: null }, createdAt: '2026-11-28T14:05:00Z',
});
const turn = (turnId: string, text: string): TurnResponse => ({ turnId, clientTurnId: `c_${turnId}`, patient: { text, audioUrl: null }, results: [] });

const b64 = (text: string) => Buffer.from(text).toString('base64');
const sse = (...events: object[]) => events.map(event => `data: ${JSON.stringify(event)}\n\n`).join('');
const encoder = new TextEncoder();

/** A Response whose body arrives in the given pieces. */
function streamed(pieces: string[], init: ResponseInit) {
  return new Response(new ReadableStream({
    start(controller) {
      for (const piece of pieces) controller.enqueue(encoder.encode(piece));
      controller.close();
    },
  }), init);
}
const okEvents = (...pieces: string[]) => streamed(pieces, { status: 200, headers: { 'content-type': 'text/event-stream', 'x-request-id': 'req_1' } });

function setup(respond: (init: RequestInit) => Response | Promise<Response>, options: SpeechOptions = {}) {
  const calls: { url: string; body: Record<string, unknown> }[] = [];
  const logs: SpeechLogEntry[] = [];
  const fetchImpl = (async (url: string | URL | Request, init?: RequestInit) => {
    calls.push({ url: String(url), body: JSON.parse(String(init?.body)) });
    return respond(init ?? {});
  }) as typeof fetch;
  const speech = createSpeech({ apiKey: 'sk-test', fetchImpl, log: entry => logs.push(entry), ...options });
  return { speech, calls, logs };
}

const audioOf = async (response: Response) => Buffer.from(await response.arrayBuffer()).toString();
const replyIdOf = (url: string | null) => decodeURIComponent(String(url).split('/').pop() ?? '');

test('voice follows sex and age, with 50 counted as older', () => {
  assert.equal(voiceFor({ displayName: 'A', age: 49, sex: 'female' }), 'marin');
  assert.equal(voiceFor({ displayName: 'A', age: 50, sex: 'female' }), 'shimmer');
  assert.equal(voiceFor({ displayName: 'B', age: 25, sex: 'male' }), 'ash');
  assert.equal(voiceFor({ displayName: 'B', age: 60, sex: 'male' }), 'cedar');
});

test('without an API key every reply is text only and nothing is called', async () => {
  let called = false;
  const speech = createSpeech({ fetchImpl: (async () => { called = true; return new Response(); }) as typeof fetch });
  assert.equal(speech.enabled, false);
  const session = speech.attachToSession(created());
  assert.equal(session.opening.audioUrl, null);
  assert.equal(speech.attachToTurn('ses_1', turn('turn_1', 'Yes.')).patient.audioUrl, null);
  assert.equal((await speech.stream('ses_1', 'opening')).status, 404);
  assert.equal(called, false);
});

test('streams the exact reply text as MP3 and logs usage without text', async () => {
  const { speech, calls, logs } = setup(() => okEvents(
    sse({ type: 'speech.audio.delta', audio: b64('ID3-') }),
    sse({ type: 'speech.audio.delta', audio: b64('frames') }),
    sse({ type: 'speech.audio.done', usage: { input_tokens: 12, output_tokens: 80, total_tokens: 92 } }),
  ));
  const session = speech.attachToSession(created());
  assert.equal(session.opening.audioUrl, '/api/sessions/ses_1/audio/opening');

  const response = await speech.stream('ses_1', 'opening');
  assert.equal(response.status, 200);
  assert.equal(response.headers.get('content-type'), 'audio/mpeg');
  assert.equal(await audioOf(response), 'ID3-frames');

  assert.equal(calls.length, 1);
  assert.equal(calls[0].url, 'https://api.openai.com/v1/audio/speech');
  assert.equal(calls[0].body.input, 'Hi. My daughter said I should come in.');
  assert.equal(calls[0].body.voice, 'marin');
  assert.equal(calls[0].body.model, 'gpt-4o-mini-tts');
  assert.equal(calls[0].body.stream_format, 'sse');

  assert.equal(logs.length, 1);
  assert.equal(logs[0].status, 'completed');
  assert.equal(logs[0].bytes, 10);
  assert.equal(logs[0].totalTokens, 92);
  assert.equal(logs[0].requestId, 'req_1');
  assert.equal(JSON.stringify(logs[0]).includes('daughter'), false);
});

test('an audio event split across network chunks is still decoded', async () => {
  const event = sse({ type: 'speech.audio.delta', audio: b64('whole') });
  const { speech } = setup(() => okEvents(event.slice(0, 15), event.slice(15)));
  speech.attachToSession(created());
  assert.equal(await audioOf(await speech.stream('ses_1', 'opening')), 'whole');
});

test('a plain audio stream is passed through', async () => {
  const { speech } = setup(() => streamed(['raw', 'mp3'], { status: 200, headers: { 'content-type': 'audio/mpeg' } }));
  speech.attachToSession(created());
  assert.equal(await audioOf(await speech.stream('ses_1', 'opening')), 'rawmp3');
});

test('replay, parallel requests and a repeated turn reuse one TTS call', async () => {
  const { speech, calls } = setup(() => okEvents(sse({ type: 'speech.audio.delta', audio: b64('audio') })));
  speech.attachToSession(created());
  const first = speech.attachToTurn('ses_1', turn('turn_1', 'About three weeks ago.'));
  const repeated = speech.attachToTurn('ses_1', turn('turn_1', 'About three weeks ago.'));
  assert.equal(first.patient.audioUrl, repeated.patient.audioUrl);

  const [a, b] = await Promise.all([speech.stream('ses_1', 'turn_1'), speech.stream('ses_1', 'turn_1')]);
  assert.equal(await audioOf(a), 'audio');
  assert.equal(await audioOf(b), 'audio');
  const replay = await speech.stream('ses_1', 'turn_1');
  assert.equal(replay.headers.get('content-length'), '5');
  assert.equal(await audioOf(replay), 'audio');
  assert.equal(calls.length, 1);
});

test('a failed TTS call returns 503, is logged, and is only retried on a new request', async () => {
  let attempt = 0;
  const { speech, calls, logs } = setup(() => {
    attempt += 1;
    return attempt === 1
      ? Response.json({ error: { code: 'insufficient_quota', message: 'no credit' } }, { status: 429 })
      : okEvents(sse({ type: 'speech.audio.delta', audio: b64('ok') }));
  });
  speech.attachToSession(created());
  const failed = await speech.stream('ses_1', 'opening');
  assert.equal(failed.status, 503);
  assert.equal(((await failed.json()) as { error: { code: string } }).error.code, 'audio_unavailable');
  assert.equal(logs[0].status, 'failed');
  assert.equal(logs[0].httpStatus, 429);
  assert.equal(logs[0].errorCode, 'insufficient_quota');
  assert.equal(calls.length, 1);

  // "Try again" in the browser makes a new request.
  assert.equal(await audioOf(await speech.stream('ses_1', 'opening')), 'ok');
  assert.equal(calls.length, 2);
});

test('a TTS call with no audio before the timeout gives up', async () => {
  const { speech, logs } = setup(init => new Promise((_, reject) => {
    init.signal?.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')));
  }), { firstByteTimeoutMs: 20 });
  speech.attachToSession(created());
  assert.equal((await speech.stream('ses_1', 'opening')).status, 503);
  assert.equal(logs[0].status, 'timeout');
});

test('a stream that breaks after the first audio ends with an error', async () => {
  const { speech, logs } = setup(() => okEvents(
    sse({ type: 'speech.audio.delta', audio: b64('part') }),
    sse({ type: 'error', error: { code: 'server_error' } }),
  ));
  speech.attachToSession(created());
  const response = await speech.stream('ses_1', 'opening');
  assert.equal(response.status, 200);
  await assert.rejects(response.arrayBuffer());
  assert.equal(logs[0].status, 'failed');
});

test('empty or very long replies are not read aloud, and the text is never cut', () => {
  const { speech, calls } = setup(() => okEvents(), { maxChars: 20 });
  speech.attachToSession(created());
  assert.equal(speech.attachToTurn('ses_1', turn('turn_1', '   ')).patient.audioUrl, null);
  const long = speech.attachToTurn('ses_1', turn('turn_2', 'This answer is far too long to read.'));
  assert.equal(long.patient.audioUrl, null);
  assert.equal(long.patient.text, 'This answer is far too long to read.');
  assert.equal(calls.length, 0);
});

test('unknown sessions and replies get 404, so the browser cannot request arbitrary text', async () => {
  const { speech } = setup(() => okEvents());
  speech.attachToSession(created());
  assert.equal((await speech.stream('ses_other', 'opening')).status, 404);
  assert.equal((await speech.stream('ses_1', 'turn_404')).status, 404);
  assert.equal(speech.attachToTurn('ses_other', turn('turn_1', 'Hello.')).patient.audioUrl, null);
});

test('ending the interview cancels audio still being generated', async () => {
  let aborted = false;
  const { speech, logs } = setup(init => new Promise((_, reject) => {
    init.signal?.addEventListener('abort', () => { aborted = true; reject(new DOMException('aborted', 'AbortError')); });
  }));
  speech.attachToSession(created());
  const pending = speech.stream('ses_1', 'opening');
  speech.forgetSession('ses_1');
  assert.equal((await pending).status, 503);
  assert.equal(aborted, true);
  assert.equal(logs[0].status, 'aborted');
  assert.equal((await speech.stream('ses_1', 'opening')).status, 404);
});

test('each session has a cap on TTS calls', async () => {
  const { speech, calls } = setup(() => okEvents(sse({ type: 'speech.audio.delta', audio: b64('a') })), { maxCallsPerSession: 1 });
  speech.attachToSession(created());
  const url = speech.attachToTurn('ses_1', turn('turn_1', 'Yes.')).patient.audioUrl;
  assert.equal((await speech.stream('ses_1', 'opening')).status, 200);
  assert.equal((await speech.stream('ses_1', replyIdOf(url))).status, 429);
  assert.equal(calls.length, 1);
});

test('the oldest session is dropped when too many are kept', async () => {
  const { speech } = setup(() => okEvents(), { maxSessions: 1 });
  speech.attachToSession(created('ses_1'));
  speech.attachToSession(created('ses_2'));
  assert.equal((await speech.stream('ses_1', 'opening')).status, 404);
});

test('a turn with only test results stays silent and keeps its results', () => {
  const { speech, calls } = setup(() => okEvents());
  speech.attachToSession(created());
  const results = [{ test: 'temperature', label: 'Temperature', text: '36.8 °C' }];
  const reply = speech.attachToTurn('ses_1', { ...turn('turn_1', ''), results });
  assert.equal(reply.patient.audioUrl, null);
  assert.deepEqual(reply.results, results);
  assert.equal(calls.length, 0);
});
