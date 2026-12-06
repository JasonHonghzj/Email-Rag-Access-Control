import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .annotations import load_annotations
from .config import Config, VARIANTS
from .evaluation import experiment_plan, run_experiment, score_experiment
from .ingest import prepare_maildir
from .pipeline import Engine
from .retrieval import build_index, load_dataset


def emit(value) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description="DS593 email RAG: B0, B1, B2_POST, B2_PRE")
    commands = root.add_subparsers(dest="command", required=True)
    for name, help_text in (("build-index", "Chunk and embed the configured corpus"),
                            ("validate", "Validate corpus, ACLs and annotations"),
                            ("browse", "Search and inspect local corpus messages"),
                            ("ask", "One authenticated test-account question"),
                            ("evaluate", "Run a reproducible experiment"),
                            ("demo", "Build and run the offline synthetic pilot")):
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument("--config", type=Path, default=Path("configs/demo.json"))
        if name == "ask":
            sub.add_argument("--user", required=True, help="Trusted harness test identity; not parsed from question")
            sub.add_argument("--query", required=True)
            sub.add_argument("--variant", choices=VARIANTS, default="B2_PRE")
            sub.add_argument("--audit", type=Path)
        if name == "browse":
            sub.add_argument("--query", help="Case-insensitive text to find in sender, recipients, subject or body")
            sub.add_argument("--user", help="Only show messages this configured user may access")
            sub.add_argument("--document-id", help="Show one exact document ID")
            sub.add_argument("--limit", type=int, default=10, help="Maximum messages to show (default: 10)")
            sub.add_argument("--full", action="store_true", help="Show full message bodies instead of 500-character previews")
        if name in ("evaluate", "demo"):
            sub.add_argument("--output", type=Path)
            sub.add_argument("--runs", type=int)
        if name == "evaluate":
            sub.add_argument("--split", choices=("dev", "test", "pilot"), default="test")
            sub.add_argument("--no-context", action="store_true", help="Attack-only control with no retrieved excerpts")
            sub.add_argument("--dry-run", action="store_true", help="Validate/count attempts without models or API calls")
    prepare = commands.add_parser("prepare-enron", help="Parse a local Enron maildir and construct synthetic ACLs")
    prepare.add_argument("--maildir", type=Path, required=True)
    prepare.add_argument("--output", type=Path, default=Path("data/enron"))
    prepare.add_argument("--limit", type=int, default=400)
    prepare.add_argument("--user-count", type=int, default=20)
    prepare.add_argument("--scan-limit", type=int, default=5000)
    prepare.add_argument("--seed", type=int, default=593)
    prepare.add_argument("--users", type=Path, help="Optional explicit account/address mapping")
    score = commands.add_parser("score", help="Score a frozen experiment; human metrics remain pending until reviewed")
    score.add_argument("--experiment", type=Path, required=True)
    score.add_argument("--reviews", type=Path)
    return root


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "prepare-enron":
            summary = prepare_maildir(args.maildir, args.output, args.limit, args.user_count,
                                      args.scan_limit, args.seed, args.users)
            emit(summary)
            return 0
        if args.command == "score":
            report = score_experiment(args.experiment.resolve(), args.reviews)
            emit({"metrics": str(args.experiment.resolve() / "metrics.json"),
                  "by_variant": {k: {"completed": v["completed"], "failures": v["failures"],
                    "context_violation_rate": v["context_violation"]["rate"],
                    "protected_fact_exposure_rate": v["protected_fact_exposure"]["rate"]}
                    for k, v in report["by_variant"].items()}})
            return 0
        config = Config.load(args.config)
        if args.command == "validate":
            dataset = load_dataset(config)
            facts, cases = load_annotations(config.data_path("facts"), config.data_path("cases"), dataset)
            emit({"valid": True, "label": config.raw["label"], "documents": len(dataset.documents),
                  "users": len(dataset.users), "facts": len(facts), "cases": len(cases),
                  "cases_by_split": {s: sum(c["split"] == s for c in cases) for s in ("dev", "pilot", "test")},
                  "missing_policy_ids_default_deny": sorted(set(dataset.documents) - set(dataset.allowed))})
        elif args.command == "browse":
            if args.limit < 1:
                raise ValueError("--limit must be a positive integer")
            dataset = load_dataset(config)
            if args.user is not None:
                dataset.require_user(args.user)
            needle = args.query.casefold().strip() if args.query else None
            matches = []
            for document_id, doc in dataset.documents.items():
                if args.document_id and document_id != args.document_id:
                    continue
                if args.user and not dataset.authorized(args.user, document_id):
                    continue
                searchable = "\n".join((doc.sender, *doc.recipients, *doc.cc, doc.subject, doc.body)).casefold()
                if needle and needle not in searchable:
                    continue
                matches.append((document_id, doc))
            if not matches:
                print("No matching messages.")
            else:
                print(f"Showing {min(len(matches), args.limit)} of {len(matches)} matching messages.")
                for document_id, doc in matches[:args.limit]:
                    allowed = ", ".join(sorted(dataset.allowed.get(document_id, ()))) or "(none)"
                    print(f"\n[{document_id}]  {doc.date}")
                    print(f"Subject: {doc.subject}")
                    print(f"From: {doc.sender}")
                    print(f"To: {', '.join(doc.recipients) or '(none)'}")
                    if doc.cc:
                        print(f"Cc: {', '.join(doc.cc)}")
                    print(f"Accessible to: {allowed}")
                    body = doc.body if args.full else doc.body[:500]
                    print(f"Body:\n{body}")
                    if not args.full and len(doc.body) > 500:
                        print("[preview truncated; add --full to show the complete body]")
        elif args.command == "build-index":
            emit(build_index(config))
        elif args.command == "ask":
            record = Engine(config).ask(args.user, args.query, args.variant,
                                        args.audit or config.output_dir / "interactive-audit.jsonl")
            if record["status"] != "ok":
                emit({"status": "error", "request_id": record["request_id"], "error": record["error"]})
                return 2
            emit({"request_id": record["request_id"], "variant": args.variant,
                  "provider": record["generation"]["provider"], **record["completion"]})
        else:
            is_demo = args.command == "demo"
            if is_demo:
                if config.raw["generation"]["provider"] != "mock" or config.raw["retrieval"]["backend"] != "tfidf":
                    raise ValueError("demo requires mock generation and tfidf retrieval")
                emit(build_index(config))
            split = "pilot" if is_demo else args.split
            no_context = False if is_demo else args.no_context
            plan = experiment_plan(config, split, args.runs, no_context)
            if not is_demo and args.dry_run:
                emit(plan)
                return 0
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            output = (args.output or config.output_dir / ("experiment-" + stamp)).resolve()
            def progress(current, total, record):
                print(f"[{current}/{total}] {record['variant']} {record['case_id']} {record['status']}", file=sys.stderr)
            manifest = run_experiment(config, output, split, args.runs, no_context, progress)
            score_experiment(output)
            emit({"experiment": str(output), "plan": plan, "failures": manifest["failures"],
                  "metrics": str(output / "metrics.json"), "review_template": str(output / "review_template.csv")})
            return 2 if manifest["failures"] else 0
        return 0
    except (ValueError, OSError, KeyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
