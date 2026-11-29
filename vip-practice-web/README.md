# VIP Practice web app

Practice interviewing synthetic pulmonology patients, requesting tests, and writing a visit note. The Next.js app uses Synthea cases and teacher-created cases.

## Run locally

Use Node.js 22 or later. In `vip-practice-web`, copy `.env.example` to `.env.local` and set `OPENAI_API_KEY` for the built-in interview backend. Keep the key in that server-side file, which Git ignores. Generate a Synthea cohort from the repository root for **Practice** and **Case creator**. [Repository setup and cohort generation](../README.md)

```sh
npm ci
npm run dev
```

Open [the local app](http://127.0.0.1:3000). The backend reads the cohort from `data/` in the repository root. Set `VIP_DATA_DIR` to use another cohort or `NEXT_PUBLIC_API_BASE_URL` to use a separate interview API. [Interview API contract](../docs/api-contract.md)

## Demo

Select **Demo** below **Profile** to interview Anna, the bundled hand-written synthetic patient. The demo works without a generated cohort and uses the app server’s OpenAI key for replies and feedback. Easy is preselected, and you can switch to Hard before starting. [Presenter script and answer key](../docs/demo-script.md)

## Interview and feedback

1. Open **Practice**, select **Pulmonology**, choose **Easy** or **Hard**, and click **Start examination**. The app selects a patient from the available cases.
2. Type your questions in **Patient interview**. Easy answers are more direct. In Hard mode, patients may downplay or emphasize symptoms, and precise follow-up questions can uncover details they left out. Missing facts are treated as unknown.
3. Click **Request medical test**, pick an available test, and click **Request selected test**. Recorded results appear in the conversation. Ask for a named earlier examination to see its dated result when the case contains one. **Clinical notes** collects vitals and test results seen in the interview. **My notes** stays in the browser and is excluded from grading.
4. Click **Assess patient** to open the visit note. Fill in **History**, **Diagnosis**, **Assessment**, and **Plan**. Choose a certainty level for your working diagnosis. Requested results fill **Findings**, and differential diagnoses are optional. You can use **Back to interview** to ask more questions before you **Submit visit note**.
5. Review the expected diagnosis, key findings, tests reviewed, and feedback on what went well and what to work on.

## Past cases

A successful visit-note submission saves the transcript, tests, visit note, personal notes, and feedback in **Past cases**. The app keeps up to 50 cases in this browser’s local storage, newest first. Open a case to see which key findings you found or missed. **Practice this patient again** appears when a replay ID is available. Use **Delete from history** for one case or **Clear history** for all saved cases in this browser.

## Case creator

The built-in backend shows **Case creator** in the sidebar for teacher use. Start with an empty case or copy an existing patient. Fill in the patient details, diagnosis, main complaint, facts, and available test results. You can add optional Hard wording for the complaint and facts. Your saved cases join the practice pool and can be opened directly with **Practice this case**. You can edit or delete them from **Your cases**. The server stores them in `custom-cases.json` in the selected data directory.

For case writing, download the two English DDXPlus JSON files and run `python -m pulmonology_ds_creation.ddxplus_reference PATH_TO_RELEASE` from the repository root. This builds a reference list of symptom and history questions. Review the suggestions before adding them to a case. [DDXPlus release](https://doi.org/10.6084/m9.figshare.22687585)

## Voice and API usage

The app streams the patient’s reply aloud using `gpt-4o-mini-tts` by default. The voice stays fixed for the interview. The patient header has controls for mute and for switching between synchronized captions and instant text. **Play reply** is available when autoplay is blocked. Test results appear as separate text messages.

Set `VIP_VOICE=off` for an AI interview with text only. `OPENAI_MODEL` changes the interview and feedback model, which defaults to `gpt-4.1-mini`. `OPENAI_TTS_MODEL` changes the speech model, and `OPENAI_BASE_URL` sets the speech API endpoint.

An interview supports up to 40 turns, including test orders. A spoken reply can use a text call and a speech call. The test picker returns recorded results directly, and replay reuses cached audio. Run `npm run usage` to estimate the cost of text calls recorded in `logs/openai-usage.log`. Speech diagnostics are recorded separately in `logs/voice.log`.

## Local checks

```sh
npm test
npm run typecheck
npm run try:api
```

These commands run offline. `try:api` uses mock replies in the terminal. `npm run try:live` runs a separate paid text diagnostic of up to 11 API calls. Use `npm run build` followed by `npm start` to run a local production build.
