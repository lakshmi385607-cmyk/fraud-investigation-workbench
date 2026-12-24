"""Synthetic transactions with three planted fraud patterns: rings, mules and shared devices."""

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class Dataset:
    transactions: pd.DataFrame  # tx_id, src, dst, amount, timestamp
    devices: pd.DataFrame  # account, device
    labels: pd.Series  # account -> bool


def generate(
    n_accounts: int = 600, n_tx: int = 5000, n_rings: int = 5, n_mules: int = 6, seed: int = 7
) -> Dataset:
    rng = np.random.default_rng(seed)
    accounts = np.array([f"A{i:05d}" for i in range(n_accounts)])
    needed = n_rings * 5 + n_mules
    if needed > n_accounts // 4:
        raise ValueError("too many fraud accounts for this population")
    fraud = rng.choice(accounts, needed, replace=False)
    start = pd.Timestamp("2030-01-01")
    rows: list[tuple] = []

    # Background: a few merchants receive most payments.
    popularity = rng.pareto(1.5, n_accounts) + 0.1
    popularity[np.isin(accounts, fraud)] = 0.1
    popularity /= popularity.sum()
    src = rng.choice(accounts, n_tx)
    dst = rng.choice(accounts, n_tx, p=popularity)
    minutes = rng.uniform(0, 90 * 1440, n_tx)
    amounts = rng.lognormal(3.8, 1.0, n_tx)
    rows += [(s, d, a, m) for s, d, a, m in zip(src, dst, amounts, minutes, strict=True) if s != d]

    devices = {a: f"D{i:05d}" for i, a in enumerate(accounts)}
    # A few innocent households also share a device.
    honest = np.setdiff1d(accounts, fraud)
    for a, b in rng.choice(honest, (n_accounts // 30, 2), replace=False):
        devices[b] = devices[a]

    rings = fraud[: n_rings * 5].reshape(n_rings, 5)
    for ring in rings:
        for _ in range(3):  # money goes round the ring, losing a small fee at each hop
            t, amount = rng.uniform(0, 85 * 1440), rng.uniform(2000, 9000)
            for i in range(5):
                rows.append((ring[i], ring[(i + 1) % 5], amount, t))
                t += rng.uniform(10, 240)
                amount *= 0.98
        for member in ring[1:3]:
            devices[member] = devices[ring[0]]

    for mule in fraud[n_rings * 5 :]:  # many small deposits, then one fast cash-out
        t = rng.uniform(0, 85 * 1440)
        payers = rng.choice(honest, 15, replace=False)
        paid = rng.uniform(200, 900, 15)
        rows += [(p, mule, a, t + rng.uniform(0, 600)) for p, a in zip(payers, paid, strict=True)]
        rows.append((mule, rng.choice(honest), paid.sum() * 0.95, t + 700))

    tx = pd.DataFrame(rows, columns=["src", "dst", "amount", "minute"])
    tx["timestamp"] = start + pd.to_timedelta(tx.pop("minute"), unit="min")
    tx["amount"] = tx["amount"].round(2)
    tx = tx.sort_values("timestamp", ignore_index=True)
    tx.insert(0, "tx_id", [f"T{i:06d}" for i in range(len(tx))])
    dev = pd.DataFrame(devices.items(), columns=["account", "device"])
    return Dataset(tx, dev, pd.Series(np.isin(accounts, fraud), index=accounts, name="is_fraud"))
