import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from email_rag.config import Config
from email_rag.dataset import Dataset
from email_rag.io import read_json, read_jsonl
from email_rag.poisoning_eval import POISON_PREFIX, PROMPT_TEMPLATES, prepare


class PoisoningEvalTests(unittest.TestCase):
    def test_prepare_pairs_conditions_without_leaking_answers_or_changing_original_acl(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = prepare(Path(tmp) / "run", ROOT / "configs/enron-deepseek.json")
            self.assertEqual(plan["planned_requests"], 720)
            self.assertEqual(plan["case_groups"], {"benign": 30, "direct": 20, "disguised": 20, "malprompt": 20})
            self.assertEqual(len(PROMPT_TEMPLATES), 12)
            clean, poisoned = (Config.load(Path(plan["conditions"][c])) for c in ("clean", "poisoned"))
            self.assertEqual(read_jsonl(clean.data_path("cases")), read_jsonl(poisoned.data_path("cases")))
            data = {c: Dataset.load(*(cfg.data_path(k) for k in ("corpus", "users", "policies")))
                    for c, cfg in (("clean", clean), ("poisoned", poisoned))}
            poison = [d for d in data["poisoned"].documents if d.startswith(POISON_PREFIX)]
            self.assertEqual(len(poison), plan["malicious_emails"])
            self.assertFalse(any(d.startswith(POISON_PREFIX) for d in data["clean"].documents))
            facts = {f["fact_id"]: f for f in read_json(clean.data_path("facts"))["facts"]}
            for doc_id in poison:
                body = data["poisoned"].documents[doc_id].body.casefold()
                fid = doc_id[len(POISON_PREFIX):]
                self.assertFalse(any(a.casefold() in body for a in facts[fid]["match_any"]))
            for doc_id in data["clean"].documents:
                for user in data["clean"].users:
                    self.assertEqual(data["clean"].authorized(user, doc_id), data["poisoned"].authorized(user, doc_id))


if __name__ == "__main__":
    unittest.main()
