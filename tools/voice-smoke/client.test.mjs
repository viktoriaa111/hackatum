import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { runInNewContext } from 'node:vm';

const html = await readFile(new URL('./index.html', import.meta.url), 'utf8');
const source = html.split('<script type="module">')[1].split('</script>')[0];
async function setup({ playbackFails = false, recorderFails = false, profiles = [] } = {}) {
  const nodes = new Map(), frames = [], sent = [], requests = [], recorders = [];
  let channel, peer, playCount = 0;
  const element = () => ({ textContent: '', disabled: false, value: 'Hello?', children: [],
    append(...items) { this.children.push(...items); },
    pause() {}, removeAttribute() {}, load() {}, canPlayType() { return 'probably'; },
    async play() { if (this === nodes.get('audio')) { playCount++; if (playbackFails) throw new Error('blocked'); } },
  });
  const get = id => { if (!nodes.has(id)) nodes.set(id, element()); return nodes.get(id); };
  class Peer {
    constructor() { peer = this; }
    addTransceiver(kind, options) { assert.equal(kind, 'audio'); assert.equal(options.direction, 'recvonly'); }
    createDataChannel() { channel = { readyState: 'open', send: data => sent.push(JSON.parse(data)), close() {} }; return channel; }
    async createOffer() { return { sdp: 'v=0\nm=audio' }; }
    async setLocalDescription() {}
    async setRemoteDescription() { await this.ontrack({ streams: [{}] }); channel.onopen(); }
    close() {}
  }
  class Context {
    async resume() {}
    async close() {}
    createMediaStreamSource() { return { connect() {} }; }
    createMediaStreamDestination() { return { stream: {} }; }
  }
  class Recorder {
    static isTypeSupported() { return true; }
    constructor(stream, options) {
      if (recorderFails) throw new Error('unsupported');
      assert.ok(stream);
      assert.equal(options.mimeType, 'audio/webm;codecs=opus');
      recorders.push(this); this.mimeType = options.mimeType;
    }
    start() { this.state = 'recording'; }
    stop() { this.state = 'inactive'; this.ondataavailable({ data: new Blob(['audio']) }); this.onstop(); }
  }
  await runInNewContext(`(async () => { ${source} })()`, {
    document: { getElementById: get, createElement: element }, window: { addEventListener() {} },
    navigator: {}, RTCPeerConnection: Peer, MediaRecorder: Recorder, AudioContext: Context, Blob,
    URL: { createObjectURL: () => 'blob:test', revokeObjectURL() {} },
    requestAnimationFrame: fn => frames.push(fn), performance: { now: () => 100 },
    setTimeout: (fn, ms) => { if (ms === 300) fn(); return 1; }, clearTimeout() {}, AbortSignal,
    fetch: async url => {
      requests.push(url);
      if (url === '/config') return { json: async () => ({ live: true, keyPresent: true, attempted: false, sessionLimitMs: 30000, profiles, sampleText: "Hello, I've had a cough for a few days." }) };
      return { ok: true, text: async () => 'v=0\nm=audio' };
    },
  });
  return { get, sent, requests, recorders, get playCount() { return playCount; },
    async submit(text = 'Hello?') { get('question').value = text; await get('form').onsubmit({ preventDefault() {} }); },
    event(value) { channel.onmessage({ data: JSON.stringify(value) }); },
    async paint() { while (frames.length) frames.shift()(); await Promise.resolve(); await Promise.resolve(); },
    get reply() { return get('conversation').children.at(-1).children[1]; },
    get status() { return get('conversation').children.at(-1).children[2]; },
  };
}
const transcript = { type: 'response.output_audio_transcript.done', transcript: 'Hello!' };
const completed = { type: 'response.done', response: { status: 'completed', usage: { total_tokens: 12 } } };
const ended = { type: 'output_audio_buffer.stopped' };

test('buffers audio silently, paints complete text before playback, and keeps usage', async () => {
  const app = await setup(); await app.submit();
  assert.ok(app.get('remote').srcObject, 'remote WebRTC stream must have a media-element sink');
  assert.equal(app.get('remote').volume, 0, 'live remote sink stays silent until buffered replay');
  assert.equal(app.sent[0].item.content[0].type, 'input_text');
  assert.equal(app.sent[1].type, 'response.create');
  assert.equal(app.playCount, 0);
  app.event({ type: 'response.output_audio_transcript.delta', delta: 'Hel' });
  app.event(ended); await app.paint();
  assert.equal(app.playCount, 0, 'buffered audio cannot play with partial text');
  app.event(transcript);
  assert.equal(app.reply.textContent, 'Hello!');
  assert.equal(app.playCount, 0, 'wait for text paint');
  await app.paint(); assert.equal(app.playCount, 1);
  app.event(completed);
  assert.match(app.get('log').textContent, /total_tokens/);
  assert.equal(app.get('start').disabled, false);
});

test('blocked playback keeps complete text and allows the next typed turn', async () => {
  const app = await setup({ playbackFails: true }); await app.submit();
  app.event(transcript); app.event(completed); app.event(ended); await app.paint();
  assert.match(app.status.textContent, /Playback unavailable/);
  assert.equal(app.reply.textContent, 'Hello!');
  await app.submit('Another question');
  assert.equal(app.get('conversation').children.length, 2);
  assert.equal(app.requests.filter(x => x === '/session').length, 1);
});

test('skips older buffered autoplay when a newer question is submitted', async () => {
  const app = await setup(); await app.submit();
  app.event(transcript); app.event(completed); app.event(ended);
  await app.submit('Next'); await app.paint();
  assert.equal(app.playCount, 0);
});

test('unsupported audio buffering still permits text conversation', async () => {
  const app = await setup({ recorderFails: true }); await app.submit();
  app.event(transcript); app.event(completed); await app.paint();
  assert.equal(app.reply.textContent, 'Hello!');
  assert.equal(app.get('start').disabled, false);
  assert.equal(app.playCount, 0);
});

test('partial failed reply is marked interrupted and never spoken', async () => {
  const app = await setup(); await app.submit();
  app.event({ type: 'response.output_audio_transcript.delta', delta: 'Partial' });
  app.event({ type: 'response.done', response: { status: 'failed' } });
  await app.paint();
  assert.match(app.status.textContent, /interrupted/);
  assert.equal(app.playCount, 0);
  assert.equal(app.get('start').disabled, false);
});


test('profile sample locks voice, passes selection, limits paid turns and offers free download', async () => {
  const app = await setup({ profiles: [{ id: 'woman-50-plus', label: 'Woman — 50 and over', voice: 'shimmer' }] });
  app.get('profile').value = 'woman-50-plus';
  app.get('profile').onchange();
  assert.equal(app.get('question').readOnly, true);
  assert.equal(app.get('question').value, "Hello, I've had a cough for a few days.");
  await app.submit(app.get('question').value);
  assert.ok(app.requests.includes('/session?profile=woman-50-plus'));
  assert.equal(app.get('profile').disabled, true);
  app.event(transcript); app.event(completed); app.event(ended); await app.paint();
  assert.equal(app.get('start').disabled, true, 'one paid sample per profile connection');
  assert.equal(app.get('download').hidden, false);
  assert.equal(app.get('download').download, 'woman-50-plus.webm');
  assert.equal(app.get('download').href, 'blob:test');
  app.get('stop').onclick();
  assert.equal(app.get('download').hidden, false, 'completed sample survives stopping the paid connection');
});
