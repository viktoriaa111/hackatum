// TEMPORARY FIXTURE: one hand-written sample case for tests and `npm run try:api`.
// The web app itself uses the Synthea dataset through the demo backend (lib/server/demo-backend.ts).

import { createLocalApi, type LocalCase } from './local-backend.ts';

export const sampleCase: LocalCase = {
  caseId: 'sample-asthma',
  patient: { displayName: 'Anna', age: 34, sex: 'female' },
  opening: {
    easy: 'Hi, I’m Anna. For a few months I’ve been getting wheezy and short of breath, and I keep coughing at night.',
    hard: 'Hi. My chest has been a bit funny lately.',
  },
  answers: {
    easy: [
      'The cough wakes me up about two nights a week, usually in the early morning.',
      'Cold air and running make it worse. It’s also bad when I visit my sister, who has a cat.',
      'It comes and goes. Between episodes I feel completely normal.',
      'It started about four months ago, after a bad cold.',
      'I’ve never smoked.',
      'I had eczema as a child, and my mum has hay fever.',
      'I don’t take any regular medication. I once tried a friend’s blue inhaler, and it helped quickly.',
      'No fever, no weight loss, and I don’t cough anything up.',
    ],
    hard: [
      'Sometimes at night, yeah.',
      'Running, I guess. And at my sister’s place.',
      'Other days I’m fine.',
      'A few months, maybe.',
      'No.',
      'Not really. I had some skin problems as a kid.',
      'Nothing regular.',
      'No, nothing like that.',
    ],
  },
  expectedDiagnosis: 'Asthma',
  keyFindings: ['Spirometry: FEV₁ rose by 15% (0.32 L) after bronchodilator'],
};

export function createFixtureApi(options?: Parameters<typeof createLocalApi>[1]) {
  return createLocalApi([sampleCase], options);
}
