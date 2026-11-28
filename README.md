# Pulmonology interview cases

Practice interviewing synthetic patients and interpreting the findings for each case. The expanded cohort contains five adults each with asthma, COPD, acute bronchitis, cystic fibrosis, or lung cancer.

## Repository map

| Path | Purpose |
| --- | --- |
| `vip-practice-web/` | Browser demo; currently uses hardcoded patient replies |
| `synthea.py` | CLI for cohort generation, filtering, and case inspection |
| `pulmonology/` | Authored scenarios, Synthea module construction, and evidence validation |
| `tests/` | Python tests for data preparation |
| `tools/voice-smoke/` | Standalone one-turn voice diagnostic with offline checks |
| `data/` | Generated local datasets, excluded from Git |
| `PROJECT_CONTEXT.md` | Product intent, implementation status, and open decisions |
| `AGENTS.md` | Shared rules for coding agents |

The generated cases are not yet connected to the browser demo. See the
[voice test instructions](tools/voice-smoke/README.md) for the separate API diagnostic.

## Offline checks

From the repository root:

```sh
python3 -m unittest discover -s tests
node --test tools/voice-smoke/server.test.mjs
```

For frontend checks, run `npm test` and `npm run typecheck` inside
`vip-practice-web/` after installing its dependencies. These checks do not use OpenAI credits.

## Start the web app

From the repository root, run these commands with Node.js 22 or later.

```sh
cd vip-practice-web
npm install
npm run dev
```

## Inspect a generated cohort

From the repository root, use Python 3.9 or later to list patient IDs, ages, and genders in the workspace cohort. On a fresh checkout, generate the cohort first and pass its output directory with `--data-dir` if you choose a custom path.

```powershell
python synthea.py cohort
```

Replace `PATIENT_ID` with an ID from the list. The patient view contains the interview history. The CLI chart opens the full workup, so a facilitator or app can share individual findings as the student requests them.

```powershell
python synthea.py case --patient PATIENT_ID
python synthea.py case --patient PATIENT_ID --view chart
```

Use the assessment view to review the diagnosis and supporting findings after the student gives their assessment.

```powershell
python synthea.py case --patient PATIENT_ID --view assessment
```

## Generate a fresh cohort

Install Java 17 or later and place the official `synthea-with-dependencies.jar` in the repository root. [Synthea setup and download](https://github.com/synthetichealth/synthea/wiki/Basic-Setup-and-Running)

```powershell
python synthea.py generate --jar ./synthea-with-dependencies.jar --data-dir ./data/pulmonology-new
python synthea.py cohort --data-dir ./data/pulmonology-new
```

Generation defaults to `data/pulmonology-expanded`. Choose a new output directory for a rerun. Pass the same `--data-dir` to `case` to open the regenerated records. If Java is installed outside your `PATH`, pass `--java PATH` with the path to the executable.

Each output folder contains `patients.json` with the interview histories and `assessment.json` with the chart findings and answer key. The chart view removes the assigned diagnosis and displays the available findings. Synthea writes raw CSV files to a temporary directory during generation.

## Filter a Synthea CSV sample

Point the filter at a directory containing the Synthea `conditions.csv` file. It lists matching diagnosis codes with patient and encounter IDs, including historical encounters for resolved conditions such as acute bronchitis.

```powershell
python synthea.py filter --data-dir PATH_TO_SYNTHEA_CSV
```

Raw sample matches identify candidate records. The teaching generator uses custom Synthea modules to provide the six interview fields and the evidence required for each teaching case.

## How the cases are built

Each diagnosis runs in a separate custom module with a fixed seed and reference date. Synthea evaluates authored teaching scenarios and emits the interview history and chart findings as observations. The exporter checks that the history and required findings belong to the same patient and diagnostic visit.

| Diagnosis | History emphasizes | Findings in the chart |
| --- | --- | --- |
| Asthma | Variable symptoms and triggers | Paired spirometry with bronchodilator response |
| COPD | Persistent or progressive symptoms and exposure history | Paired spirometry showing persistent obstruction |
| Acute bronchitis | Recent cough, course, and associated symptoms | Vital signs and lung exam |
| Cystic fibrosis | Recurrent respiratory symptoms and relevant nutritional, sinus, or family history | Sweat chloride result |
| Lung cancer | Persistent symptoms or a prior imaging finding, plus relevant exposures | Chest CT and biopsy pathology |

The six interview history fields are shared across diagnoses. Asthma and COPD records use the existing `spirometry` structure. The other records use `clinical_results`. For lung cancer, the interview app can reveal the CT first and the pathology when the student requests the biopsy result.

The asthma cases combine a history of variable respiratory symptoms with an FEV₁ increase of at least 12% and 0.20 L after bronchodilation. The COPD cases combine a compatible history with a post-bronchodilator FEV₁/FVC below 0.60. GOLD's diagnostic spirometry criterion is a ratio below 0.70 after bronchodilation. [GINA 2026 Summary Guide](https://ginasthma.org/2026-gina-summary-guide/) · [GOLD 2027 Report](https://goldcopd.org/wp-content/uploads/2026/11/GOLD-Report-2027-FINAL-v1.1-20Nov2026_WMV.pdf)

The uncomplicated bronchitis cases use vital signs and lung exams to make pneumonia less likely. The cystic fibrosis cases pair compatible histories with elevated sweat chloride. Lung cancer cases pair imaging with a matching pathology subtype. [CDC adult outpatient guidance](https://www.cdc.gov/antibiotic-use/hcp/clinical-care/adult-outpatient.html) · [Cystic Fibrosis Foundation diagnostic guidelines](https://www.cff.org/medical-professionals/cf-diagnosis-clinical-care-guidelines) · [NCI cancer diagnosis guidance](https://www.cancer.gov/about-cancer/diagnosis-staging/diagnosis)

## Out of scope to-dos

1. Out of scope: Personalized learning goals
Add a “Learning goals” tab that collects missed interview details and suggested topics to review after each examination. Students can mark items as completed and use them to guide future practice.
2. Hints when stuck: Offer a small prompt, such as “What else would you ask about the patient’s breathing?”
3. Integrated voice conversations: A standalone diagnostic exists in `tools/voice-smoke/`; integrating voice into the interview UI remains pending. Customer priority is low response latency.
4. Examination history: Save previous cases, feedback, and learning goals so students can revisit them.
