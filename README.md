# Pulmonology interview cases

Practice interviewing synthetic patients and interpreting findings for asthma, COPD, acute bronchitis, cystic fibrosis, and lung cancer.

## Start the web app

From the repository root, run these commands with Node.js 22 or later.

```sh
cd vip-practice-web
npm install
npm run dev
```

## Generate a fresh cohort

Run from the repository root with Python 3.9 or later and Java 17 or later. Place the official `synthea-with-dependencies.jar` in `pulmonology_ds_creation/`. [Synthea setup and download](https://github.com/synthetichealth/synthea/wiki/Basic-Setup-and-Running)

```powershell
python -m pulmonology_ds_creation generate 1
```

The number is the patient count **per disease**. This command creates five cases and prints a table of patient IDs, ages, and genders. New cases use short IDs in the form `PT-XXXX-XXXX-XXXX` across the generated files and CLI.

By default, a successful run writes or replaces `data/patients.json`, `data/assessment.json`, `data/hard_context.json`, and `data/records.json`. Use `--data-dir` to choose a different output directory, `--seed` to vary the reproducible sample, `--jar` for a JAR elsewhere, or `--java` for a specific Java installation.

A fresh cohort also exports prior Synthea chart entries in each patient’s `chart_history`, with dates and links to the originating record. Earlier conditions, examinations, medications, allergies, and available results can be used in the web interview. An absent entry remains unknown.

## Inspect the dataset

```powershell
python -m pulmonology_ds_creation cohort
python -m pulmonology_ds_creation case --patient PATIENT_ID
python -m pulmonology_ds_creation case --patient PATIENT_ID --topic courses
python -m pulmonology_ds_creation case --patient PATIENT_ID --topic courses --difficulty hard
python -m pulmonology_ds_creation case --patient PATIENT_ID --view chart
python -m pulmonology_ds_creation case --patient PATIENT_ID --test spirometry
python -m pulmonology_ds_creation case --patient PATIENT_ID --view assessment
python -m pulmonology_ds_creation case --patient PATIENT_ID --view record
```

Copy a patient ID from the generation table or `cohort`. Both inspection commands look in `data/` first. New datasets also accept the original Synthea UUID as a lookup alias for `case`. Older datasets remain readable. Pass `--data-dir` to inspect another directory, such as an earlier `data/pulmonology-run-*` folder. Use `--topic` to filter to one interview category. Older topic names such as `symptom_history` still work as aliases. Generate a fresh cohort to create the full record view.

### Complete records for local review

`records.json` groups patients by disease in the `diseases` object. The groups are ordered `asthma`, `copd`, `acute-bronchitis`, `cystic-fibrosis`, and `lung-cancer`. Each record keeps the short patient ID and the original source UUID as `synthea_id`. `--view record` displays one of these records.

- `demographics` includes birth date, synthetic full name, race, ethnicity, and marital status.
- The visit history includes dates, encounter classes, providers, and recorded visit reasons. Conditions include diagnoses and recorded onset and resolution dates.
- Treatment records include prescriptions and their start and stop dates, procedures, care plans, devices, and supplies.
- Allergy records include allergens or intolerances and any recorded reactions and severity. Immunization records include administration dates.

The complete record includes the interview history and clinical chart. Events are sourced from Synthea through the selected encounter. Empty sections mean the export contains no matching rows, and unrecorded values are unknown. The web interview reads the core case files. The full record, which contains diagnoses and diagnostic visit reasons, is for local review.

### Interview record format

Each case in `patients.json` has a `history` object with `complaint`, `courses`, `triggers`, `impacts`, `exposures`, and `associated`. Each category contains at least two truthful answers with IDs scoped to that patient.

New cases also have `synthea_context.encounter` with the visit ID, UTC start time, and encounter class when recorded. `synthea_context.respiratory_immunizations` keeps the latest Synthea-recorded dose by the visit for each supported vaccine group (influenza, COVID-19, pneumococcal, and pertussis). Each entry includes its CVX code, administration time, and source encounter ID. Missing entries mean the export has no matching record. The web server retains the context for later use. [Synthea CSV data dictionary](https://github.com/synthetichealth/synthea/wiki/CSV-File-Data-Dictionary)

`hard_context.json` stores `hard_answers` under the same six categories. Join it to `patients.json` by patient ID, or use `case --difficulty hard` to see both together. Each Hard reply points to one distinct truthful answer in the same category via `history_answer_id` and has a `follow_up_question` that can recover that fact. Easy mode reads the truthful history. Hard replies can offer an everyday explanation or omit the detail the student needs.

The excerpt shows `courses` for one illustrative patient.

```json
{
  "history": {
    "courses": [
      { "id": "courses-1", "answer": "The first spell was about 3 months ago." },
      { "id": "courses-2", "answer": "I was several minutes into a brisk walk when my chest felt tight." }
    ]
  },
  "hard_answers": {
    "courses": [
      {
        "answer": "The date on the appointment reminder is the one I remember.",
        "history_answer_id": "courses-1",
        "follow_up_question": "When did you first feel the chest tightness?"
      },
      {
        "answer": "I think I was mostly worried about running late.",
        "history_answer_id": "courses-2",
        "follow_up_question": "What were you doing just before your chest felt tight?"
      }
    ]
  }
}
```

A future LLM can vary the phrasing while keeping the facts and answer IDs fixed. The generator runs locally with Python and Synthea.

The chart and answer key are saved in `assessment.json`. Use `--test` to reveal a single requested finding, such as `chest_ct` or `lung_pathology`. The web demo serves these generated patients through an AI patient (with an OpenAI key) or mock random replies; see [the web app README](vip-practice-web/README.md).

## Filter a Synthea CSV sample

Point the filter at a directory containing the Synthea `conditions.csv` file. It lists matching diagnosis codes with patient and encounter IDs, including historical encounters for resolved conditions such as acute bronchitis.

```powershell
python -m pulmonology_ds_creation filter --data-dir PATH_TO_SYNTHEA_CSV
```

Raw sample matches identify candidate records. The teaching generator uses custom Synthea modules to provide the six interview fields and the evidence required for each teaching case.

## How the cases are built

Each disease has its own answer bank under `pulmonology_ds_creation/history_banks/`. The generator samples distinct histories from compatible choices for symptoms, timing, triggers, exposures, and impact on daily life. The banks share phrasing where symptoms such as cough and breathlessness can occur across diagnoses. The diagnostic reasoning comes from combining the history and requested test results. Each selected history is assigned to one patient in a separate custom Synthea run per disease. Synthea emits the history and chart observations, and the exporter checks the patient, encounter, panel completeness, history uniqueness, and Hard answer links.

| Diagnosis | History emphasizes | Findings that may differ from the comparison range |
| --- | --- | --- |
| Asthma | Variable symptoms and triggers | Paired spirometry with bronchodilator response |
| COPD | Persistent or progressive symptoms and exposure history | Paired spirometry showing persistent obstruction |
| Acute bronchitis | Recent cough, course, and associated symptoms | Vitals and a nonfocal lung exam help assess for pneumonia. |
| Cystic fibrosis | Recurrent respiratory symptoms and relevant nutritional, sinus, or family history | Sweat chloride result |
| Lung cancer | Persistent symptoms or a prior imaging finding, plus relevant exposures | Chest CT and biopsy pathology |

Every chart uses the same `clinical_results` keys for spirometry, temperature, heart rate, respiratory rate, oxygen saturation, lung exam, sweat chloride, chest CT, and lung pathology. Results have a status of `normal`, `abnormal`, or `not_indicated`. The comparison values are simulated for teaching. Lung biopsy appears as `not_indicated` in cases with no target lesion. The panel covers the five modeled diseases and does not represent a routine test order.

The asthma cases combine a history of variable respiratory symptoms with an FEV₁ increase of at least 12% and 0.20 L after bronchodilation. The COPD cases combine a compatible history with a post-bronchodilator FEV₁/FVC below 0.60. GOLD's diagnostic spirometry criterion is a ratio below 0.70 after bronchodilation. [GINA 2026 Summary Guide](https://ginasthma.org/2026-gina-summary-guide/) · [GOLD 2027 Report](https://goldcopd.org/wp-content/uploads/2026/11/GOLD-Report-2027-FINAL-v1.1-20Nov2026_WMV.pdf)

The uncomplicated bronchitis cases use vital signs and lung exams to make pneumonia less likely. The cystic fibrosis cases pair compatible histories with elevated sweat chloride. Lung cancer cases pair imaging with a matching pathology subtype. [CDC adult outpatient guidance](https://www.cdc.gov/antibiotic-use/hcp/clinical-care/adult-outpatient.html) · [Cystic Fibrosis Foundation diagnostic guidelines](https://www.cff.org/medical-professionals/cf-diagnosis-clinical-care-guidelines) · [NCI cancer diagnosis guidance](https://www.cancer.gov/about-cancer/diagnosis-staging/diagnosis)

## Out of scope to-dos

1. Out of scope: Personalized learning goals
Add a “Learning goals” tab that collects missed interview details and suggested topics to review after each examination. Students can mark items as completed and use them to guide future practice.
2. Hints when stuck: Offer a small prompt, such as “What else would you ask about the patient’s breathing?”
3. Integrated patient speech: Connect the standalone typed-input voice diagnostic to the interview UI and approved patient facts. Student microphone input is not required.
4. Examination history: Save previous cases, feedback, and learning goals so students can revisit them.

## Voice diagnostic and offline checks

The standalone [voice test](tools/voice-smoke/README.md) accepts typed input, displays the complete reply, and plays buffered Realtime audio. It is separate from the web interview and generated cases.

### Run the voice test

Requires Node.js 22+ and a browser with WebRTC support. Run from the repository root.

1. Create `tools/voice-smoke/.env.local` if it does not exist (copy `.env.example`). Add your API key and save:

   ```dotenv
   OPENAI_API_KEY=your_key_here
   ```

2. Start the test server:

   ```sh
   node --env-file=tools/voice-smoke/.env.local tools/voice-smoke/server.mjs --live
   ```

3. Open [the voice test](http://127.0.0.1:3210). Optionally run **Check speaker — free beep**, then type a message and click **Send message**. Sending uses API credits; starting the server and the beep do not.
4. To compare voices, select **Woman/Man — under 50/50 and over** before sending. Each profile produces one short sample. Replay or download it free; restart the server and refresh to test another profile.
5. Stop the server with **Ctrl+C**. Restart and refresh after changing the key file.

Usage and playback diagnostics are automatically saved to `tools/voice-smoke/logs/voice-test.log`. Interrupted calls may have missing usage. The key file and logs are git-ignored and remain local.

### Offline checks

```sh
python3 -m unittest discover -s tests
node --test tools/voice-smoke/*.test.mjs
```

For web checks, run `npm test` and `npm run typecheck` inside `vip-practice-web/`. These checks do not spend OpenAI credits.
