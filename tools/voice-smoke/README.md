# Buffered text and voice test

Type a message; OpenAI generates a spoken answer and its matching transcript.
The page records incoming audio silently in memory, displays the complete
transcript, then plays the buffered recording. No microphone permission or student speech is needed. This uses
Realtime audio output with its transcript, rather than a separate text-generation
call followed by a text-to-speech call. It is a general connectivity diagnostic,
separate from the Next.js interview UI and Synthea cases.

## Run

Requires Node.js 22+ and a WebRTC-capable browser. From the repository root:

```sh
node --test tools/voice-smoke/*.test.mjs
```

Put your replacement key in `tools/voice-smoke/.env.local`:

```dotenv
OPENAI_API_KEY=your_key_here
```

Copy `.env.example` to `.env.local` if needed. The local file is ignored by Git.
Keep it private; never use a `NEXT_PUBLIC_` variable for the key.

```sh
node --env-file=tools/voice-smoke/.env.local tools/voice-smoke/server.mjs --live
```

Open http://127.0.0.1:3210, type a short message, and click **Send message**.
The page preserves each message and reply, shows usage when available, and
logs text-send-to-buffered-playback timing. Audio is associated with its reply.
You can send up to three messages in the same session. Sending another question
stops older playback and prevents pending older audio from starting. If autoplay is blocked, press Play.
Stop the server with Control-C when finished. Without `--live`, paid calls are blocked.

## Limits

- Default model: `gpt-realtime-mini`. No automatic model switching or retries.
- One session attempt per server run, at most three turns in the UI, 256 output
  tokens per reply, 500 input characters per turn in the UI, and a 30-second session watchdog. These are safeguards, not a guaranteed dollar cap.
- Main key stays on the loopback-only server; it is never returned to the browser.
- Timing starts after connection setup when the typed message is sent. It excludes
  connection setup and is an API event estimate, not an acoustic measurement.
- Playback waits for the complete transcript and recorded audio. The browser gets
  a paint opportunity before playback. This adds buffering delay; no latency
  improvement is claimed. MediaRecorder support is needed for buffered audio.
- If audio buffering/playback fails, completed text stays visible and you can
  continue typing within the session limits. An interrupted transcript is labelled
  incomplete and is never spoken. Connection failure requires an explicit restart.
- No recording is saved to disk; temporary audio URLs are revoked on the next
  question or Stop. Patient facts and assessment are not connected yet.
- The previous user-run audio-input test completed with 174 tokens and 1056 ms
  commit-to-playback-start timing. This buffered text-input flow still needs a live check.

Reference: https://developers.openai.com/api/docs/guides/realtime-conversations

### Buffered playback troubleshooting

The test resumes a Web Audio context on Send, decodes the remote stream into
a local recording track, and selects a format supported by both MediaRecorder
and the audio player. Recording continues for 300 ms after the server's audio
end event to allow final WebRTC packets to arrive. Logs include the recording's
byte size, MIME type, and playback error name, distinguishing autoplay blocking
from unsupported or malformed audio. This path still needs browser/live verification.

### Automatic local diagnostics

After restarting the server and refreshing, test metadata is automatically appended
to `tools/voice-smoke/logs/voice-test.log` (ignored by Git). Includes timestamps,
HTTP status, token counts, recording size, playback failures and decoded signal
levels; excludes keys, conversation text and audio. A free speaker-check button
helps separate silent recordings from device/output/mute problems.
Browser playback success does not prove the user heard sound.

### Silent WebRTC recording fix

The recorded live failure had a peak of about 2e-34 (silence), despite generated
audio tokens. Capture now activates an HTML media element attached to the remote
WebRTC stream at volume zero before sending the question, then records through
the Web Audio graph. Buffered speech remains the only audible output.
A free Chromium loopback test of this capture path passed (peak 0.102, 28731 bytes),
without an OpenAI request. Visit `/audio-check` for the synthetic capture check.
The OpenAI end-to-end flow still needs a live recheck.

## Four voice profiles

Choose a profile before sending the first message. Age 50 belongs to the second
group so every adult age is covered. These are approximate acting directions,
not a guarantee that listeners will hear a particular age or gender.

| Profile | Base voice | Acting age |
| --- | --- | --- |
| Woman under 50 | marin | 35 |
| Woman 50 and over | shimmer | 65 |
| Man under 50 | ash | 35 |
| Man 50 and over | cedar | 65 |

Each profile says the same fixed sentence, “Hello, I've had a cough for a few days.”
It is an authored diagnostic line, not a fact added to a patient case. Profile
mode caps output at 128 tokens and permits one UI turn. The voice is locked once
testing begins. Restart the server and refresh before selecting the next profile.
No automatic retries or batch paid calls. Normal conversation mode is still available.

The completed sample can be replayed locally or explicitly downloaded using
**Download sample — replay free**. Stopping the paid connection preserves the
completed recording in the current page; refreshing discards it unless downloaded.
Logs now include model/profile/voice, response ID and separate returned text/audio
token counts. Exact age realism and sponsor access to each voice need live checks.
No paid calls were made to implement this feature.
