// GET /cases lists every case; POST /cases saves a teacher's case from the case creator.
// Demo backend only. These responses include the diagnosis, so the student screens never call them.
import { createCase, listCases, readBody, respondWith } from '../../../lib/server/demo-backend.ts';

// The list changes whenever a teacher saves a case.
export const dynamic = 'force-dynamic';

export async function GET() {
  return respondWith(() => ({ cases: listCases() }));
}

export async function POST(request: Request) {
  const body = await readBody<unknown>(request);
  return respondWith(() => createCase(body), 201);
}
