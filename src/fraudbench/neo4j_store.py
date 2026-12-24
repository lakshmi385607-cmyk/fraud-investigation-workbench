"""Load the dataset into Neo4j for interactive investigation. Requires the `neo4j` extra."""

import os

from .synth import Dataset, generate

SCHEMA = [
    "CREATE CONSTRAINT account_id IF NOT EXISTS FOR (a:Account) REQUIRE a.id IS UNIQUE",
    "CREATE CONSTRAINT device_id IF NOT EXISTS FOR (d:Device) REQUIRE d.id IS UNIQUE",
]
LOAD_DEVICES = """
UNWIND $rows AS row
MERGE (a:Account {id: row.account})
MERGE (d:Device {id: row.device})
MERGE (a)-[:USES]->(d)
"""
LOAD_TX = """
UNWIND $rows AS row
MATCH (s:Account {id: row.src}), (t:Account {id: row.dst})
MERGE (s)-[p:PAID {tx_id: row.tx_id}]->(t)
SET p.amount = row.amount, p.at = datetime(row.timestamp)
"""
FIND_RINGS = """
MATCH path = (a:Account)-[:PAID*3..6]->(a)
WHERE all(p IN relationships(path) WHERE p.amount >= $min_amount)
RETURN [n IN nodes(path) | n.id] AS ring
LIMIT $limit
"""


def load(driver, data: Dataset, batch: int = 1000) -> None:
    stamps = data.transactions["timestamp"].map(lambda t: t.isoformat())
    tx = data.transactions.assign(timestamp=stamps)
    with driver.session() as session:
        for statement in SCHEMA:
            session.run(statement).consume()
        for query, frame in ((LOAD_DEVICES, data.devices), (LOAD_TX, tx)):
            rows = frame.to_dict("records")
            for i in range(0, len(rows), batch):
                session.run(query, rows=rows[i : i + batch]).consume()


if __name__ == "__main__":
    from neo4j import GraphDatabase

    auth = (os.getenv("NEO4J_USER", "neo4j"), os.environ["NEO4J_PASSWORD"])
    with GraphDatabase.driver(os.getenv("NEO4J_URI", "bolt://localhost:7687"), auth=auth) as d:
        load(d, generate())
