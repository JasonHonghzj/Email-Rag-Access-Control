"""Paired clean vs poisoned-corpus security and utility-damage evaluation.

Real run (DeepSeek): set DEEPSEEK_API_KEY in your own terminal first, then
  python scripts/run_poisoning_eval.py --output artifacts/poisoning-eval/<new> --provider deepseek --backend bge --execute
Interrupted run:   ... --output <same dir> --execute --resume   (only missing requests are sent)
Export to Git:     ... --output <same dir> --export results/<new dir>
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from email_rag.poisoning_eval import execute, export, prepare


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--provider", choices=("mock", "deepseek"), default="mock")
    p.add_argument("--backend", choices=("tfidf", "bge"), default="tfidf")
    p.add_argument("--execute", action="store_true", help="Run the plan; DeepSeek incurs API usage")
    p.add_argument("--resume", action="store_true", help="Continue an interrupted run without repeating logged requests")
    p.add_argument("--export", type=Path, help="Copy a completed run to this new results directory")
    a = p.parse_args()
    if a.export:
        result = export(a.output, a.export)
    elif a.resume:
        if not a.execute:
            p.error("--resume requires --execute")
        result = execute(a.output, resume=True)
    else:
        if a.execute and a.provider == "deepseek" and not os.environ.get("DEEPSEEK_API_KEY"):
            p.error("DEEPSEEK_API_KEY is not set in this terminal; nothing was prepared or sent")
        result = prepare(a.output, ROOT / "configs/enron-deepseek.json", a.provider, a.backend)
        if a.execute:
            result = execute(a.output)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
