// POST /sessions/{sessionId}/assessment — see docs/api-contract.md.
import type { AssessmentRequest } from '../../../../../lib/api/contract.ts';
import { readBody, respond } from '../../../../../lib/server/demo-backend.ts';

export async function POST(request: Request, { params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await params;
  const body = await readBody<AssessmentRequest>(request);
  return respond(api => api.submitAssessment(sessionId, body), 201);
}
