// The one text-to-speech instance shared by every route, configured from the server environment.
// Put OPENAI_API_KEY in vip-practice-web/.env.local (git-ignored). Without it the app is text-only.
// Every TTS call and every measured playback is appended to logs/voice.log (git-ignored).
// The log holds IDs, timings and token counts only: never text, audio or keys.

import { appendFile, mkdir } from 'node:fs/promises';
import path from 'node:path';
import { createSpeech, type Speech } from './speech.ts';

const store = globalThis as typeof globalThis & { __vipSpeech?: Speech };

const logFile = () => process.env.VIP_VOICE_LOG ?? path.resolve(process.cwd(), 'logs', 'voice.log');

/** Appends one JSON line to the voice log. Logging problems never break the interview. */
export async function appendVoiceLog(entry: Record<string, unknown>) {
  try {
    const file = logFile();
    await mkdir(path.dirname(file), { recursive: true });
    await appendFile(file, JSON.stringify({ timestamp: new Date().toISOString(), ...entry }) + '\n');
  } catch {
    console.error('The voice log could not be saved.');
  }
}

export function getSpeech(): Speech {
  if (!store.__vipSpeech) {
    const apiKey = process.env.VIP_VOICE === 'off' ? undefined : process.env.OPENAI_API_KEY?.trim() || undefined;
    store.__vipSpeech = createSpeech({
      apiKey,
      model: process.env.OPENAI_TTS_MODEL?.trim() || undefined,
      baseUrl: process.env.OPENAI_BASE_URL?.trim() || undefined,
      log: entry => void appendVoiceLog(entry),
    });
    console.log(apiKey ? `Patient voice on (${process.env.OPENAI_TTS_MODEL?.trim() || 'gpt-4o-mini-tts'}).` : 'Patient voice off: no OPENAI_API_KEY. Replies are text only.');
  }
  return store.__vipSpeech;
}
