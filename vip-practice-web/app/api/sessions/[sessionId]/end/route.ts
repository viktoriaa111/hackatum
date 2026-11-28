// POST /sessions/{sessionId}/end — see docs/api-contract.md.
import { respond } from '../../../../../lib/server/demo-backend.ts';

export async function POST(_request: Request, { params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await params;
  return respond(api => api.endSession(sessionId));
}
