# Results (round 2, page 3): parallel experiments, errors in a transaction, and DDL that is accepted but has no effect

**English** | [日本語](ROUND2-RESULTS-3.ja.md)

This page has the results of the parallel experiments with 8 sessions, errors in a transaction, and DDL that is accepted but has no effect (areas 3.2, 5.1 and 5.2). The environment, the other pages, and how the log excerpts and checks are made are on the [round 2 contents page](ROUND2-RESULTS.md).

## 3.2: parallel experiments (8 sessions, 100 times each)

With `java/Parallel.java`, 8 sessions each updated the same row 100 times. The counts vary from run to run, so the 3 runs were not compared for a match. What was compared is the kinds of results (which statement gave which error) and a check of the final value. "Check" in the tables says whether the final value matches the value computed from the number of successes.

The counts are not numbers to compare with PostgreSQL as success or conflict rates. PostgreSQL runs in local Docker and TiDB is in us-east-1, so the round-trip time of one statement differs by orders of magnitude, and so does the number of transactions that overlap in the same time. In the logs of the two-session experiments, the median time from sending a statement that did not wait to its completion is 0.003 s for PostgreSQL 17 (763 statements) and 0.236 s for TiDB (1982 statements).

#### `counter`

`UPDATE r2_par SET n = n + 1 WHERE id = 1` in autocommit (scenario 13).

| Target | Log | Outcomes and counts | Check |
|---|---|---|---|
| pg17 | [r2_par_counter_20261203-215819.txt](results/pg17/r2_par_counter_20261203-215819.txt) | ok: 800; final n 800 | final n = successes ? true |
| pg18 | [r2_par_counter_20261203-215901.txt](results/pg18/r2_par_counter_20261203-215901.txt) | ok: 800; final n 800 | final n = successes ? true |
| tidb | [r2_par_counter_20261203-220037.txt](results/tidb/r2_par_counter_20261203-220037.txt) | ok: 800; final n 800 | final n = successes ? true |
| tidb | [r2_par_counter_20261203-224933.txt](results/tidb/r2_par_counter_20261203-224933.txt) | ok: 800; final n 800 | final n = successes ? true |
| tidb | [r2_par_counter_20261203-230510.txt](results/tidb/r2_par_counter_20261203-230510.txt) | ok: 800; final n 800 | final n = successes ? true |

#### `counter-rc`

The same UPDATE in a READ COMMITTED transaction.

| Target | Log | Outcomes and counts | Check |
|---|---|---|---|
| pg17 | [r2_par_counter-rc_20261203-215824.txt](results/pg17/r2_par_counter-rc_20261203-215824.txt) | committed: 800; final n 800 | final n = successes ? true |
| pg18 | [r2_par_counter-rc_20261203-215907.txt](results/pg18/r2_par_counter-rc_20261203-215907.txt) | committed: 800; final n 800 | final n = successes ? true |
| tidb | [r2_par_counter-rc_20261203-220528.txt](results/tidb/r2_par_counter-rc_20261203-220528.txt) | committed: 800; final n 800 | final n = successes ? true |
| tidb | [r2_par_counter-rc_20261203-225231.txt](results/tidb/r2_par_counter-rc_20261203-225231.txt) | committed: 800; final n 800 | final n = successes ? true |
| tidb | [r2_par_counter-rc_20261203-230807.txt](results/tidb/r2_par_counter-rc_20261203-230807.txt) | committed: 800; final n 800 | final n = successes ? true |

#### `counter-rr`

The same UPDATE after a SELECT in a REPEATABLE READ transaction. PostgreSQL gives 40001 at the UPDATE, and TiDB at COMMIT.

| Target | Log | Outcomes and counts | Check |
|---|---|---|---|
| pg17 | [r2_par_counter-rr_20261203-215829.txt](results/pg17/r2_par_counter-rr_20261203-215829.txt) | UPDATE 40001: 690, committed: 110; final n 110 | final n = successes ? true |
| pg18 | [r2_par_counter-rr_20261203-215912.txt](results/pg18/r2_par_counter-rr_20261203-215912.txt) | UPDATE 40001: 692, committed: 108; final n 108 | final n = successes ? true |
| tidb | [r2_par_counter-rr_20261203-221008.txt](results/tidb/r2_par_counter-rr_20261203-221008.txt) | COMMIT 40001 after UPDATE 1: 548, committed: 252; final n 252 | final n = successes ? true |
| tidb | [r2_par_counter-rr_20261203-225526.txt](results/tidb/r2_par_counter-rr_20261203-225526.txt) | COMMIT 40001 after UPDATE 1: 684, committed: 116; final n 116 | final n = successes ? true |
| tidb | [r2_par_counter-rr_20261203-231102.txt](results/tidb/r2_par_counter-rr_20261203-231102.txt) | COMMIT 40001 after UPDATE 1: 678, committed: 122; final n 122 | final n = successes ? true |

#### `lost-update`

Read the value in READ COMMITTED, add 1 in the app and write it back. Updates are lost on both (this also happens on PostgreSQL, so it is not a difference).

| Target | Log | Outcomes and counts | Check |
|---|---|---|---|
| pg17 | [r2_par_lost-update_20261203-215835.txt](results/pg17/r2_par_lost-update_20261203-215835.txt) | committed: 800, lost updates: 700; final n 100 | final n = committed - lost updates ? true |
| pg18 | [r2_par_lost-update_20261203-215917.txt](results/pg18/r2_par_lost-update_20261203-215917.txt) | committed: 800, lost updates: 703; final n 97 | final n = committed - lost updates ? true |
| tidb | [r2_par_lost-update_20261203-223429.txt](results/tidb/r2_par_lost-update_20261203-223429.txt) | committed: 800, lost updates: 680; final n 120 | final n = committed - lost updates ? true |
| tidb | [r2_par_lost-update_20261203-225828.txt](results/tidb/r2_par_lost-update_20261203-225828.txt) | committed: 800, lost updates: 686; final n 114 | final n = committed - lost updates ? true |
| tidb | [r2_par_lost-update_20261203-231403.txt](results/tidb/r2_par_lost-update_20261203-231403.txt) | committed: 800, lost updates: 685; final n 115 | final n = committed - lost updates ? true |

#### `stock`

`UPDATE r2_par SET n = n - 1 WHERE id = 1 AND n > 0` in autocommit (stock of 400).

| Target | Log | Outcomes and counts | Check |
|---|---|---|---|
| pg17 | [r2_par_stock_20261203-215840.txt](results/pg17/r2_par_stock_20261203-215840.txt) | sold out (UPDATE 0): 400, took one (UPDATE 1): 400; final n 0 | final n = initial - successes ? true; final n >= 0 ? true |
| pg18 | [r2_par_stock_20261203-215922.txt](results/pg18/r2_par_stock_20261203-215922.txt) | sold out (UPDATE 0): 400, took one (UPDATE 1): 400; final n 0 | final n = initial - successes ? true; final n >= 0 ? true |
| tidb | [r2_par_stock_20261203-224826.txt](results/tidb/r2_par_stock_20261203-224826.txt) | sold out (UPDATE 0): 400, took one (UPDATE 1): 400; final n 0 | final n = initial - successes ? true; final n >= 0 ? true |
| tidb | [r2_par_stock_20261203-225901.txt](results/tidb/r2_par_stock_20261203-225901.txt) | sold out (UPDATE 0): 400, took one (UPDATE 1): 400; final n 0 | final n = initial - successes ? true; final n >= 0 ? true |
| tidb | [r2_par_stock_20261203-231435.txt](results/tidb/r2_par_stock_20261203-231435.txt) | sold out (UPDATE 0): 400, took one (UPDATE 1): 400; final n 0 | final n = initial - successes ? true; final n >= 0 ? true |

#### `stock-rc`

The same UPDATE in a READ COMMITTED transaction.

| Target | Log | Outcomes and counts | Check |
|---|---|---|---|
| pg17 | [r2_par_stock-rc_20261203-215845.txt](results/pg17/r2_par_stock-rc_20261203-215845.txt) | sold out (UPDATE 0): 400, took one (UPDATE 1): 400; final n 0 | final n = initial - successes ? true; final n >= 0 ? true |
| pg18 | [r2_par_stock-rc_20261203-215928.txt](results/pg18/r2_par_stock-rc_20261203-215928.txt) | sold out (UPDATE 0): 400, took one (UPDATE 1): 400; final n 0 | final n = initial - successes ? true; final n >= 0 ? true |
| tidb | [r2_par_stock-rc_20261203-223722.txt](results/tidb/r2_par_stock-rc_20261203-223722.txt) | sold out (UPDATE 0): 400, took one (UPDATE 1): 400; final n 0 | final n = initial - successes ? true; final n >= 0 ? true |
| tidb | [r2_par_stock-rc_20261203-230108.txt](results/tidb/r2_par_stock-rc_20261203-230108.txt) | sold out (UPDATE 0): 400, took one (UPDATE 1): 400; final n 0 | final n = initial - successes ? true; final n >= 0 ? true |
| tidb | [r2_par_stock-rc_20261203-231642.txt](results/tidb/r2_par_stock-rc_20261203-231642.txt) | sold out (UPDATE 0): 400, took one (UPDATE 1): 400; final n 0 | final n = initial - successes ? true; final n >= 0 ? true |

#### `stock-rr`

The same UPDATE in a REPEATABLE READ transaction (scenario 1). PostgreSQL gives 40001 at the UPDATE, and TiDB at the COMMIT after `UPDATE 1`.

| Target | Log | Outcomes and counts | Check |
|---|---|---|---|
| pg17 | [r2_par_stock-rr_20261203-215850.txt](results/pg17/r2_par_stock-rr_20261203-215850.txt) | UPDATE 40001: 685, took one (UPDATE 1): 115; final n 285 | final n = initial - successes ? true; final n >= 0 ? true |
| pg18 | [r2_par_stock-rr_20261203-215933.txt](results/pg18/r2_par_stock-rr_20261203-215933.txt) | UPDATE 40001: 671, took one (UPDATE 1): 129; final n 271 | final n = initial - successes ? true; final n >= 0 ? true |
| tidb | [r2_par_stock-rr_20261203-224016.txt](results/tidb/r2_par_stock-rr_20261203-224016.txt) | COMMIT 40001 after UPDATE 1: 623, took one (UPDATE 1): 177; final n 223 | final n = initial - successes ? true; final n >= 0 ? true |
| tidb | [r2_par_stock-rr_20261203-230404.txt](results/tidb/r2_par_stock-rr_20261203-230404.txt) | COMMIT 40001 after UPDATE 1: 600, took one (UPDATE 1): 200; final n 200 | final n = initial - successes ? true; final n >= 0 ? true |
| tidb | [r2_par_stock-rr_20261203-231937.txt](results/tidb/r2_par_stock-rr_20261203-231937.txt) | COMMIT 40001 after UPDATE 1: 648, took one (UPDATE 1): 152; final n 248 | final n = initial - successes ? true; final n >= 0 ? true |

#### `upsert`

`INSERT ... ON CONFLICT (k) DO UPDATE SET n = r2_par_kv.n + 1` in autocommit, with 5 keys.

| Target | Log | Outcomes and counts | Check |
|---|---|---|---|
| pg17 | [r2_par_upsert_20261203-215855.txt](results/pg17/r2_par_upsert_20261203-215855.txt) | ok: 800;  | sum(n) = expected sum ? true |
| pg18 | [r2_par_upsert_20261203-215937.txt](results/pg18/r2_par_upsert_20261203-215937.txt) | ok: 800;  | sum(n) = expected sum ? true |
| tidb | [r2_par_upsert_20261203-224900.txt](results/tidb/r2_par_upsert_20261203-224900.txt) | ok: 800;  | sum(n) = expected sum ? true |
| tidb | [r2_par_upsert_20261203-230437.txt](results/tidb/r2_par_upsert_20261203-230437.txt) | ok: 800;  | sum(n) = expected sum ? true |
| tidb | [r2_par_upsert_20261203-232010.txt](results/tidb/r2_par_upsert_20261203-232010.txt) | ok: 800;  | sum(n) = expected sum ? true |

In the first TiDB run of `stock`, the connection dropped partway (2026-12-03 22:34 to 22:35 JST: `08003` 223 times, `08006` 8 times, and `UnknownHostException` on the connection for the final check). This met a stop condition set in advance (the service is unstable), so we stopped there, flagged it, and ran it again after being told to resume. The log of the dropped run is kept in [r2_par_stock_20261203-223512.txt](results/tidb/r2_par_stock_20261203-223512.txt) and is not in the table above.

---

## 5.1: errors in a transaction

### SQL (`sql/r2_txerror.sql`)

What happens after a statement fails inside a transaction (the failed state, COMMIT, SAVEPOINT, READ ONLY).

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:34:43 JST (2026-12-03T09:34:43Z) / PostgreSQL 18 2026-12-03 18:35:51 JST (2026-12-03T09:35:51Z) / TiDB 2026-12-03 21:48:53 JST (2026-12-03T12:48:53Z) |
| What was run | [sql/r2_txerror.sql](sql/r2_txerror.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_txerror_20261203-214918.txt`, `results/tidb/r2_txerror_20261203-215108.txt`, `results/tidb/r2_txerror_20261203-215306.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_txerror_20261203-183553.txt](results/pg18/r2_txerror_20261203-183553.txt) |

PostgreSQL 17 ([r2_txerror_20261203-183445.txt](results/pg17/r2_txerror_20261203-183445.txt)):

```text
DROP TABLE IF EXISTS r2_tx;
DROP TABLE
CREATE TABLE r2_tx (id INT PRIMARY KEY, v TEXT);
CREATE TABLE
DROP SEQUENCE IF EXISTS r2_tx_seq;
DROP SEQUENCE
CREATE SEQUENCE r2_tx_seq;
CREATE SEQUENCE
-- 1. エラーの後、同じトランザクションで文を続けて COMMIT する
BEGIN;
BEGIN
INSERT INTO r2_tx VALUES (1, 'first');
INSERT 0 1
INSERT INTO r2_tx VALUES (1, 'dup');
ERROR:  23505: duplicate key value violates unique constraint "r2_tx_pkey"
DETAIL:  Key (id)=(1) already exists.
SCHEMA NAME:  public
TABLE NAME:  r2_tx
CONSTRAINT NAME:  r2_tx_pkey
LOCATION:  _bt_check_unique, nbtinsert.c:666
SELECT count(*) FROM r2_tx;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
LOCATION:  exec_simple_query, postgres.c:1141
INSERT INTO r2_tx VALUES (2, 'after error');
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
LOCATION:  exec_simple_query, postgres.c:1141
COMMIT;
ROLLBACK
SELECT id, v FROM r2_tx ORDER BY id;
 id | v 
----+---
(0 rows)

-- 2. SAVEPOINT まで戻して続ける
BEGIN;
BEGIN
INSERT INTO r2_tx VALUES (10, 'a');
INSERT 0 1
SAVEPOINT s1;
SAVEPOINT
INSERT INTO r2_tx VALUES (10, 'dup');
ERROR:  23505: duplicate key value violates unique constraint "r2_tx_pkey"
DETAIL:  Key (id)=(10) already exists.
SCHEMA NAME:  public
TABLE NAME:  r2_tx
CONSTRAINT NAME:  r2_tx_pkey
LOCATION:  _bt_check_unique, nbtinsert.c:666
SELECT count(*) FROM r2_tx;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
LOCATION:  exec_simple_query, postgres.c:1141
ROLLBACK TO SAVEPOINT s1;
ROLLBACK
INSERT INTO r2_tx VALUES (11, 'b');
INSERT 0 1
COMMIT;
COMMIT
SELECT id, v FROM r2_tx ORDER BY id;
 id | v 
----+---
 10 | a
 11 | b
(2 rows)

-- 3. 複数行の INSERT の途中で失敗する（自動コミット）
INSERT INTO r2_tx VALUES (20, 'x'), (21, 'y'), (10, 'dup');
ERROR:  23505: duplicate key value violates unique constraint "r2_tx_pkey"
DETAIL:  Key (id)=(10) already exists.
SCHEMA NAME:  public
TABLE NAME:  r2_tx
CONSTRAINT NAME:  r2_tx_pkey
LOCATION:  _bt_check_unique, nbtinsert.c:666
SELECT id, v FROM r2_tx ORDER BY id;
 id | v 
----+---
 10 | a
 11 | b
(2 rows)

-- 4. 同じ名前の SAVEPOINT と RELEASE
BEGIN;
BEGIN
SAVEPOINT s;
SAVEPOINT
INSERT INTO r2_tx VALUES (30, 'p');
INSERT 0 1
SAVEPOINT s;
SAVEPOINT
INSERT INTO r2_tx VALUES (31, 'q');
INSERT 0 1
ROLLBACK TO SAVEPOINT s;
ROLLBACK
SELECT id FROM r2_tx WHERE id >= 30 ORDER BY id;
 id 
----
 30
(1 row)

RELEASE SAVEPOINT s;
RELEASE
ROLLBACK TO SAVEPOINT s;
ROLLBACK
SELECT id FROM r2_tx WHERE id >= 30 ORDER BY id;
 id 
----
(0 rows)

COMMIT;
COMMIT
SELECT id, v FROM r2_tx ORDER BY id;
 id | v 
----+---
 10 | a
 11 | b
(2 rows)

-- 5. トランザクションの外での COMMIT と ROLLBACK
COMMIT;
WARNING:  25P01: there is no transaction in progress
LOCATION:  EndTransactionBlock, xact.c:4121
COMMIT
ROLLBACK;
WARNING:  25P01: there is no transaction in progress
LOCATION:  UserAbortTransactionBlock, xact.c:4244
ROLLBACK
-- 6. 読み取り専用トランザクション
BEGIN READ ONLY;
BEGIN
SELECT id FROM r2_tx WHERE id = 1 FOR UPDATE;
ERROR:  25006: cannot execute SELECT FOR UPDATE in a read-only transaction
LOCATION:  PreventCommandIfReadOnly, utility.c:407
ROLLBACK;
ROLLBACK
BEGIN READ ONLY;
BEGIN
UPDATE r2_tx SET v = 'ro' WHERE id = 11;
ERROR:  25006: cannot execute UPDATE in a read-only transaction
LOCATION:  PreventCommandIfReadOnly, utility.c:407
ROLLBACK;
ROLLBACK
BEGIN READ ONLY;
BEGIN
SELECT nextval('r2_tx_seq');
ERROR:  25006: cannot execute nextval() in a read-only transaction
LOCATION:  PreventCommandIfReadOnly, utility.c:407
ROLLBACK;
ROLLBACK
BEGIN;
BEGIN
SET TRANSACTION READ ONLY;
SET
INSERT INTO r2_tx VALUES (40, 'ro');
ERROR:  25006: cannot execute INSERT in a read-only transaction
LOCATION:  PreventCommandIfReadOnly, utility.c:407
ROLLBACK;
ROLLBACK
-- 7. エラーの後に ROLLBACK ではなく、別の BEGIN を送る
BEGIN;
BEGIN
INSERT INTO r2_tx VALUES (10, 'dup');
ERROR:  23505: duplicate key value violates unique constraint "r2_tx_pkey"
DETAIL:  Key (id)=(10) already exists.
SCHEMA NAME:  public
TABLE NAME:  r2_tx
CONSTRAINT NAME:  r2_tx_pkey
LOCATION:  _bt_check_unique, nbtinsert.c:666
BEGIN;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
LOCATION:  exec_simple_query, postgres.c:1141
ROLLBACK;
ROLLBACK
SELECT id, v FROM r2_tx ORDER BY id;
 id | v 
----+---
 10 | a
 11 | b
(2 rows)


# psql exit code: 0
```

TiDB ([r2_txerror_20261203-214918.txt](results/tidb/r2_txerror_20261203-214918.txt)):

```text
DROP TABLE IF EXISTS r2_tx;
NOTICE:  00000: table "r2_tx" does not exist, skipping
DROP TABLE
CREATE TABLE r2_tx (id INT PRIMARY KEY, v TEXT);
CREATE TABLE
DROP SEQUENCE IF EXISTS r2_tx_seq;
DROP SEQUENCE
CREATE SEQUENCE r2_tx_seq;
CREATE SEQUENCE
-- 1. エラーの後、同じトランザクションで文を続けて COMMIT する
BEGIN;
BEGIN
INSERT INTO r2_tx VALUES (1, 'first');
INSERT 0 1
INSERT INTO r2_tx VALUES (1, 'dup');
ERROR:  23505: duplicate key value violates unique constraint "r2_tx_pkey"
DETAIL:  Key (id)=(1) already exists.
SELECT count(*) FROM r2_tx;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
INSERT INTO r2_tx VALUES (2, 'after error');
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
COMMIT;
ROLLBACK
SELECT id, v FROM r2_tx ORDER BY id;
 id | v 
----+---
(0 rows)

-- 2. SAVEPOINT まで戻して続ける
BEGIN;
BEGIN
INSERT INTO r2_tx VALUES (10, 'a');
INSERT 0 1
SAVEPOINT s1;
SAVEPOINT
INSERT INTO r2_tx VALUES (10, 'dup');
ERROR:  23505: duplicate key value violates unique constraint "r2_tx_pkey"
DETAIL:  Key (id)=(10) already exists.
SELECT count(*) FROM r2_tx;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
ROLLBACK TO SAVEPOINT s1;
ROLLBACK
INSERT INTO r2_tx VALUES (11, 'b');
INSERT 0 1
COMMIT;
COMMIT
SELECT id, v FROM r2_tx ORDER BY id;
 id | v 
----+---
 10 | a
 11 | b
(2 rows)

-- 3. 複数行の INSERT の途中で失敗する（自動コミット）
INSERT INTO r2_tx VALUES (20, 'x'), (21, 'y'), (10, 'dup');
ERROR:  23505: duplicate key value violates unique constraint "r2_tx_pkey"
DETAIL:  Key (id)=(10) already exists.
SELECT id, v FROM r2_tx ORDER BY id;
 id | v 
----+---
 10 | a
 11 | b
(2 rows)

-- 4. 同じ名前の SAVEPOINT と RELEASE
BEGIN;
BEGIN
SAVEPOINT s;
SAVEPOINT
INSERT INTO r2_tx VALUES (30, 'p');
INSERT 0 1
SAVEPOINT s;
SAVEPOINT
INSERT INTO r2_tx VALUES (31, 'q');
INSERT 0 1
ROLLBACK TO SAVEPOINT s;
ROLLBACK
SELECT id FROM r2_tx WHERE id >= 30 ORDER BY id;
 id 
----
 30
(1 row)

RELEASE SAVEPOINT s;
RELEASE
ROLLBACK TO SAVEPOINT s;
ROLLBACK
SELECT id FROM r2_tx WHERE id >= 30 ORDER BY id;
 id 
----
(0 rows)

COMMIT;
COMMIT
SELECT id, v FROM r2_tx ORDER BY id;
 id | v 
----+---
 10 | a
 11 | b
(2 rows)

-- 5. トランザクションの外での COMMIT と ROLLBACK
COMMIT;
COMMIT
ROLLBACK;
ROLLBACK
-- 6. 読み取り専用トランザクション
BEGIN READ ONLY;
BEGIN
SELECT id FROM r2_tx WHERE id = 1 FOR UPDATE;
ERROR:  25006: cannot execute SELECT FOR UPDATE in a read-only transaction
ROLLBACK;
ROLLBACK
BEGIN READ ONLY;
BEGIN
UPDATE r2_tx SET v = 'ro' WHERE id = 11;
ERROR:  25006: cannot execute UPDATE in a read-only transaction
ROLLBACK;
ROLLBACK
BEGIN READ ONLY;
BEGIN
SELECT nextval('r2_tx_seq');
ERROR:  25006: cannot execute nextval() in a read-only transaction
ROLLBACK;
ROLLBACK
BEGIN;
BEGIN
SET TRANSACTION READ ONLY;
SET
INSERT INTO r2_tx VALUES (40, 'ro');
ERROR:  25006: cannot execute INSERT in a read-only transaction
ROLLBACK;
ROLLBACK
-- 7. エラーの後に ROLLBACK ではなく、別の BEGIN を送る
BEGIN;
BEGIN
INSERT INTO r2_tx VALUES (10, 'dup');
ERROR:  23505: duplicate key value violates unique constraint "r2_tx_pkey"
DETAIL:  Key (id)=(10) already exists.
BEGIN;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
ROLLBACK;
ROLLBACK
SELECT id, v FROM r2_tx ORDER BY id;
 id | v 
----+---
 10 | a
 11 | b
(2 rows)


# psql exit code: 0
```

### JDBC (`java/TxError.java`)

With pgJDBC, an error inside a transaction is caught and swallowed, and `commit()` is called anyway. This was also run with `autosave=always`.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:35:41 JST (2026-12-03T09:35:41Z) / PostgreSQL 18 2026-12-03 18:35:47 JST (2026-12-03T09:35:47Z) / TiDB 2026-12-03 21:50:06 JST (2026-12-03T12:50:06Z) |
| What was run | [java/TxError.java](java/TxError.java) |
| Reproduced on TiDB | 3 runs give the same output: `results/tidb/r2_txerror_jdbc_20261203-215040.txt`, `results/tidb/r2_txerror_jdbc_20261203-215240.txt`, `results/tidb/r2_txerror_jdbc_20261203-215444.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_txerror_jdbc_20261203-183551.txt](results/pg18/r2_txerror_jdbc_20261203-183551.txt) |

PostgreSQL 17 ([r2_txerror_jdbc_20261203-183544.txt](results/pg17/r2_txerror_jdbc_20261203-183544.txt)):

```text
== 1. catch the error, run another statement, then commit()
  ok   : INSERT INTO r2_jtx VALUES (2)
  error: INSERT INTO r2_jtx VALUES (1)
         23505 ERROR: duplicate key value violates unique constraint "r2_jtx_pkey" /   Detail: Key (id)=(1) already exists.
  error: INSERT INTO r2_jtx VALUES (3)
         25P02 ERROR: current transaction is aborted, commands ignored until end of transaction block
  commit(): returned normally
  rows : 1

== 2. catch the error and commit() at once
  ok   : INSERT INTO r2_jtx VALUES (2)
  error: INSERT INTO r2_jtx VALUES (1)
         23505 ERROR: duplicate key value violates unique constraint "r2_jtx_pkey" /   Detail: Key (id)=(1) already exists.
  commit(): returned normally
  rows : 1

== 3. roll back to a Savepoint, then commit()
  ok   : INSERT INTO r2_jtx VALUES (2)
  error: INSERT INTO r2_jtx VALUES (1)
         23505 ERROR: duplicate key value violates unique constraint "r2_jtx_pkey" /   Detail: Key (id)=(1) already exists.
  rollback(savepoint): ok
  ok   : INSERT INTO r2_jtx VALUES (3)
  commit(): returned normally
  rows : 1 2 3

== 4. as 1, with autosave=always
  ok   : INSERT INTO r2_jtx VALUES (2)
  error: INSERT INTO r2_jtx VALUES (1)
         23505 ERROR: duplicate key value violates unique constraint "r2_jtx_pkey" /   Detail: Key (id)=(1) already exists.
  ok   : INSERT INTO r2_jtx VALUES (3)
  commit(): returned normally
  rows : 1 2 3

# exit code: 0
```

TiDB ([r2_txerror_jdbc_20261203-215040.txt](results/tidb/r2_txerror_jdbc_20261203-215040.txt)):

```text
== 1. catch the error, run another statement, then commit()
  ok   : INSERT INTO r2_jtx VALUES (2)
  error: INSERT INTO r2_jtx VALUES (1)
         23505 ERROR: duplicate key value violates unique constraint "r2_jtx_pkey" /   Detail: Key (id)=(1) already exists.
  error: INSERT INTO r2_jtx VALUES (3)
         25P02 ERROR: current transaction is aborted, commands ignored until end of transaction block
  commit(): returned normally
  rows : 1

== 2. catch the error and commit() at once
  ok   : INSERT INTO r2_jtx VALUES (2)
  error: INSERT INTO r2_jtx VALUES (1)
         23505 ERROR: duplicate key value violates unique constraint "r2_jtx_pkey" /   Detail: Key (id)=(1) already exists.
  commit(): returned normally
  rows : 1

== 3. roll back to a Savepoint, then commit()
  ok   : INSERT INTO r2_jtx VALUES (2)
  error: INSERT INTO r2_jtx VALUES (1)
         23505 ERROR: duplicate key value violates unique constraint "r2_jtx_pkey" /   Detail: Key (id)=(1) already exists.
  rollback(savepoint): ok
  ok   : INSERT INTO r2_jtx VALUES (3)
  commit(): returned normally
  rows : 1 2 3

== 4. as 1, with autosave=always
  ok   : INSERT INTO r2_jtx VALUES (2)
  error: INSERT INTO r2_jtx VALUES (1)
         23505 ERROR: duplicate key value violates unique constraint "r2_jtx_pkey" /   Detail: Key (id)=(1) already exists.
  ok   : INSERT INTO r2_jtx VALUES (3)
  commit(): returned normally
  rows : 1 2 3

# exit code: 0
```

---

## 5.2: DDL that is accepted but has no effect

### Constraints and DDL (`sql/r2_ddl.sql`)

This checks whether a constraint stops a violation, not whether the syntax is accepted.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:35:39 JST (2026-12-03T09:35:39Z) / PostgreSQL 18 2026-12-03 18:35:45 JST (2026-12-03T09:35:45Z) / TiDB 2026-12-03 21:49:19 JST (2026-12-03T12:49:19Z) |
| What was run | [sql/r2_ddl.sql](sql/r2_ddl.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_ddl_20261203-215005.txt`, `results/tidb/r2_ddl_20261203-215157.txt`, `results/tidb/r2_ddl_20261203-215402.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_ddl_20261203-183547.txt](results/pg18/r2_ddl_20261203-183547.txt) |

PostgreSQL 17 ([r2_ddl_20261203-183541.txt](results/pg17/r2_ddl_20261203-183541.txt)):

```text
-- 受け付けるが効かない DDL がないか。各ブロックは、定義が受け付けられるかと、守るはずの行を入れたときの結果を見る
-- 1. 部分 UNIQUE インデックス（論理削除）
DROP TABLE IF EXISTS r2_users;
DROP TABLE
CREATE TABLE r2_users (id INT PRIMARY KEY, email TEXT NOT NULL, deleted_at TIMESTAMP);
CREATE TABLE
CREATE UNIQUE INDEX r2_users_email_live ON r2_users (email) WHERE deleted_at IS NULL;
CREATE INDEX
INSERT INTO r2_users VALUES (1, 'a', '2026-01-01');
INSERT 0 1
INSERT INTO r2_users VALUES (2, 'a', NULL);
INSERT 0 1
INSERT INTO r2_users VALUES (3, 'a', NULL);
ERROR:  23505: duplicate key value violates unique constraint "r2_users_email_live"
DETAIL:  Key (email)=(a) already exists.
SCHEMA NAME:  public
TABLE NAME:  r2_users
CONSTRAINT NAME:  r2_users_email_live
LOCATION:  _bt_check_unique, nbtinsert.c:666
INSERT INTO r2_users VALUES (4, 'a', '2026-02-01');
INSERT 0 1
SELECT id, email, deleted_at FROM r2_users ORDER BY id;
 id | email |     deleted_at      
----+-------+---------------------
  1 | a     | 2026-01-01 00:00:00
  2 | a     | 
  4 | a     | 2026-02-01 00:00:00
(3 rows)

-- 2. 式 UNIQUE インデックス
DROP TABLE IF EXISTS r2_expr;
DROP TABLE
CREATE TABLE r2_expr (id INT PRIMARY KEY, email TEXT NOT NULL);
CREATE TABLE
CREATE UNIQUE INDEX r2_expr_lower ON r2_expr (lower(email));
CREATE INDEX
INSERT INTO r2_expr VALUES (1, 'Foo');
INSERT 0 1
INSERT INTO r2_expr VALUES (2, 'foo');
ERROR:  23505: duplicate key value violates unique constraint "r2_expr_lower"
DETAIL:  Key (lower(email))=(foo) already exists.
SCHEMA NAME:  public
TABLE NAME:  r2_expr
CONSTRAINT NAME:  r2_expr_lower
LOCATION:  _bt_check_unique, nbtinsert.c:666
SELECT id, email FROM r2_expr ORDER BY id;
 id | email 
----+-------
  1 | Foo
(1 row)

-- 3. UNIQUE NULLS NOT DISTINCT
DROP TABLE IF EXISTS r2_nnd;
DROP TABLE
CREATE TABLE r2_nnd (id INT PRIMARY KEY, code TEXT, UNIQUE NULLS NOT DISTINCT (code));
CREATE TABLE
INSERT INTO r2_nnd VALUES (1, NULL);
INSERT 0 1
INSERT INTO r2_nnd VALUES (2, NULL);
ERROR:  23505: duplicate key value violates unique constraint "r2_nnd_code_key"
DETAIL:  Key (code)=(null) already exists.
SCHEMA NAME:  public
TABLE NAME:  r2_nnd
CONSTRAINT NAME:  r2_nnd_code_key
LOCATION:  _bt_check_unique, nbtinsert.c:666
SELECT id, code FROM r2_nnd ORDER BY id;
 id | code 
----+------
  1 | 
(1 row)

-- 4. 通常の UNIQUE と NULL（PostgreSQL は複数の NULL を許す）
DROP TABLE IF EXISTS r2_nulls;
DROP TABLE
CREATE TABLE r2_nulls (id INT PRIMARY KEY, code TEXT UNIQUE);
CREATE TABLE
INSERT INTO r2_nulls VALUES (1, NULL);
INSERT 0 1
INSERT INTO r2_nulls VALUES (2, NULL);
INSERT 0 1
SELECT id, code FROM r2_nulls ORDER BY id;
 id | code 
----+------
  1 | 
  2 | 
(2 rows)

-- 5. DEFERRABLE UNIQUE（並び順の入れ替え）
DROP TABLE IF EXISTS r2_pos_imm;
DROP TABLE
CREATE TABLE r2_pos_imm (id INT PRIMARY KEY, pos INT UNIQUE);
CREATE TABLE
INSERT INTO r2_pos_imm VALUES (1, 1), (2, 2);
INSERT 0 2
UPDATE r2_pos_imm SET pos = 3 - pos;
ERROR:  23505: duplicate key value violates unique constraint "r2_pos_imm_pos_key"
DETAIL:  Key (pos)=(2) already exists.
SCHEMA NAME:  public
TABLE NAME:  r2_pos_imm
CONSTRAINT NAME:  r2_pos_imm_pos_key
LOCATION:  _bt_check_unique, nbtinsert.c:666
SELECT id, pos FROM r2_pos_imm ORDER BY id;
 id | pos 
----+-----
  1 |   1
  2 |   2
(2 rows)

DROP TABLE IF EXISTS r2_pos_def;
DROP TABLE
CREATE TABLE r2_pos_def (id INT PRIMARY KEY, pos INT UNIQUE DEFERRABLE INITIALLY IMMEDIATE);
CREATE TABLE
INSERT INTO r2_pos_def VALUES (1, 1), (2, 2);
INSERT 0 2
UPDATE r2_pos_def SET pos = 3 - pos;
UPDATE 2
SELECT id, pos FROM r2_pos_def ORDER BY id;
 id | pos 
----+-----
  1 |   2
  2 |   1
(2 rows)

DROP TABLE IF EXISTS r2_pos_dd;
DROP TABLE
CREATE TABLE r2_pos_dd (id INT PRIMARY KEY, pos INT UNIQUE DEFERRABLE INITIALLY DEFERRED);
CREATE TABLE
INSERT INTO r2_pos_dd VALUES (1, 1), (2, 2);
INSERT 0 2
BEGIN;
BEGIN
UPDATE r2_pos_dd SET pos = 2 WHERE id = 1;
UPDATE 1
UPDATE r2_pos_dd SET pos = 1 WHERE id = 2;
UPDATE 1
COMMIT;
COMMIT
SELECT id, pos FROM r2_pos_dd ORDER BY id;
 id | pos 
----+-----
  1 |   2
  2 |   1
(2 rows)

BEGIN;
BEGIN
UPDATE r2_pos_dd SET pos = 1 WHERE id = 1;
UPDATE 1
COMMIT;
ERROR:  23505: duplicate key value violates unique constraint "r2_pos_dd_pos_key"
DETAIL:  Key (pos)=(1) already exists.
SCHEMA NAME:  public
TABLE NAME:  r2_pos_dd
CONSTRAINT NAME:  r2_pos_dd_pos_key
LOCATION:  _bt_check_unique, nbtinsert.c:666
SELECT id, pos FROM r2_pos_dd ORDER BY id;
 id | pos 
----+-----
  1 |   2
  2 |   1
(2 rows)

-- 6. 遅延外部キー（公式に「即時に検査する」と記載あり）
DROP TABLE IF EXISTS r2_fk_child;
DROP TABLE
DROP TABLE IF EXISTS r2_fk_parent;
DROP TABLE
CREATE TABLE r2_fk_parent (id INT PRIMARY KEY);
CREATE TABLE
CREATE TABLE r2_fk_child (id INT PRIMARY KEY, parent_id INT REFERENCES r2_fk_parent (id) DEFERRABLE INITIALLY DEFERRED);
CREATE TABLE
BEGIN;
BEGIN
INSERT INTO r2_fk_child VALUES (1, 1);
INSERT 0 1
INSERT INTO r2_fk_parent VALUES (1);
INSERT 0 1
COMMIT;
COMMIT
SELECT id, parent_id FROM r2_fk_child ORDER BY id;
 id | parent_id 
----+-----------
  1 |         1
(1 row)

BEGIN;
BEGIN
INSERT INTO r2_fk_child VALUES (2, 99);
INSERT 0 1
COMMIT;
ERROR:  23503: insert or update on table "r2_fk_child" violates foreign key constraint "r2_fk_child_parent_id_fkey"
DETAIL:  Key (parent_id)=(99) is not present in table "r2_fk_parent".
SCHEMA NAME:  public
TABLE NAME:  r2_fk_child
CONSTRAINT NAME:  r2_fk_child_parent_id_fkey
LOCATION:  ri_ReportViolation, ri_triggers.c:2654
SELECT id, parent_id FROM r2_fk_child ORDER BY id;
 id | parent_id 
----+-----------
  1 |         1
(1 row)

-- 7. 排他制約（EXCLUDE）
DROP TABLE IF EXISTS r2_booking;
DROP TABLE
CREATE TABLE r2_booking (id INT PRIMARY KEY, during TSRANGE, EXCLUDE USING gist (during WITH &&));
CREATE TABLE
INSERT INTO r2_booking VALUES (1, '[2026-12-01 10:00, 2026-12-01 11:00)');
INSERT 0 1
INSERT INTO r2_booking VALUES (2, '[2026-12-01 10:30, 2026-12-01 11:30)');
ERROR:  23P01: conflicting key value violates exclusion constraint "r2_booking_during_excl"
DETAIL:  Key (during)=(["2026-12-01 10:30:00","2026-12-01 11:30:00")) conflicts with existing key (during)=(["2026-12-01 10:00:00","2026-12-01 11:00:00")).
SCHEMA NAME:  public
TABLE NAME:  r2_booking
CONSTRAINT NAME:  r2_booking_during_excl
LOCATION:  check_exclusion_or_unique_constraint, execIndexing.c:905
SELECT id, during FROM r2_booking ORDER BY id;
 id |                    during                     
----+-----------------------------------------------
  1 | ["2026-12-01 10:00:00","2026-12-01 11:00:00")
(1 row)

-- 8. WITH CHECK OPTION のビュー
DROP VIEW IF EXISTS r2_active;
DROP VIEW
DROP TABLE IF EXISTS r2_items2;
DROP TABLE
CREATE TABLE r2_items2 (id INT PRIMARY KEY, status TEXT NOT NULL);
CREATE TABLE
CREATE VIEW r2_active AS SELECT id, status FROM r2_items2 WHERE status = 'active' WITH CHECK OPTION;
CREATE VIEW
INSERT INTO r2_active VALUES (1, 'active');
INSERT 0 1
INSERT INTO r2_active VALUES (2, 'inactive');
ERROR:  44000: new row violates check option for view "r2_active"
DETAIL:  Failing row contains (2, inactive).
LOCATION:  ExecWithCheckOptions, execMain.c:2200
UPDATE r2_active SET status = 'inactive' WHERE id = 1;
ERROR:  44000: new row violates check option for view "r2_active"
DETAIL:  Failing row contains (1, inactive).
LOCATION:  ExecWithCheckOptions, execMain.c:2200
SELECT id, status FROM r2_items2 ORDER BY id;
 id | status 
----+--------
  1 | active
(1 row)

-- 9. IDENTITY
DROP TABLE IF EXISTS r2_ident;
DROP TABLE
CREATE TABLE r2_ident (id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, v TEXT);
CREATE TABLE
INSERT INTO r2_ident (v) VALUES ('a');
INSERT 0 1
INSERT INTO r2_ident (id, v) VALUES (100, 'explicit');
ERROR:  428C9: cannot insert a non-DEFAULT value into column "id"
DETAIL:  Column "id" is an identity column defined as GENERATED ALWAYS.
HINT:  Use OVERRIDING SYSTEM VALUE to override.
LOCATION:  rewriteTargetListIU, rewriteHandler.c:935
INSERT INTO r2_ident (id, v) OVERRIDING SYSTEM VALUE VALUES (2, 'override');
INSERT 0 1
INSERT INTO r2_ident (v) VALUES ('b');
ERROR:  23505: duplicate key value violates unique constraint "r2_ident_pkey"
DETAIL:  Key (id)=(2) already exists.
SCHEMA NAME:  public
TABLE NAME:  r2_ident
CONSTRAINT NAME:  r2_ident_pkey
LOCATION:  _bt_check_unique, nbtinsert.c:666
SELECT id, v FROM r2_ident ORDER BY id;
 id |    v     
----+----------
  1 | a
  2 | override
(2 rows)

DROP TABLE IF EXISTS r2_ident2;
DROP TABLE
CREATE TABLE r2_ident2 (id INT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, v TEXT);
CREATE TABLE
INSERT INTO r2_ident2 (id, v) VALUES (1, 'explicit');
INSERT 0 1
INSERT INTO r2_ident2 (v) VALUES ('next');
ERROR:  23505: duplicate key value violates unique constraint "r2_ident2_pkey"
DETAIL:  Key (id)=(1) already exists.
SCHEMA NAME:  public
TABLE NAME:  r2_ident2
CONSTRAINT NAME:  r2_ident2_pkey
LOCATION:  _bt_check_unique, nbtinsert.c:666
SELECT id, v FROM r2_ident2 ORDER BY id;
 id |    v     
----+----------
  1 | explicit
(1 row)

-- 10. 生成列
DROP TABLE IF EXISTS r2_gen;
DROP TABLE
CREATE TABLE r2_gen (id INT PRIMARY KEY, price INT NOT NULL, tax INT GENERATED ALWAYS AS (price / 10) STORED);
CREATE TABLE
INSERT INTO r2_gen (id, price) VALUES (1, 1000);
INSERT 0 1
INSERT INTO r2_gen (id, price, tax) VALUES (2, 1000, 5);
ERROR:  428C9: cannot insert a non-DEFAULT value into column "tax"
DETAIL:  Column "tax" is a generated column.
LOCATION:  rewriteTargetListIU, rewriteHandler.c:974
UPDATE r2_gen SET price = 2000 WHERE id = 1;
UPDATE 1
SELECT id, price, tax FROM r2_gen ORDER BY id;
 id | price | tax 
----+-------+-----
  1 |  2000 | 200
(1 row)

-- 11. ドメインの CHECK
DROP TABLE IF EXISTS r2_dom_t;
DROP TABLE
DROP DOMAIN IF EXISTS r2_positive;
DROP DOMAIN
CREATE DOMAIN r2_positive AS INT CHECK (VALUE > 0);
CREATE DOMAIN
CREATE TABLE r2_dom_t (id INT PRIMARY KEY, n r2_positive);
CREATE TABLE
INSERT INTO r2_dom_t VALUES (1, 5);
INSERT 0 1
INSERT INTO r2_dom_t VALUES (2, -1);
ERROR:  23514: value for domain r2_positive violates check constraint "r2_positive_check"
SCHEMA NAME:  public
DATATYPE NAME:  r2_positive
CONSTRAINT NAME:  r2_positive_check
LOCATION:  ExecEvalConstraintCheck, execExprInterp.c:3941
SELECT id, n FROM r2_dom_t ORDER BY id;
 id | n 
----+---
  1 | 5
(1 row)

-- 12. 行トリガーと文トリガー（監査ログ）
DROP TABLE IF EXISTS r2_audit;
DROP TABLE
DROP TABLE IF EXISTS r2_trg;
DROP TABLE
CREATE TABLE r2_trg (id INT PRIMARY KEY, v INT);
CREATE TABLE
CREATE TABLE r2_audit (kind TEXT, n INT);
CREATE TABLE
CREATE OR REPLACE FUNCTION r2_row_audit() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO r2_audit VALUES ('row', NEW.id);
  RETURN NEW;
END $$;
CREATE FUNCTION
CREATE OR REPLACE FUNCTION r2_stmt_audit() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO r2_audit VALUES ('statement', 0);
  RETURN NULL;
END $$;
CREATE FUNCTION
CREATE TRIGGER r2_trg_row AFTER INSERT ON r2_trg FOR EACH ROW EXECUTE FUNCTION r2_row_audit();
CREATE TRIGGER
CREATE TRIGGER r2_trg_stmt AFTER INSERT ON r2_trg FOR EACH STATEMENT EXECUTE FUNCTION r2_stmt_audit();
CREATE TRIGGER
INSERT INTO r2_trg VALUES (1, 0), (2, 0), (3, 0);
INSERT 0 3
SELECT kind, n FROM r2_audit ORDER BY kind, n;
   kind    | n 
-----------+---
 row       | 1
 row       | 2
 row       | 3
 statement | 0
(4 rows)

-- 13. 列の DEFAULT に関数（作成時刻）
DROP TABLE IF EXISTS r2_def;
DROP TABLE
CREATE TABLE r2_def (id INT PRIMARY KEY, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), uid UUID DEFAULT gen_random_uuid());
CREATE TABLE
INSERT INTO r2_def (id) VALUES (1);
INSERT 0 1
SELECT id, created_at IS NOT NULL AS has_ts, uid IS NOT NULL AS has_uid FROM r2_def;
 id | has_ts | has_uid 
----+--------+---------
  1 | t      | t
(1 row)


# psql exit code: 0
```

TiDB ([r2_ddl_20261203-215005.txt](results/tidb/r2_ddl_20261203-215005.txt)):

```text
-- 受け付けるが効かない DDL がないか。各ブロックは、定義が受け付けられるかと、守るはずの行を入れたときの結果を見る
-- 1. 部分 UNIQUE インデックス（論理削除）
DROP TABLE IF EXISTS r2_users;
NOTICE:  00000: table "r2_users" does not exist, skipping
DROP TABLE
CREATE TABLE r2_users (id INT PRIMARY KEY, email TEXT NOT NULL, deleted_at TIMESTAMP);
CREATE TABLE
CREATE UNIQUE INDEX r2_users_email_live ON r2_users (email) WHERE deleted_at IS NULL;
CREATE INDEX
INSERT INTO r2_users VALUES (1, 'a', '2026-01-01');
INSERT 0 1
INSERT INTO r2_users VALUES (2, 'a', NULL);
INSERT 0 1
INSERT INTO r2_users VALUES (3, 'a', NULL);
ERROR:  23505: duplicate key value violates unique constraint "r2_users_email_live"
DETAIL:  Key (email)=(a) already exists.
INSERT INTO r2_users VALUES (4, 'a', '2026-02-01');
INSERT 0 1
SELECT id, email, deleted_at FROM r2_users ORDER BY id;
 id | email |     deleted_at      
----+-------+---------------------
  1 | a     | 2026-01-01 00:00:00
  2 | a     | 
  4 | a     | 2026-02-01 00:00:00
(3 rows)

-- 2. 式 UNIQUE インデックス
DROP TABLE IF EXISTS r2_expr;
NOTICE:  00000: table "r2_expr" does not exist, skipping
DROP TABLE
CREATE TABLE r2_expr (id INT PRIMARY KEY, email TEXT NOT NULL);
CREATE TABLE
CREATE UNIQUE INDEX r2_expr_lower ON r2_expr (lower(email));
CREATE INDEX
INSERT INTO r2_expr VALUES (1, 'Foo');
INSERT 0 1
INSERT INTO r2_expr VALUES (2, 'foo');
ERROR:  23505: duplicate key value violates unique constraint "r2_expr_lower"
DETAIL:  Key ()=(foo) already exists.
SELECT id, email FROM r2_expr ORDER BY id;
 id | email 
----+-------
  1 | Foo
(1 row)

-- 3. UNIQUE NULLS NOT DISTINCT
DROP TABLE IF EXISTS r2_nnd;
NOTICE:  00000: table "r2_nnd" does not exist, skipping
DROP TABLE
CREATE TABLE r2_nnd (id INT PRIMARY KEY, code TEXT, UNIQUE NULLS NOT DISTINCT (code));
CREATE TABLE
INSERT INTO r2_nnd VALUES (1, NULL);
INSERT 0 1
INSERT INTO r2_nnd VALUES (2, NULL);
ERROR:  23505: duplicate key value violates unique constraint "r2_nnd_code_key"
DETAIL:  Key (code)=(NULL) already exists.
SELECT id, code FROM r2_nnd ORDER BY id;
 id | code 
----+------
  1 | 
(1 row)

-- 4. 通常の UNIQUE と NULL（PostgreSQL は複数の NULL を許す）
DROP TABLE IF EXISTS r2_nulls;
NOTICE:  00000: table "r2_nulls" does not exist, skipping
DROP TABLE
CREATE TABLE r2_nulls (id INT PRIMARY KEY, code TEXT UNIQUE);
CREATE TABLE
INSERT INTO r2_nulls VALUES (1, NULL);
INSERT 0 1
INSERT INTO r2_nulls VALUES (2, NULL);
INSERT 0 1
SELECT id, code FROM r2_nulls ORDER BY id;
 id | code 
----+------
  1 | 
  2 | 
(2 rows)

-- 5. DEFERRABLE UNIQUE（並び順の入れ替え）
DROP TABLE IF EXISTS r2_pos_imm;
NOTICE:  00000: table "r2_pos_imm" does not exist, skipping
DROP TABLE
CREATE TABLE r2_pos_imm (id INT PRIMARY KEY, pos INT UNIQUE);
CREATE TABLE
INSERT INTO r2_pos_imm VALUES (1, 1), (2, 2);
INSERT 0 2
UPDATE r2_pos_imm SET pos = 3 - pos;
ERROR:  23505: duplicate key value violates unique constraint "r2_pos_imm_pos_key"
DETAIL:  Key (pos)=(2) already exists.
SELECT id, pos FROM r2_pos_imm ORDER BY id;
 id | pos 
----+-----
  1 |   1
  2 |   2
(2 rows)

DROP TABLE IF EXISTS r2_pos_def;
NOTICE:  00000: table "r2_pos_def" does not exist, skipping
DROP TABLE
CREATE TABLE r2_pos_def (id INT PRIMARY KEY, pos INT UNIQUE DEFERRABLE INITIALLY IMMEDIATE);
CREATE TABLE
INSERT INTO r2_pos_def VALUES (1, 1), (2, 2);
INSERT 0 2
UPDATE r2_pos_def SET pos = 3 - pos;
ERROR:  23505: duplicate key value violates unique constraint "r2_pos_def_pos_key"
DETAIL:  Key (pos)=(2) already exists.
SELECT id, pos FROM r2_pos_def ORDER BY id;
 id | pos 
----+-----
  1 |   1
  2 |   2
(2 rows)

DROP TABLE IF EXISTS r2_pos_dd;
NOTICE:  00000: table "r2_pos_dd" does not exist, skipping
DROP TABLE
CREATE TABLE r2_pos_dd (id INT PRIMARY KEY, pos INT UNIQUE DEFERRABLE INITIALLY DEFERRED);
CREATE TABLE
INSERT INTO r2_pos_dd VALUES (1, 1), (2, 2);
INSERT 0 2
BEGIN;
BEGIN
UPDATE r2_pos_dd SET pos = 2 WHERE id = 1;
ERROR:  23505: duplicate key value violates unique constraint "r2_pos_dd_pos_key"
DETAIL:  Key (pos)=(2) already exists.
UPDATE r2_pos_dd SET pos = 1 WHERE id = 2;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
COMMIT;
ROLLBACK
SELECT id, pos FROM r2_pos_dd ORDER BY id;
 id | pos 
----+-----
  1 |   1
  2 |   2
(2 rows)

BEGIN;
BEGIN
UPDATE r2_pos_dd SET pos = 1 WHERE id = 1;
UPDATE 1
COMMIT;
COMMIT
SELECT id, pos FROM r2_pos_dd ORDER BY id;
 id | pos 
----+-----
  1 |   1
  2 |   2
(2 rows)

-- 6. 遅延外部キー（公式に「即時に検査する」と記載あり）
DROP TABLE IF EXISTS r2_fk_child;
NOTICE:  00000: table "r2_fk_child" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r2_fk_parent;
NOTICE:  00000: table "r2_fk_parent" does not exist, skipping
DROP TABLE
CREATE TABLE r2_fk_parent (id INT PRIMARY KEY);
CREATE TABLE
CREATE TABLE r2_fk_child (id INT PRIMARY KEY, parent_id INT REFERENCES r2_fk_parent (id) DEFERRABLE INITIALLY DEFERRED);
CREATE TABLE
BEGIN;
BEGIN
INSERT INTO r2_fk_child VALUES (1, 1);
INSERT 0 1
INSERT INTO r2_fk_parent VALUES (1);
INSERT 0 1
COMMIT;
COMMIT
SELECT id, parent_id FROM r2_fk_child ORDER BY id;
 id | parent_id 
----+-----------
  1 |         1
(1 row)

BEGIN;
BEGIN
INSERT INTO r2_fk_child VALUES (2, 99);
INSERT 0 1
COMMIT;
ERROR:  23503: insert or update on table "r2_fk_child" violates foreign key constraint "r2_fk_child_parent_id_fkey"
DETAIL:  Key (parent_id)=(99) is not present in table "r2_fk_parent".
SELECT id, parent_id FROM r2_fk_child ORDER BY id;
 id | parent_id 
----+-----------
  1 |         1
(1 row)

-- 7. 排他制約（EXCLUDE）
DROP TABLE IF EXISTS r2_booking;
NOTICE:  00000: table "r2_booking" does not exist, skipping
DROP TABLE
CREATE TABLE r2_booking (id INT PRIMARY KEY, during TSRANGE, EXCLUDE USING gist (during WITH &&));
ERROR:  42601: syntax error at or near "USING"
LINE 1: ...king (id INT PRIMARY KEY, during TSRANGE, EXCLUDE USING gist...
                                                             ^
INSERT INTO r2_booking VALUES (1, '[2026-12-01 10:00, 2026-12-01 11:00)');
ERROR:  42P01: relation "r2_booking" does not exist
INSERT INTO r2_booking VALUES (2, '[2026-12-01 10:30, 2026-12-01 11:30)');
ERROR:  42P01: relation "r2_booking" does not exist
SELECT id, during FROM r2_booking ORDER BY id;
ERROR:  42P01: relation "r2_booking" does not exist
-- 8. WITH CHECK OPTION のビュー
DROP VIEW IF EXISTS r2_active;
DROP VIEW
DROP TABLE IF EXISTS r2_items2;
NOTICE:  00000: table "r2_items2" does not exist, skipping
DROP TABLE
CREATE TABLE r2_items2 (id INT PRIMARY KEY, status TEXT NOT NULL);
CREATE TABLE
CREATE VIEW r2_active AS SELECT id, status FROM r2_items2 WHERE status = 'active' WITH CHECK OPTION;
CREATE VIEW
INSERT INTO r2_active VALUES (1, 'active');
INSERT 0 1
INSERT INTO r2_active VALUES (2, 'inactive');
ERROR:  44000: new row violates check option for view "r2_active"
UPDATE r2_active SET status = 'inactive' WHERE id = 1;
ERROR:  44000: new row violates check option for view "r2_active"
SELECT id, status FROM r2_items2 ORDER BY id;
 id | status 
----+--------
  1 | active
(1 row)

-- 9. IDENTITY
DROP TABLE IF EXISTS r2_ident;
NOTICE:  00000: table "r2_ident" does not exist, skipping
DROP TABLE
CREATE TABLE r2_ident (id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, v TEXT);
CREATE TABLE
INSERT INTO r2_ident (v) VALUES ('a');
INSERT 0 1
INSERT INTO r2_ident (id, v) VALUES (100, 'explicit');
ERROR:  428C9: cannot insert a non-DEFAULT value into column "id"
DETAIL:  Column "id" is an identity column defined as GENERATED ALWAYS.
HINT:  Use OVERRIDING SYSTEM VALUE to override.
INSERT INTO r2_ident (id, v) OVERRIDING SYSTEM VALUE VALUES (2, 'override');
ERROR:  42601: syntax error at or near "OVERRIDING"
LINE 1: INSERT INTO r2_ident (id, v) OVERRIDING SYSTEM VALUE VALUES ...
                                     ^
INSERT INTO r2_ident (v) VALUES ('b');
INSERT 0 1
SELECT id, v FROM r2_ident ORDER BY id;
 id | v 
----+---
  1 | a
  2 | b
(2 rows)

DROP TABLE IF EXISTS r2_ident2;
NOTICE:  00000: table "r2_ident2" does not exist, skipping
DROP TABLE
CREATE TABLE r2_ident2 (id INT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, v TEXT);
CREATE TABLE
INSERT INTO r2_ident2 (id, v) VALUES (1, 'explicit');
INSERT 0 1
INSERT INTO r2_ident2 (v) VALUES ('next');
ERROR:  23505: duplicate key value violates unique constraint "r2_ident2_pkey"
DETAIL:  Key (id)=(1) already exists.
SELECT id, v FROM r2_ident2 ORDER BY id;
 id |    v     
----+----------
  1 | explicit
(1 row)

-- 10. 生成列
DROP TABLE IF EXISTS r2_gen;
NOTICE:  00000: table "r2_gen" does not exist, skipping
DROP TABLE
CREATE TABLE r2_gen (id INT PRIMARY KEY, price INT NOT NULL, tax INT GENERATED ALWAYS AS (price / 10) STORED);
CREATE TABLE
INSERT INTO r2_gen (id, price) VALUES (1, 1000);
INSERT 0 1
INSERT INTO r2_gen (id, price, tax) VALUES (2, 1000, 5);
ERROR:  428C9: cannot insert a non-DEFAULT value into column "tax"
DETAIL:  Column "tax" is a generated column.
UPDATE r2_gen SET price = 2000 WHERE id = 1;
UPDATE 1
SELECT id, price, tax FROM r2_gen ORDER BY id;
 id | price | tax 
----+-------+-----
  1 |  2000 | 200
(1 row)

-- 11. ドメインの CHECK
DROP TABLE IF EXISTS r2_dom_t;
NOTICE:  00000: table "r2_dom_t" does not exist, skipping
DROP TABLE
DROP DOMAIN IF EXISTS r2_positive;
DROP TYPE
CREATE DOMAIN r2_positive AS INT CHECK (VALUE > 0);
CREATE DOMAIN
CREATE TABLE r2_dom_t (id INT PRIMARY KEY, n r2_positive);
CREATE TABLE
INSERT INTO r2_dom_t VALUES (1, 5);
INSERT 0 1
INSERT INTO r2_dom_t VALUES (2, -1);
ERROR:  23514: value for domain r2_positive violates check constraint "r2_positive_check"
SCHEMA NAME:  public
DATATYPE NAME:  r2_positive
CONSTRAINT NAME:  r2_positive_check
SELECT id, n FROM r2_dom_t ORDER BY id;
 id | n 
----+---
  1 | 5
(1 row)

-- 12. 行トリガーと文トリガー（監査ログ）
DROP TABLE IF EXISTS r2_audit;
NOTICE:  00000: table "r2_audit" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r2_trg;
NOTICE:  00000: table "r2_trg" does not exist, skipping
DROP TABLE
CREATE TABLE r2_trg (id INT PRIMARY KEY, v INT);
CREATE TABLE
CREATE TABLE r2_audit (kind TEXT, n INT);
CREATE TABLE
CREATE OR REPLACE FUNCTION r2_row_audit() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO r2_audit VALUES ('row', NEW.id);
  RETURN NEW;
END $$;
CREATE FUNCTION
CREATE OR REPLACE FUNCTION r2_stmt_audit() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO r2_audit VALUES ('statement', 0);
  RETURN NULL;
END $$;
CREATE FUNCTION
CREATE TRIGGER r2_trg_row AFTER INSERT ON r2_trg FOR EACH ROW EXECUTE FUNCTION r2_row_audit();
CREATE TRIGGER
CREATE TRIGGER r2_trg_stmt AFTER INSERT ON r2_trg FOR EACH STATEMENT EXECUTE FUNCTION r2_stmt_audit();
CREATE TRIGGER
INSERT INTO r2_trg VALUES (1, 0), (2, 0), (3, 0);
INSERT 0 3
SELECT kind, n FROM r2_audit ORDER BY kind, n;
   kind    | n 
-----------+---
 row       | 1
 row       | 2
 row       | 3
 statement | 0
(4 rows)

-- 13. 列の DEFAULT に関数（作成時刻）
DROP TABLE IF EXISTS r2_def;
NOTICE:  00000: table "r2_def" does not exist, skipping
DROP TABLE
CREATE TABLE r2_def (id INT PRIMARY KEY, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), uid UUID DEFAULT gen_random_uuid());
CREATE TABLE
INSERT INTO r2_def (id) VALUES (1);
INSERT 0 1
SELECT id, created_at IS NOT NULL AS has_ts, uid IS NOT NULL AS has_uid FROM r2_def;
 id | has_ts | has_uid 
----+--------+---------
  1 | t      | t
(1 row)


# psql exit code: 0
```

### Deferred foreign keys (`sql/r2_probe_fk.sql`)

When a `DEFERRABLE INITIALLY DEFERRED` foreign key is checked. The official compatibility page says it is accepted but checked immediately.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 21:56:18 JST (2026-12-03T12:56:18Z) / PostgreSQL 18 2026-12-03 21:56:21 JST (2026-12-03T12:56:21Z) / TiDB 2026-12-03 21:56:23 JST (2026-12-03T12:56:23Z) |
| What was run | [sql/r2_probe_fk.sql](sql/r2_probe_fk.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_probe_fk_20261203-215649.txt`, `results/tidb/r2_probe_fk_20261203-215712.txt`, `results/tidb/r2_probe_fk_20261203-215735.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_probe_fk_20261203-215623.txt](results/pg18/r2_probe_fk_20261203-215623.txt) |

PostgreSQL 17 ([r2_probe_fk_20261203-215620.txt](results/pg17/r2_probe_fk_20261203-215620.txt)):

```text
-- 外部キーをいつ検査するか。r2_ddl.sql の 6 で、遅延指定の FK が COMMIT で検査された。遅延指定の無い FK でも同じかを切り分ける
-- 子テーブルを先に消す（親を先に消すと、参照の残った FK でカタログの問い合わせが壊れると公式にある）
DROP TABLE IF EXISTS r2_pf_child_plain;
NOTICE:  00000: table "r2_pf_child_plain" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r2_pf_child_imm;
NOTICE:  00000: table "r2_pf_child_imm" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r2_pf_child_def;
NOTICE:  00000: table "r2_pf_child_def" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r2_pf_parent;
NOTICE:  00000: table "r2_pf_parent" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_pf_parent (id INT PRIMARY KEY);
CREATE TABLE
CREATE TABLE r2_pf_child_plain (id INT PRIMARY KEY, parent_id INT REFERENCES r2_pf_parent (id));
CREATE TABLE
CREATE TABLE r2_pf_child_imm (id INT PRIMARY KEY, parent_id INT REFERENCES r2_pf_parent (id) DEFERRABLE INITIALLY IMMEDIATE);
CREATE TABLE
CREATE TABLE r2_pf_child_def (id INT PRIMARY KEY, parent_id INT REFERENCES r2_pf_parent (id) DEFERRABLE INITIALLY DEFERRED);
CREATE TABLE
INSERT INTO r2_pf_parent VALUES (1);
INSERT 0 1
-- 1. 遅延指定の無い FK: 親の無い子をトランザクションの中で入れる
BEGIN;
BEGIN
INSERT INTO r2_pf_child_plain VALUES (1, 99);
ERROR:  23503: insert or update on table "r2_pf_child_plain" violates foreign key constraint "r2_pf_child_plain_parent_id_fkey"
DETAIL:  Key (parent_id)=(99) is not present in table "r2_pf_parent".
SCHEMA NAME:  public
TABLE NAME:  r2_pf_child_plain
CONSTRAINT NAME:  r2_pf_child_plain_parent_id_fkey
LOCATION:  ri_ReportViolation, ri_triggers.c:2654
SELECT id, parent_id FROM r2_pf_child_plain ORDER BY id;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
LOCATION:  exec_simple_query, postgres.c:1141
COMMIT;
ROLLBACK
SELECT id, parent_id FROM r2_pf_child_plain ORDER BY id;
 id | parent_id 
----+-----------
(0 rows)

-- 2. 遅延指定の無い FK: 子のある親をトランザクションの中で消す
INSERT INTO r2_pf_child_plain VALUES (2, 1);
INSERT 0 1
BEGIN;
BEGIN
DELETE FROM r2_pf_parent WHERE id = 1;
ERROR:  23503: update or delete on table "r2_pf_parent" violates foreign key constraint "r2_pf_child_plain_parent_id_fkey" on table "r2_pf_child_plain"
DETAIL:  Key (id)=(1) is still referenced from table "r2_pf_child_plain".
SCHEMA NAME:  public
TABLE NAME:  r2_pf_child_plain
CONSTRAINT NAME:  r2_pf_child_plain_parent_id_fkey
LOCATION:  ri_ReportViolation, ri_triggers.c:2667
SELECT id FROM r2_pf_parent ORDER BY id;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
LOCATION:  exec_simple_query, postgres.c:1141
COMMIT;
ROLLBACK
SELECT id FROM r2_pf_parent ORDER BY id;
 id 
----
  1
(1 row)

DELETE FROM r2_pf_child_plain;
DELETE 1
-- 3. DEFERRABLE INITIALLY IMMEDIATE の FK: 親の無い子を入れる
BEGIN;
BEGIN
INSERT INTO r2_pf_child_imm VALUES (1, 99);
ERROR:  23503: insert or update on table "r2_pf_child_imm" violates foreign key constraint "r2_pf_child_imm_parent_id_fkey"
DETAIL:  Key (parent_id)=(99) is not present in table "r2_pf_parent".
SCHEMA NAME:  public
TABLE NAME:  r2_pf_child_imm
CONSTRAINT NAME:  r2_pf_child_imm_parent_id_fkey
LOCATION:  ri_ReportViolation, ri_triggers.c:2654
SELECT id, parent_id FROM r2_pf_child_imm ORDER BY id;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
LOCATION:  exec_simple_query, postgres.c:1141
COMMIT;
ROLLBACK
SELECT id, parent_id FROM r2_pf_child_imm ORDER BY id;
 id | parent_id 
----+-----------
(0 rows)

-- 4. DEFERRABLE INITIALLY IMMEDIATE の FK を SET CONSTRAINTS ALL DEFERRED で遅らせる
BEGIN;
BEGIN
SET CONSTRAINTS ALL DEFERRED;
SET CONSTRAINTS
INSERT INTO r2_pf_child_imm VALUES (2, 2);
INSERT 0 1
INSERT INTO r2_pf_parent VALUES (2);
INSERT 0 1
COMMIT;
COMMIT
SELECT id, parent_id FROM r2_pf_child_imm ORDER BY id;
 id | parent_id 
----+-----------
  2 |         2
(1 row)

-- 5. DEFERRABLE INITIALLY DEFERRED の FK を SET CONSTRAINTS ALL IMMEDIATE で即時に戻す
BEGIN;
BEGIN
SET CONSTRAINTS ALL IMMEDIATE;
SET CONSTRAINTS
INSERT INTO r2_pf_child_def VALUES (1, 99);
ERROR:  23503: insert or update on table "r2_pf_child_def" violates foreign key constraint "r2_pf_child_def_parent_id_fkey"
DETAIL:  Key (parent_id)=(99) is not present in table "r2_pf_parent".
SCHEMA NAME:  public
TABLE NAME:  r2_pf_child_def
CONSTRAINT NAME:  r2_pf_child_def_parent_id_fkey
LOCATION:  ri_ReportViolation, ri_triggers.c:2654
SELECT id, parent_id FROM r2_pf_child_def ORDER BY id;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
LOCATION:  exec_simple_query, postgres.c:1141
COMMIT;
ROLLBACK
SELECT id, parent_id FROM r2_pf_child_def ORDER BY id;
 id | parent_id 
----+-----------
(0 rows)

-- 6. DEFERRABLE INITIALLY DEFERRED の FK: COMMIT 前に親を消し、同じトランザクションで入れ直す
INSERT INTO r2_pf_parent VALUES (3);
INSERT 0 1
INSERT INTO r2_pf_child_def VALUES (3, 3);
INSERT 0 1
BEGIN;
BEGIN
DELETE FROM r2_pf_parent WHERE id = 3;
DELETE 1
INSERT INTO r2_pf_parent VALUES (3);
INSERT 0 1
COMMIT;
COMMIT
SELECT id, parent_id FROM r2_pf_child_def ORDER BY id;
 id | parent_id 
----+-----------
  3 |         3
(1 row)

-- 7. 自動コミットの単文（比較用）
INSERT INTO r2_pf_child_plain VALUES (9, 99);
ERROR:  23503: insert or update on table "r2_pf_child_plain" violates foreign key constraint "r2_pf_child_plain_parent_id_fkey"
DETAIL:  Key (parent_id)=(99) is not present in table "r2_pf_parent".
SCHEMA NAME:  public
TABLE NAME:  r2_pf_child_plain
CONSTRAINT NAME:  r2_pf_child_plain_parent_id_fkey
LOCATION:  ri_ReportViolation, ri_triggers.c:2654

# psql exit code: 0
```

TiDB ([r2_probe_fk_20261203-215649.txt](results/tidb/r2_probe_fk_20261203-215649.txt)):

```text
-- 外部キーをいつ検査するか。r2_ddl.sql の 6 で、遅延指定の FK が COMMIT で検査された。遅延指定の無い FK でも同じかを切り分ける
-- 子テーブルを先に消す（親を先に消すと、参照の残った FK でカタログの問い合わせが壊れると公式にある）
DROP TABLE IF EXISTS r2_pf_child_plain;
NOTICE:  00000: table "r2_pf_child_plain" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r2_pf_child_imm;
NOTICE:  00000: table "r2_pf_child_imm" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r2_pf_child_def;
NOTICE:  00000: table "r2_pf_child_def" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r2_pf_parent;
NOTICE:  00000: table "r2_pf_parent" does not exist, skipping
DROP TABLE
CREATE TABLE r2_pf_parent (id INT PRIMARY KEY);
CREATE TABLE
CREATE TABLE r2_pf_child_plain (id INT PRIMARY KEY, parent_id INT REFERENCES r2_pf_parent (id));
CREATE TABLE
CREATE TABLE r2_pf_child_imm (id INT PRIMARY KEY, parent_id INT REFERENCES r2_pf_parent (id) DEFERRABLE INITIALLY IMMEDIATE);
CREATE TABLE
CREATE TABLE r2_pf_child_def (id INT PRIMARY KEY, parent_id INT REFERENCES r2_pf_parent (id) DEFERRABLE INITIALLY DEFERRED);
CREATE TABLE
INSERT INTO r2_pf_parent VALUES (1);
INSERT 0 1
-- 1. 遅延指定の無い FK: 親の無い子をトランザクションの中で入れる
BEGIN;
BEGIN
INSERT INTO r2_pf_child_plain VALUES (1, 99);
ERROR:  23503: insert or update on table "r2_pf_child_plain" violates foreign key constraint "r2_pf_child_plain_parent_id_fkey"
DETAIL:  Key (parent_id)=(99) is not present in table "r2_pf_parent".
SELECT id, parent_id FROM r2_pf_child_plain ORDER BY id;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
COMMIT;
ROLLBACK
SELECT id, parent_id FROM r2_pf_child_plain ORDER BY id;
 id | parent_id 
----+-----------
(0 rows)

-- 2. 遅延指定の無い FK: 子のある親をトランザクションの中で消す
INSERT INTO r2_pf_child_plain VALUES (2, 1);
INSERT 0 1
BEGIN;
BEGIN
DELETE FROM r2_pf_parent WHERE id = 1;
ERROR:  23503: update or delete on table "r2_pf_parent" violates foreign key constraint "r2_pf_child_plain_parent_id_fkey" on table "r2_pf_child_plain"
DETAIL:  Key (id)=(1) is still referenced from table "r2_pf_child_plain".
SELECT id FROM r2_pf_parent ORDER BY id;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
COMMIT;
ROLLBACK
SELECT id FROM r2_pf_parent ORDER BY id;
 id 
----
  1
(1 row)

DELETE FROM r2_pf_child_plain;
DELETE 1
-- 3. DEFERRABLE INITIALLY IMMEDIATE の FK: 親の無い子を入れる
BEGIN;
BEGIN
INSERT INTO r2_pf_child_imm VALUES (1, 99);
ERROR:  23503: insert or update on table "r2_pf_child_imm" violates foreign key constraint "r2_pf_child_imm_parent_id_fkey"
DETAIL:  Key (parent_id)=(99) is not present in table "r2_pf_parent".
SELECT id, parent_id FROM r2_pf_child_imm ORDER BY id;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
COMMIT;
ROLLBACK
SELECT id, parent_id FROM r2_pf_child_imm ORDER BY id;
 id | parent_id 
----+-----------
(0 rows)

-- 4. DEFERRABLE INITIALLY IMMEDIATE の FK を SET CONSTRAINTS ALL DEFERRED で遅らせる
BEGIN;
BEGIN
SET CONSTRAINTS ALL DEFERRED;
SET CONSTRAINTS
INSERT INTO r2_pf_child_imm VALUES (2, 2);
INSERT 0 1
INSERT INTO r2_pf_parent VALUES (2);
INSERT 0 1
COMMIT;
COMMIT
SELECT id, parent_id FROM r2_pf_child_imm ORDER BY id;
 id | parent_id 
----+-----------
  2 |         2
(1 row)

-- 5. DEFERRABLE INITIALLY DEFERRED の FK を SET CONSTRAINTS ALL IMMEDIATE で即時に戻す
BEGIN;
BEGIN
SET CONSTRAINTS ALL IMMEDIATE;
SET CONSTRAINTS
INSERT INTO r2_pf_child_def VALUES (1, 99);
ERROR:  23503: insert or update on table "r2_pf_child_def" violates foreign key constraint "r2_pf_child_def_parent_id_fkey"
DETAIL:  Key (parent_id)=(99) is not present in table "r2_pf_parent".
SELECT id, parent_id FROM r2_pf_child_def ORDER BY id;
ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
COMMIT;
ROLLBACK
SELECT id, parent_id FROM r2_pf_child_def ORDER BY id;
 id | parent_id 
----+-----------
(0 rows)

-- 6. DEFERRABLE INITIALLY DEFERRED の FK: COMMIT 前に親を消し、同じトランザクションで入れ直す
INSERT INTO r2_pf_parent VALUES (3);
INSERT 0 1
INSERT INTO r2_pf_child_def VALUES (3, 3);
INSERT 0 1
BEGIN;
BEGIN
DELETE FROM r2_pf_parent WHERE id = 3;
DELETE 1
INSERT INTO r2_pf_parent VALUES (3);
INSERT 0 1
COMMIT;
COMMIT
SELECT id, parent_id FROM r2_pf_child_def ORDER BY id;
 id | parent_id 
----+-----------
  3 |         3
(1 row)

-- 7. 自動コミットの単文（比較用）
INSERT INTO r2_pf_child_plain VALUES (9, 99);
ERROR:  23503: insert or update on table "r2_pf_child_plain" violates foreign key constraint "r2_pf_child_plain_parent_id_fkey"
DETAIL:  Key (parent_id)=(99) is not present in table "r2_pf_parent".

# psql exit code: 0
```

### Statement-level triggers (`sql/r2_probe_trigger.sql`)

How many times a `FOR EACH STATEMENT` trigger fires per statement. The official compatibility page says it runs with row-level semantics.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:12:02 JST (2026-12-03T13:12:02Z) / PostgreSQL 18 2026-12-03 22:12:04 JST (2026-12-03T13:12:04Z) / TiDB 2026-12-03 22:13:56 JST (2026-12-03T13:13:56Z) |
| What was run | [sql/r2_probe_trigger.sql](sql/r2_probe_trigger.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_probe_trigger_20261203-221411.txt`, `results/tidb/r2_probe_trigger_20261203-221426.txt`, `results/tidb/r2_probe_trigger_20261203-221444.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_probe_trigger_20261203-221206.txt](results/pg18/r2_probe_trigger_20261203-221206.txt) |

PostgreSQL 17 ([r2_probe_trigger_20261203-221204.txt](results/pg17/r2_probe_trigger_20261203-221204.txt)):

```text
-- 文単位トリガー（FOR EACH STATEMENT）が文ごとに1回動くか。公式は「受け付けるが行単位の意味で実行される」と書く
-- r2_ddl.sql の 12 では、3行の INSERT で1回だった。UPDATE、0行の DELETE、INSERT ... SELECT、BEFORE でも確かめる
DROP TABLE IF EXISTS r2_pt;
NOTICE:  00000: table "r2_pt" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r2_pt_log;
NOTICE:  00000: table "r2_pt_log" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_pt (id INT PRIMARY KEY, v INT);
CREATE TABLE
CREATE TABLE r2_pt_log (seq SERIAL PRIMARY KEY, kind TEXT, op TEXT);
CREATE TABLE
CREATE OR REPLACE FUNCTION r2_pt_stmt() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO r2_pt_log (kind, op) VALUES ('statement ' || TG_WHEN, TG_OP);
  RETURN NULL;
END $$;
CREATE FUNCTION
CREATE OR REPLACE FUNCTION r2_pt_row() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO r2_pt_log (kind, op) VALUES ('row', TG_OP);
  RETURN NULL;
END $$;
CREATE FUNCTION
CREATE TRIGGER r2_pt_bs BEFORE INSERT OR UPDATE OR DELETE ON r2_pt FOR EACH STATEMENT EXECUTE FUNCTION r2_pt_stmt();
CREATE TRIGGER
CREATE TRIGGER r2_pt_as AFTER INSERT OR UPDATE OR DELETE ON r2_pt FOR EACH STATEMENT EXECUTE FUNCTION r2_pt_stmt();
CREATE TRIGGER
CREATE TRIGGER r2_pt_ar AFTER INSERT OR UPDATE OR DELETE ON r2_pt FOR EACH ROW EXECUTE FUNCTION r2_pt_row();
CREATE TRIGGER
-- 1. 3行の INSERT ... SELECT
INSERT INTO r2_pt SELECT g, 0 FROM generate_series(1, 3) AS g;
INSERT 0 3
SELECT kind, op, count(*) FROM r2_pt_log GROUP BY kind, op ORDER BY kind, op;
       kind       |   op   | count 
------------------+--------+-------
 row              | INSERT |     3
 statement AFTER  | INSERT |     1
 statement BEFORE | INSERT |     1
(3 rows)

DELETE FROM r2_pt_log;
DELETE 5
-- 2. 3行の UPDATE
UPDATE r2_pt SET v = v + 1;
UPDATE 3
SELECT kind, op, count(*) FROM r2_pt_log GROUP BY kind, op ORDER BY kind, op;
       kind       |   op   | count 
------------------+--------+-------
 row              | UPDATE |     3
 statement AFTER  | UPDATE |     1
 statement BEFORE | UPDATE |     1
(3 rows)

DELETE FROM r2_pt_log;
DELETE 5
-- 3. 0行の DELETE（PostgreSQL は文単位トリガーを1回動かす）
DELETE FROM r2_pt WHERE id = 99;
DELETE 0
SELECT kind, op, count(*) FROM r2_pt_log GROUP BY kind, op ORDER BY kind, op;
       kind       |   op   | count 
------------------+--------+-------
 statement AFTER  | DELETE |     1
 statement BEFORE | DELETE |     1
(2 rows)

DELETE FROM r2_pt_log;
DELETE 2
-- 4. 3行の DELETE
DELETE FROM r2_pt;
DELETE 3
SELECT kind, op, count(*) FROM r2_pt_log GROUP BY kind, op ORDER BY kind, op;
       kind       |   op   | count 
------------------+--------+-------
 row              | DELETE |     3
 statement AFTER  | DELETE |     1
 statement BEFORE | DELETE |     1
(3 rows)


# psql exit code: 0
```

TiDB ([r2_probe_trigger_20261203-221411.txt](results/tidb/r2_probe_trigger_20261203-221411.txt)):

```text
-- 文単位トリガー（FOR EACH STATEMENT）が文ごとに1回動くか。公式は「受け付けるが行単位の意味で実行される」と書く
-- r2_ddl.sql の 12 では、3行の INSERT で1回だった。UPDATE、0行の DELETE、INSERT ... SELECT、BEFORE でも確かめる
DROP TABLE IF EXISTS r2_pt;
NOTICE:  00000: table "r2_pt" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r2_pt_log;
NOTICE:  00000: table "r2_pt_log" does not exist, skipping
DROP TABLE
CREATE TABLE r2_pt (id INT PRIMARY KEY, v INT);
CREATE TABLE
CREATE TABLE r2_pt_log (seq SERIAL PRIMARY KEY, kind TEXT, op TEXT);
CREATE TABLE
CREATE OR REPLACE FUNCTION r2_pt_stmt() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO r2_pt_log (kind, op) VALUES ('statement ' || TG_WHEN, TG_OP);
  RETURN NULL;
END $$;
CREATE FUNCTION
CREATE OR REPLACE FUNCTION r2_pt_row() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO r2_pt_log (kind, op) VALUES ('row', TG_OP);
  RETURN NULL;
END $$;
CREATE FUNCTION
CREATE TRIGGER r2_pt_bs BEFORE INSERT OR UPDATE OR DELETE ON r2_pt FOR EACH STATEMENT EXECUTE FUNCTION r2_pt_stmt();
CREATE TRIGGER
CREATE TRIGGER r2_pt_as AFTER INSERT OR UPDATE OR DELETE ON r2_pt FOR EACH STATEMENT EXECUTE FUNCTION r2_pt_stmt();
CREATE TRIGGER
CREATE TRIGGER r2_pt_ar AFTER INSERT OR UPDATE OR DELETE ON r2_pt FOR EACH ROW EXECUTE FUNCTION r2_pt_row();
CREATE TRIGGER
-- 1. 3行の INSERT ... SELECT
INSERT INTO r2_pt SELECT g, 0 FROM generate_series(1, 3) AS g;
INSERT 0 3
SELECT kind, op, count(*) FROM r2_pt_log GROUP BY kind, op ORDER BY kind, op;
       kind       |   op   | count 
------------------+--------+-------
 row              | INSERT |     3
 statement AFTER  | INSERT |     1
 statement BEFORE | INSERT |     1
(3 rows)

DELETE FROM r2_pt_log;
DELETE 5
-- 2. 3行の UPDATE
UPDATE r2_pt SET v = v + 1;
UPDATE 3
SELECT kind, op, count(*) FROM r2_pt_log GROUP BY kind, op ORDER BY kind, op;
       kind       |   op   | count 
------------------+--------+-------
 row              | UPDATE |     3
 statement AFTER  | UPDATE |     1
 statement BEFORE | UPDATE |     1
(3 rows)

DELETE FROM r2_pt_log;
DELETE 5
-- 3. 0行の DELETE（PostgreSQL は文単位トリガーを1回動かす）
DELETE FROM r2_pt WHERE id = 99;
DELETE 0
SELECT kind, op, count(*) FROM r2_pt_log GROUP BY kind, op ORDER BY kind, op;
       kind       |   op   | count 
------------------+--------+-------
 statement AFTER  | DELETE |     1
 statement BEFORE | DELETE |     1
(2 rows)

DELETE FROM r2_pt_log;
DELETE 2
-- 4. 3行の DELETE
DELETE FROM r2_pt;
DELETE 3
SELECT kind, op, count(*) FROM r2_pt_log GROUP BY kind, op ORDER BY kind, op;
       kind       |   op   | count 
------------------+--------+-------
 row              | DELETE |     3
 statement AFTER  | DELETE |     1
 statement BEFORE | DELETE |     1
(3 rows)


# psql exit code: 0
```

### Row-level security and column-level GRANT (`sql/r2_rls.sql`)

We created 2 roles (NOLOGIN) and switched between them with `SET ROLE` to check whether row-level security hides the other role's rows and whether column-level GRANT denies access to columns without the privilege. This was done only inside our own instance.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:08:06 JST (2026-12-03T13:08:06Z) / PostgreSQL 18 2026-12-03 22:08:14 JST (2026-12-03T13:08:14Z) / TiDB 2026-12-03 22:28:31 JST (2026-12-03T13:28:31Z) |
| What was run | [sql/r2_rls.sql](sql/r2_rls.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_rls_20261203-222859.txt`, `results/tidb/r2_rls_20261203-222928.txt`, `results/tidb/r2_rls_20261203-222956.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_rls_20261203-220816.txt](results/pg18/r2_rls_20261203-220816.txt) |

PostgreSQL 17 ([r2_rls_20261203-220809.txt](results/pg17/r2_rls_20261203-220809.txt)):

```text
-- 行レベルセキュリティと列単位の GRANT が効くか。ログインできないロールを2つ作り、SET ROLE で切り替えて確かめる
-- 自分のインスタンスの中だけで行い、最後にロールとテーブルを消す
DROP TABLE IF EXISTS r2_rls_docs;
NOTICE:  00000: table "r2_rls_docs" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r2_colgrant;
NOTICE:  00000: table "r2_colgrant" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP ROLE IF EXISTS r2_tenant_a;
NOTICE:  00000: role "r2_tenant_a" does not exist, skipping
LOCATION:  DropRole, user.c:1139
DROP ROLE
DROP ROLE IF EXISTS r2_tenant_b;
NOTICE:  00000: role "r2_tenant_b" does not exist, skipping
LOCATION:  DropRole, user.c:1139
DROP ROLE
CREATE ROLE r2_tenant_a NOLOGIN;
CREATE ROLE
CREATE ROLE r2_tenant_b NOLOGIN;
CREATE ROLE
-- PostgreSQL 16 以降、CREATEROLE で作ったロールに SET ROLE するには、作成者への GRANT が要る
GRANT r2_tenant_a TO CURRENT_USER;
GRANT ROLE
GRANT r2_tenant_b TO CURRENT_USER;
GRANT ROLE
-- 1. 行レベルセキュリティ（テナントごとに自分の行だけ見える）
CREATE TABLE r2_rls_docs (id INT PRIMARY KEY, tenant TEXT NOT NULL, body TEXT);
CREATE TABLE
INSERT INTO r2_rls_docs VALUES (1, 'r2_tenant_a', 'a-doc'), (2, 'r2_tenant_b', 'b-doc');
INSERT 0 2
ALTER TABLE r2_rls_docs ENABLE ROW LEVEL SECURITY;
ALTER TABLE
CREATE POLICY r2_rls_tenant ON r2_rls_docs USING (tenant = current_user);
CREATE POLICY
GRANT SELECT, INSERT, UPDATE, DELETE ON r2_rls_docs TO r2_tenant_a, r2_tenant_b;
GRANT
SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE relname = 'r2_rls_docs';
   relname   | relrowsecurity | relforcerowsecurity 
-------------+----------------+---------------------
 r2_rls_docs | t              | f
(1 row)

SELECT policyname, cmd, qual, with_check FROM pg_policies WHERE tablename = 'r2_rls_docs';
  policyname   | cmd |          qual           | with_check 
---------------+-----+-------------------------+------------
 r2_rls_tenant | ALL | (tenant = CURRENT_USER) | 
(1 row)

SET ROLE r2_tenant_a;
SET
SELECT current_user;
 current_user 
--------------
 r2_tenant_a
(1 row)

SELECT id, tenant, body FROM r2_rls_docs ORDER BY id;
 id |   tenant    | body  
----+-------------+-------
  1 | r2_tenant_a | a-doc
(1 row)

UPDATE r2_rls_docs SET body = 'changed by a' WHERE id = 2;
UPDATE 0
DELETE FROM r2_rls_docs WHERE id = 2;
DELETE 0
INSERT INTO r2_rls_docs VALUES (3, 'r2_tenant_b', 'planted by a');
ERROR:  42501: new row violates row-level security policy for table "r2_rls_docs"
LOCATION:  ExecWithCheckOptions, execMain.c:2221
INSERT INTO r2_rls_docs VALUES (4, 'r2_tenant_a', 'a-doc-2');
INSERT 0 1
RESET ROLE;
RESET
SET ROLE r2_tenant_b;
SET
SELECT current_user;
 current_user 
--------------
 r2_tenant_b
(1 row)

SELECT id, tenant, body FROM r2_rls_docs ORDER BY id;
 id |   tenant    | body  
----+-------------+-------
  2 | r2_tenant_b | b-doc
(1 row)

RESET ROLE;
RESET
-- 所有者から見た全行（RLS は所有者には効かない。FORCE を付けていないため）
SELECT current_user;
 current_user 
--------------
 postgres
(1 row)

SELECT id, tenant, body FROM r2_rls_docs ORDER BY id;
 id |   tenant    |  body   
----+-------------+---------
  1 | r2_tenant_a | a-doc
  2 | r2_tenant_b | b-doc
  4 | r2_tenant_a | a-doc-2
(3 rows)

-- 2. 列単位の GRANT
CREATE TABLE r2_colgrant (id INT PRIMARY KEY, public_v TEXT, secret_v TEXT);
CREATE TABLE
INSERT INTO r2_colgrant VALUES (1, 'open', 'secret');
INSERT 0 1
GRANT SELECT (id, public_v), UPDATE (public_v) ON r2_colgrant TO r2_tenant_a;
GRANT
SET ROLE r2_tenant_a;
SET
SELECT id, public_v FROM r2_colgrant;
 id | public_v 
----+----------
  1 | open
(1 row)

SELECT secret_v FROM r2_colgrant;
ERROR:  42501: permission denied for table r2_colgrant
LOCATION:  aclcheck_error, aclchk.c:2843
SELECT * FROM r2_colgrant;
ERROR:  42501: permission denied for table r2_colgrant
LOCATION:  aclcheck_error, aclchk.c:2843
UPDATE r2_colgrant SET public_v = 'open2' WHERE id = 1;
UPDATE 1
UPDATE r2_colgrant SET secret_v = 'leaked' WHERE id = 1;
ERROR:  42501: permission denied for table r2_colgrant
LOCATION:  aclcheck_error, aclchk.c:2843
RESET ROLE;
RESET
SET ROLE r2_tenant_b;
SET
SELECT id FROM r2_colgrant;
ERROR:  42501: permission denied for table r2_colgrant
LOCATION:  aclcheck_error, aclchk.c:2843
RESET ROLE;
RESET
SELECT id, public_v, secret_v FROM r2_colgrant;
 id | public_v | secret_v 
----+----------+----------
  1 | open2    | secret
(1 row)

-- 後片付け
DROP TABLE r2_rls_docs;
DROP TABLE
DROP TABLE r2_colgrant;
DROP TABLE
DROP ROLE r2_tenant_a;
DROP ROLE
DROP ROLE r2_tenant_b;
DROP ROLE

# psql exit code: 0
```

TiDB ([r2_rls_20261203-222859.txt](results/tidb/r2_rls_20261203-222859.txt)):

```text
-- 行レベルセキュリティと列単位の GRANT が効くか。ログインできないロールを2つ作り、SET ROLE で切り替えて確かめる
-- 自分のインスタンスの中だけで行い、最後にロールとテーブルを消す
DROP TABLE IF EXISTS r2_rls_docs;
NOTICE:  00000: table "r2_rls_docs" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r2_colgrant;
NOTICE:  00000: table "r2_colgrant" does not exist, skipping
DROP TABLE
DROP ROLE IF EXISTS r2_tenant_a;
DROP ROLE
DROP ROLE IF EXISTS r2_tenant_b;
DROP ROLE
CREATE ROLE r2_tenant_a NOLOGIN;
CREATE ROLE
CREATE ROLE r2_tenant_b NOLOGIN;
CREATE ROLE
-- PostgreSQL 16 以降、CREATEROLE で作ったロールに SET ROLE するには、作成者への GRANT が要る
GRANT r2_tenant_a TO CURRENT_USER;
GRANT
GRANT r2_tenant_b TO CURRENT_USER;
GRANT
-- 1. 行レベルセキュリティ（テナントごとに自分の行だけ見える）
CREATE TABLE r2_rls_docs (id INT PRIMARY KEY, tenant TEXT NOT NULL, body TEXT);
CREATE TABLE
INSERT INTO r2_rls_docs VALUES (1, 'r2_tenant_a', 'a-doc'), (2, 'r2_tenant_b', 'b-doc');
INSERT 0 2
ALTER TABLE r2_rls_docs ENABLE ROW LEVEL SECURITY;
ALTER TABLE
CREATE POLICY r2_rls_tenant ON r2_rls_docs USING (tenant = current_user);
CREATE POLICY
GRANT SELECT, INSERT, UPDATE, DELETE ON r2_rls_docs TO r2_tenant_a, r2_tenant_b;
GRANT
SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE relname = 'r2_rls_docs';
   relname   | relrowsecurity | relforcerowsecurity 
-------------+----------------+---------------------
 r2_rls_docs | t              | f
(1 row)

SELECT policyname, cmd, qual, with_check FROM pg_policies WHERE tablename = 'r2_rls_docs';
  policyname   | cmd |          qual           | with_check 
---------------+-----+-------------------------+------------
 r2_rls_tenant | ALL | (tenant = CURRENT_USER) | 
(1 row)

SET ROLE r2_tenant_a;
SET
SELECT current_user;
 current_user 
--------------
 r2_tenant_a
(1 row)

SELECT id, tenant, body FROM r2_rls_docs ORDER BY id;
 id |   tenant    | body  
----+-------------+-------
  1 | r2_tenant_a | a-doc
(1 row)

UPDATE r2_rls_docs SET body = 'changed by a' WHERE id = 2;
UPDATE 0
DELETE FROM r2_rls_docs WHERE id = 2;
DELETE 0
INSERT INTO r2_rls_docs VALUES (3, 'r2_tenant_b', 'planted by a');
ERROR:  42501: new row violates row-level security policy for table "r2_rls_docs"
INSERT INTO r2_rls_docs VALUES (4, 'r2_tenant_a', 'a-doc-2');
INSERT 0 1
RESET ROLE;
RESET
SET ROLE r2_tenant_b;
SET
SELECT current_user;
 current_user 
--------------
 r2_tenant_b
(1 row)

SELECT id, tenant, body FROM r2_rls_docs ORDER BY id;
 id |   tenant    | body  
----+-------------+-------
  2 | r2_tenant_b | b-doc
(1 row)

RESET ROLE;
RESET
-- 所有者から見た全行（RLS は所有者には効かない。FORCE を付けていないため）
SELECT current_user;
 current_user 
--------------
 postgres
(1 row)

SELECT id, tenant, body FROM r2_rls_docs ORDER BY id;
 id |   tenant    |  body   
----+-------------+---------
  1 | r2_tenant_a | a-doc
  2 | r2_tenant_b | b-doc
  4 | r2_tenant_a | a-doc-2
(3 rows)

-- 2. 列単位の GRANT
CREATE TABLE r2_colgrant (id INT PRIMARY KEY, public_v TEXT, secret_v TEXT);
CREATE TABLE
INSERT INTO r2_colgrant VALUES (1, 'open', 'secret');
INSERT 0 1
GRANT SELECT (id, public_v), UPDATE (public_v) ON r2_colgrant TO r2_tenant_a;
GRANT
SET ROLE r2_tenant_a;
SET
SELECT id, public_v FROM r2_colgrant;
 id | public_v 
----+----------
  1 | open
(1 row)

SELECT secret_v FROM r2_colgrant;
ERROR:  42501: permission denied for table r2_colgrant
SELECT * FROM r2_colgrant;
ERROR:  42501: permission denied for table r2_colgrant
UPDATE r2_colgrant SET public_v = 'open2' WHERE id = 1;
UPDATE 1
UPDATE r2_colgrant SET secret_v = 'leaked' WHERE id = 1;
ERROR:  42501: permission denied for table r2_colgrant
RESET ROLE;
RESET
SET ROLE r2_tenant_b;
SET
SELECT id FROM r2_colgrant;
ERROR:  42501: permission denied for table r2_colgrant
RESET ROLE;
RESET
SELECT id, public_v, secret_v FROM r2_colgrant;
 id | public_v | secret_v 
----+----------+----------
  1 | open2    | secret
(1 row)

-- 後片付け
DROP TABLE r2_rls_docs;
DROP TABLE
DROP TABLE r2_colgrant;
DROP TABLE
DROP ROLE r2_tenant_a;
DROP ROLE
DROP ROLE r2_tenant_b;
DROP ROLE

# psql exit code: 0
```

### SQL-standard functions without parentheses (`sql/r2_probe_sqlfuncs.sql`)

SQL-standard functions that can be called without parentheses. We looked at them because Flyway 12.11.0 sends `SELECT current_schema` at startup.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:16:54 JST (2026-12-03T13:16:54Z) / PostgreSQL 18 2026-12-03 22:16:57 JST (2026-12-03T13:16:57Z) / TiDB 2026-12-03 22:16:59 JST (2026-12-03T13:16:59Z) |
| What was run | [sql/r2_probe_sqlfuncs.sql](sql/r2_probe_sqlfuncs.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output: `results/tidb/r2_probe_sqlfuncs_20261203-221713.txt`, `results/tidb/r2_probe_sqlfuncs_20261203-221725.txt`, `results/tidb/r2_probe_sqlfuncs_20261203-221738.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_probe_sqlfuncs_20261203-221659.txt](results/pg18/r2_probe_sqlfuncs_20261203-221659.txt) |

PostgreSQL 17 ([r2_probe_sqlfuncs_20261203-221656.txt](results/pg17/r2_probe_sqlfuncs_20261203-221656.txt)):

```text
-- 括弧なしで呼べる SQL 標準の関数。Flyway 12.11.0 は起動時に SELECT CURRENT_USER と SELECT current_schema を送る
-- （results/tools/flyway-database-postgresql-12.11.0_javap.txt）。TiDB では Flyway が current_schema で止まった
SELECT current_schema;
 current_schema 
----------------
 public
(1 row)

SELECT current_schema();
 current_schema 
----------------
 public
(1 row)

SELECT current_schemas(false);
 current_schemas 
-----------------
 {public}
(1 row)

SELECT CURRENT_USER;
 current_user 
--------------
 postgres
(1 row)

SELECT current_user;
 current_user 
--------------
 postgres
(1 row)

SELECT session_user;
 session_user 
--------------
 postgres
(1 row)

SELECT current_role;
 current_role 
--------------
 postgres
(1 row)

SELECT user;
   user   
----------
 postgres
(1 row)

SELECT current_catalog;
 current_catalog 
-----------------
 postgres
(1 row)

SELECT current_database();
 current_database 
------------------
 postgres
(1 row)

SELECT current_date IS NOT NULL AS has_date;
 has_date 
----------
 t
(1 row)

SELECT current_time IS NOT NULL AS has_time;
 has_time 
----------
 t
(1 row)

SELECT current_timestamp IS NOT NULL AS has_ts;
 has_ts 
--------
 t
(1 row)

SELECT localtime IS NOT NULL AS has_localtime;
 has_localtime 
---------------
 t
(1 row)

SELECT localtimestamp IS NOT NULL AS has_localts;
 has_localts 
-------------
 t
(1 row)

SHOW search_path;
   search_path   
-----------------
 "$user", public
(1 row)

SELECT current_setting('search_path');
 current_setting 
-----------------
 "$user", public
(1 row)


# psql exit code: 0
```

TiDB ([r2_probe_sqlfuncs_20261203-221713.txt](results/tidb/r2_probe_sqlfuncs_20261203-221713.txt)):

```text
-- 括弧なしで呼べる SQL 標準の関数。Flyway 12.11.0 は起動時に SELECT CURRENT_USER と SELECT current_schema を送る
-- （results/tools/flyway-database-postgresql-12.11.0_javap.txt）。TiDB では Flyway が current_schema で止まった
SELECT current_schema;
ERROR:  42601: syntax error at or near ";"
LINE 1: SELECT current_schema;
                             ^
SELECT current_schema();
 current_schema 
----------------
 public
(1 row)

SELECT current_schemas(false);
 current_schemas 
-----------------
 {public}
(1 row)

SELECT CURRENT_USER;
 current_user 
--------------
 postgres
(1 row)

SELECT current_user;
 current_user 
--------------
 postgres
(1 row)

SELECT session_user;
 session_user 
--------------
 postgres
(1 row)

SELECT current_role;
ERROR:  42601: syntax error at or near "current_role"
LINE 1: SELECT current_role;
               ^
SELECT user;
   user   
----------
 postgres
(1 row)

SELECT current_catalog;
 current_catalog 
-----------------
 postgres
(1 row)

SELECT current_database();
 current_database 
------------------
 postgres
(1 row)

SELECT current_date IS NOT NULL AS has_date;
 has_date 
----------
 t
(1 row)

SELECT current_time IS NOT NULL AS has_time;
 has_time 
----------
 t
(1 row)

SELECT current_timestamp IS NOT NULL AS has_ts;
 has_ts 
--------
 t
(1 row)

SELECT localtime IS NOT NULL AS has_localtime;
 has_localtime 
---------------
 t
(1 row)

SELECT localtimestamp IS NOT NULL AS has_localts;
 has_localts 
-------------
 t
(1 row)

SHOW search_path;
   search_path   
-----------------
 "$user", public
(1 row)

SELECT current_setting('search_path');
 current_setting 
-----------------
 "$user", public
(1 row)


# psql exit code: 0
```
