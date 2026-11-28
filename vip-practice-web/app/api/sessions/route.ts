// POST /sessions — see docs/api-contract.md. Demo backend: a random Synthea patient.
import type { CreateSessionRequest } from '../../../lib/api/contract.ts';
import { readBody, respond } from '../../../lib/server/demo-backend.ts';

export async function POST(request: Request) {
  const body = await readBody<CreateSessionRequest>(request);
  return respond(api => api.createSession(body), 201);
}
