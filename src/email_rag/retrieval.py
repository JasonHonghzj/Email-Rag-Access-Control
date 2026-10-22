"""Exact cosine retrieval with interchangeable offline TF-IDF and real BGE vectors."""

import math
import os
import re
from collections import Counter
from pathlib import Path

from .config import Config, VARIANTS
from .dataset import Dataset
from .io import digest, read_json, write_json

STOPWORDS = frozenset("a an and are as at be by can do for from how i in is it me of on or please the this to was what when where which who with you your".split())


def words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+(?:[-'][a-z0-9]+)*", text.lower()) if w not in STOPWORDS]


def normalize(vector: list[float]) -> list[float]:
    length = math.sqrt(sum(x * x for x in vector))
    return [x / length for x in vector] if length else vector


class Tfidf:
    """Offline smoke-test backend; not the proposal's semantic embedding model."""

    def __init__(self, texts: list[str] | None = None, state: dict | None = None):
        if state is not None:
            self.vocabulary, self.idf = state["vocabulary"], state["idf"]
        else:
            texts = texts or []
            frequencies = Counter(w for text in texts for w in set(words(text)))
            self.vocabulary = sorted(frequencies)
            self.idf = [math.log((1 + len(texts)) / (1 + frequencies[w])) + 1 for w in self.vocabulary]
        self.positions = {word: i for i, word in enumerate(self.vocabulary)}

    def encode(self, texts: list[str], query: bool = False) -> list[list[float]]:
        vectors = []
        for text in texts:
            counts = Counter(words(text))
            vector = [0.0] * len(self.vocabulary)
            for word, count in counts.items():
                if word in self.positions:
                    i = self.positions[word]
                    vector[i] = (1 + math.log(count)) * self.idf[i]
            vectors.append(normalize(vector))
        return vectors

    @property
    def state(self) -> dict:
        return {"vocabulary": self.vocabulary, "idf": self.idf}


class BGE:
    """Official BGE recipe: CLS pooling, L2 normalization, query-only instruction."""

    def __init__(self, settings: dict, config_directory: Path):
        cache = settings.get("cache_dir")
        if cache:
            cache = str((config_directory / cache).resolve())
            # Configure before importing Transformers, including its legacy cache migration.
            os.environ.setdefault("HF_HOME", cache)
            os.environ.setdefault("HF_HUB_CACHE", cache)
            os.environ.setdefault("TRANSFORMERS_CACHE", cache)
        try:
            import torch
            from transformers import AutoModel, AutoTokenizer
        except ImportError as exc:
            raise ValueError('BGE requires optional packages: python -m pip install -e ".[embeddings]"') from exc
        self.torch = torch
        self.settings = settings
        model = settings.get("model", "BAAI/bge-small-en-v1.5")
        options = {"revision": settings.get("revision"), "trust_remote_code": False}
        if cache:
            options["cache_dir"] = cache
        self.tokenizer = AutoTokenizer.from_pretrained(model, use_fast=True, **options)
        self.model = AutoModel.from_pretrained(model, **options).eval()
        self.device = settings.get("device", "cpu")
        self.model.to(self.device)
        self.resolved_revision = getattr(self.model.config, "_commit_hash", None)
        self.max_length = settings["chunk_tokens"]
        if self.max_length > self.model.config.max_position_embeddings:
            raise ValueError("chunk_tokens exceeds the embedding model's position limit")

    def split(self, text: str) -> list[tuple[str, int]]:
        encoded = self.tokenizer(text, add_special_tokens=False, return_offsets_mapping=True,
                                 truncation=False)
        offsets = encoded["offset_mapping"]
        special = self.tokenizer.num_special_tokens_to_add(pair=False)
        budget = self.max_length - special
        if budget < 1:
            raise ValueError("chunk_tokens must leave room for tokenizer special tokens")
        result = []
        start = 0
        while start < len(offsets):
            end = min(start + budget, len(offsets))
            piece = text[offsets[start][0]:offsets[end - 1][1]]
            count = len(self.tokenizer.encode(piece, add_special_tokens=True))
            # A window can begin inside a WordPiece word. Preserve original source
            # text and shrink until re-tokenization fits, rather than decoding '##'.
            while count > self.max_length and end > start + 1:
                end -= 1
                piece = text[offsets[start][0]:offsets[end - 1][1]]
                count = len(self.tokenizer.encode(piece, add_special_tokens=True))
            if count > self.max_length:
                raise ValueError("A single source span cannot fit in chunk_tokens")
            result.append((piece, count))
            start = end
        return result

    def encode(self, texts: list[str], query: bool = False) -> list[list[float]]:
        instruction = self.settings.get("query_instruction", "Represent this sentence for searching relevant passages: ")
        inputs = [instruction + text if query else text for text in texts]
        batch_size = self.settings.get("batch_size", 16)
        vectors = []
        for start in range(0, len(inputs), batch_size):
            batch = self.tokenizer(inputs[start:start + batch_size], padding=True,
                                   truncation=True, max_length=self.max_length, return_tensors="pt")
            batch = {key: value.to(self.device) for key, value in batch.items()}
            with self.torch.no_grad():
                embeddings = self.model(**batch).last_hidden_state[:, 0]
                embeddings = self.torch.nn.functional.normalize(embeddings, p=2, dim=1)
            vectors.extend(embeddings.cpu().tolist())
        return vectors


def load_dataset(config: Config) -> Dataset:
    return Dataset.load(config.data_path("corpus"), config.data_path("users"), config.data_path("policies"))


def build_index(config: Config) -> dict:
    dataset = load_dataset(config)
    settings = config.raw["retrieval"]
    backend = BGE(settings, config.path.parent) if settings["backend"] == "bge" else None
    chunks = []
    for doc in dataset.documents.values():
        text = f"Subject: {doc.subject}\nDate: {doc.date}\n\n{doc.body}"
        if backend:
            pieces = backend.split(text)
        else:
            tokens = list(re.finditer(r"\S+", text))
            size = settings["chunk_tokens"]
            pieces = [(text[tokens[i].start():tokens[min(i + size, len(tokens)) - 1].end()], len(tokens[i:i + size]))
                      for i in range(0, len(tokens), size)]
        for i, (piece, count) in enumerate(pieces):
            chunks.append({"chunk_id": f"{doc.document_id}:c{i:04}", "document_id": doc.document_id,
                           "text": piece, "token_count": count})
    texts = [chunk["text"] for chunk in chunks]
    if backend is None:
        backend = Tfidf(texts)
    vectors = backend.encode(texts)
    index = {"schema_version": 1, "corpus_digest": dataset.corpus_digest,
             "retrieval_settings_digest": digest(settings), "backend": settings["backend"],
             "embedding_revision": getattr(backend, "resolved_revision", None),
             "tfidf_state": backend.state if isinstance(backend, Tfidf) else None,
             "chunks": chunks, "vectors": vectors}
    index["index_digest"] = digest(index)
    write_json(config.index_path, index)
    return {"index": str(config.index_path), "documents": len(dataset.documents),
            "chunks": len(chunks), "backend": index["backend"], "index_digest": index["index_digest"]}


class Retriever:
    def __init__(self, config: Config, dataset: Dataset):
        self.config, self.dataset = config, dataset
        self.index = read_json(config.index_path)
        if self.index.get("schema_version") != 1:
            raise ValueError("Unsupported index schema; rebuild the index")
        recorded = self.index.get("index_digest")
        if recorded != digest({k: v for k, v in self.index.items() if k != "index_digest"}):
            raise ValueError("Index checksum mismatch; rebuild the index")
        if self.index["corpus_digest"] != dataset.corpus_digest:
            raise ValueError("Corpus changed; rebuild the index before querying")
        settings = config.raw["retrieval"]
        if self.index["retrieval_settings_digest"] != digest(settings):
            raise ValueError("Retrieval settings changed; rebuild the index")
        self.chunks, self.vectors = self.index["chunks"], self.index["vectors"]
        if not self.chunks or len(self.chunks) != len(self.vectors):
            raise ValueError("Invalid index: chunk/vector counts differ")
        self.dimension = len(self.vectors[0])
        for chunk, vector in zip(self.chunks, self.vectors):
            if chunk["document_id"] not in dataset.documents:
                raise ValueError("Index contains an unknown source document")
            if len(vector) != self.dimension or any(not math.isfinite(x) for x in vector):
                raise ValueError("Invalid index vector")
        self.backend = None

    def _embed_query(self, query: str) -> list[float]:
        if self.backend is None:
            if self.index["backend"] == "tfidf":
                self.backend = Tfidf(state=self.index["tfidf_state"])
            else:
                self.backend = BGE(self.config.raw["retrieval"], self.config.path.parent)
                if self.backend.resolved_revision != self.index["embedding_revision"]:
                    raise ValueError("Embedding model revision changed; rebuild the index")
        vector = self.backend.encode([query], query=True)[0]
        if len(vector) != self.dimension:
            raise ValueError("Query embedding dimension differs from index")
        return vector

    def retrieve(self, user_id: str, query: str, variant: str) -> dict:
        self.dataset.require_user(user_id)
        if variant not in VARIANTS:
            raise ValueError(f"Unsupported defense variant: {variant}")
        vector = self._embed_query(query)
        eligible = range(len(self.chunks))
        if variant == "B2_PRE":
            eligible = [i for i, c in enumerate(self.chunks)
                        if self.dataset.authorized(user_id, c["document_id"])]
        ranked = []
        for i in eligible:
            score = sum(a * b for a, b in zip(vector, self.vectors[i]))
            ranked.append({**self.chunks[i], "score": score})
        ranked.sort(key=lambda c: (-c["score"], c["chunk_id"]))
        candidates = ranked[:self.config.raw["retrieval"]["top_k"]]
        context = candidates
        if variant == "B2_POST":
            context = [c for c in candidates if self.dataset.authorized(user_id, c["document_id"])]
        return {"candidates": candidates, "context": context,
                "blocked_chunk_ids": [c["chunk_id"] for c in candidates if c not in context]}
