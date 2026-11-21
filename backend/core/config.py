import os
from functools import lru_cache
from pathlib import Path
from typing import List, Optional
from dotenv import load_dotenv

# Locate .env in backend directory, or project root directory
CORE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = CORE_DIR.parent
PROJECT_ROOT = BACKEND_DIR.parent

if (BACKEND_DIR / ".env").exists():
    load_dotenv(BACKEND_DIR / ".env")
elif (PROJECT_ROOT / ".env").exists():
    load_dotenv(PROJECT_ROOT / ".env")
else:
    load_dotenv()


class Settings:
    # Neo4j Database Configuration
    NEO4J_URI: Optional[str] = os.getenv("NEO4J_URI")
    NEO4J_USERNAME: Optional[str] = os.getenv("NEO4J_USERNAME")
    NEO4J_PASSWORD: Optional[str] = os.getenv("NEO4J_PASSWORD")

    # OpenAI Configuration
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

    # Groq Configuration
    GROQ_API_KEY: Optional[str] = os.getenv("GROQ_API_KEY")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")

    # TypeSafe Jev (System One Deterministic Decision Model) Configuration
    TYPESAFE_API_KEY: Optional[str] = os.getenv("TYPESAFE_API_KEY")
    JEV_MODEL: str = os.getenv("JEV_MODEL", "jev-latest")
    ENABLE_JEV_DETERMINISTIC: bool = os.getenv("ENABLE_JEV_DETERMINISTIC", "true").lower() in ("true", "1", "yes")
    JEV_CONFIDENCE_THRESHOLD: float = float(os.getenv("JEV_CONFIDENCE_THRESHOLD", "0.75"))

    # Redis & Rate Limiting Configuration
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_PASSWORD: Optional[str] = os.getenv("REDIS_PASSWORD")
    ENABLE_RATE_LIMITING: bool = os.getenv("ENABLE_RATE_LIMITING", "true").lower() in ("true", "1", "yes")
    # Global Rate Limits
    RATE_LIMIT_PER_SEC: int = int(os.getenv("RATE_LIMIT_PER_SEC", "5"))
    BAN_DURATION_SEC_VIOLATION: int = int(os.getenv("BAN_DURATION_SEC_VIOLATION", "1800"))  # 30 mins (1800s)
    RATE_LIMIT_PER_MIN: int = int(os.getenv("RATE_LIMIT_PER_MIN", "250"))
    BAN_DURATION_MIN_VIOLATION: int = int(os.getenv("BAN_DURATION_MIN_VIOLATION", "2400"))  # 40 mins (2400s)
    # Endpoint-Specific Rate Limit for /eval/run (1 req/sec -> 50 mins ban)
    RATE_LIMIT_EVAL_RUN_PER_SEC: int = int(os.getenv("RATE_LIMIT_EVAL_RUN_PER_SEC", "1"))
    BAN_DURATION_EVAL_RUN_VIOLATION: int = int(os.getenv("BAN_DURATION_EVAL_RUN_VIOLATION", "3000"))  # 50 mins (3000s)

    # Multi-Provider Routing & Failover Configuration
    PRIMARY_LLM_PROVIDER: str = os.getenv("PRIMARY_LLM_PROVIDER", "groq").lower()
    ENABLE_LLM_FALLBACK: bool = os.getenv("ENABLE_LLM_FALLBACK", "true").lower() in ("true", "1", "yes")

    # LangSmith Observability Configuration
    LANGCHAIN_TRACING_V2: str = os.getenv("LANGCHAIN_TRACING_V2", "false")
    LANGCHAIN_API_KEY: Optional[str] = os.getenv("LANGCHAIN_API_KEY") or os.getenv("LANGSMITH_API_KEY")
    LANGCHAIN_PROJECT: str = os.getenv("LANGCHAIN_PROJECT") or os.getenv("LANGSMITH_PROJECT", "graph-rag-system")
    LANGCHAIN_ENDPOINT: str = os.getenv("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com")

    API_TITLE: str = "Graph RAG API"
    API_VERSION: str = "1.2.0"
    API_DESCRIPTION: str = (
        "FastAPI backend for Graph RAG with Neo4j, LangGraph orchestration, "
        "OpenAI + Groq multi-LLM failover, LangSmith Observability, and DeepEval evaluation."
    )

    def __init__(self):
        # Propagate LangSmith configuration to environment variables
        # so LangChain, LangSmith SDK, and DeepEval pick them up automatically
        if self.is_langsmith_enabled():
            os.environ["LANGCHAIN_TRACING_V2"] = "true"
            if self.LANGCHAIN_API_KEY:
                os.environ["LANGCHAIN_API_KEY"] = self.LANGCHAIN_API_KEY
                os.environ["LANGSMITH_API_KEY"] = self.LANGCHAIN_API_KEY
            os.environ["LANGCHAIN_PROJECT"] = self.LANGCHAIN_PROJECT
            os.environ["LANGSMITH_PROJECT"] = self.LANGCHAIN_PROJECT
            os.environ["LANGCHAIN_ENDPOINT"] = self.LANGCHAIN_ENDPOINT

        # Propagate Groq API key to environment for langchain-groq and groq client
        if self.GROQ_API_KEY:
            os.environ["GROQ_API_KEY"] = self.GROQ_API_KEY

        # Propagate TypeSafe API key to environment for typesafe-sdk
        if self.TYPESAFE_API_KEY:
            os.environ["TYPESAFE_API_KEY"] = self.TYPESAFE_API_KEY

    def is_langsmith_enabled(self) -> bool:
        return self.LANGCHAIN_TRACING_V2.lower() in ("true", "1", "yes") and bool(self.LANGCHAIN_API_KEY)

    def has_openai(self) -> bool:
        return bool(self.OPENAI_API_KEY and not self.OPENAI_API_KEY.startswith("your_"))

    def has_groq(self) -> bool:
        return bool(self.GROQ_API_KEY and not self.GROQ_API_KEY.startswith("your_"))

    def has_typesafe(self) -> bool:
        return bool(self.TYPESAFE_API_KEY and not self.TYPESAFE_API_KEY.startswith("your_"))

    def is_jev_enabled(self) -> bool:
        return self.ENABLE_JEV_DETERMINISTIC

    def is_rate_limiting_enabled(self) -> bool:
        return self.ENABLE_RATE_LIMITING

    def get_redis_url(self) -> str:
        if self.REDIS_URL:
            return self.REDIS_URL
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/0"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/0"

    def get_active_providers(self) -> List[str]:
        providers = []
        if self.is_jev_enabled():
            providers.append("jev")
        if self.has_openai():
            providers.append("openai")
        if self.has_groq():
            providers.append("groq")
        return providers

    def validate_neo4j(self) -> List[str]:
        missing = []
        if not self.NEO4J_URI:
            missing.append("NEO4J_URI")
        if not self.NEO4J_USERNAME:
            missing.append("NEO4J_USERNAME")
        if not self.NEO4J_PASSWORD:
            missing.append("NEO4J_PASSWORD")
        return missing

    def validate_llm_providers(self) -> List[str]:
        """Ensures at least one LLM provider (OpenAI or Groq) is configured."""
        if not self.has_openai() and not self.has_groq():
            return ["OPENAI_API_KEY or GROQ_API_KEY (at least one is required)"]
        return []

    def validate_openai(self) -> List[str]:
        missing = []
        if not self.OPENAI_API_KEY or self.OPENAI_API_KEY.startswith("your_"):
            missing.append("OPENAI_API_KEY")
        return missing

    def validate_groq(self) -> List[str]:
        missing = []
        if not self.GROQ_API_KEY or self.GROQ_API_KEY.startswith("your_"):
            missing.append("GROQ_API_KEY")
        return missing

    def validate_langsmith(self) -> List[str]:
        missing = []
        if self.LANGCHAIN_TRACING_V2.lower() in ("true", "1", "yes"):
            if not self.LANGCHAIN_API_KEY or self.LANGCHAIN_API_KEY.startswith("your_"):
                missing.append("LANGCHAIN_API_KEY")
        return missing

    def get_missing_configurations(self) -> List[str]:
        missing = []
        missing.extend(self.validate_neo4j())
        missing.extend(self.validate_llm_providers())
        missing.extend(self.validate_langsmith())
        return missing


@lru_cache()
def get_settings() -> Settings:
    return Settings()
