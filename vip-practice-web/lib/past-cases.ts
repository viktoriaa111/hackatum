// Past cases: every finished interview, kept in the browser so the student can revise it later.
// Demo profile only: there is no login, so the history lives in localStorage on this browser.

import type { AssessmentRequest, Difficulty, Feedback, PatientInfo } from './api/contract.ts';

export const PAST_CASES_KEY = 'vip.pastCases.v1';
/** Oldest cases are dropped beyond this, so localStorage never fills up. */
export const MAX_PAST_CASES = 50;

export type PastMessage = { speaker: 'patient' | 'student' | 'order' | 'result'; text: string; label?: string; test?: string };
export type PastResult = { test: string; label: string; text: string };

export type PastCase = {
  id: string;
  finishedAt: string;
  specialty: string;
  difficulty: Difficulty;
  /** Missing when the backend doesn't send it; then "Practice again" is hidden. */
  caseId?: string;
  patient: PatientInfo;
  questionCount: number;
  messages: PastMessage[];
  results: PastResult[];
  visitNote: Required<AssessmentRequest>;
  myNotes: string;
  feedback: Feedback;
};

type Storage = Pick<globalThis.Storage, 'getItem' | 'setItem' | 'removeItem'>;

function isPastCase(value: unknown): value is PastCase {
  const item = value as PastCase | null;
  return !!item && typeof item.id === 'string' && typeof item.finishedAt === 'string' && !!item.patient
    && Array.isArray(item.messages) && !!item.visitNote && !!item.feedback;
}

/** Newest first. A broken or missing entry gives an empty list instead of an error. */
export function loadPastCases(storage: Storage): PastCase[] {
  try {
    const data = JSON.parse(storage.getItem(PAST_CASES_KEY) ?? '[]');
    return Array.isArray(data) ? data.filter(isPastCase) : [];
  } catch {
    return [];
  }
}

function write(storage: Storage, cases: PastCase[]): PastCase[] {
  try {
    storage.setItem(PAST_CASES_KEY, JSON.stringify(cases));
  } catch {
    // Storage full or blocked (private mode): the case is still shown for this visit.
  }
  return cases;
}

/** Adds a finished case at the top and returns the new list. */
export function savePastCase(storage: Storage, item: PastCase): PastCase[] {
  return write(storage, [item, ...loadPastCases(storage).filter(other => other.id !== item.id)].slice(0, MAX_PAST_CASES));
}

export function deletePastCase(storage: Storage, id: string): PastCase[] {
  return write(storage, loadPastCases(storage).filter(item => item.id !== id));
}

export function clearPastCases(storage: Storage): PastCase[] {
  storage.removeItem(PAST_CASES_KEY);
  return [];
}

/** Totals for the summary line at the top of Past cases. */
export function pastCaseStats(cases: readonly PastCase[]) {
  return {
    total: cases.length,
    correct: cases.filter(item => item.feedback.diagnosisMatches === true).length,
    hard: cases.filter(item => item.difficulty === 'hard').length,
  };
}

/**
 * Splits the key findings into the ones the student saw (they requested that test) and the ones they missed.
 * Key findings read "Label: result". A finding without a test label (for example "No abnormal findings…") counts as seen.
 */
export function keyFindingCoverage(keyFindings: readonly string[], results: readonly PastResult[]) {
  const requested = new Set(results.map(result => result.label.trim().toLowerCase()));
  const labelled = (finding: string) => {
    const colon = finding.indexOf(':');
    return colon > 0 ? finding.slice(0, colon).trim().toLowerCase() : null;
  };
  return keyFindings.map(finding => {
    const label = labelled(finding);
    return { finding, seen: label === null || requested.has(label) };
  });
}
