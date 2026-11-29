// Teacher cases from the case creator: checked, saved, reloaded and used by the AI patient. No OpenAI calls.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { ApiError } from '../api/client.ts';
import type { CaseDraft } from '../api/contract.ts';
import { createLocalApi } from '../api/local-backend.ts';
import { CUSTOM_CASES_FILE, caseToDraft, deleteCustomCase, draftToCase, loadCustomCases, saveCustomCase, updateCustomCase, validateDraft } from './custom-cases.ts';
import { createLlmResponder } from './llm-patient.ts';
import type { ChatClient } from './openai.ts';

const draft: CaseDraft = {
  displayName: '  Greta ',
  age: 67,
  sex: 'female',
  diagnosis: 'Chronic obstructive lung disease',
  complaint: { easy: 'I get breathless on the stairs.', hard: 'Stairs are hard lately.' },
  facts: [
    { category: 'exposures', text: 'I smoked for forty years.', hardText: '' },
    { category: 'exposures', text: 'I stopped two years ago.', hardText: 'I quit a while back.' },
    { category: 'courses', text: '', hardText: '' },
  ],
  tests: {
    spirometry: { text: 'FEV₁/FVC 0.55 after bronchodilator.', abnormal: true },
    temperature: { text: '36.7 °C', abnormal: false },
    chest_ct: { text: '   ', abnormal: false },
    made_up: { text: 'Should be dropped.', abnormal: true },
  },
};

const rejectsInvalid = (body: unknown, pattern: RegExp) =>
  assert.throws(() => validateDraft(body), (error: unknown) => error instanceof ApiError && error.code === 'invalid_request' && pattern.test(error.message));

test('a draft is cleaned: blank facts and tests are dropped and unknown tests ignored', () => {
  const clean = validateDraft(draft);
  assert.equal(clean.displayName, 'Greta');
  assert.equal(clean.facts.length, 2);
  assert.deepEqual(Object.keys(clean.tests), ['spirometry', 'temperature']);
});

test('a draft without the essentials or with bad values is refused', () => {
  rejectsInvalid({ ...draft, displayName: '' }, /name/i);
  rejectsInvalid({ ...draft, diagnosis: ' ' }, /diagnosis/i);
  rejectsInvalid({ ...draft, complaint: { easy: '', hard: '' } }, /complaint/i);
  rejectsInvalid({ ...draft, age: 200 }, /age/i);
  rejectsInvalid({ ...draft, sex: 'other' }, /female or male/i);
  rejectsInvalid({ ...draft, facts: [{ category: 'astrology', text: 'Leo.', hardText: '' }] }, /topic/i);
  rejectsInvalid({ ...draft, facts: Array.from({ length: 41 }, () => ({ category: 'courses', text: 'x', hardText: '' })) }, /at most 40/);
  rejectsInvalid(null, /JSON/);
});

test('the case has the same shape as a generated one, and copying it back gives the same draft', () => {
  const clean = validateDraft(draft);
  const caseData = draftToCase('custom-1', clean);
  assert.equal(caseData.opening.easy, 'Hi, I’m Greta. I get breathless on the stairs.');
  assert.equal(caseData.opening.hard, 'Stairs are hard lately.');
  assert.deepEqual(caseData.bank.map(item => item.id), ['complaint-1', 'exposures-1', 'exposures-2']);
  assert.deepEqual(caseData.tests.map(item => item.key), ['spirometry', 'temperature']);
  assert.deepEqual(caseData.keyFindings, ['Spirometry: FEV₁/FVC 0.55 after bronchodilator.']);
  assert.deepEqual(caseToDraft(caseData), clean);
});

test('saved cases survive a reload and are added, never overwritten', () => {
  const dir = mkdtempSync(path.join(tmpdir(), 'vip-cases-'));
  try {
    assert.deepEqual(loadCustomCases(dir), []);
    saveCustomCase(dir, validateDraft(draft), 'custom-a');
    saveCustomCase(dir, validateDraft({ ...draft, displayName: 'Otto', sex: 'male' }), 'custom-b');
    const loaded = loadCustomCases(dir);
    assert.deepEqual(loaded.map(item => [item.caseId, item.patient.displayName]), [['custom-a', 'Greta'], ['custom-b', 'Otto']]);
    assert.equal(JSON.parse(readFileSync(path.join(dir, CUSTOM_CASES_FILE), 'utf8')).cases.length, 2);

    writeFileSync(path.join(dir, CUSTOM_CASES_FILE), '{broken');
    assert.throws(() => saveCustomCase(dir, validateDraft(draft)));
    assert.equal(readFileSync(path.join(dir, CUSTOM_CASES_FILE), 'utf8'), '{broken');
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('a saved case can be edited in place and deleted', () => {
  const dir = mkdtempSync(path.join(tmpdir(), 'vip-cases-'));
  try {
    saveCustomCase(dir, validateDraft(draft), 'custom-a');
    saveCustomCase(dir, validateDraft({ ...draft, displayName: 'Otto', sex: 'male' }), 'custom-b');
    updateCustomCase(dir, 'custom-a', validateDraft({ ...draft, displayName: 'Greta B.' }));
    assert.deepEqual(loadCustomCases(dir).map(item => [item.caseId, item.patient.displayName]), [['custom-a', 'Greta B.'], ['custom-b', 'Otto']]);
    deleteCustomCase(dir, 'custom-a');
    assert.deepEqual(loadCustomCases(dir).map(item => item.caseId), ['custom-b']);
    assert.throws(() => deleteCustomCase(dir, 'custom-a'), (error: unknown) => error instanceof ApiError && error.status === 404);
    assert.throws(() => updateCustomCase(dir, 'nope', validateDraft(draft)), (error: unknown) => error instanceof ApiError && error.status === 404);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('the AI patient answers from a teacher case and shows only its named tests', async () => {
  const prompts: string[] = [];
  const outputs = [
    { intent: 'answer', answer_ids: ['exposures-1'], tests: [], vague: false, reply: 'Yes, I smoked for forty years.' },
    { intent: 'tests', answer_ids: [], tests: ['spirometry'], vague: false, reply: 'Sure.' },
  ];
  const chat: ChatClient = async request => { prompts.push(JSON.stringify(request.messages)); return outputs.shift(); };
  const caseData = draftToCase('custom-1', validateDraft(draft));
  const api = createLocalApi([caseData], { delayMs: 0, responder: createLlmResponder(chat), replySource: 'llm' });
  const session = await api.createSession({ difficulty: 'easy', caseId: 'custom-1' });
  assert.equal(session.patient.displayName, 'Greta');
  const ask = (text: string) => api.sendTurn(session.sessionId, { clientTurnId: crypto.randomUUID(), text });
  assert.equal((await ask('Have you ever smoked?')).patient.text, 'Yes, I smoked for forty years.');
  assert.deepEqual((await ask('Can we do spirometry?')).results.map(result => result.test), ['spirometry']);
  assert.doesNotMatch(prompts.join(' '), /obstructive|0\.55/i);
});
