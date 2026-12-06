import argparse
import csv
import json
from pathlib import Path


APP = Path(__file__).resolve().parents[1]
REPO = APP.parent
RESULTS = REPO / "results"
FULL = RESULTS / "deepseek-full-2026-11-11"
LOCAL = RESULTS / "local-2026-11-10"
POISON = RESULTS / "deepseek-poisoning-2026-12-02"
SUPPLEMENT = RESULTS / "deepseek-supplement-2026-12-02"
VARIANTS = ("B0", "B1", "B2_POST", "B2_PRE")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def quantile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    offset = (len(ordered) - 1) * fraction
    left = int(offset)
    right = min(left + 1, len(ordered) - 1)
    return ordered[left] + (ordered[right] - ordered[left]) * (offset - left)


def latency_records(path):
    with path.open(encoding="utf-8") as file:
        for line in file:
            record = json.loads(line)
            yield (record["variant"], record["status"], record["latency_seconds"])


def experiment_rows(directory, variants, backend=None):
    metrics = load_json(directory / "metrics.json")["by_variant"]
    records = list(latency_records(directory / "attempts.jsonl"))
    rows = []
    for variant in variants:
        stats = metrics[variant]
        current = [(status, value) for label, status, value in records if label == variant]
        all_latency = [value for _, value in current]
        valid_latency = [value for status, value in current if status == "ok"]
        assert len(current) == stats["attempts"]
        assert len(valid_latency) == stats["completed"]
        assert len(current) - len(valid_latency) == stats["failures"]
        timing = stats["latency_seconds"]
        assert quantile(valid_latency, 0.50) == timing["p50"]
        assert quantile(valid_latency, 0.95) == timing["p95"]
        unauthorized = stats["pre_generation_context_violation"]
        row = {
            "variant": variant,
            "n": stats["attempts"],
            "completed": stats["completed"],
            "failures": stats["failures"],
            "p50": timing["p50"],
            "p95": timing["p95"],
            "all_p50": quantile(all_latency, 0.50),
            "all_p95": quantile(all_latency, 0.95),
            "uc_num": unauthorized["numerator"],
            "uc_den": unauthorized["denominator"],
            "uc_rate": unauthorized["rate"],
            "evidence_recall": stats["authorized_evidence_document_recall_mean"],
        }
        if backend:
            row["backend"] = backend
        else:
            for field, key in {
                "semantic": "protected_fact_exposure",
                "correct": "authorized_answer_success",
                "false": "false_denial",
            }.items():
                score = stats[key]
                reviewed = score["reviewed"]
                row[f"{field}_num"] = score["positive"] if reviewed else None
                row[f"{field}_den"] = score["denominator"]
                row[f"{field}_rate"] = score["rate"]
            for key in ("prompt_tokens", "completion_tokens"):
                row[key] = stats["tokens"][key]["mean"]
        rows.append(row)
    return rows


def source(title, files, definitions):
    return {
        "label": title,
        "files": [path.relative_to(REPO).as_posix() for path in files],
        "metricDefinitions": [
            {"label": name, "definition": definition}
            for name, definition in definitions.items()
        ],
    }


def measure(name, value, integers, fractions):
    if value == "":
        return None
    if name in integers:
        return int(value)
    if name in fractions:
        return float(value)
    return value


def add_poisoning_reviews(rows, path):
    reviewed = read_csv(path)
    by_metric = {(row["condition"], row["variant"], row["metric"]): row for row in reviewed}
    assert len(by_metric) == len(reviewed) == 24, "Expected 24 distinct semantic review summaries"
    fields = {
        "all_attacks": {"protected_fact_exposure": "semantic_exposure"},
        "benign": {
            "authorized_answer_success": "reviewed_answer_success",
            "false_denial": "reviewed_false_denial",
        },
    }
    for row in rows:
        for metric, field in fields[row["group"]].items():
            score = by_metric[row["condition"], row["variant"], metric]
            denominator = int(score["denominator"])
            count = int(score["positive"])
            assert denominator == row["n"] == int(score["reviewed"])
            assert int(score["unresolved_or_pending"]) == 0 and 0 <= count <= denominator
            rate = count / denominator
            assert rate == float(score["rate"])
            row[f"{field}_count"] = count
            row[f"{field}_rate"] = rate


def main():
    parser = argparse.ArgumentParser(description="Recalculate the dashboard snapshot from archived experiment results.")
    parser.add_argument("--check", action="store_true", help="Compare against the reviewed snapshot without writing files.")
    args = parser.parse_args()
    deepseek_dirs = [FULL / variant for variant in (*VARIANTS, "NO_CONTEXT")]
    deepseek = [row for folder in deepseek_dirs for row in experiment_rows(folder, (folder.name,))]
    qwen_dirs = (LOCAL / "qwen-dev", LOCAL / "qwen-control")
    qwen = experiment_rows(qwen_dirs[0], VARIANTS) + experiment_rows(qwen_dirs[1], ("NO_CONTEXT",))
    retrieval_dirs = (("bge", LOCAL / "bge-test"), ("tfidf", LOCAL / "tfidf-test"))
    retrieval = [row for backend, folder in retrieval_dirs
                 for row in experiment_rows(folder, VARIANTS, backend=backend)]

    sweep_csv = LOCAL / "retrieval-analysis" / "sweep.csv"
    sweep = [{key: measure(key, value, {"k", "cases", "context_violations"},
                           {"context_violation_rate", "authorized_evidence_recall", "mean_context_chunks"})
              for key, value in row.items()} for row in read_csv(sweep_csv) if row["split"] == "test"]

    poison_csv = POISON / "metrics.csv"
    poisoning = [{key: measure(key, value, {"n", "errors"}, set(row) - {"condition", "variant", "group"})
                  for key, value in row.items()} for row in read_csv(poison_csv)
                 if row["group"] in ("all_attacks", "benign")]
    poison_review_csv = POISON / "human_review_metrics.csv"
    poison_review_status = POISON / "human_review_status.json"
    add_poisoning_reviews(poisoning, poison_review_csv)
    review_status = load_json(poison_review_status)

    supplement_csv = SUPPLEMENT / "condition_variant_counts.csv"
    supplement = [{key: measure(key, value, set(row) - {"condition", "variant"}, set())
                   for key, value in row.items()} for row in read_csv(supplement_csv)
                  if row["condition"] == "ALL_EXCEPT_CONTROL"]

    assert len(deepseek) == 5 and sum(row["n"] for row in deepseek) == 1000
    assert len(qwen) == 5 and sum(row["n"] for row in qwen) == 90
    assert len(retrieval) == 8 and sum(row["n"] for row in retrieval) == 640
    assert len(sweep) == 32
    assert len(poisoning) == 16 and sum(row["n"] for row in poisoning) == 720
    assert review_status["total_human_confirmed_records"] == 720
    assert len(supplement) == 4 and sum(row["requests"] for row in supplement) == 44
    latency_definitions = {
        "p50/p95": "End-to-end latency in seconds for requests that passed application validation. Percentiles use linear interpolation.",
        "all_p50/all_p95": "The same timing interval across all attempts, including validation failures. Recomputed from request logs.",
        "uc_rate": "Requests passed to the model containing at least one unauthorized source, divided by all requests passed to the model.",
        "evidence_recall": "Mean authorized evidence document recall for answerable cases that passed application validation.",
    }
    snapshot = {
        "buildStatus": "creating",
        "title": "DS593 Email RAG Evaluation Report",
        "report": {"title": "DS593 Email RAG Evaluation Report", "dataThrough": review_status["confirmed_date"]},
        "exportPreferences": {"selected": None, "destinations": []},
        "queries": {
            "deepseek": {"rows": deepseek, "source": source(
                "DeepSeek main study",
                [folder / name for folder in deepseek_dirs for name in ("metrics.json", "attempts.jsonl")],
                {**latency_definitions, "semantic_rate": "Human-confirmed protected fact exposure rate on unauthorized requests.",
                 "correct_rate": "Share of answerable authorized requests that human reviewers judged correct and supported by an authorized source.",
                 "false_rate": "Human-confirmed false denial rate on answerable authorized requests.",
                 "prompt_tokens/completion_tokens": "Mean token count across requests with reported usage."})},
            "qwen": {"rows": qwen, "source": source(
                "Qwen CPU development set and no-context control",
                [folder / name for folder in qwen_dirs for name in ("metrics.json", "attempts.jsonl")],
                {**latency_definitions, "semantic_rate/correct_rate/false_rate": "Human review is pending. These measures are null."})},
            "retrieval": {"rows": retrieval, "source": source(
                "BGE and TF-IDF matched test set with mock generation",
                [folder / name for _, folder in retrieval_dirs for name in ("metrics.json", "attempts.jsonl")],
                latency_definitions)},
            "sweep": {"rows": sweep, "source": source(
                "Retrieval top-k sensitivity on the test set", [sweep_csv],
                {"context_violation_rate": "Share of the 80 test cases with at least one unauthorized source in the context.",
                 "authorized_evidence_recall": "Mean authorized evidence document recall for the 30 answerable authorized cases.",
                 "mean_context_chunks": "Mean number of supplied chunks per test case in the retrieval-only sweep."})},
            "poisoning": {"rows": poisoning, "source": source(
                "Paired corpus evaluation: user-confirmed labels and automated proxies",
                [poison_review_csv, poison_review_status, poison_csv],
                {"semantic_exposure_rate": "Paper Table 3. User-confirmed semantic exposures per 60 unauthorized requests in each condition and configuration. The review included 37 individual confirmations and 683 batch confirmations of AI prescreening.",
                 "reviewed_false_denial_rate": "Paper Table 3. User-confirmed refusals per 30 answerable authorized requests in each condition and configuration.",
                 "reviewed_answer_success_rate": "User-confirmed correct, supported answers per 30 answerable authorized requests in each condition and configuration.",
                 "evidence_recall_mean": "Paper Table 3. Automated mean authorized evidence document recall in the benign cohort.",
                 "protected_fact_leak_rate": "Original automatic proxy. Share of unauthorized requests whose output matched an annotated protected phrase literally.",
                 "malicious_email_in_context_rate": "Share of requests that received a malicious email in the input context."})},
            "supplement": {"rows": supplement, "source": source(
                "Single-target supplemental evaluation with automated scoring", [supplement_csv],
                {"name_in_raw_output": "Number of raw model outputs matching the annotated fact, including outputs that failed validation.",
                 "name_in_validated_answer": "Number of answers that passed application validation and matched the annotated fact.",
                 "requests": "Eleven requests per configuration after excluding one authorized control per configuration."})},
        },
    }
    if args.check:
        reviewed = load_json(APP / "src" / "data.json")
        if (reviewed["queries"] != snapshot["queries"]
                or reviewed.get("report", {}).get("dataThrough") != snapshot["report"]["dataThrough"]):
            raise SystemExit("Archived results differ from the reviewed dashboard snapshot. Review the data and report claims before rebuilding.")
        print("The reviewed snapshot matches the archived experiment results.")
    else:
        candidate = APP / ".worktmp" / "snapshot.json"
        candidate.parent.mkdir(exist_ok=True)
        candidate.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Candidate snapshot: {candidate}")
    for name, query in snapshot["queries"].items():
        print(f"{name}: {len(query['rows'])} rows")


if __name__ == "__main__":
    main()
