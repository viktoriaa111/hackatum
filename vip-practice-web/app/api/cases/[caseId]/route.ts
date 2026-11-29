// GET /cases/{caseId} — the editable facts of one case, used to start a new case from it.
import { getCaseDraft, respondWith } from '../../../../lib/server/demo-backend.ts';

export async function GET(_request: Request, { params }: { params: Promise<{ caseId: string }> }) {
  const { caseId } = await params;
  return respondWith(() => getCaseDraft(caseId));
}
