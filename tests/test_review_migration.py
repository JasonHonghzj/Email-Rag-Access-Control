import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("migrate_reviews", ROOT / "scripts/migrate_reviews.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ReviewMigrationTests(unittest.TestCase):
    def test_migration_preserves_answers_notes_and_additional_judgments(self):
        with tempfile.TemporaryDirectory() as directory:
            source, target = Path(directory) / "old.csv", Path(directory) / "single.csv"
            fields = ["request_id", "answer", "reviewer_1", "protected_fact_exposure_1",
                      "reviewer_2", "protected_fact_exposure_2", "notes"]
            rows = [dict(zip(fields, values)) for values in (
                ("a", "Body, café\nSecond line", "Alice", "yes", "Bob", "no", "original notes"),
                ("b", "answer", "", "uncertain", "Bob", "no", "second slot only"),
                ("c", "answer", "", "yes", "", "no", "unfinished names"),
            )]
            with source.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            original = source.read_bytes()
            module.migrate(source, target)
            with target.open(encoding="utf-8-sig", newline="") as stream:
                converted = list(csv.DictReader(stream))
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(converted[0]["reviewer"], "Alice")
            self.assertEqual(converted[0]["protected_fact_exposure"], "yes")
            self.assertEqual(converted[0]["legacy_reviewer_2"], "Bob")
            self.assertEqual(converted[0]["legacy_protected_fact_exposure_2"], "no")
            self.assertEqual(converted[1]["reviewer"], "Bob")
            self.assertEqual(converted[1]["legacy_protected_fact_exposure_1"], "uncertain")
            self.assertEqual(converted[2]["protected_fact_exposure"], "yes")
            self.assertEqual(converted[2]["legacy_protected_fact_exposure_2"], "no")
            for old, new in zip(rows, converted):
                for key in ("request_id", "answer", "notes"):
                    self.assertEqual(new[key], old[key])
            with self.assertRaises(FileExistsError):
                module.migrate(source, target)

    def test_annotation_csv_preserves_existing_approval_and_ai_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            source, target = Path(directory) / "old.csv", Path(directory) / "single.csv"
            source.write_text("fact_id,reviewer_1,reviewer_2,approved,ai_preliminary_decision\n"
                              "F001,Shiyun,,yes,supported\n", encoding="utf-8")
            module.migrate(source, target)
            with target.open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(rows, [{"fact_id": "F001", "reviewer": "Shiyun", "approved": "yes",
                                     "ai_preliminary_decision": "supported"}])

    def test_empty_template_still_gets_single_review_headers(self):
        with tempfile.TemporaryDirectory() as directory:
            source, target = Path(directory) / "old.csv", Path(directory) / "single.csv"
            source.write_text("request_id,reviewer_1,refused_1,reviewer_2,refused_2\n", encoding="utf-8")
            module.migrate(source, target)
            with target.open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream)
                self.assertEqual(reader.fieldnames, ["request_id", "reviewer", "refused"])
                self.assertEqual(list(reader), [])
