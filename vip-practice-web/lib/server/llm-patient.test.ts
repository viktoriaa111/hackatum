// The AI patient with a fake model: no OpenAI calls and no credit spent.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ApiError } from '../api/client.ts';
import { createLocalApi } from '../api/local-backend.ts';
import type { DatasetCase } from './dataset.ts';
import { createLlmResponder, FIXED_REPLIES } from './llm-patient.ts';
import type { ChatClient, ChatRequest } from './openai.ts';

const patient: DatasetCase = {
  caseId: 'p1',
  patient: { displayName: 'Laura', age: 53, sex: 'female' },
  opening: { easy: 'Hi, I’m Laura. I get out of breath more easily than I used to.', hard: 'I get out of breath more easily than I used to.' },
  answers: { easy: [], hard: [] },
  expectedDiagnosis: 'Asthma',
  keyFindings: ['Spirometry: FEV₁ 2.6 L and FVC 4.0 L before bronchodilator (FEV₁/FVC 0.65); FEV₁ 3.1 L and FVC 4.1 L after (FEV₁/FVC 0.76).'],
  openingId: 'complaint-1',
  bank: [
    { id: 'complaint-1', category: 'complaint', text: 'I get out of breath more easily than I used to.', hardText: 'I thought I was just out of shape.', followUpQuestion: 'What feels different about your breathing?' },
    { id: 'courses-1', category: 'courses', text: 'The first spell was about 3 months ago.', hardText: 'The date on the appointment reminder is the one I remember.', followUpQuestion: 'When did you first notice it?' },
    { id: 'exposures-1', category: 'exposures', text: "I've never smoked or vaped.", hardText: "It isn't how I would describe myself.", followUpQuestion: 'Have you ever smoked?' },
  ],
  tests: [
    { key: 'spirometry', label: 'Spirometry', text: 'FEV₁ 2.6 L and FVC 4.0 L before bronchodilator (FEV₁/FVC 0.65); FEV₁ 3.1 L and FVC 4.1 L after (FEV₁/FVC 0.76).', abnormal: true },
    { key: 'temperature', label: 'Temperature', text: '36.8 °C', abnormal: false },
  ],
};

type Output = { intent: string; answer_ids: string[]; tests: string[]; vague: boolean; reply: string };
const output = (fields: Partial<Output>): Output => ({ intent: 'answer', answer_ids: [], tests: [], vague: false, reply: '', ...fields });

/** A fake model that returns the queued outputs in order and records every request. */
function fakeChat(...outputs: unknown[]) {
  const requests: ChatRequest[] = [];
  const chat: ChatClient = async request => {
    requests.push(request);
    if (outputs.length === 0) throw new Error('no fake output left');
    return outputs.shift();
  };
  return { chat, requests };
}

async function start(difficulty: 'easy' | 'hard', chat: ChatClient) {
  const api = createLocalApi([patient], { delayMs: 0, responder: createLlmResponder(chat), replySource: 'llm' });
  const session = await api.createSession({ difficulty });
  const ask = (text: string) => api.sendTurn(session.sessionId, { clientTurnId: crypto.randomUUID(), text });
  return { api, session, ask };
}

test('answers with the model’s rephrased reply; the model never sees the diagnosis or test values', async () => {
  const { chat, requests } = fakeChat(output({ answer_ids: ['courses-1'], reply: 'It began roughly three months back.' }));
  const { session, ask } = await start('easy', chat);
  assert.equal(session.replySource, 'llm');
  const reply = await ask('When did it start?');
  assert.equal(reply.patient.text, 'It began roughly three months back.');
  assert.deepEqual(reply.results, []);

  const prompt = JSON.stringify(requests[0].messages);
  assert.match(prompt, /courses-1/);
  assert.doesNotMatch(prompt, /asthma|2\.6 L|36\.8/i);
  assert.equal(requests[0].messages[0].role, 'system');
  assert.match(requests[0].messages[2].content, /When did it start\?/);
});

test('fixed replies for age or sex, the diagnosis, and unclear or uncovered questions', async () => {
  const { chat } = fakeChat(
    output({ intent: 'identity', reply: 'I am a woman of 53.' }),
    output({ intent: 'diagnosis', reply: 'It is asthma.' }),
    output({ intent: 'not_understood' }),
    output({ intent: 'unknown' }),
    output({ intent: 'name' }),
  );
  const { ask } = await start('easy', chat);
  assert.equal((await ask('Are you male or female?')).patient.text, "Can't you tell?");
  assert.equal((await ask('Which illness do you think this is?')).patient.text, "Shouldn't you tell me?");
  assert.equal((await ask('What is the capital of France?')).patient.text, FIXED_REPLIES.not_understood);
  assert.equal((await ask('Do you take any medication?')).patient.text, "I don't know.");
  assert.equal((await ask('What is your name?')).patient.text, "I'm Laura.");
});

test('direct questions about the diagnosis or age get their fixed reply without a model call', async () => {
  const { chat, requests } = fakeChat(output({ intent: 'unknown' }));
  const { ask } = await start('hard', chat);
  for (const question of ['Do you think you have asthma?', 'Is it COPD?', "I think it's probably cancer.", 'Could this be bronchitis?', 'What is your diagnosis?']) {
    assert.equal((await ask(question)).patient.text, "Shouldn't you tell me?", question);
  }
  assert.equal((await ask('How old are you?')).patient.text, "Can't you tell?");
  assert.equal(requests.length, 0);
  // A family-history question names a disease too, but isn't about the patient's own diagnosis.
  assert.equal((await ask('Does anyone in your family have asthma?')).patient.text, "I don't know.");
  assert.equal(requests.length, 1);
});

test('an answer ID that isn’t in the bank becomes "I don’t know."', async () => {
  const { chat } = fakeChat(output({ answer_ids: ['made-up-1'], reply: 'My dog has been coughing too.' }));
  const { ask } = await start('easy', chat);
  assert.equal((await ask('Any pets?')).patient.text, FIXED_REPLIES.unknown);
});

test('falls back to the recorded answer if the reply names a disease', async () => {
  const { chat } = fakeChat(output({ answer_ids: ['courses-1'], reply: 'Three months ago, probably my asthma.' }));
  const { ask } = await start('easy', chat);
  assert.equal((await ask('When did it start?')).patient.text, 'The first spell was about 3 months ago.');
});

test('hard mode answers a vague question with the hard reply and never leaks the hidden fact', async () => {
  const { chat } = fakeChat(
    output({ answer_ids: ['courses-1'], vague: true, reply: 'I first noticed it about three months ago.' }),
    output({ answer_ids: ['courses-1'], vague: true, reply: 'Honestly, the appointment reminder is what I remember most.' }),
    output({ answer_ids: ['courses-1'], vague: false, reply: 'About three months ago.' }),
  );
  const { api, session, ask } = await start('hard', chat);
  assert.equal((await ask('Tell me more.')).patient.text, 'The date on the appointment reminder is the one I remember.');
  assert.equal((await ask('Anything else?')).patient.text, 'Honestly, the appointment reminder is what I remember most.');
  assert.equal((await ask('When exactly did the first spell happen?')).patient.text, 'About three months ago.');
  await api.endSession(session.sessionId);
});

test('test requests show results straight from the record', async () => {
  const { chat } = fakeChat(
    output({ intent: 'tests', tests: ['spirometry', 'temperature'], reply: 'Sure, go ahead.' }),
    output({ intent: 'tests', tests: ['temperature'], reply: 'Last time my temperature was 39 degrees.' }),
    output({ intent: 'tests', tests: [], reply: 'Okay.' }),
  );
  const { ask } = await start('easy', chat);
  const first = await ask('Can we do spirometry and take your temperature?');
  assert.equal(first.patient.text, 'Sure, go ahead.');
  assert.deepEqual(first.results, [
    { test: 'spirometry', label: 'Spirometry', text: patient.tests[0].text },
    { test: 'temperature', label: 'Temperature', text: '36.8 °C' },
  ]);
  assert.equal((await ask('Temperature again, please.')).patient.text, 'Sure, go ahead.');
  assert.equal((await ask('Can we do a blood test?')).results[0].test, 'unavailable');
});

test('a repeated question or text without letters costs no model call', async () => {
  const { chat, requests } = fakeChat(output({ answer_ids: ['exposures-1'], reply: 'No, never.' }));
  const { ask } = await start('easy', chat);
  assert.equal((await ask('Do you smoke?')).patient.text, 'No, never.');
  assert.equal((await ask('Do you smoke??')).patient.text, 'No, never.');
  assert.equal((await ask('???')).patient.text, FIXED_REPLIES.not_understood);
  assert.equal(requests.length, 1);
});

test('only the last three exchanges are sent with a new question', async () => {
  const { chat, requests } = fakeChat(...Array.from({ length: 5 }, () => output({ intent: 'unknown' })));
  const { ask } = await start('easy', chat);
  for (const question of ['First?', 'Second?', 'Third?', 'Fourth?', 'Fifth?']) await ask(question);
  const latest = requests[4].messages[2].content;
  assert.match(latest, /Second\?[\s\S]*Third\?[\s\S]*Fourth\?[\s\S]*Fifth\?/);
  assert.doesNotMatch(latest, /First\?/);
});

test('the feedback adds the case key and keeps the model’s points short', async () => {
  const { chat, requests } = fakeChat(
    output({ answer_ids: ['courses-1'], reply: 'Three months ago.' }),
    output({ intent: 'tests', tests: ['temperature'], reply: 'Sure.' }),
    { summary: 'Your diagnosis matches.', strengths: ['a', 'b', 'c', 'd'], improvements: ['1', '2', '3', '4', '5'] },
  );
  const { api, session, ask } = await start('easy', chat);
  await ask('When did it start?');
  await ask('Can I take your temperature?');
  await api.endSession(session.sessionId);
  const { feedback } = await api.submitAssessment(session.sessionId, { workingDiagnosis: 'Asthma', rationale: 'Variable symptoms.', nextStep: 'Spirometry.' });
  assert.equal(feedback.expectedDiagnosis, 'Asthma');
  assert.deepEqual(feedback.keyFindings, patient.keyFindings);
  assert.equal(feedback.summary, 'Your diagnosis matches.');
  assert.equal(feedback.strengths.length, 3);
  assert.equal(feedback.improvements.length, 4);

  const evaluation = JSON.parse(requests[2].messages[1].content);
  assert.equal(requests[2].purpose, 'evaluation');
  assert.equal(evaluation.expected_diagnosis, 'Asthma');
  assert.deepEqual(evaluation.results_the_student_saw, [{ test: 'temperature', result: '36.8 °C' }]);
  assert.deepEqual(evaluation.facts.map((fact: { id: string; obtained: boolean }) => [fact.id, fact.obtained]), [
    ['complaint-1', true], ['courses-1', true], ['exposures-1', false],
  ]);
  assert.deepEqual(evaluation.topics_never_asked, ['exposures']);
});

test('feedback for an interview without questions needs no model call', async () => {
  const { chat, requests } = fakeChat();
  const { api, session } = await start('easy', chat);
  await api.endSession(session.sessionId);
  const { feedback } = await api.submitAssessment(session.sessionId, { workingDiagnosis: 'Asthma', rationale: 'Guess.', nextStep: 'Spirometry.' });
  assert.match(feedback.summary, /without asking the patient any questions/);
  assert.equal(requests.length, 0);
});

test('a model failure is a retryable error for the student', async t => {
  t.mock.method(console, 'error', () => {});
  const { chat } = fakeChat();
  const { ask } = await start('easy', chat);
  await assert.rejects(ask('When did it start?'), (error: unknown) =>
    error instanceof ApiError && error.code === 'service_unavailable' && error.retryable);
});
