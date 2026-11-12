import logging
from typing import List, Optional
from openai import OpenAI

logger = logging.getLogger(__name__)

try:
    from langsmith import traceable
    from langsmith.wrappers import wrap_openai
except ImportError:
    def traceable(*args, **kwargs):
        def decorator(fn):
            return fn
        return decorator

    def wrap_openai(client):
        return client

try:
    from backend.core.config import get_settings
except ImportError:
    from core.config import get_settings

_openai_client: Optional[OpenAI] = None
_groq_client: Optional[OpenAI] = None


def get_openai_client() -> OpenAI:
    """
    Get or create singleton OpenAI client wrapped with LangSmith observability.
    Logs token usage, latency, prompt parameters, and completions to LangSmith.
    """
    global _openai_client
    settings = get_settings()
    missing = settings.validate_openai()
    if missing:
        raise ValueError(f"Missing OpenAI configuration: {', '.join(missing)}")

    if _openai_client is None:
        raw_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        _openai_client = wrap_openai(raw_client)
    return _openai_client


def get_groq_client() -> OpenAI:
    """
    Get or create singleton Groq client via OpenAI-compatible endpoint,
    wrapped with LangSmith observability.
    """
    global _groq_client
    settings = get_settings()
    missing = settings.validate_groq()
    if missing:
        raise ValueError(f"Missing Groq configuration: {', '.join(missing)}")

    if _groq_client is None:
        raw_client = OpenAI(
            api_key=settings.GROQ_API_KEY,
            base_url="https://api.groq.com/openai/v1",
        )
        _groq_client = wrap_openai(raw_client)
    return _groq_client


SYSTEM_PROMPT = (
    "You are a helpful Graph RAG assistant. "
    "Answer using only the supplied graph facts. "
    "Do not invent products, relationships, or sellers. "
    "If the facts do not answer the question, "
    "say that the graph does not contain enough information."
)


@traceable(name="OpenAI LLM Generation", run_type="llm")
def call_openai_llm(
    question: str,
    facts: List[str],
    model: Optional[str] = None,
) -> str:
    """Generate answer using OpenAI model."""
    client = get_openai_client()
    settings = get_settings()
    selected_model = model or settings.OPENAI_MODEL

    context = "\n".join(facts)
    response = client.chat.completions.create(
        model=selected_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Graph facts:\n{context}\n\nQuestion: {question}\n\nGive a clear, simple answer.",
            },
        ],
        temperature=0,
    )
    return response.choices[0].message.content


@traceable(name="Groq LLM Generation", run_type="llm")
def call_groq_llm(
    question: str,
    facts: List[str],
    model: Optional[str] = None,
) -> str:
    """Generate answer using Groq model via ultra-fast LPU inference."""
    client = get_groq_client()
    settings = get_settings()
    selected_model = model or settings.GROQ_MODEL

    context = "\n".join(facts)
    response = client.chat.completions.create(
        model=selected_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Graph facts:\n{context}\n\nQuestion: {question}\n\nGive a clear, simple answer.",
            },
        ],
        temperature=0,
    )
    return response.choices[0].message.content
