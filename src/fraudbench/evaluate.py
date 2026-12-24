import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix


def metrics(labels: pd.Series, risk: pd.Series, threshold: float) -> dict[str, float]:
    y = labels.astype(bool)
    r = risk.reindex(y.index)
    tn, fp, fn, tp = confusion_matrix(y, r >= threshold, labels=[False, True]).ravel()
    return {
        "accuracy": (tp + tn) / len(y),
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn) if tp + fn else 0.0,
        "false_positive_rate": fp / (fp + tn) if fp + tn else 0.0,
        "average_precision": float(average_precision_score(y, r)),
    }


def cohen_kappa(a: list, b: list) -> float:
    """Chance-corrected agreement between two annotators."""
    if len(a) != len(b) or not a:
        raise ValueError("annotations must be non-empty and the same length")
    x, y = np.array(a), np.array(b)
    observed = float(np.mean(x == y))
    expected = sum(float(np.mean(x == c) * np.mean(y == c)) for c in np.union1d(x, y))
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)


def disputed(annotations: pd.DataFrame) -> pd.DataFrame:
    """Rows (account, annotator, label) where annotators disagree, for adjudication."""
    n = annotations.groupby("account")["label"].transform("nunique")
    return annotations[n > 1]
