-- Round 5, before the scenarios: does Aurora DSQL accept the BEGIN that the scenarios use?
-- If a BEGIN fails, the next SELECT runs on its own (autocommit) and still returns its row,
-- so judge each level by the BEGIN line, not by the row.
SELECT version();
SHOW transaction_isolation;
BEGIN ISOLATION LEVEL REPEATABLE READ;
SELECT 1 AS rr_ok;
COMMIT;
BEGIN ISOLATION LEVEL READ COMMITTED;
SELECT 1 AS rc_ok;
COMMIT;
