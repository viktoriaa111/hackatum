import assert from 'node:assert/strict';
import test from 'node:test';
import { MAX_PAST_CASES, PAST_CASES_KEY, clearPastCases, deletePastCase, keyFindingCoverage, loadPastCases, pastCaseStats, savePastCase, type PastCase } from './past-cases.ts';

function memoryStorage(initial: Record<string, string> = {}) {
  const data = new Map(Object.entries(initial));
  return {
    getItem: (key: string) => data.get(key) ?? null,
    setItem: (key: string, value: string) => { data.set(key, value); },
    removeItem: (key: string) => { data.delete(key); },
  };
}

const pastCase = (id: string, change: Partial<PastCase> = {}): PastCase => ({
  id, finishedAt: '2026-11-29T10:00:00.000Z', specialty: 'Pulmonology', difficulty: 'easy', caseId: 'case-1',
  patient: { displayName: 'Maria', age: 50, sex: 'female' }, questionCount: 3,
  messages: [{ speaker: 'student', text: 'Do you smoke?' }, { speaker: 'patient', text: 'No.' }],
  results: [{ test: 'spirometry', label: 'Spirometry', text: 'FEV1/FVC 0.62' }],
  visitNote: { history: 'Cough', workingDiagnosis: 'Asthma', diagnosisCertainty: 'suspected', differentials: '', rationale: 'Wheeze', nextStep: 'Inhaler' },
  myNotes: 'night cough', feedback: { expectedDiagnosis: 'Asthma', keyFindings: [], summary: 'Good', strengths: [], improvements: [], diagnosisMatches: true },
  ...change,
});

test('cases are saved newest first, survive a reload and can be deleted or cleared', () => {
  const storage = memoryStorage();
  assert.deepEqual(loadPastCases(storage), []);
  savePastCase(storage, pastCase('a'));
  savePastCase(storage, pastCase('b', { difficulty: 'hard', feedback: { ...pastCase('b').feedback, diagnosisMatches: false } }));
  assert.deepEqual(loadPastCases(storage).map(item => item.id), ['b', 'a']);
  assert.deepEqual(pastCaseStats(loadPastCases(storage)), { total: 2, correct: 1, hard: 1 });
  assert.deepEqual(deletePastCase(storage, 'b').map(item => item.id), ['a']);
  assert.deepEqual(clearPastCases(storage), []);
  assert.deepEqual(loadPastCases(storage), []);
});

test('only the newest cases are kept, and broken storage gives an empty list', () => {
  const storage = memoryStorage();
  for (let i = 0; i < MAX_PAST_CASES + 5; i++) savePastCase(storage, pastCase(`c${i}`));
  const kept = loadPastCases(storage);
  assert.equal(kept.length, MAX_PAST_CASES);
  assert.equal(kept[0].id, `c${MAX_PAST_CASES + 4}`);
  assert.deepEqual(loadPastCases(memoryStorage({ [PAST_CASES_KEY]: '{broken' })), []);
  assert.deepEqual(loadPastCases(memoryStorage({ [PAST_CASES_KEY]: '[{"id":1}]' })), []);
});

test('a key finding counts as seen only when the student requested that test', () => {
  const coverage = keyFindingCoverage(
    ['Spirometry: FEV1/FVC 0.62', 'Sweat chloride: 72 mmol/L', 'No abnormal findings in the current case’s recorded results.'],
    [{ test: 'spirometry', label: 'Spirometry', text: 'FEV1/FVC 0.62' }],
  );
  assert.deepEqual(coverage.map(item => item.seen), [true, false, true]);
});
