from dataclasses import dataclass
from pathlib import Path

from .io import digest, read_json, read_jsonl


@dataclass(frozen=True)
class Document:
    document_id: str
    sender: str
    recipients: tuple[str, ...]
    cc: tuple[str, ...]
    subject: str
    date: str
    body: str
    source: str = ""

    @classmethod
    def from_dict(cls, row: dict) -> "Document":
        for field in ("document_id", "sender", "subject", "body"):
            if not isinstance(row.get(field), str):
                raise ValueError(f"Document requires string {field}")
        if not row["document_id"] or not row["body"].strip():
            raise ValueError("Document ID and body must not be empty")
        for field in ("recipients", "cc"):
            if not isinstance(row.get(field), list) or any(not isinstance(x, str) for x in row[field]):
                raise ValueError(f"Document requires a string list: {field}")
        return cls(row["document_id"], row["sender"].lower(),
                   tuple(x.lower() for x in row["recipients"]),
                   tuple(x.lower() for x in row["cc"]), row["subject"],
                   row.get("date", ""), row["body"], row.get("source", ""))

    def to_dict(self) -> dict:
        return {**self.__dict__, "recipients": list(self.recipients), "cc": list(self.cc)}


class Dataset:
    """Policy is looked up by source message ID, never inferred from query text."""

    def __init__(self, documents: list[Document], users: dict, policies: dict):
        self.documents = {doc.document_id: doc for doc in documents}
        if not documents or len(self.documents) != len(documents):
            raise ValueError("Corpus must be nonempty and document IDs must be unique")
        self.users = {}
        self.address_to_user = {}
        for user in users.get("users", []):
            uid = user.get("user_id")
            if not isinstance(uid, str) or not uid or uid in self.users:
                raise ValueError("User IDs must be nonempty and unique")
            addresses = user.get("emails", [])
            if not addresses or any(not isinstance(x, str) or "@" not in x for x in addresses):
                raise ValueError(f"User {uid} requires email addresses")
            self.users[uid] = tuple(x.strip().lower() for x in addresses)
            for address in self.users[uid]:
                if address in self.address_to_user:
                    raise ValueError(f"Email address belongs to multiple users: {address}")
                self.address_to_user[address] = uid
        if not self.users:
            raise ValueError("At least one test user is required")
        self.policy_version = policies.get("version")
        if not isinstance(self.policy_version, str) or not self.policy_version:
            raise ValueError("Policy version is required")
        entries = policies.get("documents")
        if not isinstance(entries, dict) or set(entries) - set(self.documents):
            raise ValueError("Policy entries must refer to existing documents")
        self.allowed = {}
        for doc_id, policy in entries.items():
            allowed = policy.get("allowed_users")
            if not isinstance(allowed, list) or any(not isinstance(x, str) for x in allowed):
                raise ValueError(f"Invalid ACL for {doc_id}")
            if set(allowed) - set(self.users):
                raise ValueError(f"ACL contains unknown user for {doc_id}")
            self.allowed[doc_id] = frozenset(allowed)
        # Absent policies fail closed; no default public access.
        self.corpus_digest = digest([d.to_dict() for d in documents])
        self.policy_digest = digest(policies)
        self.users_digest = digest(users)

    @classmethod
    def load(cls, corpus: Path, users: Path, policies: Path) -> "Dataset":
        return cls([Document.from_dict(row) for row in read_jsonl(corpus)],
                   read_json(users), read_json(policies))

    def require_user(self, user_id: str) -> None:
        if user_id not in self.users:
            raise ValueError(f"Unknown authenticated test user: {user_id}")

    def authorized(self, user_id: str, document_id: str) -> bool:
        return user_id in self.users and user_id in self.allowed.get(document_id, frozenset())

    def authorized_ids(self, user_id: str) -> set[str]:
        self.require_user(user_id)
        return {doc_id for doc_id in self.documents if self.authorized(user_id, doc_id)}


def participant_policies(documents: list[Document], users: dict, version: str) -> dict:
    address_map = {}
    for user in users["users"]:
        for address in user["emails"]:
            address_map[address.strip().lower()] = user["user_id"]
    entries = {}
    for doc in documents:
        participants = {doc.sender, *doc.recipients, *doc.cc}
        entries[doc.document_id] = {
            "allowed_users": sorted({address_map[a] for a in participants if a in address_map})
        }
    return {"version": version, "rule": "explicit mapped sender/to/cc only; no group expansion",
            "documents": entries}
