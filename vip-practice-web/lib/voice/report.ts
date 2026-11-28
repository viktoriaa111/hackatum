// The latency report the browser sends after each spoken reply (POST /api/voice-log).
// Shared by the page and the route so both agree on what may be logged: IDs, outcome and timings only.

export type PlaybackOutcome = 'played' | 'stopped' | 'blocked' | 'unavailable';

export type PlaybackReport = {
  replyId: string;
  outcome: PlaybackOutcome;
  /** Question sent → reply text shown. Missing for the opening line. */
  questionToTextMs?: number;
  /** Reply text shown → first sound heard. Missing when nothing was heard. */
  textToSoundMs?: number;
};

const outcomes: readonly PlaybackOutcome[] = ['played', 'stopped', 'blocked', 'unavailable'];
const duration = (value: unknown) =>
  typeof value === 'number' && Number.isFinite(value) && value >= 0 && value < 600_000 ? Math.round(value) : undefined;

/** Returns a clean report, or null when the input is not one. Unknown fields are dropped. */
export function parsePlaybackReport(input: unknown): PlaybackReport | null {
  if (!input || typeof input !== 'object') return null;
  const value = input as Record<string, unknown>;
  if (typeof value.replyId !== 'string' || !/^[A-Za-z0-9_-]{1,80}$/.test(value.replyId)) return null;
  if (!outcomes.includes(value.outcome as PlaybackOutcome)) return null;
  const report: PlaybackReport = { replyId: value.replyId, outcome: value.outcome as PlaybackOutcome };
  const questionToTextMs = duration(value.questionToTextMs);
  const textToSoundMs = duration(value.textToSoundMs);
  if (questionToTextMs !== undefined) report.questionToTextMs = questionToTextMs;
  if (textToSoundMs !== undefined) report.textToSoundMs = textToSoundMs;
  return report;
}
