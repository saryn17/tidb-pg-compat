# Results: PostgreSQL 17.12 and PostgreSQL-compatible TiDB Cloud Starter

**English** | [日本語](RESULTS.ja.md)

The same SQL was run on both with psql, and the outputs are laid out side by side. Every log excerpt is embedded by script from the files in `results/`. Step numbers are the numbers in the brief's tables (for added scenarios that are not in the brief, the numbers in `harness/scenarios.py`).

At the start of round 2 (2026-12-03), the findings of external reviews were checked against the logs and the official docs, and the text was fixed. After the round 4 audit (2026-12-04), the official-docs entries for ENUM were also fixed. The fixes are listed in "Correction record" at the end. The logs were not changed.

## Environment

| Item | PostgreSQL | TiDB |
|---|---|---|
| `SELECT version()` | `PostgreSQL 17.12 (Debian 17.12-1.pgdg13+1) on x86_64-pc-linux-gnu, compiled by gcc (Debian 14.2.0-19) 14.2.0, 64-bit` | `PostgreSQL 17.0 (TiDB Cloud Starter with PostgreSQL compatibility. 20261201-0dbe462)` |
| `SHOW server_version` | `17.12 (Debian 17.12-1.pgdg13+1)` | `17.0` |
| `SHOW default_transaction_isolation` | `read committed` | `read committed` |
| Where | Docker `postgres:17.12` (local) | TiDB Cloud Starter (PostgreSQL Compatible), us-east-1. TLS with `sslmode=verify-full` |
| Run at | 2026-12-03 16:59 to 17:32 JST | 2026-12-03 17:15 to 17:32 JST |
| Runs | Cases 1 to 8 and the one-off extra checks once, the added two-session scenarios 3 times | All 3 times (except the environment check) |

- psql on both sides is the one in the `postgres:17.12` image (`postgres@sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`). It was run with `-X -v VERBOSITY=verbose -v ON_ERROR_STOP=0`
- For the two-session cases, two psql processes were started and statements were sent one at a time. A statement that did not return within 5 seconds was recorded as "WAITED", the run moved to the next step, and the result was collected later
- Case 8 used `eclipse-temurin:21-jdk` (`eclipse-temurin@sha256:c861c938f5ca89b5f2c22ac53d1dc270a1b029bace4fbccb6aa7966d569656d0`, OpenJDK 21.0.13.1) and pgJDBC 42.7.15
- In the TiDB logs, the host name, user name and password of the connection and strings in IPv4 form are replaced with `<redacted>` / `<ip>`. The JDK version in the TiDB log of Case 8 shows as `<ip>` because of this replacement (the image digest is the same as on the PostgreSQL side)
- Both accepted connections, and CREATE TABLE, INSERT, SELECT and UPDATE succeeded within each case

The result of looking for an optimistic/pessimistic transaction mode setting on TiDB:

```text
SHOW tidb_txn_mode; SELECT name, setting FROM pg_settings WHERE name ILIKE '%txn%' OR name ILIKE '%pessim%' OR name ILIKE '%lock%';
ERROR:  42704: unrecognized configuration parameter "tidb_txn_mode"
     name     | setting 
--------------+---------
 lock_timeout | 0
(1 row)


# psql exit code: 0
```

## Summary

| Case | Layer | PostgreSQL | TiDB | Difference | Official docs |
|---|---|---|---|---|---|
| 1 Out-of-range SMALLINT into a column | 3 | `22003 smallint out of range` for both 32768 and -32769. The type shows as smallint | Same | None | Documented specifically. But the docs say "the range is not enforced", which does not match the measurement |
| 1 extra: out-of-range SMALLINT made by an expression | 3 | `32768::smallint` and the like give `22003` | Returns 32768. `pg_typeof` is integer | Yes | Documented specifically (the range is not enforced; explicit casts are looser than assignment). That `pg_typeof` returns integer is not documented |
| 2 ENUM ORDER BY | 3 | low → medium → high | high → low → medium | Yes | Documented specifically |
| 2 ENUM comparison operators, MIN/MAX | 3 | `p > 'low'` gives id 1, 3. MIN low, MAX high | Only id 3. MIN high, MAX medium | Yes | Documented specifically (Limits and Constraints page: comparison and ordering use the label text, not the declaration order. MIN/MAX are not named. The compatibility page has only one sentence, on sort order) |
| 2 extra: `DROP TYPE IF EXISTS` on a missing type | 2 | A NOTICE is given | No NOTICE | Yes | Not documented |
| 3 How CHECK constraints apply, and their automatic names | 4 | `23514` for both rows. The unnamed constraint is `products_stock_check` | Same | None | N/A |
| 3 Error detail fields | 4 | `SCHEMA NAME`, `TABLE NAME` and `CONSTRAINT NAME` are set | Not set | Yes | Not documented |
| 3 Constraint definition strings | 4 | `CHECK ((price > (0)::numeric))` | `CHECK (price > 0)` | Yes | General statement only (the catalog is not identical) |
| 3 NOT NULL in `pg_constraint` | 4 | No row | A row with contype `n` | Yes | General statement only (as above) |
| 3 NOT NULL in `information_schema` | 4 | `2200_..._not_null` appears in `table_constraints` and `check_constraints` | Does not appear | Yes | General statement only (as above) |
| 4 Requesting SERIALIZABLE | 5 | `serializable` | `WARNING:  01000` at BEGIN and at SET, `repeatable read` | Yes | Documented specifically (the downgrade and the warning). The wording, and that SET gives it too, are not documented |
| 5 Write skew (SERIALIZABLE) | 5 | `40001` at B's COMMIT. One doctor on call | Both commit. Nobody on call | Yes | Documented specifically (no SSI, downgrade to REPEATABLE READ). It does not say that write skew happens |
| 5 Write skew (REPEATABLE READ) | 5 | Both commit. Nobody on call | Same | None | N/A |
| 6 FOR UPDATE (REPEATABLE READ) | 5 | `40001` at step 4 | Step 4 waits, then returns alice and bob without an error | Yes | General statement only (explicit row locks can protect specific invariants, but this is not SSI). The return value and where the error comes are not documented |
| 6 FOR UPDATE (READ COMMITTED) | 5 | Step 4 waits, then returns only bob | Same | None | N/A |
| 7 Concurrent updates of the same row (REPEATABLE READ) | 5 | `40001` at step 6. Final value 90 | Step 6 gives `UPDATE 1`, and the COMMIT at step 8 gives `40001`. Final value 90 | Yes (the statement that raises the error) | Not documented |
| 7 Concurrent updates of the same row (READ COMMITTED) | 5 | 80 for 7-1, 70 for 7-2 | Same | None | N/A |
| 8 Requesting SERIALIZABLE in JDBC | 5 | No warning. `serializable`, `getTransactionIsolation()` is 8 | A Connection warning `[01000]` after `setTransactionIsolation`. `repeatable read`, 4 | Yes | Documented specifically (a warning is returned). Where it appears in JDBC is not documented |

"Official docs" is the result of reading the PostgreSQL compatibility page (English https://docs.pingcap.com/tidbcloud/postgresql-compatibility/ , Japanese https://docs.pingcap.com/ja/tidbcloud/postgresql-compatibility/ ), the FAQ, the extensions page and the quick start. Details and quotes are in table D of `FACTCHECK.md`. Whether SMALLINT, ENUM, FOR UPDATE, 40001, CHECK and NOT NULL are mentioned was checked on 2026-12-03 against a fresh copy of the English compatibility page (for the Japanese page, only the SMALLINT row was fetched again). At the start of round 2 (the same day), the data types page (https://docs.pingcap.com/tidbcloud/pg-data-types/ ) and the transactions page (https://docs.pingcap.com/tidbcloud/pg-transactions-copy/ ) were also read, and the classification was redone into the four kinds below. After the round 4 audit (2026-12-04), the row for ENUM comparison operators and MIN/MAX was fixed to match the Limits and Constraints page (https://docs.pingcap.com/tidbcloud/pg-limits-constraints/ ).

- Documented specifically: the docs name the behavior
- General statement only: the behavior itself is not described, but the section that covers it has a statement
- Not documented: there is no related statement
- N/A: no difference from PostgreSQL. The column row of Case 1 is classified anyway, because the docs and the measurement disagree

The top of the compatibility page has a general caution, "However, the implementation is not identical to PostgreSQL." It applies to every row, so it is not counted in the classification.

---

## Case 1: out-of-range SMALLINT values

| Item | Content |
|---|---|
| Case | Case 1 |
| Run at | PostgreSQL 2026-12-03 16:59:30 JST (2026-12-03T07:59:30Z) / TiDB 2026-12-03 17:15:52 JST (2026-12-03T08:15:52Z) |
| Version | As in the environment section |
| Difference | None |
| Official docs | Documented specifically. The `SMALLINT` / `INT2` row of the "Data types" table on the compatibility page: "Accepted and stored internally as a 32-bit integer. The PostgreSQL `SMALLINT` range (-32768 to 32767) is not enforced." The data types page also says "stored internally as `INTEGER`. The PostgreSQL `SMALLINT` range is not enforced." |
| Notes | Unlike the brief's prediction (both INSERTs succeed on TiDB), TiDB also rejected them with `22003`. The official docs and the measurement do not match. Out-of-range values pass in expressions (the extra check below) |
| Reproduced | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE): `results/tidb/case1_smallint_20261203-171556.txt`, `results/tidb/case1_smallint_20261203-173112.txt`, `results/tidb/case1_smallint_20261203-173151.txt` |

The SQL run (`sql/case1_smallint.sql`):

```sql
DROP TABLE IF EXISTS t_smallint;
CREATE TABLE t_smallint (v SMALLINT);
INSERT INTO t_smallint VALUES (32767);
INSERT INTO t_smallint VALUES (32768);
INSERT INTO t_smallint VALUES (-32769);
SELECT v FROM t_smallint ORDER BY v;
SELECT v, pg_typeof(v) FROM t_smallint;
SELECT column_name, data_type
FROM information_schema.columns
WHERE table_name = 't_smallint';
```

PostgreSQL:

```text
DROP TABLE IF EXISTS t_smallint;
NOTICE:  00000: table "t_smallint" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE t_smallint (v SMALLINT);
CREATE TABLE
INSERT INTO t_smallint VALUES (32767);
INSERT 0 1
INSERT INTO t_smallint VALUES (32768);
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
INSERT INTO t_smallint VALUES (-32769);
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
SELECT v FROM t_smallint ORDER BY v;
   v   
-------
 32767
(1 row)

SELECT v, pg_typeof(v) FROM t_smallint;
   v   | pg_typeof 
-------+-----------
 32767 | smallint
(1 row)

SELECT column_name, data_type
FROM information_schema.columns
WHERE table_name = 't_smallint';
 column_name | data_type 
-------------+-----------
 v           | smallint
(1 row)


# psql exit code: 0
```

TiDB:

```text
DROP TABLE IF EXISTS t_smallint;
NOTICE:  00000: table "t_smallint" does not exist, skipping
DROP TABLE
CREATE TABLE t_smallint (v SMALLINT);
CREATE TABLE
INSERT INTO t_smallint VALUES (32767);
INSERT 0 1
INSERT INTO t_smallint VALUES (32768);
ERROR:  22003: smallint out of range
INSERT INTO t_smallint VALUES (-32769);
ERROR:  22003: smallint out of range
SELECT v FROM t_smallint ORDER BY v;
   v   
-------
 32767
(1 row)

SELECT v, pg_typeof(v) FROM t_smallint;
   v   | pg_typeof 
-------+-----------
 32767 | smallint
(1 row)

SELECT column_name, data_type
FROM information_schema.columns
WHERE table_name = 't_smallint';
 column_name | data_type 
-------------+-----------
 v           | smallint
(1 row)


# psql exit code: 0
```

### Extra check: paths into the column, and expressions that do not go through a column

Not in the brief. To see where the official "the range is not enforced" applies, the path by which an out-of-range value reaches the column was varied.

| Item | Content |
|---|---|
| Run at | PostgreSQL 2026-12-03 17:30:35 JST (2026-12-03T08:30:35Z) / TiDB 2026-12-03 17:30:36 JST (2026-12-03T08:30:36Z) |
| Difference | Yes |
| Official docs | Documented specifically. Besides "the range is not enforced", the "Type casts" section of the data types page says "Explicit casts are more permissive than assignment and implicit casts. For example, explicit casts can perform some conversions that an `INSERT` or `UPDATE` assignment rejects." This is a general statement that some conversions are rejected by assignment and allowed by explicit casts. It does not say that the SMALLINT range is one of them. That `pg_typeof` returns integer is not documented |
| Notes | Every path into the column (UPDATE arithmetic, INT and BIGINT expressions, INSERT ... SELECT, a string literal, COPY) gives `22003` on TiDB too. Some messages differ (for a string literal and COPY, PostgreSQL says `value "32768" is out of range for type smallint` and TiDB says `smallint out of range`. For the BIGINT 2147483648, TiDB says `integer out of range`). `32768::smallint`, `CAST(-32769 AS smallint)` and `32767::smallint + 1::smallint`, which do not go through a column, return out-of-range values on TiDB |
| Reproduced | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE): `results/tidb/probe_smallint_20261203-173042.txt`, `results/tidb/probe_smallint_20261203-173136.txt`, `results/tidb/probe_smallint_20261203-173215.txt` |

The SQL run (`sql/probe_smallint.sql`):

```sql
-- Not in the brief. Case 1 follow-up: the TiDB docs say the SMALLINT range is not enforced,
-- but case1 rejected 32768 and -32769. Try other paths a value can reach the column by.
DROP TABLE IF EXISTS t_smallint2;
CREATE TABLE t_smallint2 (id INT PRIMARY KEY, v SMALLINT);
INSERT INTO t_smallint2 VALUES (1, 32767);
-- arithmetic on the stored value
UPDATE t_smallint2 SET v = v + 1 WHERE id = 1;
-- an INT-typed expression
INSERT INTO t_smallint2 VALUES (2, 32768::int);
-- INSERT ... SELECT
INSERT INTO t_smallint2 SELECT 3, 40000;
-- a text literal
INSERT INTO t_smallint2 VALUES (4, '32768');
-- a BIGINT-typed expression
INSERT INTO t_smallint2 VALUES (5, 2147483648::bigint);
-- COPY
COPY t_smallint2 (id, v) FROM STDIN;
6	32768
\.
-- casts and arithmetic without a table
SELECT 32768::smallint;
SELECT CAST(-32769 AS smallint);
SELECT 32767::smallint + 1::smallint;
SELECT id, v, pg_typeof(v) FROM t_smallint2 ORDER BY id;
```

PostgreSQL:

```text
-- Not in the brief. Case 1 follow-up: the TiDB docs say the SMALLINT range is not enforced,
-- but case1 rejected 32768 and -32769. Try other paths a value can reach the column by.
DROP TABLE IF EXISTS t_smallint2;
NOTICE:  00000: table "t_smallint2" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE t_smallint2 (id INT PRIMARY KEY, v SMALLINT);
CREATE TABLE
INSERT INTO t_smallint2 VALUES (1, 32767);
INSERT 0 1
-- arithmetic on the stored value
UPDATE t_smallint2 SET v = v + 1 WHERE id = 1;
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
-- an INT-typed expression
INSERT INTO t_smallint2 VALUES (2, 32768::int);
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
-- INSERT ... SELECT
INSERT INTO t_smallint2 SELECT 3, 40000;
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
-- a text literal
INSERT INTO t_smallint2 VALUES (4, '32768');
ERROR:  22003: value "32768" is out of range for type smallint
LINE 1: INSERT INTO t_smallint2 VALUES (4, '32768');
                                           ^
LOCATION:  pg_strtoint16_safe, numutils.c:348
-- a BIGINT-typed expression
INSERT INTO t_smallint2 VALUES (5, 2147483648::bigint);
ERROR:  22003: smallint out of range
LOCATION:  int82, int8.c:1305
-- COPY
COPY t_smallint2 (id, v) FROM STDIN;
ERROR:  22003: value "32768" is out of range for type smallint
CONTEXT:  COPY t_smallint2, line 1, column v: "32768"
LOCATION:  pg_strtoint16_safe, numutils.c:348
-- casts and arithmetic without a table
SELECT 32768::smallint;
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
SELECT CAST(-32769 AS smallint);
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
SELECT 32767::smallint + 1::smallint;
ERROR:  22003: smallint out of range
LOCATION:  int2pl, int.c:942
SELECT id, v, pg_typeof(v) FROM t_smallint2 ORDER BY id;
 id |   v   | pg_typeof 
----+-------+-----------
  1 | 32767 | smallint
(1 row)


# psql exit code: 0
```

TiDB:

```text
-- Not in the brief. Case 1 follow-up: the TiDB docs say the SMALLINT range is not enforced,
-- but case1 rejected 32768 and -32769. Try other paths a value can reach the column by.
DROP TABLE IF EXISTS t_smallint2;
NOTICE:  00000: table "t_smallint2" does not exist, skipping
DROP TABLE
CREATE TABLE t_smallint2 (id INT PRIMARY KEY, v SMALLINT);
CREATE TABLE
INSERT INTO t_smallint2 VALUES (1, 32767);
INSERT 0 1
-- arithmetic on the stored value
UPDATE t_smallint2 SET v = v + 1 WHERE id = 1;
ERROR:  22003: smallint out of range
-- an INT-typed expression
INSERT INTO t_smallint2 VALUES (2, 32768::int);
ERROR:  22003: smallint out of range
-- INSERT ... SELECT
INSERT INTO t_smallint2 SELECT 3, 40000;
ERROR:  22003: smallint out of range
-- a text literal
INSERT INTO t_smallint2 VALUES (4, '32768');
ERROR:  22003: smallint out of range
-- a BIGINT-typed expression
INSERT INTO t_smallint2 VALUES (5, 2147483648::bigint);
ERROR:  22003: integer out of range
-- COPY
COPY t_smallint2 (id, v) FROM STDIN;
ERROR:  22003: smallint out of range
-- casts and arithmetic without a table
SELECT 32768::smallint;
 int2  
-------
 32768
(1 row)

SELECT CAST(-32769 AS smallint);
  int2  
--------
 -32769
(1 row)

SELECT 32767::smallint + 1::smallint;
 ?column? 
----------
    32768
(1 row)

SELECT id, v, pg_typeof(v) FROM t_smallint2 ORDER BY id;
 id |   v   | pg_typeof 
----+-------+-----------
  1 | 32767 | smallint
(1 row)


# psql exit code: 0
```

Next, the type of an out-of-range value made by an expression, and what happens when it is put into a column (using the same table `t_smallint2`).

PostgreSQL:

```text
SELECT pg_typeof(32768::smallint), pg_typeof(32767::smallint + 1::smallint);
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
INSERT INTO t_smallint2 VALUES (7, 32768::smallint);
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
INSERT INTO t_smallint2 SELECT 8, 32767::smallint + 1::smallint;
ERROR:  22003: smallint out of range
LOCATION:  int2pl, int.c:942
SELECT id, v, pg_typeof(v) FROM t_smallint2 ORDER BY id;
 id |   v   | pg_typeof 
----+-------+-----------
  1 | 32767 | smallint
(1 row)


# psql exit code: 0
```

TiDB:

```text
SELECT pg_typeof(32768::smallint), pg_typeof(32767::smallint + 1::smallint);
 pg_typeof | pg_typeof 
-----------+-----------
 integer   | integer
(1 row)

INSERT INTO t_smallint2 VALUES (7, 32768::smallint);
ERROR:  22003: smallint out of range
INSERT INTO t_smallint2 SELECT 8, 32767::smallint + 1::smallint;
ERROR:  22003: smallint out of range
SELECT id, v, pg_typeof(v) FROM t_smallint2 ORDER BY id;
 id |   v   | pg_typeof 
----+-------+-----------
  1 | 32767 | smallint
(1 row)


# psql exit code: 0
```

Reproduced on TiDB: 3 runs give the same output: `results/tidb/probe_smallint2_20261203-173056.txt`, `results/tidb/probe_smallint2_20261203-173140.txt`, `results/tidb/probe_smallint2_20261203-173218.txt`

---

## Case 2: ENUM sort order and comparison

| Item | Content |
|---|---|
| Case | Case 2 |
| Run at | PostgreSQL 2026-12-03 16:59:31 JST (2026-12-03T07:59:31Z) / TiDB 2026-12-03 17:15:56 JST (2026-12-03T08:15:56Z) |
| Version | As in the environment section |
| Difference | Yes |
| Official docs | ORDER BY is documented specifically. "DDL and schema behavior": "Enum types are supported, but enum values sort by label text rather than declaration order." This is the only sentence on enums on the compatibility page. Comparison operators are documented specifically. The Limits and Constraints page (https://docs.pingcap.com/tidbcloud/pg-limits-constraints/ , fetched 2026-12-04): "For enum types, comparison and ordering use label text rather than declaration order." MIN/MAX are not named (the results match the comparison order). The `DROP TYPE IF EXISTS` NOTICE is not documented |
| Notes | Comparison operators and MIN/MAX also follow the text order. `p > 'low'` gives only id 3, MIN is high and MAX is medium. One more point: TiDB gives no NOTICE for `DROP TYPE IF EXISTS priority` on a missing type (the extra check below) |
| Reproduced | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE): `results/tidb/case2_enum_20261203-171601.txt`, `results/tidb/case2_enum_20261203-173117.txt`, `results/tidb/case2_enum_20261203-173156.txt` |

The SQL run (`sql/case2_enum.sql`):

```sql
DROP TABLE IF EXISTS tasks;
DROP TYPE IF EXISTS priority;
CREATE TYPE priority AS ENUM ('low', 'medium', 'high');
CREATE TABLE tasks (id INT PRIMARY KEY, p priority);
INSERT INTO tasks VALUES (1, 'high'), (2, 'low'), (3, 'medium');

SELECT * FROM tasks ORDER BY p;
SELECT * FROM tasks WHERE p > 'low' ORDER BY id;
SELECT MIN(p), MAX(p) FROM tasks;
```

PostgreSQL:

```text
DROP TABLE IF EXISTS tasks;
NOTICE:  00000: table "tasks" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TYPE IF EXISTS priority;
NOTICE:  00000: type "priority" does not exist, skipping
LOCATION:  does_not_exist_skipping, dropcmds.c:521
DROP TYPE
CREATE TYPE priority AS ENUM ('low', 'medium', 'high');
CREATE TYPE
CREATE TABLE tasks (id INT PRIMARY KEY, p priority);
CREATE TABLE
INSERT INTO tasks VALUES (1, 'high'), (2, 'low'), (3, 'medium');
INSERT 0 3
SELECT * FROM tasks ORDER BY p;
 id |   p    
----+--------
  2 | low
  3 | medium
  1 | high
(3 rows)

SELECT * FROM tasks WHERE p > 'low' ORDER BY id;
 id |   p    
----+--------
  1 | high
  3 | medium
(2 rows)

SELECT MIN(p), MAX(p) FROM tasks;
 min | max  
-----+------
 low | high
(1 row)


# psql exit code: 0
```

TiDB:

```text
DROP TABLE IF EXISTS tasks;
NOTICE:  00000: table "tasks" does not exist, skipping
DROP TABLE
DROP TYPE IF EXISTS priority;
DROP TYPE
CREATE TYPE priority AS ENUM ('low', 'medium', 'high');
CREATE TYPE
CREATE TABLE tasks (id INT PRIMARY KEY, p priority);
CREATE TABLE
INSERT INTO tasks VALUES (1, 'high'), (2, 'low'), (3, 'medium');
INSERT 0 3
SELECT * FROM tasks ORDER BY p;
 id |   p    
----+--------
  1 | high
  2 | low
  3 | medium
(3 rows)

SELECT * FROM tasks WHERE p > 'low' ORDER BY id;
 id |   p    
----+--------
  3 | medium
(1 row)

SELECT MIN(p), MAX(p) FROM tasks;
 min  |  max   
------+--------
 high | medium
(1 row)


# psql exit code: 0
```

### Extra check: `DROP TYPE IF EXISTS` on a missing type

From the second run of Case 2 on, the type already exists, so this was run 3 times separately with a name that does not exist.

PostgreSQL:

```text
DROP TYPE IF EXISTS pgcompat_no_such_type;
NOTICE:  00000: type "pgcompat_no_such_type" does not exist, skipping
LOCATION:  does_not_exist_skipping, dropcmds.c:521
DROP TYPE
DROP TABLE IF EXISTS pgcompat_no_such_table;
NOTICE:  00000: table "pgcompat_no_such_table" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE

# psql exit code: 0
```

TiDB:

```text
DROP TYPE IF EXISTS pgcompat_no_such_type;
DROP TYPE
DROP TABLE IF EXISTS pgcompat_no_such_table;
NOTICE:  00000: table "pgcompat_no_such_table" does not exist, skipping
DROP TABLE

# psql exit code: 0
```

Reproduced on TiDB: 3 runs give the same output (apart from the "does not exist, skipping" NOTICE): `results/tidb/probe_droptype_20261203-173242.txt`, `results/tidb/probe_droptype_20261203-173245.txt`, `results/tidb/probe_droptype_20261203-173248.txt`

---

## Case 3: CHECK constraints and metadata

| Item | Content |
|---|---|
| Case | Case 3 |
| Run at | PostgreSQL 2026-12-03 16:59:32 JST (2026-12-03T07:59:32Z) / TiDB 2026-12-03 17:16:07 JST (2026-12-03T08:16:07Z) |
| Version | As in the environment section |
| Difference | Yes (how the constraints apply and their automatic names are the same. The metadata and the error detail fields differ) |
| Official docs | Constraint definition strings and how NOT NULL appears: general statement only. The "System catalogs and tooling" section says "The catalog surface is not identical to PostgreSQL." Error detail fields: not documented. Nothing names CHECK constraints, `pg_get_constraintdef`, `table_constraints`, `check_constraints` or `\d`. `pg_constraint` appears only in the context that queries can fail because of orphaned foreign key constraints |
| Notes | (1) Errors have no `SCHEMA NAME`, `TABLE NAME`, `CONSTRAINT NAME` or `LOCATION` fields. (2) None of `pg_get_constraintdef`, `\d` and `check_clause` has the `::numeric` cast. `pg_get_constraintdef` and `check_clause` also lack the outer parentheses that PostgreSQL adds. (3) `pg_constraint` has a NOT NULL row (contype `n`, name `products_id_not_null`). PostgreSQL 17 has none. The PostgreSQL 18 release notes include a change that records NOT NULL constraints in `pg_constraint`. (4) `table_constraints` and `check_constraints` have no NOT NULL rows. PostgreSQL 17 shows `2200_16404_1_not_null` as a CHECK, and `check_constraints` also shows `2200_16399_1_not_null` of the other table, tasks. `'products'::regclass` and `pg_get_constraintdef` worked on TiDB too, so they were not rewritten as a JOIN with `pg_class`. (5) What was checked: 2 INSERTs, violating only `price_positive` (id 1) and the unnamed `stock >= 0` (id 2). The composite constraint `price_or_stock`, violations by UPDATE and NULL handling were not tried. The `check_constraints` query looks at the whole schema, not only products, so the PostgreSQL output includes rows of the other table, tasks. TiDB does not list NOT NULL there, so it shows only the 3 rows of products |
| Reproduced | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE): `results/tidb/case3_check_20261203-171614.txt`, `results/tidb/case3_check_20261203-173125.txt`, `results/tidb/case3_check_20261203-173204.txt` |

The SQL run (`sql/case3_check.sql`):

```sql
DROP TABLE IF EXISTS products;
CREATE TABLE products (
  id    INT PRIMARY KEY,
  price NUMERIC(10,2) CONSTRAINT price_positive CHECK (price > 0),
  stock INT CHECK (stock >= 0),
  CONSTRAINT price_or_stock CHECK (price < 1000000 OR stock = 0)
);

-- 制約が効くか
INSERT INTO products VALUES (1, -1, 0);
INSERT INTO products VALUES (2, 10, -1);

-- メタデータの見え方
\d products

SELECT conname, contype, pg_get_constraintdef(oid)
FROM pg_constraint
WHERE conrelid = 'products'::regclass
ORDER BY conname;

SELECT constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'products'
ORDER BY constraint_name;

SELECT constraint_name, check_clause
FROM information_schema.check_constraints
WHERE constraint_schema = current_schema()
ORDER BY constraint_name;
```

PostgreSQL:

```text
DROP TABLE IF EXISTS products;
NOTICE:  00000: table "products" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE products (
  id    INT PRIMARY KEY,
  price NUMERIC(10,2) CONSTRAINT price_positive CHECK (price > 0),
  stock INT CHECK (stock >= 0),
  CONSTRAINT price_or_stock CHECK (price < 1000000 OR stock = 0)
);
CREATE TABLE
-- 制約が効くか
INSERT INTO products VALUES (1, -1, 0);
ERROR:  23514: new row for relation "products" violates check constraint "price_positive"
DETAIL:  Failing row contains (1, -1.00, 0).
SCHEMA NAME:  public
TABLE NAME:  products
CONSTRAINT NAME:  price_positive
LOCATION:  ExecConstraints, execMain.c:2090
INSERT INTO products VALUES (2, 10, -1);
ERROR:  23514: new row for relation "products" violates check constraint "products_stock_check"
DETAIL:  Failing row contains (2, 10.00, -1).
SCHEMA NAME:  public
TABLE NAME:  products
CONSTRAINT NAME:  products_stock_check
LOCATION:  ExecConstraints, execMain.c:2090
-- メタデータの見え方
\d products
                 Table "public.products"
 Column |     Type      | Collation | Nullable | Default 
--------+---------------+-----------+----------+---------
 id     | integer       |           | not null | 
 price  | numeric(10,2) |           |          | 
 stock  | integer       |           |          | 
Indexes:
    "products_pkey" PRIMARY KEY, btree (id)
Check constraints:
    "price_or_stock" CHECK (price < 1000000::numeric OR stock = 0)
    "price_positive" CHECK (price > 0::numeric)
    "products_stock_check" CHECK (stock >= 0)

SELECT conname, contype, pg_get_constraintdef(oid)
FROM pg_constraint
WHERE conrelid = 'products'::regclass
ORDER BY conname;
       conname        | contype |                 pg_get_constraintdef                  
----------------------+---------+-------------------------------------------------------
 price_or_stock       | c       | CHECK (((price < (1000000)::numeric) OR (stock = 0)))
 price_positive       | c       | CHECK ((price > (0)::numeric))
 products_pkey        | p       | PRIMARY KEY (id)
 products_stock_check | c       | CHECK ((stock >= 0))
(4 rows)

SELECT constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'products'
ORDER BY constraint_name;
    constraint_name    | constraint_type 
-----------------------+-----------------
 2200_16404_1_not_null | CHECK
 price_or_stock        | CHECK
 price_positive        | CHECK
 products_pkey         | PRIMARY KEY
 products_stock_check  | CHECK
(5 rows)

SELECT constraint_name, check_clause
FROM information_schema.check_constraints
WHERE constraint_schema = current_schema()
ORDER BY constraint_name;
    constraint_name    |                 check_clause                  
-----------------------+-----------------------------------------------
 2200_16399_1_not_null | id IS NOT NULL
 2200_16404_1_not_null | id IS NOT NULL
 price_or_stock        | ((price < (1000000)::numeric) OR (stock = 0))
 price_positive        | (price > (0)::numeric)
 products_stock_check  | (stock >= 0)
(5 rows)


# psql exit code: 0
```

TiDB:

```text
DROP TABLE IF EXISTS products;
NOTICE:  00000: table "products" does not exist, skipping
DROP TABLE
CREATE TABLE products (
  id    INT PRIMARY KEY,
  price NUMERIC(10,2) CONSTRAINT price_positive CHECK (price > 0),
  stock INT CHECK (stock >= 0),
  CONSTRAINT price_or_stock CHECK (price < 1000000 OR stock = 0)
);
CREATE TABLE
-- 制約が効くか
INSERT INTO products VALUES (1, -1, 0);
ERROR:  23514: new row for relation "products" violates check constraint "price_positive"
DETAIL:  Failing row contains (1, -1.00, 0).
INSERT INTO products VALUES (2, 10, -1);
ERROR:  23514: new row for relation "products" violates check constraint "products_stock_check"
DETAIL:  Failing row contains (2, 10.00, -1).
-- メタデータの見え方
\d products
                 Table "public.products"
 Column |     Type      | Collation | Nullable | Default 
--------+---------------+-----------+----------+---------
 id     | integer       |           | not null | 
 price  | numeric(10,2) |           |          | 
 stock  | integer       |           |          | 
Indexes:
    "products_pkey" PRIMARY KEY, btree (id)
Check constraints:
    "price_or_stock" CHECK (price < 1000000 OR stock = 0)
    "price_positive" CHECK (price > 0)
    "products_stock_check" CHECK (stock >= 0)

SELECT conname, contype, pg_get_constraintdef(oid)
FROM pg_constraint
WHERE conrelid = 'products'::regclass
ORDER BY conname;
       conname        | contype |         pg_get_constraintdef         
----------------------+---------+--------------------------------------
 price_or_stock       | c       | CHECK (price < 1000000 OR stock = 0)
 price_positive       | c       | CHECK (price > 0)
 products_id_not_null | n       | NOT NULL
 products_pkey        | p       | PRIMARY KEY (id)
 products_stock_check | c       | CHECK (stock >= 0)
(5 rows)

SELECT constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'products'
ORDER BY constraint_name;
   constraint_name    | constraint_type 
----------------------+-----------------
 price_or_stock       | CHECK
 price_positive       | CHECK
 products_pkey        | PRIMARY KEY
 products_stock_check | CHECK
(4 rows)

SELECT constraint_name, check_clause
FROM information_schema.check_constraints
WHERE constraint_schema = current_schema()
ORDER BY constraint_name;
   constraint_name    |         check_clause         
----------------------+------------------------------
 price_or_stock       | price < 1000000 OR stock = 0
 price_positive       | price > 0
 products_stock_check | stock >= 0
(3 rows)


# psql exit code: 0
```

---

## Case 4: SERIALIZABLE downgrade

| Item | Content |
|---|---|
| Case | Case 4 |
| Run at | PostgreSQL 2026-12-03 16:59:33 JST (2026-12-03T07:59:33Z) / TiDB 2026-12-03 17:16:15 JST (2026-12-03T08:16:15Z) |
| Version | As in the environment section |
| Difference | Yes |
| Official docs | Documented specifically (the downgrade and the warning): "If you request `SERIALIZABLE` over the PostgreSQL wire protocol, the transaction is downgraded to `REPEATABLE READ` and a warning is returned." The transactions page also describes the downgrade (it does not mention the warning). The wording of the warning, which statements give it, and how `SET SESSION CHARACTERISTICS` is handled are not documented |
| Notes | The warning appears for both `BEGIN ISOLATION LEVEL SERIALIZABLE` and `SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL SERIALIZABLE`. It does not appear for a `BEGIN` after the SET. `default_transaction_isolation` also becomes `repeatable read` |
| Reproduced | 3 runs give the same output: `results/tidb/case4_serializable_20261203-171619.txt`, `results/tidb/case4_serializable_20261203-173130.txt`, `results/tidb/case4_serializable_20261203-173208.txt` |

The SQL run (`sql/case4_serializable.sql`):

```sql
BEGIN ISOLATION LEVEL SERIALIZABLE;
SHOW transaction_isolation;
COMMIT;

SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL SERIALIZABLE;
SHOW default_transaction_isolation;
BEGIN;
SHOW transaction_isolation;
COMMIT;
```

PostgreSQL:

```text
BEGIN ISOLATION LEVEL SERIALIZABLE;
BEGIN
SHOW transaction_isolation;
 transaction_isolation 
-----------------------
 serializable
(1 row)

COMMIT;
COMMIT
SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL SERIALIZABLE;
SET
SHOW default_transaction_isolation;
 default_transaction_isolation 
-------------------------------
 serializable
(1 row)

BEGIN;
BEGIN
SHOW transaction_isolation;
 transaction_isolation 
-----------------------
 serializable
(1 row)

COMMIT;
COMMIT

# psql exit code: 0
```

TiDB:

```text
BEGIN ISOLATION LEVEL SERIALIZABLE;
WARNING:  01000: SERIALIZABLE has been downgraded to REPEATABLE READ
BEGIN
SHOW transaction_isolation;
 transaction_isolation 
-----------------------
 repeatable read
(1 row)

COMMIT;
COMMIT
SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL SERIALIZABLE;
WARNING:  01000: SERIALIZABLE has been downgraded to REPEATABLE READ
SET
SHOW default_transaction_isolation;
 default_transaction_isolation 
-------------------------------
 repeatable read
(1 row)

BEGIN;
BEGIN
SHOW transaction_isolation;
 transaction_isolation 
-----------------------
 repeatable read
(1 row)

COMMIT;
COMMIT

# psql exit code: 0
```

---

## Case 5: write skew

Setup (run before each run; below is the output of TiDB run 1):

```text
DROP TABLE IF EXISTS doctors;
NOTICE:  00000: table "doctors" does not exist, skipping
DROP TABLE
CREATE TABLE doctors (name TEXT PRIMARY KEY, on_call BOOLEAN NOT NULL);
CREATE TABLE
INSERT INTO doctors VALUES ('alice', true), ('bob', true);
INSERT 0 2

# psql exit code: 0
```

### 5-a / 5-c: SERIALIZABLE

| Item | Content |
|---|---|
| Case | 5-a (PostgreSQL), 5-c (TiDB) |
| Run at | PostgreSQL 2026-12-03 17:00:29 JST (2026-12-03T08:00:29Z) / TiDB 2026-12-03 17:16:38 JST (2026-12-03T08:16:38Z) |
| Difference | Yes |
| Official docs | Documented specifically. The docs say SSI is not provided and SERIALIZABLE is downgraded to REPEATABLE READ. They do not use the term write skew or say that it happens |
| Notes | TiDB gave a warning at each BEGIN, both committed, and nobody was left on call. On PostgreSQL, B's COMMIT gave `40001` |
| Reproduced | 3 runs match in the SQL, output and waiting of every step: `results/tidb/case5_S_run1_20261203-171638.txt`, `results/tidb/case5_S_run2_20261203-171647.txt`, `results/tidb/case5_S_run3_20261203-171655.txt` |

PostgreSQL:

```text
## case5 / SERIALIZABLE  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.660s, done   0.662s]
        | BEGIN ISOLATION LEVEL SERIALIZABLE;
        | BEGIN
step  2 B  [sent   0.662s, done   0.664s]
        | BEGIN ISOLATION LEVEL SERIALIZABLE;
        | BEGIN
step  3 A  [sent   0.664s, done   0.667s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  4 B  [sent   0.667s, done   0.670s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  5 A  [sent   0.670s, done   0.672s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 B  [sent   0.672s, done   0.675s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step  7 A  [sent   0.675s, done   0.678s]
        | COMMIT;
        | COMMIT
step  8 B  [sent   0.678s, done   0.680s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to read/write dependencies among transactions
        | DETAIL:  Reason code: Canceled on identification as a pivot, during commit attempt.
        | HINT:  The transaction might succeed if retried.
        | LOCATION:  PreCommit_CheckForSerializationFailure, predicate.c:4713
step  9 A  [sent   0.680s, done   0.682s]
        | SELECT * FROM doctors;
        |  name  | on_call 
        | -------+---------
        |  bob   | t
        |  alice | f
        | (2 rows)
        |
```

TiDB:

```text
## case5 / SERIALIZABLE  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   3.032s, done   3.345s]
        | BEGIN ISOLATION LEVEL SERIALIZABLE;
        | WARNING:  01000: SERIALIZABLE has been downgraded to REPEATABLE READ
        | BEGIN
step  2 B  [sent   3.345s, done   3.570s]
        | BEGIN ISOLATION LEVEL SERIALIZABLE;
        | WARNING:  01000: SERIALIZABLE has been downgraded to REPEATABLE READ
        | BEGIN
step  3 A  [sent   3.570s, done   3.828s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  4 B  [sent   3.828s, done   4.145s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  5 A  [sent   4.145s, done   4.463s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 B  [sent   4.463s, done   4.690s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step  7 A  [sent   4.690s, done   4.945s]
        | COMMIT;
        | COMMIT
step  8 B  [sent   4.945s, done   5.266s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   5.266s, done   5.576s]
        | SELECT * FROM doctors;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | f
        | (2 rows)
        |
```

### 5-b / 5-d: REPEATABLE READ

| Item | Content |
|---|---|
| Case | 5-b (PostgreSQL), 5-d (TiDB) |
| Run at | PostgreSQL 2026-12-03 17:00:31 JST (2026-12-03T08:00:31Z) / TiDB 2026-12-03 17:17:10 JST (2026-12-03T08:17:10Z) |
| Difference | None (both commit, nobody on call) |
| Official docs | N/A |
| Notes | None |
| Reproduced | 3 runs match in the SQL, output and waiting of every step: `results/tidb/case5_RR_run1_20261203-171710.txt`, `results/tidb/case5_RR_run2_20261203-171719.txt`, `results/tidb/case5_RR_run3_20261203-171728.txt` |

PostgreSQL:

```text
## case5 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.686s, done   0.694s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.695s, done   0.700s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.700s, done   0.704s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  4 B  [sent   0.705s, done   0.709s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  5 A  [sent   0.709s, done   0.717s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 B  [sent   0.717s, done   0.722s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step  7 A  [sent   0.722s, done   0.729s]
        | COMMIT;
        | COMMIT
step  8 B  [sent   0.729s, done   0.734s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   0.734s, done   0.737s]
        | SELECT * FROM doctors;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | f
        | (2 rows)
        |
```

TiDB:

```text
## case5 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   2.610s, done   2.933s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.933s, done   3.157s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.157s, done   3.414s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  4 B  [sent   3.414s, done   3.735s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  5 A  [sent   3.735s, done   3.952s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 B  [sent   3.952s, done   4.173s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step  7 A  [sent   4.173s, done   4.537s]
        | COMMIT;
        | COMMIT
step  8 B  [sent   4.537s, done   4.845s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   4.845s, done   5.115s]
        | SELECT * FROM doctors;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | f
        | (2 rows)
        |
```

---

## Case 6: `SELECT ... FOR UPDATE`

The setup is the same as Case 5.

### 6-a / 6-c: REPEATABLE READ

| Item | Content |
|---|---|
| Case | 6-a (PostgreSQL), 6-c (TiDB) |
| Run at | PostgreSQL 2026-12-03 17:00:39 JST (2026-12-03T08:00:39Z) / TiDB 2026-12-03 17:17:41 JST (2026-12-03T08:17:41Z) |
| Difference | Yes |
| Official docs | General statement only. The "Transaction isolation" section of the compatibility page says "Explicit row locking or database constraints can protect specific invariants, but they do not provide PostgreSQL Serializable Snapshot Isolation (SSI) semantics." The term `FOR UPDATE`, what is returned after a lock wait, and where `40001` comes are not described anywhere in the compatibility page, the transactions page, the FAQ, the extensions page or the quick start |
| Notes | This differed both from PostgreSQL's `40001` and from what the brief predicted from the MySQL-compatible edition ("reads the latest data and returns only bob"). TiDB's step 4 waited until A's COMMIT and then returned two rows, alice and bob, without an error. alice is the row where A set on_call to false and committed. See the minimal repro section for details |
| Reproduced | 3 runs match in the SQL, output and waiting of every step: `results/tidb/case6_RR_run1_20261203-171741.txt`, `results/tidb/case6_RR_run2_20261203-171754.txt`, `results/tidb/case6_RR_run3_20261203-171808.txt` |

PostgreSQL:

```text
## case6 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.724s, done   0.727s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.727s, done   0.729s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.729s, done   0.733s]
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        |  name  
        | -------
        |  alice
        |  bob
        | (2 rows)
        | 
step  4 B  [sent   0.733s, done   5.748s]  WAITED (no reply within threshold)
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 A  [sent   5.740s, done   5.744s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   5.744s, done   5.748s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   5.749s, done   5.751s]
        | ROLLBACK;
        | ROLLBACK
```

TiDB:

```text
## case6 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   2.424s, done   2.743s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.743s, done   2.945s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.945s, done   3.260s]
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        |  name  
        | -------
        |  alice
        |  bob
        | (2 rows)
        | 
step  4 B  [sent   3.260s, done   8.828s]  WAITED (no reply within threshold)
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        |  name  
        | -------
        |  alice
        |  bob
        | (2 rows)
        | 
step  5 A  [sent   8.266s, done   8.512s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   8.512s, done   8.828s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   8.828s, done   9.143s]
        | ROLLBACK;
        | ROLLBACK
```

### 6-b / 6-d: READ COMMITTED

| Item | Content |
|---|---|
| Case | 6-b (PostgreSQL), 6-d (TiDB) |
| Run at | PostgreSQL 2026-12-03 17:00:46 JST (2026-12-03T08:00:46Z) / TiDB 2026-12-03 17:18:21 JST (2026-12-03T08:18:21Z) |
| Difference | None (step 4 waits, then returns one row, bob) |
| Official docs | N/A |
| Notes | None |
| Reproduced | 3 runs match in the SQL, output and waiting of every step: `results/tidb/case6_RC_run1_20261203-171821.txt`, `results/tidb/case6_RC_run2_20261203-171834.txt`, `results/tidb/case6_RC_run3_20261203-171847.txt` |

PostgreSQL:

```text
## case6 / READ COMMITTED  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.566s, done   0.568s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   0.568s, done   0.570s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   0.570s, done   0.572s]
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        |  name  
        | -------
        |  alice
        |  bob
        | (2 rows)
        | 
step  4 B  [sent   0.572s, done   5.581s]  WAITED (no reply within threshold)
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        |  name 
        | ------
        |  bob
        | (1 row)
        | 
step  5 A  [sent   5.573s, done   5.578s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   5.578s, done   5.581s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   5.581s, done   5.584s]
        | ROLLBACK;
        | ROLLBACK
```

TiDB:

```text
## case6 / READ COMMITTED  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   2.310s, done   2.575s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.575s, done   2.798s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   2.798s, done   3.004s]
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        |  name  
        | -------
        |  alice
        |  bob
        | (2 rows)
        | 
step  4 B  [sent   3.004s, done   8.502s]  WAITED (no reply within threshold)
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        |  name 
        | ------
        |  bob
        | (1 row)
        | 
step  5 A  [sent   8.011s, done   8.253s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   8.253s, done   8.502s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   8.502s, done   8.814s]
        | ROLLBACK;
        | ROLLBACK
```

---

## Case 7: concurrent updates of the same row

Setup (run before each run; below is the output of TiDB run 1):

```text
DROP TABLE IF EXISTS accounts;
NOTICE:  00000: table "accounts" does not exist, skipping
DROP TABLE
CREATE TABLE accounts (id INT PRIMARY KEY, balance INT NOT NULL);
CREATE TABLE
INSERT INTO accounts VALUES (1, 100);
INSERT 0 1

# psql exit code: 0
```

Step 8 records the result of step 6, then sends `COMMIT;` if step 6 had no error and `ROLLBACK;` if it had one.

### 7-a / 7-c: REPEATABLE READ

| Item | Content |
|---|---|
| Case | 7-a (PostgreSQL), 7-c (TiDB) |
| Run at | 7-1: PostgreSQL 2026-12-03 17:00:53 JST (2026-12-03T08:00:53Z) / TiDB 2026-12-03 17:19:01 JST (2026-12-03T08:19:01Z). 7-2: PostgreSQL 2026-12-03 17:01:08 JST (2026-12-03T08:01:08Z) / TiDB 2026-12-03 17:20:23 JST (2026-12-03T08:20:23Z) |
| Difference | Yes (the final value is the same, 90. The statement that raises the error differs) |
| Official docs | Not documented. `40001`, conflicts, retries and the behavior of concurrent updates are described neither on the compatibility page nor on the transactions page |
| Notes | The SQLSTATE is `40001` on both, and the message is the same, `could not serialize access due to concurrent update`. PostgreSQL returns it at the UPDATE of step 6. TiDB lets step 6 through with `UPDATE 1` and returns it at the COMMIT of step 8. B's update is not applied because the COMMIT fails, and no lost update happened |
| Reproduced | 7-1: 3 runs match in the SQL, output and waiting of every step: `results/tidb/case7-1_RR_run1_20261203-171901.txt`, `results/tidb/case7-1_RR_run2_20261203-171914.txt`, `results/tidb/case7-1_RR_run3_20261203-171928.txt`. 7-2: 3 runs match in the SQL, output and waiting of every step: `results/tidb/case7-2_RR_run1_20261203-172023.txt`, `results/tidb/case7-2_RR_run2_20261203-172036.txt`, `results/tidb/case7-2_RR_run3_20261203-172050.txt` |

7-1 PostgreSQL:

```text
## case7-1 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.634s, done   0.636s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.636s, done   0.637s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.637s, done   0.640s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   0.640s, done   0.643s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   0.643s, done   0.645s]
        | UPDATE accounts SET balance = 90 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   0.645s, done   5.657s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = 80 WHERE id = 1;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecUpdate, nodeModifyTable.c:2423
step  7 A  [sent   5.647s, done   5.657s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   5.657s, done   5.662s]
        | ROLLBACK;
        | ROLLBACK
step  9 A  [sent   5.663s, done   5.665s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       90
        | (1 row)
        |
```

7-1 TiDB:

```text
## case7-1 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   2.510s, done   2.818s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.818s, done   3.138s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.138s, done   3.470s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   3.470s, done   3.686s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   3.686s, done   3.940s]
        | UPDATE accounts SET balance = 90 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   3.940s, done   9.224s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = 80 WHERE id = 1;
        | UPDATE 1
step  7 A  [sent   8.944s, done   9.223s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   9.224s, done   9.547s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  9 A  [sent   9.547s, done   9.868s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       90
        | (1 row)
        |
```

7-2 PostgreSQL:

```text
## case7-2 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.637s, done   0.639s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.639s, done   0.641s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.642s, done   0.645s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   0.645s, done   0.654s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   0.654s, done   0.657s]
        | UPDATE accounts SET balance = balance - 10 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   0.657s, done   5.673s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = balance - 20 WHERE id = 1;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecUpdate, nodeModifyTable.c:2423
step  7 A  [sent   5.658s, done   5.673s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   5.673s, done   5.676s]
        | ROLLBACK;
        | ROLLBACK
step  9 A  [sent   5.676s, done   5.679s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       90
        | (1 row)
        |
```

7-2 TiDB:

```text
## case7-2 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   2.605s, done   2.947s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.947s, done   3.171s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.171s, done   3.424s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   3.424s, done   3.685s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   3.685s, done   4.065s]
        | UPDATE accounts SET balance = balance - 10 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   4.065s, done   9.297s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = balance - 20 WHERE id = 1;
        | UPDATE 1
step  7 A  [sent   9.066s, done   9.289s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   9.297s, done   9.509s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  9 A  [sent   9.509s, done   9.726s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       90
        | (1 row)
        |
```

### 7-b / 7-d: READ COMMITTED

| Item | Content |
|---|---|
| Case | 7-b (PostgreSQL), 7-d (TiDB) |
| Run at | 7-1: PostgreSQL 2026-12-03 17:01:01 JST (2026-12-03T08:01:01Z) / TiDB 2026-12-03 17:19:42 JST (2026-12-03T08:19:42Z). 7-2: PostgreSQL 2026-12-03 17:01:16 JST (2026-12-03T08:01:16Z) / TiDB 2026-12-03 17:21:04 JST (2026-12-03T08:21:04Z) |
| Difference | None (80 for 7-1, 70 for 7-2) |
| Official docs | N/A |
| Notes | None |
| Reproduced | 7-1: 3 runs match in the SQL, output and waiting of every step: `results/tidb/case7-1_RC_run1_20261203-171942.txt`, `results/tidb/case7-1_RC_run2_20261203-171956.txt`, `results/tidb/case7-1_RC_run3_20261203-172009.txt`. 7-2: 3 runs match in the SQL, output and waiting of every step: `results/tidb/case7-2_RC_run1_20261203-172104.txt`, `results/tidb/case7-2_RC_run2_20261203-172117.txt`, `results/tidb/case7-2_RC_run3_20261203-172130.txt` |

7-1 PostgreSQL:

```text
## case7-1 / READ COMMITTED  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.621s, done   0.623s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   0.623s, done   0.626s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   0.626s, done   0.629s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   0.629s, done   0.632s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   0.632s, done   0.635s]
        | UPDATE accounts SET balance = 90 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   0.635s, done   5.651s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = 80 WHERE id = 1;
        | UPDATE 1
step  7 A  [sent   5.644s, done   5.650s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   5.651s, done   5.655s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   5.655s, done   5.658s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       80
        | (1 row)
        |
```

7-1 TiDB:

```text
## case7-1 / READ COMMITTED  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   2.366s, done   2.636s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.636s, done   2.946s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   2.946s, done   3.155s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   3.155s, done   3.370s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   3.370s, done   3.580s]
        | UPDATE accounts SET balance = 90 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   3.580s, done   8.882s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = 80 WHERE id = 1;
        | UPDATE 1
step  7 A  [sent   8.583s, done   8.883s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   8.883s, done   9.192s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   9.192s, done   9.518s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       80
        | (1 row)
        |
```

7-2 PostgreSQL:

```text
## case7-2 / READ COMMITTED  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.558s, done   0.561s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   0.561s, done   0.564s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   0.564s, done   0.567s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   0.567s, done   0.570s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   0.570s, done   0.573s]
        | UPDATE accounts SET balance = balance - 10 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   0.573s, done   5.585s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = balance - 20 WHERE id = 1;
        | UPDATE 1
step  7 A  [sent   5.579s, done   5.585s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   5.585s, done   5.588s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   5.588s, done   5.591s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       70
        | (1 row)
        |
```

7-2 TiDB:

```text
## case7-2 / READ COMMITTED  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   2.310s, done   2.652s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.652s, done   2.918s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   2.918s, done   3.139s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   3.140s, done   3.453s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   3.453s, done   3.775s]
        | UPDATE accounts SET balance = balance - 10 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   3.775s, done   9.044s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = balance - 20 WHERE id = 1;
        | UPDATE 1
step  7 A  [sent   8.790s, done   9.043s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   9.044s, done   9.264s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   9.264s, done   9.531s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       70
        | (1 row)
        |
```

---

## Case 8: the warning when SERIALIZABLE is requested in JDBC

| Item | Content |
|---|---|
| Case | Case 8 |
| Run at | PostgreSQL 2026-12-03 17:12:48 JST (2026-12-03T08:12:48Z) / TiDB 2026-12-03 17:22:06 JST (2026-12-03T08:22:06Z) |
| Driver | pgJDBC 42.7.15 (`java/lib/postgresql-42.7.15.jar`), OpenJDK 21.0.13.1 |
| Difference | Yes |
| Official docs | Documented specifically (a warning is returned). JDBC and `SQLWarning` are not mentioned |
| Notes | The warning is put on the Connection right after `setTransactionIsolation`. It is not on the Statement. `SHOW transaction_isolation` and `getTransactionIsolation()` both return REPEATABLE READ, so the driver does not keep the value SERIALIZABLE. An app that looks at `getWarnings()` or `getTransactionIsolation()` can notice the downgrade |
| Reproduced | 3 runs give the same output: `results/tidb/case8_isowarn_20261203-172206.txt`, `results/tidb/case8_isowarn_20261203-173146.txt`, `results/tidb/case8_isowarn_20261203-173223.txt` |

The code run: `java/IsoWarn.java` (as in the brief)

```java
import java.sql.*;

public class IsoWarn {
    public static void main(String[] args) throws Exception {
        String url  = System.getenv("JDBC_URL");
        String user = System.getenv("DB_USER");
        String pass = System.getenv("DB_PASS");
        try (Connection c = DriverManager.getConnection(url, user, pass)) {
            c.setAutoCommit(false);
            c.setTransactionIsolation(Connection.TRANSACTION_SERIALIZABLE);
            printWarnings("connection(after setTransactionIsolation)", c.getWarnings());
            c.clearWarnings();

            try (Statement s = c.createStatement()) {
                s.execute("SELECT 1");
                printWarnings("statement(SELECT 1)", s.getWarnings());
                try (ResultSet rs = s.executeQuery("SHOW transaction_isolation")) {
                    rs.next();
                    System.out.println("SHOW transaction_isolation = " + rs.getString(1));
                }
            }
            printWarnings("connection(after first statement)", c.getWarnings());
            System.out.println("getTransactionIsolation() = " + c.getTransactionIsolation()
                    + " (8=SERIALIZABLE, 4=REPEATABLE_READ, 2=READ_COMMITTED)");
            c.commit();
        }
    }

    static void printWarnings(String where, SQLWarning w) {
        if (w == null) {
            System.out.println(where + ": no warnings");
            return;
        }
        for (; w != null; w = w.getNextWarning()) {
            System.out.println(where + ": [" + w.getSQLState() + "] " + w.getMessage());
        }
    }
}
```

PostgreSQL:

```text
openjdk version "21.0.13.1" 2026-11-17 LTS
OpenJDK Runtime Environment Temurin-21.0.13.1+2 (build 21.0.13.1+2-LTS)
OpenJDK 64-Bit Server VM Temurin-21.0.13.1+2 (build 21.0.13.1+2-LTS, mixed mode, sharing)
connection(after setTransactionIsolation): no warnings
statement(SELECT 1): no warnings
SHOW transaction_isolation = serializable
connection(after first statement): no warnings
getTransactionIsolation() = 8 (8=SERIALIZABLE, 4=REPEATABLE_READ, 2=READ_COMMITTED)

# exit code: 0
```

TiDB:

```text
openjdk version "<ip>" 2026-11-17 LTS
OpenJDK Runtime Environment Temurin-<ip>+2 (build <ip>+2-LTS)
OpenJDK 64-Bit Server VM Temurin-<ip>+2 (build <ip>+2-LTS, mixed mode, sharing)
connection(after setTransactionIsolation): [01000] SERIALIZABLE has been downgraded to REPEATABLE READ
statement(SELECT 1): no warnings
SHOW transaction_isolation = repeatable read
connection(after first statement): no warnings
getTransactionIsolation() = 4 (8=SERIALIZABLE, 4=REPEATABLE_READ, 2=READ_COMMITTED)

# exit code: 0
```

---

## Minimal repro: FOR UPDATE in REPEATABLE READ returns an old value, and COMMIT gives 40001

A reduced form of Case 6-c. The scenarios are `mr-forupdate`, `mr-forupdate-nowrite` and `case6-detail` in `harness/scenarios.py`. Each was run 3 times on PostgreSQL and on TiDB.

### The minimal SQL to reproduce it

Setup:

```sql
DROP TABLE IF EXISTS t_lock;
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
INSERT INTO t_lock VALUES (1, 0);
```

| Step | Session A | Session B |
|---|---|---|
| 1 | `BEGIN ISOLATION LEVEL REPEATABLE READ;` | |
| 2 | | `BEGIN ISOLATION LEVEL REPEATABLE READ;` |
| 3 | `UPDATE t_lock SET v = 1 WHERE id = 1;` | |
| 4 | | `SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;` (waits) |
| 5 | `COMMIT;` | |
| 6 | | (records the result of step 4) |
| 7 | | `SELECT id, v FROM t_lock;` |
| 8 | | `UPDATE t_lock SET v = v + 10 WHERE id = 1;` |
| 9 | | `COMMIT;` if step 8 had no error, `ROLLBACK;` if it had one |
| 10 | `SELECT id, v FROM t_lock;` | |

### Results

| | PostgreSQL | TiDB |
|---|---|---|
| Step 4 | Waits until A's COMMIT, then `40001` | Waits until A's COMMIT, then returns `(1, 0)` without an error. The latest committed value at this point is `v = 1`, which does not meet the condition `v = 0` |
| Step 7 | `25P02` (the transaction is aborted) | `(1, 0)` |
| Step 8 | `25P02` | `UPDATE 1` |
| Step 9 | ROLLBACK | COMMIT gives `40001: could not serialize access due to concurrent update` |
| Step 10 | `(1, 1)` | `(1, 1)` |

In READ COMMITTED, on both, step 4 waits and then returns 0 rows, B's COMMIT succeeds, and the final value is 11.

Reproduced on TiDB: 3 runs match in the SQL, output and waiting of every step: `results/tidb/mr-forupdate_RR_run1_20261203-172641.txt`, `results/tidb/mr-forupdate_RR_run2_20261203-172655.txt`, `results/tidb/mr-forupdate_RR_run3_20261203-172708.txt`

Reproduced on PostgreSQL: 3 runs match in the SQL, output and waiting of every step: `results/pg17/mr-forupdate_RR_run1_20261203-172427.txt`, `results/pg17/mr-forupdate_RR_run2_20261203-172434.txt`, `results/pg17/mr-forupdate_RR_run3_20261203-172442.txt`

PostgreSQL (REPEATABLE READ):

```text
## mr-forupdate / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   0.606s, done   0.608s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.608s, done   0.611s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.611s, done   0.614s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.614s, done   5.630s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 A  [sent   5.624s, done   5.630s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   5.630s, done   5.634s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  8 B  [sent   5.634s, done   5.636s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  9 B  [sent   5.636s, done   5.638s]
        | ROLLBACK;
        | ROLLBACK
step 10 A  [sent   5.638s, done   5.642s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB (REPEATABLE READ):

```text
## mr-forupdate / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   2.426s, done   2.657s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.657s, done   2.966s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.966s, done   3.177s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.177s, done   8.441s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   8.181s, done   8.441s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.441s, done   8.727s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   8.727s, done   9.056s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1;
        | UPDATE 1
step  9 B  [sent   9.056s, done   9.376s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 10 A  [sent   9.376s, done   9.696s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

PostgreSQL (READ COMMITTED):

```text
## mr-forupdate / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   0.723s, done   0.725s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   0.725s, done   0.728s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   0.728s, done   0.731s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.731s, done   5.746s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 A  [sent   5.739s, done   5.746s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   5.746s, done   5.748s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  8 B  [sent   5.748s, done   5.751s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1;
        | UPDATE 1
step  9 B  [sent   5.751s, done   5.753s]
        | COMMIT;
        | COMMIT
step 10 A  [sent   5.753s, done   5.755s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        |
```

TiDB (READ COMMITTED):

```text
## mr-forupdate / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   2.215s, done   2.475s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.475s, done   2.797s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   2.797s, done   3.121s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.121s, done   8.387s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 A  [sent   8.132s, done   8.387s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.387s, done   8.615s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  8 B  [sent   8.615s, done   8.875s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1;
        | UPDATE 1
step  9 B  [sent   8.875s, done   9.197s]
        | COMMIT;
        | COMMIT
step 10 A  [sent   9.197s, done   9.411s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        |
```

Reproduced on TiDB (READ COMMITTED): 3 runs match in the SQL, output and waiting of every step: `results/tidb/mr-forupdate_RC_run1_20261203-172722.txt`, `results/tidb/mr-forupdate_RC_run2_20261203-172736.txt`, `results/tidb/mr-forupdate_RC_run3_20261203-172749.txt`

### When B commits without writing anything (`mr-forupdate-nowrite`)

Steps 1 to 6 are as above, and B commits right after step 4. On TiDB, COMMIT gave `40001` even without a write.

PostgreSQL:

```text
## mr-forupdate-nowrite / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   0.727s, done   0.729s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.729s, done   0.731s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.731s, done   0.735s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.735s, done   5.754s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 A  [sent   5.747s, done   5.754s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   5.755s, done   5.757s]
        | ROLLBACK;
        | ROLLBACK
step  8 A  [sent   5.757s, done   5.761s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB:

```text
## mr-forupdate-nowrite / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   2.677s, done   2.936s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.936s, done   3.265s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.265s, done   3.582s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.582s, done   8.868s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   8.596s, done   8.868s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.868s, done   9.190s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  8 A  [sent   9.190s, done   9.436s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

Reproduced on TiDB: 3 runs match in the SQL, output and waiting of every step: `results/tidb/mr-forupdate-nowrite_RR_run1_20261203-172902.txt`, `results/tidb/mr-forupdate-nowrite_RR_run2_20261203-172915.txt`, `results/tidb/mr-forupdate-nowrite_RR_run3_20261203-172928.txt`

### In the form of Case 6, when B updates only a row that A did not update (`case6-detail`)

Showing on_call, a re-read without locks, an UPDATE that takes bob off call, and COMMIT were added to the steps of Case 6. TiDB's B reads on_call = t for both alice and bob at steps 4 and 8, and the UPDATE of bob at step 9 also succeeds, but the COMMIT at step 10 gives `40001`. The final state is alice f, bob t, and one doctor stays on call.

B updated only bob's row, which A did not update. However, B's FOR UPDATE at step 4 returned both alice and bob, so bob is also among the rows B locked. What the COMMIT conflicted with cannot be told from the error message. "The row of alice that B locked conflicted with A's update" is a hypothesis and was not checked. The control experiments of round 2 will separate the causes.

PostgreSQL (REPEATABLE READ):

```text
## case6-detail / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   0.546s, done   0.549s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.549s, done   0.551s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.551s, done   0.554s]
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  4 B  [sent   0.554s, done   5.570s]  WAITED (no reply within threshold)
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 A  [sent   5.560s, done   5.565s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   5.565s, done   5.570s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   5.570s, done   5.573s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  9 B  [sent   5.573s, done   5.576s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step 10 B  [sent   5.576s, done   5.579s]
        | ROLLBACK;
        | ROLLBACK
step 11 A  [sent   5.579s, done   5.581s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | t
        | (2 rows)
        |
```

TiDB (REPEATABLE READ):

```text
## case6-detail / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   2.488s, done   2.816s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.816s, done   3.116s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.116s, done   3.456s]
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  4 B  [sent   3.456s, done   9.054s]  WAITED (no reply within threshold)
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  5 A  [sent   8.468s, done   8.734s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   8.734s, done   9.054s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   9.054s, done   9.312s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  9 B  [sent   9.312s, done   9.519s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step 10 B  [sent   9.519s, done   9.847s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 11 A  [sent   9.847s, done  10.059s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | t
        | (2 rows)
        |
```

Reproduced on TiDB: 3 runs match in the SQL, output and waiting of every step: `results/tidb/case6-detail_RR_run1_20261203-172518.txt`, `results/tidb/case6-detail_RR_run2_20261203-172532.txt`, `results/tidb/case6-detail_RR_run3_20261203-172546.txt`

In READ COMMITTED, on both, step 4 waits and then returns only bob, and at step 8 alice is seen as f. Step 9 of this scenario is an unconditional UPDATE that takes bob off call without looking at what B read, so B's COMMIT succeeds and both become false (nobody on call). This zero comes from how the scenario is written and is the same on both databases. An app that decides by the number it read would see the result of step 4 (one person) and not take bob off call. In round 2, this is rebuilt to branch on what was read.

PostgreSQL (READ COMMITTED):

```text
## case6-detail / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   0.595s, done   0.597s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   0.597s, done   0.600s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   0.600s, done   0.603s]
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  4 B  [sent   0.603s, done   5.613s]  WAITED (no reply within threshold)
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        |  name | on_call 
        | ------+---------
        |  bob  | t
        | (1 row)
        | 
step  5 A  [sent   5.605s, done   5.609s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   5.609s, done   5.613s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   5.613s, done   5.616s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | t
        | (2 rows)
        | 
step  9 B  [sent   5.616s, done   5.618s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step 10 B  [sent   5.618s, done   5.622s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   5.622s, done   5.625s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | f
        | (2 rows)
        |
```

TiDB (READ COMMITTED):

```text
## case6-detail / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   2.316s, done   2.532s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.532s, done   2.756s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   2.756s, done   2.977s]
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  4 B  [sent   2.977s, done   8.436s]  WAITED (no reply within threshold)
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        |  name | on_call 
        | ------+---------
        |  bob  | t
        | (1 row)
        | 
step  5 A  [sent   7.982s, done   8.212s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   8.213s, done   8.436s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   8.436s, done   8.746s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | t
        | (2 rows)
        | 
step  9 B  [sent   8.746s, done   9.075s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step 10 B  [sent   9.075s, done   9.394s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   9.394s, done   9.719s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | f
        | (2 rows)
        |
```

### What was checked in the official docs

- All sections of the PostgreSQL compatibility page (English and Japanese), the FAQ, the extensions page and the quick start were read and searched for `FOR UPDATE`, lock, 40001, serialization, conflict, optimistic, pessimistic and `tidb_txn_mode` (table D of `FACTCHECK.md`)
- The compatibility page was fetched again on 2026-12-03. `FOR UPDATE`, `40001` and serialization failure do not appear. On row locks, the SERIALIZABLE section only has a sentence to the effect that explicit row locks and database constraints can protect specific invariants but do not provide SSI semantics
- The transactions page (https://docs.pingcap.com/tidbcloud/pg-transactions-copy/ ) was read at the start of round 2 (the same day). It covers isolation levels, the failed state (ROLLBACK is needed), SAVEPOINT, READ ONLY, sequences and COPY, but not `FOR UPDATE`, `40001`, conflicts, retries, deadlocks or lock-wait timeouts
- On the PostgreSQL-compatible edition, `SHOW tidb_txn_mode` fails with `42704` (environment section)
- For reference, the pessimistic transaction page of MySQL-compatible TiDB says "For `SELECT FOR UPDATE` statements, a pessimistic lock is applied on the latest version of the committed data, instead of on the modified rows." (https://docs.pingcap.com/tidb/stable/pessimistic-transaction/ ). The PostgreSQL-compatible edition has no such statement. The value that step 4 returned here was not the latest committed value at the time the lock wait ended. Which version the lock is on was not checked

---

## Correction record

At the start of round 2 (2026-12-03), the findings of two external reviews were checked one by one against the logs and the official docs and fixed. The logs (`results/`) were not changed.

| Where | Before | After | Basis |
|---|---|---|---|
| Heading of `case6-detail` in the minimal repro | "When B wrote only another row that B did not lock" | "When B updates only a row that A did not update" | B's FOR UPDATE at step 4 returned both alice and bob. bob is also locked by B |
| Text of the same section | Could be read as saying COMMIT failed because of a conflict on alice's row | Written as a hypothesis, stating that it was not checked | The conflict decision itself was not observed |
| READ COMMITTED in the same section | Said only that both became false | Added that step 9 is an unconditional UPDATE that does not look at what was read, and that the zero comes from how the scenario is written | Step 9 of `case6_detail` in `harness/scenarios.py` |
| Notes of Case 3 | Did not say what was checked | Added (5) | `sql/case3_check.sql` has 2 INSERTs. `price_or_stock` is not violated. The `check_constraints` query looks at the whole schema |
| The "Official docs" column and the field in each case | Yes / Partly / No | Documented specifically / General statement only / Not documented / N/A | To separate general cautions from statements that name the behavior |
| Official docs of the Case 1 extra check | Only the sentence "the range is not enforced" | Added the data types page's sentence on explicit casts, and changed it to documented specifically | The "Type casts" section of the data types page |
| Official docs of Cases 6 and 7 | Judged from the compatibility page, the FAQ, the extensions page and the quick start | Judged after also reading the transactions page. Case 6 RR changed to general statement only | The transactions page, and the "Transaction isolation" section of the compatibility page |

The findings about the harness (it does not stop on errors in the setup SQL, it treats psql exiting as completion, it moves on after the collection timeout) were correct as to the code. The 62 two-session logs of round 1 (PostgreSQL 23, TiDB 39) were checked, and none has an ERROR in the setup SQL, `<psql exited>` or NOT COMPLETED. So the results above do not change. The harness will be fixed before the round 2 experiments.

After the audit of the round 4 deliverables (2026-12-04), the following were fixed. The logs were not changed.

| Where | Before | After | Basis |
|---|---|---|---|
| Official docs of "2 ENUM comparison operators, MIN/MAX" in the summary | General statement only (one sentence on sort order. Comparison and MIN/MAX are not described) | Documented specifically (comparison). MIN/MAX are not named | "For enum types, comparison and ordering use label text rather than declaration order." on the Limits and Constraints page, fetched after the round 3 audit. This document's classification had not been updated to match that page |
| Official docs of Case 2 | Comparison operators and MIN/MAX: general statement only | Comparison operators: documented specifically. Added the quote and the page URL | As above |
| The explanation of "Official docs" | Only the list of pages read | Added that the ENUM row was fixed to match the Limits and Constraints page | As above |
