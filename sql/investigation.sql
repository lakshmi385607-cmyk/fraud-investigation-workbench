-- Accounts paid by many distinct payers in one day (possible mules).
SELECT dst AS account_id, date_trunc('day', occurred_at) AS day,
       count(DISTINCT src) AS payers, sum(amount) AS received
FROM transactions
GROUP BY 1, 2
HAVING count(DISTINCT src) >= 10
ORDER BY received DESC;

-- Devices used by more than one account.
SELECT device_id, array_agg(account_id ORDER BY account_id) AS accounts
FROM accounts
GROUP BY device_id
HAVING count(*) > 1;

-- Accounts whose annotators disagree and need adjudication.
SELECT account_id, array_agg(annotator || ': ' || label) AS votes
FROM annotations
GROUP BY account_id
HAVING count(DISTINCT label) > 1;
