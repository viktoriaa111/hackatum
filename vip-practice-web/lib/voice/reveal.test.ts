import { test } from 'node:test';
import assert from 'node:assert/strict';
import { measuredRate, splitWords, textWeight, wordsToShow } from './reveal.ts';

test('splitting keeps the text exactly, so the subtitles end as the shown reply', () => {
  const text = 'Honestly, it’s probably nothing.  My wife made me come.';
  assert.equal(splitWords(text).join(''), text);
  assert.deepEqual(splitWords('   '), []);
});

test('words appear as they start being spoken, with pauses at punctuation', () => {
  const words = splitWords('Yes, about three weeks ago. It got worse.');
  assert.equal(wordsToShow(words, 0, 14), 1, 'the first word appears with the first sound');
  const counts = [0.2, 0.6, 1, 1.5, 2, 3, 10].map(seconds => wordsToShow(words, seconds, 14));
  assert.deepEqual(counts, [...counts].sort((a, b) => a - b), 'never goes backwards');
  assert.equal(wordsToShow(words, 10, 14), words.length);
  // "Yes," carries a comma pause, so the second word starts later than its length alone.
  assert.ok(textWeight(['Yes, ']) > textWeight(['Yes ']));
});

test('speed is measured from a finished reply and kept within limits', () => {
  const words = splitWords('About three weeks ago, I think.');
  const rate = measuredRate(words, 2.5);
  assert.ok(rate && Math.abs(rate - textWeight(words) / 2.5) < 1e-9);
  assert.equal(measuredRate(words, 0.1), null);
  assert.equal(measuredRate(words, Infinity), null);
  assert.equal(measuredRate(words, 100), 8);
  assert.equal(measuredRate([], 3), null);
});
