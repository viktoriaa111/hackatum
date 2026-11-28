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
python -m pulmonology_ds_creation generate 10
```

The number is the patient count **per disease**. This example creates 50 cases. Each completed run publishes to a new `data/pulmonology-run-*` directory. Use `--seed` to vary the reproducible sample. Use `--data-dir` for a named output location, `--jar` for a JAR elsewhere, or `--java` for a specific Java installation.

## Inspect the dataset

```powershell
python -m pulmonology_ds_creation cohort
python -m pulmonology_ds_creation case --patient PATIENT_ID
python -m pulmonology_ds_creation case --patient PATIENT_ID --topic symptom_history
python -m pulmonology_ds_creation case --patient PATIENT_ID --topic symptom_history --difficulty hard
python -m pulmonology_ds_creation case --patient PATIENT_ID --view chart
python -m pulmonology_ds_creation case --patient PATIENT_ID --test spirometry
python -m pulmonology_ds_creation case --patient PATIENT_ID --view assessment
```

Copy an ID from `cohort`. The commands open the latest completed timestamped run by default. Pass `--data-dir` to inspect a named output folder. Use `--topic` to read the opening answer and clinical follow-up answers for one interview topic. New cases have at least two accurate answers in each of `symptom_history`, `triggers`, `daily_impact`, `exposure_history`, and `associated_symptoms`.

The base interview history is saved in `patients.json` and is available in both modes. New runs also write `hard_context.json` with four Hard-only replies per topic. These model how a patient might answer with a vague recollection, everyday explanation, or personal guess and leave out the clinical detail. Use `--difficulty hard` to inspect `hard_only_answers` and `hard_only_clarifications`. Each clarification pairs a reply with a question and an accurate answer copied from the same patient's shared history. Generate a fresh cohort to use the expanded histories and clarification pairs.

The chart and answer key are saved in `assessment.json`. Use `--test` to reveal a single requested finding, such as `chest_ct` or `lung_pathology`. The web demo currently uses its scripted case.

## Filter a Synthea CSV sample

Point the filter at a directory containing the Synthea `conditions.csv` file. It lists matching diagnosis codes with patient and encounter IDs, including historical encounters for resolved conditions such as acute bronchitis.

```powershell
python -m pulmonology_ds_creation filter --data-dir PATH_TO_SYNTHEA_CSV
```

Raw sample matches identify candidate records. The teaching generator uses custom Synthea modules to provide the six interview fields and the evidence required for each teaching case.

## How the cases are built

The generator samples distinct histories from compatible choices for symptoms, timing, triggers, exposures, and impact on daily life. Cough, breathlessness, and triggers can appear across diagnoses. The diagnostic reasoning comes from combining the history and requested test results. Each selected history is assigned to one patient in a separate custom Synthea run per disease. Synthea emits the history and chart observations, and the exporter checks the patient, encounter, panel completeness, and history uniqueness.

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
3. Voice conversations: Let students speak with the virtual patient to practice a more natural consultation.
4. Examination history: Save previous cases, feedback, and learning goals so students can revisit them.

## Voice diagnostic and offline checks

The standalone [voice test](tools/voice-smoke/README.md) accepts typed input, displays the complete reply, and plays buffered Realtime audio. It is separate from the web interview and generated cases.

```sh
python3 -m unittest discover -s tests
node --test tools/voice-smoke/*.test.mjs
```

For web checks, run `npm test` and `npm run typecheck` inside `vip-practice-web/`. These checks do not spend OpenAI credits.
