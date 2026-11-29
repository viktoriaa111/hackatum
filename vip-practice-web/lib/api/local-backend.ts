// An in-memory interview backend that follows docs/api-contract.md.
// It enforces the session rules (one question at a time, no duplicate replies, a question limit,
// assessment only after the end) and asks a responder for each reply and for the feedback:
// - randomResponder (below): a random answer from the patient's list, whatever the question
//   (MOCK, used when no OpenAI key is configured, and by tests and the try-it script)
// - createLlmResponder (lib/server/llm-patient.ts): the AI patient and AI feedback

import { ApiError, type InterviewApi } from './client.ts';
import {
  diagnosisCertainties,
  limits,
  type ApiErrorCode,
  type AssessmentRequest,
  type AssessmentResponse,
  type CreateSessionResponse,
  type Difficulty,
  type EndSessionResponse,
  type Feedback,
  type PatientInfo,
  type SessionStatus,
  type TestResult,
  type TurnRequest,
  type TurnResponse,
} from './contract.ts';

/** A recorded investigation, formatted for display. */
export type CaseTest = { key: string; label: string; text: string; abnormal: boolean };

export function toTestResult({ key, label, text }: CaseTest): TestResult {
  return { test: key, label, text };
}

export type LocalCase = {
  caseId: string;
  patient: PatientInfo;
  opening: Record<Difficulty, string>;
  /** Everything this patient may say in each mode. The random responder draws from this list. */
  answers: Record<Difficulty, string[]>;
  expectedDiagnosis: string;
  keyFindings: string[];
  /** Results for tests that can be ordered in this interview. */
  tests?: readonly CaseTest[];
};

/** One finished question and reply, kept for later replies and for the feedback. */
export type TranscriptEntry = {
  question: string;
  reply: string;
  /** How the question was understood, such as 'answer', 'vague', 'tests' or 'unknown'. */
  intent: string;
  /** Answer-bank IDs the question was about. */
  answerIds: string[];
  /** Test keys whose results were shown. */
  tests: string[];
};

export type Reply = Omit<TranscriptEntry, 'question' | 'reply'> & { text: string; results: TestResult[] };

/** Produces the replies and the feedback for one session. */
export type SessionResponder = {
  reply(question: string, history: readonly TranscriptEntry[]): Promise<Reply>;
  feedback(assessment: AssessmentRequest, history: readonly TranscriptEntry[], testsReviewed: readonly TestResult[]): Promise<Feedback>;
};
export type ResponderFactory<C extends LocalCase> = (caseData: C, difficulty: Difficulty) => SessionResponder;

type Options<C extends LocalCase> = {
  /** Simulated thinking time before each reply. */
  delayMs?: number;
  /** Replaceable for tests. Returns a number from 0 (inclusive) to 1 (exclusive). */
  random?: () => number;
  responder?: ResponderFactory<C>;
  replySource?: 'llm' | 'random';
  /** Keeps IDs from a separate interview pool distinct when both use the same routes and history. */
  idPrefix?: string;
};

/** Hands out items in random order, without repeats until every item has been used. */
/**
 * The ID a student gets back for a patient. Case IDs can name the diagnosis ("sample-asthma"), so the student
 * only sees this hash (two 32-bit FNV-1a rounds). It is stable across restarts, so Past cases can replay the same patient.
 */
export function replayId(caseId: string): string {
  const fnv = (seed: number) => {
    let hash = seed;
    for (let i = 0; i < caseId.length; i++) hash = Math.imul(hash ^ caseId.charCodeAt(i), 0x01000193);
    return (hash >>> 0).toString(36);
  };
  return `p-${fnv(0x811c9dc5)}${fnv(0x2166136b)}`;
}

export function shuffleBag<T>(items: readonly T[], random: () => number = Math.random): () => T {
  if (items.length === 0) throw new Error('shuffleBag needs at least one item');
  let bag: T[] = [];
  let last: T | undefined;
  return () => {
    if (bag.length === 0) {
      bag = [...items];
      for (let i = bag.length - 1; i > 0; i--) {
        const j = Math.floor(random() * (i + 1));
        [bag[i], bag[j]] = [bag[j], bag[i]];
      }
      // The next item comes from the end. Don't let a refill start with the item just used.
      if (bag.length > 1 && bag[bag.length - 1] === last) [bag[0], bag[bag.length - 1]] = [bag[bag.length - 1], bag[0]];
    }
    last = bag.pop() as T;
    return last;
  };
}

/** MOCK replies: a random answer from the patient's list, whatever the question. No grading. */
export function randomResponder(random: () => number = Math.random): ResponderFactory<LocalCase> {
  return (caseData, difficulty) => {
    const answers = caseData.answers[difficulty];
    const nextAnswer = answers.length > 0 ? shuffleBag(answers, random) : () => 'I’m not sure.';
    return {
      async reply() {
        return { text: nextAnswer(), intent: 'random', answerIds: [], tests: [], results: [] };
      },
      async feedback() {
        return {
          expectedDiagnosis: caseData.expectedDiagnosis,
          keyFindings: [...caseData.keyFindings],
          summary:
            'Demo feedback: the patient’s answers were picked at random, so your interview was not graded. ' +
            'Compare your working diagnosis with the expected diagnosis and key findings.',
          strengths: [],
          improvements: [],
        };
      },
    };
  };
}

const errorDefaults: Record<ApiErrorCode, { message: string; retryable: boolean; status: number }> = {
  invalid_request: { message: 'A field is missing, empty or too long.', retryable: false, status: 400 },
  session_not_found: { message: 'No session exists with this ID.', retryable: false, status: 404 },
  session_ended: { message: 'This interview has already ended.', retryable: false, status: 409 },
  turn_in_progress: { message: 'The patient is still answering your last question.', retryable: true, status: 409 },
  turn_limit_reached: {
    message: `This interview has reached its limit of ${limits.maxTurnsPerSession} questions. End the examination to continue.`,
    retryable: false,
    status: 409,
  },
  session_not_ended: { message: 'End the interview before you submit your assessment.', retryable: false, status: 409 },
  assessment_already_submitted: { message: 'You have already submitted an assessment for this interview.', retryable: false, status: 409 },
  service_unavailable: { message: 'The patient service is unavailable. Try again in a moment.', retryable: true, status: 503 },
  internal_error: { message: 'Something went wrong on the server. Try again.', retryable: true, status: 500 },
};

function fail(code: ApiErrorCode, message = errorDefaults[code].message): Promise<never> {
  const { retryable, status } = errorDefaults[code];
  return Promise.reject(new ApiError(code, message, retryable, status));
}

/** Responder failures become a retryable service_unavailable error. */
function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error;
  console.error('Interview responder failed:', error);
  const { message, retryable, status } = errorDefaults.service_unavailable;
  return new ApiError('service_unavailable', message, retryable, status);
}

function validText(value: unknown, maxChars: number): value is string {
  if (typeof value !== 'string') return false;
  const length = value.trim().length;
  return length > 0 && length <= maxChars;
}

/** An optional note section may be missing or empty, but not too long or not text. */
function invalidOptionalText(value: unknown, maxChars: number): boolean {
  return value !== undefined && (typeof value !== 'string' || value.trim().length > maxChars);
}

type LocalSession = {
  id: string;
  difficulty: Difficulty;
  status: SessionStatus;
  responder: SessionResponder;
  history: TranscriptEntry[];
  orderableTests: ReadonlyMap<string, TestResult>;
  reviewedTests: Map<string, TestResult>;
  turns: Map<string, Promise<TurnResponse>>;
  turnInProgress: boolean;
  ended?: EndSessionResponse;
  grading?: Promise<AssessmentResponse>;
};

/** `cases` may grow later (the case creator adds to it): new cases join the random choice on the next round. */
export function createLocalApi<C extends LocalCase>(
  cases: readonly C[],
  { delayMs = 500, random = Math.random, responder = randomResponder(random), replySource = 'random', idPrefix = 'demo' }: Options<C> = {},
): InterviewApi {
  if (cases.length === 0) throw new Error('createLocalApi needs at least one case');
  const draw = shuffleBag(cases, random);
  // The list can shrink (a teacher deletes a case): skip anything no longer in it, and use the latest version of an edited case.
  const nextCase = () => {
    for (let tries = 0; cases.length > 0 && tries <= cases.length * 2; tries++) {
      const picked = draw();
      const current = picked && cases.find(item => item.caseId === picked.caseId);
      if (current) return current;
    }
    return cases[0] as C | undefined;
  };
  const sessions = new Map<string, LocalSession>();
  let nextId = 1;
  const newId = (kind: string) => `${idPrefix}_${kind}_${nextId++}`;
  const wait = () => new Promise(resolve => setTimeout(resolve, delayMs));

  return {
    async createSession(request) {
      const difficulty = request?.difficulty;
      if (difficulty !== 'easy' && difficulty !== 'hard') return fail('invalid_request', 'Choose easy or hard.');
      const caseId = request.caseId;
      if (caseId !== undefined && typeof caseId !== 'string') return fail('invalid_request', 'caseId must be text.');
      const caseData = caseId ? cases.find(item => item.caseId === caseId || replayId(item.caseId) === caseId) : nextCase();
      if (!caseData) return fail('invalid_request', 'No case exists with this ID.');
      const orderableTests = new Map((caseData.tests ?? []).map(test => [test.key, toTestResult(test)]));
      const session: LocalSession = {
        id: newId('ses'),
        difficulty,
        status: 'active',
        responder: responder(caseData, difficulty),
        history: [],
        orderableTests,
        reviewedTests: new Map(),
        turns: new Map(),
        turnInProgress: false,
      };
      sessions.set(session.id, session);
      await wait();
      const response: CreateSessionResponse = {
        sessionId: session.id,
        replayId: replayId(caseData.caseId),
        status: 'active',
        difficulty,
        patient: { ...caseData.patient },
        opening: { text: caseData.opening[difficulty], audioUrl: null },
        createdAt: new Date().toISOString(),
        availableTests: [...orderableTests.values()].map(({ test, label }) => ({ test, label })),
        replySource,
      };
      return response;
    },

    sendTurn(sessionId: string, request: TurnRequest) {
      const session = sessions.get(sessionId);
      if (!session) return fail('session_not_found');
      // A repeated clientTurnId gets the original reply instead of a second one.
      const clientTurnId = request?.clientTurnId;
      const previous = session.turns.get(clientTurnId);
      if (previous) return previous;
      if (session.status !== 'active') return fail('session_ended');
      if (session.turnInProgress) return fail('turn_in_progress');
      if (session.history.length >= limits.maxTurnsPerSession) return fail('turn_limit_reached');
      if (!validText(clientTurnId, 200)) return fail('invalid_request', 'clientTurnId is missing.');

      let question: string;
      let orderedTest: TestResult | undefined;
      if (Object.hasOwn(request, 'testKey')) {
        if (Object.hasOwn(request, 'text')) return fail('invalid_request', 'Send a question or a test order.');
        orderedTest = typeof request.testKey === 'string' ? session.orderableTests.get(request.testKey) : undefined;
        if (!orderedTest) return fail('invalid_request', 'Choose a test available for this interview.');
        question = `Order ${orderedTest.label}`;
      } else {
        if (!validText(request.text, limits.turnTextMaxChars)) {
          return fail('invalid_request', `Questions must be 1–${limits.turnTextMaxChars} characters long.`);
        }
        question = request.text.trim();
      }

      session.turnInProgress = true;
      const reply = (async (): Promise<TurnResponse> => {
        await wait();
        const answer: Reply = orderedTest
          ? { text: '', intent: 'tests', answerIds: [], tests: [orderedTest.test], results: [{ ...orderedTest }] }
          : await session.responder.reply(question, session.history).catch(error => {
            throw toApiError(error);
          });
        const { text, intent, answerIds, tests, results } = answer;
        session.history.push({ question, reply: text, intent, answerIds, tests });
        for (const result of results) {
          if (tests.includes(result.test) && !session.reviewedTests.has(result.test)) {
            session.reviewedTests.set(result.test, { ...result });
          }
        }
        return { turnId: newId('turn'), clientTurnId, patient: { text, audioUrl: null }, results };
      })().finally(() => {
        session.turnInProgress = false;
      });
      session.turns.set(clientTurnId, reply);
      // A failed turn is forgotten, so the same clientTurnId can be retried.
      reply.catch(() => session.turns.delete(clientTurnId));
      return reply;
    },

    async endSession(sessionId) {
      const session = sessions.get(sessionId);
      if (!session) return fail('session_not_found');
      if (session.ended) return session.ended;
      if (session.turnInProgress) return fail('turn_in_progress');
      session.status = 'ended';
      session.ended = { sessionId, status: 'ended', turnCount: session.history.length, endedAt: new Date().toISOString() };
      return session.ended;
    },

    submitAssessment(sessionId: string, request: AssessmentRequest) {
      const session = sessions.get(sessionId);
      if (!session) return fail('session_not_found');
      // A second click while the feedback is being written gets the same result.
      if (session.grading) return session.grading;
      if (session.status === 'active') return fail('session_not_ended');
      if (session.status === 'assessed') return fail('assessment_already_submitted');
      if (
        !validText(request?.workingDiagnosis, limits.workingDiagnosisMaxChars) ||
        !validText(request.rationale, limits.rationaleMaxChars) ||
        !validText(request.nextStep, limits.nextStepMaxChars)
      ) {
        return fail('invalid_request', 'Fill in the working diagnosis, rationale and next step.');
      }
      if (
        invalidOptionalText(request.history, limits.historyMaxChars) ||
        invalidOptionalText(request.differentials, limits.differentialsMaxChars) ||
        (request.diagnosisCertainty !== undefined && !diagnosisCertainties.includes(request.diagnosisCertainty))
      ) {
        return fail('invalid_request', 'Check the history, differential diagnoses and diagnosis certainty.');
      }
      const assessment: AssessmentRequest = {
        workingDiagnosis: request.workingDiagnosis.trim(),
        rationale: request.rationale.trim(),
        nextStep: request.nextStep.trim(),
      };
      // Empty optional sections are left out, so the feedback only sees what the student wrote.
      if (request.history?.trim()) assessment.history = request.history.trim();
      if (request.diagnosisCertainty) assessment.diagnosisCertainty = request.diagnosisCertainty;
      if (request.differentials?.trim()) assessment.differentials = request.differentials.trim();
      // If the feedback fails, the session stays ended, so the student can submit again without losing anything.
      const grading = (async (): Promise<AssessmentResponse> => {
        await wait();
        const testsReviewed = [...session.reviewedTests.values()];
        const feedback = await session.responder.feedback(assessment, session.history, testsReviewed).catch(error => {
          throw toApiError(error);
        });
        session.status = 'assessed';
        return {
          assessmentId: newId('asm'), sessionId, status: 'assessed', submittedAt: new Date().toISOString(),
          feedback: { ...feedback, testsReviewed },
        };
      })().finally(() => {
        session.grading = undefined;
      });
      session.grading = grading;
      return grading;
    },
  };
}
