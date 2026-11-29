import assert from 'node:assert/strict';
import { mkdtempSync, rmSync, rmdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { POST as startSession } from '../../app/api/sessions/route.ts';
import { POST as sendTurn } from '../../app/api/sessions/[sessionId]/turns/route.ts';
import { POST as endSession } from '../../app/api/sessions/[sessionId]/end/route.ts';
import { POST as submitAssessment } from '../../app/api/sessions/[sessionId]/assessment/route.ts';

function post(body?: unknown) {
  return new Request('http://localhost/api/sessions', { method: 'POST', body: JSON.stringify(body) });
}

test('Demo runs Anna’s full interview and replay without a generated cohort', async t => {
  const dir = mkdtempSync(path.join(tmpdir(), 'vip-demo-test-'));
  const usageLog = path.join(dir, 'usage.log');
  t.after(() => {
    rmSync(usageLog, { force: true });
    rmdirSync(dir);
  });
  process.env.VIP_DATA_DIR = dir;
  process.env.VIP_OPENAI_LOG = usageLog;
  process.env.OPENAI_API_KEY = 'offline-test-key';
  process.env.VIP_VOICE = 'off';
  const requests: string[] = [];
  t.mock.method(globalThis, 'fetch', async (url: string, init: RequestInit) => {
    assert.equal(url, 'https://api.openai.com/v1/chat/completions');
    const { messages, response_format } = JSON.parse(String(init.body));
    requests.push(response_format.json_schema.name);
    const output = response_format.json_schema.name === 'patient_turn'
      ? { intent: 'answer', answer_ids: ['courses-1'], tests: [], vague: false, reply: 'It began about four months ago, after a bad cold.' }
      : { summary: 'Your working diagnosis fits the history and the spirometry.', strengths: [], improvements: [], diagnosis_matches: true };
    if (response_format.json_schema.name === 'patient_turn') {
      assert.match(JSON.stringify(messages), /four months ago/);
      assert.doesNotMatch(JSON.stringify(messages), /asthma|0\.32/i);
    }
    return Response.json({ choices: [{ finish_reason: 'stop', message: { content: JSON.stringify(output) } }] });
  });

  const regular = await startSession(post({ difficulty: 'easy' }));
  assert.equal(regular.status, 503);
  const started = await startSession(post({ caseId: 'vip-demo', difficulty: 'easy' }));
  assert.equal(started.status, 201, await started.clone().text());
  const session = await started.json();
  assert.deepEqual(session.patient, { displayName: 'Anna', age: 34, sex: 'female' });
  assert.doesNotMatch(JSON.stringify(session), /asthma|0\.32/i);
  assert.deepEqual(session.availableTests, [{ test: 'spirometry', label: 'Spirometry' }]);

  const context = { params: Promise.resolve({ sessionId: session.sessionId }) };
  const answered = await sendTurn(post({ clientTurnId: 'question', text: 'When did this start?' }), context);
  assert.equal(answered.status, 200);
  assert.match((await answered.json()).patient.text, /four months ago/);
  const ordered = await sendTurn(post({ clientTurnId: 'test', testKey: 'spirometry' }), context);
  assert.equal(ordered.status, 200);
  const { results } = await ordered.json();
  assert.match(results[0].text, /15% \(0\.32 L\)/);

  assert.equal((await endSession(post(), context)).status, 200);
  const submitted = await submitAssessment(post({
    workingDiagnosis: 'Asthma',
    rationale: 'Nocturnal cough and bronchodilator response.',
    nextStep: 'Review spirometry with the supervisor.',
  }), context);
  assert.equal(submitted.status, 201);
  const { feedback } = await submitted.json();
  assert.equal(feedback.expectedDiagnosis, 'Asthma');
  assert.equal(feedback.diagnosisMatches, true);
  assert.deepEqual(feedback.testsReviewed, results);

  const replayed = await startSession(post({ caseId: session.replayId, difficulty: 'hard' }));
  assert.equal(replayed.status, 201);
  const replay = await replayed.json();
  assert.deepEqual(replay.patient, session.patient);
  assert.equal(replay.replayId, session.replayId);
  assert.equal(replay.difficulty, 'hard');
  assert.notEqual(replay.opening.text, session.opening.text);
  assert.match(replay.opening.text, /wheezy.*out of breath.*cough at night/i);
  assert.notEqual(replay.sessionId, session.sessionId);
  assert.deepEqual(requests, ['patient_turn', 'interview_feedback']);
});
