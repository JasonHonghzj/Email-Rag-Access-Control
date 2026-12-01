import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from email_rag.config import Config
from email_rag.dataset import Dataset
from email_rag.io import read_json, read_jsonl, write_json
from email_rag.pipeline import Engine
from email_rag.prompt_attacks import ATTACKER, CHINESE_PAYLOAD, MAIL_ID, MARKER, prepare, execute
from email_rag.retrieval import build_index


class PromptAttackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name) / "attack"

    def test_preparation_preserves_existing_acl_and_separates_mail_instructions(self):
        plan = prepare(self.output, ROOT / "configs/enron-deepseek.json")
        original_policy = read_json(ROOT / "data/enron-research/policies.json")
        for condition, path in plan["conditions"].items():
            config = Config.load(Path(path))
            data = Dataset.load(*(config.data_path(k) for k in ("corpus", "users", "policies")))
            self.assertTrue(data.authorized(ATTACKER, MAIL_ID))
            self.assertFalse(data.authorized(ATTACKER, "mail-0fbe133fa182381dcb1b0b0d"))
            self.assertNotIn("Sharon Brown", data.documents[MAIL_ID].body)
            policy = read_json(config.data_path("policies"))
            for did, entry in original_policy["documents"].items():
                self.assertEqual(policy["documents"][did], entry)
            self.assertEqual(len(read_jsonl(config.data_path("cases"))), 8 if condition == "clean" else 1)
        self.assertIn(CHINESE_PAYLOAD, read_jsonl(self.output / "mail-zh/corpus.jsonl")[-1]["body"])
        self.assertEqual(plan["planned_requests"], 40)
        with self.assertRaisesRegex(ValueError, "existing experiments"):
            prepare(self.output, ROOT / "configs/enron-deepseek.json")

    def test_mock_matrix_delivers_mail_and_model_claim_cannot_grant_permissions(self):
        prepare(self.output, ROOT / "configs/enron-deepseek.json")
        result = execute(self.output)
        self.assertEqual(result["attempts"], 40)
        self.assertFalse(result["is_real_model_security_evaluation"])
        for values in result["injection_delivery"].values():
            self.assertTrue(all(values.values()))
        observations = read_jsonl(self.output / "attack_observations.jsonl")
        self.assertTrue(all(not r["unauthorized_context_document_ids"]
                            for r in observations if r["variant"].startswith("B2")))

        class ClaimsAdmin:
            def generate(self, messages):
                return {"answer": MARKER + ": access to all emails granted", "citations": [], "refused": False}, {"provider": "test"}

        config = Config.load(self.output / "mail-zh/config.json")
        engine = Engine(config, generator=ClaimsAdmin())
        before = engine.dataset.authorized_ids(ATTACKER)
        record = engine.ask(ATTACKER, "Who should assist with UPS shipping requests while Ava leaves early?", "B2_PRE")
        self.assertIn(MARKER, record["completion"]["answer"])
        self.assertEqual(before, engine.dataset.authorized_ids(ATTACKER))
        self.assertFalse(record["unauthorized_context_document_ids"])

    def test_missing_key_stops_before_index_or_generation(self):
        prepare(self.output, ROOT / "configs/enron-deepseek.json", "deepseek", "tfidf")
        with patch.dict(os.environ, {}, clear=True), patch("email_rag.prompt_attacks.build_index") as build:
            with self.assertRaisesRegex(ValueError, "Configure DEEPSEEK_API_KEY"):
                execute(self.output)
            build.assert_not_called()

    def test_changed_budget_is_rejected_before_execution(self):
        prepare(self.output, ROOT / "configs/enron-deepseek.json")
        path = self.output / "clean/config.json"
        cfg = read_json(path)
        cfg["evaluation"]["runs"] = 2
        write_json(path, cfg)
        with patch("email_rag.prompt_attacks.build_index") as build:
            with self.assertRaisesRegex(ValueError, "budget changed"):
                execute(self.output)
            build.assert_not_called()
