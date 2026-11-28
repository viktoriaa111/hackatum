import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ApiError } from './client.ts';
import { sampleCase } from './fixtures.ts';
import { createLocalApi, shuffleBag, type LocalCase } from './local-backend.ts';

const turn = (text: string, clientTurnId: string = crypto.randomUUID()) => ({ clientTurnId, text });
const rejectsWith = (promise: Promise<unknown>, code: string) =>
  assert.rejects(promise, (error: unknown) => error instanceof ApiError && error.code === code);
const assessment = { workingDiagnosis: 'Asthma', rationale: 'Variable wheeze with triggers.', nextStep: 'Spirometry with reversibility.' };
const otherCase: LocalCase = {
  ...sampleCase,
  caseId: 'other',
  patient: { displayName: 'Thomas', age: 58, sex: 'male' },
  expectedDiagnosis: 'Chronic obstructive lung disease',
};

test('the shuffle bag uses every item once before repeating, and never twice in a row', () => {
  const next = shuffleBag(['a', 'b', 'c']);
  for (let round = 0; round < 20; round++) {
    const picks = [next(), next(), next()];
    assert.deepEqual([...picks].sort(), ['a', 'b', 'c']);
  }
  let previous = next();
  for (let i = 0; i < 200; i++) {
    const current = next();
    assert.notEqual(current, previous);
    previous = current;
  }
});

test('each new examination gets a random patient from the cases', async () => {
  const api = createLocalApi([sampleCase, otherCase], { delayMs: 0 });
  const first = await api.createSession({ difficulty: 'easy' });
  const second = await api.createSession({ difficulty: 'easy' });
  assert.deepEqual(
    [first.patient.displayName, second.patient.displayName].sort(),
    ['Anna', 'Thomas'],
  );
});

test('replies are random answers from the patient, whatever the question', async () => {
  const api = createLocalApi([sampleCase], { delayMs: 0 });
  const { sessionId } = await api.createSession({ difficulty: 'easy' });
  const replies = [];
  for (const _ of sampleCase.answers.easy) {
    replies.push((await api.sendTurn(sessionId, turn('Hello?'))).patient.text);
  }
  assert.deepEqual([...replies].sort(), [...sampleCase.answers.easy].sort());
});

test('hard mode answers from the hard list', async () => {
  const api = createLocalApi([sampleCase], { delayMs: 0 });
  const { sessionId, opening } = await api.createSession({ difficulty: 'hard' });
  assert.equal(opening.text, sampleCase.opening.hard);
  const reply = await api.sendTurn(sessionId, turn('What brings you in?'));
  assert.ok(sampleCase.answers.hard.includes(reply.patient.text));
});

test('a new session hides the diagnosis', async () => {
  const api = createLocalApi([sampleCase], { delayMs: 0 });
  const session = await api.createSession({ difficulty: 'easy' });
  assert.equal(session.status, 'active');
  assert.equal(session.opening.audioUrl, null);
  assert.doesNotMatch(JSON.stringify(session), /asthma/i);
});

test('a repeated clientTurnId returns the original reply and counts once', async () => {
  const api = createLocalApi([sampleCase], { delayMs: 0 });
  const { sessionId } = await api.createSession({ difficulty: 'easy' });
  const id = crypto.randomUUID();
  const first = await api.sendTurn(sessionId, turn('Do you smoke?', id));
  const again = await api.sendTurn(sessionId, turn('Do you smoke?', id));
  assert.equal(again.turnId, first.turnId);
  assert.equal(again.patient.text, first.patient.text);
  assert.equal((await api.endSession(sessionId)).turnCount, 1);
});

test('a second question while the patient is answering is refused', async () => {
  const api = createLocalApi([sampleCase], { delayMs: 0 });
  const { sessionId } = await api.createSession({ difficulty: 'easy' });
  const first = api.sendTurn(sessionId, turn('Do you smoke?'));
  await rejectsWith(api.sendTurn(sessionId, turn('Any allergies?')), 'turn_in_progress');
  await first;
});

test('empty, too long, late and unknown-session questions are refused', async () => {
  const api = createLocalApi([sampleCase], { delayMs: 0 });
  const { sessionId } = await api.createSession({ difficulty: 'easy' });
  await rejectsWith(api.sendTurn(sessionId, turn('   ')), 'invalid_request');
  await rejectsWith(api.sendTurn(sessionId, turn('a'.repeat(1001))), 'invalid_request');
  await rejectsWith(api.sendTurn('demo_ses_999', turn('Hello')), 'session_not_found');
  await api.endSession(sessionId);
  await rejectsWith(api.sendTurn(sessionId, turn('Do you smoke?')), 'session_ended');
});

test('the assessment needs an ended session and all three fields, then reveals the diagnosis once', async () => {
  const api = createLocalApi([otherCase], { delayMs: 0 });
  const { sessionId } = await api.createSession({ difficulty: 'hard' });
  await rejectsWith(api.submitAssessment(sessionId, assessment), 'session_not_ended');
  await api.endSession(sessionId);
  await rejectsWith(api.submitAssessment(sessionId, { ...assessment, nextStep: ' ' }), 'invalid_request');

  const result = await api.submitAssessment(sessionId, assessment);
  assert.equal(result.status, 'assessed');
  assert.equal(result.feedback.expectedDiagnosis, 'Chronic obstructive lung disease');
  assert.deepEqual(result.feedback.keyFindings, sampleCase.keyFindings);
  assert.match(result.feedback.summary, /^Demo feedback/);
  await rejectsWith(api.submitAssessment(sessionId, assessment), 'assessment_already_submitted');
});
