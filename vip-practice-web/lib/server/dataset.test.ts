import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { hasDataset, loadDatasetCases } from './dataset.ts';

const writeJson = (dir: string, file: string, cases: unknown[]) =>
  writeFileSync(path.join(dir, file), JSON.stringify({ generation: {}, cases }));
const answers = (category: string, ...texts: string[]) => texts.map((answer, index) => ({ id: `${category}-${index + 1}`, answer }));

// A small dataset in the format `python -m pulmonology_ds_creation generate` writes.
function makeDataset() {
  const dir = mkdtempSync(path.join(tmpdir(), 'vip-data-'));
  writeJson(dir, 'patients.json', [
    {
      id: 'p-asthma', age: 53, gender: 'F',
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
      clinical_results: { chest_ct: { label: 'Chest CT', status: 'normal', value: 'No lesion.' } },
    },
    {
      id: 'p-asthma', diagnosis: { description: 'Asthma' },
      clinical_results: {
        spirometry: {
          label: 'Spirometry', status: 'abnormal', unit: 'L',
          value: { pre_bronchodilator: { fev1_l: 2, fvc_l: 3.2 }, post_bronchodilator: { fev1_l: 2.5, fvc_l: 3.3 } },
        },
        sweat_chloride: { label: 'Sweat chloride', status: 'normal', unit: 'mmol/L', value: 20 },
        chest_ct: { label: 'Chest CT', status: 'abnormal', value: 'A nodule  is present.' },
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
  assert.ok(asthma.patient.displayName.length > 0);
  assert.equal(asthma.opening.hard, 'I get out of breath more easily than I used to.');
  assert.match(asthma.opening.easy, new RegExp(`^Hi, I’m ${asthma.patient.displayName}\\. I get out of breath`));
  assert.deepEqual(asthma.answers.easy, ['Stairs are harder lately.', 'It started 3 months ago.', 'It fades on its own.', 'Cold air sets it off.']);
  assert.deepEqual(asthma.answers.hard, [...asthma.answers.easy, 'I blamed the weather.']);
  assert.equal(asthma.expectedDiagnosis, 'Asthma');
  assert.deepEqual(asthma.keyFindings, [
    'Spirometry: FEV₁ 2 → 2.5 L and FVC 3.2 → 3.3 L after bronchodilator (FEV₁/FVC 0.63 → 0.76)',
    'Chest CT: A nodule is present.',
  ]);
});

test('a patient with only normal results gets a clear key finding', () => {
  const bronchitis = loadDatasetCases(makeDataset()).find(item => item.caseId === 'p-bronchitis');
  assert.equal(bronchitis?.patient.sex, 'male');
  assert.deepEqual(bronchitis?.answers.hard, ['Talking makes it worse.']);
  assert.match(bronchitis?.keyFindings[0] ?? '', /^No abnormal results/);
});
