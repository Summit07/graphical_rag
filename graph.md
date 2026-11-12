# Knowledge Graph Cypher Queries

Use these Cypher queries in the Neo4j Browser UI ([http://localhost:7474/browser/](http://localhost:7474/browser/)) or run `python backend/scripts/seed_graph.py` to seed sample facts into your database.

---

## 🚀 Seed Query

```cypher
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
MERGE (case)-[:SOLD_BY]->(seller);
```

---

## 🔍 Verification Queries

### 1. Inspect all nodes and relationships
```cypher
MATCH (n) OPTIONAL MATCH (n)-[r]->(m)
RETURN n, r, m;
```

### 2. View all facts in Graph RAG format
```cypher
MATCH (a)-[r]->(b)
RETURN a.name AS source, type(r) AS relationship, b.name AS target
ORDER BY source;
```

### 3. Clear database (Warning: Deletes all graph data)
```cypher
MATCH (n) DETACH DELETE n;
```
