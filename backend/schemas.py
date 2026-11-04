from typing import List, Optional
from pydantic import BaseModel, Field


class FactItem(BaseModel):
    """Structured representation of a single graph fact."""
    source: str = Field(..., description="Source node name", example="iPhone 16")
    relationship: str = Field(..., description="Relationship type", example="FREQUENTLY_BOUGHT_WITH")
    target: str = Field(..., description="Target node name", example="Phone Case")
    text: str = Field(..., description="String representation", example="iPhone 16 -[FREQUENTLY_BOUGHT_WITH]-> Phone Case")


class FactsResponse(BaseModel):
    """Response containing retrieved graph facts."""
    facts: List[str] = Field(
        ...,
        description="List of graph facts formatted as: source -[RELATIONSHIP]-> target",
        example=[
            "Rahul -[PURCHASED]-> iPhone 16",
            "iPhone 16 -[FREQUENTLY_BOUGHT_WITH]-> Phone Case",
            "iPhone 16 -[MADE_BY]-> Apple",
            "iPhone 16 -[COMPATIBLE_WITH]-> AirPods Pro",
            "Phone Case -[SOLD_BY]-> Seller ABC",
        ],
    )
    structured_facts: List[FactItem] = Field(
        default_factory=list,
        description="Structured representation with source, relationship, and target",
    )
    count: int = Field(..., description="Total number of facts retrieved", example=5)


class AskRequest(BaseModel):
    """Request payload to ask a question using Graph RAG."""
    question: str = Field(
        ...,
        description="Question to answer using the Neo4j knowledge graph",
        example="Who sells the phone case related to iPhone 16?",
    )
    limit: Optional[int] = Field(
        default=200,
        ge=1,
        le=1000,
        description="Maximum number of graph facts to retrieve for context",
        example=200,
    )


class AskResponse(BaseModel):
    """Response containing the generated answer and retrieved context."""
    question: str = Field(..., example="Who sells the phone case related to iPhone 16?")
    answer: str = Field(..., example="Seller ABC sells the phone case related to iPhone 16.")
    facts_count: int = Field(..., description="Number of facts used as context", example=5)
    facts: List[str] = Field(
        ...,
        description="Graph facts retrieved and used as context",
        example=[
            "Rahul -[PURCHASED]-> iPhone 16",
            "iPhone 16 -[FREQUENTLY_BOUGHT_WITH]-> Phone Case",
            "iPhone 16 -[MADE_BY]-> Apple",
            "iPhone 16 -[COMPATIBLE_WITH]-> AirPods Pro",
            "Phone Case -[SOLD_BY]-> Seller ABC",
        ],
    )


class HealthResponse(BaseModel):
    """Health check status of the backend, Neo4j, and OpenAI."""
    status: str = Field(..., example="healthy")
    neo4j_connected: bool = Field(..., example=True)
    openai_configured: bool = Field(..., example=True)
    neo4j_uri: Optional[str] = Field(None, example="neo4j+s://xxx.databases.neo4j.io")
    openai_model: str = Field(..., example="gpt-4.1-mini")
    missing_configurations: List[str] = Field(default_factory=list, example=[])
    message: str = Field(..., example="Graph RAG API is operational.")

