#!/usr/bin/env python3
"""
Seed script to populate sample knowledge graph facts into Neo4j.
"""
import sys
from pathlib import Path

# Ensure backend directory is in sys.path
SCRIPTS_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPTS_DIR.parent
PROJECT_ROOT = BACKEND_DIR.parent

for path in [str(BACKEND_DIR), str(PROJECT_ROOT)]:
    if path not in sys.path:
        sys.path.insert(0, path)

try:
    from backend.core.config import get_settings
    from backend.database.neo4j import get_neo4j_driver
except ImportError:
    from core.config import get_settings
    from database.neo4j import get_neo4j_driver

SEED_CYPHER = """
MERGE (rahul:Person {name: 'Rahul'})
MERGE (iphone:Product {name: 'iPhone 16'})
MERGE (case:Product {name: 'Phone Case'})
MERGE (airpods:Product {name: 'AirPods Pro'})
MERGE (apple:Brand {name: 'Apple'})
MERGE (seller:Seller {name: 'Seller ABC'})

MERGE (rahul)-[:PURCHASED]->(iphone)
MERGE (iphone)-[:FREQUENTLY_BOUGHT_WITH]->(case)
MERGE (iphone)-[:MADE_BY]->(apple)
MERGE (iphone)-[:COMPATIBLE_WITH]->(airpods)
MERGE (case)-[:SOLD_BY]->(seller)
"""


def seed_database():
    settings = get_settings()
    print("Connecting to Neo4j at:", settings.NEO4J_URI)
    driver = get_neo4j_driver()

    with driver.session() as session:
        session.run(SEED_CYPHER)
        res = session.run("MATCH (a)-[r]->(b) RETURN count(r) AS rel_count").single()
        print(f"✅ Successfully seeded Neo4j! Total relationships now: {res['rel_count']}")


if __name__ == "__main__":
    seed_database()
