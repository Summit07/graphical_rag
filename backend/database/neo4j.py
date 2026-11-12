import logging
from typing import Any, Dict, List, Optional, Tuple
from neo4j import Driver, GraphDatabase

logger = logging.getLogger(__name__)

try:
    from langsmith import traceable
except ImportError:
    def traceable(*args, **kwargs):
        def decorator(fn):
            return fn
        return decorator

try:
    from backend.core.config import get_settings
except ImportError:
    from core.config import get_settings

_driver: Optional[Driver] = None


def normalize_neo4j_uri(uri: str) -> str:
    """
    Normalizes Neo4j URIs.
    If a user accidentally provides the web browser console URL (http://localhost:7474),
    automatically converts it to the binary protocol (neo4j://localhost:7687 or bolt://localhost:7687).
    """
    if not uri:
        return uri
    trimmed = uri.strip().rstrip("/")
    if trimmed.startswith("http://") or trimmed.startswith("https://"):
        is_secure = trimmed.startswith("https://")
        scheme = "neo4j+s://" if is_secure else "neo4j://"
        cleaned = trimmed.replace("https://", "").replace("http://", "")
        if ":7474" in cleaned:
            cleaned = cleaned.replace(":7474", ":7687")
        elif ":" not in cleaned:
            cleaned = f"{cleaned}:7687"
        normalized = f"{scheme}{cleaned}"
        logger.info(
            f"Normalized Neo4j HTTP URL '{uri}' to binary protocol '{normalized}'"
        )
        return normalized
    return trimmed


def get_neo4j_driver() -> Driver:
    """Get or create singleton Neo4j driver."""
    global _driver
    settings = get_settings()
    missing = settings.validate_neo4j()
    if missing:
        raise ValueError(f"Missing Neo4j configuration: {', '.join(missing)}")

    raw_uri = settings.NEO4J_URI or "neo4j://localhost:7687"
    normalized_uri = normalize_neo4j_uri(raw_uri)

    if _driver is None:
        try:
            _driver = GraphDatabase.driver(
                normalized_uri,
                auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD),
            )
        except Exception as exc:
            # Fallback attempt with bolt:// if neo4j:// routing fails on local single-instance
            if normalized_uri.startswith("neo4j://"):
                fallback_bolt = normalized_uri.replace("neo4j://", "bolt://", 1)
                logger.warning(
                    f"Connection with '{normalized_uri}' encountered error: {exc}. Retrying with '{fallback_bolt}'..."
                )
                _driver = GraphDatabase.driver(
                    fallback_bolt,
                    auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD),
                )
            else:
                raise exc

    return _driver


def verify_neo4j_connectivity() -> bool:
    """Verify connectivity to the Neo4j instance."""
    try:
        driver = get_neo4j_driver()
        driver.verify_connectivity()
        return True
    except Exception as exc:
        logger.warning(f"Neo4j connectivity check failed: {exc}")
        return False


def close_neo4j_driver():
    """Close the active Neo4j driver connection."""
    global _driver
    if _driver is not None:
        try:
            _driver.close()
        finally:
            _driver = None


@traceable(name="Neo4j Fact Retrieval", run_type="retriever")
def retrieve_graph_facts(driver: Driver, limit: int = 200) -> Tuple[List[str], List[Dict[str, Any]]]:
    """
    Retrieve facts stored as nodes and relationships from Neo4j.
    Instrumented with LangSmith @traceable for end-to-end retriever observability.

    Returns:
        tuple: (list of formatted string facts, list of structured fact dicts)
    """
    query = """
    MATCH (a)-[r]->(b)
    RETURN a.name AS source,
           type(r) AS relationship,
           b.name AS target
    ORDER BY source
    LIMIT $limit
    """

    with driver.session() as session:
        records = session.run(query, limit=limit)
        facts: List[str] = []
        structured: List[Dict[str, Any]] = []

        for record in records:
            source = str(record["source"] or "")
            rel = str(record["relationship"] or "")
            target = str(record["target"] or "")
            fact_str = f"{source} -[{rel}]-> {target}"

            facts.append(fact_str)
            structured.append({
                "source": source,
                "relationship": rel,
                "target": target,
                "text": fact_str,
            })

    return facts, structured
