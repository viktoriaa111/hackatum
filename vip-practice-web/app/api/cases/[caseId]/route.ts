// GET /cases/{caseId} — the editable facts of one case, used to start a new case from it or edit it.
// PUT /cases/{caseId} saves changes to a teacher's case; DELETE /cases/{caseId} removes it.
import { deleteCase, getCaseDraft, readBody, respondWith, updateCase } from '../../../../lib/server/demo-backend.ts';

type Params = { params: Promise<{ caseId: string }> };

export async function GET(_request: Request, { params }: Params) {
  const { caseId } = await params;
  return respondWith(() => getCaseDraft(caseId));
}

export async function PUT(request: Request, { params }: Params) {
  const { caseId } = await params;
  const body = await readBody<unknown>(request);
  return respondWith(() => updateCase(caseId, body));
}

export async function DELETE(_request: Request, { params }: Params) {
  const { caseId } = await params;
  return respondWith(() => deleteCase(caseId));
}
