// POST /sessions/{sessionId}/turns — see docs/api-contract.md. Demo backend: a random answer from the patient.
// The reply gets an audio URL when the patient voice is on (lib/server/speech.ts).
import type { TurnRequest } from '../../../../../lib/api/contract.ts';
import { readBody, respond } from '../../../../../lib/server/demo-backend.ts';
import { getSpeech } from '../../../../../lib/server/speech-store.ts';

export async function POST(request: Request, { params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await params;
  const body = await readBody<TurnRequest>(request);
  return respond(async api => getSpeech().attachToTurn(sessionId, await api.sendTurn(sessionId, body)));
}
