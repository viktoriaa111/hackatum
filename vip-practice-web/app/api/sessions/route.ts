// POST /sessions — see docs/api-contract.md.
// The opening line gets an audio URL when the patient voice is on (lib/server/speech.ts).
import type { CreateSessionRequest } from '../../../lib/api/contract.ts';
import { createInterview, readBody, respondWith } from '../../../lib/server/demo-backend.ts';
import { getSpeech } from '../../../lib/server/speech-store.ts';

export async function POST(request: Request) {
  const body = await readBody<CreateSessionRequest>(request);
  return respondWith(async () => getSpeech().attachToSession(await createInterview(body)), 201);
}
