from fastapi import FastAPI, HTTPException, Query

from .features import account_features, build_graph
from .scoring import score_accounts
from .synth import Dataset, generate


def create_app(data: Dataset | None = None) -> FastAPI:
    data = data or generate()
    graph = build_graph(data.transactions)
    features = account_features(data.transactions, data.devices)
    scores = score_accounts(features)
    app = FastAPI(title="Fraud Investigation Workbench")

    def require(account: str) -> None:
        if account not in scores.index:
            raise HTTPException(404, f"unknown account {account}")

    @app.get("/alerts")
    def alerts(threshold: float = Query(0.6, ge=0, le=1), limit: int = Query(50, ge=1, le=500)):
        hits = scores[scores["risk"] >= threshold].head(limit)
        return hits.reset_index(names="account").to_dict("records")

    @app.get("/accounts/{account}")
    def account_detail(account: str):
        require(account)
        return {
            "account": account,
            **scores.loc[account].to_dict(),
            "features": features.loc[account].to_dict(),
        }

    @app.get("/accounts/{account}/network")
    def network(account: str, min_total: float = Query(0, ge=0)):
        """Direct counterparties of an account."""
        require(account)
        if account not in graph:
            return {"nodes": [account], "edges": []}
        pairs = [*graph.in_edges(account, data=True), *graph.out_edges(account, data=True)]
        edges = [{"src": s, "dst": d, **a} for s, d, a in pairs if a["total"] >= min_total]
        nodes = {account} | {e["src"] for e in edges} | {e["dst"] for e in edges}
        return {"nodes": sorted(nodes), "edges": edges}

    return app
