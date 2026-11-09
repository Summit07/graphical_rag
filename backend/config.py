import os
from functools import lru_cache
from pathlib import Path
from typing import List, Optional
from dotenv import load_dotenv

# Locate .env in backend directory, or project root directory
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

if (BASE_DIR / ".env").exists():
    load_dotenv(BASE_DIR / ".env")
elif (PROJECT_ROOT / ".env").exists():
    load_dotenv(PROJECT_ROOT / ".env")
else:
    load_dotenv()


class Settings:
    NEO4J_URI: Optional[str] = os.getenv("NEO4J_URI")
    NEO4J_USERNAME: Optional[str] = os.getenv("NEO4J_USERNAME")
    NEO4J_PASSWORD: Optional[str] = os.getenv("NEO4J_PASSWORD")

    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

    # LangSmith Observability Configuration
    LANGCHAIN_TRACING_V2: str = os.getenv("LANGCHAIN_TRACING_V2", "false")
    LANGCHAIN_API_KEY: Optional[str] = os.getenv("LANGCHAIN_API_KEY") or os.getenv("LANGSMITH_API_KEY")
    LANGCHAIN_PROJECT: str = os.getenv("LANGCHAIN_PROJECT") or os.getenv("LANGSMITH_PROJECT", "graph-rag-system")
    LANGCHAIN_ENDPOINT: str = os.getenv("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com")

    API_TITLE: str = "Graph RAG API"
    API_VERSION: str = "1.1.0"
    API_DESCRIPTION: str = (
        "FastAPI backend for Graph RAG with Neo4j, OpenAI, LangSmith Observability, "
        "and RAGAS pipeline evaluation."
    )

    def __init__(self):
        # Propagate LangSmith configuration to environment variables
        # so LangChain, LangSmith SDK, and RAGAS pick them up automatically
        if self.is_langsmith_enabled():
            os.environ["LANGCHAIN_TRACING_V2"] = "true"
            if self.LANGCHAIN_API_KEY:
                os.environ["LANGCHAIN_API_KEY"] = self.LANGCHAIN_API_KEY
                os.environ["LANGSMITH_API_KEY"] = self.LANGCHAIN_API_KEY
            os.environ["LANGCHAIN_PROJECT"] = self.LANGCHAIN_PROJECT
            os.environ["LANGSMITH_PROJECT"] = self.LANGCHAIN_PROJECT
            os.environ["LANGCHAIN_ENDPOINT"] = self.LANGCHAIN_ENDPOINT

    def is_langsmith_enabled(self) -> bool:
        return self.LANGCHAIN_TRACING_V2.lower() in ("true", "1", "yes") and bool(self.LANGCHAIN_API_KEY)

    def validate_neo4j(self) -> List[str]:
        missing = []
        if not self.NEO4J_URI:
            missing.append("NEO4J_URI")
        if not self.NEO4J_USERNAME:
            missing.append("NEO4J_USERNAME")
        if not self.NEO4J_PASSWORD:
            missing.append("NEO4J_PASSWORD")
        return missing

    def validate_openai(self) -> List[str]:
        missing = []
        if not self.OPENAI_API_KEY:
            missing.append("OPENAI_API_KEY")
        return missing

    def validate_langsmith(self) -> dict:
        return {
            "enabled": self.is_langsmith_enabled(),
            "project": self.LANGCHAIN_PROJECT,
            "has_api_key": bool(self.LANGCHAIN_API_KEY),
            "endpoint": self.LANGCHAIN_ENDPOINT,
        }


@lru_cache()
def get_settings() -> Settings:
    return Settings()
