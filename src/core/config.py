"""Конфигурация приложения."""
from __future__ import annotations

from pathlib import Path
import yaml
from pydantic import BaseModel, Field
class TelegramConfig(BaseModel):
    token: str = ""


class RAGConfig(BaseModel):
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    top_k: int = 5
    chunk_size: int = 512
    chunk_overlap: int = 64


class LLMConfig(BaseModel):
    provider: str = "openai"  # openai | openrouter
    base_url: str = ""       # для OpenRouter: https://openrouter.ai/api/v1
    model: str = "gpt-4o-mini"
    api_key: str = ""
    max_tokens: int = 1024
    temperature: float = 0.3


class PolicyConfig(BaseModel):
    require_sources_for_advice: bool = True
    max_risk_for_direct_answer: str = "medium"  # low | medium | high
    disclaimer_required: bool = True


class PathsConfig(BaseModel):
    corpus_dir: str = "data/corpus"
    vector_store_path: str = "data/vector_store"
    logs_dir: str = "logs"
    experiments_output: str = "experiments/outputs"
    admin_rules_path: str = "data/admin/policy_overrides.yaml"


class AdminConfig(BaseModel):
    telegram_ids: list[int] = Field(default_factory=lambda: [1210635204])  # ID админов, только они видят /admin


class LoggingConfig(BaseModel):
    level: str = "INFO"
    format: str = "json"


class AppConfig(BaseModel):
    telegram: TelegramConfig = Field(default_factory=TelegramConfig)
    rag: RAGConfig = Field(default_factory=RAGConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    policy: PolicyConfig = Field(default_factory=PolicyConfig)
    paths: PathsConfig = Field(default_factory=PathsConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    admin: AdminConfig = Field(default_factory=AdminConfig)

    @classmethod
    def from_yaml(cls, path: str | Path) -> AppConfig:
        p = Path(path)
        if not p.exists():
            return cls()
        with open(p, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return cls(**data)


_config: AppConfig | None = None


def load_config(path: str | Path | None = None) -> AppConfig:
    global _config
    if path is None:
        for candidate in ["config.yaml", "config.yml", "config.example.yaml"]:
            if Path(candidate).exists():
                path = candidate
                break
    _config = AppConfig.from_yaml(path or "config.yaml")
    return _config


def get_config() -> AppConfig:
    global _config
    if _config is None:
        load_config()
    assert _config is not None
    return _config
