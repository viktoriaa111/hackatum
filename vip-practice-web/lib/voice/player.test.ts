// Tests for the browser voice player with a fake audio element (no browser, no network).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createVoicePlayer, type AudioLike, type AudioState } from './player.ts';

type PlayResult = 'ok' | 'NotAllowedError' | 'NotSupportedError' | 'pending';

class FakeAudio implements AudioLike {
  src = '';
  preload = '';
  paused = true;
  ended = false;
  error: { code: number } | null = null;
  currentTime = 0;
  loads = 0;
  nextPlay: PlayResult = 'ok';
  private listeners = new Map<string, (() => void)[]>();

  addEventListener(type: string, listener: () => void) {
    this.listeners.set(type, [...(this.listeners.get(type) ?? []), listener]);
  }
  emit(type: 'playing' | 'ended' | 'error') {
    for (const listener of this.listeners.get(type) ?? []) listener();
  }
  play() {
    this.ended = false;
    this.error = null;
    const result = this.nextPlay;
    this.nextPlay = 'ok';
    if (result === 'ok') { this.paused = false; return Promise.resolve(); }
    if (result === 'pending') return new Promise<void>(() => {});
    return Promise.reject(Object.assign(new Error(result), { name: result }));
  }
  pause() { this.paused = true; }
  load() { this.loads += 1; this.error = null; }
  removeAttribute(name: string) { if (name === 'src') this.src = ''; }
  // Test helpers for what a real element does on its own.
  finish() { this.paused = true; this.ended = true; this.emit('ended'); }
  fail() { this.paused = true; this.error = { code: 2 }; this.emit('error'); }
}

function setup() {
  const audio = new FakeAudio();
  const states: [string, AudioState][] = [];
  const firstSound: [string, number][] = [];
  const finished: [string, number][] = [];
  let clock = 0;
  const player = createVoicePlayer({
    audio,
    onState: (key, state) => states.push([key, state]),
    onFirstSound: (key, ms) => firstSound.push([key, ms]),
    onFinished: (key, seconds) => finished.push([key, seconds]),
    now: () => clock,
  });
  return { audio, player, states, firstSound, finished, tick: (ms: number) => { clock += ms; } };
}
const settle = () => new Promise(resolve => setTimeout(resolve, 0));

test('plays a reply, measures the first sound and reports the end', async () => {
  const { audio, player, states, firstSound, tick } = setup();
  player.play('turn_1', '/audio/1');
  assert.equal(audio.src, '/audio/1');
  tick(420);
  audio.emit('playing');
  audio.finish();
  await settle();
  assert.deepEqual(states, [['turn_1', 'loading'], ['turn_1', 'playing'], ['turn_1', 'played']]);
  assert.deepEqual(firstSound, [['turn_1', 420]]);
  assert.equal(player.currentKey, null);
});

test('a new reply stops the old one at once and late events from the old one are ignored', async () => {
  const { audio, player, states } = setup();
  player.play('turn_1', '/audio/1');
  audio.emit('playing');
  player.play('turn_2', '/audio/2');
  assert.ok(audio.loads >= 1, 'the old download is cancelled');
  assert.deepEqual(states.slice(-2), [['turn_1', 'stopped'], ['turn_2', 'loading']]);

  // A stale 'ended' or 'error' event from the old source arrives after the switch.
  audio.emit('ended');
  audio.emit('error');
  assert.equal(player.currentKey, 'turn_2');
  assert.deepEqual(states.at(-1), ['turn_2', 'loading']);
});

test('stop() silences the reply and cancels the download', () => {
  const { audio, player, states } = setup();
  player.play('turn_1', '/audio/1');
  audio.emit('playing');
  player.stop();
  assert.equal(audio.paused, true);
  assert.equal(audio.src, '');
  assert.deepEqual(states.at(-1), ['turn_1', 'stopped']);
  player.stop(); // stopping twice is harmless
  assert.equal(states.filter(([, state]) => state === 'stopped').length, 1);
});

test('blocked autoplay becomes "blocked" so the page can show a play button', async () => {
  const { audio, player, states } = setup();
  audio.nextPlay = 'NotAllowedError';
  player.play('opening', '/audio/opening');
  await settle();
  assert.deepEqual(states.at(-1), ['opening', 'blocked']);
  // The student's click on "Play reply" works.
  player.play('opening', '/audio/opening');
  audio.emit('playing');
  assert.deepEqual(states.at(-1), ['opening', 'playing']);
});

test('a failed download or unplayable audio becomes "unavailable"', async () => {
  const { audio, player, states } = setup();
  player.play('turn_1', '/audio/1');
  audio.fail();
  assert.deepEqual(states.at(-1), ['turn_1', 'unavailable']);

  audio.nextPlay = 'NotSupportedError';
  player.play('turn_2', '/audio/2');
  await settle();
  assert.deepEqual(states.at(-1), ['turn_2', 'unavailable']);
});

test('unlock() plays silence once and never interrupts a reply', async () => {
  const { audio, player, states } = setup();
  player.unlock();
  assert.match(audio.src, /^data:audio\/wav;base64,/);
  await settle();
  assert.equal(audio.src, '', 'the silent clip is released');
  player.unlock();
  assert.equal(audio.src, '', 'only unlocks once');

  audio.nextPlay = 'pending';
  player.play('turn_1', '/audio/1');
  player.unlock();
  assert.equal(audio.src, '/audio/1');
  assert.deepEqual(states, [['turn_1', 'loading']]);
});

test('position follows the reply that is playing and the length is reported at the end', () => {
  const { audio, player, finished } = setup();
  player.play('turn_1', '/audio/1');
  assert.equal(player.position('turn_1'), null, 'nothing heard yet');
  audio.emit('playing');
  audio.currentTime = 1.25;
  assert.equal(player.position('turn_1'), 1.25);
  assert.equal(player.position('turn_0'), null, 'another reply has no position');
  audio.currentTime = 3.5;
  audio.finish();
  assert.deepEqual(finished, [['turn_1', 3.5]]);
  assert.equal(player.position('turn_1'), null);
});

test('a stopped reply reports no length, so it cannot skew the subtitle speed', () => {
  const { audio, player, finished } = setup();
  player.play('turn_1', '/audio/1');
  audio.emit('playing');
  audio.currentTime = 0.8;
  player.stop();
  assert.deepEqual(finished, []);
});
