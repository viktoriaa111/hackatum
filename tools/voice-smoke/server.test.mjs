import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Readable } from 'node:stream';
import { makeServer } from './server.mjs';

const sdp = 'v=0\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n';
async function setup(t, options) {
  const app = makeServer(options);
  const url = 'http://127.0.0.1:3210';
  t.after(() => app.hangup());
  // Exercise the real HTTP request handler without network or listening sockets.
  const call = (path, method, origin = url, payload = sdp) => new Promise(resolve => {
    const req = Readable.from([payload]);
    Object.assign(req, { method, url: path, headers: {
      host: '127.0.0.1:3210', origin, 'content-type': 'application/sdp',
    } });
    let status, headers;
    const res = { destroyed: false, headersSent: false,
      writeHead(code, values) { status = code; headers = values; this.headersSent = true; },
      end(body) { resolve(new Response(body, { status, headers })); },
    };
    app.server.emit('request', req, res);
  });
  const post = (path = '/session', origin = url) => call(path, 'POST', origin);
  return { post, get: path => call(path, 'GET'), diagnostic: (body, origin = url) => call('/diagnostics', 'POST', origin, JSON.stringify(body)) };
}

test('offline mode blocks paid calls and never exposes the key', async t => {
  let calls = 0;
  const { get, post } = await setup(t, { key: 'secret-test-key', request: () => { calls++; } });
  assert.equal((await post()).status, 403);
  const config = await get('/config').then(r => r.text());
  assert.ok(!config.includes('secret-test-key'));
  assert.equal(calls, 0);
});

test('concurrent clicks create at most one call; server watchdog hangs it up', async t => {
  const calls = [];
  let release;
  const gate = new Promise(resolve => { release = resolve; });
  const { post } = await setup(t, { live: true, key: 'test', sessionLimitMs: 30,
    request: async (url, options) => {
      calls.push(url);
      if (url.endsWith('/hangup')) return new Response(null, { status: 200 });
      const session = JSON.parse(options.body.get('session'));
      assert.equal(session.audio.input.turn_detection, null);
      assert.equal(session.max_output_tokens, 256);
      await gate;
      return new Response(sdp, { status: 201, headers: { location: '/v1/realtime/calls/rtc_test' } });
    } });
  const first = post();
  // Wait for the mocked upstream request, not a fixed sleep.
  while (!calls.length) await new Promise(resolve => setImmediate(resolve));
  assert.equal((await post()).status, 409);
  release();
  assert.equal((await first).status, 200);
  await new Promise(resolve => setTimeout(resolve, 70));
  assert.deepEqual(calls, ['https://api.openai.com/v1/realtime/calls',
    'https://api.openai.com/v1/realtime/calls/rtc_test/hangup']);
});

test('upstream failure is not retried and cross-origin requests are rejected', async t => {
  let calls = 0;
  const { post } = await setup(t, { live: true, key: 'test', request: async () => {
    calls++; return new Response('private upstream details', { status: 429 });
  } });
  assert.equal((await post('/session', 'https://other.example')).status, 403);
  assert.equal(calls, 0);
  const result = await post();
  assert.equal(result.status, 502);
  assert.match(await result.text(), /Quota or rate limit/);
  assert.equal((await post()).status, 409);
  assert.equal(calls, 1);
});

test('stopping while setup is pending hangs up the eventual call', async t => {
  let release;
  const gate = new Promise(resolve => { release = resolve; });
  let started = false, hungUp = false;
  const { post } = await setup(t, { live: true, key: 'test', request: async url => {
    if (url.endsWith('/hangup')) { hungUp = true; return new Response(null); }
    started = true; await gate;
    return new Response(sdp, { status: 201, headers: { location: '/v1/realtime/calls/rtc_test' } });
  } });
  const pending = post();
  while (!started) await new Promise(resolve => setImmediate(resolve));
  await post('/stop'); release();
  while (!hungUp) await new Promise(resolve => setImmediate(resolve));
  assert.equal((await pending).status, 409);
});


test('diagnostics save only approved metadata and reject other origins', async t => {
  const entries = [];
  const { diagnostic } = await setup(t, { record: async entry => entries.push(entry) });
  const result = await diagnostic({ event: 'response', totalTokens: 132, status: 'completed', key: 'private', text: 'private conversation', errorName: 'sk-secret' });
  assert.equal(result.status, 200);
  assert.equal(entries[0].totalTokens, 132);
  assert.equal(entries[0].status, 'completed');
  assert.ok(!JSON.stringify(entries).includes('private'));
  assert.ok(!JSON.stringify(entries).includes('sk-secret'));
  assert.equal((await diagnostic({ event: 'response' }, 'https://other.example')).status, 403);
  assert.equal((await diagnostic({ event: 'unknown' })).status, 400);
  assert.equal(entries.length, 1);
});


test('all four profiles select their voice, short sample instructions, token cap and usage labels', async t => {
  const expected = [
    ['woman-under-50', 'marin', '35-year-old', 'feminine'],
    ['woman-50-plus', 'shimmer', '65-year-old', 'feminine'],
    ['man-under-50', 'ash', '35-year-old', 'masculine'],
    ['man-50-plus', 'cedar', '65-year-old', 'masculine'],
  ];
  for (const [id, voice, age, delivery] of expected) {
    const entries = [];
    const { post, diagnostic } = await setup(t, { live: true, key: 'test', record: async entry => entries.push(entry), request: async (url, options) => {
      if (url.endsWith('/hangup')) return new Response(null);
      const session = JSON.parse(options.body.get('session'));
      assert.equal(session.audio.output.voice, voice);
      assert.equal(session.max_output_tokens, 128);
      assert.ok(session.instructions.includes(age));
      assert.ok(session.instructions.includes(delivery));
      assert.ok(session.instructions.includes("Hello, I've had a cough for a few days."));
      return new Response(sdp, { status: 201, headers: { location: '/v1/realtime/calls/rtc_test' } });
    } });
    assert.equal((await post('/session?profile=' + id)).status, 200);
    await diagnostic({ event: 'response', responseId: 'resp_123', outputAudioTokens: 69, inputTextTokens: 45 });
    assert.equal(entries[0].profile, id);
    assert.equal(entries[0].voice, voice);
    assert.equal(entries[1].responseId, 'resp_123');
    assert.equal(entries[1].outputAudioTokens, 69);
    assert.equal(entries[1].model, 'gpt-realtime-mini');
  }
});

test('unknown profiles fail before spending or reserving the live attempt', async t => {
  let calls = 0;
  const { post } = await setup(t, { live: true, key: 'test', request: async () => { calls++; return new Response(null, { status: 429 }); } });
  assert.equal((await post('/session?profile=unknown')).status, 400);
  assert.equal(calls, 0);
  assert.equal((await post('/session')).status, 502);
  assert.equal(calls, 1);
});
