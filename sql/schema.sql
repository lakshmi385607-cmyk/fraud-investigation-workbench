-- PostgreSQL schema for transactions and analyst annotations.
CREATE TABLE accounts (
    account_id TEXT PRIMARY KEY,
    device_id  TEXT NOT NULL
);

CREATE TABLE transactions (
    tx_id       TEXT PRIMARY KEY,
    src         TEXT NOT NULL REFERENCES accounts,
    dst         TEXT NOT NULL REFERENCES accounts,
    amount      NUMERIC(14, 2) NOT NULL CHECK (amount > 0),
    occurred_at TIMESTAMPTZ NOT NULL,
    CHECK (src <> dst)
);
CREATE INDEX ON transactions (src, occurred_at);
CREATE INDEX ON transactions (dst, occurred_at);

CREATE TABLE annotations (
    account_id TEXT NOT NULL REFERENCES accounts,
    annotator  TEXT NOT NULL,
    label      TEXT NOT NULL CHECK (label IN ('fraud', 'legitimate', 'unsure')),
    note       TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (account_id, annotator)
);
