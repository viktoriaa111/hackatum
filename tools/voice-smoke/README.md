# Issue #2: one-turn voice smoke test

No Synthea, npm installation, or patient model is needed. Requires Node.js 22+ and
a browser with WebRTC/microphone support. This diagnostic is separate from the web app.

The live test sends three seconds of microphone audio to OpenAI, then requests
one fixed reply: “Hello, I'm Michael. This is a voice test.” It prints the reply
transcript and usage when the API returns them, and plays the generated audio.
It tests audio transport and output, not whether the model understood the question.
No recordings or keys are written to disk by this tool.

## 1. Free local checks

From the repository root:

```sh
node --test tools/voice-smoke/server.test.mjs
node tools/voice-smoke/server.mjs
```

Open http://127.0.0.1:3210. Click **Check microphone and speaker — free**.
Speak and check the meter; confirm that you hear the beep. No OpenAI request is
made in offline mode. Stop the server with Control-C before step 2.

## 2. One live test

Keep the sponsor key out of files, chat, and shell history. In zsh, enter it at
the hidden prompt (paste only the key, then Return):

```sh
read -rs 'OPENAI_API_KEY?OpenAI key (hidden): '; echo
export OPENAI_API_KEY
node tools/voice-smoke/server.mjs --live
```

Refresh the same browser page, run the free check again, then click **Run ONE
live test**. Say “Hello” when RECORDING appears. Use headphones to avoid echo.
The microphone is disabled after three seconds, and the test closes after
playback or the 30-second timeout. Stop the server when finished, then:

```sh
unset OPENAI_API_KEY
```

Default model: `gpt-realtime-mini`. If the sponsor explicitly confirms another
Realtime model, set `OPENAI_REALTIME_MODEL` before starting. The tool never tries
other models or retries failed calls automatically. One session creation attempt
is allowed per server run, including after an API error. Restarting allows another
paid attempt; do not run repeatedly to diagnose permission or quota errors.

## Limits and interpretation

- Main API key stays on the loopback-only Node server; it is never sent to the browser.
- Paid calls require `--live`, a key, and the explicit live button.
- Automatic responses/turn detection are disabled; the page requests one response.
- Maximum output is 256 tokens. Both the page and server have timeouts; the server
  attempts to hang up the call independently if the browser stops responding.
- These are usage safeguards, **not a guaranteed dollar cap**. Exact spending and
  available model permissions must be checked in the sponsor's OpenAI project.
- Keep the browser open until usage is shown. If interrupted, usage may be missing.
- Reported latency is audio commit to the API playback-start event. It excludes
  the 250 ms audio flush delay and is not an acoustic or full natural-turn measurement.
- A successful fixed reply proves one audio round trip. Patient accuracy,
  question understanding, meaningful end-of-speech latency, and grading remain
  separate tests. Issue #2 is not complete on the basis of this diagnostic alone.

Sources: [WebRTC setup](https://developers.openai.com/api/docs/guides/realtime-webrtc),
[Realtime conversations](https://developers.openai.com/api/docs/guides/realtime-conversations),
[model](https://developers.openai.com/api/docs/models/gpt-realtime-mini),
[server hangup](https://developers.openai.com/api/reference/resources/realtime/subresources/calls/methods/hangup).
