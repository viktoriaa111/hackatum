# hackatum

## Start the web app
```sh
npm install
npm run dev
```

## Download the Synthea records

From the repository root, run these commands with Python 3.9 or later. The script uses Python's standard library.

```sh
python synthea.py download
python synthea.py inspect
```

`download` fetches the official pre-generated CSV archive, extracts it to `data/synthea/`, and reuses the local dataset on later runs. `inspect` shows the row count for each CSV and lists the first five patients with their IDs and demographics.

If the script has no network access, download the latest CSV ZIP and import it locally. [Official Synthea downloads](https://synthetichealth.github.io/downloads.html)

```sh
python synthea.py download --archive "path/to/synthea-csv.zip"
```

Both commands accept `--data-dir PATH` after the subcommand. Use a new folder when importing a different sample.

## Check one patient's record

Copy an ID from the patient list and replace `PATIENT_ID` in this command.

```sh
python synthea.py inspect --patient PATIENT_ID --limit 5
```

This shows the patient's demographics, matching row counts, and up to five example rows per linked CSV. Look at `encounters.csv` for visit dates, `conditions.csv` for diagnoses, `medications.csv` for prescriptions, and `observations.csv` for measurements or social history when recorded.

To check the source rows yourself in PowerShell, match `patients.csv`'s `Id` with the `PATIENT` field in the clinical CSVs. `ENCOUNTER` links a clinical row to the matching `Id` in `encounters.csv`.

```powershell
$patientId = 'PASTE_PATIENT_ID_HERE'
Import-Csv data/synthea/patients.csv | Where-Object { $_.Id -eq $patientId }
Import-Csv data/synthea/conditions.csv |
    Where-Object { $_.PATIENT -eq $patientId } |
    Select-Object START, STOP, DESCRIPTION, ENCOUNTER
```

The data dictionary explains the CSV field names and relationships. [Synthea CSV data dictionary](https://github.com/synthetichealth/synthea/wiki/CSV-File-Data-Dictionary)

## Out of scope to-dos
1. Out of scope: Personalized learning goals
Add a “Learning goals” tab that collects missed interview details and suggested topics to review after each examination. Students can mark items as completed and use them to guide future practice.
2. Hints when stuck: Offer a small prompt, such as “What else would you ask about the patient’s breathing?”
3. Voice conversations: Let students speak with the virtual patient to practice a more natural consultation.
4. Examination history: Save previous cases, feedback, and learning goals so students can revisit them.
