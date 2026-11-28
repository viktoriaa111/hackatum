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
