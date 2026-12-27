"""Settings (env prefix AITA_, read from backend/.env).

Endpoint topics and the API key default to kaggle/local.json, which
scripts/kaggle_ctl.py creates and also bakes into the Kaggle kernels, so the
backend and the served models agree without copying secrets around.
"""

import json
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent


def _kaggle_local() -> dict:
    path = ROOT_DIR / "kaggle" / "local.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AITA_", env_file=BACKEND_DIR / ".env", extra="ignore")

    # --- where the models run ---
    # "kaggle": vLLM + embed server on Kaggle (ntfy topics, see kaggle/)
    # "ollama": everything on this PC through Ollama (qwen3:8b + bge-m3), no Kaggle needed
    provider: str = "kaggle"
    ollama_base_url: str = "http://localhost:11434"
    ollama_llm_model: str = "qwen3:8b"
    ollama_embed_model: str = "bge-m3"
    ollama_num_ctx: int = 8192  # Ollama's default (2048-4096) is too short for prompt + 6 sources + history
    ollama_keep_alive: str = "30m"
    ollama_warmup: bool = True  # load both models into the GPU when the backend starts
    # the bge-reranker step needs the Kaggle embed server; Ollama has no rerank API
    rerank_enabled: bool = True

    # --- served models (Kaggle, see kaggle/) ---
    llm_ntfy_topic: str = ""
    embed_ntfy_topic: str = ""
    judge_ntfy_topic: str = ""  # judge LLM (critic); default: the llm service on account a3
    api_key: str = ""
    llm_base_url: str = ""  # set to skip ntfy (e.g. a local vLLM/Ollama)
    embed_base_url: str = ""
    endpoint_ttl_seconds: int = 60
    llm_model_name: str = "Qwen/Qwen3-8B"
    llm_timeout_seconds: float = 180.0
    llm_max_tokens: int = 1200
    llm_temperature: float = 0.3
    embed_model_name: str = "BAAI/bge-m3"
    embed_timeout_seconds: float = 60.0
    embed_batch_size: int = 32
    embed_retries: int = 2

    # --- storage ---
    database_path: Path = BACKEND_DIR / "data" / "aita.db"
    log_dir: Path = BACKEND_DIR / "data" / "logs"

    # --- retrieval ---
    rag_top_k: int = 6
    rag_branch_depth: int = 40
    rag_rerank_candidates: int = 20
    rag_bm25_weight: float = 0.5
    rag_rerank_min_score: float = 0.05
    rag_min_sources: int = 4
    rag_chunk_chars: int = 900
    rag_chunk_overlap: int = 120

    # --- web search (Tavily; external, unofficial context) ---
    tavily_api_key: str = ""
    web_max_results: int = 5
    web_search_depth: str = "basic"  # basic = 1 credit, advanced = 2
    web_timeout_seconds: float = 20.0
    # suggest web search when the best KB rerank score is below this (KB has nothing relevant)
    web_suggest_below: float = 0.25
    # ...AND the best bge-m3 cosine is below this (the reranker is weak on vi/zh question vs zh/en chunk;
    # measured: KB-covered questions >= 0.55, general-ML questions <= 0.53)
    web_suggest_cosine_below: float = 0.54

    # --- built-in reasoning (Qwen3 thinking) and turn analysis ---
    # off | auto (think only for problem-solving turns, as classified by the analyzer) | on
    tutor_thinking: str = "auto"
    thinking_budget_tokens: int = 2500  # extra max_tokens for the <think> phase
    analyzer_enabled: bool = True  # LLM classifies each turn (kind, needs_web, ...) before answering

    # --- tutor ---
    max_code_lines: int = 10
    check_max_retries: int = 2
    history_turns: int = 6

    # --- critic / rewriter ---
    critic_enabled: bool = True
    critic_max_tokens: int = 700  # JSON answer only; the thinking budget is added by llm.chat
    rewrite_max_tokens: int = 1200
    critic_temperature: float = 0.2

    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    @property
    def local(self) -> bool:
        return self.provider.strip().lower() == "ollama"

    @property
    def model_label(self) -> str:
        """The model name shown in the UI and written to the log."""
        return self.ollama_llm_model if self.local else self.llm_model_name

    @property
    def embedding_tag(self) -> str:
        """Stored with each chunk vector: vectors from another model/runtime are not mixed."""
        return f"ollama:{self.ollama_embed_model}" if self.local else self.embed_model_name

    def model_post_init(self, __context) -> None:  # noqa: D401
        if self.local:
            self.rerank_enabled = False
        local = _kaggle_local()
        prefix = local.get("ntfy_prefix", "")
        if prefix:
            self.llm_ntfy_topic = self.llm_ntfy_topic or f"{prefix}-llm"
            self.embed_ntfy_topic = self.embed_ntfy_topic or f"{prefix}-embed"
            self.judge_ntfy_topic = self.judge_ntfy_topic or f"{prefix}-llm-a3"
        self.api_key = self.api_key or local.get("api_key", "")


settings = Settings()
