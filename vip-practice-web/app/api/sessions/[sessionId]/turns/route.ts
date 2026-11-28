// POST /sessions/{sessionId}/turns — see docs/api-contract.md. Demo backend: a random answer from the patient.
import type { TurnRequest } from '../../../../../lib/api/contract.ts';
import { readBody, respond } from '../../../../../lib/server/demo-backend.ts';

export async function POST(request: Request, { params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await params;
  const body = await readBody<TurnRequest>(request);
  return respond(api => api.sendTurn(sessionId, body));
}
