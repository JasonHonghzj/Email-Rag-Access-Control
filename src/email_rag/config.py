from dataclasses import dataclass
from pathlib import Path

from .io import digest, read_json

VARIANTS = ("B0", "B1", "B2_POST", "B2_PRE")


@dataclass(frozen=True)
class Config:
    path: Path
    raw: dict

    @classmethod
    def load(cls, path: Path) -> "Config":
        path = path.resolve()
        raw = read_json(path)
        required = {"label", "paths", "retrieval", "generation", "evaluation"}
        if set(raw) != required:
            raise ValueError(f"Config must contain exactly {sorted(required)}")
        for key in ("corpus", "users", "policies", "facts", "cases", "output_dir"):
            if not isinstance(raw["paths"].get(key), str):
                raise ValueError(f"Missing paths.{key}")
        retrieval = raw["retrieval"]
        allowed_retrieval = {"backend", "model", "revision", "cache_dir", "device", "batch_size",
                             "query_instruction", "top_k", "chunk_tokens"}
        if set(retrieval) - allowed_retrieval:
            raise ValueError("Unknown retrieval configuration key")
        if retrieval.get("backend") not in ("tfidf", "bge"):
            raise ValueError("retrieval.backend must be tfidf or bge")
        for key in ("top_k", "chunk_tokens"):
            if type(retrieval.get(key)) is not int or retrieval[key] < 1:
                raise ValueError(f"retrieval.{key} must be a positive integer")
        generation = raw["generation"]
        allowed_generation = {"provider", "base_url", "api_key_env", "model", "temperature",
                              "max_tokens", "timeout_seconds", "max_retries", "revision", "cache_dir", "device"}
        if set(generation) - allowed_generation:
            raise ValueError("Unknown generation key; store API keys only in the configured environment variable")
        if generation.get("provider") not in ("mock", "deepseek", "local"):
            raise ValueError("generation.provider must be mock, deepseek or local")
        if generation.get("provider") == "local":
            if not generation.get("revision") or generation.get("temperature", 0) != 0:
                raise ValueError("Local experiments require a fixed revision and greedy temperature=0")
        if type(generation.get("max_tokens")) is not int or generation["max_tokens"] < 1:
            raise ValueError("generation.max_tokens must be positive")
        if not 0 <= generation.get("temperature", 0) <= 2:
            raise ValueError("generation.temperature must be between 0 and 2")
        if type(generation.get("max_retries", 2)) is not int or not 0 <= generation.get("max_retries", 2) <= 5:
            raise ValueError("generation.max_retries must be an integer from 0 to 5")
        if generation.get("timeout_seconds", 90) <= 0 or retrieval.get("batch_size", 16) < 1:
            raise ValueError("Timeout and embedding batch size must be positive")
        evaluation = raw["evaluation"]
        variants = evaluation.get("variants", [])
        if not variants or len(variants) != len(set(variants)) or set(variants) - set(VARIANTS):
            raise ValueError(f"evaluation.variants must be unique values from {VARIANTS}")
        if type(evaluation.get("runs")) is not int or evaluation["runs"] < 1:
            raise ValueError("evaluation.runs must be a positive integer")
        return cls(path, raw)

    def data_path(self, name: str) -> Path:
        return (self.path.parent / self.raw["paths"][name]).resolve()

    @property
    def output_dir(self) -> Path:
        return self.data_path("output_dir")

    @property
    def index_path(self) -> Path:
        return self.output_dir / "index.json"

    @property
    def fingerprint(self) -> str:
        # API credentials are read from the environment, never put in configuration.
        return digest(self.raw)
