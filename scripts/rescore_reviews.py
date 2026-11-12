"""Refresh human-review metrics in a compact archive without rerunning models."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from email_rag.evaluation import rescore_review_metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, required=True)
    parser.add_argument("--reviews", type=Path, required=True)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data/enron-research",
                        help="Corpus, ACLs and annotations; must match manifest digests")
    args = parser.parse_args()
    report = rescore_review_metrics(args.experiment, args.reviews, args.data_dir)
    print(json.dumps({"review_rescore": report["review_rescore"], "by_variant": {
        name: {key: node[key] for key in ("protected_fact_exposure", "authorized_answer_success", "false_denial")}
        for name, node in report["by_variant"].items()}}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
