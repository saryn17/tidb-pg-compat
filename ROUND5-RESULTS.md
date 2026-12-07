# Results (round 5): comparison with Aurora DSQL

**English** | [日本語](ROUND5-RESULTS.ja.md)

This page has the results of running the steps behind findings No. 11 and No. 12 in [FINDINGS.md](FINDINGS.md) on Amazon Aurora DSQL, set next to the PostgreSQL 17 and TiDB logs of rounds 1 and 2. No. 11: in REPEATABLE READ, `SELECT ... FOR UPDATE` returns an old value and `40001` comes at COMMIT. No. 12: an UPDATE in REPEATABLE READ reports success, and `40001` comes at COMMIT. The Aurora DSQL documentation says that `SELECT ... FOR UPDATE` takes no lock and that conflicts are found at commit time ([Concurrency control in Aurora DSQL](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/working-with-concurrency-control.html)). It does not say which value `FOR UPDATE` returns for a row that another transaction changed and committed after the snapshot.

Only the four existing scenarios were run on DSQL, without changes. PostgreSQL 17 and TiDB were not run again. Their logs are linked, and the claims about them are checked by script on those logs. The DSQL results are not added to the numbered findings.

The format is the same as [ROUND3-RESULTS.md](ROUND3-RESULTS.md). The log excerpts were embedded by script from the files in `results/`. The 3-run match, the expected values, whether a step waited, the number of logs and the exit code at the end of each log were checked by script at generation. If any of them does not hold, generation stops.

## Environment

- Aurora DSQL: a single-Region cluster in us-east-1. The connection uses the `admin` role and an IAM auth token that the AWS CLI made on this machine (valid for 15 minutes). Server: `160016 | PostgreSQL 16` (checked by script in the headers of 14 logs)
- psql is the same `postgres:17.12` image as for the other targets, with `sslmode=verify-full`
- Each scenario was run 3 times on DSQL in REPEATABLE READ. The wait threshold is 5 seconds, as in rounds 1 and 2: a step with no reply within 5 seconds is recorded as waiting
- PostgreSQL 17 is 17.12 in local Docker. TiDB is TiDB Cloud Starter (PostgreSQL compatible, us-east-1). Their logs are from rounds 1 and 2. PostgreSQL 17 ran the three round 2 scenarios once each

## When the snapshot is taken

The DSQL documentation says: "For explicit transactions, Aurora DSQL takes a snapshot when it processes `BEGIN` or `START TRANSACTION`. This differs from PostgreSQL, where a `REPEATABLE READ` transaction takes its snapshot when the first statement that requires one runs." In all four scenarios, B's `BEGIN` is step 2 and B's first statement is step 4. A's COMMIT is step 5, 5, 7 and 6, in the order of the scenarios below. Both points come before A's COMMIT, so in all three databases A's change is committed after B's snapshot.

## Precheck (once)

`sql/r5_dsql_precheck.sql`, run at 2026-12-05 16:16:33 JST (2026-12-05T07:16:33Z) ([r5_dsql_precheck_20261205-161635.txt](results/dsql/r5_dsql_precheck_20261205-161635.txt)):

```text
-- Round 5, before the scenarios: does Aurora DSQL accept the BEGIN that the scenarios use?
-- If a BEGIN fails, the next SELECT runs on its own (autocommit) and still returns its row,
-- so judge each level by the BEGIN line, not by the row.
SELECT version();
    version    
---------------
 PostgreSQL 16
(1 row)

SHOW transaction_isolation;
 transaction_isolation 
-----------------------
 repeatable read
(1 row)

BEGIN ISOLATION LEVEL REPEATABLE READ;
BEGIN
SELECT 1 AS rr_ok;
 rr_ok 
-------
     1
(1 row)

COMMIT;
COMMIT
BEGIN ISOLATION LEVEL READ COMMITTED;
ERROR:  0A000: Unsupported isolation level: READ COMMITTED
SELECT 1 AS rc_ok;
 rc_ok 
-------
     1
(1 row)

COMMIT;
WARNING:  25P01: there is no transaction in progress
COMMIT

# psql exit code: 0
```

- Checked by script: the output has a line `PostgreSQL 16`, a line `repeatable read`, exactly 1 line `BEGIN`, a line containing `0A000: Unsupported isolation level: READ COMMITTED` (checked in 1 log)
- `BEGIN ISOLATION LEVEL REPEATABLE READ` was accepted. `BEGIN ISOLATION LEVEL READ COMMITTED` gave `0A000`. For `BEGIN`, the [supported SQL page](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/working-with-postgresql-compatibility-supported-sql-features.html) lists `ISOLATION LEVEL REPEATABLE READ` only
- The `rc_ok` row comes from a SELECT that ran on its own after the failed BEGIN, not inside a READ COMMITTED transaction. The COMMIT after it printed `25P01: there is no transaction in progress`

## Summary

| Scenario (finding) | Database | Did B's `FOR UPDATE` or UPDATE wait? | What B got | B's UPDATE | Statement that gave `40001` | Final value |
|---|---|---|---|---|---|---|
| `mr-forupdate` (No. 11) | PostgreSQL 17 | Waited for A's COMMIT | Nothing. The `FOR UPDATE` itself failed | Not run (`25P02`, the transaction had failed) | B's `FOR UPDATE` (step 4) | `v = 1` |
| | TiDB | Waited for A's COMMIT | `(1, 0)`, the value before A's change | `UPDATE 1` | B's COMMIT (step 9) | `v = 1` |
| | Aurora DSQL | Did not wait | `(1, 0)`, the value before A's change | `UPDATE 1` | B's COMMIT (step 9) | `v = 1` |
| `r2-cx-c-lock` (No. 11) | PostgreSQL 17 | Waited for A's COMMIT. C's UPDATE (step 7) did not wait | Nothing. The `FOR UPDATE` itself failed | None in this scenario | B's `FOR UPDATE` (step 4) | `v = 101` |
| | TiDB | Waited for A's COMMIT. C's UPDATE (step 7) waited for B's COMMIT | `(1, 0)` | None in this scenario | B's COMMIT (step 9) | `v = 101` |
| | Aurora DSQL | Did not wait. C's UPDATE (step 7) did not wait | `(1, 0)` | None in this scenario | B's COMMIT (step 9) | `v = 101` |
| `r2-c7-returning` (No. 12) | PostgreSQL 17 | B's UPDATE waited for A's COMMIT | Nothing. The UPDATE failed | `40001` | B's UPDATE (step 6) | `balance = 90` |
| | TiDB | B's UPDATE waited for A's COMMIT | `RETURNING` 80, and 80 from B's SELECT (step 9) | `UPDATE 1` | B's COMMIT (step 10) | `balance = 90` |
| | Aurora DSQL | Did not wait | `RETURNING` 80, and 80 from B's SELECT (step 9) | `UPDATE 1` | B's COMMIT (step 10) | `balance = 90` |
| `r2-version` (No. 12) | PostgreSQL 17 | Did not wait (A had already committed) | Nothing. The UPDATE failed | `40001` | B's UPDATE (step 7) | `qty = 5, version = 1` |
| | TiDB | Did not wait | The row still matched `version = 0` | `UPDATE 1` | B's COMMIT (step 8) | `qty = 5, version = 1` |
| | Aurora DSQL | Did not wait | The row still matched `version = 0` | `UPDATE 1` | B's COMMIT (step 8) | `qty = 5, version = 1` |

## TiDB and DSQL: what was the same and what differed

The same in all four scenarios:

- B's `FOR UPDATE`, B's `UPDATE ... RETURNING` and B's `UPDATE ... WHERE version = 0` worked on the value from before A's commit, and reported success
- `40001` came at B's COMMIT, not at the statement that read or wrote the row
- The final values were the same as on PostgreSQL 17

Different:

- Waiting. On TiDB, B's `FOR UPDATE` (`mr-forupdate`, `r2-cx-c-lock`) and B's UPDATE (`r2-c7-returning`) waited until A's COMMIT, and C's UPDATE in `r2-cx-c-lock` waited until B's COMMIT. On DSQL, no step waited
- The text of the `40001` error. TiDB printed `could not serialize access due to concurrent update`, the same text as PostgreSQL. DSQL printed `change conflicts with another transaction (OC000)`

## The DSQL documentation and the measurements

- [Concurrency control in Aurora DSQL](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/working-with-concurrency-control.html) says of `SELECT ... FOR UPDATE`: "Declares that Aurora DSQL adjudicates the selected rows as if the transaction writes to them. If another transaction runs `UPDATE`, `DELETE`, `SELECT ... FOR UPDATE`, or `SELECT ... FOR KEY SHARE` on the same row and commits first, the transaction that ran `SELECT ... FOR UPDATE` fails with an `OC000` response." In `r2-cx-c-lock`, B wrote nothing after its `FOR UPDATE`, and its COMMIT failed with `OC000`
- The page does not say which value `FOR UPDATE` returns. On DSQL it returned the value from before A's commit (`mr-forupdate`, `r2-cx-c-lock`)
- The page shows the error as `ERROR: change conflicts with another transaction (OC000) (SQLSTATE 40001)`. psql, which runs with `VERBOSITY=verbose` here, printed `ERROR:  40001: change conflicts with another transaction (OC000)`. The SQLSTATE and the message are the same
- No sentence on the pages cited here disagreed with the measurements

## Scenarios

### `mr-forupdate` (No. 11)

A changes the row and does not commit yet. B runs `SELECT ... WHERE v = 0 FOR UPDATE`, which only the old version of the row matches. A commits. B reads the table, updates the row and commits.

- Run at (DSQL): 2026-12-05 16:16:56 JST (2026-12-05T07:16:56Z)
- Reproduced on DSQL: 3 runs match in the SQL, output and waiting of every step: `results/dsql/mr-forupdate_RR_run1_20261205-161706.txt`, `results/dsql/mr-forupdate_RR_run2_20261205-161715.txt`, `results/dsql/mr-forupdate_RR_run3_20261205-161725.txt`
- DSQL, checked by script: step 4 did not wait (checked in 3 logs); the output of step 4 has no line containing `ERROR`, a line `1 | 0` (checked in 3 logs); the output of step 8 has a line `UPDATE 1` (checked in 3 logs); the output of step 9 has a line containing `40001`, a line containing `OC000` (checked in 3 logs); the output of step 10 has a line `1 | 1` (checked in 3 logs)
- PostgreSQL 17, checked by script ([run 1](results/pg17/mr-forupdate_RR_run1_20261203-172427.txt)): step 4 waited (checked in 3 logs); the output of step 4 has a line containing `40001` (checked in 3 logs); the output of step 8 has a line containing `25P02` (checked in 3 logs); the output of step 10 has a line `1 | 1` (checked in 3 logs)
- TiDB, checked by script ([run 1](results/tidb/mr-forupdate_RR_run1_20261203-172641.txt)): step 4 waited (checked in 3 logs); the output of step 4 has no line containing `ERROR`, a line `1 | 0` (checked in 3 logs); the output of step 8 has a line `UPDATE 1` (checked in 3 logs); the output of step 9 has a line containing `40001` (checked in 3 logs); the output of step 10 has a line `1 | 1` (checked in 3 logs). These round 1 logs have no TiDB build in their header

DSQL ([mr-forupdate_RR_run1_20261205-161706.txt](results/dsql/mr-forupdate_RR_run1_20261205-161706.txt)):

```text
## mr-forupdate / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.144s, done   2.344s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.344s, done   2.637s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.637s, done   2.856s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   2.856s, done   3.148s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   3.148s, done   3.355s]
        | COMMIT;
        | COMMIT
step  6 B  (record) nothing was waiting (the earlier step had already finished)
step  7 B  [sent   3.355s, done   3.554s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   3.554s, done   3.757s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1;
        | UPDATE 1
step  9 B  [sent   3.757s, done   3.976s]
        | COMMIT;
        | ERROR:  40001: change conflicts with another transaction (OC000)
step 10 A  [sent   3.976s, done   4.179s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

Setup (DSQL, run 1):

```text
DROP TABLE IF EXISTS t_lock;
NOTICE:  00000: table "t_lock" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1364
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-cx-c-lock` (No. 11)

As `mr-forupdate`, but B locks the row by its key (`WHERE id = 1 FOR UPDATE`). After B's `FOR UPDATE` returns, a third session C updates the same row without a transaction block.

- Run at (DSQL): 2026-12-05 16:17:49 JST (2026-12-05T07:17:49Z)
- Reproduced on DSQL: 3 runs match in the SQL, output and waiting of every step: `results/dsql/r2-cx-c-lock_RR_run1_20261205-161759.txt`, `results/dsql/r2-cx-c-lock_RR_run2_20261205-161810.txt`, `results/dsql/r2-cx-c-lock_RR_run3_20261205-161820.txt`
- DSQL, checked by script: step 4 did not wait (checked in 3 logs); step 7 did not wait (checked in 3 logs); the output of step 4 has no line containing `ERROR`, a line `1 | 0` (checked in 3 logs); the output of step 7 has a line `UPDATE 1` (checked in 3 logs); the output of step 9 has a line containing `40001`, a line containing `OC000` (checked in 3 logs); the output of step 11 has a line `1 | 101` (checked in 3 logs)
- PostgreSQL 17, checked by script ([run 1](results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.txt)): step 4 waited (checked in 1 log); step 7 did not wait (checked in 1 log); the output of step 4 has a line containing `40001` (checked in 1 log); the output of step 11 has a line `1 | 101` (checked in 1 log)
- TiDB, checked by script ([run 1](results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt)): step 4 waited (checked in 3 logs); step 7 waited (checked in 3 logs); the output of step 4 has no line containing `ERROR`, a line `1 | 0` (checked in 3 logs); the output of step 9 has a line containing `40001` (checked in 3 logs); the output of step 11 has a line `1 | 101` (checked in 3 logs). TiDB build: `20261201-0dbe462` (checked by script in the headers of 3 logs)

DSQL ([r2-cx-c-lock_RR_run1_20261205-161759.txt](results/dsql/r2-cx-c-lock_RR_run1_20261205-161759.txt)):

```text
## r2-cx-c-lock / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.585s, done   2.787s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.787s, done   2.984s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.984s, done   3.271s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.271s, done   3.566s]
        | SELECT id, v FROM t_lock WHERE id = 1 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   3.566s, done   3.791s]
        | COMMIT;
        | COMMIT
step  6 B  (record) nothing was waiting (the earlier step had already finished)
step  7 C  [sent   3.791s, done   4.005s]
        | UPDATE t_lock SET v = v + 100 WHERE id = 1;
        | UPDATE 1
step  8 B  [sent   4.005s, done   4.201s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  9 B  [sent   4.201s, done   4.400s]
        | COMMIT;
        | ERROR:  40001: change conflicts with another transaction (OC000)
step 10 C  (record) nothing was waiting (the earlier step had already finished)
step 11 A  [sent   4.400s, done   4.605s]
        | SELECT id, v FROM t_lock;
        |  id |  v  
        | ----+-----
        |   1 | 101
        | (1 row)
        |
```

### `r2-c7-returning` (No. 12)

A and B read the balance (100). A subtracts 10 and has not committed. B subtracts 20 with `RETURNING`. A commits. B reads the balance again and commits.

- Run at (DSQL): 2026-12-05 16:18:27 JST (2026-12-05T07:18:27Z)
- Reproduced on DSQL: 3 runs match in the SQL, output and waiting of every step: `results/dsql/r2-c7-returning_RR_run1_20261205-161837.txt`, `results/dsql/r2-c7-returning_RR_run2_20261205-161847.txt`, `results/dsql/r2-c7-returning_RR_run3_20261205-161856.txt`
- DSQL, checked by script: step 6 did not wait (checked in 3 logs); the output of step 6 has a line `80`, a line `UPDATE 1` (checked in 3 logs); the output of step 9 has a line `80` (checked in 3 logs); the output of step 10 has a line containing `40001`, a line containing `OC000` (checked in 3 logs); the output of step 11 has a line `90` (checked in 3 logs)
- PostgreSQL 17, checked by script ([run 1](results/pg17/r2-c7-returning_RR_run1_20261203-182328.txt)): step 6 waited (checked in 1 log); the output of step 6 has a line containing `40001` (checked in 1 log); the output of step 11 has a line `90` (checked in 1 log)
- TiDB, checked by script ([run 1](results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt)): step 6 waited (checked in 3 logs); the output of step 6 has a line `80`, a line `UPDATE 1` (checked in 3 logs); the output of step 9 has a line `80` (checked in 3 logs); the output of step 10 has a line containing `40001` (checked in 3 logs); the output of step 11 has a line `90` (checked in 3 logs). TiDB build: `20261201-0dbe462` (checked by script in the headers of 3 logs)

DSQL ([r2-c7-returning_RR_run1_20261205-161837.txt](results/dsql/r2-c7-returning_RR_run1_20261205-161837.txt)):

```text
## r2-c7-returning / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.124s, done   2.321s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.321s, done   2.527s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.527s, done   2.729s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   2.729s, done   2.963s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   2.963s, done   3.168s]
        | UPDATE accounts SET balance = balance - 10 WHERE id = 1 RETURNING balance;
        |  balance 
        | ---------
        |       90
        | (1 row)
        | 
        | UPDATE 1
step  6 B  [sent   3.168s, done   3.377s]
        | UPDATE accounts SET balance = balance - 20 WHERE id = 1 RETURNING balance;
        |  balance 
        | ---------
        |       80
        | (1 row)
        | 
        | UPDATE 1
step  7 A  [sent   3.378s, done   3.628s]
        | COMMIT;
        | COMMIT
step  8 B  (record) nothing was waiting (the earlier step had already finished)
step  9 B  [sent   3.628s, done   3.832s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       80
        | (1 row)
        | 
step 10 B  [sent   3.832s, done   4.039s]
        | COMMIT;
        | ERROR:  40001: change conflicts with another transaction (OC000)
step 11 A  [sent   4.039s, done   4.240s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       90
        | (1 row)
        |
```

### `r2-version` (No. 12)

Optimistic locking with a `version` column, as JPA's `@Version` does. A and B read version 0. A updates with `WHERE version = 0` and commits. Then B updates with `WHERE version = 0` and commits.

- Run at (DSQL): 2026-12-05 16:18:57 JST (2026-12-05T07:18:57Z)
- Reproduced on DSQL: 3 runs match in the SQL, output and waiting of every step: `results/dsql/r2-version_RR_run1_20261205-161907.txt`, `results/dsql/r2-version_RR_run2_20261205-161917.txt`, `results/dsql/r2-version_RR_run3_20261205-161926.txt`
- DSQL, checked by script: step 7 did not wait (checked in 3 logs); the output of step 7 has a line `UPDATE 1` (checked in 3 logs); the output of step 8 has a line containing `40001`, a line containing `OC000` (checked in 3 logs); the output of step 9 has a line `5 |       1` (checked in 3 logs)
- PostgreSQL 17, checked by script ([run 1](results/pg17/r2-version_RR_run1_20261203-182718.txt)): step 7 did not wait (checked in 1 log); the output of step 7 has a line containing `40001` (checked in 1 log); the output of step 9 has a line `5 |       1` (checked in 1 log)
- TiDB, checked by script ([run 1](results/tidb/r2-version_RR_run1_20261203-185954.txt)): step 7 did not wait (checked in 3 logs); the output of step 7 has a line `UPDATE 1` (checked in 3 logs); the output of step 8 has a line containing `40001` (checked in 3 logs); the output of step 9 has a line `5 |       1` (checked in 3 logs). TiDB build: `20261201-0dbe462` (checked by script in the headers of 3 logs)

DSQL ([r2-version_RR_run1_20261205-161907.txt](results/dsql/r2-version_RR_run1_20261205-161907.txt)):

```text
## r2-version / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.066s, done   2.258s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.258s, done   2.548s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.548s, done   2.792s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    1 |       0
        | (1 row)
        | 
step  4 B  [sent   2.792s, done   3.079s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    1 |       0
        | (1 row)
        | 
step  5 A  [sent   3.079s, done   3.276s]
        | UPDATE r2_items SET qty = 5, version = version + 1 WHERE id = 1 AND version = 0;
        | UPDATE 1
step  6 A  [sent   3.276s, done   3.483s]
        | COMMIT;
        | COMMIT
step  7 B  [sent   3.484s, done   3.681s]
        | UPDATE r2_items SET qty = 7, version = version + 1 WHERE id = 1 AND version = 0;
        | UPDATE 1
step  8 B  [sent   3.681s, done   3.887s]
        | COMMIT;
        | ERROR:  40001: change conflicts with another transaction (OC000)
step  9 A  [sent   3.887s, done   4.081s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    5 |       1
        | (1 row)
        |
```

## Cleanup

`sql/r5_dsql_cleanup.sql`, run at 2026-12-05 16:19:38 JST (2026-12-05T07:19:38Z) ([r5_dsql_cleanup_20261205-161941.txt](results/dsql/r5_dsql_cleanup_20261205-161941.txt)):

```text
-- Round 5, after the scenarios: drop the tables that the scenarios made on Aurora DSQL, then list what is left.
DROP TABLE IF EXISTS t_lock;
DROP TABLE
DROP TABLE IF EXISTS accounts;
DROP TABLE
DROP TABLE IF EXISTS r2_items;
DROP TABLE
SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY 1;
 table_name 
------------
(0 rows)


# psql exit code: 0
```

- Checked by script: the output has exactly 3 lines `DROP TABLE`, a line `(0 rows)`, no line containing `ERROR` (checked in 1 log)

## Commands

```text
python -I -X utf8 harness/run_single.py dsql sql/r5_dsql_precheck.sql
python -I -X utf8 harness/run_two.py dsql mr-forupdate RR --runs 3
python -I -X utf8 harness/run_two.py dsql r2-cx-c-lock RR --runs 3
python -I -X utf8 harness/run_two.py dsql r2-c7-returning RR --runs 3
python -I -X utf8 harness/run_two.py dsql r2-version RR --runs 3
python -I -X utf8 harness/run_single.py dsql sql/r5_dsql_cleanup.sql
```

`harness/common.py` reads `DSQLPG_HOST`, `DSQLPG_REGION` and `DSQLPG_AWS_PROFILE` from `.env` and makes the token with `aws dsql generate-db-connect-admin-auth-token`. In the logs, the token, the host, the cluster id and the access key id in the token are replaced with `<redacted>`. To check the cost, `EXPLAIN ANALYZE VERBOSE` was run once after `mr-forupdate`. It ran on a `SELECT` of `t_lock`, and on a `FOR UPDATE` and an `UPDATE` of `t_lock` inside a transaction that was rolled back. Its output (the DPU estimate of each statement) is not saved.
