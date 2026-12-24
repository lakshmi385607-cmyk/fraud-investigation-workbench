"""Score a synthetic dataset and print the evaluation."""

import argparse

from .evaluate import metrics
from .features import account_features
from .scoring import score_accounts
from .synth import generate

parser = argparse.ArgumentParser(prog="fraudbench")
parser.add_argument("--seed", type=int, default=7)
parser.add_argument("--threshold", type=float, default=0.6)
args = parser.parse_args()

data = generate(seed=args.seed)
scores = score_accounts(account_features(data.transactions, data.devices))
print(scores.head(10).drop(columns="reasons").round(3).to_string(), "\n")
for name, value in metrics(data.labels, scores["risk"], args.threshold).items():
    print(f"{name:20s} {value:.3f}")
