import networkx as nx
import numpy as np
import pandas as pd


def build_graph(tx: pd.DataFrame) -> nx.DiGraph:
    g = nx.DiGraph()
    grouped = tx.groupby(["src", "dst"])["amount"].agg(["sum", "count"])
    g.add_edges_from(
        (s, d, {"total": float(r["sum"]), "count": int(r["count"])})
        for (s, d), r in grouped.iterrows()
    )
    return g


def ring_scores(tx: pd.DataFrame, min_amount: float = 1000, max_len: int = 6) -> dict[str, int]:
    """Number of short, high-value cycles each account belongs to."""
    g = build_graph(tx[tx["amount"] >= min_amount])
    counts: dict[str, int] = {}
    for cycle in nx.simple_cycles(g, length_bound=max_len):
        if len(cycle) >= 3:
            for node in cycle:
                counts[node] = counts.get(node, 0) + 1
    return counts


def account_features(tx: pd.DataFrame, devices: pd.DataFrame) -> pd.DataFrame:
    accounts = pd.Index(devices["account"].unique(), name="account")
    out, inc = tx.groupby("src")["amount"], tx.groupby("dst")["amount"]
    f = pd.DataFrame(index=accounts)
    f["sent"], f["received"] = out.sum(), inc.sum()
    f["max_sent"] = out.max()
    f["n_payers"] = tx.groupby("dst")["src"].nunique()
    f["n_payees"] = tx.groupby("src")["dst"].nunique()
    f = f.fillna(0.0)
    # Near 1 when money leaves as fast as it arrives.
    high = f[["sent", "received"]].max(axis=1).replace(0, np.nan)
    f["pass_through"] = (f[["sent", "received"]].min(axis=1) / high).fillna(0.0)
    # Share of everything received that arrived on the busiest day.
    daily = tx.groupby(["dst", tx["timestamp"].dt.floor("D")])["amount"].sum()
    f["burst"] = (daily.groupby(level=0).max() / f["received"]).reindex(accounts).fillna(0.0)
    f["ring_count"] = pd.Series(ring_scores(tx), dtype=float).reindex(accounts).fillna(0.0)
    sharing = devices.groupby("device")["account"].transform("nunique")
    f["device_sharing"] = pd.Series(sharing.values, index=devices["account"]) - 1.0
    return f
