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

    API_TITLE: str = "Graph RAG API"
    API_VERSION: str = "1.0.0"
    API_DESCRIPTION: str = (
        "FastAPI backend for Graph RAG using Neo4j knowledge graph "
        "and OpenAI. Use the interactive Swagger UI below to test endpoints."
    )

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


@lru_cache()
def get_settings() -> Settings:
    return Settings()

