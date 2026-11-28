// Runs one demo examination in the terminal with the same random-answer engine as the web app.
// It uses the generated Synthea dataset in ../data, or the built-in sample patient if there is none.
// Usage: npm run try:api            (easy patient)
//        npm run try:api -- hard    (hard patient)

import path from 'node:path';
import { sampleCase } from '../lib/api/fixtures.ts';
import { createLocalApi } from '../lib/api/local-backend.ts';
import { hasDataset, loadDatasetCases } from '../lib/server/dataset.ts';

const difficulty = process.argv[2] === 'hard' ? 'hard' : 'easy';
const dataDir = path.resolve('..', 'data');
const fromDataset = hasDataset(dataDir);
const api = createLocalApi(fromDataset ? loadDatasetCases(dataDir) : [sampleCase], { delayMs: 0 });
console.log(`DEMO DATA: ${fromDataset ? 'random Synthea patient from data/' : 'built-in sample patient (no generated dataset found)'}`);

const session = await api.createSession({ difficulty });
const { displayName: name, age, sex } = session.patient;
console.log(`${difficulty} session with ${name}, ${age}, ${sex}\n`);
console.log(`${name}: ${session.opening.text}`);

for (const question of ['What brings you in today?', 'When did it start?', 'What makes it worse?', 'Do you smoke?']) {
  const reply = await api.sendTurn(session.sessionId, { clientTurnId: crypto.randomUUID(), text: question });
  console.log(`You: ${question}\n${name}: ${reply.patient.text}`);
}

await api.endSession(session.sessionId);
const { feedback } = await api.submitAssessment(session.sessionId, {
  workingDiagnosis: 'Asthma',
  rationale: 'Example answer from the try-it script.',
  nextStep: 'Spirometry with bronchodilator reversibility testing.',
});
console.log(`\nExpected diagnosis: ${feedback.expectedDiagnosis}`);
console.log(`Key findings:\n${feedback.keyFindings.map(item => `  - ${item}`).join('\n')}`);
