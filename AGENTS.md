# Project rules for coding agents

These rules apply throughout this repository. Also read any `AGENTS.md` in the
directory you are changing; the web app has additional Next.js instructions.
Keep this file in version control so the team shares the same guidance.

## Focus and organization

- Keep changes focused on the requested task. Inspect existing code before adding files.
- Follow the existing structure: `vip-practice-web/` for the web app, `tests/` for
  Python tests, `pulmonology_ds_creation/` for case generation and disease answer
  banks, and `tools/` for standalone development diagnostics. Use
  `python -m pulmonology_ds_creation` as the CLI entry point.
- Prefer small, readable modules and reuse existing helpers. Avoid unnecessary
  dependencies, abstractions, duplicate implementations, and speculative features.
- Keep temporary downloads, generated datasets, build output, logs, credentials,
  and local environment files out of commits. Use precise ignore rules; do not
  hide source files or required configuration with broad patterns.

## Safe cleanup

- Remove imports, code, and files made obsolete by your changes after checking
  references, entry points, configuration, and tests.
- Do not assume untracked files or apparently unused code are disposable. They
  may contain a teammate's unfinished work or standalone scripts.
- Preserve unrelated local changes. Avoid broad refactors, renames, and deletions
  during a focused task. Ask before removing work whose purpose is unclear.

## Patient data and latency

- Prioritize low conversation latency while preserving approved patient facts.
  Measure response latency before claiming an optimization worked.
- Prepare and filter Synthea cases before the interview; avoid processing the
  full dataset on every turn. Keep relevant history and source references.
- Keep case facts consistent across difficulty levels. Treat missing information
  as unknown; do not invent medical facts to fill gaps.
- Keep hidden diagnoses and grading rubrics out of patient dialogue context and
  pre-submission browser responses. Run grading after the interview.
- Clearly identify mock data and hardcoded responses in documentation.

## API keys and budget

- Keep API keys on the server. Never put them in source, browser bundles, logs,
  screenshots, or committed files.
- Use offline checks and mocked API tests before paid calls. Live API tests must
  be explicitly initiated or authorized; ordinary tests must not spend credits.
- Respect the sponsor's limited budget. Bound session duration, output, and
  retries; do not retry paid calls or switch models automatically during diagnostics.
- Record available usage and timing without secrets. Do not present usage limits
  as a guaranteed dollar cap or claim model access without verification.

## OpenAI call logs and remaining budget

- After every live OpenAI test, inspect and preserve the local diagnostic log.
  The voice diagnostic writes to `tools/voice-smoke/logs/voice-test.log`.
  Keep logs ignored by Git; never record credentials, conversation text, or audio.
- Track each paid request with timestamp, model, endpoint, status, available
  request/session/response identifiers, latency, and usage. Record separate text,
  audio, cached-input, and output token counts when returned so cost can be estimated.
  Deduplicate by response/request ID; do not count repeated screenshots as new usage.
- Record failures, interrupted calls, and missing usage explicitly. A failed or
  interrupted call can still incur cost; never count missing usage as zero.
- Maintain a local usage summary with confirmed starting credit (currently $30
  sponsor credit per project context), recorded estimated spend, and estimated
  remainder. Verify applicable model pricing and its date before calculating cost.
  Label local estimates as incomplete when historical calls or modality counts
  are missing, and distinguish them from the sponsor project's actual balance.
- Verify actual remaining credit and other users' spending through the sponsor's
  OpenAI billing/usage dashboard when available. Never infer actual balance from
  token totals alone or claim the API key reveals remaining credit.
- After each test, briefly report saved usage, any missing measurements, and
  whether a paid call was made. Offline/mock checks spend no OpenAI credits.
  Before another paid diagnostic, inspect the latest usage summary; keep explicit
  live initiation, time/output limits, and no automatic retries.

## Verification and documentation

- Run checks appropriate to the change. Add meaningful tests for behaviour and
  failure handling; documentation-only changes need no application test suite.
- Update setup instructions and project context when relevant behaviour changes.
  Keep documentation concise and distinguish implemented features from proposals.
- Report what changed, what was verified, and any remaining limitations briefly.
  Never claim a live test, deployment, or push succeeded without evidence.
