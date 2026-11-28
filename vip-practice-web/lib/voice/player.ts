// Plays the patient's spoken replies in the browser, one at a time.
//
// One audio element is reused for the whole interview. Safari only lets a page play sound
// from an element that was started during a click, so `unlock()` is called from the Start
// and Send buttons and later replies can play on their own.
// - `play()` stops whatever is playing first, so replies never overlap.
// - `stop()` also cancels the download.
// - Events left over from an earlier reply are ignored.

export type AudioState = 'loading' | 'playing' | 'played' | 'stopped' | 'blocked' | 'unavailable';

/** The parts of HTMLAudioElement the player uses, so tests can pass a fake. */
export type AudioLike = {
  src: string;
  preload: string;
  readonly paused: boolean;
  readonly ended: boolean;
  readonly error: { code: number } | null;
  readonly currentTime: number;
  play(): Promise<void>;
  pause(): void;
  load(): void;
  removeAttribute(name: string): void;
  addEventListener(type: 'playing' | 'ended' | 'error', listener: () => void): void;
};

type Options = {
  audio: AudioLike;
  /** Called whenever a reply's audio state changes. */
  onState: (key: string, state: AudioState) => void;
  /** Called once per play, when the first sound is heard. `ms` counts from the play() call. */
  onFirstSound?: (key: string, ms: number) => void;
  /** Called when a reply played to the end, with its length in seconds (for subtitle timing). */
  onFinished?: (key: string, seconds: number) => void;
  now?: () => number;
};

// 0.05 s of silence. Played during a click to unlock the element on Safari.
const SILENCE = 'data:audio/wav;base64,UklGRrQBAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YZABAACAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICA';

export function createVoicePlayer({ audio, onState, onFirstSound = () => {}, onFinished = () => {}, now = () => performance.now() }: Options) {
  let current: { key: string; startedAt: number; heard: boolean } | null = null;
  let unlocked = false;
  audio.preload = 'auto';

  const finish = (state: AudioState) => {
    if (!current) return;
    const { key } = current;
    current = null;
    onState(key, state);
  };

  // Each handler checks the element's own state too, because an event from the previous
  // source can still be queued after a new source was set.
  audio.addEventListener('playing', () => {
    if (!current || audio.paused) return;
    if (!current.heard) {
      current.heard = true;
      onFirstSound(current.key, now() - current.startedAt);
    }
    onState(current.key, 'playing');
  });
  audio.addEventListener('ended', () => {
    if (!current || !audio.ended) return;
    const key = current.key;
    const seconds = audio.currentTime;
    finish('played');
    onFinished(key, seconds);
  });
  audio.addEventListener('error', () => {
    if (current && audio.error) finish('unavailable');
  });

  function release() {
    audio.pause();
    audio.removeAttribute('src');
    audio.load(); // cancels any download still running
  }

  return {
    /** Call from a click or key press, before any await. Makes later automatic playback possible. */
    unlock() {
      if (unlocked || current) return;
      unlocked = true;
      audio.src = SILENCE;
      audio.play().then(() => { if (!current) release(); }, () => { unlocked = false; });
    },

    /** Plays one reply. Whatever was playing stops first. */
    play(key: string, url: string) {
      this.stop();
      const mine = { key, startedAt: now(), heard: false };
      current = mine;
      onState(key, 'loading');
      audio.src = url;
      audio.play().catch((error: unknown) => {
        if (current !== mine) return; // replaced by a newer reply or stopped
        const name = (error as { name?: string } | null)?.name;
        if (name === 'AbortError') return; // the element reported an 'error' event or a new source
        release();
        finish(name === 'NotAllowedError' ? 'blocked' : 'unavailable');
      });
    },

    /** Stops playback and the download. The reply that was playing becomes 'stopped'. */
    stop() {
      const wasActive = current !== null;
      finish('stopped');
      if (wasActive) release();
    },

    /** Seconds of audio heard so far for `key`, or null when that reply is not the one playing. */
    position(key: string): number | null {
      if (!current || current.key !== key || !current.heard) return null;
      return audio.currentTime;
    },

    /** The reply currently loading or playing, if any. */
    get currentKey() {
      return current?.key ?? null;
    },
  };
}

export type VoicePlayer = ReturnType<typeof createVoicePlayer>;
