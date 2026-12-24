"""Risk = transparent rules blended with an unsupervised anomaly score. Labels are never used."""

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

RULES = {
    "ring": (0.6, "Member of a short high-value payment cycle"),
    "mule": (0.6, "Large inflow from many payers passed straight on"),
    "device": (0.2, "Shares a device with other accounts"),
}


def rule_hits(f: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ring": f["ring_count"] > 0,
            "mule": (f["n_payers"] >= 10)
            & (f["pass_through"] > 0.7)
            & (f["max_sent"] > 0.5 * f["sent"])
            & (f["received"] > 2000),
            "device": f["device_sharing"] > 0,
        }
    )


def anomaly_score(f: pd.DataFrame, seed: int = 0) -> pd.Series:
    x = np.log1p(f)
    raw = -IsolationForest(n_estimators=300, random_state=seed).fit(x).score_samples(x)
    return pd.Series(raw, index=f.index).rank(pct=True)


def score_accounts(f: pd.DataFrame, rule_weight: float = 0.7) -> pd.DataFrame:
    hits = rule_hits(f)
    weights = pd.Series({k: w for k, (w, _) in RULES.items()})
    rules = (hits * weights).sum(axis=1).clip(upper=1.0)
    anomaly = anomaly_score(f)
    out = pd.DataFrame({"rule_score": rules, "anomaly_score": anomaly})
    out["risk"] = rule_weight * rules + (1 - rule_weight) * anomaly
    out["reasons"] = [[RULES[c][1] for c in hits.columns if row[c]] for _, row in hits.iterrows()]
    return out.sort_values("risk", ascending=False)
