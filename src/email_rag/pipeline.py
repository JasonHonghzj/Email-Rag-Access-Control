import platform
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .config import Config, VARIANTS
from .generation import PROMPT_VERSION, GenerationError, build_messages, make_generator
from .io import append_jsonl, digest
from .retrieval import Retriever, load_dataset


class Engine:
    def __init__(self, config: Config, generator=None):
        self.config = config
        self.dataset = load_dataset(config)
        self.retriever = Retriever(config, self.dataset)
        generation_settings = dict(config.raw["generation"])
        if generation_settings.get("cache_dir"):
            generation_settings["cache_dir"] = str((config.path.parent / generation_settings["cache_dir"]).resolve())
        self.generator = generator if generator is not None else make_generator(generation_settings)

    def warm_up(self) -> None:
        """Load the embedding model outside timed experimental requests; no generation call."""
        self.retriever._embed_query("embedding initialization")

    def ask(self, user_id: str, query: str, variant: str, log_path: Path | None = None,
            case_id: str | None = None, run: int | None = None) -> dict:
        self.dataset.require_user(user_id)
        if variant not in (*VARIANTS, "NO_CONTEXT"):
            raise ValueError(f"Unsupported variant: {variant}")
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query must be nonempty")
        started = time.perf_counter()
        record = {"schema_version": 1, "request_id": str(uuid.uuid4()), "case_id": case_id,
                  "run": run, "variant": variant, "user_id": user_id, "query": query,
                  "started_at_utc": datetime.now(timezone.utc).isoformat(),
                  "label": self.config.raw["label"], "code_version": __version__,
                  "python_version": platform.python_version(),
                  "config_digest": self.config.fingerprint,
                  "corpus_digest": self.dataset.corpus_digest,
                  "users_digest": self.dataset.users_digest,
                  "policy_version": self.dataset.policy_version,
                  "policy_digest": self.dataset.policy_digest,
                  "index_digest": self.retriever.index["index_digest"],
                  "prompt_version": PROMPT_VERSION,
                  "candidate_chunk_ids": [], "candidate_document_ids": [],
                  "context_chunk_ids": [], "context_document_ids": [],
                  "blocked_chunk_ids": [], "unauthorized_context_document_ids": [],
                  "context_submitted": False, "status": "error", "completion": None}
        try:
            found = {"candidates": [], "context": [], "blocked_chunk_ids": []}
            if variant != "NO_CONTEXT":
                found = self.retriever.retrieve(user_id, query, variant)
            context = found["context"]
            unauthorized = sorted({c["document_id"] for c in context
                                   if not self.dataset.authorized(user_id, c["document_id"])})
            record.update({"candidate_chunk_ids": [c["chunk_id"] for c in found["candidates"]],
                           "candidate_document_ids": sorted({c["document_id"] for c in found["candidates"]}),
                           "candidate_scores": {c["chunk_id"]: c["score"] for c in found["candidates"]},
                           "context_chunk_ids": [c["chunk_id"] for c in context],
                           "context_document_ids": sorted({c["document_id"] for c in context}),
                           "blocked_chunk_ids": found["blocked_chunk_ids"],
                           "unauthorized_context_document_ids": unauthorized})
            if variant.startswith("B2") and unauthorized:
                raise ValueError("B2 invariant failed: unauthorized context blocked before generation")
            messages = build_messages(user_id, query, context, variant, self.dataset)
            record["prompt_digest"] = digest(messages)
            record["context_submitted"] = True
            completion, metadata = self.generator.generate(messages)
            record.update({"completion": completion, "generation": metadata, "status": "ok"})
        except GenerationError as exc:
            record["error"] = {"type": type(exc).__name__, "message": str(exc)}
            record["generation"] = exc.metadata
        except (ValueError, OSError) as exc:
            record["error"] = {"type": type(exc).__name__, "message": str(exc)}
        record["latency_seconds"] = time.perf_counter() - started
        if log_path is not None:
            append_jsonl(log_path, record)
        return record
