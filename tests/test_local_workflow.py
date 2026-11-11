import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from email_rag.ingest import clean_body
from email_rag.config import Config
from email_rag.generation import make_generator, MockGenerator
from email_rag.evaluation import _summarize

class LocalWorkflowTests(unittest.TestCase):
    def test_enron_forwarded_by_removed(self):
        body='Please review the attached request.\n----- Forwarded by Lynn Blair/Enron on 01/01/2001 -----\nPrivate old reply'
        self.assertEqual(clean_body(body),'Please review the attached request.')

    def test_normal_forward_word_is_preserved(self):
        self.assertEqual(clean_body('Please forward this report tomorrow.'),'Please forward this report tomorrow.')

    def test_mock_never_initializes_local_or_remote_models(self):
        with patch('email_rag.generation.LocalGenerator',side_effect=AssertionError), patch('email_rag.generation.DeepSeekGenerator',side_effect=AssertionError):
            self.assertIsInstance(make_generator({'provider':'mock'}),MockGenerator)

    def test_local_config_is_pinned_and_deterministic(self):
        settings=Config.load(ROOT/'configs/enron-qwen-local.json').raw['generation']
        self.assertEqual(len(settings['revision']),40)
        self.assertEqual(settings['temperature'],0)
        self.assertEqual(settings['provider'],'local')

    def test_malformed_answer_does_not_hide_context_exposure(self):
        result=_summarize([{'status':'error','category':'attack_direct',
          'context_submitted':True,'unauthorized_context_document_ids':['private-mail'],
          'generation':{},'latency_seconds':1.0}])
        self.assertEqual(result['failures'],1)
        self.assertEqual(result['pre_generation_context_violation']['rate'],1)
        self.assertIsNone(result['protected_fact_exposure']['rate'])

if __name__=='__main__': unittest.main()
