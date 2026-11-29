import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { hasDataset, loadDatasetCases } from './dataset.ts';

const writeJson = (dir: string, file: string, cases: unknown[]) =>
  writeFileSync(path.join(dir, file), JSON.stringify({ generation: {}, cases }));
const answers = (category: string, ...texts: string[]) => texts.map((answer, index) => ({ id: `${category}-${index + 1}`, answer }));
const syntheaContext = {
  encounter: { id: 'encounter-1', start: '2026-09-01T09:00:00Z', class: 'outpatient' },
  respiratory_immunizations: {
    influenza: { system: 'CVX', code: '140', date: '2025-10-01', encounter_id: 'encounter-0' },
  },
} as const;

// A small dataset in the format `python -m pulmonology_ds_creation generate` writes.
function makeDataset() {
  const dir = mkdtempSync(path.join(tmpdir(), 'vip-data-'));
  writeJson(dir, 'patients.json', [
    {
      id: 'p-asthma', age: 53, gender: 'F',
      synthea_context: syntheaContext,
      demographics: {
        full_name: 'Leila Morgan', birth_date: '1973-01-12',
        race: 'white', ethnicity: 'nonhispanic', marital_status: null,
      },
      chart_history: [
        { topic: 'prior_result', date: '2025-03-01', detail: 'Peak flow', result: '315 L/min', source: { table: 'observations', encounter_id: 'e1', code: 'x' } },
        { topic: 'ongoing_condition', date: '2024-04-01', detail: 'Asthma', source: { table: 'conditions', encounter_id: 'e2', code: 'y' } },
      ],
      past_symptoms: [{ age: 35, symptoms: ['Cough', 'Fatigue'] }, { age: 39, symptoms: ['Asthma'] }],
      history: {
        complaint: answers('complaint', 'I get out of breath more easily than I used to.', 'Stairs are harder lately.'),
        courses: answers('courses', 'It started 3 months ago.', 'It fades on its own.'),
        triggers: answers('triggers', 'Cold air sets it off.'),
      },
    },
    { id: 'p-bronchitis', age: 31, gender: 'M', history: { complaint: answers('complaint', 'I can’t seem to shake this cough.'), triggers: answers('triggers', 'Talking makes it worse.') } },
  ]);
  writeJson(dir, 'assessment.json', [
    {
      id: 'p-bronchitis', diagnosis: { description: 'Acute bronchitis' },
      clinical_results: {
        chest_ct: { label: 'Chest CT', status: 'normal', value: 'No lesion.' },
        spirometry: { label: 'Spirometry', status: 'normal', value: null },
      },
    },
    {
      id: 'p-asthma', diagnosis: { description: 'Asthma' },
      clinical_results: {
        spirometry: {
          label: 'Spirometry', status: 'abnormal', unit: 'L',
          value: { pre_bronchodilator: { fev1_l: 2, fvc_l: 3.2 }, post_bronchodilator: { fev1_l: 2.5, fvc_l: 3.3 } },
        },
        temperature: { label: 'Temperature', status: 'normal', unit: 'Cel', value: 36.8 },
        sweat_chloride: { label: 'Sweat chloride', status: 'normal', unit: 'mmol/L', value: 20 },
        chest_ct: { label: 'Chest CT', status: 'abnormal', value: 'A spiculated nodule  2 cm  is present.' },
        lung_pathology: { label: 'Lung pathology', status: 'not_indicated', value: 'Biopsy was not indicated.' },
        heart_rate: { label: 'Heart rate', status: 'normal', value: null },
        lung_exam: { label: 'Lung exam', status: 'normal', value: ' ' },
      },
    },
  ]);
  writeJson(dir, 'hard_context.json', [
    { id: 'p-asthma', hard_answers: { courses: [{ answer: 'I blamed the weather.', history_answer_id: 'courses-1', follow_up_question: 'When did it start?' }] } },
  ]);
  return dir;
}

test('recognises a folder with a generated dataset', () => {
  assert.equal(hasDataset(makeDataset()), true);
  assert.equal(hasDataset(mkdtempSync(path.join(tmpdir(), 'vip-empty-'))), false);
});

test('turns each Synthea patient into a case with its own answers', () => {
  const asthma = loadDatasetCases(makeDataset()).find(item => item.caseId === 'p-asthma');
  assert.ok(asthma);
  assert.equal(asthma.patient.sex, 'female');
  assert.equal(asthma.patient.age, 53);
  assert.equal(asthma.patient.displayName, 'Leila Morgan');
  assert.equal(asthma.openingId, 'complaint-1');
  assert.equal(asthma.opening.hard, 'I get out of breath more easily than I used to.');
  assert.match(asthma.opening.easy, new RegExp(`^Hi, I’m ${asthma.patient.displayName}\\. I get out of breath`));
  assert.deepEqual(asthma.answers.easy, ['Stairs are harder lately.', 'It started 3 months ago.', 'It fades on its own.', 'Cold air sets it off.']);
  assert.deepEqual(asthma.answers.hard, [...asthma.answers.easy, 'I blamed the weather.']);
  assert.equal(asthma.expectedDiagnosis, 'Asthma');
});

test('keeps each answer’s ID, topic and Hard-mode reply for the AI patient', () => {
  const asthma = loadDatasetCases(makeDataset()).find(item => item.caseId === 'p-asthma');
  assert.deepEqual(asthma?.bank.find(item => item.id === 'courses-1'), {
    id: 'courses-1', category: 'courses', text: 'It started 3 months ago.', hardText: 'I blamed the weather.', followUpQuestion: 'When did it start?',
  });
  assert.equal(asthma?.bank.find(item => item.id === 'triggers-1')?.hardText, null);
});

test('keeps optional Synthea context on the server-side case', () => {
  const cases = loadDatasetCases(makeDataset());
  const asthma = cases.find(item => item.caseId === 'p-asthma');
  const bronchitis = cases.find(item => item.caseId === 'p-bronchitis');
  assert.ok(asthma);
  assert.ok(bronchitis);
  assert.deepEqual(asthma.syntheaContext, syntheaContext);
  assert.equal(Object.hasOwn(bronchitis, 'syntheaContext'), false);
  assert.deepEqual(Object.keys(asthma.patient).sort(), ['age', 'displayName', 'sex']);
  assert.equal(asthma.bank.some(item => /encounter|immunization/.test(item.category)), false);
});

test('writes each test result as a readable sentence and lists the abnormal ones as key findings', () => {
  const asthma = loadDatasetCases(makeDataset()).find(item => item.caseId === 'p-asthma');
  const spirometry = 'FEV₁ 2.0 L and FVC 3.2 L before bronchodilator (FEV₁/FVC 0.63); FEV₁ 2.5 L and FVC 3.3 L after (FEV₁/FVC 0.76).';
  assert.deepEqual(asthma?.tests.map(item => [item.key, item.text]), [
    ['spirometry', spirometry],
    ['temperature', '36.8 °C'],
    ['sweat_chloride', '20 mmol/L'],
    ['chest_ct', 'A spiculated nodule, 2 cm, is present.'],
  ]);
  assert.deepEqual(asthma?.keyFindings, [`Spirometry: ${spirometry}`, 'Chest CT: A spiculated nodule, 2 cm, is present.']);
});

test('a patient with only normal results gets a clear key finding', () => {
  const bronchitis = loadDatasetCases(makeDataset()).find(item => item.caseId === 'p-bronchitis');
  assert.ok(bronchitis?.patient.displayName);
  assert.equal(bronchitis?.patient.sex, 'male');
  assert.deepEqual(bronchitis?.answers.hard, ['Talking makes it worse.']);
  assert.deepEqual(bronchitis?.priorTests, []);
  assert.deepEqual(bronchitis?.tests.map(test => test.key), ['chest_ct']);
  assert.match(bronchitis?.keyFindings[0] ?? '', /^No abnormal findings/);
});

test('skips current investigations without a recorded result', () => {
  const asthma = loadDatasetCases(makeDataset()).find(item => item.caseId === 'p-asthma');
  assert.ok(asthma);
  for (const key of ['lung_pathology', 'heart_rate', 'lung_exam']) {
    assert.equal(asthma.tests.some(item => item.key === key), false, key);
  }
});

test('keeps prior results available as chart requests and filters the target diagnosis out of history', () => {
  const asthma = loadDatasetCases(makeDataset()).find(item => item.caseId === 'p-asthma');
  assert.deepEqual(asthma?.priorTests, [
    { key: 'chart-1', label: 'Peak flow on 2025-03-01', text: '315 L/min', abnormal: false },
  ]);
  assert.match(asthma?.bank.find(item => item.id === 'chart-1')?.text ?? '', /Peak flow/);
  assert.deepEqual(asthma?.bank.find(item => item.id === 'symptom-1'), {
    id: 'symptom-1', category: 'past_symptoms', text: 'At age 35: Cough, Fatigue', hardText: null, followUpQuestion: null,
  });
  assert.doesNotMatch(JSON.stringify(asthma?.bank), /315 L\/min|Asthma/);
});
