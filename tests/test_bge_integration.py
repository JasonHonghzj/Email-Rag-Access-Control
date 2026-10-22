"""Opt-in real-model checks; requires the BGE model to be cached locally."""

import math
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


@unittest.skipUnless(os.environ.get("EMAIL_RAG_TEST_BGE") == "1", "Set EMAIL_RAG_TEST_BGE=1 for cached real-model tests")
class BGEIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Integration checks never download models or call a generation API.
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        from email_rag.config import Config
        from email_rag.retrieval import BGE
        config = Config.load(ROOT / "configs/bge-demo.json")
        cls.backend = BGE(config.raw["retrieval"], config.path.parent)

    def test_long_wordpiece_boundaries_preserve_source_and_fit(self):
        text = " ".join(["internationalization counterrevolutionaries organizationally uncharacteristically"] * 600)
        chunks = self.backend.split(text)
        self.assertGreater(len(chunks), 1)
        self.assertLessEqual(max(count for _, count in chunks), 384)
        self.assertEqual(re.sub(r"\s+", "", "".join(piece for piece, _ in chunks)),
                         re.sub(r"\s+", "", text))
        vectors = self.backend.encode([chunks[0][0], chunks[-1][0]])
        self.assertEqual(len(vectors), 2)
        self.assertEqual(len(vectors[0]), 384)

    def test_document_and_query_vectors_are_normalized(self):
        for query in (False, True):
            vector = self.backend.encode(["When is the project review?"], query=query)[0]
            self.assertEqual(len(vector), 384)
            self.assertAlmostEqual(math.sqrt(sum(x * x for x in vector)), 1.0, places=5)


if __name__ == "__main__":
    unittest.main()
