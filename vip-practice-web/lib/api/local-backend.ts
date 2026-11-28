// An in-memory interview backend that follows docs/api-contract.md.
// DEMO ONLY: each reply is a random answer from the patient's own answer list, whatever the question.
// It is not the LLM patient. The real backend replaces this.
// Used by the demo backend (Synthea dataset, server side) and the built-in sample case (tests, try script).

import { ApiError, type InterviewApi } from './client.ts';
import {
  limits,
  type ApiErrorCode,
  type AssessmentRequest,
  type AssessmentResponse,
  type CreateSessionResponse,
  type Difficulty,
  type EndSessionResponse,
  type PatientInfo,
  type SessionStatus,
  type TurnRequest,
  type TurnResponse,
} from './contract.ts';

export type LocalCase = {
  caseId: string;
  patient: PatientInfo;
  opening: Record<Difficulty, string>;
  /** Everything this patient may say in each mode. A reply is drawn at random from this list. */
  answers: Record<Difficulty, string[]>;
  expectedDiagnosis: string;
  keyFindings: string[];
};

type Options = {
  /** Simulated thinking time before each reply. */
  delayMs?: number;
  /** Replaceable for tests. Returns a number from 0 (inclusive) to 1 (exclusive). */
  random?: () => number;
};

/** Hands out items in random order, without repeats until every item has been used. */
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

const errorDefaults: Record<ApiErrorCode, { message: string; retryable: boolean; status: number }> = {
  invalid_request: { message: 'A field is missing, empty or too long.', retryable: false, status: 400 },
  session_not_found: { message: 'No session exists with this ID.', retryable: false, status: 404 },
  session_ended: { message: 'This interview has already ended.', retryable: false, status: 409 },
  turn_in_progress: { message: 'The patient is still answering your last question.', retryable: true, status: 409 },
  session_not_ended: { message: 'End the interview before you submit your assessment.', retryable: false, status: 409 },
  assessment_already_submitted: { message: 'You have already submitted an assessment for this interview.', retryable: false, status: 409 },
  service_unavailable: { message: 'The patient service is unavailable. Try again in a moment.', retryable: true, status: 503 },
  internal_error: { message: 'Something went wrong on the server. Try again.', retryable: true, status: 500 },
};

function fail(code: ApiErrorCode, message = errorDefaults[code].message): Promise<never> {
  const { retryable, status } = errorDefaults[code];
  return Promise.reject(new ApiError(code, message, retryable, status));
}

function invalidText(value: unknown, maxChars: number): boolean {
  return typeof value !== 'string' || value.trim().length === 0 || value.trim().length > maxChars;
}

type LocalSession = {
  id: string;
  caseData: LocalCase;
  difficulty: Difficulty;
  status: SessionStatus;
  nextAnswer: () => string;
  turns: Map<string, Promise<TurnResponse>>;
  turnInProgress: boolean;
  turnCount: number;
  ended?: EndSessionResponse;
};

export function createLocalApi(cases: readonly LocalCase[], { delayMs = 500, random = Math.random }: Options = {}): InterviewApi {
  if (cases.length === 0) throw new Error('createLocalApi needs at least one case');
  const nextCase = shuffleBag(cases, random);
  const sessions = new Map<string, LocalSession>();
  let nextId = 1;
  const newId = (prefix: string) => `demo_${prefix}_${nextId++}`;
  const wait = () => new Promise(resolve => setTimeout(resolve, delayMs));

  return {
    async createSession(request) {
      const difficulty = request?.difficulty;
      if (difficulty !== 'easy' && difficulty !== 'hard') return fail('invalid_request', 'Choose easy or hard.');
      const caseData = nextCase();
      const answers = caseData.answers[difficulty];
      const session: LocalSession = {
        id: newId('ses'),
        caseData,
        difficulty,
        status: 'active',
        nextAnswer: answers.length > 0 ? shuffleBag(answers, random) : () => 'I’m not sure.',
        turns: new Map(),
        turnInProgress: false,
        turnCount: 0,
      };
      sessions.set(session.id, session);
      await wait();
      const response: CreateSessionResponse = {
        sessionId: session.id,
        status: 'active',
        difficulty,
        patient: { ...caseData.patient },
        opening: { text: caseData.opening[difficulty], audioUrl: null },
        createdAt: new Date().toISOString(),
      };
      return response;
    },

    sendTurn(sessionId: string, request: TurnRequest) {
      const session = sessions.get(sessionId);
      if (!session) return fail('session_not_found');
      // A repeated clientTurnId gets the original reply instead of a second one.
      const previous = session.turns.get(request?.clientTurnId);
      if (previous) return previous;
      if (session.status !== 'active') return fail('session_ended');
      if (session.turnInProgress) return fail('turn_in_progress');
      if (invalidText(request?.clientTurnId, 200)) return fail('invalid_request', 'clientTurnId is missing.');
      if (invalidText(request.text, limits.turnTextMaxChars)) {
        return fail('invalid_request', `Questions must be 1–${limits.turnTextMaxChars} characters long.`);
      }

      session.turnInProgress = true;
      const reply = (async (): Promise<TurnResponse> => {
        await wait();
        session.turnCount += 1;
        return { turnId: newId('turn'), clientTurnId: request.clientTurnId, patient: { text: session.nextAnswer(), audioUrl: null } };
      })().finally(() => {
        session.turnInProgress = false;
      });
      session.turns.set(request.clientTurnId, reply);
      return reply;
    },

    async endSession(sessionId) {
      const session = sessions.get(sessionId);
      if (!session) return fail('session_not_found');
      if (session.ended) return session.ended;
      if (session.turnInProgress) return fail('turn_in_progress');
      session.status = 'ended';
      session.ended = { sessionId, status: 'ended', turnCount: session.turnCount, endedAt: new Date().toISOString() };
      return session.ended;
    },

    async submitAssessment(sessionId: string, request: AssessmentRequest) {
      const session = sessions.get(sessionId);
      if (!session) return fail('session_not_found');
      if (session.status === 'active') return fail('session_not_ended');
      if (session.status === 'assessed') return fail('assessment_already_submitted');
      if (
        invalidText(request?.workingDiagnosis, limits.workingDiagnosisMaxChars) ||
        invalidText(request.rationale, limits.rationaleMaxChars) ||
        invalidText(request.nextStep, limits.nextStepMaxChars)
      ) {
        return fail('invalid_request', 'Fill in the working diagnosis, rationale and next step.');
      }
      session.status = 'assessed';
      await wait();
      const response: AssessmentResponse = {
        assessmentId: newId('asm'),
        sessionId,
        status: 'assessed',
        submittedAt: new Date().toISOString(),
        feedback: {
          expectedDiagnosis: session.caseData.expectedDiagnosis,
          keyFindings: [...session.caseData.keyFindings],
          summary:
            'Demo feedback: the patient’s answers were picked at random, so your interview was not graded. ' +
            'Compare your working diagnosis with the expected diagnosis and key findings.',
          strengths: [],
          improvements: [],
        },
      };
      return response;
    },
  };
}
