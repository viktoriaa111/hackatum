import csv
import tempfile
import unittest
from pathlib import Path

from pulmonology_ds_creation.record_export import build_patient_records


class PatientRecordsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.csv_dir = Path(temporary.name)
        self.assessments = [{"id": "p1", "encounter_id": "index"}]
        self.write("patients", "Id,BIRTHDATE,FIRST,MIDDLE,LAST,RACE,ETHNICITY,MARITAL", [
            ("p1", "1984-10-01", "Clara", "M.", "Baker", "white", "nonhispanic", "M"),
            ("p2", "1993-08-13", "Morgan", "", "Fisher", "", "", ""),
        ])
        self.write("encounters", "Id,START,STOP,PATIENT,ENCOUNTERCLASS,PROVIDER,CODE,DESCRIPTION,REASONCODE,REASONDESCRIPTION", [
            ("index", "2026-05-12T11:30:00+01:00", "2026-05-12T11:00:00Z", "p1", "outpatient", "dr", "visit", "Consultation", "123", "Cough"),
            ("past", "2026-02-12T10:30:00Z", "2026-02-12T11:00:00Z", "p1", "wellness", "", "", "", "", ""),
            ("future", "2026-05-13T11:00:00Z", "2026-05-13T12:00:00Z", "p1", "wellness", "", "", "", "", ""),
            ("unrelated", "2026-05-12T11:00:00Z", "2026-05-12T12:00:00Z", "p2", "wellness", "", "", "", "", ""),
        ])

    def write(self, table, fields, rows):
        with (self.csv_dir / f"{table}.csv").open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.writer(stream)
            writer.writerow(fields.split(","))
            writer.writerows(rows)

    def build(self):
        records = build_patient_records(self.csv_dir, self.assessments)
        self.assertEqual(set(records), {"p1"})
        return records["p1"]

    def test_demographics_and_matched_provider_details(self):
        self.write("providers", "Id,NAME,SPECIALITY", [("dr", "Dr. Smith", "Pulmonary disease")])

        record = self.build()
        self.assertEqual(record["demographics"], {
            "birth_date": "1984-10-01", "full_name": "Clara M. Baker", "race": "white",
            "ethnicity": "nonhispanic", "marital_status": "married",
        })
        self.assertEqual(record["index_encounter_id"], "index")
        self.assertEqual([visit["id"] for visit in record["encounters"]], ["past", "index"])
        self.assertEqual(record["encounters"][-1], {
            "id": "index", "start": "2026-05-12T10:30:00Z", "stop": "2026-05-12T11:00:00Z",
            "type": "outpatient", "code": "visit", "description": "Consultation",
            "provider": {"id": "dr", "name": "Dr. Smith", "specialty": "Pulmonary disease"},
            "reason": {"code": "123", "description": "Cough"},
        })
        self.assertEqual(record["allergies"], [])
        self.assertEqual(record["medications"], [])

    def test_records_reference_same_patient_and_preserve_available_clinical_details(self):
        self.write("conditions", "START,STOP,PATIENT,ENCOUNTER,SYSTEM,CODE,DESCRIPTION", [
            ("2026-05-12", "2026-05-20", "p1", "index", "SNOMED-CT", "asthma", "Asthma"),
            ("2026-02-12", "2026-02-22", "p1", "past", "SNOMED-CT", "cold", "Common cold"),
            ("2026-05-13", "", "p1", "future", "SNOMED-CT", "future", "Future condition"),
            ("2026-05-12", "", "p2", "index", "SNOMED-CT", "p2", "Other patient's condition"),
            ("2026-05-12", "", "p1", "unrelated", "SNOMED-CT", "other", "Other patient's encounter"),
        ])
        self.write("medications", "START,STOP,PATIENT,ENCOUNTER,CODE,DESCRIPTION,REASONCODE,REASONDESCRIPTION", [
            ("2026-02-12T10:40:00Z", "2026-02-19T00:00:00Z", "p1", "past", "med", "Pre-visit prescription", "cold", "Common cold"),
            ("2026-05-12T11:05:00Z", "", "p1", "index", "late", "After encounter end", "", ""),
        ])
        self.write("procedures", "DATE,PATIENT,ENCOUNTER,CODE,DESCRIPTION", [
            ("2026-05-12T10:45:00Z", "p1", "index", "spiro", "Spirometry"),
        ])
        self.write("careplans", "Id,START,STOP,PATIENT,ENCOUNTER,CODE,DESCRIPTION", [
            ("plan", "2026-02-12", "", "p1", "past", "plan-code", "Care plan"),
        ])
        self.write("devices", "START,STOP,PATIENT,ENCOUNTER,CODE,DESCRIPTION,UDI", [
            ("2026-05-12T10:50:00Z", "2026-05-12T10:55:00Z", "p1", "index", "device", "Device", "udi-1"),
        ])
        self.write("supplies", "DATE,PATIENT,ENCOUNTER,CODE,DESCRIPTION,QUANTITY", [
            ("2026-05-12", "p1", "index", "sup", "Supply", "2.0"),
        ])
        self.write("allergies", "START,STOP,PATIENT,ENCOUNTER,CODE,SYSTEM,DESCRIPTION,TYPE,CATEGORY,REACTION1,DESCRIPTION1,SEVERITY1,REACTION2,DESCRIPTION2,SEVERITY2", [
            ("2026-02-12", "", "p1", "past", "dust", "SNOMED-CT", "Dust", "allergy", "environment", "reaction", "Sneezing", "MILD", "", "", ""),
        ])
        self.write("immunizations", "DATE,PATIENT,ENCOUNTER,CODE,DESCRIPTION", [
            ("2026-02-12T10:45:00Z", "p1", "past", "140", "Influenza"),
        ])

        record = self.build()
        self.assertEqual([(row["code"], row["start"], row["stop"]) for row in record["conditions"]], [
            ("cold", "2026-02-12", "2026-02-22"), ("asthma", "2026-05-12", None),
        ])
        self.assertEqual(record["medications"], [{
            "encounter_id": "past", "system": "RxNorm", "code": "med", "description": "Pre-visit prescription",
            "start": "2026-02-12T10:40:00Z", "stop": "2026-02-19T00:00:00Z",
            "reason": {"code": "cold", "description": "Common cold"},
        }])
        self.assertEqual(record["procedures"][0]["start"], "2026-05-12T10:45:00Z")
        self.assertEqual(record["care_plans"][0]["id"], "plan")
        self.assertEqual(record["devices"][0]["udi"], "udi-1")
        self.assertEqual(record["devices"][0]["stop"], "2026-05-12T10:55:00Z")
        self.assertEqual(record["supplies"][0]["quantity"], 2)
        self.assertEqual(record["allergies"][0]["type"], "allergy")
        self.assertEqual(record["allergies"][0]["reactions"], [
            {"code": "reaction", "description": "Sneezing", "severity": "MILD"},
        ])
        self.assertEqual(record["immunizations"][0]["date"], "2026-02-12T10:45:00Z")

    def test_unknown_visit_end_keeps_same_date_events_from_index_visit(self):
        self.write("encounters", "Id,START,STOP,PATIENT", [
            ("index", "2026-05-12T10:30:00Z", "", "p1"),
            ("later", "2026-05-12T13:00:00Z", "", "p1"),
        ])
        self.write("procedures", "START,PATIENT,ENCOUNTER,CODE,DESCRIPTION", [
            ("2026-05-12T10:45:00Z", "p1", "index", "spiro", "Spirometry"),
            ("2026-05-12T13:15:00Z", "p1", "later", "later", "Later appointment"),
            ("2026-05-13T10:45:00Z", "p1", "index", "wrong", "Procedure dated after index visit"),
        ])

        record = self.build()
        self.assertIsNone(record["encounters"][0]["stop"])
        self.assertEqual([item["code"] for item in record["procedures"]], ["spiro"])


if __name__ == "__main__":
    unittest.main()
