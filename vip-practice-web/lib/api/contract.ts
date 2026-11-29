// Request and response types for the interview API.
// Mirrors docs/api-contract.md (draft v0.6). Change both files together.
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
/** An orderable clinical test, without its result. */
export type TestOption = Pick<TestResult, 'test' | 'label'>;

/** Reserved case selector for the bundled patient on the same-origin interview API. */
export const fixedDemoCaseId = 'vip-demo';

// POST /sessions — a random case, a selected/replayed case, or the bundled Demo patient.
export type CreateSessionRequest = { difficulty: Difficulty; caseId?: string };
export type CreateSessionResponse = {
  sessionId: string;
  status: 'active';
  difficulty: Difficulty;
  patient: PatientInfo;
  opening: PatientReply;
  createdAt: string;
  /** An opaque ID for this patient. Send it back as `caseId` to practise the same patient again (Past cases). It hides the case ID, which can name the diagnosis. Optional. */
  replayId?: string;
  /** Tests that can be ordered for this session's patient. Optional for legacy backends. */
  availableTests?: TestOption[];
  /** Demo backend only: 'llm' when an AI model writes the replies, 'random' when answers are picked at random. */
  replySource?: 'llm' | 'random';
};

// POST /sessions/{sessionId}/turns
export type TurnRequest = { clientTurnId: string } & (
  | { text: string; testKey?: never }
  | { testKey: string; text?: never }
);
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
  /** Distinct, requested test results shown during the interview. */
  testsReviewed?: TestResult[];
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

// Case creator (demo backend). These responses include the diagnosis: they are for teachers, not the student flow.
/** The patient facts a teacher can edit. Keys of `tests` come from caseTests; a blank or missing test is unavailable. */
export type CaseDraft = {
  displayName: string;
  age: number;
  sex: 'female' | 'male';
  diagnosis: string;
  complaint: { easy: string; hard: string };
  facts: { category: string; text: string; hardText: string }[];
  tests: Record<string, { text: string; abnormal: boolean }>;
};
// GET /cases
export type CaseSummary = { caseId: string; displayName: string; age: number; sex: 'female' | 'male'; diagnosis: string; custom: boolean };
export type CaseListResponse = { cases: CaseSummary[] };
// GET /cases/{caseId} returns a CaseDraft. POST /cases takes a CaseDraft and returns the new CaseSummary.
// PUT /cases/{caseId} takes a CaseDraft and returns the updated CaseSummary; DELETE /cases/{caseId} returns { deleted: true }.

/** The examinations a case can have, in the order the case creator shows them. */
export const caseTests = [
  { key: 'spirometry', label: 'Spirometry' },
  { key: 'temperature', label: 'Temperature' },
  { key: 'heart_rate', label: 'Heart rate' },
  { key: 'respiratory_rate', label: 'Respiratory rate' },
  { key: 'oxygen_saturation', label: 'Oxygen saturation' },
  { key: 'lung_exam', label: 'Lung exam' },
  { key: 'sweat_chloride', label: 'Sweat chloride' },
  { key: 'chest_ct', label: 'Chest CT' },
  { key: 'lung_pathology', label: 'Lung pathology' },
] as const;

/** Fact topics. The first six match the generated cases. */
export const factCategories = [
  { key: 'courses', label: 'How it developed' },
  { key: 'triggers', label: 'Triggers' },
  { key: 'impacts', label: 'Daily life' },
  { key: 'exposures', label: 'Smoking and exposures' },
  { key: 'associated', label: 'Other symptoms' },
  { key: 'medication', label: 'Medication' },
  { key: 'allergy', label: 'Allergies' },
  { key: 'past_illness', label: 'Past illnesses' },
  { key: 'family_history', label: 'Family history' },
  { key: 'social', label: 'Work and home' },
] as const;

export const caseLimits = { nameMaxChars: 60, diagnosisMaxChars: 120, textMaxChars: 500, testMaxChars: 400, maxFacts: 40 } as const;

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
  /** Applies to typed messages and exact test orders together. */
  maxTurnsPerSession: 40,
  workingDiagnosisMaxChars: 300,
  rationaleMaxChars: 2000,
  nextStepMaxChars: 1000,
  historyMaxChars: 2000,
  differentialsMaxChars: 500,
  requestTimeoutMs: 30_000,
} as const;
