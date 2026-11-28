import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parsePlaybackReport } from './report.ts';

test('keeps only IDs, outcome and rounded timings', () => {
  assert.deepEqual(
    parsePlaybackReport({ replyId: 'demo_turn_3', outcome: 'played', questionToTextMs: 812.6, textToSoundMs: 950.2, text: 'secret' }),
    { replyId: 'demo_turn_3', outcome: 'played', questionToTextMs: 813, textToSoundMs: 950 },
  );
  assert.deepEqual(parsePlaybackReport({ replyId: 'opening', outcome: 'blocked' }), { replyId: 'opening', outcome: 'blocked' });
});

test('rejects anything else', () => {
  for (const input of [null, 'x', {}, { replyId: 'a b', outcome: 'played' }, { replyId: 'x', outcome: 'exploded' }]) {
    assert.equal(parsePlaybackReport(input), null);
  }
  assert.deepEqual(parsePlaybackReport({ replyId: 'x', outcome: 'played', textToSoundMs: -5 }), { replyId: 'x', outcome: 'played' });
});
