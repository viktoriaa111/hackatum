// Teacher-made cases from the case creator. A draft becomes the same DatasetCase the generated
// patients use, so the AI patient, the test results and the feedback work unchanged.
// Saved drafts live in custom-cases.json next to the generated dataset (ignored by Git).

import { existsSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { ApiError } from '../api/client.ts';
import { caseLimits, caseTests, factCategories, type CaseDraft, type CaseSummary } from '../api/contract.ts';
import type { CaseTest } from '../api/local-backend.ts';
import type { DatasetCase } from './dataset.ts';

export const CUSTOM_CASES_FILE = 'custom-cases.json';
type SavedCase = { id: string; createdAt: string; draft: CaseDraft };

const invalid = (message: string) => new ApiError('invalid_request', message, false, 400);
const categoryKeys = new Set<string>(factCategories.map(category => category.key));

function text(value: unknown, field: string, maxChars: number, required = true): string {
  if (value !== undefined && value !== null && typeof value !== 'string') throw invalid(`${field} must be text.`);
  const trimmed = (value ?? '').trim().replace(/\s+/g, ' ');
  if (required && !trimmed) throw invalid(`${field} is required.`);
  if (trimmed.length > maxChars) throw invalid(`${field} must be at most ${maxChars} characters.`);
  return trimmed;
}

/** Checks a draft from the browser and returns a clean copy, or throws invalid_request. */
export function validateDraft(body: unknown): CaseDraft {
  if (!body || typeof body !== 'object') throw invalid('Send the case as JSON.');
  const draft = body as Partial<CaseDraft>;
  const displayName = text(draft.displayName, 'The name', caseLimits.nameMaxChars);
  const diagnosis = text(draft.diagnosis, 'The diagnosis', caseLimits.diagnosisMaxChars);
  const age = Number(draft.age);
  if (!Number.isInteger(age) || age < 1 || age > 110) throw invalid('Age must be a whole number from 1 to 110.');
  if (draft.sex !== 'female' && draft.sex !== 'male') throw invalid('Choose female or male.');
  const complaint = draft.complaint ?? { easy: '', hard: '' };
  const easy = text(complaint.easy, 'The main complaint', caseLimits.textMaxChars);

  const rawFacts = Array.isArray(draft.facts) ? draft.facts : [];
  const facts = rawFacts
    .map((fact, index) => ({
      category: String(fact?.category ?? ''),
      text: text(fact?.text, `Fact ${index + 1}`, caseLimits.textMaxChars, false),
      hardText: text(fact?.hardText, `Fact ${index + 1} (Hard)`, caseLimits.textMaxChars, false),
    }))
    .filter(fact => fact.text);
  if (facts.length > caseLimits.maxFacts) throw invalid(`A case can have at most ${caseLimits.maxFacts} facts.`);
  const unknownCategory = facts.find(fact => !categoryKeys.has(fact.category));
  if (unknownCategory) throw invalid(`Unknown fact topic: ${unknownCategory.category || '(none)'}.`);

  const tests: CaseDraft['tests'] = {};
  for (const { key, label } of caseTests) {
    const test = (draft.tests ?? {})[key];
    const result = text(test?.text, label, caseLimits.testMaxChars, false);
    if (result) tests[key] = { text: result, abnormal: test?.abnormal === true };
  }

  return {
    displayName,
    age,
    sex: draft.sex,
    diagnosis,
    complaint: { easy, hard: text(complaint.hard, 'The Hard-mode complaint', caseLimits.textMaxChars, false) },
    facts,
    tests,
  };
}

/** Builds the interview case. Fact IDs avoid the chart-/symptom- prefixes, so every fact is offered to the model. */
export function draftToCase(id: string, draft: CaseDraft): DatasetCase {
  const counters = new Map<string, number>();
  const factItems = draft.facts.map(fact => {
    const n = (counters.get(fact.category) ?? 0) + 1;
    counters.set(fact.category, n);
    return { id: `${fact.category}-${n}`, category: fact.category, text: fact.text, hardText: fact.hardText || null, followUpQuestion: null };
  });
  const opening = { id: 'complaint-1', category: 'complaint', text: draft.complaint.easy, hardText: draft.complaint.hard || null, followUpQuestion: null };
  const tests: CaseTest[] = caseTests.flatMap(({ key, label }) => {
    const test = draft.tests[key];
    return test ? [{ key, label, text: test.text, abnormal: test.abnormal }] : [];
  });
  const abnormal = tests.filter(test => test.abnormal);
  const easyAnswers = factItems.map(item => item.text);
  return {
    caseId: id,
    patient: { displayName: draft.displayName, age: draft.age, sex: draft.sex },
    opening: { easy: `Hi, I’m ${draft.displayName}. ${draft.complaint.easy}`, hard: draft.complaint.hard || draft.complaint.easy },
    answers: { easy: easyAnswers, hard: [...easyAnswers, ...factItems.flatMap(item => (item.hardText ? [item.hardText] : []))] },
    expectedDiagnosis: draft.diagnosis,
    keyFindings: abnormal.length > 0
      ? abnormal.map(test => `${test.label}: ${test.text}`)
      : ['No abnormal findings in the current case’s recorded results.'],
    openingId: opening.id,
    bank: [opening, ...factItems],
    tests,
    priorTests: [],
  };
}

/** A starting point for a new case. Earlier chart records stay out: the creator has no dated history yet. */
export function caseToDraft(caseData: DatasetCase): CaseDraft {
  const opening = caseData.bank.find(item => item.id === caseData.openingId);
  const tests: CaseDraft['tests'] = {};
  for (const test of caseData.tests) tests[test.key] = { text: test.text, abnormal: test.abnormal };
  return {
    displayName: caseData.patient.displayName,
    age: caseData.patient.age,
    sex: caseData.patient.sex,
    diagnosis: caseData.expectedDiagnosis,
    complaint: { easy: opening?.text ?? '', hard: opening?.hardText ?? '' },
    facts: caseData.bank
      .filter(item => item.id !== caseData.openingId && categoryKeys.has(item.category))
      .map(item => ({ category: item.category, text: item.text, hardText: item.hardText ?? '' })),
    tests,
  };
}

export function summarize(caseData: DatasetCase, custom: boolean): CaseSummary {
  return { caseId: caseData.caseId, ...caseData.patient, diagnosis: caseData.expectedDiagnosis, custom };
}

/** Saved cases, oldest first. A missing file means none yet; a broken file is reported, not overwritten. */
export function loadCustomCases(dir: string): DatasetCase[] {
  return readSaved(dir).map(saved => draftToCase(saved.id, validateDraft(saved.draft)));
}

function readSaved(dir: string): SavedCase[] {
  const file = path.join(dir, CUSTOM_CASES_FILE);
  if (!existsSync(file)) return [];
  const data = JSON.parse(readFileSync(file, 'utf8')) as { cases?: SavedCase[] };
  return Array.isArray(data.cases) ? data.cases : [];
}

/** Writes custom-cases.json through a temporary file, so a crash can't truncate it. */
function writeSaved(dir: string, saved: SavedCase[]) {
  const file = path.join(dir, CUSTOM_CASES_FILE);
  writeFileSync(`${file}.tmp`, `${JSON.stringify({ cases: saved }, null, 2)}\n`);
  renameSync(`${file}.tmp`, file);
}

const notFound = () => new ApiError('invalid_request', 'No teacher case exists with this ID.', false, 404);

/** Appends a case to custom-cases.json. */
export function saveCustomCase(dir: string, draft: CaseDraft, id = `custom-${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`): DatasetCase {
  writeSaved(dir, [...readSaved(dir), { id, createdAt: new Date().toISOString(), draft }]);
  return draftToCase(id, draft);
}

/** Replaces a saved case's draft, keeping its ID and place in the list. */
export function updateCustomCase(dir: string, id: string, draft: CaseDraft): DatasetCase {
  const saved = readSaved(dir);
  const index = saved.findIndex(item => item.id === id);
  if (index < 0) throw notFound();
  saved[index] = { ...saved[index], draft };
  writeSaved(dir, saved);
  return draftToCase(id, draft);
}

/** Removes a saved case from custom-cases.json. */
export function deleteCustomCase(dir: string, id: string): void {
  const saved = readSaved(dir);
  if (!saved.some(item => item.id === id)) throw notFound();
  writeSaved(dir, saved.filter(item => item.id !== id));
}
