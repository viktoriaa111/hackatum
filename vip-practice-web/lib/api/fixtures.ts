// Anna is a hand-written synthetic patient for the fixed Demo, tests, and `npm run try:api`.

import type { DatasetCase } from '../server/dataset.ts';
import { createLocalApi } from './local-backend.ts';

const complaint = 'For a few months I’ve been getting wheezy and short of breath, and I keep coughing at night.';
const hardComplaint = 'Hi. This has been going on for a few months. I get wheezy and out of breath, and I cough at night.';
const facts: DatasetCase['bank'] = [
  ['impacts-1', 'impacts', 'The cough wakes me up about two nights a week, usually in the early morning.', 'Sometimes at night, yeah.', 'How often does the cough wake you up at night?'],
  ['triggers-1', 'triggers', 'Cold air and running make it worse. It’s also bad when I visit my sister, who has a cat.', 'Running, I guess. And at my sister’s place.', 'When does it get worse?'],
  ['courses-2', 'courses', 'It comes and goes. Between episodes I feel completely normal.', 'Other days I’m fine.', 'How do you feel between episodes?'],
  ['courses-1', 'courses', 'It started about four months ago, after a bad cold.', 'A few months, maybe.', 'When did it start?'],
  ['exposures-1', 'exposures', 'I’ve never smoked.', 'No.', 'Have you ever smoked?'],
  ['family_history-1', 'family_history', 'I had eczema as a child, and my mum has hay fever.', 'Not really. I had some skin problems as a kid.', 'Did you have eczema as a child, or does anyone in your family have hay fever?'],
  ['medication-1', 'medication', 'I don’t take any regular medication. I once tried a friend’s blue inhaler, and it helped quickly.', 'Nothing regular.', 'Do you take any medication, and has anything helped your breathing?'],
  ['associated-1', 'associated', 'No fever, no weight loss, and I don’t cough anything up.', 'No, nothing like that.', 'Have you had a fever, lost weight, or coughed up phlegm?'],
].map(([id, category, text, hardText, followUpQuestion]) => ({ id, category, text, hardText, followUpQuestion }));
const spirometry = {
  key: 'spirometry',
  label: 'Spirometry',
  text: 'FEV₁ rose by 15% (0.32 L) after bronchodilator',
  abnormal: true,
};

export const sampleCase: DatasetCase = {
  caseId: 'sample-asthma',
  patient: { displayName: 'Anna', age: 34, sex: 'female' },
  opening: {
    easy: `Hi, I’m Anna. ${complaint}`,
    hard: hardComplaint,
  },
  answers: {
    easy: facts.map(fact => fact.text),
    hard: facts.map(fact => fact.hardText ?? fact.text),
  },
  expectedDiagnosis: 'Asthma',
  keyFindings: [`${spirometry.label}: ${spirometry.text}`],
  openingId: 'complaint-1',
  bank: [
    { id: 'complaint-1', category: 'complaint', text: complaint, hardText: hardComplaint, followUpQuestion: 'What brought you in today?' },
    ...facts,
  ],
  tests: [spirometry],
};

export function createFixtureApi(options?: Parameters<typeof createLocalApi>[1]) {
  return createLocalApi([sampleCase], options);
}
