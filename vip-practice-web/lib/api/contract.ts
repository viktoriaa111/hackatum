// Request and response types for the interview API.
// Mirrors docs/api-contract.md (draft v0.4). Change both files together.
// The student types; the patient speaks through backend text-to-speech,
// and the chat reveals the patient's words one by one during playback.

export type Difficulty = 'easy' | 'hard';
export type SessionStatus = 'active' | 'ended' | 'assessed';

// Shown in the interview header. Never includes the diagnosis or findings.
export type PatientInfo = { displayName: string; age: number; sex: 'female' | 'male' };

export type PatientReply = {
  /** Exactly what the audio says. Shown in the chat word by word during playback. */
  text: string;
  /** TTS audio as an absolute or data: URL. null means TTS failed, so the browser speaks `text` itself. */
  audioUrl: string | null;
};

// POST /sessions — the backend picks a random case.
export type CreateSessionRequest = { difficulty: Difficulty };
export type CreateSessionResponse = {
  sessionId: string;
  status: 'active';
  difficulty: Difficulty;
  patient: PatientInfo;
  opening: PatientReply;
  createdAt: string;
};

// POST /sessions/{sessionId}/turns
export type TurnRequest = { clientTurnId: string; text: string };
export type TurnResponse = {
  turnId: string;
  clientTurnId: string;
  patient: PatientReply;
};

// POST /sessions/{sessionId}/end
export type EndSessionResponse = {
  sessionId: string;
  status: 'ended';
  turnCount: number;
  endedAt: string;
};

// POST /sessions/{sessionId}/assessment
export type AssessmentRequest = {
  workingDiagnosis: string;
  rationale: string;
  nextStep: string;
};
/** Created by the backend LLM from the transcript, the assessment and the case record. */
export type Feedback = {
  expectedDiagnosis: string;
  keyFindings: string[];
  summary: string;
  strengths: string[];
  improvements: string[];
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
  workingDiagnosisMaxChars: 300,
  rationaleMaxChars: 2000,
  nextStepMaxChars: 1000,
  requestTimeoutMs: 30_000,
} as const;
