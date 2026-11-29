// The AI patient with a fake model: no OpenAI calls and no credit spent.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ApiError } from '../api/client.ts';
import type { TurnRequest } from '../api/contract.ts';
import { createLocalApi } from '../api/local-backend.ts';
import type { DatasetCase } from './dataset.ts';
import { createLlmResponder } from './llm-patient.ts';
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
    { id: 'chart-1', category: 'prior_result', text: '2025-03-01 | Peak flow', hardText: null, followUpQuestion: null },
    { id: 'chart-2', category: 'prior_result', text: '2024-03-01 | Peak flow', hardText: null, followUpQuestion: null },
    { id: 'complaint-1', category: 'complaint', text: 'I get out of breath more easily than I used to.', hardText: 'I thought I was just out of shape.', followUpQuestion: 'What feels different about your breathing?' },
    { id: 'courses-1', category: 'courses', text: 'The first spell was about 3 months ago.', hardText: 'The date on the appointment reminder is the one I remember.', followUpQuestion: 'When did you first notice it?' },
    { id: 'exposures-1', category: 'exposures', text: "I've never smoked or vaped.", hardText: "It isn't how I would describe myself.", followUpQuestion: 'Have you ever smoked?' },
  ],
  priorTests: [
    { key: 'chart-1', label: 'Peak flow on 2025-03-01', text: '315 L/min', abnormal: false },
    { key: 'chart-2', label: 'Peak flow on 2024-03-01', text: '290 L/min', abnormal: false },
  ],
  tests: [
    { key: 'spirometry', label: 'Spirometry', text: 'FEV₁ 2.6 L and FVC 4.0 L before bronchodilator (FEV₁/FVC 0.65); FEV₁ 3.1 L and FVC 4.1 L after (FEV₁/FVC 0.76).', abnormal: true },
    { key: 'temperature', label: 'Temperature', text: '36.8 °C', abnormal: false },
    { key: 'chest_ct', label: 'Chest CT', text: 'No focal findings.', abnormal: false },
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

async function start(difficulty: 'easy' | 'hard', chat: ChatClient, caseData = patient) {
  const api = createLocalApi([caseData], { delayMs: 0, responder: createLlmResponder(chat), replySource: 'llm' });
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

test('identity, uncertainty and diagnosis deflection use generated language, with a fixed off-topic boundary', async () => {
  const { chat, requests } = fakeChat(
    output({ intent: 'identity', reply: 'I turned 53 this year.' }),
    output({ intent: 'diagnosis', reply: 'I came in to find that out.' }),
    output({ intent: 'unknown', reply: 'I can’t remember the names of any tablets.' }),
    output({ intent: 'off_topic', reply: 'Paris.' }),
  );
  const { ask } = await start('hard', chat);
  assert.equal((await ask('How old are you?')).patient.text, 'I turned 53 this year.');
  assert.equal((await ask('Could it be asthma?')).patient.text, 'I came in to find that out.');
  assert.equal((await ask('Which medicines do you take?')).patient.text, 'I can’t remember the names of any tablets.');
  assert.equal((await ask('What is the capital of France?')).patient.text, 'This is not on topic.');
  assert.equal((await ask('???')).patient.text, 'This is not on topic.');
  assert.equal(requests.length, 4);
});

test('a yes/no question the case does not cover gets a refusal instead of a guess or an unknown', async () => {
  const { chat } = fakeChat(
    output({ intent: 'unknown', reply: 'I don’t know if I have pets.' }),
    output({ intent: 'unknown', reply: 'I’m not sure.' }),
    output({ intent: 'unknown', reply: 'I’m not sure.' }),
    output({ intent: 'unknown', reply: 'I don’t remember what my job involved.' }),
    output({ answer_ids: [], reply: 'Yes, two daughters.' }),
    output({ answer_ids: ['exposures-1'], reply: 'No, I’ve never smoked.' }),
  );
  const { ask } = await start('easy', chat);
  const pets = await ask('Do you have any pets?');
  assert.equal(pets.patient.text, 'I don’t want to disclose this information.');
  assert.equal((await ask('So, have you travelled abroad recently?')).patient.text, 'I don’t want to disclose this information.');
  assert.equal((await ask('Any allergies?')).patient.text, 'I don’t want to disclose this information.');
  assert.equal((await ask('What did your job involve?')).patient.text, 'I don’t remember what my job involved.');
  // A grounded-looking answer with no case fact behind it is also refused for a yes/no question.
  assert.equal((await ask('Do you have kids')).patient.text, 'I don’t want to disclose this information.');
  assert.equal((await ask('Do you smoke?')).patient.text, 'No, I’ve never smoked.');
});

test('discards an ungrounded history response or a diagnosis leak', async () => {
  const { chat } = fakeChat(
    output({ answer_ids: ['made-up-1'], reply: 'My dog has been coughing too.' }),
    output({ answer_ids: ['courses-1'], reply: 'Probably my asthma.' }),
  );
  const { ask } = await start('easy', chat);
  assert.doesNotMatch((await ask('Any pets?')).patient.text, /dog/);
  assert.doesNotMatch((await ask('When did it start?')).patient.text, /asthma/);
});

test('a vague Hard reply reveals no credited fact, while a specific follow-up gets it', async () => {
  const { chat, requests } = fakeChat(
    output({ vague: true, reply: 'Umm, I’m a bit hazy on that.' }),
    output({ answer_ids: ['courses-1'], reply: 'About three months ago.' }),
  );
  const { ask } = await start('hard', chat);
  assert.equal((await ask('Tell me more.')).patient.text, 'Umm, I’m a bit hazy on that.');
  assert.equal((await ask('When did it start?')).patient.text, 'About three months ago.');
  assert.deepEqual(JSON.parse(requests[1].messages[2].content).disclosed_fact_ids, ['complaint-1']);
  assert.doesNotMatch(requests[0].messages[1].content, /appointment reminder/);
});

test('a broad Hard symptom question gets an impression, and only a focused follow-up discloses the history', async () => {
  const { chat, requests } = fakeChat(
    output({ vague: true, answer_ids: ['courses-1'], reply: 'It started 80 years ago.' }),
    output({ answer_ids: ['courses-1'], reply: 'About three months ago.' }),
    { summary: 'You clarified the timeline.', strengths: [], improvements: [], diagnosis_matches: true },
  );
  const { api, session, ask } = await start('hard', chat);
  assert.equal((await ask('How has it been lately?')).patient.text, 'I tend to take it in stride.');
  assert.equal((await ask('When did it first start?')).patient.text, 'About three months ago.');
  const followUp = JSON.parse(requests[1].messages[2].content);
  assert.deepEqual(followUp.disclosed_fact_ids, ['complaint-1']);
  assert.deepEqual(followUp.recent_exchanges, [{ student: 'How has it been lately?', patient: 'I tend to take it in stride.' }]);
  await api.endSession(session.sessionId);
  const { feedback } = await api.submitAssessment(session.sessionId, { workingDiagnosis: 'Asthma', rationale: 'Variable symptoms.', nextStep: 'Spirometry.' });
  assert.equal(feedback.diagnosisMatches, true);
  const evaluation = JSON.parse(requests[2].messages[1].content);
  assert.deepEqual(evaluation.transcript.map((turn: { understood_as: string }) => turn.understood_as), ['vague', 'answer']);
  assert.equal(evaluation.facts.find((fact: { id: string }) => fact.id === 'courses-1').obtained, true);
});

test('Hard patients keep their reporting style across sessions and Easy uses the factual reply', async () => {
  const broad = output({ vague: true, answer_ids: ['courses-1'], reply: 'I notice it from time to time.' });
  const { chat, requests } = fakeChat(
    broad, broad, broad, broad,
    output({ answer_ids: ['courses-1'], reply: 'About three months ago.' }),
    { summary: 'You asked about symptoms.', strengths: [], improvements: ['Ask when the first spell happened.'], diagnosis_matches: true },
  );
  const secondPatient = { ...patient, caseId: 'p2' };
  const downplays = await start('hard', chat);
  const emphasizes = await start('hard', chat, secondPatient);
  const returning = await start('hard', chat, secondPatient);
  const easy = await start('easy', chat, secondPatient);
  assert.equal((await downplays.ask('How has it been?')).patient.text, 'I tend to take it in stride.');
  assert.equal((await emphasizes.ask('How has it been?')).patient.text, 'It feels like a lot to deal with.');
  assert.equal((await emphasizes.ask('Can you tell me more?')).patient.text, 'It gets on my mind more than I’d like.');
  assert.equal((await returning.ask('How has it been?')).patient.text, 'It feels like a lot to deal with.');
  assert.equal((await easy.ask('How has it been?')).patient.text, 'About three months ago.');
  assert.deepEqual(requests.map(request => JSON.parse(request.messages[1].content).symptom_reporting_style), [
    'downplays', 'emphasizes', 'emphasizes', 'emphasizes', undefined,
  ]);
  await returning.api.endSession(returning.session.sessionId);
  await returning.api.submitAssessment(returning.session.sessionId, { workingDiagnosis: 'Asthma', rationale: 'Variable symptoms.', nextStep: 'Spirometry.' });
  const evaluation = JSON.parse(requests[5].messages[1].content);
  assert.equal(evaluation.facts.find((fact: { id: string }) => fact.id === 'courses-1').obtained, false);
});

test('Hard symptom impressions reject non-symptom links and leave investigation requests intact', async () => {
  const { chat } = fakeChat(
    output({ vague: true, answer_ids: ['exposures-1'], reply: 'I smoke cigarettes.' }),
    output({ intent: 'tests', tests: ['spirometry'], reply: 'Sure, let’s do it.' }),
  );
  const { ask } = await start('hard', chat);
  assert.equal((await ask('What else should I know?')).patient.text, 'I’m not quite sure what part you mean.');
  const testReply = await ask('Can we do spirometry?');
  assert.equal(testReply.patient.text, 'Sure, let’s do it.');
  assert.equal(testReply.results[0].text, patient.tests[0].text);
});

test('keeps historical results and current exams distinct and out of the model context', async () => {
  const { chat, requests } = fakeChat(
    output({ intent: 'tests', tests: ['chart-1'], reply: 'You should have that in my notes.' }),
    output({ intent: 'tests', tests: ['spirometry'], reply: 'Sure, let’s do it.' }),
    output({ intent: 'tests', tests: ['chest_ct'], reply: 'Okay.' }),
  );
  const { ask } = await start('easy', chat);
  const past = await ask('What did the previous peak flow show?');
  assert.deepEqual(past.results, [{ test: 'chart-1', label: 'Peak flow on 2025-03-01', text: '315 L/min' }]);
  assert.equal((await ask('Can we do spirometry now?')).results[0].test, 'spirometry');
  assert.equal((await ask('Can I see a chest X-ray?')).results[0].test, 'unavailable');
  assert.doesNotMatch(JSON.stringify(requests), /315 L\/min|FEV₁ 2\.6/);
});

test('a deliberate repeat uses the preceding answer rather than replaying the cached reply', async () => {
  const { chat, requests } = fakeChat(
    output({ answer_ids: ['exposures-1'], reply: 'No, I have never smoked at any point.' }),
    output({ answer_ids: ['exposures-1'], reply: 'No, never.' }),
  );
  const { ask } = await start('easy', chat);
  assert.equal((await ask('Do you smoke?')).patient.text, 'No, I have never smoked at any point.');
  assert.equal((await ask('Do you smoke?')).patient.text, 'No, never.');
  const context = JSON.parse(requests[1].messages[2].content);
  assert.deepEqual(context.disclosed_fact_ids, ['complaint-1', 'exposures-1']);
  assert.equal(context.recent_exchanges[0].student, 'Do you smoke?');
});

test('only the last three full exchanges are sent and older disclosed facts are retained', async () => {
  const { chat, requests } = fakeChat(
    output({ answer_ids: ['courses-1'], reply: 'About three months ago.' }),
    ...Array.from({ length: 4 }, () => output({ intent: 'unknown', reply: 'I’m not sure.' })),
  );
  const { ask } = await start('easy', chat);
  for (const question of ['First?', 'Second?', 'Third?', 'Fourth?', 'Fifth?']) await ask(question);
  const latest = JSON.parse(requests[4].messages[2].content);
  assert.deepEqual(latest.recent_exchanges.map(({ student }: { student: string }) => student), ['Second?', 'Third?', 'Fourth?']);
  assert.equal(latest.newest_student_message, 'Fifth?');
  assert.deepEqual(latest.disclosed_fact_ids, ['complaint-1', 'courses-1']);
});

test('the feedback adds the case key and keeps the model’s points short', async () => {
  const { chat, requests } = fakeChat(
    output({ answer_ids: ['courses-1'], reply: 'Three months ago.' }),
    { summary: 'Your diagnosis matches.', strengths: ['a', 'b', 'c', 'd'], improvements: ['1', '2', '3', '4', '5'], diagnosis_matches: true },
  );
  const { api, session, ask } = await start('easy', chat);
  await ask('When did it start?');
  await ask('Can I take your temperature?');
  await api.endSession(session.sessionId);
  const note = { history: 'Cough for three months.', workingDiagnosis: 'Asthma', diagnosisCertainty: 'suspected' as const, rationale: 'Variable symptoms.', nextStep: 'Spirometry.' };
  const { feedback } = await api.submitAssessment(session.sessionId, note);
  assert.equal(feedback.expectedDiagnosis, 'Asthma');
  assert.deepEqual(feedback.keyFindings, patient.keyFindings);
  assert.equal(feedback.summary, 'Your diagnosis matches.');
  assert.equal(feedback.diagnosisMatches, true);
  assert.equal(feedback.strengths.length, 3);
  assert.equal(feedback.improvements.length, 4);

  const evaluation = JSON.parse(requests[1].messages[1].content);
  assert.equal(requests[1].purpose, 'evaluation');
  assert.equal(evaluation.expected_diagnosis, 'Asthma');
  assert.deepEqual(evaluation.results_the_student_saw, [{ test: 'temperature', result: '36.8 °C' }]);
  assert.deepEqual(evaluation.facts.map((fact: { id: string; obtained: boolean }) => [fact.id, fact.obtained]), [
    ['complaint-1', true], ['courses-1', true], ['exposures-1', false],
  ]);
  assert.deepEqual(evaluation.topics_never_asked, ['exposures']);
  assert.deepEqual(evaluation.student_assessment, note);
});

test('session test options expose only current test keys and labels', async () => {
  const { chat, requests } = fakeChat();
  const { session } = await start('hard', chat);
  assert.deepEqual(session.availableTests, [
    { test: 'spirometry', label: 'Spirometry' },
    { test: 'temperature', label: 'Temperature' },
    { test: 'chest_ct', label: 'Chest CT' },
  ]);
  assert.doesNotMatch(JSON.stringify(session), /Asthma|315 L\/min|36\.8|No focal findings/);
  assert.equal(requests.length, 0);
});

test('typed questions work for a case with no recorded investigations', async () => {
  const { chat, requests } = fakeChat(output({ intent: 'tests', tests: ['chest_ct'] }));
  const caseData = { ...patient, tests: [], priorTests: [] };
  const api = createLocalApi([caseData], { delayMs: 0, responder: createLlmResponder(chat), replySource: 'llm' });
  const { sessionId, availableTests } = await api.createSession({ difficulty: 'hard' });
  assert.deepEqual(availableTests, []);
  const reply = await api.sendTurn(sessionId, { clientTurnId: 'typed-test', text: 'Can I order a chest CT?' });
  assert.deepEqual(reply.results.map(result => result.test), ['unavailable']);
  const properties = requests[0].schema.properties as Record<string, unknown>;
  assert.deepEqual(properties.tests, { type: 'array', items: { type: 'string' } });
});

test('a picker turn returns one exact result and grading receives only the distinct results shown', async () => {
  const { chat, requests } = fakeChat({ summary: 'Feedback.', strengths: [], improvements: [], diagnosis_matches: true });
  const { api, session: { sessionId }, ask } = await start('easy', chat);
  const order = { clientTurnId: 'test-order', testKey: 'temperature' };
  const reply = await api.sendTurn(sessionId, order);
  const temperature = { test: 'temperature', label: 'Temperature', text: '36.8 °C' };
  assert.deepEqual(reply.patient, { text: '', audioUrl: null });
  assert.deepEqual(reply.results, [temperature]);
  assert.deepEqual(await api.sendTurn(sessionId, { ...order, testKey: 'chest_ct' }), reply);

  for (const request of [
    { clientTurnId: 'mixed', testKey: 'chest_ct', text: 'Order every test.' },
    { clientTurnId: 'null-text', testKey: 'chest_ct', text: null },
    { clientTurnId: 'chart', testKey: 'chart-1' },
    { clientTurnId: 'unknown', testKey: 'not-a-test' },
    { clientTurnId: 'prefix', testKey: 'chest' },
  ]) {
    await assert.rejects(api.sendTurn(sessionId, request as TurnRequest), (error: unknown) =>
      error instanceof ApiError && error.code === 'invalid_request');
  }
  await ask('Can I take your temperature?');
  await ask('Can I check your heart rate?');
  await ask('Can I see your previous results?');
  assert.equal(requests.length, 0);
  assert.equal((await api.endSession(sessionId)).turnCount, 4);
  const { feedback } = await api.submitAssessment(sessionId, { workingDiagnosis: 'Asthma', rationale: 'Variable symptoms.', nextStep: 'Spirometry.' });
  // A general request for earlier results only asks which examination, so it shows nothing.
  assert.deepEqual(feedback.testsReviewed, [temperature]);

  assert.deepEqual(requests.map(request => request.purpose), ['evaluation']);
  const evaluation = JSON.parse(requests[0].messages[1].content);
  assert.deepEqual(evaluation.results_the_student_saw, [
    { test: 'temperature', result: '36.8 °C' },
  ]);
  assert.deepEqual(evaluation.transcript[0], { q: 1, student: 'Order Temperature', patient: '', understood_as: 'tests', tests: ['temperature'] });
  assert.doesNotMatch(JSON.stringify(evaluation.transcript), /Order every test/);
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


test('standalone greetings and acknowledgements stay local but a greeting with a question uses the model', async () => {
  const { chat, requests } = fakeChat(output({ answer_ids: ['courses-1'], reply: 'About three months ago.' }));
  const { ask } = await start('easy', chat);
  assert.equal((await ask('hi')).patient.text, 'Hello.');
  assert.equal((await ask('ok.')).patient.text, '');
  assert.equal(requests.length, 0);
  assert.equal((await ask('Hi! When did it start?')).patient.text, 'About three months ago.');
  assert.equal(requests.length, 1);
});

test('doctor-style model replies are discarded before they can seed another role reversal', async () => {
  const { chat, requests } = fakeChat(
    output({ intent: 'greeting', reply: 'Hi Jan, thanks for coming in. Can you tell me when your cough started?' }),
    output({ intent: 'clarify', reply: 'Hi, nice to meet you. How can I help you with your cough today?' }),
  );
  const { ask } = await start('hard', chat);
  assert.equal((await ask('Hello, nice to meet you.')).patient.text, 'Sorry, could you ask me that again?');
  assert.equal((await ask('Shall we continue then?')).patient.text, 'Sorry, could you ask me that again?');
  assert.doesNotMatch(requests[1].messages[2].content, /thanks for coming in/);
});


test('a prior test comparison returns both dates without sending their values to the model', async () => {
  const { chat, requests } = fakeChat(output({ intent: 'tests', tests: ['chart-1', 'chart-2'], reply: 'They should both be in my notes.' }));
  const { ask } = await start('easy', chat);
  const reply = await ask('Can I compare your previous peak flow readings?');
  assert.deepEqual(reply.results.map(result => result.text), ['315 L/min', '290 L/min']);
  assert.doesNotMatch(requests[0].messages[1].content, /315|290/);
});


test('a vital follow-up returns the same current measurement as the panel, with no model call', async () => {
  const { chat, requests } = fakeChat();
  const { ask } = await start('hard', chat);
  const panel = await ask('can i see your vitals');
  const followUp = await ask('whats your temperature?');
  assert.deepEqual(followUp.results, panel.results.filter(result => result.test === 'temperature'));
  assert.equal(followUp.results[0].text, '36.8 °C');
  assert.equal(followUp.patient.text, '');
  assert.equal((await ask("Wht's your current heart rate")).results[0].test, 'unavailable');
  assert.equal(requests.length, 0);
});

test('a request for earlier records asks which examination, and a vague exam request asks for clarification', async () => {
  const { chat, requests } = fakeChat();
  const { ask } = await start('easy', chat);
  const prior = await ask('Do you have any previous medical records to show me');
  assert.deepEqual(prior.results, []);
  assert.equal(prior.patient.text, 'Which earlier examination would you like to see?');
  assert.match((await ask('do ou have any examinations?')).patient.text, /before.*now/);
  assert.equal(requests.length, 0);
});

test('results are shown only for examinations the student names explicitly', async () => {
  const { chat } = fakeChat(
    output({ intent: 'tests', tests: ['spirometry', 'temperature'], reply: 'Sure.' }),
    output({ intent: 'tests', tests: ['spirometry'], reply: 'Okay, go ahead.' }),
    output({ intent: 'tests', tests: [], reply: 'Okay.' }),
    output({ intent: 'tests', tests: ['chest_ct'], reply: 'Okay.' }),
    output({ intent: 'tests', tests: ['spirometry', 'chest_ct'], reply: 'Sure.' }),
  );
  const { ask } = await start('easy', chat);
  const generic = await ask('Can we run some tests?');
  assert.deepEqual(generic.results, []);
  assert.equal(generic.patient.text, 'Which examination would you like to do?');
  assert.deepEqual((await ask('Let’s do that test again.')).results, []);
  assert.deepEqual((await ask('Can I see your results please?')).results, []);
  assert.deepEqual((await ask('Can I listen to your chest?')).results, []);
  const both = await ask('Can we do spirometry and a chest CT?');
  assert.deepEqual(both.results.map(result => result.test), ['spirometry', 'chest_ct']);
});
