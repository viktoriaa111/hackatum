# VIP Practice · Pulmonology

VIP Practice is a web simulator for medical students to interview synthetic patients, interpret test results, and write a pulmonology visit note. The generated cohort covers asthma, COPD, acute bronchitis, cystic fibrosis, and lung cancer.

## Practice in the app

1. Open **Pulmonology**, choose **Easy** or **Hard**, and start an examination. Easy patients share more detail. Hard patients may downplay or emphasize symptoms, and focused follow-up questions help uncover the details.
2. Type questions in the chat. Patient replies can play aloud with synchronized subtitles. Use **Request medical test** to select a test with a recorded result for that patient. **Clinical notes** collects findings you’ve obtained, and **My notes** gives you a place for personal observations.
3. Select **Assess patient** and write your visit note. **Submit visit note** sends your history, working diagnosis, assessment, and plan for feedback. The review includes the expected diagnosis, key findings, and test results you obtained.
4. Open **Past cases** to revisit completed interviews, notes, and feedback saved in this browser.

The built-in demo also includes **Case creator**, where teachers can build or copy a patient case and select **Practice this case**.

## Run locally

You’ll need Node.js 22 or newer to run the web app. To generate cases, use Python 3.9 or newer, Java 17 or newer, and the official `synthea-with-dependencies.jar`. Place the JAR in `pulmonology_ds_creation/`, or pass its path with `--jar`. [Synthea setup and download](https://github.com/synthetichealth/synthea/wiki/Basic-Setup-and-Running)

**1. Prepare the cases.** If you need a cohort, run this from the repository root.

```powershell
python -m pulmonology_ds_creation generate 1
```

The number is the count **per diagnosis**, so `1` creates five cases. Generation writes or replaces the four cohort files in `data/`. Use `--data-dir` to save a separate cohort. To load it in the web app, set `VIP_DATA_DIR` to its absolute path in `.env.local`.

**2. Install the web dependencies.** Run these commands from the repository root.

```sh
cd vip-practice-web
npm ci
```

In `vip-practice-web/`, copy `.env.example` to `.env.local` and set `OPENAI_API_KEY`. The browser demo needs this server-side key to start interviews. Set `VIP_VOICE=off` for text-only replies. Git ignores `.env.local`.

**3. Start the web app.** Run `npm run dev` from `vip-practice-web/` and open [VIP Practice locally](http://127.0.0.1:3000).

## Inspect the generated cases

From the repository root, run `cohort` and copy an ID into the commands below. The `case` command also accepts the original Synthea UUID for newer records.

```powershell
python -m pulmonology_ds_creation cohort
python -m pulmonology_ds_creation case --patient PATIENT_ID --topic courses --difficulty hard
python -m pulmonology_ds_creation case --patient PATIENT_ID --view chart
python -m pulmonology_ds_creation case --patient PATIENT_ID --test spirometry
python -m pulmonology_ds_creation case --patient PATIENT_ID --view assessment
python -m pulmonology_ds_creation case --patient PATIENT_ID --view record
```

| File in `data/` | Contents |
| --- | --- |
| `patients.json` | Interview facts, demographics, and available prior chart history |
| `hard_context.json` | Hard-mode reply variants linked to factual answers and focused follow-up questions |
| `assessment.json` | Expected diagnoses and simulated test results |
| `records.json` | Full records grouped by diagnosis for local review, including visit history and original Synthea IDs |

The generator combines curated teaching histories with Synthea records. The patients and findings are synthetic and intended for practice. Full local records include the answer key.

To inspect a raw Synthea CSV sample, run `python -m pulmonology_ds_creation filter --data-dir PATH_TO_SYNTHEA_CSV`.

## Offline checks

Run the Python suite from the repository root.

```sh
python -m unittest discover -s tests
```

Run the web checks and mock interview from `vip-practice-web/`.

```sh
npm test
npm run typecheck
npm run try:api
```

`try:api` runs a mock interview in the terminal without spending API credits. It can use the built-in sample patient when a generated cohort is unavailable.

## Project docs

- [Web app setup, voice, and logs](vip-practice-web/README.md)
- [Interview API contract](docs/api-contract.md)
- [Project context](PROJECT_CONTEXT.md)
