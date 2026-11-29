// POST /sessions/{sessionId}/end — see docs/api-contract.md.
// Ending the interview also stops any patient audio still being generated and frees it.
import { respondToSession } from '../../../../../lib/server/demo-backend.ts';
import { getSpeech } from '../../../../../lib/server/speech-store.ts';

export async function POST(_request: Request, { params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await params;
  return respondToSession(sessionId, async api => {
    const ended = await api.endSession(sessionId);
    getSpeech().forgetSession(sessionId);
    return ended;
  });
}
