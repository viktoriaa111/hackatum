# Project rules for coding agents

These rules apply throughout this repository. Also read any `AGENTS.md` in the
directory you are changing; the web app has additional Next.js instructions.
Keep this file in version control so the team shares the same guidance.

## Focus and organization

- Keep changes focused on the requested task. Inspect existing code before adding files.
- Follow the existing structure: `vip-practice-web/` for the web app, `tests/` for
  Python tests, and `tools/` for standalone development diagnostics.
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

## Verification and documentation

- Run checks appropriate to the change. Add meaningful tests for behaviour and
  failure handling; documentation-only changes need no application test suite.
- Update setup instructions and project context when relevant behaviour changes.
  Keep documentation concise and distinguish implemented features from proposals.
- Report what changed, what was verified, and any remaining limitations briefly.
  Never claim a live test, deployment, or push succeeded without evidence.
