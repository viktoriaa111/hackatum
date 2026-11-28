// Shows a patient reply word by word while it is spoken ("synced subtitles").
//
// The TTS service returns audio without word timings, so the timing is estimated:
// each word takes time in proportion to its length, plus a short pause after commas and
// sentence ends. The speaking speed starts from a default measured in live tests and is
// corrected after every reply that plays to the end, so later replies stay closer in sync.
// The audio itself is never delayed: only the text follows it.

/** Characters per second, including pauses. Live gpt-4o-mini-tts replies measured 13–17 on 2026-11-28. */
export const DEFAULT_CHARS_PER_SECOND = 14;
const MIN_RATE = 8;
const MAX_RATE = 25;
// Extra "characters" a pause is worth.
const COMMA_PAUSE = 3;
const SENTENCE_PAUSE = 6;

/** Splits text into words that keep their trailing spaces, so joining them gives the text back unchanged. */
export function splitWords(text: string): string[] {
  return text.match(/\S+\s*/g) ?? [];
}

function weight(word: string): number {
  const core = word.trimEnd();
  let pause = 0;
  if (/[.!?…]["”’)]*$/.test(core)) pause = SENTENCE_PAUSE;
  else if (/[,;:–—]["”’)]*$/.test(core)) pause = COMMA_PAUSE;
  return core.length + 1 + pause;
}

/** The time weight of a whole text, in characters (pauses included). */
export function textWeight(words: readonly string[]): number {
  return words.reduce((sum, word) => sum + weight(word), 0);
}

/** How many words to show after `seconds` of audio: a word appears as it starts being spoken. */
export function wordsToShow(words: readonly string[], seconds: number, charsPerSecond: number): number {
  if (seconds <= 0) return Math.min(1, words.length);
  const spoken = seconds * charsPerSecond;
  let start = 0;
  let count = 0;
  for (const word of words) {
    if (start > spoken) break;
    count += 1;
    start += weight(word);
  }
  return count;
}

/** The speaking speed measured from a reply that played to the end, kept within sensible limits. */
export function measuredRate(words: readonly string[], durationSeconds: number): number | null {
  if (!Number.isFinite(durationSeconds) || durationSeconds < 0.5 || words.length === 0) return null;
  return Math.min(MAX_RATE, Math.max(MIN_RATE, textWeight(words) / durationSeconds));
}
