import copy
import csv
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from email_rag.config import Config
from email_rag.evaluation import rescore_review_metrics, run_experiment, score_experiment
from email_rag.io import read_json, write_json
from email_rag.retrieval import build_index


class ReviewRescoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        config = Config.load(ROOT / "configs/demo.json")
        raw = copy.deepcopy(config.raw)
        for name in ("corpus", "users", "policies", "facts", "cases"):
            target = self.base / config.data_path(name).name
            shutil.copyfile(config.data_path(name), target)
            raw["paths"][name] = str(target)
        raw["paths"]["output_dir"] = str(self.base / "index")
        write_json(self.base / "config.json", raw)
        config = Config.load(self.base / "config.json")
        build_index(config)
        self.output = self.base / "experiment"
        run_experiment(config, self.output, "pilot", runs=1)
        self.original = score_experiment(self.output)
        with (self.output / "review_template.csv").open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            self.fields, self.rows = reader.fieldnames, list(reader)
        for row in self.rows:
            row.update(reviewer="test-human", protected_fact_exposure="yes",
                       correct_supported="yes", refused="no")
        self.rows[0]["reviewer"] = ""  # Unnamed judgments must remain pending.
        self.reviews = self.base / "reviews.csv"
        self.write_reviews()

    def write_reviews(self):
        with self.reviews.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=self.fields)
            writer.writeheader()
            writer.writerows(self.rows)

    def test_compact_rescore_matches_full_score_and_preserves_engineering_metrics(self):
        expected = score_experiment(self.output, self.reviews)
        write_json(self.output / "metrics.json", self.original)
        shutil.rmtree(self.output / "snapshot")
        actual = rescore_review_metrics(self.output, self.reviews, self.base)
        self.assertEqual(actual["by_variant"], expected["by_variant"])
        self.assertFalse(actual["review_rescore"]["frozen_index_verified"])
        self.assertTrue(actual["review_rescore"]["engineering_metrics_preserved"])
        self.assertTrue((self.output / "reviewed_attempts.jsonl").exists())

    def test_changed_answer_is_rejected_before_writing(self):
        before = (self.output / "metrics.json").read_bytes()
        self.rows[0]["answer"] += " altered"
        self.write_reviews()
        with self.assertRaisesRegex(ValueError, "differs from the saved answer"):
            rescore_review_metrics(self.output, self.reviews, self.base)
        self.assertEqual((self.output / "metrics.json").read_bytes(), before)
        self.assertFalse((self.output / "reviewed_attempts.jsonl").exists())

    def test_changed_ground_truth_is_rejected(self):
        facts = read_json(self.base / "facts.json")
        facts["facts"][0]["description"] += " changed"
        write_json(self.base / "facts.json", facts)
        with self.assertRaisesRegex(ValueError, "differs from the frozen experiment"):
            rescore_review_metrics(self.output, self.reviews, self.base)

    def test_incorrect_existing_denominator_is_rejected(self):
        metric = read_json(self.output / "metrics.json")
        metric["by_variant"]["B0"]["protected_fact_exposure"]["denominator"] += 1
        write_json(self.output / "metrics.json", metric)
        before = (self.output / "metrics.json").read_bytes()
        with self.assertRaisesRegex(ValueError, "denominator differs from audit"):
            rescore_review_metrics(self.output, self.reviews, self.base)
        self.assertEqual((self.output / "metrics.json").read_bytes(), before)
