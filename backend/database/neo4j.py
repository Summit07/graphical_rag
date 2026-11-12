from typing import Any, Dict, List, Optional, Tuple
from neo4j import Driver, GraphDatabase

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


def get_neo4j_driver() -> Driver:
    """Get or create singleton Neo4j driver."""
    global _driver
    settings = get_settings()
    missing = settings.validate_neo4j()
    if missing:
        raise ValueError(f"Missing Neo4j configuration: {', '.join(missing)}")

    if _driver is None:
        _driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD),
        )
    return _driver


def verify_neo4j_connectivity() -> bool:
    """Verify connectivity to the Neo4j instance."""
    try:
        driver = get_neo4j_driver()
        driver.verify_connectivity()
        return True
    except Exception:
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
