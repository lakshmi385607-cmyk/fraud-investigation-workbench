import pandas as pd
import pytest
from fastapi.testclient import TestClient

from fraudbench.api import create_app
from fraudbench.evaluate import cohen_kappa, disputed, metrics
from fraudbench.features import account_features, ring_scores
from fraudbench.scoring import score_accounts
from fraudbench.synth import generate


@pytest.fixture(scope="module")
def data():
    return generate()


@pytest.fixture(scope="module")
def scores(data):
    return score_accounts(account_features(data.transactions, data.devices))


def test_generator_is_reproducible(data):
    pd.testing.assert_frame_equal(data.transactions, generate().transactions)
    assert (data.transactions["src"] != data.transactions["dst"]).all()
    assert data.labels.sum() == 31


def test_ring_detection():
    t = pd.Timestamp("2030-01-01")
    rows = [("a", "b", 5000, t), ("b", "c", 4900, t), ("c", "a", 4800, t), ("c", "d", 9000, t)]
    tx = pd.DataFrame(rows, columns=["src", "dst", "amount", "timestamp"])
    assert ring_scores(tx) == {"a": 1, "b": 1, "c": 1}


@pytest.mark.parametrize("seed", [1, 7, 42])
def test_detection_quality_across_seeds(seed):
    d = generate(seed=seed)
    s = score_accounts(account_features(d.transactions, d.devices))
    m = metrics(d.labels, s["risk"], 0.6)
    assert m["recall"] > 0.8 and m["false_positive_rate"] < 0.05


def test_flagged_accounts_have_reasons(scores):
    assert scores[scores["risk"] >= 0.6]["reasons"].map(len).min() >= 1


def test_metrics_and_agreement():
    idx = list("abcd")
    m = metrics(pd.Series([1, 1, 0, 0], idx), pd.Series([0.9, 0.1, 0.8, 0.2], idx), 0.5)
    assert m["accuracy"] == m["precision"] == m["recall"] == m["false_positive_rate"] == 0.5
    assert cohen_kappa([1, 0, 1, 0], [1, 0, 1, 0]) == 1
    assert cohen_kappa([1, 1, 0, 0], [1, 0, 1, 0]) == 0
    votes = pd.DataFrame({"account": ["a", "a", "b", "b"], "label": ["fraud", "ok", "ok", "ok"]})
    assert set(disputed(votes)["account"]) == {"a"}


def test_api(data):
    client = TestClient(create_app(data))
    alerts = client.get("/alerts").json()
    top = alerts[0]["account"]
    assert client.get(f"/accounts/{top}").json()["risk"] >= 0.6
    net = client.get(f"/accounts/{top}/network").json()
    assert top in net["nodes"] and net["edges"]
    assert client.get("/accounts/nope").status_code == 404
