import { test } from 'node:test';
import assert from 'node:assert/strict';
// @ts-ignore Node's native TypeScript test runner requires the explicit extension.
import { reply, opening, isCorrect } from './patient.ts';
test('easy and hard sessions retain distinct demo responses', () => {
 assert.match(opening('Easy'), /hill/);
 assert.match(opening('Hard'), /wife/);
 assert.equal(reply('Do you smoke?', 'Easy').topic, 'smoking');
 assert.notEqual(reply('Do you smoke?', 'Easy').text, reply('Do you smoke?', 'Hard').text);
});
test('unknown questions do not mark a topic as asked', () => {
 assert.equal(reply('Hello', 'Easy').topic, undefined);
});
test('existing cardiac demo feedback is preserved', () => {
 assert.equal(isCorrect('Stable angina'), true);
 assert.equal(isCorrect('Asthma'), false);
});
