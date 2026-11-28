// Reads the generated Synthea dataset (`python -m pulmonology_ds_creation generate N` writes it to data/)
// and turns each patient into a case for the demo backend. Server only: assessment.json holds the answer key.

import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import type { CaseTest, LocalCase } from '../api/local-backend.ts';

type Answer = { id: string; answer: string };
type HardAnswer = { answer: string; history_answer_id: string; follow_up_question: string };
type RespiratoryVaccine = 'influenza' | 'covid_19' | 'pneumococcal' | 'pertussis';
type RecordedImmunization = { system: 'CVX'; code: string; date: string; encounter_id: string };
type SyntheaContext = {
  encounter: { id: string; start: string; class?: string };
  respiratory_immunizations?: Partial<Record<RespiratoryVaccine, RecordedImmunization>>;
};
type Demographics = {
  birth_date: string | null;
  full_name: string | null;
  race: string | null;
  ethnicity: string | null;
  marital_status: string | null;
};
type ChartEntry = {
  topic: string;
  date: string;
  detail: string;
  result?: string;
  status?: string;
  resolved_on?: string;
  documented_visits?: number;
  prior_dates?: string[];
  reaction?: string;
  source: { table: string; encounter_id: string | null; code: string | null };
};
type HistoryFile = {
  cases: {
    id: string;
    age: number;
    gender: string;
    history: Record<string, Answer[]>;
    synthea_context?: SyntheaContext;
    demographics?: Demographics;
    chart_history?: ChartEntry[];
    past_symptoms?: { age: number; symptoms: string[] }[];
  }[];
};
type Result = { label: string; status: string; unit?: string; value?: unknown };
type AssessmentFile = { cases: { id: string; diagnosis: { description: string }; clinical_results?: Record<string, Result | null> }[] };
type HardFile = { cases: { id: string; hard_answers: Record<string, HardAnswer[]> }[] };

/** One truthful answer from patients.json, with its Hard-mode reply from hard_context.json. */
export type BankAnswer = {
  id: string;
  category: string;
  text: string;
  hardText: string | null;
  /** A question that would recover the truthful answer (from hard_context.json). */
  followUpQuestion: string | null;
};

export type DatasetCase = LocalCase & {
  openingId: string;
  bank: BankAnswer[];
  tests: CaseTest[];
  priorTests?: CaseTest[];
  syntheaContext?: SyntheaContext;
};

const diagnosisAliases = [
  /\basthma\w*\b/i,
  /\b(COPD|chronic obstructive (?:pulmonary|lung|airway) disease|emphysema)\b/i,
  /\bbronchitis\b/i,
  /\b(cystic fibrosis|mucoviscidosis)\b/i,
  /\b(cancer|carcinoma|malignan\w*|(?:pulmonary|lung) (?:tumou?r|neoplasm))\b/i,
  /\b(pulmonary embol\w*|lung blood clot)\b/i,
  /\b(COVID(?:-19)?|SARS-CoV-2)\b/i,
  /\b(sleep apn[oe]+a|OSA)\b/i,
  /\b(pneumonia)\b/i,
];

export function mentionsTargetDiagnosis(text: string, diagnosis: string): boolean {
  const label = diagnosis.trim().toLowerCase();
  return Boolean(label) && (text.toLowerCase().includes(label) ||
    diagnosisAliases.some(pattern => pattern.test(diagnosis) && pattern.test(text)));
}

function describeHistory(entry: ChartEntry) {
  const status = entry.status?.replace(/_/g, ' ');
  const resolved = entry.resolved_on && `resolved ${entry.resolved_on}`;
  const priorVisits = entry.documented_visits ? `recorded at ${entry.documented_visits} distinct prior visits` : null;
  const dates = entry.prior_dates?.length ? `documented dates ${entry.prior_dates.join(', ')}` : null;
  const reaction = entry.reaction ? `recorded reaction: ${entry.reaction}` : null;
  return [entry.date, entry.detail, status, resolved, priorVisits, dates, reaction].filter(Boolean).join(' | ');
}

// Older cohorts lack a usable full name.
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

// Synthea's CSV export turns each ", " in a text result into two spaces. Put the commas back.
const clean = (text: string) => text.replace(/ {2}/g, ', ').replace(/\s+/g, ' ').trim();

const NUMBER_TEXT: Record<string, (value: string) => string> = {
  temperature: value => `${value} °C`,
  heart_rate: value => `${value} beats per minute`,
  respiratory_rate: value => `${value} breaths per minute`,
  oxygen_saturation: value => `${value}%`,
};

function resultText(key: string, result: Result): string {
  if (key === 'spirometry') {
    type Phase = { fev1_l: number; fvc_l: number };
    const { pre_bronchodilator: pre, post_bronchodilator: post } = result.value as Record<'pre_bronchodilator' | 'post_bronchodilator', Phase>;
    const litres = (value: number) => value.toFixed(1);
    const ratio = (phase: Phase) => (phase.fev1_l / phase.fvc_l).toFixed(2);
    return `FEV₁ ${litres(pre.fev1_l)} L and FVC ${litres(pre.fvc_l)} L before bronchodilator (FEV₁/FVC ${ratio(pre)}); ` +
      `FEV₁ ${litres(post.fev1_l)} L and FVC ${litres(post.fvc_l)} L after (FEV₁/FVC ${ratio(post)}).`;
  }
  const value = clean(String(result.value));
  const format = NUMBER_TEXT[key];
  if (format) return format(value);
  return result.unit ? `${value} ${result.unit}` : value;
}

export function loadDatasetCases(dir: string): DatasetCase[] {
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
    const displayName = patient.demographics?.full_name?.trim() || pickName(patient.id, sex);

    const hardById = new Map(Object.values(hard.get(patient.id)?.hard_answers ?? {}).flat().map(item => [item.history_answer_id, item]));
    const bank: BankAnswer[] = Object.entries(patient.history).flatMap(([category, items]) => items.map(item => ({
      id: item.id,
      category,
      text: item.answer,
      hardText: hardById.get(item.id)?.answer ?? null,
      followUpQuestion: hardById.get(item.id)?.follow_up_question ?? null,
    })));
    const priorTests: CaseTest[] = [];
    for (const [index, entry] of (patient.chart_history ?? []).entries()) {
      const text = describeHistory(entry);
      if (mentionsTargetDiagnosis(text, assessment.diagnosis.description)) continue;

      const id = `chart-${index + 1}`;
      bank.push({
        id, category: entry.topic, text, hardText: null, followUpQuestion: null,
      });
      if (entry.result) {
        priorTests.push({ key: id, label: `${entry.detail} on ${entry.date}`, text: entry.result, abnormal: false });
      }
    }

    for (const [index, episode] of (patient.past_symptoms ?? []).entries()) {
      const text = `At age ${episode.age}: ${episode.symptoms.join(', ')}`;
      if (!mentionsTargetDiagnosis(text, assessment.diagnosis.description)) {
        bank.push({ id: `symptom-${index + 1}`, category: 'past_symptoms', text, hardText: null, followUpQuestion: null });
      }
    }
    const tests: CaseTest[] = [];
    for (const [key, result] of Object.entries(assessment.clinical_results ?? {})) {
      if (result?.value == null || result.status === 'not_indicated' ||
          (typeof result.value === 'string' && !result.value.trim())) continue;
      tests.push({ key, label: result.label, text: resultText(key, result), abnormal: result.status === 'abnormal' });
    }

    // The mock responder draws from the interview answer bank after the opening line.
    const easy = bank.filter(item => item.id !== opening.id && !/^(?:chart|symptom)-/.test(item.id)).map(item => item.text);
    const hardOnly = bank.flatMap(item => (item.hardText ? [item.hardText] : []));
    const abnormal = tests.filter(test => test.abnormal);

    // A previous exam result has its own requested-test key and never goes into the dialogue prompt.
    return {
      caseId: patient.id,
      patient: { displayName, age: patient.age, sex },
      opening: { easy: `Hi, I’m ${displayName}. ${opening.answer}`, hard: opening.answer },
      answers: { easy, hard: [...easy, ...hardOnly] },
      expectedDiagnosis: assessment.diagnosis.description,
      keyFindings: abnormal.length > 0
        ? abnormal.map(test => `${test.label}: ${test.text}`)
        : ['No abnormal findings in the current case’s recorded results.'],
      openingId: opening.id,
      bank,
      tests,
      priorTests,
      ...(patient.synthea_context ? { syntheaContext: patient.synthea_context } : {}),
    };
  });
}
