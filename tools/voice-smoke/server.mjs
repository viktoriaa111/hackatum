import { createServer } from 'node:http';
import { readFile, appendFile, mkdir } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { PROFILES, SAMPLE_TEXT, profileInstructions } from './profiles.mjs';

export const REPLY_INSTRUCTIONS = "Answer the typed message in English in one or two short sentences. This is a general text-and-voice connectivity test, not a patient simulation. Do not invent patient facts.";
export const SESSION_LIMIT_MS = 30_000;

// Standalone diagnostic: no Next.js dependencies and no access to teaching cases.
export function makeServer({ live = false, key = '', model = 'gpt-realtime-mini',
  request = fetch, sessionLimitMs = SESSION_LIMIT_MS, record = async () => {} } = {}) {
  let attempted = false;
  let selectedProfile;
  let selectedVoice = 'marin';
  let callId;
  let timer;
  let stopped = false;
  let diagnosticCount = 0;
  const save = async entry => {
    try { await record({ timestamp: new Date().toISOString(), model, profile: selectedProfile?.id ?? 'conversation', voice: selectedVoice, ...entry }); }
    catch { console.error('Diagnostic log could not be saved.'); }
  };
  async function hangup() {
    stopped = true;
    clearTimeout(timer);
    if (!callId) return;
    const id = callId;
    callId = undefined;
    try {
      const r = await request(`https://api.openai.com/v1/realtime/calls/${id}/hangup`, {
        method: 'POST', headers: { Authorization: `Bearer ${key}` },
        signal: AbortSignal.timeout(5000),
      });
      if (!r.ok) console.error(`Hangup returned HTTP ${r.status}. Close the browser tab.`);
    } catch { console.error('Hangup failed. Close the browser tab; final usage is unconfirmed.'); }
  }
  const server = createServer(async (req, res) => {
    const send = (status, body, type = 'text/plain') => {
      res.writeHead(status, { 'Content-Type': type, 'Cache-Control': 'no-store',
        'X-Content-Type-Options': 'nosniff' });
      res.end(body);
    };
    try {
      const origin = `http://${req.headers.host}`;
      if (!/^127\.0\.0\.1:\d+$/.test(req.headers.host ?? '')) return send(403, 'Localhost only.');
      if (req.method === 'GET' && req.url === '/audio-check') {
        return send(200, await readFile(new URL('./audio-check.html', import.meta.url)), 'text/html');
      }
      if (req.method === 'GET' && req.url === '/') {
        return send(200, await readFile(new URL('./index.html', import.meta.url)), 'text/html');
      }
      if (req.method === 'GET' && req.url === '/config') {
        return send(200, JSON.stringify({ live, keyPresent: Boolean(key), attempted,
          model, sessionLimitMs, profiles: PROFILES.map(({ id, label, voice }) => ({ id, label, voice })), sampleText: SAMPLE_TEXT }), 'application/json');
      }
      if (req.method !== 'POST') return send(404, 'Not found.');
      if (req.headers.origin !== origin) return send(403, 'Use the local test page.');
      if (req.url === '/diagnostics') {
        if (diagnosticCount >= 200) return send(429, 'Diagnostic limit reached.');
        let raw = '';
        for await (const chunk of req) {
          raw += chunk;
          if (raw.length > 4096) return send(413, 'Diagnostic too large.');
        }
        let input;
        try { input = JSON.parse(raw); } catch { return send(400, 'Invalid diagnostic.'); }
        const events = ['response', 'buffered', 'playback', 'playback_error', 'buffer_error', 'media_error', 'signal', 'stop'];
        if (!input || !events.includes(input.event)) return send(400, 'Invalid diagnostic event.');
        const entry = { event: input.event };
        // Only known metadata is persisted. Never save text, audio, keys, or raw error messages.
        for (const field of ['turn', 'bytes', 'latencyMs', 'totalTokens', 'inputTokens', 'outputTokens', 'peak', 'rms', 'volume', 'errorCode', 'inputTextTokens', 'inputAudioTokens', 'cachedInputTokens', 'outputTextTokens', 'outputAudioTokens']) {
          if (Number.isFinite(input[field])) entry[field] = input[field];
        }
        for (const field of ['muted', 'paused']) if (typeof input[field] === 'boolean') entry[field] = input[field];
        if (['completed', 'failed', 'cancelled', 'incomplete'].includes(input.status)) entry.status = input.status;
        if (['NotAllowedError', 'NotSupportedError', 'AbortError', 'InvalidStateError', 'Error'].includes(input.errorName)) entry.errorName = input.errorName;
        if (typeof input.responseId === 'string' && /^resp_[A-Za-z0-9_-]{1,150}$/.test(input.responseId)) entry.responseId = input.responseId;
        diagnosticCount++;
        await save(entry);
        return send(200, 'Saved.');
      }
      if (req.url === '/stop') { await hangup(); return send(200, 'Stopped.'); }
      const target = new URL(req.url, origin);
      if (target.pathname !== '/session') return send(404, 'Not found.');
      const profileId = target.searchParams.get('profile');
      const profile = profileId ? PROFILES.find(item => item.id === profileId) : undefined;
      if (profileId && !profile) return send(400, 'Unknown voice profile. No API call made.');
      if (!live || !key) return send(403, 'Live mode and OPENAI_API_KEY are required. No API call made.');
      if (attempted) return send(409, 'One attempt per server run. Restart only when you intend another paid test.');
      if (req.headers['content-type'] !== 'application/sdp') return send(415, 'Expected application/sdp.');
      let sdp = '';
      for await (const chunk of req) {
        sdp += chunk;
        if (sdp.length > 32_768) return send(413, 'Offer too large.');
      }
      if (!sdp.startsWith('v=0') || !sdp.includes('m=audio')) return send(400, 'Invalid audio offer.');
      // Reserve before the network request: failures never trigger automatic retries.
      attempted = true;
      selectedProfile = profile; selectedVoice = profile?.voice ?? 'marin';
      const body = new FormData();
      body.set('sdp', sdp);
      body.set('session', JSON.stringify({
        type: 'realtime', model, output_modalities: ['audio'], max_output_tokens: profile ? 128 : 256,
        instructions: profile ? profileInstructions(profile) : REPLY_INSTRUCTIONS,
        audio: { input: { turn_detection: null }, output: { voice: selectedVoice } },
        tools: [],
      }));
      const upstream = await request('https://api.openai.com/v1/realtime/calls', {
        method: 'POST', headers: { Authorization: `Bearer ${key}` }, body,
        signal: AbortSignal.timeout(15_000),
      });
      await save({ event: 'session', endpoint: '/v1/realtime/calls', httpStatus: upstream.status, requestId: upstream.headers.get('x-request-id') ?? undefined });
      if (!upstream.ok) {
        // Do not forward upstream payloads, which might contain configuration or secrets.
        const hint = ({ 401: 'Invalid key.', 403: 'Model/project permission denied.',
          429: 'Quota or rate limit reached.' })[upstream.status] ?? 'Check model access and server configuration.';
        return send(502, `OpenAI HTTP ${upstream.status}. ${hint} No retry was made.`);
      }
      const location = upstream.headers.get('location') ?? '';
      callId = location.match(/\/calls\/([\w-]+)$/)?.[1];
      if (!callId) return send(502, 'API returned no call ID; cannot enforce server hangup. Close the tab.');
      timer = setTimeout(() => void hangup(), sessionLimitMs);
      if (stopped || res.destroyed) {
        await hangup();
        if (!res.destroyed) send(409, 'Test stopped during setup. No retry was made.');
        return;
      }
      const answer = await upstream.text();
      if (!answer.startsWith('v=0')) { await hangup(); return send(502, 'API returned an unexpected SDP answer.'); }
      send(200, answer, 'application/sdp');
    } catch {
      await hangup();
      if (!res.headersSent && !res.destroyed) send(502, 'Request failed or timed out. No retry was made.');
    }
  });
  server.on('close', () => clearTimeout(timer));
  return { server, hangup };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const live = process.argv.includes('--live');
  const app = makeServer({ live, key: process.env.OPENAI_API_KEY,
    model: process.env.OPENAI_REALTIME_MODEL || 'gpt-realtime-mini',
    record: async entry => {
      const directory = new URL('./logs/', import.meta.url);
      await mkdir(directory, { recursive: true, mode: 0o700 });
      await appendFile(new URL('voice-test.log', directory), JSON.stringify(entry) + '\n', { mode: 0o600 });
    } });
  app.server.listen(3210, '127.0.0.1', () => console.log(
    `Open http://127.0.0.1:3210 — ${live ? 'LIVE: one paid attempt allowed' : 'OFFLINE: API calls blocked'}`));
  for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, async () => {
    await app.hangup(); app.server.close();
  });
}
