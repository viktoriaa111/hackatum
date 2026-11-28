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
  const call = (path, method, origin = url) => new Promise(resolve => {
    const req = Readable.from([sdp]);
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
  return { post, get: path => call(path, 'GET') };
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
