// POST /voice-log — the browser reports how long each reply took to become audible.
// Only known numeric and short status fields are saved: never text, audio or keys.
import { appendVoiceLog } from '../../../lib/server/speech-store.ts';
import { parsePlaybackReport } from '../../../lib/voice/report.ts';

let saved = 0;

export async function POST(request: Request) {
  const raw = await request.text().catch(() => '');
  if (raw.length > 2048) return new Response(null, { status: 413 });
  let input: unknown = null;
  try { input = JSON.parse(raw); } catch { /* reported as invalid below */ }
  const report = parsePlaybackReport(input);
  if (!report) return new Response(null, { status: 400 });
  if (saved >= 5000) return new Response(null, { status: 429 });
  saved += 1;
  await appendVoiceLog({ event: 'playback', ...report });
  return new Response(null, { status: 204 });
}
