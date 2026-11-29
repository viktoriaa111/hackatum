// Request and response types for the interview API.
// Mirrors docs/api-contract.md (draft v0.5). Change both files together.
// The student types; the backend's text-to-speech reads each patient reply aloud,
// and the chat reveals the reply's words in step with the audio (timing estimated in the browser).

export type Difficulty = 'easy' | 'hard';
export type SessionStatus = 'active' | 'ended' | 'assessed';

// Shown in the interview header. Never includes the diagnosis or findings.
export type PatientInfo = { displayName: string; age: number; sex: 'female' | 'male' };

export type PatientReply = {
  /** Exactly what the audio says. Revealed word by word during playback, or in full when there is no audio. */
  text: string;
  /**
   * Where to stream the spoken reply (MP3): a same-origin path or an absolute URL. Fetching it starts
   * the TTS call, so the text never waits for audio. null means this reply is text only
   * (voice off, no API key, or empty/too-long text).
   */
  audioUrl: string | null;
};

/** One clinical result the student asked for during the interview, such as spirometry. */
export type TestResult = { test: string; label: string; text: string };

// POST /sessions — the backend picks a random case.
export type CreateSessionRequest = { difficulty: Difficulty };
export type CreateSessionResponse = {
  sessionId: string;
  status: 'active';
  difficulty: Difficulty;
  patient: PatientInfo;
  opening: PatientReply;
  createdAt: string;
  /** Demo backend only: 'llm' when an AI model writes the replies, 'random' when answers are picked at random. */
  replySource?: 'llm' | 'random';
};

// POST /sessions/{sessionId}/turns
export type TurnRequest = { clientTurnId: string; text: string };
export type TurnResponse = {
  turnId: string;
  clientTurnId: string;
  patient: PatientReply;
  /** Results of the tests this message asked for, in request order. Empty when it asked for none. */
  results: TestResult[];
};

// POST /sessions/{sessionId}/end
export type EndSessionResponse = {
  sessionId: string;
  status: 'ended';
  turnCount: number;
  endedAt: string;
};

/** How sure the working diagnosis is, as marked in German outpatient notes: V (Verdacht) or G (gesichert). */
export type DiagnosisCertainty = 'suspected' | 'confirmed';
export const diagnosisCertainties: readonly DiagnosisCertainty[] = ['suspected', 'confirmed'];

// POST /sessions/{sessionId}/assessment — the student's visit note.
export type AssessmentRequest = {
  workingDiagnosis: string;
  /** The note's assessment (Beurteilung): why the history and findings support the diagnosis. */
  rationale: string;
  /** The note's plan (Procedere): further tests, treatment and follow-up. */
  nextStep: string;
  /** Optional, so older clients that send only the three fields above still work. History as documented (Anamnese). */
  history?: string;
  diagnosisCertainty?: DiagnosisCertainty;
  differentials?: string;
};
/** Created by the backend LLM from the transcript, the assessment and the case record. */
export type Feedback = {
  expectedDiagnosis: string;
  keyFindings: string[];
  summary: string;
  strengths: string[];
  improvements: string[];
  /** True when the feedback model judged the working diagnosis to match the expected one (clinically equivalent names count). Missing in mock feedback. */
  diagnosisMatches?: boolean;
};
export type AssessmentResponse = {
  assessmentId: string;
  sessionId: string;
  status: 'assessed';
  submittedAt: string;
  feedback: Feedback;
};

// Errors
export type ApiErrorCode =
  | 'invalid_request'
  | 'session_not_found'
  | 'session_ended'
  | 'turn_in_progress'
  | 'turn_limit_reached'
  | 'session_not_ended'
  | 'assessment_already_submitted'
  | 'service_unavailable'
  | 'internal_error';
/** Created by the frontend when no response arrives or the connection fails. */
export type ClientErrorCode = 'network_error';
export type ApiErrorBody = {
  error: { code: ApiErrorCode; message: string; retryable: boolean };
};

export const limits = {
  turnTextMaxChars: 1000,
  /** Caps the AI calls one interview can make. */
  maxTurnsPerSession: 40,
  workingDiagnosisMaxChars: 300,
  rationaleMaxChars: 2000,
  nextStepMaxChars: 1000,
  historyMaxChars: 2000,
  differentialsMaxChars: 500,
  requestTimeoutMs: 30_000,
} as const;
