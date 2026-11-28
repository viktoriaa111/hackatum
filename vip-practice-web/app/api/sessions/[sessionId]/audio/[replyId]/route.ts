// GET /sessions/{sessionId}/audio/{replyId} — the spoken version of one patient reply, streamed as MP3.
// Only replies the server registered can be read aloud; the browser cannot send its own text.
import { getSpeech } from '../../../../../../lib/server/speech-store.ts';

export async function GET(_request: Request, { params }: { params: Promise<{ sessionId: string; replyId: string }> }) {
  const { sessionId, replyId } = await params;
  return getSpeech().stream(sessionId, replyId);
}
