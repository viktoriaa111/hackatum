import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';

export const FIXED_REPLY = "Hello, I'm Michael. This is a voice test.";
export const SESSION_LIMIT_MS = 30_000;

// Standalone diagnostic: no Next.js dependencies and no access to teaching cases.
export function makeServer({ live = false, key = '', model = 'gpt-realtime-mini',
  request = fetch, sessionLimitMs = SESSION_LIMIT_MS } = {}) {
  let attempted = false;
  let callId;
  let timer;
  let stopped = false;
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
      if (req.method === 'GET' && req.url === '/') {
        return send(200, await readFile(new URL('./index.html', import.meta.url)), 'text/html');
      }
      if (req.method === 'GET' && req.url === '/config') {
        return send(200, JSON.stringify({ live, keyPresent: Boolean(key), attempted,
          model, reply: FIXED_REPLY, sessionLimitMs }), 'application/json');
      }
      if (req.method !== 'POST') return send(404, 'Not found.');
      if (req.headers.origin !== origin) return send(403, 'Use the local test page.');
      if (req.url === '/stop') { await hangup(); return send(200, 'Stopped.'); }
      if (req.url !== '/session') return send(404, 'Not found.');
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
      const body = new FormData();
      body.set('sdp', sdp);
      body.set('session', JSON.stringify({
        type: 'realtime', model, output_modalities: ['audio'], max_output_tokens: 256,
        instructions: `This is a fixed-output audio connectivity test. Regardless of the input, say exactly: ${FIXED_REPLY} Do not add anything.`,
        audio: { input: { turn_detection: null }, output: { voice: 'marin' } },
        tools: [],
      }));
      const upstream = await request('https://api.openai.com/v1/realtime/calls', {
        method: 'POST', headers: { Authorization: `Bearer ${key}` }, body,
        signal: AbortSignal.timeout(15_000),
      });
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
    model: process.env.OPENAI_REALTIME_MODEL || 'gpt-realtime-mini' });
  app.server.listen(3210, '127.0.0.1', () => console.log(
    `Open http://127.0.0.1:3210 — ${live ? 'LIVE: one paid attempt allowed' : 'OFFLINE: API calls blocked'}`));
  for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, async () => {
    await app.hangup(); app.server.close();
  });
}
