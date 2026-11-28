// POST /sessions — see docs/api-contract.md. Demo backend: a random Synthea patient.
// The opening line gets an audio URL when the patient voice is on (lib/server/speech.ts).
import type { CreateSessionRequest } from '../../../lib/api/contract.ts';
import { readBody, respond } from '../../../lib/server/demo-backend.ts';
import { getSpeech } from '../../../lib/server/speech-store.ts';

export async function POST(request: Request) {
  const body = await readBody<CreateSessionRequest>(request);
  return respond(async api => getSpeech().attachToSession(await api.createSession(body)), 201);
}
