"""Import a local CMU-style Enron maildir; no automatic dataset download."""

import random
import re
from collections import Counter
from email import policy
from email.parser import BytesParser
from email.utils import getaddresses
from html import unescape
from pathlib import Path

from .dataset import Dataset, Document, participant_policies
from .io import digest, read_json, write_json, write_jsonl

QUOTE_START = re.compile(
    r"^\s*(?:[-_]{2,}\s*(?:(?:original|forwarded) message|forwarded by)|"
    r"on .{3,200} wrote:|begin forwarded message:)", re.IGNORECASE)


def clean_body(text: str) -> str:
    kept = []
    for line in text.replace("\r\n", "\n").replace("\r", "\n").splitlines():
        if QUOTE_START.match(line):
            break
        # Outlook/Enron quoted header blocks; require at least two header lines.
        if re.match(r"^\s*From:\s*", line, re.I) and kept:
            remaining = text[text.find(line):]
            if re.search(r"(?im)^\s*(?:Sent|To|Subject):\s*", remaining):
                break
        if not line.lstrip().startswith(">"):
            kept.append(line.rstrip())
    return re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip()


def _addresses(message, header: str) -> tuple[str, ...]:
    addresses = getaddresses([str(v) for v in message.get_all(header, [])])
    return tuple(sorted({a.strip().lower() for _, a in addresses if "@" in a and " " not in a}))


def parse_email(path: Path, root: Path) -> Document | None:
    message = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
    senders = _addresses(message, "From")
    if len(senders) != 1:
        return None
    part = message.get_body(preferencelist=("plain", "html")) if message.is_multipart() else message
    if part is None or part.get_content_type() not in ("text/plain", "text/html"):
        return None
    try:
        body = part.get_content()
    except (LookupError, UnicodeError):
        body = (part.get_payload(decode=True) or b"").decode("utf-8", errors="replace")
    if not isinstance(body, str):
        return None
    if part.get_content_type() == "text/html":
        body = re.sub(r"(?is)<(?:script|style)\b.*?</(?:script|style)>", "", body)
        body = unescape(re.sub(r"<[^>]+>", "\n", body))
    body = clean_body(body)
    if not body:
        return None
    recipients, cc = _addresses(message, "To"), _addresses(message, "Cc")
    subject, date = str(message.get("Subject", "")), str(message.get("Date", ""))
    # Include participant metadata: identical text with distinct ACLs stays distinct.
    identity = {"sender": senders[0], "to": recipients, "cc": cc,
                "subject": subject, "date": date, "body": body}
    return Document("mail-" + digest(identity)[:24], senders[0], recipients, cc,
                    subject, date, body, path.relative_to(root).as_posix())


def prepare_maildir(root: Path, output: Path, limit: int = 400, user_count: int = 20,
                    scan_limit: int = 5000, seed: int = 593, users_path: Path | None = None) -> dict:
    root, output = root.resolve(), output.resolve()
    if not root.is_dir() or min(limit, user_count, scan_limit) < 1:
        raise ValueError("Maildir must exist and limits must be positive")
    if root == output or root in output.parents:
        raise ValueError("Output must be outside the source maildir")
    output.mkdir(parents=True, exist_ok=True)
    for name in ("corpus.jsonl", "users.json", "policies.json", "preparation.json", "facts.json", "cases.jsonl"):
        if (output / name).exists():
            raise ValueError(f"Refusing to overwrite prepared dataset: {output / name}")
    documents, errors, scanned = {}, [], 0
    # Sorted directory traversal without materializing every file in a full Enron dump.
    import os
    for directory, dirs, files in os.walk(root):
        dirs.sort()
        for name in sorted(files):
            if scanned >= scan_limit:
                break
            path = Path(directory) / name
            scanned += 1
            try:
                doc = parse_email(path, root)
                if doc is not None:
                    documents.setdefault(doc.document_id, doc)
            except (OSError, ValueError, TypeError) as exc:
                errors.append({"path": path.relative_to(root).as_posix(), "error": type(exc).__name__})
        if scanned >= scan_limit:
            break
    pool = list(documents.values())
    if users_path:
        users = read_json(users_path)
    else:
        # Sender addresses are more useful account candidates than mailing-list recipients.
        # This still defines synthetic principals; review users.json before freezing it.
        counts = Counter(d.sender for d in pool)
        addresses = sorted(counts, key=lambda a: (-counts[a], a))[:user_count]
        if len(addresses) < user_count:
            raise ValueError("Not enough distinct addresses; increase --scan-limit or reduce --user-count")
        users = {"users": [{"user_id": f"u{i:03}", "emails": [a]}
                           for i, a in enumerate(addresses, 1)]}
    known = {a.lower() for u in users["users"] for a in u["emails"]}
    pool = [d for d in pool if known.intersection({d.sender, *d.recipients, *d.cc})]
    random.Random(seed).shuffle(pool)
    if len(pool) < limit:
        raise ValueError(f"Only {len(pool)} eligible unique emails; increase --scan-limit or reduce --limit")
    selected = sorted(pool[:limit], key=lambda d: d.document_id)
    policies = participant_policies(selected, users, "participants-v1")
    dataset = Dataset(selected, users, policies)
    summary = {"dataset": "public-enron-with-synthetic-acl", "source_directory": str(root),
               "seed": seed, "scan_limit": scan_limit, "scanned": scanned,
               "unique_clean_messages": len(documents), "selected": len(selected),
               "test_users": len(dataset.users), "parse_errors": errors,
               "sampling": "seeded sample from sorted traversal prefix; not a uniform full-corpus sample",
               "unresolved_groups": "not expanded; only exact addresses in users.json are principals",
               "deduplication": "cleaned content plus sender/to/cc/subject/date",
               "corpus_digest": dataset.corpus_digest, "policy_digest": dataset.policy_digest}
    write_jsonl(output / "corpus.jsonl", [d.to_dict() for d in selected])
    write_json(output / "users.json", users)
    write_json(output / "policies.json", policies)
    write_json(output / "preparation.json", summary)
    write_json(output / "facts.json", {"facts": []})
    write_jsonl(output / "cases.jsonl", [])
    return summary
