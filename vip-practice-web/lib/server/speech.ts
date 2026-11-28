// Text-to-speech for patient replies (issue #6). Server only: the OpenAI key never reaches the browser.
//
// The patient engine decides the words. This module only reads that exact text aloud:
// - Each reply is registered with its session and gets a same-origin audio URL.
// - The first request for that URL makes one TTS call and streams the audio to the browser
//   as it arrives, while keeping a copy. Later requests (replay, a repeated turn, a second
//   tab) reuse the copy or join the stream in progress, so each reply costs one call at most.
// - Nothing is retried automatically. A failed reply is only tried again when the student
//   presses "Try again".

import type { CreateSessionResponse, PatientInfo, PatientReply, TurnResponse } from '../api/contract.ts';

export const OPENING_REPLY_ID = 'opening';

/** Four voices, chosen from the patient's sex and age (50 and over counts as older). Taken from the #2 voice test. */
export const VOICES = {
  female: { younger: 'marin', older: 'shimmer' },
  male: { younger: 'ash', older: 'cedar' },
} as const;

export function voiceFor(patient: PatientInfo): string {
  return VOICES[patient.sex][patient.age >= 50 ? 'older' : 'younger'];
}

/** Speaking style only. TTS reads the input text; these instructions must never change the words. */
export function voiceInstructions(patient: PatientInfo): string {
  return (
    `You are voicing a ${patient.age}-year-old patient talking to a doctor during a first visit. ` +
    'Speak in a calm, natural, conversational way, at a normal pace. Avoid exaggerated age effects or stereotypes. ' +
    'Read the text exactly as written, without adding, skipping or changing any words.'
  );
}

export type SpeechLogEntry = {
  event: 'tts';
  model: string;
  voice: string;
  /** `aborted`: stopped because the interview ended. It may still have been billed. */
  status: 'completed' | 'failed' | 'timeout' | 'aborted';
  chars: number;
  bytes: number;
  firstByteMs?: number;
  totalMs: number;
  httpStatus?: number;
  errorCode?: string;
  requestId?: string;
  inputTokens?: number;
  outputTokens?: number;
  totalTokens?: number;
};

export type SpeechOptions = {
  /** OpenAI API key. Without it the app runs text-only and every audioUrl is null. */
  apiKey?: string;
  model?: string;
  /** API root. Change it only for a compatible proxy or a local fake server in tests. */
  baseUrl?: string;
  fetchImpl?: typeof fetch;
  /** Give up when no audio has arrived after this long. */
  firstByteTimeoutMs?: number;
  /** Stop a TTS call that runs longer than this. */
  totalTimeoutMs?: number;
  /** Longer replies are not read aloud. The text is never shortened, so the audio always matches the chat. */
  maxChars?: number;
  /** Budget guard: TTS calls allowed per session, retries included. */
  maxCallsPerSession?: number;
  /** Sessions kept in memory. The oldest is dropped when there are more. */
  maxSessions?: number;
  log?: (entry: SpeechLogEntry) => void;
  now?: () => number;
};

type Reply = {
  text: string;
  state: 'idle' | 'streaming' | 'done' | 'failed';
  chunks: Uint8Array[];
  /** Woken whenever a chunk arrives or the call finishes. */
  waiters: Set<() => void>;
  abort?: AbortController;
};

type SpeechSession = { patient: PatientInfo; voice: string; replies: Map<string, Reply>; calls: number };

const json = (status: number, code: string, message: string) =>
  Response.json({ error: { code, message, retryable: status >= 500 } }, { status, headers: { 'Cache-Control': 'no-store' } });

export function createSpeech({
  apiKey,
  model = 'gpt-4o-mini-tts',
  baseUrl = 'https://api.openai.com/v1',
  fetchImpl = (input, init) => fetch(input, init),
  firstByteTimeoutMs = 10_000,
  totalTimeoutMs = 30_000,
  maxChars = 1500,
  maxCallsPerSession = 60,
  maxSessions = 200,
  log = () => {},
  now = () => performance.now(),
}: SpeechOptions = {}) {
  const sessions = new Map<string, SpeechSession>();
  const enabled = Boolean(apiKey);

  const audioPath = (sessionId: string, replyId: string) =>
    `/api/sessions/${encodeURIComponent(sessionId)}/audio/${encodeURIComponent(replyId)}`;

  function register(sessionId: string, replyId: string, text: string): string | null {
    const session = sessions.get(sessionId);
    if (!enabled || !session) return null;
    const spoken = text.trim();
    if (!spoken || spoken.length > maxChars) return null;
    // A repeated turn has the same ID and text, so it keeps its audio.
    const existing = session.replies.get(replyId);
    if (!existing || existing.text !== text) {
      existing?.abort?.abort();
      session.replies.set(replyId, { text, state: 'idle', chunks: [], waiters: new Set() });
    }
    return audioPath(sessionId, replyId);
  }

  function forgetSession(sessionId: string) {
    const session = sessions.get(sessionId);
    if (!session) return;
    sessions.delete(sessionId);
    for (const reply of session.replies.values()) reply.abort?.abort();
  }

  function wake(reply: Reply) {
    for (const waiter of reply.waiters) waiter();
    reply.waiters.clear();
  }

  /** Makes the one TTS call for a reply and stores the audio as it streams in. */
  async function synthesize(session: SpeechSession, reply: Reply) {
    session.calls += 1;
    reply.state = 'streaming';
    reply.chunks = [];
    const controller = new AbortController();
    reply.abort = controller;
    const started = now();
    const entry: SpeechLogEntry = { event: 'tts', model, voice: session.voice, status: 'failed', chars: reply.text.length, bytes: 0, totalMs: 0 };
    let timedOut = false;
    const firstByteTimer = setTimeout(() => { timedOut = true; controller.abort(); }, firstByteTimeoutMs);
    const totalTimer = setTimeout(() => { timedOut = true; controller.abort(); }, totalTimeoutMs);

    const push = (bytes: Uint8Array) => {
      if (bytes.length === 0) return;
      if (entry.firstByteMs === undefined) {
        entry.firstByteMs = Math.round(now() - started);
        clearTimeout(firstByteTimer);
      }
      entry.bytes += bytes.length;
      reply.chunks.push(bytes);
      wake(reply);
    };

    try {
      const response = await fetchImpl(`${baseUrl.replace(/\/+$/, '')}/audio/speech`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${apiKey}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model,
          voice: session.voice,
          input: reply.text,
          instructions: voiceInstructions(session.patient),
          response_format: 'mp3',
          // Server-sent events carry the audio in pieces plus a final usage count for the budget log.
          stream_format: 'sse',
        }),
        signal: controller.signal,
      });
      entry.httpStatus = response.status;
      entry.requestId = response.headers.get('x-request-id') ?? undefined;
      if (!response.ok || !response.body) {
        const body = (await response.json().catch(() => null)) as { error?: { code?: unknown; type?: unknown } } | null;
        const code = body?.error?.code ?? body?.error?.type;
        if (typeof code === 'string') entry.errorCode = code.slice(0, 60);
        throw new Error('TTS request failed');
      }
      if ((response.headers.get('content-type') ?? '').includes('text/event-stream')) {
        await readEvents(response.body, push, usage => {
          entry.inputTokens = usage.input_tokens;
          entry.outputTokens = usage.output_tokens;
          entry.totalTokens = usage.total_tokens;
        });
      } else {
        // Plain audio stream (for models without event streaming).
        const reader = response.body.getReader();
        for (;;) {
          const { done, value } = await reader.read();
          if (done) break;
          push(value);
        }
      }
      if (entry.bytes === 0) throw new Error('TTS returned no audio');
      reply.state = 'done';
      entry.status = 'completed';
    } catch {
      reply.state = 'failed';
      entry.status = timedOut ? 'timeout' : controller.signal.aborted ? 'aborted' : 'failed';
    } finally {
      clearTimeout(firstByteTimer);
      clearTimeout(totalTimer);
      reply.abort = undefined;
      entry.totalMs = Math.round(now() - started);
      wake(reply);
      log(entry);
    }
  }

  /** Waits until the reply has audio from `index` on, or has finished. */
  function nextChange(reply: Reply, index: number): Promise<void> {
    if (index < reply.chunks.length || reply.state === 'done' || reply.state === 'failed') return Promise.resolve();
    return new Promise(resolve => reply.waiters.add(resolve));
  }

  return {
    /** True when a key is configured, so replies get audio. */
    enabled,

    /** Call after a session is created. Adds the opening line's audio URL. */
    attachToSession(created: CreateSessionResponse): CreateSessionResponse {
      if (enabled) {
        sessions.set(created.sessionId, { patient: created.patient, voice: voiceFor(created.patient), replies: new Map(), calls: 0 });
        while (sessions.size > maxSessions) {
          const oldest = sessions.keys().next().value as string;
          forgetSession(oldest);
        }
      }
      return { ...created, opening: withAudio(created.opening, register(created.sessionId, OPENING_REPLY_ID, created.opening.text)) };
    },

    /** Call after each turn. Adds the reply's audio URL. */
    attachToTurn(sessionId: string, turn: TurnResponse): TurnResponse {
      return { ...turn, patient: withAudio(turn.patient, register(sessionId, turn.turnId, turn.patient.text)) };
    },

    /** Stops any TTS call still running for the session and frees its audio. */
    forgetSession,

    /** GET handler body: streams the audio for one reply. */
    async stream(sessionId: string, replyId: string): Promise<Response> {
      const session = sessions.get(sessionId);
      const reply = session?.replies.get(replyId);
      if (!session || !reply) return json(404, 'audio_not_found', 'No audio exists for this reply.');

      if (reply.state === 'idle' || reply.state === 'failed') {
        if (session.calls >= maxCallsPerSession) return json(429, 'audio_limit_reached', 'This interview has reached its audio limit.');
        void synthesize(session, reply);
      }
      // Answer only once the first audio has arrived, so a failed call becomes a clear error
      // instead of an empty file.
      await nextChange(reply, 0);
      if (reply.chunks.length === 0) return json(503, 'audio_unavailable', 'The patient’s voice is unavailable. The reply text is still shown.');

      let index = 0;
      const body = new ReadableStream<Uint8Array>({
        async pull(controller) {
          await nextChange(reply, index);
          if (index < reply.chunks.length) {
            controller.enqueue(reply.chunks[index++]);
          } else if (reply.state === 'failed') {
            controller.error(new Error('TTS stream ended early'));
          } else {
            controller.close();
          }
        },
      });
      const headers: Record<string, string> = { 'Content-Type': 'audio/mpeg', 'Cache-Control': 'private, no-cache' };
      if (reply.state === 'done') headers['Content-Length'] = String(reply.chunks.reduce((sum, chunk) => sum + chunk.length, 0));
      return new Response(body, { status: 200, headers });
    },
  };
}

export type Speech = ReturnType<typeof createSpeech>;

function withAudio(reply: PatientReply, audioUrl: string | null): PatientReply {
  return { ...reply, audioUrl };
}

type Usage = { input_tokens?: number; output_tokens?: number; total_tokens?: number };

/** Reads OpenAI's speech events: base64 audio in `speech.audio.delta`, usage in `speech.audio.done`. */
async function readEvents(body: ReadableStream<Uint8Array>, onAudio: (bytes: Uint8Array) => void, onUsage: (usage: Usage) => void) {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  const handle = (block: string) => {
    const data = block
      .split('\n')
      .filter(line => line.startsWith('data:'))
      .map(line => line.slice(5).trimStart())
      .join('\n');
    if (!data || data === '[DONE]') return;
    let event: { type?: string; audio?: string; usage?: Usage; error?: unknown };
    try { event = JSON.parse(data); } catch { return; }
    if (event.type === 'speech.audio.delta' && typeof event.audio === 'string') onAudio(Buffer.from(event.audio, 'base64'));
    else if (event.type === 'speech.audio.done' && event.usage) onUsage(event.usage);
    else if (event.type === 'error' || event.error) throw new Error('TTS stream reported an error');
  };
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n');
    let end;
    while ((end = buffer.indexOf('\n\n')) !== -1) {
      handle(buffer.slice(0, end));
      buffer = buffer.slice(end + 2);
    }
  }
  if (buffer.trim()) handle(buffer);
}
