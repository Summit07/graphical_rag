from typing import List, Optional
from openai import OpenAI

try:
    from backend.config import get_settings
except ImportError:
    from config import get_settings

_client: Optional[OpenAI] = None


def get_openai_client() -> OpenAI:
    """Get or create singleton OpenAI client."""
    global _client
    settings = get_settings()
    missing = settings.validate_openai()
    if missing:
        raise ValueError(f"Missing OpenAI configuration: {', '.join(missing)}")

    if _client is None:
        _client = OpenAI(api_key=settings.OPENAI_API_KEY)
    return _client


def generate_answer(
    question: str,
    facts: List[str],
    client: Optional[OpenAI] = None,
    model: Optional[str] = None,
) -> str:
    """Generate an answer using retrieved graph facts and OpenAI."""
    if client is None:
        client = get_openai_client()

    settings = get_settings()
    selected_model = model or settings.OPENAI_MODEL

    context = "\n".join(facts)

    response = client.chat.completions.create(
        model=selected_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a helpful Graph RAG assistant. "
                    "Answer using only the supplied graph facts. "
                    "Do not invent products, relationships, or sellers. "
                    "If the facts do not answer the question, "
                    "say that the graph does not contain enough information."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Graph facts:\n{context}\n\n"
                    f"Question: {question}\n\n"
                    "Give a clear, simple answer."
                ),
            },
        ],
        temperature=0,
    )

    return response.choices[0].message.content

