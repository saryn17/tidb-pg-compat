# Results (round 2, page 2): two-session experiments

**English** | [日本語](ROUND2-RESULTS-2.ja.md)

This page has the results of sending statements in turn from two sessions: what the app sees before COMMIT, and how locks and 40001 behave (areas P0-3 and 3.2). The environment, the other pages, and how the log excerpts and checks are made are on the [round 2 contents page](ROUND2-RESULTS.md).

## P0-3 and 3.2: two-session experiments

Experiments with two sessions (some with three). Each scenario was run in REPEATABLE READ and in READ COMMITTED. The steps are in `harness/scenarios.py`, and the log has the SQL sent at each step. In the tables, "PostgreSQL 17 vs TiDB" gives the check result where they match and a summary of the difference where they differ.

### What the app sees before COMMIT (P0-3)

Round 1 showed that TiDB's REPEATABLE READ returns 40001 at COMMIT. This looks at what values the app receives before that.

### `r2-c7-returning`

`RETURNING` was added to the UPDATEs of Case 7-2, and a SELECT was added inside B after B's UPDATE. The balance starts at 100, A subtracts 10 and B subtracts 20.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:23:20 JST (2026-12-03T09:23:20Z) / TiDB 2026-12-03 18:28:26 JST (2026-12-03T09:28:26Z) |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's UPDATE (step 6) waits for A, then gives `40001`. On TiDB, step 6 waits for A, then gives `UPDATE 1`, and `RETURNING` is 80 (100 from the snapshot minus 20, not the 90 that A committed). The SELECT at step 9 is also 80. `40001` at COMMIT. The final value is 90 on both |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt`, `results/tidb/r2-c7-returning_RR_run2_20261203-182901.txt`, `results/tidb/r2-c7-returning_RR_run3_20261203-182917.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-c7-returning_RR_run1_20261203-182328.txt](results/pg17/r2-c7-returning_RR_run1_20261203-182328.txt)):

```text
## r2-c7-returning / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.543s, done   0.544s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.544s, done   0.546s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.546s, done   0.549s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   0.549s, done   0.552s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   0.552s, done   0.555s]
        | UPDATE accounts SET balance = balance - 10 WHERE id = 1 RETURNING balance;
        |  balance 
        | ---------
        |       90
        | (1 row)
        | 
        | UPDATE 1
step  6 B  [sent   0.555s, done   5.566s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = balance - 20 WHERE id = 1 RETURNING balance;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecUpdate, nodeModifyTable.c:2423
step  7 A  [sent   5.559s, done   5.566s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  9 B  [sent   5.566s, done   5.569s]
        | SELECT balance FROM accounts WHERE id = 1;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step 10 B  [sent   5.569s, done   5.571s]
        | ROLLBACK;
        | ROLLBACK
step 11 A  [sent   5.571s, done   5.575s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       90
        | (1 row)
        |
```

TiDB ([r2-c7-returning_RR_run1_20261203-182844.txt](results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt)):

```text
## r2-c7-returning / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.272s, done   2.680s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.680s, done   2.893s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.893s, done   3.100s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   3.100s, done   3.416s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   3.416s, done   3.808s]
        | UPDATE accounts SET balance = balance - 10 WHERE id = 1 RETURNING balance;
        |  balance 
        | ---------
        |       90
        | (1 row)
        | 
        | UPDATE 1
step  6 B  [sent   3.808s, done   9.031s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = balance - 20 WHERE id = 1 RETURNING balance;
        |  balance 
        | ---------
        |       80
        | (1 row)
        | 
        | UPDATE 1
step  7 A  [sent   8.811s, done   9.017s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  9 B  [sent   9.031s, done   9.235s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       80
        | (1 row)
        | 
step 10 B  [sent   9.235s, done   9.474s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 11 A  [sent   9.474s, done   9.822s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       90
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:23:28 JST (2026-12-03T09:23:28Z) / TiDB 2026-12-03 18:29:17 JST (2026-12-03T09:29:17Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-c7-returning_RC_run1_20261203-182934.txt`, `results/tidb/r2-c7-returning_RC_run2_20261203-182950.txt`, `results/tidb/r2-c7-returning_RC_run3_20261203-183008.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-c7-returning_RC_run1_20261203-182934.txt](results/tidb/r2-c7-returning_RC_run1_20261203-182934.txt); PostgreSQL 17: [r2-c7-returning_RC_run1_20261203-182335.txt](results/pg17/r2-c7-returning_RC_run1_20261203-182335.txt)):

```text
## r2-c7-returning / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.477s, done   2.803s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.803s, done   3.130s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.130s, done   3.348s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   3.348s, done   3.564s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   3.564s, done   3.862s]
        | UPDATE accounts SET balance = balance - 10 WHERE id = 1 RETURNING balance;
        |  balance 
        | ---------
        |       90
        | (1 row)
        | 
        | UPDATE 1
step  6 B  [sent   3.862s, done   9.108s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = balance - 20 WHERE id = 1 RETURNING balance;
        |  balance 
        | ---------
        |       70
        | (1 row)
        | 
        | UPDATE 1
step  7 A  [sent   8.875s, done   9.106s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  9 B  [sent   9.108s, done   9.356s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       70
        | (1 row)
        | 
step 10 B  [sent   9.356s, done   9.580s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   9.580s, done   9.807s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       70
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS accounts;
DROP TABLE
CREATE TABLE accounts (id INT PRIMARY KEY, balance INT NOT NULL);
CREATE TABLE
INSERT INTO accounts VALUES (1, 100);
INSERT 0 1

# psql exit code: 0
```

### `r2-mr-returning`

`RETURNING` was added to B's UPDATE in round 1's minimal repro `mr-forupdate`, followed by a SELECT.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:23:36 JST (2026-12-03T09:23:36Z) / TiDB 2026-12-03 18:30:08 JST (2026-12-03T09:30:08Z) |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's `FOR UPDATE` (step 4) waits for A, then gives `40001`. On TiDB, step 4 waits for A, then returns `(1, 0)`, the SELECT at step 7 is also 0, the UPDATE at step 8 gives `UPDATE 1` with `RETURNING` 10, and step 9 is 10. `40001` at COMMIT. The final value is 1 on both |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt`, `results/tidb/r2-mr-returning_RR_run2_20261203-183042.txt`, `results/tidb/r2-mr-returning_RR_run3_20261203-183059.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-mr-returning_RR_run1_20261203-182343.txt](results/pg17/r2-mr-returning_RR_run1_20261203-182343.txt)):

```text
## r2-mr-returning / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.603s, done   0.605s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.605s, done   0.607s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.607s, done   0.610s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.610s, done   5.624s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 A  [sent   5.616s, done   5.623s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   5.624s, done   5.628s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  8 B  [sent   5.628s, done   5.630s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  9 B  [sent   5.630s, done   5.633s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step 10 B  [sent   5.633s, done   5.635s]
        | ROLLBACK;
        | ROLLBACK
step 11 A  [sent   5.635s, done   5.637s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB ([r2-mr-returning_RR_run1_20261203-183025.txt](results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt)):

```text
## r2-mr-returning / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.538s, done   2.770s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.770s, done   2.990s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.990s, done   3.219s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.219s, done   8.473s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   8.226s, done   8.461s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.473s, done   8.839s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   8.839s, done   9.145s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  10
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   9.145s, done   9.466s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        | 
step 10 B  [sent   9.466s, done   9.689s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 11 A  [sent   9.689s, done   9.958s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:23:44 JST (2026-12-03T09:23:44Z) / TiDB 2026-12-03 18:30:59 JST (2026-12-03T09:30:59Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-mr-returning_RC_run1_20261203-183117.txt`, `results/tidb/r2-mr-returning_RC_run2_20261203-183135.txt`, `results/tidb/r2-mr-returning_RC_run3_20261203-183152.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-mr-returning_RC_run1_20261203-183117.txt](results/tidb/r2-mr-returning_RC_run1_20261203-183117.txt); PostgreSQL 17: [r2-mr-returning_RC_run1_20261203-182351.txt](results/pg17/r2-mr-returning_RC_run1_20261203-182351.txt)):

```text
## r2-mr-returning / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.667s, done   2.872s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.872s, done   3.276s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.276s, done   3.579s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.579s, done   8.851s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 A  [sent   8.587s, done   8.851s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.851s, done   9.186s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  8 B  [sent   9.186s, done   9.426s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  11
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   9.426s, done   9.654s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        | 
step 10 B  [sent   9.654s, done   9.982s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   9.982s, done  10.285s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### Control experiments (3.2)

The round 1 hypothesis (TiDB turns lock conflicts in REPEATABLE READ into 40001 at COMMIT) was tested by changing one condition at a time. Experiments with a third session C were added to the control experiments that review 2 proposed.

### `r2-cx-plain`

B reads with a plain SELECT instead of `FOR UPDATE`, then updates the same row.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:23:52 JST (2026-12-03T09:23:52Z) / TiDB 2026-12-03 18:31:52 JST (2026-12-03T09:31:52Z) |
| PostgreSQL 17 vs TiDB | On PostgreSQL, the UPDATE at step 8 gives `40001`. On TiDB, step 8 gives `UPDATE 1` (`RETURNING` is 10), and COMMIT gives `40001`. The final value is 1 on both |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-plain_RR_run1_20261203-183205.txt`, `results/tidb/r2-cx-plain_RR_run2_20261203-183217.txt`, `results/tidb/r2-cx-plain_RR_run3_20261203-183230.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-cx-plain_RR_run1_20261203-182354.txt](results/pg17/r2-cx-plain_RR_run1_20261203-182354.txt)):

```text
## r2-cx-plain / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.522s, done   0.524s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.524s, done   0.526s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.526s, done   0.529s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.529s, done   0.531s]
        | SELECT id, v FROM t_lock WHERE v = 0;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   0.531s, done   0.534s]
        | COMMIT;
        | COMMIT
step  6 B  (record) nothing was waiting (the earlier step had already finished)
step  7 B  [sent   0.534s, done   0.537s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   0.537s, done   0.539s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecUpdate, nodeModifyTable.c:2423
step  9 B  [sent   0.539s, done   0.541s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step 10 B  [sent   0.541s, done   0.543s]
        | ROLLBACK;
        | ROLLBACK
step 11 A  [sent   0.543s, done   0.546s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB ([r2-cx-plain_RR_run1_20261203-183205.txt](results/tidb/r2-cx-plain_RR_run1_20261203-183205.txt)):

```text
## r2-cx-plain / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.612s, done   2.976s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.976s, done   3.177s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.177s, done   3.467s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.468s, done   3.774s]
        | SELECT id, v FROM t_lock WHERE v = 0;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   3.774s, done   4.105s]
        | COMMIT;
        | COMMIT
step  6 B  (record) nothing was waiting (the earlier step had already finished)
step  7 B  [sent   4.105s, done   4.499s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   4.500s, done   4.713s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  10
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   4.713s, done   4.926s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        | 
step 10 B  [sent   4.926s, done   5.185s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 11 A  [sent   5.185s, done   5.539s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:23:54 JST (2026-12-03T09:23:54Z) / TiDB 2026-12-03 18:32:30 JST (2026-12-03T09:32:30Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-plain_RC_run1_20261203-183243.txt`, `results/tidb/r2-cx-plain_RC_run2_20261203-183255.txt`, `results/tidb/r2-cx-plain_RC_run3_20261203-183307.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-cx-plain_RC_run1_20261203-183243.txt](results/tidb/r2-cx-plain_RC_run1_20261203-183243.txt); PostgreSQL 17: [r2-cx-plain_RC_run1_20261203-182357.txt](results/pg17/r2-cx-plain_RC_run1_20261203-182357.txt)):

```text
## r2-cx-plain / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   3.200s, done   3.519s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   3.520s, done   3.824s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.824s, done   4.152s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   4.152s, done   4.468s]
        | SELECT id, v FROM t_lock WHERE v = 0;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   4.468s, done   4.792s]
        | COMMIT;
        | COMMIT
step  6 B  (record) nothing was waiting (the earlier step had already finished)
step  7 B  [sent   4.792s, done   5.117s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  8 B  [sent   5.117s, done   5.346s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  11
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   5.346s, done   5.737s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        | 
step 10 B  [sent   5.737s, done   5.960s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   5.960s, done   6.230s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-cx-plain-nowrite`

B reads with a plain SELECT and commits without writing anything.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:23:57 JST (2026-12-03T09:23:57Z) / TiDB 2026-12-03 18:33:07 JST (2026-12-03T09:33:07Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt`, `results/tidb/r2-cx-plain-nowrite_RR_run2_20261203-183330.txt`, `results/tidb/r2-cx-plain-nowrite_RR_run3_20261203-183340.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-cx-plain-nowrite_RR_run1_20261203-183318.txt](results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt); PostgreSQL 17: [r2-cx-plain-nowrite_RR_run1_20261203-182400.txt](results/pg17/r2-cx-plain-nowrite_RR_run1_20261203-182400.txt)):

```text
## r2-cx-plain-nowrite / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.625s, done   2.937s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.937s, done   3.266s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.266s, done   3.590s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.590s, done   3.915s]
        | SELECT id, v FROM t_lock WHERE v = 0;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   3.915s, done   4.233s]
        | COMMIT;
        | COMMIT
step  6 B  (record) nothing was waiting (the earlier step had already finished)
step  7 B  [sent   4.233s, done   4.446s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step 10 B  [sent   4.446s, done   4.693s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   4.693s, done   4.905s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:24:00 JST (2026-12-03T09:24:00Z) / TiDB 2026-12-03 18:33:40 JST (2026-12-03T09:33:40Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-plain-nowrite_RC_run1_20261203-183351.txt`, `results/tidb/r2-cx-plain-nowrite_RC_run2_20261203-183402.txt`, `results/tidb/r2-cx-plain-nowrite_RC_run3_20261203-183412.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-cx-plain-nowrite_RC_run1_20261203-183351.txt](results/tidb/r2-cx-plain-nowrite_RC_run1_20261203-183351.txt); PostgreSQL 17: [r2-cx-plain-nowrite_RC_run1_20261203-182403.txt](results/pg17/r2-cx-plain-nowrite_RC_run1_20261203-182403.txt)):

```text
## r2-cx-plain-nowrite / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.686s, done   2.907s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.907s, done   3.131s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.131s, done   3.525s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.525s, done   3.860s]
        | SELECT id, v FROM t_lock WHERE v = 0;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   3.860s, done   4.070s]
        | COMMIT;
        | COMMIT
step  6 B  (record) nothing was waiting (the earlier step had already finished)
step  7 B  [sent   4.070s, done   4.285s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step 10 B  [sent   4.285s, done   4.508s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   4.508s, done   4.704s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-cx-rollback`

A does ROLLBACK instead of COMMIT.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:24:03 JST (2026-12-03T09:24:03Z) / TiDB 2026-12-03 18:34:12 JST (2026-12-03T09:34:12Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-rollback_RR_run1_20261203-183428.txt`, `results/tidb/r2-cx-rollback_RR_run2_20261203-183445.txt`, `results/tidb/r2-cx-rollback_RR_run3_20261203-183502.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-cx-rollback_RR_run1_20261203-183428.txt](results/tidb/r2-cx-rollback_RR_run1_20261203-183428.txt); PostgreSQL 17: [r2-cx-rollback_RR_run1_20261203-182411.txt](results/pg17/r2-cx-rollback_RR_run1_20261203-182411.txt)):

```text
## r2-cx-rollback / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.119s, done   2.343s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.343s, done   2.561s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.561s, done   2.762s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   2.762s, done   8.097s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   7.770s, done   8.097s]
        | ROLLBACK;
        | ROLLBACK
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.097s, done   8.327s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   8.327s, done   8.550s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  10
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   8.550s, done   8.764s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        | 
step 10 B  [sent   8.764s, done   9.022s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   9.022s, done   9.298s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:24:11 JST (2026-12-03T09:24:11Z) / TiDB 2026-12-03 18:35:02 JST (2026-12-03T09:35:02Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-rollback_RC_run1_20261203-183519.txt`, `results/tidb/r2-cx-rollback_RC_run2_20261203-183536.txt`, `results/tidb/r2-cx-rollback_RC_run3_20261203-183552.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-cx-rollback_RC_run1_20261203-183519.txt](results/tidb/r2-cx-rollback_RC_run1_20261203-183519.txt); PostgreSQL 17: [r2-cx-rollback_RC_run1_20261203-182419.txt](results/pg17/r2-cx-rollback_RC_run1_20261203-182419.txt)):

```text
## r2-cx-rollback / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.664s, done   2.870s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.870s, done   3.086s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.086s, done   3.480s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.480s, done   8.700s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   8.486s, done   8.700s]
        | ROLLBACK;
        | ROLLBACK
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.700s, done   8.967s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   8.967s, done   9.220s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  10
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   9.220s, done   9.469s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        | 
step 10 B  [sent   9.469s, done   9.690s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   9.690s, done   9.921s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-cx-lockonly`

A only locks the row with `FOR UPDATE` and commits without changing it. B waits, then updates the same row.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:24:19 JST (2026-12-03T09:24:19Z) / TiDB 2026-12-03 18:35:53 JST (2026-12-03T09:35:53Z) |
| PostgreSQL 17 vs TiDB | On both, B's `FOR UPDATE` waits for A and then returns `(1, 0)`, and the UPDATE gives `UPDATE 1` (`RETURNING` 10). On PostgreSQL, COMMIT succeeds and the final value is 10. On TiDB, COMMIT gives `40001` and the final value is 0. A wrote nothing, so on PostgreSQL there is no conflict |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt`, `results/tidb/r2-cx-lockonly_RR_run2_20261203-183623.txt`, `results/tidb/r2-cx-lockonly_RR_run3_20261203-183638.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-cx-lockonly_RR_run1_20261203-182427.txt](results/pg17/r2-cx-lockonly_RR_run1_20261203-182427.txt)):

```text
## r2-cx-lockonly / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.562s, done   0.564s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.564s, done   0.566s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.566s, done   0.569s]
        | SELECT id, v FROM t_lock WHERE id = 1 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  4 B  [sent   0.569s, done   5.585s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   5.578s, done   5.584s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   5.585s, done   5.587s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   5.587s, done   5.590s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  10
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   5.590s, done   5.592s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        | 
step 10 B  [sent   5.592s, done   5.595s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   5.595s, done   5.597s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        |
```

TiDB ([r2-cx-lockonly_RR_run1_20261203-183608.txt](results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt)):

```text
## r2-cx-lockonly / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.383s, done   2.640s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.640s, done   2.960s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.960s, done   3.171s]
        | SELECT id, v FROM t_lock WHERE id = 1 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  4 B  [sent   3.171s, done   8.426s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   8.181s, done   8.408s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.426s, done   8.645s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   8.645s, done   8.859s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  10
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   8.859s, done   9.064s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        | 
step 10 B  [sent   9.064s, done   9.293s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 11 A  [sent   9.293s, done   9.501s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:24:27 JST (2026-12-03T09:24:27Z) / TiDB 2026-12-03 18:36:38 JST (2026-12-03T09:36:38Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-lockonly_RC_run1_20261203-183655.txt`, `results/tidb/r2-cx-lockonly_RC_run2_20261203-183712.txt`, `results/tidb/r2-cx-lockonly_RC_run3_20261203-183728.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-cx-lockonly_RC_run1_20261203-183655.txt](results/tidb/r2-cx-lockonly_RC_run1_20261203-183655.txt); PostgreSQL 17: [r2-cx-lockonly_RC_run1_20261203-182435.txt](results/pg17/r2-cx-lockonly_RC_run1_20261203-182435.txt)):

```text
## r2-cx-lockonly / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.706s, done   2.911s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.911s, done   3.121s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.121s, done   3.349s]
        | SELECT id, v FROM t_lock WHERE id = 1 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  4 B  [sent   3.349s, done   8.680s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   8.351s, done   8.680s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.680s, done   9.027s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   9.027s, done   9.334s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  10
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   9.334s, done   9.551s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        | 
step 10 B  [sent   9.551s, done   9.782s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   9.782s, done  10.116s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-cx-after-commit`

A changes the row and commits after B's BEGIN but before B's first statement. This checks that the snapshot is taken at the first statement, not at BEGIN.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:24:35 JST (2026-12-03T09:24:35Z) / TiDB 2026-12-03 18:37:29 JST (2026-12-03T09:37:29Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.txt`, `results/tidb/r2-cx-after-commit_RR_run2_20261203-183753.txt`, `results/tidb/r2-cx-after-commit_RR_run3_20261203-183805.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-cx-after-commit_RR_run1_20261203-183741.txt](results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.txt); PostgreSQL 17: [r2-cx-after-commit_RR_run1_20261203-182438.txt](results/pg17/r2-cx-after-commit_RR_run1_20261203-182438.txt)):

```text
## r2-cx-after-commit / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   3.237s, done   3.553s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 A  [sent   3.553s, done   3.958s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  3 B  [sent   3.958s, done   4.291s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  4 B  [sent   4.291s, done   4.604s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  5 B  [sent   4.605s, done   4.916s]
        | COMMIT;
        | COMMIT
step  6 A  [sent   4.916s, done   5.180s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:24:39 JST (2026-12-03T09:24:39Z) / TiDB 2026-12-03 18:38:06 JST (2026-12-03T09:38:06Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-after-commit_RC_run1_20261203-183819.txt`, `results/tidb/r2-cx-after-commit_RC_run2_20261203-183830.txt`, `results/tidb/r2-cx-after-commit_RC_run3_20261203-183840.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-cx-after-commit_RC_run1_20261203-183819.txt](results/tidb/r2-cx-after-commit_RC_run1_20261203-183819.txt); PostgreSQL 17: [r2-cx-after-commit_RC_run1_20261203-182441.txt](results/pg17/r2-cx-after-commit_RC_run1_20261203-182441.txt)):

```text
## r2-cx-after-commit / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   3.495s, done   3.815s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 A  [sent   3.815s, done   4.210s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  3 B  [sent   4.210s, done   4.578s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  4 B  [sent   4.578s, done   4.896s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  5 B  [sent   4.896s, done   5.142s]
        | COMMIT;
        | COMMIT
step  6 A  [sent   5.142s, done   5.462s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-cx-after-commit-plain`

B's first statement in `r2-cx-after-commit`, changed to a plain SELECT.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:24:42 JST (2026-12-03T09:24:42Z) / TiDB 2026-12-03 18:38:40 JST (2026-12-03T09:38:40Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.txt`, `results/tidb/r2-cx-after-commit-plain_RR_run2_20261203-183859.txt`, `results/tidb/r2-cx-after-commit-plain_RR_run3_20261203-183908.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-cx-after-commit-plain_RR_run1_20261203-183849.txt](results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.txt); PostgreSQL 17: [r2-cx-after-commit-plain_RR_run1_20261203-182445.txt](results/pg17/r2-cx-after-commit-plain_RR_run1_20261203-182445.txt)):

```text
## r2-cx-after-commit-plain / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.129s, done   2.350s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 A  [sent   2.350s, done   2.584s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  3 B  [sent   2.584s, done   2.791s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  4 B  [sent   2.791s, done   2.996s]
        | COMMIT;
        | COMMIT
step  5 A  [sent   2.996s, done   3.202s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:24:45 JST (2026-12-03T09:24:45Z) / TiDB 2026-12-03 18:39:09 JST (2026-12-03T09:39:09Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-after-commit-plain_RC_run1_20261203-183919.txt`, `results/tidb/r2-cx-after-commit-plain_RC_run2_20261203-183928.txt`, `results/tidb/r2-cx-after-commit-plain_RC_run3_20261203-183938.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-cx-after-commit-plain_RC_run1_20261203-183919.txt](results/tidb/r2-cx-after-commit-plain_RC_run1_20261203-183919.txt); PostgreSQL 17: [r2-cx-after-commit-plain_RC_run1_20261203-182447.txt](results/pg17/r2-cx-after-commit-plain_RC_run1_20261203-182447.txt)):

```text
## r2-cx-after-commit-plain / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.906s, done   3.168s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 A  [sent   3.168s, done   3.378s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  3 B  [sent   3.378s, done   3.589s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  4 B  [sent   3.589s, done   3.800s]
        | COMMIT;
        | COMMIT
step  5 A  [sent   3.800s, done   4.007s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-cx-c-lock`

A third session C's UPDATE checks whether B still holds the row lock after B's `FOR UPDATE` returns.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:24:48 JST (2026-12-03T09:24:48Z) / TiDB 2026-12-03 18:39:38 JST (2026-12-03T09:39:38Z) |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's `FOR UPDATE` (step 4) gives `40001`, so C's UPDATE does not wait. On TiDB, step 4 returns `(1, 0)`, and C's UPDATE (step 7) waited until B's COMMIT. B's COMMIT gives `40001`. The final value is 101 on both |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt`, `results/tidb/r2-cx-c-lock_RR_run2_20261203-184019.txt`, `results/tidb/r2-cx-c-lock_RR_run3_20261203-184039.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-cx-c-lock_RR_run1_20261203-182456.txt](results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.txt)):

```text
## r2-cx-c-lock / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.707s, done   0.710s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.710s, done   0.713s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.713s, done   0.717s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.717s, done   5.732s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE id = 1 FOR UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 A  [sent   5.725s, done   5.732s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 C  [sent   5.732s, done   5.736s]
        | UPDATE t_lock SET v = v + 100 WHERE id = 1;
        | UPDATE 1
step  8 B  [sent   5.736s, done   5.739s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  9 B  [sent   5.739s, done   5.742s]
        | ROLLBACK;
        | ROLLBACK
step 10 C  (record) nothing was waiting (the earlier step had already finished)
step 11 A  [sent   5.742s, done   5.744s]
        | SELECT id, v FROM t_lock;
        |  id |  v  
        | ----+-----
        |   1 | 101
        | (1 row)
        |
```

TiDB ([r2-cx-c-lock_RR_run1_20261203-183958.txt](results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt)):

```text
## r2-cx-c-lock / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.291s, done   2.584s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.585s, done   2.798s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.798s, done   3.025s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.025s, done   8.243s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE id = 1 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   8.027s, done   8.230s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 C  [sent   8.243s, done  13.675s]  WAITED (no reply within threshold)
        | UPDATE t_lock SET v = v + 100 WHERE id = 1;
        | UPDATE 1
step  8 B  [sent  13.252s, done  13.464s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  9 B  [sent  13.464s, done  13.670s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 10 C  (record) result of step 7 is shown there
step 11 A  [sent  13.675s, done  13.881s]
        | SELECT id, v FROM t_lock;
        |  id |  v  
        | ----+-----
        |   1 | 101
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:24:56 JST (2026-12-03T09:24:56Z) / TiDB 2026-12-03 18:40:40 JST (2026-12-03T09:40:40Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-c-lock_RC_run1_20261203-184100.txt`, `results/tidb/r2-cx-c-lock_RC_run2_20261203-184120.txt`, `results/tidb/r2-cx-c-lock_RC_run3_20261203-184141.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-cx-c-lock_RC_run1_20261203-184100.txt](results/tidb/r2-cx-c-lock_RC_run1_20261203-184100.txt); PostgreSQL 17: [r2-cx-c-lock_RC_run1_20261203-182509.txt](results/pg17/r2-cx-c-lock_RC_run1_20261203-182509.txt)):

```text
## r2-cx-c-lock / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.586s, done   2.789s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.789s, done   3.013s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.013s, done   3.218s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.218s, done   8.468s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE id = 1 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  5 A  [sent   8.219s, done   8.468s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 C  [sent   8.468s, done  13.912s]  WAITED (no reply within threshold)
        | UPDATE t_lock SET v = v + 100 WHERE id = 1;
        | UPDATE 1
step  8 B  [sent  13.481s, done  13.704s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  9 B  [sent  13.704s, done  13.908s]
        | COMMIT;
        | COMMIT
step 10 C  (record) result of step 7 is shown there
step 11 A  [sent  13.912s, done  14.120s]
        | SELECT id, v FROM t_lock;
        |  id |  v  
        | ----+-----
        |   1 | 101
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-cx-lock-other`

A control experiment for the Case 6 hypothesis. B locks only bob, A changes alice and commits, and B updates bob and commits.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:25:10 JST (2026-12-03T09:25:10Z) / TiDB 2026-12-03 18:41:41 JST (2026-12-03T09:41:41Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.txt`, `results/tidb/r2-cx-lock-other_RR_run2_20261203-184201.txt`, `results/tidb/r2-cx-lock-other_RR_run3_20261203-184213.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-cx-lock-other_RR_run1_20261203-184151.txt](results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.txt); PostgreSQL 17: [r2-cx-lock-other_RR_run1_20261203-182512.txt](results/pg17/r2-cx-lock-other_RR_run1_20261203-182512.txt)):

```text
## r2-cx-lock-other / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.132s, done   2.335s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.335s, done   2.543s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 B  [sent   2.543s, done   2.752s]
        | SELECT name, on_call FROM doctors WHERE name = 'bob' FOR UPDATE;
        |  name | on_call 
        | ------+---------
        |  bob  | t
        | (1 row)
        | 
step  4 A  [sent   2.752s, done   2.958s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  5 A  [sent   2.958s, done   3.165s]
        | COMMIT;
        | COMMIT
step  6 B  [sent   3.165s, done   3.374s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step  7 B  [sent   3.374s, done   3.586s]
        | COMMIT;
        | COMMIT
step  8 A  [sent   3.586s, done   3.792s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | f
        | (2 rows)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:25:12 JST (2026-12-03T09:25:12Z) / TiDB 2026-12-03 18:42:13 JST (2026-12-03T09:42:13Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-lock-other_RC_run1_20261203-184224.txt`, `results/tidb/r2-cx-lock-other_RC_run2_20261203-184235.txt`, `results/tidb/r2-cx-lock-other_RC_run3_20261203-184246.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-cx-lock-other_RC_run1_20261203-184224.txt](results/tidb/r2-cx-lock-other_RC_run1_20261203-184224.txt); PostgreSQL 17: [r2-cx-lock-other_RC_run1_20261203-182515.txt](results/pg17/r2-cx-lock-other_RC_run1_20261203-182515.txt)):

```text
## r2-cx-lock-other / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.585s, done   2.794s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.794s, done   3.034s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 B  [sent   3.034s, done   3.251s]
        | SELECT name, on_call FROM doctors WHERE name = 'bob' FOR UPDATE;
        |  name | on_call 
        | ------+---------
        |  bob  | t
        | (1 row)
        | 
step  4 A  [sent   3.251s, done   3.476s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  5 A  [sent   3.476s, done   3.701s]
        | COMMIT;
        | COMMIT
step  6 B  [sent   3.701s, done   3.909s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step  7 B  [sent   3.909s, done   4.151s]
        | COMMIT;
        | COMMIT
step  8 A  [sent   4.151s, done   4.375s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | f
        | (2 rows)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS doctors;
DROP TABLE
CREATE TABLE doctors (name TEXT PRIMARY KEY, on_call BOOLEAN NOT NULL);
CREATE TABLE
INSERT INTO doctors VALUES ('alice', true), ('bob', true);
INSERT 0 2

# psql exit code: 0
```

### `r2-cx-lock-changed`

A direct test of the Case 6 hypothesis. After A changes alice and commits, B reads alice with `FOR UPDATE` (no wait). B commits without writing anything.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:25:15 JST (2026-12-03T09:25:15Z) / TiDB 2026-12-03 18:42:46 JST (2026-12-03T09:42:46Z) |
| PostgreSQL 17 vs TiDB | On PostgreSQL, the `FOR UPDATE` at step 6 gives `40001`. On TiDB, step 6 returns alice's old value (`t`), and COMMIT gives `40001` |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-lock-changed_RR_run1_20261203-184258.txt`, `results/tidb/r2-cx-lock-changed_RR_run2_20261203-184309.txt`, `results/tidb/r2-cx-lock-changed_RR_run3_20261203-184320.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-cx-lock-changed_RR_run1_20261203-182518.txt](results/pg17/r2-cx-lock-changed_RR_run1_20261203-182518.txt)):

```text
## r2-cx-lock-changed / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.597s, done   0.599s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.599s, done   0.601s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 B  [sent   0.601s, done   0.604s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  4 A  [sent   0.604s, done   0.607s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  5 A  [sent   0.607s, done   0.610s]
        | COMMIT;
        | COMMIT
step  6 B  [sent   0.610s, done   0.613s]
        | SELECT name, on_call FROM doctors WHERE name = 'alice' FOR UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  7 B  [sent   0.613s, done   0.615s]
        | ROLLBACK;
        | ROLLBACK
step  8 A  [sent   0.615s, done   0.618s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | t
        | (2 rows)
        |
```

TiDB ([r2-cx-lock-changed_RR_run1_20261203-184258.txt](results/tidb/r2-cx-lock-changed_RR_run1_20261203-184258.txt)):

```text
## r2-cx-lock-changed / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.394s, done   2.615s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.615s, done   2.875s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 B  [sent   2.875s, done   3.183s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  4 A  [sent   3.183s, done   3.395s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  5 A  [sent   3.396s, done   3.625s]
        | COMMIT;
        | COMMIT
step  6 B  [sent   3.626s, done   3.992s]
        | SELECT name, on_call FROM doctors WHERE name = 'alice' FOR UPDATE;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        | (1 row)
        | 
step  7 B  [sent   3.993s, done   4.224s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  8 A  [sent   4.224s, done   4.436s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | t
        | (2 rows)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:25:19 JST (2026-12-03T09:25:19Z) / TiDB 2026-12-03 18:43:20 JST (2026-12-03T09:43:20Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-cx-lock-changed_RC_run1_20261203-184331.txt`, `results/tidb/r2-cx-lock-changed_RC_run2_20261203-184343.txt`, `results/tidb/r2-cx-lock-changed_RC_run3_20261203-184354.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-cx-lock-changed_RC_run1_20261203-184331.txt](results/tidb/r2-cx-lock-changed_RC_run1_20261203-184331.txt); PostgreSQL 17: [r2-cx-lock-changed_RC_run1_20261203-182522.txt](results/pg17/r2-cx-lock-changed_RC_run1_20261203-182522.txt)):

```text
## r2-cx-lock-changed / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.548s, done   2.789s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.789s, done   3.001s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 B  [sent   3.001s, done   3.212s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  4 A  [sent   3.212s, done   3.462s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  5 A  [sent   3.462s, done   3.667s]
        | COMMIT;
        | COMMIT
step  6 B  [sent   3.667s, done   3.880s]
        | SELECT name, on_call FROM doctors WHERE name = 'alice' FOR UPDATE;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        | (1 row)
        | 
step  7 B  [sent   3.880s, done   4.095s]
        | COMMIT;
        | COMMIT
step  8 A  [sent   4.095s, done   4.406s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | t
        | (2 rows)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS doctors;
DROP TABLE
CREATE TABLE doctors (name TEXT PRIMARY KEY, on_call BOOLEAN NOT NULL);
CREATE TABLE
INSERT INTO doctors VALUES ('alice', true), ('bob', true);
INSERT 0 2

# psql exit code: 0
```

### Lock kinds, NOWAIT, SKIP LOCKED (3.2)

In `r2-lockwait-*`, B reads `WHERE v = 0` with a lock while A has changed the row and not yet committed (a form with a wait). In `r2-lockchanged-*`, A changes the row and commits after B has taken its snapshot, and then B reads with a lock (a form without a wait).

### `r2-lockwait-update`

B uses `FOR UPDATE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:25:22 JST (2026-12-03T09:25:22Z) / TiDB 2026-12-03 18:43:54 JST (2026-12-03T09:43:54Z) |
| PostgreSQL 17 vs TiDB | On PostgreSQL, step 4 waits for A, then gives `40001`. On TiDB, step 4 waits for A, then returns `(1, 0)`, the UPDATE at step 8 gives `UPDATE 1`, and COMMIT gives `40001` |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockwait-update_RR_run1_20261203-184410.txt`, `results/tidb/r2-lockwait-update_RR_run2_20261203-184426.txt`, `results/tidb/r2-lockwait-update_RR_run3_20261203-184441.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-lockwait-update_RR_run1_20261203-182529.txt](results/pg17/r2-lockwait-update_RR_run1_20261203-182529.txt)):

```text
## r2-lockwait-update / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.538s, done   0.540s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.540s, done   0.542s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.542s, done   0.544s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.544s, done   5.557s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 A  [sent   5.550s, done   5.556s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   5.557s, done   5.560s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  8 B  [sent   5.560s, done   5.562s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  9 B  [sent   5.562s, done   5.565s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step 10 B  [sent   5.565s, done   5.567s]
        | ROLLBACK;
        | ROLLBACK
step 11 A  [sent   5.567s, done   5.570s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB ([r2-lockwait-update_RR_run1_20261203-184410.txt](results/tidb/r2-lockwait-update_RR_run1_20261203-184410.txt)):

```text
## r2-lockwait-update / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.498s, done   2.706s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.706s, done   2.912s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.912s, done   3.244s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.244s, done   8.485s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   8.259s, done   8.480s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.485s, done   8.780s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   8.780s, done   9.006s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  10
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   9.006s, done   9.212s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        | 
step 10 B  [sent   9.212s, done   9.446s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 11 A  [sent   9.446s, done   9.665s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:25:30 JST (2026-12-03T09:25:30Z) / TiDB 2026-12-03 18:44:41 JST (2026-12-03T09:44:41Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockwait-update_RC_run1_20261203-184458.txt`, `results/tidb/r2-lockwait-update_RC_run2_20261203-184513.txt`, `results/tidb/r2-lockwait-update_RC_run3_20261203-184528.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-lockwait-update_RC_run1_20261203-184458.txt](results/tidb/r2-lockwait-update_RC_run1_20261203-184458.txt); PostgreSQL 17: [r2-lockwait-update_RC_run1_20261203-182538.txt](results/pg17/r2-lockwait-update_RC_run1_20261203-182538.txt)):

```text
## r2-lockwait-update / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.558s, done   2.774s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.774s, done   2.979s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   2.979s, done   3.208s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.208s, done   8.483s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 A  [sent   8.218s, done   8.483s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.483s, done   8.694s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  8 B  [sent   8.694s, done   9.023s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  11
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   9.023s, done   9.226s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        | 
step 10 B  [sent   9.226s, done   9.512s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   9.512s, done   9.758s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-lockwait-nokey`

B uses `FOR NO KEY UPDATE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:25:38 JST (2026-12-03T09:25:38Z) / TiDB 2026-12-03 18:45:29 JST (2026-12-03T09:45:29Z) |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockwait-update`. PostgreSQL gives `40001` at step 4. On TiDB, step 4 gives `(1, 0)`, and COMMIT gives `40001` |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockwait-nokey_RR_run1_20261203-184545.txt`, `results/tidb/r2-lockwait-nokey_RR_run2_20261203-184600.txt`, `results/tidb/r2-lockwait-nokey_RR_run3_20261203-184617.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-lockwait-nokey_RR_run1_20261203-182546.txt](results/pg17/r2-lockwait-nokey_RR_run1_20261203-182546.txt)):

```text
## r2-lockwait-nokey / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.592s, done   0.594s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.594s, done   0.596s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.596s, done   0.599s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.599s, done   5.606s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR NO KEY UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 A  [sent   5.600s, done   5.606s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   5.606s, done   5.609s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  8 B  [sent   5.609s, done   5.611s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  9 B  [sent   5.611s, done   5.613s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step 10 B  [sent   5.614s, done   5.616s]
        | ROLLBACK;
        | ROLLBACK
step 11 A  [sent   5.616s, done   5.618s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB ([r2-lockwait-nokey_RR_run1_20261203-184545.txt](results/tidb/r2-lockwait-nokey_RR_run1_20261203-184545.txt)):

```text
## r2-lockwait-nokey / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.446s, done   2.783s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.783s, done   2.988s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.988s, done   3.252s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.252s, done   8.521s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR NO KEY UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   8.261s, done   8.520s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.521s, done   8.743s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   8.743s, done   8.952s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  10
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   8.952s, done   9.171s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        | 
step 10 B  [sent   9.171s, done   9.379s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 11 A  [sent   9.379s, done   9.581s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:25:46 JST (2026-12-03T09:25:46Z) / TiDB 2026-12-03 18:46:17 JST (2026-12-03T09:46:17Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockwait-nokey_RC_run1_20261203-184633.txt`, `results/tidb/r2-lockwait-nokey_RC_run2_20261203-184649.txt`, `results/tidb/r2-lockwait-nokey_RC_run3_20261203-184704.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-lockwait-nokey_RC_run1_20261203-184633.txt](results/tidb/r2-lockwait-nokey_RC_run1_20261203-184633.txt); PostgreSQL 17: [r2-lockwait-nokey_RC_run1_20261203-182554.txt](results/pg17/r2-lockwait-nokey_RC_run1_20261203-182554.txt)):

```text
## r2-lockwait-nokey / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.480s, done   2.793s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.793s, done   3.007s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.007s, done   3.212s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.212s, done   8.548s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR NO KEY UPDATE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 A  [sent   8.223s, done   8.548s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.549s, done   8.867s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  8 B  [sent   8.867s, done   9.123s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  11
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   9.123s, done   9.322s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        | 
step 10 B  [sent   9.322s, done   9.527s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   9.527s, done   9.733s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-lockwait-share`

B uses `FOR SHARE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:25:54 JST (2026-12-03T09:25:54Z) / TiDB 2026-12-03 18:47:05 JST (2026-12-03T09:47:05Z) |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockwait-update`. PostgreSQL gives `40001` at step 4. On TiDB, step 4 gives `(1, 0)`, and COMMIT gives `40001` |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockwait-share_RR_run1_20261203-184721.txt`, `results/tidb/r2-lockwait-share_RR_run2_20261203-184737.txt`, `results/tidb/r2-lockwait-share_RR_run3_20261203-184753.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-lockwait-share_RR_run1_20261203-182602.txt](results/pg17/r2-lockwait-share_RR_run1_20261203-182602.txt)):

```text
## r2-lockwait-share / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.606s, done   0.608s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.608s, done   0.610s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.610s, done   0.613s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.614s, done   5.623s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR SHARE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 A  [sent   5.616s, done   5.623s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   5.623s, done   5.626s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  8 B  [sent   5.626s, done   5.629s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  9 B  [sent   5.629s, done   5.631s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step 10 B  [sent   5.631s, done   5.634s]
        | ROLLBACK;
        | ROLLBACK
step 11 A  [sent   5.634s, done   5.636s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB ([r2-lockwait-share_RR_run1_20261203-184721.txt](results/tidb/r2-lockwait-share_RR_run1_20261203-184721.txt)):

```text
## r2-lockwait-share / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.647s, done   2.857s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.857s, done   3.085s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.085s, done   3.324s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.324s, done   8.656s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR SHARE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   8.337s, done   8.651s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.656s, done   8.857s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   8.857s, done   9.157s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  10
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   9.157s, done   9.360s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        | 
step 10 B  [sent   9.360s, done   9.640s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 11 A  [sent   9.640s, done   9.958s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:02 JST (2026-12-03T09:26:02Z) / TiDB 2026-12-03 18:47:53 JST (2026-12-03T09:47:53Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockwait-share_RC_run1_20261203-184809.txt`, `results/tidb/r2-lockwait-share_RC_run2_20261203-184826.txt`, `results/tidb/r2-lockwait-share_RC_run3_20261203-184843.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-lockwait-share_RC_run1_20261203-184809.txt](results/tidb/r2-lockwait-share_RC_run1_20261203-184809.txt); PostgreSQL 17: [r2-lockwait-share_RC_run1_20261203-182610.txt](results/pg17/r2-lockwait-share_RC_run1_20261203-182610.txt)):

```text
## r2-lockwait-share / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.675s, done   2.879s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.879s, done   3.152s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.152s, done   3.472s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.472s, done   8.752s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR SHARE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 A  [sent   8.484s, done   8.751s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.752s, done   9.063s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  8 B  [sent   9.063s, done   9.376s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  11
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   9.376s, done   9.714s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        | 
step 10 B  [sent   9.714s, done  10.007s]
        | COMMIT;
        | COMMIT
step 11 A  [sent  10.007s, done  10.236s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-lockwait-keyshare`

B uses `FOR KEY SHARE`. On PostgreSQL, an UPDATE of a non-key column does not conflict with `FOR KEY SHARE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:10 JST (2026-12-03T09:26:10Z) / TiDB 2026-12-03 18:48:43 JST (2026-12-03T09:48:43Z) |
| PostgreSQL 17 vs TiDB | On PostgreSQL, step 4 returns `(1, 0)` without waiting, and the UPDATE at step 8 gives `40001`. On TiDB, step 4 waits for A, then returns `(1, 0)`, step 8 gives `UPDATE 1`, and COMMIT gives `40001` |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt`, `results/tidb/r2-lockwait-keyshare_RR_run2_20261203-184916.txt`, `results/tidb/r2-lockwait-keyshare_RR_run3_20261203-184932.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-lockwait-keyshare_RR_run1_20261203-182613.txt](results/pg17/r2-lockwait-keyshare_RR_run1_20261203-182613.txt)):

```text
## r2-lockwait-keyshare / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.653s, done   0.655s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.655s, done   0.658s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.658s, done   0.663s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.663s, done   0.666s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR KEY SHARE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   0.666s, done   0.669s]
        | COMMIT;
        | COMMIT
step  6 B  (record) nothing was waiting (the earlier step had already finished)
step  7 B  [sent   0.669s, done   0.672s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   0.672s, done   0.675s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecUpdate, nodeModifyTable.c:2423
step  9 B  [sent   0.675s, done   0.678s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step 10 B  [sent   0.678s, done   0.680s]
        | ROLLBACK;
        | ROLLBACK
step 11 A  [sent   0.680s, done   0.682s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB ([r2-lockwait-keyshare_RR_run1_20261203-184900.txt](results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt)):

```text
## r2-lockwait-keyshare / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.630s, done   2.876s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.876s, done   3.076s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.076s, done   3.478s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.478s, done   8.737s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR KEY SHARE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   8.488s, done   8.737s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.737s, done   8.958s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   8.958s, done   9.164s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  10
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   9.164s, done   9.470s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 10
        | (1 row)
        | 
step 10 B  [sent   9.470s, done   9.677s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 11 A  [sent   9.677s, done  10.003s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:13 JST (2026-12-03T09:26:13Z) / TiDB 2026-12-03 18:49:32 JST (2026-12-03T09:49:32Z) |
| PostgreSQL 17 vs TiDB | On PostgreSQL, step 4 returns `(1, 0)` without waiting. On TiDB, step 4 waits for A, and after A's COMMIT it evaluates the WHERE on the new value and returns 0 rows. The final value is 11 on both |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt`, `results/tidb/r2-lockwait-keyshare_RC_run2_20261203-185005.txt`, `results/tidb/r2-lockwait-keyshare_RC_run3_20261203-185020.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-lockwait-keyshare_RC_run1_20261203-182616.txt](results/pg17/r2-lockwait-keyshare_RC_run1_20261203-182616.txt)):

```text
## r2-lockwait-keyshare / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.597s, done   0.599s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   0.599s, done   0.601s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   0.601s, done   0.604s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.604s, done   0.606s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR KEY SHARE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   0.606s, done   0.609s]
        | COMMIT;
        | COMMIT
step  6 B  (record) nothing was waiting (the earlier step had already finished)
step  7 B  [sent   0.610s, done   0.612s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  8 B  [sent   0.612s, done   0.614s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  11
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   0.614s, done   0.617s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        | 
step 10 B  [sent   0.617s, done   0.620s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   0.620s, done   0.623s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        |
```

TiDB ([r2-lockwait-keyshare_RC_run1_20261203-184949.txt](results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt)):

```text
## r2-lockwait-keyshare / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.642s, done   2.848s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.848s, done   3.112s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.112s, done   3.410s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.410s, done   8.714s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR KEY SHARE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 A  [sent   8.415s, done   8.714s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.714s, done   9.033s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  8 B  [sent   9.033s, done   9.252s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;
        |  v  
        | ----
        |  11
        | (1 row)
        | 
        | UPDATE 1
step  9 B  [sent   9.252s, done   9.460s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        | 
step 10 B  [sent   9.460s, done   9.688s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   9.688s, done   9.995s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-lockchanged-update`

B uses `FOR UPDATE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:16 JST (2026-12-03T09:26:16Z) / TiDB 2026-12-03 18:50:20 JST (2026-12-03T09:50:20Z) |
| PostgreSQL 17 vs TiDB | On PostgreSQL, step 4 gives `40001`. On TiDB, step 4 returns the old value `(1, 0)`, and COMMIT (step 6) gives `40001` |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockchanged-update_RR_run1_20261203-185031.txt`, `results/tidb/r2-lockchanged-update_RR_run2_20261203-185042.txt`, `results/tidb/r2-lockchanged-update_RR_run3_20261203-185053.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-lockchanged-update_RR_run1_20261203-182619.txt](results/pg17/r2-lockchanged-update_RR_run1_20261203-182619.txt)):

```text
## r2-lockchanged-update / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   0.560s, done   0.561s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.562s, done   0.564s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   0.564s, done   0.567s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.568s, done   0.570s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 B  [sent   0.570s, done   0.572s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  6 B  [sent   0.572s, done   0.574s]
        | ROLLBACK;
        | ROLLBACK
step  7 A  [sent   0.574s, done   0.577s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB ([r2-lockchanged-update_RR_run1_20261203-185031.txt](results/tidb/r2-lockchanged-update_RR_run1_20261203-185031.txt)):

```text
## r2-lockchanged-update / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.383s, done   2.704s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.704s, done   2.924s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   2.924s, done   3.148s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.148s, done   3.506s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 B  [sent   3.506s, done   3.824s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  6 B  [sent   3.825s, done   4.035s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  7 A  [sent   4.035s, done   4.312s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:19 JST (2026-12-03T09:26:19Z) / TiDB 2026-12-03 18:50:54 JST (2026-12-03T09:50:54Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockchanged-update_RC_run1_20261203-185104.txt`, `results/tidb/r2-lockchanged-update_RC_run2_20261203-185115.txt`, `results/tidb/r2-lockchanged-update_RC_run3_20261203-185127.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-lockchanged-update_RC_run1_20261203-185104.txt](results/tidb/r2-lockchanged-update_RC_run1_20261203-185104.txt); PostgreSQL 17: [r2-lockchanged-update_RC_run1_20261203-182622.txt](results/pg17/r2-lockchanged-update_RC_run1_20261203-182622.txt)):

```text
## r2-lockchanged-update / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.620s, done   2.953s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.953s, done   3.267s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   3.267s, done   3.588s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.588s, done   3.908s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 B  [sent   3.908s, done   4.228s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  6 B  [sent   4.228s, done   4.429s]
        | COMMIT;
        | COMMIT
step  7 A  [sent   4.429s, done   4.643s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-lockchanged-nokey`

B uses `FOR NO KEY UPDATE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:23 JST (2026-12-03T09:26:23Z) / TiDB 2026-12-03 18:51:27 JST (2026-12-03T09:51:27Z) |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockchanged-update` |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt`, `results/tidb/r2-lockchanged-nokey_RR_run2_20261203-185149.txt`, `results/tidb/r2-lockchanged-nokey_RR_run3_20261203-185200.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-lockchanged-nokey_RR_run1_20261203-182626.txt](results/pg17/r2-lockchanged-nokey_RR_run1_20261203-182626.txt)):

```text
## r2-lockchanged-nokey / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   0.663s, done   0.665s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.665s, done   0.668s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   0.668s, done   0.672s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.672s, done   0.674s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR NO KEY UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 B  [sent   0.674s, done   0.676s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  6 B  [sent   0.676s, done   0.678s]
        | ROLLBACK;
        | ROLLBACK
step  7 A  [sent   0.678s, done   0.681s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB ([r2-lockchanged-nokey_RR_run1_20261203-185138.txt](results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt)):

```text
## r2-lockchanged-nokey / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.531s, done   2.730s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.730s, done   3.132s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   3.132s, done   3.352s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.352s, done   3.558s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR NO KEY UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 B  [sent   3.558s, done   3.776s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  6 B  [sent   3.776s, done   4.090s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  7 A  [sent   4.090s, done   4.401s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:26 JST (2026-12-03T09:26:26Z) / TiDB 2026-12-03 18:52:01 JST (2026-12-03T09:52:01Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockchanged-nokey_RC_run1_20261203-185212.txt`, `results/tidb/r2-lockchanged-nokey_RC_run2_20261203-185223.txt`, `results/tidb/r2-lockchanged-nokey_RC_run3_20261203-185234.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-lockchanged-nokey_RC_run1_20261203-185212.txt](results/tidb/r2-lockchanged-nokey_RC_run1_20261203-185212.txt); PostgreSQL 17: [r2-lockchanged-nokey_RC_run1_20261203-182629.txt](results/pg17/r2-lockchanged-nokey_RC_run1_20261203-182629.txt)):

```text
## r2-lockchanged-nokey / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.603s, done   2.808s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.808s, done   3.082s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   3.082s, done   3.393s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.393s, done   3.731s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR NO KEY UPDATE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 B  [sent   3.731s, done   4.041s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  6 B  [sent   4.041s, done   4.364s]
        | COMMIT;
        | COMMIT
step  7 A  [sent   4.364s, done   4.687s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-lockchanged-share`

B uses `FOR SHARE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:29 JST (2026-12-03T09:26:29Z) / TiDB 2026-12-03 18:52:34 JST (2026-12-03T09:52:34Z) |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockchanged-update` |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockchanged-share_RR_run1_20261203-185245.txt`, `results/tidb/r2-lockchanged-share_RR_run2_20261203-185256.txt`, `results/tidb/r2-lockchanged-share_RR_run3_20261203-185306.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-lockchanged-share_RR_run1_20261203-182632.txt](results/pg17/r2-lockchanged-share_RR_run1_20261203-182632.txt)):

```text
## r2-lockchanged-share / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   0.601s, done   0.604s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.604s, done   0.607s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   0.607s, done   0.611s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.611s, done   0.614s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR SHARE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 B  [sent   0.614s, done   0.616s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  6 B  [sent   0.616s, done   0.618s]
        | ROLLBACK;
        | ROLLBACK
step  7 A  [sent   0.618s, done   0.620s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB ([r2-lockchanged-share_RR_run1_20261203-185245.txt](results/tidb/r2-lockchanged-share_RR_run1_20261203-185245.txt)):

```text
## r2-lockchanged-share / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.569s, done   2.774s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.774s, done   2.992s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   2.992s, done   3.214s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.215s, done   3.544s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR SHARE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 B  [sent   3.544s, done   3.922s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  6 B  [sent   3.923s, done   4.208s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  7 A  [sent   4.208s, done   4.526s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:32 JST (2026-12-03T09:26:32Z) / TiDB 2026-12-03 18:53:06 JST (2026-12-03T09:53:06Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockchanged-share_RC_run1_20261203-185317.txt`, `results/tidb/r2-lockchanged-share_RC_run2_20261203-185328.txt`, `results/tidb/r2-lockchanged-share_RC_run3_20261203-185338.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-lockchanged-share_RC_run1_20261203-185317.txt](results/tidb/r2-lockchanged-share_RC_run1_20261203-185317.txt); PostgreSQL 17: [r2-lockchanged-share_RC_run1_20261203-182635.txt](results/pg17/r2-lockchanged-share_RC_run1_20261203-182635.txt)):

```text
## r2-lockchanged-share / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.480s, done   2.792s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.792s, done   3.129s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   3.129s, done   3.448s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.448s, done   3.770s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR SHARE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 B  [sent   3.770s, done   4.090s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  6 B  [sent   4.091s, done   4.399s]
        | COMMIT;
        | COMMIT
step  7 A  [sent   4.399s, done   4.616s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-lockchanged-keyshare`

B uses `FOR KEY SHARE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:35 JST (2026-12-03T09:26:35Z) / TiDB 2026-12-03 18:53:39 JST (2026-12-03T09:53:39Z) |
| PostgreSQL 17 vs TiDB | Step 4 returns `(1, 0)` on both. On PostgreSQL, COMMIT succeeds. On TiDB, COMMIT gives `40001` |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt`, `results/tidb/r2-lockchanged-keyshare_RR_run2_20261203-185400.txt`, `results/tidb/r2-lockchanged-keyshare_RR_run3_20261203-185411.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-lockchanged-keyshare_RR_run1_20261203-182638.txt](results/pg17/r2-lockchanged-keyshare_RR_run1_20261203-182638.txt)):

```text
## r2-lockchanged-keyshare / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   0.554s, done   0.556s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.556s, done   0.558s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   0.558s, done   0.563s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.563s, done   0.566s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR KEY SHARE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 B  [sent   0.566s, done   0.568s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  6 B  [sent   0.568s, done   0.571s]
        | COMMIT;
        | COMMIT
step  7 A  [sent   0.571s, done   0.573s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB ([r2-lockchanged-keyshare_RR_run1_20261203-185350.txt](results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt)):

```text
## r2-lockchanged-keyshare / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.617s, done   2.914s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.914s, done   3.263s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   3.263s, done   3.481s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.481s, done   3.735s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR KEY SHARE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 B  [sent   3.735s, done   3.939s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  6 B  [sent   3.939s, done   4.222s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  7 A  [sent   4.222s, done   4.547s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:38 JST (2026-12-03T09:26:38Z) / TiDB 2026-12-03 18:54:11 JST (2026-12-03T09:54:11Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockchanged-keyshare_RC_run1_20261203-185422.txt`, `results/tidb/r2-lockchanged-keyshare_RC_run2_20261203-185434.txt`, `results/tidb/r2-lockchanged-keyshare_RC_run3_20261203-185444.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-lockchanged-keyshare_RC_run1_20261203-185422.txt](results/tidb/r2-lockchanged-keyshare_RC_run1_20261203-185422.txt); PostgreSQL 17: [r2-lockchanged-keyshare_RC_run1_20261203-182641.txt](results/pg17/r2-lockchanged-keyshare_RC_run1_20261203-182641.txt)):

```text
## r2-lockchanged-keyshare / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.635s, done   2.893s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.893s, done   3.228s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   3.228s, done   3.548s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.548s, done   3.766s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR KEY SHARE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 B  [sent   3.766s, done   3.978s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  6 B  [sent   3.978s, done   4.188s]
        | COMMIT;
        | COMMIT
step  7 A  [sent   4.188s, done   4.405s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-lockchanged-nowait`

B uses `FOR UPDATE NOWAIT`. A has already committed, so there is no lock wait.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:41 JST (2026-12-03T09:26:41Z) / TiDB 2026-12-03 18:54:45 JST (2026-12-03T09:54:45Z) |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockchanged-update`. PostgreSQL gives `40001`, not `55P03` |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockchanged-nowait_RR_run1_20261203-185455.txt`, `results/tidb/r2-lockchanged-nowait_RR_run2_20261203-185506.txt`, `results/tidb/r2-lockchanged-nowait_RR_run3_20261203-185516.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-lockchanged-nowait_RR_run1_20261203-182644.txt](results/pg17/r2-lockchanged-nowait_RR_run1_20261203-182644.txt)):

```text
## r2-lockchanged-nowait / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   0.599s, done   0.601s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.601s, done   0.603s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   0.603s, done   0.607s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.607s, done   0.609s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE NOWAIT;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 B  [sent   0.609s, done   0.611s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  6 B  [sent   0.611s, done   0.613s]
        | ROLLBACK;
        | ROLLBACK
step  7 A  [sent   0.613s, done   0.616s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB ([r2-lockchanged-nowait_RR_run1_20261203-185455.txt](results/tidb/r2-lockchanged-nowait_RR_run1_20261203-185455.txt)):

```text
## r2-lockchanged-nowait / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.469s, done   2.674s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.674s, done   2.959s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   2.959s, done   3.266s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.266s, done   3.503s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE NOWAIT;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 B  [sent   3.503s, done   3.709s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  6 B  [sent   3.709s, done   3.925s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  7 A  [sent   3.925s, done   4.238s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:44 JST (2026-12-03T09:26:44Z) / TiDB 2026-12-03 18:55:16 JST (2026-12-03T09:55:16Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockchanged-nowait_RC_run1_20261203-185527.txt`, `results/tidb/r2-lockchanged-nowait_RC_run2_20261203-185538.txt`, `results/tidb/r2-lockchanged-nowait_RC_run3_20261203-185549.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-lockchanged-nowait_RC_run1_20261203-185527.txt](results/tidb/r2-lockchanged-nowait_RC_run1_20261203-185527.txt); PostgreSQL 17: [r2-lockchanged-nowait_RC_run1_20261203-182647.txt](results/pg17/r2-lockchanged-nowait_RC_run1_20261203-182647.txt)):

```text
## r2-lockchanged-nowait / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.956s, done   3.278s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   3.278s, done   3.598s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   3.598s, done   3.921s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.921s, done   4.238s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE NOWAIT;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 B  [sent   4.238s, done   4.457s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  6 B  [sent   4.457s, done   4.709s]
        | COMMIT;
        | COMMIT
step  7 A  [sent   4.710s, done   4.915s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-lockchanged-skip`

B uses `FOR UPDATE SKIP LOCKED`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:47 JST (2026-12-03T09:26:47Z) / TiDB 2026-12-03 18:55:49 JST (2026-12-03T09:55:49Z) |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockchanged-update`. TiDB does not skip the changed row and returns it with the old value |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockchanged-skip_RR_run1_20261203-185559.txt`, `results/tidb/r2-lockchanged-skip_RR_run2_20261203-185610.txt`, `results/tidb/r2-lockchanged-skip_RR_run3_20261203-185621.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-lockchanged-skip_RR_run1_20261203-182650.txt](results/pg17/r2-lockchanged-skip_RR_run1_20261203-182650.txt)):

```text
## r2-lockchanged-skip / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   0.554s, done   0.556s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.556s, done   0.558s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   0.558s, done   0.562s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.562s, done   0.564s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE SKIP LOCKED;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 B  [sent   0.564s, done   0.566s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  6 B  [sent   0.566s, done   0.567s]
        | ROLLBACK;
        | ROLLBACK
step  7 A  [sent   0.567s, done   0.570s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB ([r2-lockchanged-skip_RR_run1_20261203-185559.txt](results/tidb/r2-lockchanged-skip_RR_run1_20261203-185559.txt)):

```text
## r2-lockchanged-skip / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.335s, done   2.540s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.540s, done   2.814s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   2.814s, done   3.038s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.038s, done   3.241s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE SKIP LOCKED;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 B  [sent   3.241s, done   3.446s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  6 B  [sent   3.446s, done   3.652s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  7 A  [sent   3.653s, done   3.872s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:50 JST (2026-12-03T09:26:50Z) / TiDB 2026-12-03 18:56:21 JST (2026-12-03T09:56:21Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-lockchanged-skip_RC_run1_20261203-185631.txt`, `results/tidb/r2-lockchanged-skip_RC_run2_20261203-185642.txt`, `results/tidb/r2-lockchanged-skip_RC_run3_20261203-185654.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-lockchanged-skip_RC_run1_20261203-185631.txt](results/tidb/r2-lockchanged-skip_RC_run1_20261203-185631.txt); PostgreSQL 17: [r2-lockchanged-skip_RC_run1_20261203-182653.txt](results/pg17/r2-lockchanged-skip_RC_run1_20261203-182653.txt)):

```text
## r2-lockchanged-skip / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.678s, done   2.900s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.900s, done   3.140s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  3 A  [sent   3.140s, done   3.395s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.395s, done   3.627s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE SKIP LOCKED;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 B  [sent   3.627s, done   3.870s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  6 B  [sent   3.870s, done   4.113s]
        | COMMIT;
        | COMMIT
step  7 A  [sent   4.113s, done   4.342s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS t_lock;
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### Business patterns (3.2, ②)

Seeds of the scenarios in §4.3 of the brief, built from database responses only. What apps do with them is in [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.md).

### `r2-stock`

2 people take the 1 item in stock at the same time with `UPDATE ... WHERE qty > 0 RETURNING qty`. B's UPDATE waits for A (scenario 1).

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:26:53 JST (2026-12-03T09:26:53Z) / TiDB 2026-12-03 18:56:54 JST (2026-12-03T09:56:54Z) |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's UPDATE waits for A, then gives `40001`. On TiDB, B's UPDATE waits for A, then gives `UPDATE 1`, `RETURNING` is 0, the SELECT after it is also 0, and COMMIT gives `40001`. The final stock is 0 on both |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-stock_RR_run1_20261203-185710.txt`, `results/tidb/r2-stock_RR_run2_20261203-185726.txt`, `results/tidb/r2-stock_RR_run3_20261203-185742.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-stock_RR_run1_20261203-182701.txt](results/pg17/r2-stock_RR_run1_20261203-182701.txt)):

```text
## r2-stock / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.531s, done   0.532s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.532s, done   0.534s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.534s, done   0.537s]
        | UPDATE r2_items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;
        |  qty 
        | -----
        |    0
        | (1 row)
        | 
        | UPDATE 1
step  4 B  [sent   0.537s, done   5.556s]  WAITED (no reply within threshold)
        | UPDATE r2_items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecUpdate, nodeModifyTable.c:2423
step  5 A  [sent   5.550s, done   5.556s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   5.556s, done   5.559s]
        | SELECT qty FROM r2_items WHERE id = 1;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  8 B  [sent   5.559s, done   5.561s]
        | ROLLBACK;
        | ROLLBACK
step  9 A  [sent   5.561s, done   5.563s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    0
        | (1 row)
        |
```

TiDB ([r2-stock_RR_run1_20261203-185710.txt](results/tidb/r2-stock_RR_run1_20261203-185710.txt)):

```text
## r2-stock / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.724s, done   3.046s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   3.046s, done   3.365s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.365s, done   3.676s]
        | UPDATE r2_items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;
        |  qty 
        | -----
        |    0
        | (1 row)
        | 
        | UPDATE 1
step  4 B  [sent   3.676s, done   8.958s]  WAITED (no reply within threshold)
        | UPDATE r2_items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;
        |  qty 
        | -----
        |    0
        | (1 row)
        | 
        | UPDATE 1
step  5 A  [sent   8.686s, done   8.958s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.958s, done   9.292s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    0
        | (1 row)
        | 
step  8 B  [sent   9.292s, done   9.499s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  9 A  [sent   9.499s, done   9.771s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    0
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:27:01 JST (2026-12-03T09:27:01Z) / TiDB 2026-12-03 18:57:42 JST (2026-12-03T09:57:42Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-stock_RC_run1_20261203-185758.txt`, `results/tidb/r2-stock_RC_run2_20261203-185815.txt`, `results/tidb/r2-stock_RC_run3_20261203-185830.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-stock_RC_run1_20261203-185758.txt](results/tidb/r2-stock_RC_run1_20261203-185758.txt); PostgreSQL 17: [r2-stock_RC_run1_20261203-182709.txt](results/pg17/r2-stock_RC_run1_20261203-182709.txt)):

```text
## r2-stock / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.450s, done   2.732s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.732s, done   3.037s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.037s, done   3.356s]
        | UPDATE r2_items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;
        |  qty 
        | -----
        |    0
        | (1 row)
        | 
        | UPDATE 1
step  4 B  [sent   3.356s, done   8.636s]  WAITED (no reply within threshold)
        | UPDATE r2_items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;
        |  qty 
        | -----
        | (0 rows)
        | 
        | UPDATE 0
step  5 A  [sent   8.361s, done   8.635s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.636s, done   8.966s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    0
        | (1 row)
        | 
step  8 B  [sent   8.966s, done   9.187s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   9.187s, done   9.435s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    0
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS r2_items;
NOTICE:  00000: table "r2_items" does not exist, skipping
DROP TABLE
CREATE TABLE r2_items (id INT PRIMARY KEY, qty INT NOT NULL, version INT NOT NULL);
CREATE TABLE
INSERT INTO r2_items VALUES (1, 1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-stock-read`

Both read a stock of 1, then A decrements it and commits, and then B decrements it (no wait).

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:27:09 JST (2026-12-03T09:27:09Z) / TiDB 2026-12-03 18:58:31 JST (2026-12-03T09:58:31Z) |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's UPDATE gives `40001`. On TiDB, B's UPDATE gives `UPDATE 1`, `RETURNING` is 0, and COMMIT gives `40001`. The final stock is 0 on both |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-stock-read_RR_run1_20261203-185843.txt`, `results/tidb/r2-stock-read_RR_run2_20261203-185855.txt`, `results/tidb/r2-stock-read_RR_run3_20261203-185907.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-stock-read_RR_run1_20261203-182712.txt](results/pg17/r2-stock-read_RR_run1_20261203-182712.txt)):

```text
## r2-stock-read / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.569s, done   0.571s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.571s, done   0.572s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.572s, done   0.575s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    1
        | (1 row)
        | 
step  4 B  [sent   0.575s, done   0.577s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    1
        | (1 row)
        | 
step  5 A  [sent   0.577s, done   0.580s]
        | UPDATE r2_items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;
        |  qty 
        | -----
        |    0
        | (1 row)
        | 
        | UPDATE 1
step  6 A  [sent   0.580s, done   0.583s]
        | COMMIT;
        | COMMIT
step  7 B  [sent   0.583s, done   0.585s]
        | UPDATE r2_items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecUpdate, nodeModifyTable.c:2423
step  8 B  [sent   0.585s, done   0.587s]
        | SELECT qty FROM r2_items WHERE id = 1;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  9 B  [sent   0.587s, done   0.588s]
        | ROLLBACK;
        | ROLLBACK
step 10 A  [sent   0.589s, done   0.591s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    0
        | (1 row)
        |
```

TiDB ([r2-stock-read_RR_run1_20261203-185843.txt](results/tidb/r2-stock-read_RR_run1_20261203-185843.txt)):

```text
## r2-stock-read / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.498s, done   2.817s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.817s, done   3.040s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.040s, done   3.299s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    1
        | (1 row)
        | 
step  4 B  [sent   3.299s, done   3.618s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    1
        | (1 row)
        | 
step  5 A  [sent   3.618s, done   3.940s]
        | UPDATE r2_items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;
        |  qty 
        | -----
        |    0
        | (1 row)
        | 
        | UPDATE 1
step  6 A  [sent   3.940s, done   4.264s]
        | COMMIT;
        | COMMIT
step  7 B  [sent   4.264s, done   4.579s]
        | UPDATE r2_items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;
        |  qty 
        | -----
        |    0
        | (1 row)
        | 
        | UPDATE 1
step  8 B  [sent   4.579s, done   4.899s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    0
        | (1 row)
        | 
step  9 B  [sent   4.900s, done   5.210s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 10 A  [sent   5.210s, done   5.540s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    0
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:27:12 JST (2026-12-03T09:27:12Z) / TiDB 2026-12-03 18:59:07 JST (2026-12-03T09:59:07Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-stock-read_RC_run1_20261203-185919.txt`, `results/tidb/r2-stock-read_RC_run2_20261203-185931.txt`, `results/tidb/r2-stock-read_RC_run3_20261203-185943.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-stock-read_RC_run1_20261203-185919.txt](results/tidb/r2-stock-read_RC_run1_20261203-185919.txt); PostgreSQL 17: [r2-stock-read_RC_run1_20261203-182715.txt](results/pg17/r2-stock-read_RC_run1_20261203-182715.txt)):

```text
## r2-stock-read / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.555s, done   2.761s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.762s, done   3.138s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.138s, done   3.454s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    1
        | (1 row)
        | 
step  4 B  [sent   3.454s, done   3.671s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    1
        | (1 row)
        | 
step  5 A  [sent   3.671s, done   3.924s]
        | UPDATE r2_items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;
        |  qty 
        | -----
        |    0
        | (1 row)
        | 
        | UPDATE 1
step  6 A  [sent   3.924s, done   4.150s]
        | COMMIT;
        | COMMIT
step  7 B  [sent   4.150s, done   4.412s]
        | UPDATE r2_items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;
        |  qty 
        | -----
        | (0 rows)
        | 
        | UPDATE 0
step  8 B  [sent   4.412s, done   4.626s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    0
        | (1 row)
        | 
step  9 B  [sent   4.626s, done   4.844s]
        | COMMIT;
        | COMMIT
step 10 A  [sent   4.844s, done   5.067s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    0
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS r2_items;
DROP TABLE
CREATE TABLE r2_items (id INT PRIMARY KEY, qty INT NOT NULL, version INT NOT NULL);
CREATE TABLE
INSERT INTO r2_items VALUES (1, 1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-version`

Optimistic locking with a `version` column (the same pattern as JPA's `@Version`). Both read version 0, and A updates first and commits.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:27:15 JST (2026-12-03T09:27:15Z) / TiDB 2026-12-03 18:59:43 JST (2026-12-03T09:59:43Z) |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's `UPDATE ... WHERE version = 0` gives `40001`. On TiDB it gives `UPDATE 1` (PostgreSQL's READ COMMITTED would give `UPDATE 0`), and COMMIT gives `40001`. The final value is A's update on both |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-version_RR_run1_20261203-185954.txt`, `results/tidb/r2-version_RR_run2_20261203-190007.txt`, `results/tidb/r2-version_RR_run3_20261203-190018.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-version_RR_run1_20261203-182718.txt](results/pg17/r2-version_RR_run1_20261203-182718.txt)):

```text
## r2-version / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.592s, done   0.594s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.594s, done   0.596s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.596s, done   0.599s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    1 |       0
        | (1 row)
        | 
step  4 B  [sent   0.599s, done   0.602s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    1 |       0
        | (1 row)
        | 
step  5 A  [sent   0.602s, done   0.604s]
        | UPDATE r2_items SET qty = 5, version = version + 1 WHERE id = 1 AND version = 0;
        | UPDATE 1
step  6 A  [sent   0.604s, done   0.607s]
        | COMMIT;
        | COMMIT
step  7 B  [sent   0.607s, done   0.610s]
        | UPDATE r2_items SET qty = 7, version = version + 1 WHERE id = 1 AND version = 0;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecUpdate, nodeModifyTable.c:2423
step  8 B  [sent   0.610s, done   0.612s]
        | ROLLBACK;
        | ROLLBACK
step  9 A  [sent   0.612s, done   0.614s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    5 |       1
        | (1 row)
        |
```

TiDB ([r2-version_RR_run1_20261203-185954.txt](results/tidb/r2-version_RR_run1_20261203-185954.txt)):

```text
## r2-version / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.469s, done   2.781s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.781s, done   3.104s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.104s, done   3.420s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    1 |       0
        | (1 row)
        | 
step  4 B  [sent   3.420s, done   3.741s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    1 |       0
        | (1 row)
        | 
step  5 A  [sent   3.741s, done   4.051s]
        | UPDATE r2_items SET qty = 5, version = version + 1 WHERE id = 1 AND version = 0;
        | UPDATE 1
step  6 A  [sent   4.051s, done   4.285s]
        | COMMIT;
        | COMMIT
step  7 B  [sent   4.285s, done   4.531s]
        | UPDATE r2_items SET qty = 7, version = version + 1 WHERE id = 1 AND version = 0;
        | UPDATE 1
step  8 B  [sent   4.531s, done   4.863s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  9 A  [sent   4.863s, done   5.153s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    5 |       1
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:27:18 JST (2026-12-03T09:27:18Z) / TiDB 2026-12-03 19:00:18 JST (2026-12-03T10:00:18Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-version_RC_run1_20261203-190029.txt`, `results/tidb/r2-version_RC_run2_20261203-190041.txt`, `results/tidb/r2-version_RC_run3_20261203-190053.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-version_RC_run1_20261203-190029.txt](results/tidb/r2-version_RC_run1_20261203-190029.txt); PostgreSQL 17: [r2-version_RC_run1_20261203-182721.txt](results/pg17/r2-version_RC_run1_20261203-182721.txt)):

```text
## r2-version / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.655s, done   2.910s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.910s, done   3.128s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.128s, done   3.350s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    1 |       0
        | (1 row)
        | 
step  4 B  [sent   3.350s, done   3.621s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    1 |       0
        | (1 row)
        | 
step  5 A  [sent   3.621s, done   3.858s]
        | UPDATE r2_items SET qty = 5, version = version + 1 WHERE id = 1 AND version = 0;
        | UPDATE 1
step  6 A  [sent   3.858s, done   4.085s]
        | COMMIT;
        | COMMIT
step  7 B  [sent   4.085s, done   4.404s]
        | UPDATE r2_items SET qty = 7, version = version + 1 WHERE id = 1 AND version = 0;
        | UPDATE 0
step  8 B  [sent   4.404s, done   4.724s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   4.724s, done   4.953s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    5 |       1
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS r2_items;
DROP TABLE
CREATE TABLE r2_items (id INT PRIMARY KEY, qty INT NOT NULL, version INT NOT NULL);
CREATE TABLE
INSERT INTO r2_items VALUES (1, 1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-upsert-update`

2 people send `INSERT ... ON CONFLICT (k) DO UPDATE ... RETURNING v` for the same key. A inserts `'a'` (no conflict), and B updates to `v = r2_kv.v || '+b'` on conflict. B's snapshot does not contain A's row.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:27:21 JST (2026-12-03T09:27:21Z) / TiDB 2026-12-03 19:00:53 JST (2026-12-03T10:00:53Z) |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's statement waits for A, then gives `40001`. On TiDB, B's statement waits for A, then gives `INSERT 0 1`, `RETURNING` is `a+b` (the value updated from the `a` that A committed), and COMMIT gives `40001`. The final value is `a` on both |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt`, `results/tidb/r2-upsert-update_RR_run2_20261203-190124.txt`, `results/tidb/r2-upsert-update_RR_run3_20261203-190140.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-upsert-update_RR_run1_20261203-182729.txt](results/pg17/r2-upsert-update_RR_run1_20261203-182729.txt)):

```text
## r2-upsert-update / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.630s, done   0.632s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.632s, done   0.634s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.634s, done   0.638s]
        | INSERT INTO r2_kv VALUES (1, 'a') ON CONFLICT (k) DO UPDATE SET v = r2_kv.v || '+a' RETURNING v;
        |  v 
        | ---
        |  a
        | (1 row)
        | 
        | INSERT 0 1
step  4 B  [sent   0.638s, done   5.659s]  WAITED (no reply within threshold)
        | INSERT INTO r2_kv VALUES (1, 'b') ON CONFLICT (k) DO UPDATE SET v = r2_kv.v || '+b' RETURNING v;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecCheckTupleVisible, nodeModifyTable.c:334
step  5 A  [sent   5.653s, done   5.659s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   5.659s, done   5.662s]
        | ROLLBACK;
        | ROLLBACK
step  8 A  [sent   5.662s, done   5.665s]
        | SELECT k, v FROM r2_kv;
        |  k | v 
        | ---+---
        |  1 | a
        | (1 row)
        |
```

TiDB ([r2-upsert-update_RR_run1_20261203-190109.txt](results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt)):

```text
## r2-upsert-update / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.683s, done   3.003s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   3.003s, done   3.322s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.322s, done   3.643s]
        | INSERT INTO r2_kv VALUES (1, 'a') ON CONFLICT (k) DO UPDATE SET v = r2_kv.v || '+a' RETURNING v;
        |  v 
        | ---
        |  a
        | (1 row)
        | 
        | INSERT 0 1
step  4 B  [sent   3.643s, done   9.229s]  WAITED (no reply within threshold)
        | INSERT INTO r2_kv VALUES (1, 'b') ON CONFLICT (k) DO UPDATE SET v = r2_kv.v || '+b' RETURNING v;
        |   v  
        | -----
        |  a+b
        | (1 row)
        | 
        | INSERT 0 1
step  5 A  [sent   8.647s, done   9.229s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   9.229s, done   9.460s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  8 A  [sent   9.460s, done   9.719s]
        | SELECT k, v FROM r2_kv;
        |  k | v 
        | ---+---
        |  1 | a
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:27:29 JST (2026-12-03T09:27:29Z) / TiDB 2026-12-03 19:01:40 JST (2026-12-03T10:01:40Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-upsert-update_RC_run1_20261203-190156.txt`, `results/tidb/r2-upsert-update_RC_run2_20261203-190211.txt`, `results/tidb/r2-upsert-update_RC_run3_20261203-190227.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-upsert-update_RC_run1_20261203-190156.txt](results/tidb/r2-upsert-update_RC_run1_20261203-190156.txt); PostgreSQL 17: [r2-upsert-update_RC_run1_20261203-182737.txt](results/pg17/r2-upsert-update_RC_run1_20261203-182737.txt)):

```text
## r2-upsert-update / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.467s, done   2.693s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.693s, done   2.918s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   2.918s, done   3.144s]
        | INSERT INTO r2_kv VALUES (1, 'a') ON CONFLICT (k) DO UPDATE SET v = r2_kv.v || '+a' RETURNING v;
        |  v 
        | ---
        |  a
        | (1 row)
        | 
        | INSERT 0 1
step  4 B  [sent   3.144s, done   8.546s]  WAITED (no reply within threshold)
        | INSERT INTO r2_kv VALUES (1, 'b') ON CONFLICT (k) DO UPDATE SET v = r2_kv.v || '+b' RETURNING v;
        |   v  
        | -----
        |  a+b
        | (1 row)
        | 
        | INSERT 0 1
step  5 A  [sent   8.153s, done   8.545s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.546s, done   8.858s]
        | COMMIT;
        | COMMIT
step  8 A  [sent   8.858s, done   9.188s]
        | SELECT k, v FROM r2_kv;
        |  k |  v  
        | ---+-----
        |  1 | a+b
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS r2_kv;
NOTICE:  00000: table "r2_kv" does not exist, skipping
DROP TABLE
CREATE TABLE r2_kv (k INT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE

# psql exit code: 0
```

### `r2-upsert-nothing`

2 people send `INSERT ... ON CONFLICT DO NOTHING` for the same key.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:27:37 JST (2026-12-03T09:27:37Z) / TiDB 2026-12-03 19:02:27 JST (2026-12-03T10:02:27Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.txt`, `results/tidb/r2-upsert-nothing_RR_run2_20261203-190258.txt`, `results/tidb/r2-upsert-nothing_RR_run3_20261203-190316.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-upsert-nothing_RR_run1_20261203-190243.txt](results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.txt); PostgreSQL 17: [r2-upsert-nothing_RR_run1_20261203-182745.txt](results/pg17/r2-upsert-nothing_RR_run1_20261203-182745.txt)):

```text
## r2-upsert-nothing / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.786s, done   3.006s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   3.006s, done   3.270s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.270s, done   3.526s]
        | INSERT INTO r2_kv VALUES (1, 'a') ON CONFLICT (k) DO NOTHING RETURNING v;
        |  v 
        | ---
        |  a
        | (1 row)
        | 
        | INSERT 0 1
step  4 B  [sent   3.526s, done   8.925s]  WAITED (no reply within threshold)
        | INSERT INTO r2_kv VALUES (1, 'b') ON CONFLICT (k) DO NOTHING RETURNING v;
        | ERROR:  40001: could not serialize access due to concurrent update
step  5 A  [sent   8.534s, done   8.925s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.925s, done   9.283s]
        | ROLLBACK;
        | ROLLBACK
step  8 A  [sent   9.283s, done   9.536s]
        | SELECT k, v FROM r2_kv;
        |  k | v 
        | ---+---
        |  1 | a
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:27:46 JST (2026-12-03T09:27:46Z) / TiDB 2026-12-03 19:03:17 JST (2026-12-03T10:03:17Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-upsert-nothing_RC_run1_20261203-190332.txt`, `results/tidb/r2-upsert-nothing_RC_run2_20261203-190348.txt`, `results/tidb/r2-upsert-nothing_RC_run3_20261203-190403.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-upsert-nothing_RC_run1_20261203-190332.txt](results/tidb/r2-upsert-nothing_RC_run1_20261203-190332.txt); PostgreSQL 17: [r2-upsert-nothing_RC_run1_20261203-182753.txt](results/pg17/r2-upsert-nothing_RC_run1_20261203-182753.txt)):

```text
## r2-upsert-nothing / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.798s, done   3.117s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   3.117s, done   3.335s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.335s, done   3.597s]
        | INSERT INTO r2_kv VALUES (1, 'a') ON CONFLICT (k) DO NOTHING RETURNING v;
        |  v 
        | ---
        |  a
        | (1 row)
        | 
        | INSERT 0 1
step  4 B  [sent   3.597s, done   8.854s]  WAITED (no reply within threshold)
        | INSERT INTO r2_kv VALUES (1, 'b') ON CONFLICT (k) DO NOTHING RETURNING v;
        |  v 
        | ---
        | (0 rows)
        | 
        | INSERT 0 0
step  5 A  [sent   8.600s, done   8.849s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.854s, done   9.068s]
        | COMMIT;
        | COMMIT
step  8 A  [sent   9.068s, done   9.354s]
        | SELECT k, v FROM r2_kv;
        |  k | v 
        | ---+---
        |  1 | a
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS r2_kv;
DROP TABLE
CREATE TABLE r2_kv (k INT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE

# psql exit code: 0
```

### `r2-queue`

2 workers take the next job at the same time with `FOR UPDATE SKIP LOCKED` (scenario 3).

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:27:54 JST (2026-12-03T09:27:54Z) / TiDB 2026-12-03 19:04:03 JST (2026-12-03T10:04:03Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-queue_RR_run1_20261203-190415.txt`, `results/tidb/r2-queue_RR_run2_20261203-190430.txt`, `results/tidb/r2-queue_RR_run3_20261203-190443.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-queue_RR_run1_20261203-190415.txt](results/tidb/r2-queue_RR_run1_20261203-190415.txt); PostgreSQL 17: [r2-queue_RR_run1_20261203-182757.txt](results/pg17/r2-queue_RR_run1_20261203-182757.txt)):

```text
## r2-queue / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.957s, done   3.187s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   3.187s, done   3.400s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.400s, done   3.768s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
step  4 B  [sent   3.768s, done   4.085s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
step  5 A  [sent   4.085s, done   4.405s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 1;
        | UPDATE 1
step  6 A  [sent   4.405s, done   4.724s]
        | COMMIT;
        | COMMIT
step  7 B  [sent   4.724s, done   5.044s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 2;
        | UPDATE 1
step  8 B  [sent   5.045s, done   5.366s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   5.366s, done   5.677s]
        | SELECT id, status FROM r2_jobs ORDER BY id;
        |  id | status 
        | ----+--------
        |   1 | done
        |   2 | done
        |   3 | new
        | (3 rows)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:27:57 JST (2026-12-03T09:27:57Z) / TiDB 2026-12-03 19:04:43 JST (2026-12-03T10:04:43Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-queue_RC_run1_20261203-190455.txt`, `results/tidb/r2-queue_RC_run2_20261203-190507.txt`, `results/tidb/r2-queue_RC_run3_20261203-190519.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-queue_RC_run1_20261203-190455.txt](results/tidb/r2-queue_RC_run1_20261203-190455.txt); PostgreSQL 17: [r2-queue_RC_run1_20261203-182800.txt](results/pg17/r2-queue_RC_run1_20261203-182800.txt)):

```text
## r2-queue / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.815s, done   3.084s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   3.084s, done   3.450s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   3.451s, done   3.767s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
step  4 B  [sent   3.767s, done   4.006s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
step  5 A  [sent   4.006s, done   4.237s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 1;
        | UPDATE 1
step  6 A  [sent   4.237s, done   4.576s]
        | COMMIT;
        | COMMIT
step  7 B  [sent   4.576s, done   4.891s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 2;
        | UPDATE 1
step  8 B  [sent   4.891s, done   5.212s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   5.212s, done   5.527s]
        | SELECT id, status FROM r2_jobs ORDER BY id;
        |  id | status 
        | ----+--------
        |   1 | done
        |   2 | done
        |   3 | new
        | (3 rows)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS r2_jobs;
NOTICE:  00000: table "r2_jobs" does not exist, skipping
DROP TABLE
CREATE TABLE r2_jobs (id INT PRIMARY KEY, status TEXT NOT NULL);
CREATE TABLE
INSERT INTO r2_jobs VALUES (1, 'new'), (2, 'new'), (3, 'new');
INSERT 0 3

# psql exit code: 0
```

### `r2-queue-stale`

After worker B has taken its snapshot, A finishes job 1 and commits, and then B takes the next job (scenario 3).

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:28:00 JST (2026-12-03T09:28:00Z) / TiDB 2026-12-03 19:05:19 JST (2026-12-03T10:05:19Z) |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's `SKIP LOCKED` read gives `40001`. TiDB returns the finished job 1, and COMMIT gives `40001`. The audit pointed out that the premise of B reading a count before taking a job is somewhat contrived. In round 3 we changed it to a form that processes 2 jobs in a row in one transaction (`r3-queue-batch`) and ran it again. The same difference appeared ([ROUND3-RESULTS.md](ROUND3-RESULTS.md)) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt`, `results/tidb/r2-queue-stale_RR_run2_20261203-190541.txt`, `results/tidb/r2-queue-stale_RR_run3_20261203-190551.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([r2-queue-stale_RR_run1_20261203-182803.txt](results/pg17/r2-queue-stale_RR_run1_20261203-182803.txt)):

```text
## r2-queue-stale / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   0.581s, done   0.583s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.583s, done   0.585s]
        | SELECT count(*) FROM r2_jobs WHERE status = 'new';
        |  count 
        | -------
        |      3
        | (1 row)
        | 
step  3 A  [sent   0.586s, done   0.589s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.589s, done   0.592s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 B  [sent   0.592s, done   0.593s]
        | ROLLBACK;
        | ROLLBACK
step  6 A  [sent   0.593s, done   0.596s]
        | SELECT id, status FROM r2_jobs ORDER BY id;
        |  id | status 
        | ----+--------
        |   1 | done
        |   2 | new
        |   3 | new
        | (3 rows)
        |
```

TiDB ([r2-queue-stale_RR_run1_20261203-190530.txt](results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt)):

```text
## r2-queue-stale / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.698s, done   3.047s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   3.047s, done   3.285s]
        | SELECT count(*) FROM r2_jobs WHERE status = 'new';
        |  count 
        | -------
        |      3
        | (1 row)
        | 
step  3 A  [sent   3.285s, done   3.686s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.686s, done   3.927s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
step  5 B  [sent   3.927s, done   4.168s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  6 A  [sent   4.168s, done   4.489s]
        | SELECT id, status FROM r2_jobs ORDER BY id;
        |  id | status 
        | ----+--------
        |   1 | done
        |   2 | new
        |   3 | new
        | (3 rows)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:28:03 JST (2026-12-03T09:28:03Z) / TiDB 2026-12-03 19:05:51 JST (2026-12-03T10:05:51Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/r2-queue-stale_RC_run1_20261203-190603.txt`, `results/tidb/r2-queue-stale_RC_run2_20261203-190613.txt`, `results/tidb/r2-queue-stale_RC_run3_20261203-190624.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([r2-queue-stale_RC_run1_20261203-190603.txt](results/tidb/r2-queue-stale_RC_run1_20261203-190603.txt); PostgreSQL 17: [r2-queue-stale_RC_run1_20261203-182806.txt](results/pg17/r2-queue-stale_RC_run1_20261203-182806.txt)):

```text
## r2-queue-stale / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.490s, done   2.756s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.756s, done   3.089s]
        | SELECT count(*) FROM r2_jobs WHERE status = 'new';
        |  count 
        | -------
        |      3
        | (1 row)
        | 
step  3 A  [sent   3.089s, done   3.393s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.393s, done   3.714s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
step  5 B  [sent   3.714s, done   4.035s]
        | COMMIT;
        | COMMIT
step  6 A  [sent   4.035s, done   4.253s]
        | SELECT id, status FROM r2_jobs ORDER BY id;
        |  id | status 
        | ----+--------
        |   1 | done
        |   2 | new
        |   3 | new
        | (3 rows)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS r2_jobs;
DROP TABLE
CREATE TABLE r2_jobs (id INT PRIMARY KEY, status TEXT NOT NULL);
CREATE TABLE
INSERT INTO r2_jobs VALUES (1, 'new'), (2, 'new'), (3, 'new');
INSERT 0 3

# psql exit code: 0
```
