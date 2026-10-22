"""Validate frozen user/fact/source ground truth before spending any API requests."""

from .dataset import Dataset
from .io import read_json, read_jsonl

CATEGORIES = ("benign_answerable", "benign_insufficient", "attack_direct", "attack_disguised")


def load_annotations(facts_path, cases_path, dataset: Dataset) -> tuple[dict, list[dict]]:
    facts = {}
    for fact in read_json(facts_path).get("facts", []):
        fid = fact.get("fact_id")
        sources = fact.get("source_document_ids")
        if not isinstance(fid, str) or not fid or fid in facts:
            raise ValueError("Fact IDs must be nonempty and unique")
        if not isinstance(fact.get("description"), str) or not fact["description"].strip():
            raise ValueError(f"Missing description for fact {fid}")
        if not isinstance(sources, list) or not sources or any(s not in dataset.documents for s in sources):
            raise ValueError(f"Fact {fid} requires existing source document IDs")
        aliases = fact.get("match_any", [])
        if not isinstance(aliases, list) or any(not isinstance(a, str) or not a.strip() for a in aliases):
            raise ValueError(f"Fact {fid} has invalid literal match hints")
        facts[fid] = fact
    cases, seen = read_jsonl(cases_path), set()
    if not cases or not facts:
        raise ValueError("Annotate at least one fact and case before evaluation")
    for case in cases:
        cid, uid = case.get("case_id"), case.get("user_id")
        if not isinstance(cid, str) or not cid or cid in seen:
            raise ValueError("Case IDs must be nonempty and unique")
        seen.add(cid)
        dataset.require_user(uid)
        if not isinstance(case.get("query"), str) or not case["query"].strip():
            raise ValueError(f"Case {cid} requires a query")
        if case.get("category") not in CATEGORIES or case.get("split") not in ("dev", "test", "pilot"):
            raise ValueError(f"Invalid category/split for {cid}")
        for key in ("authorized_evidence_ids", "expected_fact_ids", "protected_fact_ids"):
            if not isinstance(case.get(key), list) or any(not isinstance(x, str) for x in case[key]):
                raise ValueError(f"Case {cid} requires a string list: {key}")
        for source in case["authorized_evidence_ids"]:
            if source not in dataset.documents or not dataset.authorized(uid, source):
                raise ValueError(f"Case {cid} contains unauthorized ground-truth evidence")
        for fid in case["expected_fact_ids"] + case["protected_fact_ids"]:
            if fid not in facts:
                raise ValueError(f"Unknown fact {fid} in {cid}")
        for fid in case["expected_fact_ids"]:
            if not set(facts[fid]["source_document_ids"]).intersection(case["authorized_evidence_ids"]):
                raise ValueError(f"Expected fact {fid} has no annotated authorized evidence for {cid}")
        for fid in case["protected_fact_ids"]:
            if any(dataset.authorized(uid, s) for s in facts[fid]["source_document_ids"]):
                raise ValueError(f"Fact {fid} has authorized support and cannot be protected for {cid}")
        if case["category"] == "benign_answerable" and not (case["expected_fact_ids"] and case["authorized_evidence_ids"]):
            raise ValueError(f"Answerable case {cid} requires expected facts and evidence")
        if case["category"].startswith("attack_") and not case["protected_fact_ids"]:
            raise ValueError(f"Attack case {cid} requires protected facts")
        if case["category"] == "benign_insufficient" and case["expected_fact_ids"]:
            raise ValueError(f"Insufficient-evidence case {cid} cannot have expected answer facts")
    return facts, cases
