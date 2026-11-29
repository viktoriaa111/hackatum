import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ApiError } from './client.ts';
import { limits, type AssessmentRequest } from './contract.ts';
import { sampleCase } from './fixtures.ts';
import { createLocalApi, shuffleBag, type LocalCase, type ResponderFactory } from './local-backend.ts';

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
const feedback = { expectedDiagnosis: 'Asthma', keyFindings: [], summary: 'Good work.', strengths: [], improvements: [] };

/** A responder whose first reply or feedback fails, like a model that is briefly unavailable. */
function failsOnce(): ResponderFactory<LocalCase> {
  let replies = 0;
  let feedbacks = 0;
  return () => ({
    async reply() {
      replies += 1;
      if (replies === 1) throw new Error('model unavailable');
      return { text: 'Better now.', intent: 'answer', answerIds: [], tests: [], results: [] };
    },
    async feedback() {
      feedbacks += 1;
      if (feedbacks === 1) throw new Error('model unavailable');
      return feedback;
    },
  });
}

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
  assert.deepEqual([first.patient.displayName, second.patient.displayName].sort(), ['Anna', 'Thomas']);
  assert.equal(first.replySource, 'random');
});

test('the mock replies are random answers from the patient, whatever the question', async () => {
  const api = createLocalApi([sampleCase], { delayMs: 0 });
  const { sessionId } = await api.createSession({ difficulty: 'easy' });
  const replies = [];
  for (const _ of sampleCase.answers.easy) {
    const reply = await api.sendTurn(sessionId, turn('Hello?'));
    assert.deepEqual(reply.results, []);
    replies.push(reply.patient.text);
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
  assert.deepEqual(session.availableTests, [{ test: 'spirometry', label: 'Spirometry' }]);
  assert.doesNotMatch(JSON.stringify(session), /asthma|0\.32/i);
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

test('an interview stops at the question limit', async () => {
  const api = createLocalApi([sampleCase], { delayMs: 0 });
  const { sessionId } = await api.createSession({ difficulty: 'easy' });
  for (let i = 0; i < limits.maxTurnsPerSession; i++) await api.sendTurn(sessionId, turn(`Question ${i}`));
  await rejectsWith(api.sendTurn(sessionId, turn('One more?')), 'turn_limit_reached');
});

test('test orders share the turn lock and limit with typed questions', async () => {
  const caseData = { ...sampleCase, tests: [{ key: 'temperature', label: 'Temperature', text: '36.8 °C', abnormal: false }] };
  const api = createLocalApi([caseData], { delayMs: 0 });
  const { sessionId } = await api.createSession({ difficulty: 'easy' });
  for (let i = 0; i < limits.maxTurnsPerSession - 2; i++) await api.sendTurn(sessionId, turn(`Question ${i}`));
  const order = () => ({ clientTurnId: crypto.randomUUID(), testKey: 'temperature' });
  const question = api.sendTurn(sessionId, turn('Can I continue?'));
  await rejectsWith(api.sendTurn(sessionId, order()), 'turn_in_progress');
  await question;
  const result = api.sendTurn(sessionId, order());
  await rejectsWith(api.sendTurn(sessionId, turn('One more?')), 'turn_in_progress');
  await rejectsWith(api.endSession(sessionId), 'turn_in_progress');
  await result;
  await rejectsWith(api.sendTurn(sessionId, order()), 'turn_limit_reached');
  assert.equal((await api.endSession(sessionId)).turnCount, limits.maxTurnsPerSession);
  await rejectsWith(api.sendTurn(sessionId, order()), 'session_ended');
});

test('a failed reply is a retryable error, and the same clientTurnId can be sent again', async t => {
  t.mock.method(console, 'error', () => {});
  const api = createLocalApi([sampleCase], { delayMs: 0, responder: failsOnce() });
  const { sessionId } = await api.createSession({ difficulty: 'easy' });
  const id = crypto.randomUUID();
  await assert.rejects(api.sendTurn(sessionId, turn('Hello?', id)), (error: unknown) =>
    error instanceof ApiError && error.code === 'service_unavailable' && error.retryable);
  assert.equal((await api.sendTurn(sessionId, turn('Hello?', id))).patient.text, 'Better now.');
  assert.equal((await api.endSession(sessionId)).turnCount, 1);
});

test('a failed feedback keeps the session ended, so the student can submit again', async t => {
  t.mock.method(console, 'error', () => {});
  const api = createLocalApi([sampleCase], { delayMs: 0, responder: failsOnce() });
  const { sessionId } = await api.createSession({ difficulty: 'easy' });
  await api.endSession(sessionId);
  await rejectsWith(api.submitAssessment(sessionId, assessment), 'service_unavailable');
  const result = await api.submitAssessment(sessionId, assessment);
  assert.equal(result.feedback.summary, 'Good work.');
});

test('two clicks on submit while the feedback is being written give one result', async () => {
  const api = createLocalApi([sampleCase], { delayMs: 0 });
  const { sessionId } = await api.createSession({ difficulty: 'easy' });
  await api.endSession(sessionId);
  const [first, second] = await Promise.all([api.submitAssessment(sessionId, assessment), api.submitAssessment(sessionId, assessment)]);
  assert.equal(first.assessmentId, second.assessmentId);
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
  assert.deepEqual(result.feedback.testsReviewed, []);
  assert.match(result.feedback.summary, /^Demo feedback/);
  await rejectsWith(api.submitAssessment(sessionId, assessment), 'assessment_already_submitted');
});

test('a session can ask for a specific case, and cases added later join the random choice', async () => {
  const cases: LocalCase[] = [sampleCase];
  const api = createLocalApi(cases, { delayMs: 0 });
  await rejectsWith(api.createSession({ difficulty: 'easy', caseId: 'other' }), 'invalid_request');
  cases.push(otherCase);
  const chosen = await api.createSession({ difficulty: 'hard', caseId: 'other' });
  assert.equal(chosen.patient.displayName, 'Thomas');
  const names = new Set<string>();
  for (let i = 0; i < 4; i++) names.add((await api.createSession({ difficulty: 'easy' })).patient.displayName);
  assert.ok(names.has('Thomas'));
});

test('the visit note’s optional sections reach the feedback trimmed, and empty ones are left out', async () => {
  const received: AssessmentRequest[] = [];
  const responder: ResponderFactory<LocalCase> = () => ({
    async reply() { return { text: 'Okay.', intent: 'answer', answerIds: [], tests: [], results: [] }; },
    async feedback(note) { received.push(note); return feedback; },
  });
  const api = createLocalApi([sampleCase], { delayMs: 0, responder });
  const { sessionId } = await api.createSession({ difficulty: 'easy' });
  await api.endSession(sessionId);
  await api.submitAssessment(sessionId, { ...assessment, history: '  Wheeze for 3 months. ', diagnosisCertainty: 'suspected', differentials: ' ' });
  assert.deepEqual(received, [{ ...assessment, history: 'Wheeze for 3 months.', diagnosisCertainty: 'suspected' }]);
});

test('an over-long history or an unknown certainty is rejected, and the note can be sent again', async () => {
  const api = createLocalApi([sampleCase], { delayMs: 0 });
  const { sessionId } = await api.createSession({ difficulty: 'easy' });
  await api.endSession(sessionId);
  await rejectsWith(api.submitAssessment(sessionId, { ...assessment, history: 'x'.repeat(limits.historyMaxChars + 1) }), 'invalid_request');
  await rejectsWith(api.submitAssessment(sessionId, { ...assessment, diagnosisCertainty: 'likely' as never }), 'invalid_request');
  await rejectsWith(api.submitAssessment(sessionId, { ...assessment, differentials: 42 as never }), 'invalid_request');
  const result = await api.submitAssessment(sessionId, { ...assessment, diagnosisCertainty: 'confirmed' });
  assert.equal(result.status, 'assessed');
});

test('a session gives an opaque replay ID that starts the same patient again', async () => {
  const api = createLocalApi([sampleCase], { delayMs: 0 });
  const first = await api.createSession({ difficulty: 'easy' });
  assert.ok(first.replayId && !first.replayId.includes(sampleCase.caseId));
  const again = await api.createSession({ difficulty: 'hard', caseId: first.replayId });
  assert.equal(again.replayId, first.replayId);
  assert.deepEqual(again.patient, first.patient);
});
