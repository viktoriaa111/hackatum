// Reads the generated Synthea dataset (`python -m pulmonology_ds_creation generate N` writes it to data/)
// and turns each patient into a case for the demo backend. Server only: assessment.json holds the answer key.

import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import type { LocalCase } from '../api/local-backend.ts';

type Answer = { id: string; answer: string };
type HardAnswer = { answer: string; history_answer_id: string; follow_up_question: string };
type HistoryFile = { cases: { id: string; age: number; gender: string; history: Record<string, Answer[]> }[] };
type Result = { label: string; status: string; unit?: string; value: unknown };
type AssessmentFile = { cases: { id: string; diagnosis: { description: string }; clinical_results: Record<string, Result> }[] };
type HardFile = { cases: { id: string; hard_answers: Record<string, HardAnswer[]> }[] };

// Synthea's placeholder names are "Sample Patient1" and so on, so the demo gives each patient a first name.
const FIRST_NAMES = {
  female: ['Anna', 'Maria', 'Laura', 'Sophie', 'Julia', 'Emma', 'Clara', 'Lena', 'Sarah', 'Nina', 'Eva', 'Hannah'],
  male: ['Thomas', 'Lukas', 'David', 'Felix', 'Jonas', 'Daniel', 'Peter', 'Martin', 'Paul', 'Simon', 'Erik', 'Jan'],
};

/** True when dir holds a generated dataset. */
export function hasDataset(dir: string): boolean {
  return ['patients.json', 'assessment.json'].every(file => existsSync(path.join(dir, file)));
}

function readJson<T>(file: string): T {
  return JSON.parse(readFileSync(file, 'utf8')) as T;
}

function pickName(id: string, sex: 'female' | 'male'): string {
  const names = FIRST_NAMES[sex];
  let hash = 0;
  for (const char of id) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  return names[hash % names.length];
}

const clean = (text: string) => text.replace(/\s+/g, ' ').trim();

function describeResult(key: string, result: Result): string {
  if (key === 'spirometry') {
    const value = result.value as Record<'pre_bronchodilator' | 'post_bronchodilator', { fev1_l: number; fvc_l: number }>;
    const pre = value.pre_bronchodilator;
    const post = value.post_bronchodilator;
    const ratio = (phase: { fev1_l: number; fvc_l: number }) => (phase.fev1_l / phase.fvc_l).toFixed(2);
    return `Spirometry: FEV₁ ${pre.fev1_l} → ${post.fev1_l} L and FVC ${pre.fvc_l} → ${post.fvc_l} L after bronchodilator (FEV₁/FVC ${ratio(pre)} → ${ratio(post)})`;
  }
  return `${result.label}: ${clean(String(result.value))}${result.unit ? ` ${result.unit}` : ''}`;
}

export function loadDatasetCases(dir: string): LocalCase[] {
  const patients = readJson<HistoryFile>(path.join(dir, 'patients.json')).cases;
  const assessments = new Map(readJson<AssessmentFile>(path.join(dir, 'assessment.json')).cases.map(row => [row.id, row]));
  const hardFile = path.join(dir, 'hard_context.json');
  const hard = new Map(existsSync(hardFile) ? readJson<HardFile>(hardFile).cases.map(row => [row.id, row]) : []);

  return patients.map(patient => {
    const assessment = assessments.get(patient.id);
    if (!assessment) throw new Error(`Patient ${patient.id} has no entry in assessment.json`);
    const opening = patient.history.complaint?.[0];
    if (!opening) throw new Error(`Patient ${patient.id} has no complaint answer`);
    const sex = patient.gender === 'F' ? 'female' : 'male';
    const displayName = pickName(patient.id, sex);

    // The first complaint answer is the opening line; every other truthful answer can be a reply.
    const easy = Object.values(patient.history).flat().filter(item => item !== opening).map(item => item.answer);
    const hardOnly = Object.values(hard.get(patient.id)?.hard_answers ?? {}).flat().map(item => item.answer);
    const abnormal = Object.entries(assessment.clinical_results).filter(([, result]) => result.status === 'abnormal');

    return {
      caseId: patient.id,
      patient: { displayName, age: patient.age, sex },
      opening: { easy: `Hi, I’m ${displayName}. ${opening.answer}`, hard: opening.answer },
      answers: { easy, hard: [...easy, ...hardOnly] },
      expectedDiagnosis: assessment.diagnosis.description,
      keyFindings: abnormal.length > 0
        ? abnormal.map(([key, result]) => describeResult(key, result))
        : ['No abnormal results: spirometry, vital signs, lung exam and chest CT were all normal.'],
    };
  });
}
