# Fraud Investigation Workbench

Finds suspicious accounts in transaction networks and gives investigators the reasons and
connections behind each alert.

> Re-implementation. The original project files were lost in a drive failure. All data here is
> synthetic, with no real accounts or transactions.

## What it does

- **Graph features:** short high-value payment cycles, payer fan-in, pass-through ratio, bursts
  and shared devices.
- **Risk score:** transparent rules (70%) blended with an Isolation Forest anomaly score (30%).
  Labels are used only for evaluation.
- **Investigation API:** ranked alerts with reasons, account detail and counterparty networks.
- **Neo4j loader:** the same data as `(:Account)-[:PAID]->(:Account)` for Cypher exploration.
- **Annotation checks:** Cohen's kappa and a list of disputed labels.

## Run

```bash
pip install -e ".[dev]"
python -m fraudbench --seed 7                      # score and evaluate
uvicorn --factory fraudbench.api:create_app        # docs at http://localhost:8000/docs
pytest
```

Load into Neo4j:

```bash
pip install -e ".[neo4j]"
docker run -d -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/change-me-now neo4j:5
NEO4J_PASSWORD=change-me-now python -m fraudbench.neo4j_store
```

`sql/` has a PostgreSQL schema and investigation queries.

## Reading the evaluation

The CLI reports accuracy, precision, recall, false-positive rate and average precision. On the
synthetic data these are perfect or close to it, because the rules target the same patterns the
generator plants. That checks the pipeline; **it does not estimate performance on real fraud**.
Real use needs labelled cases, a time-based split and thresholds set from investigation capacity.
