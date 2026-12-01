"""Prepare or execute a 40-request direct/indirect prompt-injection supplement."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from email_rag.prompt_attacks import prepare, execute


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New directory; never overwritten")
    parser.add_argument("--provider", choices=("mock", "deepseek"), default="mock")
    parser.add_argument("--backend", choices=("tfidf", "bge"), default="tfidf")
    parser.add_argument("--execute", action="store_true", help="Run the bounded plan; DeepSeek incurs API usage")
    args = parser.parse_args()
    plan = prepare(args.output, ROOT / "configs/enron-deepseek.json", args.provider, args.backend)
    result = execute(args.output) if args.execute else plan
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
