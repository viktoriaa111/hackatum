// Runs one demo examination in the terminal with the same engine as the web app.
//   npm run try:api [-- hard]   MOCK random replies, no OpenAI calls (sample patient if data/ is empty)
//   npm run try:live [-- hard]  PAID: the AI patient answers scripted questions and writes feedback,
//                               at most 11 OpenAI calls. Needs OPENAI_API_KEY in .env.local and data/.

import path from 'node:path';
import { sampleCase } from '../lib/api/fixtures.ts';
import { createLocalApi } from '../lib/api/local-backend.ts';
import { DEFAULT_MODEL, usageLogFile } from '../lib/server/demo-backend.ts';
import { hasDataset, loadDatasetCases } from '../lib/server/dataset.ts';
import { createLlmResponder } from '../lib/server/llm-patient.ts';
import { createOpenAiChat, type UsageEntry } from '../lib/server/openai.ts';

const args = process.argv.slice(2);
const live = args.includes('--live');
const difficulty = args.includes('hard') ? 'hard' : 'easy';
const dataDir = process.env.VIP_DATA_DIR ?? path.resolve('..', 'data');
const usage: UsageEntry[] = [];

function createApi() {
  if (!live) {
    const fromDataset = hasDataset(dataDir);
    console.log(`MOCK: random replies from ${fromDataset ? 'a random Synthea patient in data/' : 'the built-in sample patient'}. No OpenAI calls.`);
    return createLocalApi(fromDataset ? loadDatasetCases(dataDir) : [sampleCase], { delayMs: 0 });
  }
  const apiKey = process.env.OPENAI_API_KEY?.trim();
  if (!apiKey) throw new Error('OPENAI_API_KEY is missing. Put it in vip-practice-web/.env.local.');
  if (!hasDataset(dataDir)) throw new Error('No dataset in data/. Run `python -m pulmonology_ds_creation generate 1` first.');
  const model = process.env.OPENAI_MODEL?.trim() || DEFAULT_MODEL;
  console.log(`LIVE: paid OpenAI calls with ${model}. Usage is logged to ${path.relative(process.cwd(), usageLogFile())}.`);
  const chat = createOpenAiChat({ apiKey, model, logFile: usageLogFile(), onUsage: entry => usage.push(entry) });
  return createLocalApi(loadDatasetCases(dataDir), { delayMs: 0, responder: createLlmResponder(chat), replySource: 'llm' });
}

const questions = live
  ? [
      'Hello, what brings you in today?',
      'When did this start?',
      'Tell me more.',
      'Do you smoke?',
      'How old are you?',
      'Do you think you have asthma?',
      'What is the capital of France?',
      'Do you take any medication?',
      'Can we check your vital signs and do a spirometry test?',
      'Do you smoke?', // deliberate repeat: should acknowledge the previous answer
    ]
  : ['What brings you in today?', 'When did it start?', 'What makes it worse?', 'Do you smoke?'];

const api = createApi();
const session = await api.createSession({ difficulty });
const { displayName: name, age, sex } = session.patient;
console.log(`${difficulty} session with ${name}, ${age}, ${sex}\n`);
console.log(`${name}: ${session.opening.text}`);

for (const question of questions) {
  const before = usage.length;
  const reply = await api.sendTurn(session.sessionId, { clientTurnId: crypto.randomUUID(), text: question });
  const call = usage[before];
  console.log(`\nYou: ${question}\n${name}: ${reply.patient.text}${live ? `   [${call ? `${call.latencyMs} ms` : 'no API call'}]` : ''}`);
  for (const result of reply.results) console.log(`  Test result · ${result.label}: ${result.text}`);
}

await api.endSession(session.sessionId);
const { feedback } = await api.submitAssessment(session.sessionId, {
  workingDiagnosis: 'Asthma',
  rationale: 'Example answer from the try-it script.',
  nextStep: 'Spirometry with bronchodilator reversibility testing.',
});
console.log(`\nExpected diagnosis: ${feedback.expectedDiagnosis}`);
console.log(`Key findings:\n${feedback.keyFindings.map(item => `  - ${item}`).join('\n')}`);
console.log(`Summary: ${feedback.summary}`);
if (feedback.strengths.length > 0) console.log(`Strengths:\n${feedback.strengths.map(item => `  + ${item}`).join('\n')}`);
if (feedback.improvements.length > 0) console.log(`Improvements:\n${feedback.improvements.map(item => `  - ${item}`).join('\n')}`);

if (live) {
  const sum = (pick: (entry: UsageEntry) => number | null) => usage.reduce((total, entry) => total + (pick(entry) ?? 0), 0);
  const missing = usage.filter(entry => entry.inputTokens === null || entry.outputTokens === null).length;
  console.log(`\nThis run: ${usage.length} paid calls, ${usage.filter(entry => !entry.ok).length} failed, ` +
    `${sum(entry => entry.inputTokens)} input tokens (${sum(entry => entry.cachedInputTokens)} cached), ${sum(entry => entry.outputTokens)} output tokens` +
    `${missing > 0 ? `; usage missing for ${missing} calls` : ''}. Run \`npm run usage\` for the estimated spend.`);
}
