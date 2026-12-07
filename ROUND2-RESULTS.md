# Results (round 2): PostgreSQL 17.12 and 18.7 and PostgreSQL-compatible TiDB Cloud Starter

**English** | [日本語](ROUND2-RESULTS.ja.md)

The record of the experiments run according to the round 2 brief. The format is the same as round 1's [RESULTS.md](RESULTS.md), and every log excerpt is embedded by script from the files in `results/`. The "3-run match" and "matches PostgreSQL 17" judgments were also checked by script at generation. The number of logs (3 for TiDB) and the exit code at the end of each log (the expected value for experiments that check a failure, 0 for the rest) are checked too. If any of them does not hold, generation stops, so every place where this document says that something matches has passed the check.

The list of differences and their severity is in [FINDINGS.md](FINDINGS.md), the impact seen from apps in [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.md), and the comparison with the official docs in the "Official docs" entry of each finding in FINDINGS.md.

After the audits of the round 2, round 3 and round 4 deliverables (all 2026-12-04), parts of this document were fixed and regenerated. The fixes are listed in "Correction record" at the end. Measurements added after the audits are in [ROUND3-RESULTS.md](ROUND3-RESULTS.md) and [ROUND4-RESULTS.md](ROUND4-RESULTS.md). The expected values (SQLSTATEs, rows, command tags, final states) of the main claims used in the article and the reports (No. 2, 11, 12, scenarios 1 and 3) are also checked by script there at generation.

## Environment

| Item | PostgreSQL 17 | PostgreSQL 18 | TiDB |
|---|---|---|---|
| `SELECT version()` | `PostgreSQL 17.12 (Debian 17.12-1.pgdg13+1) ...` | `PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5) ...` | `PostgreSQL 17.0 (TiDB Cloud Starter with PostgreSQL compatibility. 20261201-0dbe462)` |
| `server_version_num` | 170012 | 180007 | 170000 |
| Where | Docker `postgres:17.12` (local) | Docker `postgres:18.7` (`postgres@sha256:64c8b0d31e4ab6ea665e8426ea406a94bf52de3c05b3a4a8bf713704eefa9328`, local) | TiDB Cloud Starter (PostgreSQL Compatible), us-east-1. TLS with `sslmode=verify-full` |
| Runs | 1 | 1 | 3 |

- The `server_version_num` and `version()` at the time are recorded at the top of each log. The TiDB build was `20261201-0dbe462` in every round 2 log
- psql and pg_dump are from the `postgres:17.12` image. For the two-session experiments, two (or three) psql processes were started and statements were sent one at a time. A statement that did not return within 5 seconds was recorded as "WAITED", the run moved to the next step, and the result was collected later
- Java is `eclipse-temurin:21-jdk` (OpenJDK 21.0.13.1) with pgJDBC 42.7.15. The app uses Spring Boot 4.2.0, Hibernate 7.4.15 and Flyway 12.11.0
- In the TiDB logs, the host name, user name and password of the connection and strings in IPv4 form are replaced with `<redacted>` / `<ip>`. The `Java <ip>` in the Spring logs is the JDK version `21.0.13.1` hit by this redaction. The redaction rule was fixed after the audit, but existing logs were not rewritten

The PostgreSQL 18.7 environment (`results/pg18/env_20261203-181402.txt`):

```text
SELECT version(); SHOW server_version; SHOW default_transaction_isolation;
                                                      version                                                       
--------------------------------------------------------------------------------------------------------------------
 PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5) on x86_64-pc-linux-gnu, compiled by gcc (Debian 14.2.0-19) 14.2.0, 64-bit
(1 row)

        server_version         
-------------------------------
 18.7 (Debian 18.7-1.pgdg13+5)
(1 row)

 default_transaction_isolation 
-------------------------------
 read committed
(1 row)


# psql exit code: 0
```

## Summary

| Area | Experiment | Difference between PostgreSQL 17 and TiDB | FINDINGS |
|---|---|---|---|
| P0-1 | The round 1 cases on PostgreSQL 18.7 | PostgreSQL 18 differs from 17 only in the catalog rows of Case 3. The rest is the same as 17 | No. 25, 31 |
| P0-2 | All error fields (23505, 23503, 23502, 23514, 22001, 22003, 55P03, 40001, 40P01) | On table-constraint violations, the SCHEMA, TABLE, COLUMN and CONSTRAINT fields are empty. There is no LOCATION field. Some DETAILs are missing. 40001 comes at COMMIT. A different session receives 40P01 | No. 12, 16, 34, 35, 37 |
| P0-3 | What the app sees before COMMIT | In REPEATABLE READ, UPDATE and `FOR UPDATE` succeed and return old values, and COMMIT gives 40001 | No. 11, 12 |
| 3.2 | Control experiments, lock kinds, business patterns | In REPEATABLE READ, locking reads and UPDATEs succeed with snapshot values, ON CONFLICT DO UPDATE succeeds with the values of the committed row, and all of them get 40001 at COMMIT. Some combinations that succeed on PostgreSQL fail on TiDB. `FOR KEY SHARE` waits for updates of non-key columns. READ COMMITTED is the same apart from `FOR KEY SHARE` | No. 10 to 14 |
| 3.2 | Parallel experiments | Autocommit and READ COMMITTED are the same. In REPEATABLE READ, 40001 comes at COMMIT. The final values match the numbers of successes. The counts are not numbers to compare with PostgreSQL (see the parallel experiments section) | No. 12 |
| 5.1 | Errors in a transaction | The failed state, SAVEPOINT and JDBC's commit() are the same. COMMIT outside a transaction gives no WARNING | No. 38 |
| 5.2 | DDL that is accepted but has no effect | DEFERRABLE UNIQUE does not defer the check to the end of the statement or to COMMIT. EXCLUDE and OVERRIDING SYSTEM VALUE are syntax errors. Deferred foreign keys and statement-level triggers behave as on PostgreSQL (unlike what the official docs say). Row-level security gives the same results as PostgreSQL | No. 17, 22, 23, 33, 34, 40 |
| ② | Spring Boot app | Without a setting, Flyway stops. The 40001 at COMMIT is not retried with DataSourceTransactionManager. pgJDBC's constraint name is null | No. 15, 16, 21 |
| P1 | ENUM, types, numbers, date-times, identifiers, sessions, metadata, JDBC, pg_dump, sequences, advisory locks | Date-times without an offset are read as UTC, and timestamptz converted to a string is also UTC without an offset. The session of a JDBC connection is UTC. NUMERIC keeps about 29 significant digits and beyond that rounds or gives `22P02`. ENUM comparison and functions, `to_char` date-time patterns, `to_date`, CHAR padding, the `C` collation, the default timeouts, JDBC's `getPrimaryKeys` and others differ. Advisory locks, LISTEN/NOTIFY (same session), sequences (two sessions, a few rounds), `lock_timeout`, restoring a pg_dump into PostgreSQL and `ddl-auto=validate` are the same | No. 2 to 9, 18 to 20, 24, 26 to 30, 35, 41 to 44 |
| Stage 5 | Rerunning round 1's Cases 1 to 7 | The same as round 1. In Case 3, `check_constraints` has more rows, from the CHECK constraints of tables that were left in place | None |

---

## P0-1: the round 1 cases on PostgreSQL 18.7

Round 1's Cases 1 to 8 and the extra checks were run on PostgreSQL 18.7. The output was compared with PostgreSQL 17.12's, leaving out the LOCATION lines (the source line numbers differ between versions). Only Case 3 differed.

| Case | PostgreSQL 17 log | PostgreSQL 18 log | PostgreSQL 17 vs 18 |
|---|---|---|---|
| `case1_smallint` | [case1_smallint_20261203-165931.txt](results/pg17/case1_smallint_20261203-165931.txt) | [case1_smallint_20261203-181404.txt](results/pg18/case1_smallint_20261203-181404.txt) | The same apart from LOCATION lines (checked by script) |
| `probe_smallint` | [probe_smallint_20261203-173036.txt](results/pg17/probe_smallint_20261203-173036.txt) | [probe_smallint_20261203-181406.txt](results/pg18/probe_smallint_20261203-181406.txt) | The same apart from LOCATION lines (checked by script) |
| `probe_smallint2` | [probe_smallint2_20261203-173052.txt](results/pg17/probe_smallint2_20261203-173052.txt) | [probe_smallint2_20261203-181407.txt](results/pg18/probe_smallint2_20261203-181407.txt) | The same apart from LOCATION lines (checked by script) |
| `case2_enum` | [case2_enum_20261203-165932.txt](results/pg17/case2_enum_20261203-165932.txt) | [case2_enum_20261203-181409.txt](results/pg18/case2_enum_20261203-181409.txt) | The same apart from LOCATION lines (checked by script) |
| `probe_droptype` | [probe_droptype_20261203-173239.txt](results/pg17/probe_droptype_20261203-173239.txt) | [probe_droptype_20261203-181411.txt](results/pg18/probe_droptype_20261203-181411.txt) | The same apart from LOCATION lines (checked by script) |
| `case4_serializable` | [case4_serializable_20261203-165934.txt](results/pg17/case4_serializable_20261203-165934.txt) | [case4_serializable_20261203-181415.txt](results/pg18/case4_serializable_20261203-181415.txt) | The same apart from LOCATION lines (checked by script) |
| `case8_isowarn` | [case8_isowarn_20261203-171248.txt](results/pg17/case8_isowarn_20261203-171248.txt) | [case8_isowarn_20261203-181552.txt](results/pg18/case8_isowarn_20261203-181552.txt) | The same apart from LOCATION lines and the JDK version, which the round 1 runner printed in the body (checked by script) |
| `case5_S` | [case5_S_run1_20261203-170029.txt](results/pg17/case5_S_run1_20261203-170029.txt) | [case5_S_run1_20261203-181417.txt](results/pg18/case5_S_run1_20261203-181417.txt) | The same apart from LOCATION lines (checked by script) |
| `case5_RR` | [case5_RR_run1_20261203-170032.txt](results/pg17/case5_RR_run1_20261203-170032.txt) | [case5_RR_run1_20261203-181420.txt](results/pg18/case5_RR_run1_20261203-181420.txt) | The same apart from LOCATION lines (checked by script) |
| `case6_RR` | [case6_RR_run1_20261203-170039.txt](results/pg17/case6_RR_run1_20261203-170039.txt) | [case6_RR_run1_20261203-181428.txt](results/pg18/case6_RR_run1_20261203-181428.txt) | The same apart from LOCATION lines (checked by script) |
| `case6_RC` | [case6_RC_run1_20261203-170046.txt](results/pg17/case6_RC_run1_20261203-170046.txt) | [case6_RC_run1_20261203-181436.txt](results/pg18/case6_RC_run1_20261203-181436.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-1_RR` | [case7-1_RR_run1_20261203-170054.txt](results/pg17/case7-1_RR_run1_20261203-170054.txt) | [case7-1_RR_run1_20261203-181444.txt](results/pg18/case7-1_RR_run1_20261203-181444.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-1_RC` | [case7-1_RC_run1_20261203-170101.txt](results/pg17/case7-1_RC_run1_20261203-170101.txt) | [case7-1_RC_run1_20261203-181452.txt](results/pg18/case7-1_RC_run1_20261203-181452.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-2_RR` | [case7-2_RR_run1_20261203-170109.txt](results/pg17/case7-2_RR_run1_20261203-170109.txt) | [case7-2_RR_run1_20261203-181501.txt](results/pg18/case7-2_RR_run1_20261203-181501.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-2_RC` | [case7-2_RC_run1_20261203-170116.txt](results/pg17/case7-2_RC_run1_20261203-170116.txt) | [case7-2_RC_run1_20261203-181509.txt](results/pg18/case7-2_RC_run1_20261203-181509.txt) | The same apart from LOCATION lines (checked by script) |
| `case6-detail_RR` | [case6-detail_RR_run1_20261203-172344.txt](results/pg17/case6-detail_RR_run1_20261203-172344.txt) | [case6-detail_RR_run1_20261203-181517.txt](results/pg18/case6-detail_RR_run1_20261203-181517.txt) | The same apart from LOCATION lines (checked by script) |
| `case6-detail_RC` | [case6-detail_RC_run1_20261203-172406.txt](results/pg17/case6-detail_RC_run1_20261203-172406.txt) | [case6-detail_RC_run1_20261203-181525.txt](results/pg18/case6-detail_RC_run1_20261203-181525.txt) | The same apart from LOCATION lines (checked by script) |
| `mr-forupdate_RR` | [mr-forupdate_RR_run1_20261203-172427.txt](results/pg17/mr-forupdate_RR_run1_20261203-172427.txt) | [mr-forupdate_RR_run1_20261203-181533.txt](results/pg18/mr-forupdate_RR_run1_20261203-181533.txt) | The same apart from LOCATION lines (checked by script) |
| `mr-forupdate_RC` | [mr-forupdate_RC_run1_20261203-172449.txt](results/pg17/mr-forupdate_RC_run1_20261203-172449.txt) | [mr-forupdate_RC_run1_20261203-181541.txt](results/pg18/mr-forupdate_RC_run1_20261203-181541.txt) | The same apart from LOCATION lines (checked by script) |
| `mr-forupdate-nowrite_RR` | [mr-forupdate-nowrite_RR_run1_20261203-172834.txt](results/pg17/mr-forupdate-nowrite_RR_run1_20261203-172834.txt) | [mr-forupdate-nowrite_RR_run1_20261203-181549.txt](results/pg18/mr-forupdate-nowrite_RR_run1_20261203-181549.txt) | The same apart from LOCATION lines (checked by script) |
| `case3_check` | [case3_check_20261203-165933.txt](results/pg17/case3_check_20261203-165933.txt) | [case3_check_20261203-181413.txt](results/pg18/case3_check_20261203-181413.txt) | Different (below) |

In Case 3, PostgreSQL 18 records NOT NULL as a constraint. `pg_constraint` gets a row `products_id_not_null` (contype `n`, definition `NOT NULL id`), and the names of the NOT NULL rows in `information_schema` change from `2200_..._not_null` to the form `products_id_not_null`. TiDB has a row with the same name in `pg_constraint` (definition `NOT NULL`), but does not list NOT NULL rows in `information_schema`. TiDB's output for Case 3 is under Case 3 in [RESULTS.md](RESULTS.md).

PostgreSQL 18.7 ([case3_check_20261203-181413.txt](results/pg18/case3_check_20261203-181413.txt)):

```text
DROP TABLE IF EXISTS products;
NOTICE:  00000: table "products" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1519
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
LOCATION:  ExecConstraints, execMain.c:2092
INSERT INTO products VALUES (2, 10, -1);
ERROR:  23514: new row for relation "products" violates check constraint "products_stock_check"
DETAIL:  Failing row contains (2, 10.00, -1).
SCHEMA NAME:  public
TABLE NAME:  products
CONSTRAINT NAME:  products_stock_check
LOCATION:  ExecConstraints, execMain.c:2092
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
 products_id_not_null | n       | NOT NULL id
 products_pkey        | p       | PRIMARY KEY (id)
 products_stock_check | c       | CHECK ((stock >= 0))
(5 rows)

SELECT constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'products'
ORDER BY constraint_name;
   constraint_name    | constraint_type 
----------------------+-----------------
 price_or_stock       | CHECK
 price_positive       | CHECK
 products_id_not_null | CHECK
 products_pkey        | PRIMARY KEY
 products_stock_check | CHECK
(5 rows)

SELECT constraint_name, check_clause
FROM information_schema.check_constraints
WHERE constraint_schema = current_schema()
ORDER BY constraint_name;
     constraint_name     |                 check_clause                  
-------------------------+-----------------------------------------------
 price_or_stock          | ((price < (1000000)::numeric) OR (stock = 0))
 price_positive          | (price > (0)::numeric)
 products_id_not_null    | id IS NOT NULL
 products_stock_check    | (stock >= 0)
 t_smallint2_id_not_null | id IS NOT NULL
 tasks_id_not_null       | id IS NOT NULL
(6 rows)


# psql exit code: 0
```

---

## P0-2: all error fields

### `java/ErrFields.java`

For each SQLSTATE an app branches on, every item of pgJDBC's `getServerErrorMessage()` was printed.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:18:18 JST (2026-12-03T09:18:18Z) / PostgreSQL 18 2026-12-03 18:18:24 JST (2026-12-03T09:18:24Z) / TiDB 2026-12-03 18:18:30 JST (2026-12-03T09:18:30Z) |
| What was run | [java/ErrFields.java](java/ErrFields.java) |
| Reproduced on TiDB | 3 runs give the same output: `results/tidb/errfields_20261203-181908.txt`, `results/tidb/errfields_20261203-181947.txt`, `results/tidb/errfields_20261203-182028.txt` |
| PostgreSQL 18 | The only differences from PostgreSQL 17 are the source line numbers and function names (for a NOT NULL violation, `ExecConstraints` becomes `ReportNotNullViolationError`) and the process and transaction numbers in the deadlock DETAIL (not checked by script; compared by eye). Log: [errfields_20261203-181830.txt](results/pg18/errfields_20261203-181830.txt) |

PostgreSQL 17 ([errfields_20261203-181824.txt](results/pg17/errfields_20261203-181824.txt)):

```text
setup done

== 23505 primary key
  sql            : INSERT INTO ef_main (id, code, tag) VALUES (1, 'B', 't2')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23505
  getMessage()   : ERROR: duplicate key value violates unique constraint "ef_main_pkey"
                     Detail: Key (id)=(1) already exists.
  severity       : ERROR
  SQLState       : 23505
  message        : duplicate key value violates unique constraint "ef_main_pkey"
  detail         : Key (id)=(1) already exists.
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : (null)
  datatype       : (null)
  constraint     : ef_main_pkey
  file           : nbtinsert.c
  line           : 666
  routine        : _bt_check_unique
  internalQuery  : (null)
  internalPos    : 0

== 23505 named UNIQUE
  sql            : INSERT INTO ef_main (id, code, tag) VALUES (2, 'A', 't2')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23505
  getMessage()   : ERROR: duplicate key value violates unique constraint "ef_main_code_named"
                     Detail: Key (code)=(A) already exists.
  severity       : ERROR
  SQLState       : 23505
  message        : duplicate key value violates unique constraint "ef_main_code_named"
  detail         : Key (code)=(A) already exists.
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : (null)
  datatype       : (null)
  constraint     : ef_main_code_named
  file           : nbtinsert.c
  line           : 666
  routine        : _bt_check_unique
  internalQuery  : (null)
  internalPos    : 0

== 23505 unnamed UNIQUE
  sql            : INSERT INTO ef_main (id, code, tag) VALUES (3, 'C', 't1')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23505
  getMessage()   : ERROR: duplicate key value violates unique constraint "ef_main_tag_key"
                     Detail: Key (tag)=(t1) already exists.
  severity       : ERROR
  SQLState       : 23505
  message        : duplicate key value violates unique constraint "ef_main_tag_key"
  detail         : Key (tag)=(t1) already exists.
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : (null)
  datatype       : (null)
  constraint     : ef_main_tag_key
  file           : nbtinsert.c
  line           : 666
  routine        : _bt_check_unique
  internalQuery  : (null)
  internalPos    : 0

== 23503 child INSERT without parent
  sql            : INSERT INTO ef_child VALUES (2, 99)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23503
  getMessage()   : ERROR: insert or update on table "ef_child" violates foreign key constraint "ef_child_parent_id_fkey"
                     Detail: Key (parent_id)=(99) is not present in table "ef_parent".
  severity       : ERROR
  SQLState       : 23503
  message        : insert or update on table "ef_child" violates foreign key constraint "ef_child_parent_id_fkey"
  detail         : Key (parent_id)=(99) is not present in table "ef_parent".
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_child
  column         : (null)
  datatype       : (null)
  constraint     : ef_child_parent_id_fkey
  file           : ri_triggers.c
  line           : 2654
  routine        : ri_ReportViolation
  internalQuery  : (null)
  internalPos    : 0

== 23503 parent DELETE with a child
  sql            : DELETE FROM ef_parent WHERE id = 1
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23503
  getMessage()   : ERROR: update or delete on table "ef_parent" violates foreign key constraint "ef_child_parent_id_fkey" on table "ef_child"
                     Detail: Key (id)=(1) is still referenced from table "ef_child".
  severity       : ERROR
  SQLState       : 23503
  message        : update or delete on table "ef_parent" violates foreign key constraint "ef_child_parent_id_fkey" on table "ef_child"
  detail         : Key (id)=(1) is still referenced from table "ef_child".
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_child
  column         : (null)
  datatype       : (null)
  constraint     : ef_child_parent_id_fkey
  file           : ri_triggers.c
  line           : 2667
  routine        : ri_ReportViolation
  internalQuery  : (null)
  internalPos    : 0

== 23502 NOT NULL column set to NULL
  sql            : INSERT INTO ef_main (id, note) VALUES (4, NULL)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23502
  getMessage()   : ERROR: null value in column "note" of relation "ef_main" violates not-null constraint
                     Detail: Failing row contains (4, null, null, null, null, null, null, null).
  severity       : ERROR
  SQLState       : 23502
  message        : null value in column "note" of relation "ef_main" violates not-null constraint
  detail         : Failing row contains (4, null, null, null, null, null, null, null).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : note
  datatype       : (null)
  constraint     : (null)
  file           : execMain.c
  line           : 2038
  routine        : ExecConstraints
  internalQuery  : (null)
  internalPos    : 0

== 23502 NOT NULL foreign key column
  sql            : INSERT INTO ef_child VALUES (3, NULL)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23502
  getMessage()   : ERROR: null value in column "parent_id" of relation "ef_child" violates not-null constraint
                     Detail: Failing row contains (3, null).
  severity       : ERROR
  SQLState       : 23502
  message        : null value in column "parent_id" of relation "ef_child" violates not-null constraint
  detail         : Failing row contains (3, null).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_child
  column         : parent_id
  datatype       : (null)
  constraint     : (null)
  file           : execMain.c
  line           : 2038
  routine        : ExecConstraints
  internalQuery  : (null)
  internalPos    : 0

== 23514 named CHECK on INSERT
  sql            : INSERT INTO ef_main (id, price) VALUES (5, -1)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "ef_main_price_check"
                     Detail: Failing row contains (5, null, null, null, null, -1.00, null, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "ef_main_price_check"
  detail         : Failing row contains (5, null, null, null, null, -1.00, null, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : (null)
  datatype       : (null)
  constraint     : ef_main_price_check
  file           : execMain.c
  line           : 2090
  routine        : ExecConstraints
  internalQuery  : (null)
  internalPos    : 0

== 23514 unnamed CHECK on UPDATE
  sql            : UPDATE ef_main SET price = -1 WHERE id = 1
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "ef_main_price_check"
                     Detail: Failing row contains (1, A, t1, null, null, -1.00, 5, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "ef_main_price_check"
  detail         : Failing row contains (1, A, t1, null, null, -1.00, 5, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : (null)
  datatype       : (null)
  constraint     : ef_main_price_check
  file           : execMain.c
  line           : 2090
  routine        : ExecConstraints
  internalQuery  : (null)
  internalPos    : 0

== 23514 composite CHECK on INSERT
  sql            : INSERT INTO ef_main (id, price, stock) VALUES (6, 2000000, 1)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "price_or_stock"
                     Detail: Failing row contains (6, null, null, null, null, 2000000.00, 1, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "price_or_stock"
  detail         : Failing row contains (6, null, null, null, null, 2000000.00, 1, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : (null)
  datatype       : (null)
  constraint     : price_or_stock
  file           : execMain.c
  line           : 2090
  routine        : ExecConstraints
  internalQuery  : (null)
  internalPos    : 0

== 23514 composite CHECK on UPDATE
  sql            : UPDATE ef_main SET price = 2000000 WHERE id = 1
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "price_or_stock"
                     Detail: Failing row contains (1, A, t1, null, null, 2000000.00, 5, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "price_or_stock"
  detail         : Failing row contains (1, A, t1, null, null, 2000000.00, 5, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : (null)
  datatype       : (null)
  constraint     : price_or_stock
  file           : execMain.c
  line           : 2090
  routine        : ExecConstraints
  internalQuery  : (null)
  internalPos    : 0

== CHECK with NULL (PostgreSQL passes it)
  sql            : INSERT INTO ef_main (id, price, stock) VALUES (7, NULL, NULL)
  NO ERROR

== composite CHECK with NULL stock (PostgreSQL passes it)
  sql            : INSERT INTO ef_main (id, price, stock) VALUES (8, 2000000, NULL)
  NO ERROR

== 22001 VARCHAR(3) too long
  sql            : INSERT INTO ef_main (id, name) VALUES (9, 'abcd')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 22001
  getMessage()   : ERROR: value too long for type character varying(3)
  severity       : ERROR
  SQLState       : 22001
  message        : value too long for type character varying(3)
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : varchar.c
  line           : 637
  routine        : varchar
  internalQuery  : (null)
  internalPos    : 0

== 22003 SMALLINT column out of range
  sql            : INSERT INTO ef_main (id, small) VALUES (10, 40000)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 22003
  getMessage()   : ERROR: smallint out of range
  severity       : ERROR
  SQLState       : 22003
  message        : smallint out of range
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : int.c
  line           : 382
  routine        : i4toi2
  internalQuery  : (null)
  internalPos    : 0

== 22003 NUMERIC(10,2) overflow
  sql            : INSERT INTO ef_main (id, price) VALUES (11, 123456789012)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 22003
  getMessage()   : ERROR: numeric field overflow
                     Detail: A field with precision 10, scale 2 must round to an absolute value less than 10^8.
  severity       : ERROR
  SQLState       : 22003
  message        : numeric field overflow
  detail         : A field with precision 10, scale 2 must round to an absolute value less than 10^8.
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : numeric.c
  line           : 8018
  routine        : apply_typmod
  internalQuery  : (null)
  internalPos    : 0

== rows in ef_main after the statements above
  row: 1, A, t1, 10.00, 5
  row: 7, null, null, null, null
  row: 8, null, null, 2000000.00, null

== 55P03 FOR UPDATE NOWAIT on a row locked by another session
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 55P03
  getMessage()   : ERROR: could not obtain lock on row in relation "ef_dl"
  severity       : ERROR
  SQLState       : 55P03
  message        : could not obtain lock on row in relation "ef_dl"
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : heapam.c
  line           : 5273
  routine        : heap_lock_tuple
  internalQuery  : (null)
  internalPos    : 0

== 55P03 lock_timeout = '1s' on a row locked by another session
  SET lock_timeout: ok
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 55P03
  getMessage()   : ERROR: canceling statement due to lock timeout
                     Where: while updating tuple (0,1) in relation "ef_dl"
  severity       : ERROR
  SQLState       : 55P03
  message        : canceling statement due to lock timeout
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : while updating tuple (0,1) in relation "ef_dl"
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : postgres.c
  line           : 3403
  routine        : ProcessInterrupts
  internalQuery  : (null)
  internalPos    : 0

== 40001 REPEATABLE READ, row changed and committed by another session after the snapshot
  error at UPDATE:
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 40001
  getMessage()   : ERROR: could not serialize access due to concurrent update
  severity       : ERROR
  SQLState       : 40001
  message        : could not serialize access due to concurrent update
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : nodeModifyTable.c
  line           : 2423
  routine        : ExecUpdate
  internalQuery  : (null)
  internalPos    : 0

== 40P01 deadlock (A: row 1 then row 2, B: row 2 then row 1)
  session A:
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 40P01
  getMessage()   : ERROR: deadlock detected
                     Detail: Process 405 waits for ShareLock on transaction 1019; blocked by process 406.
                   Process 406 waits for ShareLock on transaction 1018; blocked by process 405.
                     Hint: See server log for query details.
                     Where: while updating tuple (0,4) in relation "ef_dl"
  severity       : ERROR
  SQLState       : 40P01
  message        : deadlock detected
  detail         : Process 405 waits for ShareLock on transaction 1019; blocked by process 406.
                   Process 406 waits for ShareLock on transaction 1018; blocked by process 405.
  hint           : See server log for query details.
  position       : 0
  where          : while updating tuple (0,4) in relation "ef_dl"
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : deadlock.c
  line           : 1130
  routine        : DeadLockReport
  internalQuery  : (null)
  internalPos    : 0
  session B: no error

# exit code: 0
```

TiDB ([errfields_20261203-181908.txt](results/tidb/errfields_20261203-181908.txt)):

```text
setup done

== 23505 primary key
  sql            : INSERT INTO ef_main (id, code, tag) VALUES (1, 'B', 't2')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23505
  getMessage()   : ERROR: duplicate key value violates unique constraint "ef_main_pkey"
                     Detail: Key (id)=(1) already exists.
  severity       : ERROR
  SQLState       : 23505
  message        : duplicate key value violates unique constraint "ef_main_pkey"
  detail         : Key (id)=(1) already exists.
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23505 named UNIQUE
  sql            : INSERT INTO ef_main (id, code, tag) VALUES (2, 'A', 't2')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23505
  getMessage()   : ERROR: duplicate key value violates unique constraint "ef_main_code_named"
                     Detail: Key (code)=(A) already exists.
  severity       : ERROR
  SQLState       : 23505
  message        : duplicate key value violates unique constraint "ef_main_code_named"
  detail         : Key (code)=(A) already exists.
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23505 unnamed UNIQUE
  sql            : INSERT INTO ef_main (id, code, tag) VALUES (3, 'C', 't1')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23505
  getMessage()   : ERROR: duplicate key value violates unique constraint "ef_main_tag_key"
                     Detail: Key (tag)=(t1) already exists.
  severity       : ERROR
  SQLState       : 23505
  message        : duplicate key value violates unique constraint "ef_main_tag_key"
  detail         : Key (tag)=(t1) already exists.
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23503 child INSERT without parent
  sql            : INSERT INTO ef_child VALUES (2, 99)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23503
  getMessage()   : ERROR: insert or update on table "ef_child" violates foreign key constraint "ef_child_parent_id_fkey"
                     Detail: Key (parent_id)=(99) is not present in table "ef_parent".
  severity       : ERROR
  SQLState       : 23503
  message        : insert or update on table "ef_child" violates foreign key constraint "ef_child_parent_id_fkey"
  detail         : Key (parent_id)=(99) is not present in table "ef_parent".
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23503 parent DELETE with a child
  sql            : DELETE FROM ef_parent WHERE id = 1
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23503
  getMessage()   : ERROR: update or delete on table "ef_parent" violates foreign key constraint "ef_child_parent_id_fkey" on table "ef_child"
                     Detail: Key (id)=(1) is still referenced from table "ef_child".
  severity       : ERROR
  SQLState       : 23503
  message        : update or delete on table "ef_parent" violates foreign key constraint "ef_child_parent_id_fkey" on table "ef_child"
  detail         : Key (id)=(1) is still referenced from table "ef_child".
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23502 NOT NULL column set to NULL
  sql            : INSERT INTO ef_main (id, note) VALUES (4, NULL)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23502
  getMessage()   : ERROR: null value in column "note" of relation "ef_main" violates not-null constraint
                     Detail: Failing row contains (4, null, null, null, null, null, null, null).
  severity       : ERROR
  SQLState       : 23502
  message        : null value in column "note" of relation "ef_main" violates not-null constraint
  detail         : Failing row contains (4, null, null, null, null, null, null, null).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23502 NOT NULL foreign key column
  sql            : INSERT INTO ef_child VALUES (3, NULL)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23502
  getMessage()   : ERROR: null value in column "parent_id" of relation "ef_child" violates not-null constraint
                     Detail: Failing row contains (3, null).
  severity       : ERROR
  SQLState       : 23502
  message        : null value in column "parent_id" of relation "ef_child" violates not-null constraint
  detail         : Failing row contains (3, null).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23514 named CHECK on INSERT
  sql            : INSERT INTO ef_main (id, price) VALUES (5, -1)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "ef_main_price_check"
                     Detail: Failing row contains (5, null, null, null, null, -1.00, null, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "ef_main_price_check"
  detail         : Failing row contains (5, null, null, null, null, -1.00, null, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23514 unnamed CHECK on UPDATE
  sql            : UPDATE ef_main SET price = -1 WHERE id = 1
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "ef_main_price_check"
                     Detail: Failing row contains (1, A, t1, null, null, -1.00, 5, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "ef_main_price_check"
  detail         : Failing row contains (1, A, t1, null, null, -1.00, 5, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23514 composite CHECK on INSERT
  sql            : INSERT INTO ef_main (id, price, stock) VALUES (6, 2000000, 1)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "price_or_stock"
                     Detail: Failing row contains (6, null, null, null, null, 2000000.00, 1, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "price_or_stock"
  detail         : Failing row contains (6, null, null, null, null, 2000000.00, 1, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23514 composite CHECK on UPDATE
  sql            : UPDATE ef_main SET price = 2000000 WHERE id = 1
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "price_or_stock"
                     Detail: Failing row contains (1, A, t1, null, null, 2000000.00, 5, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "price_or_stock"
  detail         : Failing row contains (1, A, t1, null, null, 2000000.00, 5, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== CHECK with NULL (PostgreSQL passes it)
  sql            : INSERT INTO ef_main (id, price, stock) VALUES (7, NULL, NULL)
  NO ERROR

== composite CHECK with NULL stock (PostgreSQL passes it)
  sql            : INSERT INTO ef_main (id, price, stock) VALUES (8, 2000000, NULL)
  NO ERROR

== 22001 VARCHAR(3) too long
  sql            : INSERT INTO ef_main (id, name) VALUES (9, 'abcd')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 22001
  getMessage()   : ERROR: value too long for type character varying(3)
  severity       : ERROR
  SQLState       : 22001
  message        : value too long for type character varying(3)
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 22003 SMALLINT column out of range
  sql            : INSERT INTO ef_main (id, small) VALUES (10, 40000)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 22003
  getMessage()   : ERROR: smallint out of range
  severity       : ERROR
  SQLState       : 22003
  message        : smallint out of range
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 22003 NUMERIC(10,2) overflow
  sql            : INSERT INTO ef_main (id, price) VALUES (11, 123456789012)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 22003
  getMessage()   : ERROR: numeric field overflow
  severity       : ERROR
  SQLState       : 22003
  message        : numeric field overflow
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== rows in ef_main after the statements above
  row: 1, A, t1, 10.00, 5
  row: 7, null, null, null, null
  row: 8, null, null, 2000000.00, null

== 55P03 FOR UPDATE NOWAIT on a row locked by another session
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 55P03
  getMessage()   : ERROR: could not obtain lock on row in relation "ef_dl"
  severity       : ERROR
  SQLState       : 55P03
  message        : could not obtain lock on row in relation "ef_dl"
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 55P03 lock_timeout = '1s' on a row locked by another session
  SET lock_timeout: ok
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 55P03
  getMessage()   : ERROR: canceling statement due to lock timeout
  severity       : ERROR
  SQLState       : 55P03
  message        : canceling statement due to lock timeout
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 40001 REPEATABLE READ, row changed and committed by another session after the snapshot
  UPDATE: no error
  error at COMMIT:
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 40001
  getMessage()   : ERROR: could not serialize access due to concurrent update
  severity       : ERROR
  SQLState       : 40001
  message        : could not serialize access due to concurrent update
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 40P01 deadlock (A: row 1 then row 2, B: row 2 then row 1)
  session A: no error
  session B:
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 40P01
  getMessage()   : ERROR: deadlock detected
  severity       : ERROR
  SQLState       : 40P01
  message        : deadlock detected
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

# exit code: 0
```

---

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

---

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

In the first TiDB run of `stock`, the connection dropped partway (2026-12-03 22:34 to 22:35 JST: `08003` 223 times, `08006` 8 times, and `UnknownHostException` on the connection for the final check). This met a stop condition of the brief (the service is unstable), so we stopped there, reported to the requester, and ran it again after being told to resume. The log of the dropped run is kept in [r2_par_stock_20261203-223512.txt](results/tidb/r2_par_stock_20261203-223512.txt) and is not in the table above.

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

---

## ②: Spring Boot app (`apps/spring-jpa`)

The app of §4.2 of the brief. One startup runs, in order, scenarios 2 (@Version), 5 (constraint names), 6 (migration at startup) and 8 (swallowed exceptions), the exception and retry for 40001 at COMMIT, and ENUM extraction. How to read the results is in [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.md).

### Startup without extra settings

Startup without extra settings. On TiDB, Flyway stops with a syntax error on `SELECT current_schema`, and the app does not start.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:26:45 JST (2026-12-03T13:26:45Z) / PostgreSQL 18 2026-12-03 22:27:02 JST (2026-12-03T13:27:02Z) / TiDB 2026-12-03 22:14:51 JST (2026-12-03T13:14:51Z) |
| Reproduced on TiDB | 3 runs give the same output (apart from timestamps, startup times and stack-trace lines): `results/tidb/spring_all_20261203-221515.txt`, `results/tidb/spring_all_20261203-221542.txt`, `results/tidb/spring_all_20261203-221609.txt` |
| PostgreSQL 18 vs 17 | The same apart from timestamps, startup times, stack-trace lines and the server version number (checked by script). Log: [spring_all_20261203-222719.txt](results/pg18/spring_all_20261203-222719.txt) |

PostgreSQL 17 ([spring_all_20261203-222702.txt](results/pg17/spring_all_20261203-222702.txt); timestamps, startup times and stack-trace lines are left out):

```text
reset: dropped r2app_* tables and type
INFO 1 --- [           main] pgcompat.app.App                         : Starting App v0.1.0 using Java 21.0.13.1 with PID 1 (/app/spring-jpa.jar started by root in /)
INFO 1 --- [           main] pgcompat.app.App                         : No active profile set, falling back to 1 default profile: "default"
INFO 1 --- [           main] org.flywaydb.core.FlywayExecutor         : Database: jdbc:postgresql://pgcompat-pgNN:5432/postgres (PostgreSQL N)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Schema history table "public"."r2app_flyway_history" does not exist yet
INFO 1 --- [           main] o.f.core.internal.command.DbValidate     : Successfully validated 2 migrations (execution time X)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Creating Schema History table "public"."r2app_flyway_history" with baseline ...
INFO 1 --- [           main] o.f.core.internal.command.DbBaseline     : Successfully baselined schema with version: 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Current version of schema "public": 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "1 - init"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "2 - seed"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Successfully applied 2 migrations to schema "public", now at version v2 (execution time X)
INFO 1 --- [           main] pgcompat.app.App                         : Started App
== migrate: Flyway history after startup
  1 v0 << Flyway Baseline >> BASELINE success=true
  2 v1 init SQL success=true
  3 v2 seed SQL success=true
  tasks: [{id=1, title=t1, p=high}, {id=2, title=t2, p=low}, {id=3, title=t3, p=medium}]
== enum: tasks by priority (declared order: low < medium < high)
  WHERE priority >= 'medium': [{id=1, title=t1, p=high}, {id=3, title=t3, p=medium}]
  ORDER BY priority DESC   : [{id=1, title=t1, p=high}, {id=3, title=t3, p=medium}, {id=2, title=t2, p=low}]
  max(priority)            : high
== version: @Version, two transactions, READ COMMITTED
  first transaction (-10): committed
  second transaction (-20): failed
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=true PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.orm.ObjectOptimisticLockingFailureException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?] for entity [pgcompat.app.Account with id '1']
      org.hibernate.StaleObjectStateException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?] for entity [pgcompat.app.Account with id '1']
        org.hibernate.StaleStateException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
  final row: {owner=x, balance=90, version=1}
== version: @Version, two transactions, REPEATABLE READ
WARN 1 --- [       Thread-4] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 40001
WARN 1 --- [       Thread-4] org.hibernate.orm.jdbc.error             : ERROR: could not serialize access due to concurrent update
  first transaction (-10): committed
  second transaction (-20): failed
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]; SQL [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
      org.hibernate.exception.LockAcquisitionException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
        org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  final row: {owner=x, balance=90, version=1}
== constraint: branch on the violated constraint
  -- duplicate email
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  Detail: Key (email)=(m1) already exists.
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_email_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  message by Hibernate's constraint name : That e-mail address is already registered
  message by the server's constraint field: That e-mail address is already registered
  -- duplicate nickname
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
  Detail: Key (nickname)=(n1) already exists.
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_nickname_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_nickname_key]: ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
  message by Hibernate's constraint name : That nickname is taken
  message by the server's constraint field: That nickname is taken
  -- negative age
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23514
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
  Detail: Failing row contains (4, m4, n4, -1).
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_age_check, getKind() CHECK]: could not execute statement [ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
        org.postgresql.util.PSQLException [SQLState 23514] [ServerErrorMessage.getConstraint() r2app_member_age_check]: ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
  message by Hibernate's constraint name : Age must be 0 or more
  message by the server's constraint field: Age must be 0 or more
  -- null email
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23502
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
  Detail: Failing row contains (5, null, n5, 30).
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
      org.hibernate.exception.ConstraintViolationException [getConstraintName() email, getKind() NOT_NULL]: could not execute statement [ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
        org.postgresql.util.PSQLException [SQLState 23502] [ServerErrorMessage.getConstraint() null]: ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
  message by Hibernate's constraint name : (generic) Invalid input
  message by the server's constraint field: (generic) Invalid input
== swallow: JPA, catch DataIntegrityViolationException inside @Transactional
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  Detail: Key (email)=(m1) already exists.
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_email_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 25P02
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: current transaction is aborted, commands ignored until end of transaction block
  call threw:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.orm.jpa.JpaSystemException: JDBC exception executing SQL [ERROR: current transaction is aborted, commands ignored until end of transaction block] [select m1_0.id,m1_0.age,m1_0.email,m1_0.nickname from r2app_member m1_0 where m1_0.id=?]
      org.hibernate.exception.GenericJDBCException: JDBC exception executing SQL [ERROR: current transaction is aborted, commands ignored until end of transaction block] [select m1_0.id,m1_0.age,m1_0.email,m1_0.nickname from r2app_member m1_0 where m1_0.id=?]
        org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
          org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  rows with id >= 10: []
== swallow: JdbcTemplate under the JPA transaction manager
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=true
    org.springframework.dao.DuplicateKeyException: StatementCallback; SQL [INSERT INTO r2app_member (id, email) VALUES (21, 'm1')]; ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  insert after the error failed:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.jdbc.UncategorizedSQLException: StatementCallback; uncategorized SQLException for SQL [INSERT INTO r2app_member (id, email) VALUES (22, 'm22')]; SQL state [25P02]; error code [0]; ERROR: current transaction is aborted, commands ignored until end of transaction block
      org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  method returns; the proxy commits
  call returned normally
  rows with id >= 20: []
== swallow: JdbcTemplate under JdbcTransactionManager
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=true
    org.springframework.dao.DuplicateKeyException: StatementCallback; SQL [INSERT INTO r2app_member (id, email) VALUES (31, 'm1')]; ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  insert after the error failed:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.jdbc.UncategorizedSQLException: StatementCallback; uncategorized SQLException for SQL [INSERT INTO r2app_member (id, email) VALUES (32, 'm32')]; SQL state [25P02]; error code [0]; ERROR: current transaction is aborted, commands ignored until end of transaction block
      org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  method returns; the proxy commits
  call returned normally
  rows with id >= 30: []
== retry: REPEATABLE READ debit, JPA, JpaTransactionManager, called directly (no retry)
  attempt 1: read balance 100, version 0
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: method returns; flush and commit happen in the proxy
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 40001
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: could not serialize access due to concurrent update
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]; SQL [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
      org.hibernate.exception.LockAcquisitionException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
        org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100, version 0
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: method returns; flush and commit happen in the proxy
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 40001
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: could not serialize access due to concurrent update
  attempt 2: read balance 100, version 0
  attempt 2: method returns; flush and commit happen in the proxy
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=1}
== retry: REPEATABLE READ debit, JdbcTemplate, JdbcTransactionManager (Spring Boot's default for JDBC-only apps), called directly (no retry)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: StatementCallback; SQL [UPDATE r2app_account SET balance = balance - 10 WHERE id = 1]; ERROR: could not serialize access due to concurrent update
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 2: read balance 100
  attempt 2: UPDATE returned 1; method returns, the proxy commits
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=0}
== retry: REPEATABLE READ debit, JdbcTemplate, DataSourceTransactionManager, called directly (no retry)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: StatementCallback; SQL [UPDATE r2app_account SET balance = balance - 10 WHERE id = 1]; ERROR: could not serialize access due to concurrent update
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 2: read balance 100
  attempt 2: UPDATE returned 1; method returns, the proxy commits
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=0}
```

TiDB ([spring_all_20261203-221515.txt](results/tidb/spring_all_20261203-221515.txt); the same):

```text
reset: dropped r2app_* tables and type
INFO 1 --- [           main] pgcompat.app.App                         : Starting App v0.1.0 using Java <ip> with PID 1 (/app/spring-jpa.jar started by root in /)
INFO 1 --- [           main] pgcompat.app.App                         : No active profile set, falling back to 1 default profile: "default"
INFO 1 --- [           main] org.flywaydb.core.FlywayExecutor         : Database: jdbc:postgresql://<redacted>:5432/postgres?sslmode=verify-full&sslrootcert=/certs/ca-bundle.crt (PostgreSQL N)
WARN 1 --- [           main] s.c.a.AnnotationConfigApplicationContext : Exception encountered during context initialization - cancelling refresh attempt: org.springframework.beans.factory.BeanCreationException: Error creating bean with name 'entityManagerFactory' defined in class path resource [org/springframework/boot/hibernate/autoconfigure/HibernateJpaConfiguration.class]: Failed to initialize dependency 'flywayInitializer' of LoadTimeWeaverAware bean 'entityManagerFactory': Error creating bean with name 'flywayInitializer' defined in class path resource [org/springframework/boot/flyway/autoconfigure/FlywayAutoConfiguration$FlywayConfiguration.class]: Unable to determine the current schema for the connection
---------------------------------------------------------
SQL State  : 42601
Error Code : 0
Message    : ERROR: syntax error at end of input
  Position: 22
ERROR 1 --- [           main] o.s.boot.SpringApplication               : Application run failed
org.springframework.beans.factory.BeanCreationException: Error creating bean with name 'entityManagerFactory' defined in class path resource [org/springframework/boot/hibernate/autoconfigure/HibernateJpaConfiguration.class]: Failed to initialize dependency 'flywayInitializer' of LoadTimeWeaverAware bean 'entityManagerFactory': Error creating bean with name 'flywayInitializer' defined in class path resource [org/springframework/boot/flyway/autoconfigure/FlywayAutoConfiguration$FlywayConfiguration.class]: Unable to determine the current schema for the connection
---------------------------------------------------------
SQL State  : 42601
Error Code : 0
Message    : ERROR: syntax error at end of input
  Position: 22
Caused by: org.springframework.beans.factory.BeanCreationException: Error creating bean with name 'flywayInitializer' defined in class path resource [org/springframework/boot/flyway/autoconfigure/FlywayAutoConfiguration$FlywayConfiguration.class]: Unable to determine the current schema for the connection
---------------------------------------------------------
SQL State  : 42601
Error Code : 0
Message    : ERROR: syntax error at end of input
  Position: 22
Caused by: org.flywaydb.core.internal.exception.FlywaySqlException: Unable to determine the current schema for the connection
---------------------------------------------------------
SQL State  : 42601
Error Code : 0
Message    : ERROR: syntax error at end of input
  Position: 22
Caused by: org.postgresql.util.PSQLException: ERROR: syntax error at end of input
  Position: 22
```

### Startup with `spring.flyway.default-schema=public`

Startup with `spring.flyway.default-schema=public` added. The app starts on TiDB too, and all scenarios ran.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:19:13 JST (2026-12-03T13:19:13Z) / PostgreSQL 18 2026-12-03 22:27:19 JST (2026-12-03T13:27:19Z) / TiDB 2026-12-03 22:19:37 JST (2026-12-03T13:19:37Z) |
| Reproduced on TiDB | 3 runs give the same output (apart from timestamps, startup times and stack-trace lines): `results/tidb/spring_all_defaultschema_20261203-222146.txt`, `results/tidb/spring_all_defaultschema_20261203-222428.txt`, `results/tidb/spring_all_defaultschema_20261203-222635.txt` |
| PostgreSQL 18 vs 17 | The same apart from timestamps, startup times, stack-trace lines and the server version number (checked by script). Log: [spring_all_defaultschema_20261203-222735.txt](results/pg18/spring_all_defaultschema_20261203-222735.txt) |

PostgreSQL 17 ([spring_all_defaultschema_20261203-221930.txt](results/pg17/spring_all_defaultschema_20261203-221930.txt); timestamps, startup times and stack-trace lines are left out):

```text
reset: dropped r2app_* tables and type
INFO 1 --- [           main] pgcompat.app.App                         : Starting App v0.1.0 using Java 21.0.13.1 with PID 1 (/app/spring-jpa.jar started by root in /)
INFO 1 --- [           main] pgcompat.app.App                         : No active profile set, falling back to 1 default profile: "default"
INFO 1 --- [           main] org.flywaydb.core.FlywayExecutor         : Database: jdbc:postgresql://pgcompat-pgNN:5432/postgres (PostgreSQL N)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Schema history table "public"."r2app_flyway_history" does not exist yet
INFO 1 --- [           main] o.f.core.internal.command.DbValidate     : Successfully validated 2 migrations (execution time X)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Creating Schema History table "public"."r2app_flyway_history" with baseline ...
INFO 1 --- [           main] o.f.core.internal.command.DbBaseline     : Successfully baselined schema with version: 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Current version of schema "public": 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "1 - init"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "2 - seed"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Successfully applied 2 migrations to schema "public", now at version v2 (execution time X)
INFO 1 --- [           main] pgcompat.app.App                         : Started App
== migrate: Flyway history after startup
  1 v0 << Flyway Baseline >> BASELINE success=true
  2 v1 init SQL success=true
  3 v2 seed SQL success=true
  tasks: [{id=1, title=t1, p=high}, {id=2, title=t2, p=low}, {id=3, title=t3, p=medium}]
== enum: tasks by priority (declared order: low < medium < high)
  WHERE priority >= 'medium': [{id=1, title=t1, p=high}, {id=3, title=t3, p=medium}]
  ORDER BY priority DESC   : [{id=1, title=t1, p=high}, {id=3, title=t3, p=medium}, {id=2, title=t2, p=low}]
  max(priority)            : high
== version: @Version, two transactions, READ COMMITTED
  first transaction (-10): committed
  second transaction (-20): failed
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=true PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.orm.ObjectOptimisticLockingFailureException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?] for entity [pgcompat.app.Account with id '1']
      org.hibernate.StaleObjectStateException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?] for entity [pgcompat.app.Account with id '1']
        org.hibernate.StaleStateException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
  final row: {owner=x, balance=90, version=1}
== version: @Version, two transactions, REPEATABLE READ
WARN 1 --- [       Thread-4] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 40001
WARN 1 --- [       Thread-4] org.hibernate.orm.jdbc.error             : ERROR: could not serialize access due to concurrent update
  first transaction (-10): committed
  second transaction (-20): failed
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]; SQL [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
      org.hibernate.exception.LockAcquisitionException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
        org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  final row: {owner=x, balance=90, version=1}
== constraint: branch on the violated constraint
  -- duplicate email
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  Detail: Key (email)=(m1) already exists.
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_email_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  message by Hibernate's constraint name : That e-mail address is already registered
  message by the server's constraint field: That e-mail address is already registered
  -- duplicate nickname
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
  Detail: Key (nickname)=(n1) already exists.
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_nickname_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_nickname_key]: ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
  message by Hibernate's constraint name : That nickname is taken
  message by the server's constraint field: That nickname is taken
  -- negative age
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23514
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
  Detail: Failing row contains (4, m4, n4, -1).
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_age_check, getKind() CHECK]: could not execute statement [ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
        org.postgresql.util.PSQLException [SQLState 23514] [ServerErrorMessage.getConstraint() r2app_member_age_check]: ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
  message by Hibernate's constraint name : Age must be 0 or more
  message by the server's constraint field: Age must be 0 or more
  -- null email
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23502
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
  Detail: Failing row contains (5, null, n5, 30).
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
      org.hibernate.exception.ConstraintViolationException [getConstraintName() email, getKind() NOT_NULL]: could not execute statement [ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
        org.postgresql.util.PSQLException [SQLState 23502] [ServerErrorMessage.getConstraint() null]: ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
  message by Hibernate's constraint name : (generic) Invalid input
  message by the server's constraint field: (generic) Invalid input
== swallow: JPA, catch DataIntegrityViolationException inside @Transactional
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  Detail: Key (email)=(m1) already exists.
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_email_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 25P02
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: current transaction is aborted, commands ignored until end of transaction block
  call threw:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.orm.jpa.JpaSystemException: JDBC exception executing SQL [ERROR: current transaction is aborted, commands ignored until end of transaction block] [select m1_0.id,m1_0.age,m1_0.email,m1_0.nickname from r2app_member m1_0 where m1_0.id=?]
      org.hibernate.exception.GenericJDBCException: JDBC exception executing SQL [ERROR: current transaction is aborted, commands ignored until end of transaction block] [select m1_0.id,m1_0.age,m1_0.email,m1_0.nickname from r2app_member m1_0 where m1_0.id=?]
        org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
          org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  rows with id >= 10: []
== swallow: JdbcTemplate under the JPA transaction manager
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=true
    org.springframework.dao.DuplicateKeyException: StatementCallback; SQL [INSERT INTO r2app_member (id, email) VALUES (21, 'm1')]; ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  insert after the error failed:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.jdbc.UncategorizedSQLException: StatementCallback; uncategorized SQLException for SQL [INSERT INTO r2app_member (id, email) VALUES (22, 'm22')]; SQL state [25P02]; error code [0]; ERROR: current transaction is aborted, commands ignored until end of transaction block
      org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  method returns; the proxy commits
  call returned normally
  rows with id >= 20: []
== swallow: JdbcTemplate under JdbcTransactionManager
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=true
    org.springframework.dao.DuplicateKeyException: StatementCallback; SQL [INSERT INTO r2app_member (id, email) VALUES (31, 'm1')]; ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  insert after the error failed:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.jdbc.UncategorizedSQLException: StatementCallback; uncategorized SQLException for SQL [INSERT INTO r2app_member (id, email) VALUES (32, 'm32')]; SQL state [25P02]; error code [0]; ERROR: current transaction is aborted, commands ignored until end of transaction block
      org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  method returns; the proxy commits
  call returned normally
  rows with id >= 30: []
== retry: REPEATABLE READ debit, JPA, JpaTransactionManager, called directly (no retry)
  attempt 1: read balance 100, version 0
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: method returns; flush and commit happen in the proxy
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 40001
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: could not serialize access due to concurrent update
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]; SQL [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
      org.hibernate.exception.LockAcquisitionException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
        org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100, version 0
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: method returns; flush and commit happen in the proxy
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 40001
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: could not serialize access due to concurrent update
  attempt 2: read balance 100, version 0
  attempt 2: method returns; flush and commit happen in the proxy
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=1}
== retry: REPEATABLE READ debit, JdbcTemplate, JdbcTransactionManager (Spring Boot's default for JDBC-only apps), called directly (no retry)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: StatementCallback; SQL [UPDATE r2app_account SET balance = balance - 10 WHERE id = 1]; ERROR: could not serialize access due to concurrent update
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 2: read balance 100
  attempt 2: UPDATE returned 1; method returns, the proxy commits
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=0}
== retry: REPEATABLE READ debit, JdbcTemplate, DataSourceTransactionManager, called directly (no retry)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: StatementCallback; SQL [UPDATE r2app_account SET balance = balance - 10 WHERE id = 1]; ERROR: could not serialize access due to concurrent update
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 2: read balance 100
  attempt 2: UPDATE returned 1; method returns, the proxy commits
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=0}
```

TiDB ([spring_all_defaultschema_20261203-222146.txt](results/tidb/spring_all_defaultschema_20261203-222146.txt); the same):

```text
reset: dropped r2app_* tables and type
INFO 1 --- [           main] pgcompat.app.App                         : Starting App v0.1.0 using Java <ip> with PID 1 (/app/spring-jpa.jar started by root in /)
INFO 1 --- [           main] pgcompat.app.App                         : No active profile set, falling back to 1 default profile: "default"
INFO 1 --- [           main] org.flywaydb.core.FlywayExecutor         : Database: jdbc:postgresql://<redacted>:5432/postgres?sslmode=verify-full&sslrootcert=/certs/ca-bundle.crt (PostgreSQL N)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Schema history table "public"."r2app_flyway_history" does not exist yet
INFO 1 --- [           main] o.f.core.internal.command.DbValidate     : Successfully validated 2 migrations (execution time X)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Creating Schema History table "public"."r2app_flyway_history" with baseline ...
INFO 1 --- [           main] o.f.core.internal.command.DbBaseline     : Successfully baselined schema with version: 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Current version of schema "public": 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "1 - init"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "2 - seed"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Successfully applied 2 migrations to schema "public", now at version v2 (execution time X)
INFO 1 --- [           main] pgcompat.app.App                         : Started App
== migrate: Flyway history after startup
  1 v0 << Flyway Baseline >> BASELINE success=true
  2 v1 init SQL success=true
  3 v2 seed SQL success=true
  tasks: [{id=1, title=t1, p=high}, {id=2, title=t2, p=low}, {id=3, title=t3, p=medium}]
== enum: tasks by priority (declared order: low < medium < high)
  WHERE priority >= 'medium': [{id=3, title=t3, p=medium}]
  ORDER BY priority DESC   : [{id=3, title=t3, p=medium}, {id=2, title=t2, p=low}, {id=1, title=t1, p=high}]
  max(priority)            : medium
== version: @Version, two transactions, READ COMMITTED
  first transaction (-10): committed
  second transaction (-20): failed
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=true PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.orm.ObjectOptimisticLockingFailureException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?] for entity [pgcompat.app.Account with id '1']
      org.hibernate.StaleObjectStateException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?] for entity [pgcompat.app.Account with id '1']
        org.hibernate.StaleStateException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
  final row: {owner=x, balance=90, version=1}
== version: @Version, two transactions, REPEATABLE READ
  first transaction (-10): committed
  second transaction (-20): failed
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: Hibernate transaction: Unable to commit against JDBC Connection; ERROR: could not serialize access due to concurrent update
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  final row: {owner=x, balance=90, version=1}
== constraint: branch on the violated constraint
  -- duplicate email
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  Detail: Key (email)=(m1) already exists.
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_email_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  message by Hibernate's constraint name : That e-mail address is already registered
  message by the server's constraint field: (generic) Invalid input
  -- duplicate nickname
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
  Detail: Key (nickname)=(n1) already exists.
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_nickname_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
  message by Hibernate's constraint name : That nickname is taken
  message by the server's constraint field: (generic) Invalid input
  -- negative age
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23514
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
  Detail: Failing row contains (4, m4, n4, -1).
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_age_check, getKind() CHECK]: could not execute statement [ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
        org.postgresql.util.PSQLException [SQLState 23514] [ServerErrorMessage.getConstraint() null]: ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
  message by Hibernate's constraint name : Age must be 0 or more
  message by the server's constraint field: (generic) Invalid input
  -- null email
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23502
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
  Detail: Failing row contains (5, null, n5, 30).
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
      org.hibernate.exception.ConstraintViolationException [getConstraintName() email, getKind() NOT_NULL]: could not execute statement [ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
        org.postgresql.util.PSQLException [SQLState 23502] [ServerErrorMessage.getConstraint() null]: ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
  message by Hibernate's constraint name : (generic) Invalid input
  message by the server's constraint field: (generic) Invalid input
== swallow: JPA, catch DataIntegrityViolationException inside @Transactional
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  Detail: Key (email)=(m1) already exists.
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_email_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 25P02
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: current transaction is aborted, commands ignored until end of transaction block
  call threw:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.orm.jpa.JpaSystemException: JDBC exception executing SQL [ERROR: current transaction is aborted, commands ignored until end of transaction block] [select m1_0.id,m1_0.age,m1_0.email,m1_0.nickname from r2app_member m1_0 where m1_0.id=?]
      org.hibernate.exception.GenericJDBCException: JDBC exception executing SQL [ERROR: current transaction is aborted, commands ignored until end of transaction block] [select m1_0.id,m1_0.age,m1_0.email,m1_0.nickname from r2app_member m1_0 where m1_0.id=?]
        org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
          org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  rows with id >= 10: []
== swallow: JdbcTemplate under the JPA transaction manager
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=true
    org.springframework.dao.DuplicateKeyException: StatementCallback; SQL [INSERT INTO r2app_member (id, email) VALUES (21, 'm1')]; ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  insert after the error failed:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.jdbc.UncategorizedSQLException: StatementCallback; uncategorized SQLException for SQL [INSERT INTO r2app_member (id, email) VALUES (22, 'm22')]; SQL state [25P02]; error code [0]; ERROR: current transaction is aborted, commands ignored until end of transaction block
      org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  method returns; the proxy commits
  call returned normally
  rows with id >= 20: []
== swallow: JdbcTemplate under JdbcTransactionManager
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=true
    org.springframework.dao.DuplicateKeyException: StatementCallback; SQL [INSERT INTO r2app_member (id, email) VALUES (31, 'm1')]; ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  insert after the error failed:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.jdbc.UncategorizedSQLException: StatementCallback; uncategorized SQLException for SQL [INSERT INTO r2app_member (id, email) VALUES (32, 'm32')]; SQL state [25P02]; error code [0]; ERROR: current transaction is aborted, commands ignored until end of transaction block
      org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  method returns; the proxy commits
  call returned normally
  rows with id >= 30: []
== retry: REPEATABLE READ debit, JPA, JpaTransactionManager, called directly (no retry)
  attempt 1: read balance 100, version 0
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: method returns; flush and commit happen in the proxy
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: Hibernate transaction: Unable to commit against JDBC Connection; ERROR: could not serialize access due to concurrent update
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100, version 0
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: method returns; flush and commit happen in the proxy
  attempt 2: read balance 100, version 0
  attempt 2: method returns; flush and commit happen in the proxy
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=1}
== retry: REPEATABLE READ debit, JdbcTemplate, JdbcTransactionManager (Spring Boot's default for JDBC-only apps), called directly (no retry)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: UPDATE returned 1; method returns, the proxy commits
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: JDBC commit; ERROR: could not serialize access due to concurrent update
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: UPDATE returned 1; method returns, the proxy commits
  attempt 2: read balance 100
  attempt 2: UPDATE returned 1; method returns, the proxy commits
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=0}
== retry: REPEATABLE READ debit, JdbcTemplate, DataSourceTransactionManager, called directly (no retry)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: UPDATE returned 1; method returns, the proxy commits
  call threw:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.transaction.TransactionSystemException: JDBC commit failed
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: UPDATE returned 1; method returns, the proxy commits
  call threw:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.transaction.TransactionSystemException: JDBC commit failed
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
```

### Startup with `ddl-auto=validate` (3.5)

With Hibernate's `ddl-auto=validate`, the entities were checked against the table definitions after the migration (3.5). On TiDB, `spring.flyway.default-schema=public` was added too.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 23:00:10 JST (2026-12-03T14:00:10Z) / PostgreSQL 18 2026-12-03 23:00:23 JST (2026-12-03T14:00:23Z) / TiDB 2026-12-04 05:39:56 JST (2026-12-03T20:39:56Z) |
| Reproduced on TiDB | 3 runs give the same output (apart from timestamps, startup times and stack-trace lines): `results/tidb/spring_migrate_validate_20261204-054041.txt`, `results/tidb/spring_migrate_validate_20261204-054414.txt`, `results/tidb/spring_migrate_validate_20261204-054747.txt` |
| PostgreSQL 18 vs 17 | The same apart from timestamps, startup times, stack-trace lines and the server version number (checked by script). Log: [spring_migrate_validate_20261203-230035.txt](results/pg18/spring_migrate_validate_20261203-230035.txt) |

PostgreSQL 17 ([spring_migrate_validate_20261203-230023.txt](results/pg17/spring_migrate_validate_20261203-230023.txt); timestamps, startup times and stack-trace lines are left out):

```text
reset: dropped r2app_* tables and type
INFO 1 --- [           main] pgcompat.app.App                         : Starting App v0.1.0 using Java 21.0.13.1 with PID 1 (/app/spring-jpa.jar started by root in /)
INFO 1 --- [           main] pgcompat.app.App                         : No active profile set, falling back to 1 default profile: "default"
INFO 1 --- [           main] org.flywaydb.core.FlywayExecutor         : Database: jdbc:postgresql://pgcompat-pgNN:5432/postgres (PostgreSQL N)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Schema history table "public"."r2app_flyway_history" does not exist yet
INFO 1 --- [           main] o.f.core.internal.command.DbValidate     : Successfully validated 2 migrations (execution time X)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Creating Schema History table "public"."r2app_flyway_history" with baseline ...
INFO 1 --- [           main] o.f.core.internal.command.DbBaseline     : Successfully baselined schema with version: 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Current version of schema "public": 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "1 - init"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "2 - seed"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Successfully applied 2 migrations to schema "public", now at version v2 (execution time X)
INFO 1 --- [           main] pgcompat.app.App                         : Started App
== migrate: Flyway history after startup
  1 v0 << Flyway Baseline >> BASELINE success=true
  2 v1 init SQL success=true
  3 v2 seed SQL success=true
  tasks: [{id=1, title=t1, p=high}, {id=2, title=t2, p=low}, {id=3, title=t3, p=medium}]
```

TiDB ([spring_migrate_validate_20261204-054041.txt](results/tidb/spring_migrate_validate_20261204-054041.txt); the same):

```text
reset: dropped r2app_* tables and type
INFO 1 --- [           main] pgcompat.app.App                         : Starting App v0.1.0 using Java <ip> with PID 1 (/app/spring-jpa.jar started by root in /)
INFO 1 --- [           main] pgcompat.app.App                         : No active profile set, falling back to 1 default profile: "default"
INFO 1 --- [           main] org.flywaydb.core.FlywayExecutor         : Database: jdbc:postgresql://<redacted>:5432/postgres?sslmode=verify-full&sslrootcert=/certs/ca-bundle.crt (PostgreSQL N)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Schema history table "public"."r2app_flyway_history" does not exist yet
INFO 1 --- [           main] o.f.core.internal.command.DbValidate     : Successfully validated 2 migrations (execution time X)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Creating Schema History table "public"."r2app_flyway_history" with baseline ...
INFO 1 --- [           main] o.f.core.internal.command.DbBaseline     : Successfully baselined schema with version: 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Current version of schema "public": 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "1 - init"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "2 - seed"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Successfully applied 2 migrations to schema "public", now at version v2 (execution time X)
INFO 1 --- [           main] pgcompat.app.App                         : Started App
== migrate: Flyway history after startup
  1 v0 << Flyway Baseline >> BASELINE success=true
  2 v1 init SQL success=true
  3 v2 seed SQL success=true
  tasks: [{id=1, title=t1, p=high}, {id=2, title=t2, p=low}, {id=3, title=t3, p=medium}]
```

---

## P1

P1 of the brief (3.3 to 3.5, 5.3 to 5.8). Single-session SQL was run with psql, what JDBC sees with Java, and the two-session cases with the same runner as the experiments above. TiDB was run 3 times, PostgreSQL 17 and 18 once each. The checks added after seeing the P1 results (`r2_probe_numlit`, `r2_probe_tz`, `r2_probe_tztext`, `TzJdbc`, `MetaJdbc`) are in this section too.

### 3.3 ENUM (`sql/r2_p1_enum.sql`)

The declared order is low < medium < high, and the string order of the labels is high < low < medium. On TiDB, comparison operators, ORDER BY, min/max and greatest/least followed the string order. An index does not change this (`BETWEEN 'low' AND 'medium'` shows no difference, because both orders give the same result for this pair). `enum_range`, `enum_first` and `enum_last` give `42883`. The BEFORE/AFTER of `ALTER TYPE ... ADD VALUE` are accepted, and `pg_enum.enumsortorder` is renumbered from 1 in the declared order. Comparison stays in string order.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:51:47 JST (2026-12-03T13:51:47Z) / PostgreSQL 18 2026-12-03 22:52:07 JST (2026-12-03T13:52:07Z) / TiDB 2026-12-04 05:37:09 JST (2026-12-03T20:37:09Z) |
| What was run | [sql/r2_p1_enum.sql](sql/r2_p1_enum.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_p1_enum_20261204-053724.txt`, `results/tidb/r2_p1_enum_20261204-054055.txt`, `results/tidb/r2_p1_enum_20261204-054428.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_p1_enum_20261203-225208.txt](results/pg18/r2_p1_enum_20261203-225208.txt) |

PostgreSQL 17 ([r2_p1_enum_20261203-225149.txt](results/pg17/r2_p1_enum_20261203-225149.txt)):

```text
-- ENUM の深掘り（指示書 3.3）。宣言順は low < medium < high。ラベルの文字列順は high < low < medium
DROP TABLE IF EXISTS r2_e;
NOTICE:  00000: table "r2_e" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TYPE IF EXISTS r2_prio;
NOTICE:  00000: type "r2_prio" does not exist, skipping
LOCATION:  does_not_exist_skipping, dropcmds.c:521
DROP TYPE
CREATE TYPE r2_prio AS ENUM ('low', 'medium', 'high');
CREATE TYPE
CREATE TABLE r2_e (id INT PRIMARY KEY, p r2_prio);
CREATE TABLE
INSERT INTO r2_e VALUES (1, 'high'), (2, 'low'), (3, 'medium'), (4, NULL);
INSERT 0 4
-- 1. 比較演算子
SELECT id, p FROM r2_e WHERE p >= 'medium' ORDER BY id;
 id |   p    
----+--------
  1 | high
  3 | medium
(2 rows)

SELECT id, p FROM r2_e WHERE p > 'low' ORDER BY id;
 id |   p    
----+--------
  1 | high
  3 | medium
(2 rows)

SELECT id, p FROM r2_e WHERE p < 'high' ORDER BY id;
 id |   p    
----+--------
  2 | low
  3 | medium
(2 rows)

SELECT id, p FROM r2_e WHERE p BETWEEN 'low' AND 'medium' ORDER BY id;
 id |   p    
----+--------
  2 | low
  3 | medium
(2 rows)

SELECT id, p FROM r2_e WHERE p IN ('medium', 'high') ORDER BY id;
 id |   p    
----+--------
  1 | high
  3 | medium
(2 rows)

SELECT id, p FROM r2_e WHERE p <> 'low' ORDER BY id;
 id |   p    
----+--------
  1 | high
  3 | medium
(2 rows)

SELECT 'high'::r2_prio > 'low'::r2_prio AS high_gt_low, 'medium'::r2_prio < 'high'::r2_prio AS medium_lt_high;
 high_gt_low | medium_lt_high 
-------------+----------------
 t           | t
(1 row)

-- 2. 並べ替えと集計
SELECT id, p FROM r2_e ORDER BY p, id;
 id |   p    
----+--------
  2 | low
  3 | medium
  1 | high
  4 | 
(4 rows)

SELECT id, p FROM r2_e ORDER BY p DESC NULLS LAST, id;
 id |   p    
----+--------
  1 | high
  3 | medium
  2 | low
  4 | 
(4 rows)

SELECT min(p) AS min_p, max(p) AS max_p FROM r2_e;
 min_p | max_p 
-------+-------
 low   | high
(1 row)

SELECT greatest('low'::r2_prio, 'high'::r2_prio) AS g, least('low'::r2_prio, 'high'::r2_prio) AS l;
  g   |  l  
------+-----
 high | low
(1 row)

-- 3. インデックスを張った後の並べ替えと範囲検索
CREATE INDEX r2_e_p ON r2_e (p);
CREATE INDEX
SELECT id, p FROM r2_e ORDER BY p, id;
 id |   p    
----+--------
  2 | low
  3 | medium
  1 | high
  4 | 
(4 rows)

SELECT id, p FROM r2_e WHERE p >= 'medium' ORDER BY id;
 id |   p    
----+--------
  1 | high
  3 | medium
(2 rows)

SELECT id, p FROM r2_e WHERE p BETWEEN 'low' AND 'medium' ORDER BY id;
 id |   p    
----+--------
  2 | low
  3 | medium
(2 rows)

-- 索引を使わせる（PostgreSQL の設定。TiDB で効くかは分からない）
SET enable_seqscan = off;
SET
SELECT id, p FROM r2_e WHERE p >= 'medium' ORDER BY p, id;
 id |   p    
----+--------
  3 | medium
  1 | high
(2 rows)

SELECT id, p FROM r2_e ORDER BY p, id;
 id |   p    
----+--------
  2 | low
  3 | medium
  1 | high
  4 | 
(4 rows)

RESET enable_seqscan;
RESET
-- 4. ENUM の関数
SELECT enum_range(NULL::r2_prio) AS all_values;
    all_values     
-------------------
 {low,medium,high}
(1 row)

SELECT enum_first(NULL::r2_prio) AS first_value, enum_last(NULL::r2_prio) AS last_value;
 first_value | last_value 
-------------+------------
 low         | high
(1 row)

SELECT enum_range('low'::r2_prio, 'medium'::r2_prio) AS low_to_medium;
 low_to_medium 
---------------
 {low,medium}
(1 row)

-- 5. テキストにキャストした比較（両方とも文字列の順になるはず）
SELECT id, p FROM r2_e WHERE p::text >= 'medium' ORDER BY id;
 id |   p    
----+--------
  3 | medium
(1 row)

SELECT id, p::text AS p_text FROM r2_e WHERE p IS NOT NULL ORDER BY p::text;
 id | p_text 
----+--------
  1 | high
  2 | low
  3 | medium
(3 rows)

-- 6. ALTER TYPE ... ADD VALUE（BEFORE、AFTER、末尾）
ALTER TYPE r2_prio ADD VALUE 'urgent' AFTER 'high';
ALTER TYPE
ALTER TYPE r2_prio ADD VALUE 'none' BEFORE 'low';
ALTER TYPE
ALTER TYPE r2_prio ADD VALUE 'normal' AFTER 'low';
ALTER TYPE
SELECT enum_range(NULL::r2_prio) AS all_values;
              all_values              
--------------------------------------
 {none,low,normal,medium,high,urgent}
(1 row)

SELECT enumlabel, enumsortorder FROM pg_enum
 WHERE enumtypid = (SELECT oid FROM pg_type WHERE typname = 'r2_prio') ORDER BY enumsortorder;
 enumlabel | enumsortorder 
-----------+---------------
 none      |             0
 low       |             1
 normal    |           1.5
 medium    |             2
 high      |             3
 urgent    |             4
(6 rows)

INSERT INTO r2_e VALUES (5, 'urgent'), (6, 'none'), (7, 'normal');
INSERT 0 3
SELECT id, p FROM r2_e ORDER BY p, id;
 id |   p    
----+--------
  6 | none
  2 | low
  7 | normal
  3 | medium
  1 | high
  5 | urgent
  4 | 
(7 rows)

SELECT id, p FROM r2_e WHERE p > 'high' ORDER BY id;
 id |   p    
----+--------
  5 | urgent
(1 row)

SELECT id, p FROM r2_e WHERE p < 'medium' ORDER BY id;
 id |   p    
----+--------
  2 | low
  6 | none
  7 | normal
(3 rows)

-- 7. 宣言に無い値
INSERT INTO r2_e VALUES (8, 'unknown');
ERROR:  22P02: invalid input value for enum r2_prio: "unknown"
LINE 1: INSERT INTO r2_e VALUES (8, 'unknown');
                                    ^
LOCATION:  enum_in, enum.c:129
DROP TABLE r2_e;
DROP TABLE
DROP TYPE r2_prio;
DROP TYPE

# psql exit code: 0
```

TiDB ([r2_p1_enum_20261204-053724.txt](results/tidb/r2_p1_enum_20261204-053724.txt)):

```text
-- ENUM の深掘り（指示書 3.3）。宣言順は low < medium < high。ラベルの文字列順は high < low < medium
DROP TABLE IF EXISTS r2_e;
NOTICE:  00000: table "r2_e" does not exist, skipping
DROP TABLE
DROP TYPE IF EXISTS r2_prio;
DROP TYPE
CREATE TYPE r2_prio AS ENUM ('low', 'medium', 'high');
CREATE TYPE
CREATE TABLE r2_e (id INT PRIMARY KEY, p r2_prio);
CREATE TABLE
INSERT INTO r2_e VALUES (1, 'high'), (2, 'low'), (3, 'medium'), (4, NULL);
INSERT 0 4
-- 1. 比較演算子
SELECT id, p FROM r2_e WHERE p >= 'medium' ORDER BY id;
 id |   p    
----+--------
  3 | medium
(1 row)

SELECT id, p FROM r2_e WHERE p > 'low' ORDER BY id;
 id |   p    
----+--------
  3 | medium
(1 row)

SELECT id, p FROM r2_e WHERE p < 'high' ORDER BY id;
 id | p 
----+---
(0 rows)

SELECT id, p FROM r2_e WHERE p BETWEEN 'low' AND 'medium' ORDER BY id;
 id |   p    
----+--------
  2 | low
  3 | medium
(2 rows)

SELECT id, p FROM r2_e WHERE p IN ('medium', 'high') ORDER BY id;
 id |   p    
----+--------
  1 | high
  3 | medium
(2 rows)

SELECT id, p FROM r2_e WHERE p <> 'low' ORDER BY id;
 id |   p    
----+--------
  1 | high
  3 | medium
(2 rows)

SELECT 'high'::r2_prio > 'low'::r2_prio AS high_gt_low, 'medium'::r2_prio < 'high'::r2_prio AS medium_lt_high;
 high_gt_low | medium_lt_high 
-------------+----------------
 f           | f
(1 row)

-- 2. 並べ替えと集計
SELECT id, p FROM r2_e ORDER BY p, id;
 id |   p    
----+--------
  1 | high
  2 | low
  3 | medium
  4 | 
(4 rows)

SELECT id, p FROM r2_e ORDER BY p DESC NULLS LAST, id;
 id |   p    
----+--------
  3 | medium
  2 | low
  1 | high
  4 | 
(4 rows)

SELECT min(p) AS min_p, max(p) AS max_p FROM r2_e;
 min_p | max_p  
-------+--------
 high  | medium
(1 row)

SELECT greatest('low'::r2_prio, 'high'::r2_prio) AS g, least('low'::r2_prio, 'high'::r2_prio) AS l;
  g  |  l   
-----+------
 low | high
(1 row)

-- 3. インデックスを張った後の並べ替えと範囲検索
CREATE INDEX r2_e_p ON r2_e (p);
CREATE INDEX
SELECT id, p FROM r2_e ORDER BY p, id;
 id |   p    
----+--------
  1 | high
  2 | low
  3 | medium
  4 | 
(4 rows)

SELECT id, p FROM r2_e WHERE p >= 'medium' ORDER BY id;
 id |   p    
----+--------
  3 | medium
(1 row)

SELECT id, p FROM r2_e WHERE p BETWEEN 'low' AND 'medium' ORDER BY id;
 id |   p    
----+--------
  2 | low
  3 | medium
(2 rows)

-- 索引を使わせる（PostgreSQL の設定。TiDB で効くかは分からない）
SET enable_seqscan = off;
SET
SELECT id, p FROM r2_e WHERE p >= 'medium' ORDER BY p, id;
 id |   p    
----+--------
  3 | medium
(1 row)

SELECT id, p FROM r2_e ORDER BY p, id;
 id |   p    
----+--------
  1 | high
  2 | low
  3 | medium
  4 | 
(4 rows)

RESET enable_seqscan;
RESET
-- 4. ENUM の関数
SELECT enum_range(NULL::r2_prio) AS all_values;
ERROR:  42883: function enum_range(public.r2_prio) does not exist
HINT:  No function matches the given name and argument types. You might need to add explicit type casts.
SELECT enum_first(NULL::r2_prio) AS first_value, enum_last(NULL::r2_prio) AS last_value;
ERROR:  42883: function enum_first(public.r2_prio) does not exist
HINT:  No function matches the given name and argument types. You might need to add explicit type casts.
SELECT enum_range('low'::r2_prio, 'medium'::r2_prio) AS low_to_medium;
ERROR:  42883: function enum_range(public.r2_prio, public.r2_prio) does not exist
HINT:  No function matches the given name and argument types. You might need to add explicit type casts.
-- 5. テキストにキャストした比較（両方とも文字列の順になるはず）
SELECT id, p FROM r2_e WHERE p::text >= 'medium' ORDER BY id;
 id |   p    
----+--------
  3 | medium
(1 row)

SELECT id, p::text AS p_text FROM r2_e WHERE p IS NOT NULL ORDER BY p::text;
 id | p_text 
----+--------
  1 | high
  2 | low
  3 | medium
(3 rows)

-- 6. ALTER TYPE ... ADD VALUE（BEFORE、AFTER、末尾）
ALTER TYPE r2_prio ADD VALUE 'urgent' AFTER 'high';
ALTER TYPE
ALTER TYPE r2_prio ADD VALUE 'none' BEFORE 'low';
ALTER TYPE
ALTER TYPE r2_prio ADD VALUE 'normal' AFTER 'low';
ALTER TYPE
SELECT enum_range(NULL::r2_prio) AS all_values;
ERROR:  42883: function enum_range(public.r2_prio) does not exist
HINT:  No function matches the given name and argument types. You might need to add explicit type casts.
SELECT enumlabel, enumsortorder FROM pg_enum
 WHERE enumtypid = (SELECT oid FROM pg_type WHERE typname = 'r2_prio') ORDER BY enumsortorder;
 enumlabel | enumsortorder 
-----------+---------------
 none      |             1
 low       |             2
 normal    |             3
 medium    |             4
 high      |             5
 urgent    |             6
(6 rows)

INSERT INTO r2_e VALUES (5, 'urgent'), (6, 'none'), (7, 'normal');
INSERT 0 3
SELECT id, p FROM r2_e ORDER BY p, id;
 id |   p    
----+--------
  1 | high
  2 | low
  3 | medium
  6 | none
  7 | normal
  5 | urgent
  4 | 
(7 rows)

SELECT id, p FROM r2_e WHERE p > 'high' ORDER BY id;
 id |   p    
----+--------
  2 | low
  3 | medium
  5 | urgent
  6 | none
  7 | normal
(5 rows)

SELECT id, p FROM r2_e WHERE p < 'medium' ORDER BY id;
 id |  p   
----+------
  1 | high
  2 | low
(2 rows)

-- 7. 宣言に無い値
INSERT INTO r2_e VALUES (8, 'unknown');
ERROR:  22P02: invalid input value for enum r2_prio: "unknown"
DROP TABLE r2_e;
DROP TABLE
DROP TYPE r2_prio;
DROP TYPE

# psql exit code: 0
```

### 3.4 Types (`sql/r2_p1_types.sql`)

`pg_typeof(1::smallint)` is integer. A SMALLINT column itself is smallint, but expressions such as `v::smallint` and `v + v` are integer and give no error when out of range (`v + v` is 65534, `32768::smallint` is 32768, `'40000'::smallint` is 40000). `2147483648::smallint` gives `integer out of range`. Assignment to the column is the same as round 1's Case 1, and out-of-range values were rejected.

CHAR(3) becomes `character varying` and is not padded with spaces. `'a'::char(3) = 'a  '` is f (PostgreSQL: t), `octet_length('a'::char(3))` is 1 (PostgreSQL: 3), and inserting `'ab '` keeps the trailing space. REAL becomes `double precision`. `r = 0.1` is t (PostgreSQL: f), and `0.1::real + 0.2::real` is 0.30000000000000004 (PostgreSQL: 0.3). `1e39::real` gives `22P02 invalid input syntax for type NUMERIC` (from the handling of literals in exponent notation; see `r2_probe_numlit` below). INTEGER and BIGINT overflow is the same.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:51:49 JST (2026-12-03T13:51:49Z) / PostgreSQL 18 2026-12-03 22:52:08 JST (2026-12-03T13:52:08Z) / TiDB 2026-12-04 05:37:24 JST (2026-12-03T20:37:24Z) |
| What was run | [sql/r2_p1_types.sql](sql/r2_p1_types.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_p1_types_20261204-053736.txt`, `results/tidb/r2_p1_types_20261204-054108.txt`, `results/tidb/r2_p1_types_20261204-054441.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_p1_types_20261203-225210.txt](results/pg18/r2_p1_types_20261203-225210.txt) |

PostgreSQL 17 ([r2_p1_types_20261203-225151.txt](results/pg17/r2_p1_types_20261203-225151.txt)):

```text
-- 型の深掘り（指示書 3.4）。JDBC から見た型は java/P1Jdbc.java で確かめる
DROP TABLE IF EXISTS r2_t;
NOTICE:  00000: table "r2_t" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_t (id INT PRIMARY KEY, v SMALLINT, c CHAR(3), vc VARCHAR(3), r REAL, d DOUBLE PRECISION);
CREATE TABLE
INSERT INTO r2_t VALUES (1, 32767, 'a', 'a', 0.1, 0.1);
INSERT 0 1
-- 1. 式の結果の型
SELECT pg_typeof(1::smallint) AS lit_smallint, pg_typeof(1::int2) AS lit_int2, pg_typeof(1) AS lit_int;
 lit_smallint | lit_int2 | lit_int 
--------------+----------+---------
 smallint     | smallint | integer
(1 row)

SELECT pg_typeof(v) AS col, pg_typeof(v::smallint) AS cast_col, pg_typeof(v + 1) AS plus_int, pg_typeof(v + v) AS plus_self FROM r2_t;
ERROR:  22003: smallint out of range
LOCATION:  int2pl, int.c:942
SELECT pg_typeof(sum(v)) AS sum_t, pg_typeof(avg(v)) AS avg_t, pg_typeof(count(*)) AS count_t, pg_typeof(max(v)) AS max_t FROM r2_t;
 sum_t  |  avg_t  | count_t |  max_t   
--------+---------+---------+----------
 bigint | numeric | bigint  | smallint
(1 row)

-- 2. SMALLINT の範囲を超える式（列を通らない）
SELECT v + 1 AS v_plus_1 FROM r2_t;
 v_plus_1 
----------
    32768
(1 row)

SELECT v + v AS v_plus_v FROM r2_t;
ERROR:  22003: smallint out of range
LOCATION:  int2pl, int.c:942
SELECT v * 2::smallint AS v_times_2 FROM r2_t;
ERROR:  22003: smallint out of range
LOCATION:  int2mul, int.c:970
SELECT 32768::smallint AS s1;
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
SELECT (-32769)::smallint AS s2;
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
SELECT 2147483648::smallint AS s3;
ERROR:  22003: smallint out of range
LOCATION:  int82, int8.c:1305
SELECT '40000'::smallint AS s4;
ERROR:  22003: value "40000" is out of range for type smallint
LINE 1: SELECT '40000'::smallint AS s4;
               ^
LOCATION:  pg_strtoint16_safe, numutils.c:348
SELECT CAST(40000 AS smallint) AS s5;
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
-- 3. 列への代入（第1ラウンドの Case 1 の再確認）
UPDATE r2_t SET v = v + 1 WHERE id = 1;
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
INSERT INTO r2_t (id, v) VALUES (2, 40000);
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
SELECT id, v FROM r2_t ORDER BY id;
 id |   v   
----+-------
  1 | 32767
(1 row)

-- 4. INTEGER と BIGINT のオーバーフロー
SELECT 2147483647 + 1 AS int_overflow;
ERROR:  22003: integer out of range
LOCATION:  int4pl, int.c:827
SELECT 2147483647::int * 2 AS int_mul;
ERROR:  22003: integer out of range
LOCATION:  int4mul, int.c:855
SELECT (-2147483648)::int / (-1) AS int_div;
ERROR:  22003: integer out of range
LOCATION:  int4div, int.c:886
SELECT 9223372036854775807 + 1 AS bigint_overflow;
ERROR:  22003: bigint out of range
LOCATION:  int84pl, int8.c:927
SELECT 9223372036854775807::bigint * 2 AS bigint_mul;
ERROR:  22003: bigint out of range
LOCATION:  int84mul, int8.c:955
SELECT sum(x) AS sum_int, pg_typeof(sum(x)) AS sum_type FROM (VALUES (2147483647), (1)) AS t(x);
  sum_int   | sum_type 
------------+----------
 2147483648 | bigint
(1 row)

SELECT abs((-2147483648)::int) AS abs_min_int;
ERROR:  22003: integer out of range
LOCATION:  int4abs, int.c:1226
-- 5. CHAR(n)（公式: VARCHAR として保存し、空白で埋めない）
SELECT 'a'::char(3) = 'a  ' AS eq_padded, 'a'::char(3) = 'a' AS eq_plain, 'a '::varchar = 'a' AS varchar_trailing;
 eq_padded | eq_plain | varchar_trailing 
-----------+----------+------------------
 t         | t        | f
(1 row)

SELECT length('a'::char(3)) AS len, octet_length('a'::char(3)) AS octets, 'a'::char(3) || 'b' AS concat;
 len | octets | concat 
-----+--------+--------
   1 |      3 | ab
(1 row)

SELECT '[' || c || ']' AS c_bracket, length(c) AS c_len, c = 'a  ' AS c_eq_padded, c = vc AS c_eq_vc FROM r2_t WHERE id = 1;
 c_bracket | c_len | c_eq_padded | c_eq_vc 
-----------+-------+-------------+---------
 [a]       |     1 | t           | t
(1 row)

SELECT pg_typeof(c) AS c_type, pg_typeof('a'::char(3)) AS lit_type FROM r2_t WHERE id = 1;
  c_type   | lit_type  
-----------+-----------
 character | character
(1 row)

SELECT 'abcd'::char(3) AS truncated_cast;
 truncated_cast 
----------------
 abc
(1 row)

INSERT INTO r2_t (id, c) VALUES (3, 'abcd');
ERROR:  22001: value too long for type character(3)
LOCATION:  bpchar, varchar.c:310
INSERT INTO r2_t (id, c) VALUES (4, 'ab ');
INSERT 0 1
SELECT id, '[' || c || ']' AS c_bracket FROM r2_t WHERE id IN (3, 4) ORDER BY id;
 id | c_bracket 
----+-----------
  4 | [ab]
(1 row)

-- 6. REAL（公式: DOUBLE PRECISION として保存）
SELECT r, d, r = d AS r_eq_d, r = 0.1 AS r_eq_lit, r::numeric AS r_numeric FROM r2_t WHERE id = 1;
  r  |  d  | r_eq_d | r_eq_lit | r_numeric 
-----+-----+--------+----------+-----------
 0.1 | 0.1 | f      | f        |       0.1
(1 row)

SELECT pg_typeof(r) AS r_type, pg_typeof(r + 1) AS r_plus_type FROM r2_t WHERE id = 1;
 r_type |   r_plus_type    
--------+------------------
 real   | double precision
(1 row)

SELECT 0.1::real AS real_lit, 16777217::real AS real_big, 1e39::real AS real_over;
ERROR:  22003: "1000000000000000000000000000000000000000" is out of range for type real
LOCATION:  float4in_internal, float.c:278
SELECT 0.1::real + 0.2::real AS real_sum, 0.1::float8 + 0.2::float8 AS double_sum;
 real_sum |     double_sum      
----------+---------------------
      0.3 | 0.30000000000000004
(1 row)

DROP TABLE r2_t;
DROP TABLE

# psql exit code: 0
```

TiDB ([r2_p1_types_20261204-053736.txt](results/tidb/r2_p1_types_20261204-053736.txt)):

```text
-- 型の深掘り（指示書 3.4）。JDBC から見た型は java/P1Jdbc.java で確かめる
DROP TABLE IF EXISTS r2_t;
NOTICE:  00000: table "r2_t" does not exist, skipping
DROP TABLE
CREATE TABLE r2_t (id INT PRIMARY KEY, v SMALLINT, c CHAR(3), vc VARCHAR(3), r REAL, d DOUBLE PRECISION);
CREATE TABLE
INSERT INTO r2_t VALUES (1, 32767, 'a', 'a', 0.1, 0.1);
INSERT 0 1
-- 1. 式の結果の型
SELECT pg_typeof(1::smallint) AS lit_smallint, pg_typeof(1::int2) AS lit_int2, pg_typeof(1) AS lit_int;
 lit_smallint | lit_int2 | lit_int 
--------------+----------+---------
 integer      | integer  | integer
(1 row)

SELECT pg_typeof(v) AS col, pg_typeof(v::smallint) AS cast_col, pg_typeof(v + 1) AS plus_int, pg_typeof(v + v) AS plus_self FROM r2_t;
   col    | cast_col | plus_int | plus_self 
----------+----------+----------+-----------
 smallint | integer  | integer  | integer
(1 row)

SELECT pg_typeof(sum(v)) AS sum_t, pg_typeof(avg(v)) AS avg_t, pg_typeof(count(*)) AS count_t, pg_typeof(max(v)) AS max_t FROM r2_t;
 sum_t  |  avg_t  | count_t |  max_t   
--------+---------+---------+----------
 bigint | numeric | bigint  | smallint
(1 row)

-- 2. SMALLINT の範囲を超える式（列を通らない）
SELECT v + 1 AS v_plus_1 FROM r2_t;
 v_plus_1 
----------
    32768
(1 row)

SELECT v + v AS v_plus_v FROM r2_t;
 v_plus_v 
----------
    65534
(1 row)

SELECT v * 2::smallint AS v_times_2 FROM r2_t;
 v_times_2 
-----------
     65534
(1 row)

SELECT 32768::smallint AS s1;
  s1   
-------
 32768
(1 row)

SELECT (-32769)::smallint AS s2;
   s2   
--------
 -32769
(1 row)

SELECT 2147483648::smallint AS s3;
ERROR:  22003: integer out of range
SELECT '40000'::smallint AS s4;
  s4   
-------
 40000
(1 row)

SELECT CAST(40000 AS smallint) AS s5;
  s5   
-------
 40000
(1 row)

-- 3. 列への代入（第1ラウンドの Case 1 の再確認）
UPDATE r2_t SET v = v + 1 WHERE id = 1;
ERROR:  22003: smallint out of range
INSERT INTO r2_t (id, v) VALUES (2, 40000);
ERROR:  22003: smallint out of range
SELECT id, v FROM r2_t ORDER BY id;
 id |   v   
----+-------
  1 | 32767
(1 row)

-- 4. INTEGER と BIGINT のオーバーフロー
SELECT 2147483647 + 1 AS int_overflow;
ERROR:  22003: integer out of range
SELECT 2147483647::int * 2 AS int_mul;
ERROR:  22003: integer out of range
SELECT (-2147483648)::int / (-1) AS int_div;
ERROR:  22003: integer out of range
SELECT 9223372036854775807 + 1 AS bigint_overflow;
ERROR:  22003: bigint out of range
SELECT 9223372036854775807::bigint * 2 AS bigint_mul;
ERROR:  22003: bigint out of range
SELECT sum(x) AS sum_int, pg_typeof(sum(x)) AS sum_type FROM (VALUES (2147483647), (1)) AS t(x);
  sum_int   | sum_type 
------------+----------
 2147483648 | bigint
(1 row)

SELECT abs((-2147483648)::int) AS abs_min_int;
ERROR:  22003: integer out of range
-- 5. CHAR(n)（公式: VARCHAR として保存し、空白で埋めない）
SELECT 'a'::char(3) = 'a  ' AS eq_padded, 'a'::char(3) = 'a' AS eq_plain, 'a '::varchar = 'a' AS varchar_trailing;
 eq_padded | eq_plain | varchar_trailing 
-----------+----------+------------------
 f         | t        | f
(1 row)

SELECT length('a'::char(3)) AS len, octet_length('a'::char(3)) AS octets, 'a'::char(3) || 'b' AS concat;
 len | octets | concat 
-----+--------+--------
   1 |      1 | ab
(1 row)

SELECT '[' || c || ']' AS c_bracket, length(c) AS c_len, c = 'a  ' AS c_eq_padded, c = vc AS c_eq_vc FROM r2_t WHERE id = 1;
 c_bracket | c_len | c_eq_padded | c_eq_vc 
-----------+-------+-------------+---------
 [a]       |     1 | f           | t
(1 row)

SELECT pg_typeof(c) AS c_type, pg_typeof('a'::char(3)) AS lit_type FROM r2_t WHERE id = 1;
      c_type       |     lit_type      
-------------------+-------------------
 character varying | character varying
(1 row)

SELECT 'abcd'::char(3) AS truncated_cast;
 truncated_cast 
----------------
 abc
(1 row)

INSERT INTO r2_t (id, c) VALUES (3, 'abcd');
ERROR:  22001: value too long for type character varying(3)
INSERT INTO r2_t (id, c) VALUES (4, 'ab ');
INSERT 0 1
SELECT id, '[' || c || ']' AS c_bracket FROM r2_t WHERE id IN (3, 4) ORDER BY id;
 id | c_bracket 
----+-----------
  4 | [ab ]
(1 row)

-- 6. REAL（公式: DOUBLE PRECISION として保存）
SELECT r, d, r = d AS r_eq_d, r = 0.1 AS r_eq_lit, r::numeric AS r_numeric FROM r2_t WHERE id = 1;
  r  |  d  | r_eq_d | r_eq_lit | r_numeric 
-----+-----+--------+----------+-----------
 0.1 | 0.1 | t      | t        |       0.1
(1 row)

SELECT pg_typeof(r) AS r_type, pg_typeof(r + 1) AS r_plus_type FROM r2_t WHERE id = 1;
      r_type      |   r_plus_type    
------------------+------------------
 double precision | double precision
(1 row)

SELECT 0.1::real AS real_lit, 16777217::real AS real_big, 1e39::real AS real_over;
ERROR:  22P02: invalid input syntax for type NUMERIC: "1e39"
SELECT 0.1::real + 0.2::real AS real_sum, 0.1::float8 + 0.2::float8 AS double_sum;
      real_sum       |     double_sum      
---------------------+---------------------
 0.30000000000000004 | 0.30000000000000004
(1 row)

DROP TABLE r2_t;
DROP TABLE

# psql exit code: 0
```

### 5.5 Numbers (`sql/r2_p1_numeric.sql`)

Division by zero, integer division and remainder, rounding, tax-inclusive amounts and pro-rating are the same. There were 3 differences. The `22003` for `12345.6::numeric(5,2)` has no DETAIL. `1e20::numeric * 1e20` gives `22003 numeric field overflow: result of multiplication exceeds numeric capacity` (PostgreSQL returns a 41-digit value). `'NaN'::numeric` gives `22P02`.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:51:51 JST (2026-12-03T13:51:51Z) / PostgreSQL 18 2026-12-03 22:52:11 JST (2026-12-03T13:52:11Z) / TiDB 2026-12-04 05:37:36 JST (2026-12-03T20:37:36Z) |
| What was run | [sql/r2_p1_numeric.sql](sql/r2_p1_numeric.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_p1_numeric_20261204-053746.txt`, `results/tidb/r2_p1_numeric_20261204-054118.txt`, `results/tidb/r2_p1_numeric_20261204-054451.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_p1_numeric_20261203-225212.txt](results/pg18/r2_p1_numeric_20261203-225212.txt) |

PostgreSQL 17 ([r2_p1_numeric_20261203-225153.txt](results/pg17/r2_p1_numeric_20261203-225153.txt)):

```text
-- 数値の意味（指示書 5.5）
-- 1. 0 による割り算（PostgreSQL は 22012。MySQL 系は NULL を返す）
SELECT 1 / 0 AS int_div0;
ERROR:  22012: division by zero
LOCATION:  int4div, int.c:870
SELECT 1.0 / 0 AS numeric_div0;
ERROR:  22012: division by zero
LOCATION:  div_var, numeric.c:8957
SELECT 1::float8 / 0 AS float_div0;
ERROR:  22012: division by zero
LOCATION:  float_zero_divide_error, float.c:97
SELECT 5 % 0 AS mod0;
ERROR:  22012: division by zero
LOCATION:  int4mod, int.c:1166
-- 2. 整数の割り算と剰余
SELECT 5 / 2 AS int_div, -5 / 2 AS neg_int_div, 5 % 3 AS mod, -5 % 3 AS neg_mod, pg_typeof(5 / 2) AS int_div_type;
 int_div | neg_int_div | mod | neg_mod | int_div_type 
---------+-------------+-----+---------+--------------
       2 |          -2 |   2 |      -2 | integer
(1 row)

SELECT 5.0 / 2 AS numeric_div, 5 / 2.0 AS numeric_div2, 5::float8 / 2 AS float_div;
    numeric_div     |    numeric_div2    | float_div 
--------------------+--------------------+-----------
 2.5000000000000000 | 2.5000000000000000 |       2.5
(1 row)

SELECT div(5, 2) AS div_fn, div(-5, 2) AS div_neg, mod(-5, 3) AS mod_fn;
 div_fn | div_neg | mod_fn 
--------+---------+--------
      2 |      -2 |     -2
(1 row)

-- 3. 丸め
SELECT round(2.5) AS r_2_5, round(-2.5) AS r_m2_5, round(3.5) AS r_3_5, round(0.5) AS r_0_5;
 r_2_5 | r_m2_5 | r_3_5 | r_0_5 
-------+--------+-------+-------
     3 |     -3 |     4 |     1
(1 row)

SELECT round(2.5::float8) AS f_2_5, round(-2.5::float8) AS f_m2_5, round(3.5::float8) AS f_3_5, round(0.5::float8) AS f_0_5;
 f_2_5 | f_m2_5 | f_3_5 | f_0_5 
-------+--------+-------+-------
     2 |     -2 |     4 |     0
(1 row)

SELECT round(2.345, 2) AS r2_345, round(-2.345, 2) AS rm2_345, round(1234.5, -1) AS r_tens, round(1235, -1) AS r_tens_int;
 r2_345 | rm2_345 | r_tens | r_tens_int 
--------+---------+--------+------------
   2.35 |   -2.35 |   1230 |       1240
(1 row)

SELECT pg_typeof(round(2.5)) AS t_round_num, pg_typeof(round(2.5::float8)) AS t_round_float, pg_typeof(round(2.345, 2)) AS t_round_n;
 t_round_num |  t_round_float   | t_round_n 
-------------+------------------+-----------
 numeric     | double precision | numeric
(1 row)

SELECT trunc(2.7) AS t1, trunc(-2.7) AS t2, trunc(2.345, 2) AS t3, ceil(-2.5) AS c1, floor(-2.5) AS f1;
 t1 | t2 |  t3  | c1 | f1 
----+----+------+----+----
  2 | -2 | 2.34 | -2 | -3
(1 row)

SELECT 2.5::int AS num_to_int, (-2.5)::int AS neg_num_to_int, 3.5::int AS num_to_int2, 2.5::float8::int AS float_to_int, 3.5::float8::int AS float_to_int2;
 num_to_int | neg_num_to_int | num_to_int2 | float_to_int | float_to_int2 
------------+----------------+-------------+--------------+---------------
          3 |             -3 |           4 |            2 |             4
(1 row)

-- 4. NUMERIC の桁とスケール
SELECT 1::numeric / 3 AS one_third, 10::numeric(10,2) / 3 AS div_scale, 1.10::numeric(5,2) * 1.1 AS mul_scale;
       one_third        |     div_scale      | mul_scale 
------------------------+--------------------+-----------
 0.33333333333333333333 | 3.3333333333333333 |     1.210
(1 row)

SELECT 0.1 + 0.2 AS num_sum, 0.1 + 0.2 = 0.3 AS num_exact, 0.1::float8 + 0.2::float8 = 0.3::float8 AS float_exact;
 num_sum | num_exact | float_exact 
---------+-----------+-------------
     0.3 | t         | f
(1 row)

SELECT 123.456::numeric(5,2) AS cast_rounds, 123.455::numeric(5,2) AS cast_half;
 cast_rounds | cast_half 
-------------+-----------
      123.46 |    123.46
(1 row)

SELECT 12345.6::numeric(5,2) AS cast_overflow;
ERROR:  22003: numeric field overflow
DETAIL:  A field with precision 5, scale 2 must round to an absolute value less than 10^3.
LOCATION:  apply_typmod, numeric.c:8018
SELECT 1e20::numeric * 1e20 AS big_mul, sqrt(2::numeric) AS sqrt2;
                  big_mul                  |       sqrt2       
-------------------------------------------+-------------------
 10000000000000000000000000000000000000000 | 1.414213562373095
(1 row)

SELECT 'NaN'::numeric AS nan, 'Infinity'::float8 AS inf;
 nan |   inf    
-----+----------
 NaN | Infinity
(1 row)

-- 5. 税込金額（税率 10%）
DROP TABLE IF EXISTS r2_price;
NOTICE:  00000: table "r2_price" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_price (id INT PRIMARY KEY, price NUMERIC(10,0));
CREATE TABLE
INSERT INTO r2_price VALUES (1, 198), (2, 1980), (3, 105), (4, 15), (5, 5);
INSERT 0 5
SELECT id, price, price * 1.10 AS with_tax, round(price * 1.10) AS rounded, trunc(price * 1.10) AS truncated,
       floor(price * 1.1) AS floored, ceil(price * 1.1) AS ceiled, (price * 1.1)::int AS cast_int
  FROM r2_price ORDER BY id;
 id | price | with_tax | rounded | truncated | floored | ceiled | cast_int 
----+-------+----------+---------+-----------+---------+--------+----------
  1 |   198 |   217.80 |     218 |       217 |     217 |    218 |      218
  2 |  1980 |  2178.00 |    2178 |      2178 |    2178 |   2178 |     2178
  3 |   105 |   115.50 |     116 |       115 |     115 |    116 |      116
  4 |    15 |    16.50 |      17 |        16 |      16 |     17 |       17
  5 |     5 |     5.50 |       6 |         5 |       5 |      6 |        6
(5 rows)

SELECT id, price * 110 / 100 AS numeric_style, price::int * 110 / 100 AS int_style FROM r2_price ORDER BY id;
 id |     numeric_style     | int_style 
----+-----------------------+-----------
  1 |  217.8000000000000000 |       217
  2 | 2178.0000000000000000 |      2178
  3 |  115.5000000000000000 |       115
  4 |   16.5000000000000000 |        16
  5 |    5.5000000000000000 |         5
(5 rows)

SELECT sum(round(price * 1.1)) AS sum_rounded, round(sum(price) * 1.1) AS rounded_sum FROM r2_price;
 sum_rounded | rounded_sum 
-------------+-------------
        2535 |        2533
(1 row)

-- 6. 按分（1000 円を 3 人で分ける）
SELECT 1000 / 3 AS each_int, 1000 % 3 AS remainder, 1000::numeric / 3 AS each_numeric, round(1000::numeric / 3) * 3 AS total_after_round;
 each_int | remainder |     each_numeric     | total_after_round 
----------+-----------+----------------------+-------------------
      333 |         1 | 333.3333333333333333 |               999
(1 row)

SELECT g, round(1000::numeric * g / 3) - round(1000::numeric * (g - 1) / 3) AS share FROM generate_series(1, 3) AS g ORDER BY g;
 g | share 
---+-------
 1 |   333
 2 |   334
 3 |   333
(3 rows)

DROP TABLE r2_price;
DROP TABLE

# psql exit code: 0
```

TiDB ([r2_p1_numeric_20261204-053746.txt](results/tidb/r2_p1_numeric_20261204-053746.txt)):

```text
-- 数値の意味（指示書 5.5）
-- 1. 0 による割り算（PostgreSQL は 22012。MySQL 系は NULL を返す）
SELECT 1 / 0 AS int_div0;
ERROR:  22012: division by zero
SELECT 1.0 / 0 AS numeric_div0;
ERROR:  22012: division by zero
SELECT 1::float8 / 0 AS float_div0;
ERROR:  22012: division by zero
SELECT 5 % 0 AS mod0;
ERROR:  22012: division by zero
-- 2. 整数の割り算と剰余
SELECT 5 / 2 AS int_div, -5 / 2 AS neg_int_div, 5 % 3 AS mod, -5 % 3 AS neg_mod, pg_typeof(5 / 2) AS int_div_type;
 int_div | neg_int_div | mod | neg_mod | int_div_type 
---------+-------------+-----+---------+--------------
       2 |          -2 |   2 |      -2 | integer
(1 row)

SELECT 5.0 / 2 AS numeric_div, 5 / 2.0 AS numeric_div2, 5::float8 / 2 AS float_div;
    numeric_div     |    numeric_div2    | float_div 
--------------------+--------------------+-----------
 2.5000000000000000 | 2.5000000000000000 |       2.5
(1 row)

SELECT div(5, 2) AS div_fn, div(-5, 2) AS div_neg, mod(-5, 3) AS mod_fn;
 div_fn | div_neg | mod_fn 
--------+---------+--------
      2 |      -2 |     -2
(1 row)

-- 3. 丸め
SELECT round(2.5) AS r_2_5, round(-2.5) AS r_m2_5, round(3.5) AS r_3_5, round(0.5) AS r_0_5;
 r_2_5 | r_m2_5 | r_3_5 | r_0_5 
-------+--------+-------+-------
     3 |     -3 |     4 |     1
(1 row)

SELECT round(2.5::float8) AS f_2_5, round(-2.5::float8) AS f_m2_5, round(3.5::float8) AS f_3_5, round(0.5::float8) AS f_0_5;
 f_2_5 | f_m2_5 | f_3_5 | f_0_5 
-------+--------+-------+-------
     2 |     -2 |     4 |     0
(1 row)

SELECT round(2.345, 2) AS r2_345, round(-2.345, 2) AS rm2_345, round(1234.5, -1) AS r_tens, round(1235, -1) AS r_tens_int;
 r2_345 | rm2_345 | r_tens | r_tens_int 
--------+---------+--------+------------
   2.35 |   -2.35 |   1230 |       1240
(1 row)

SELECT pg_typeof(round(2.5)) AS t_round_num, pg_typeof(round(2.5::float8)) AS t_round_float, pg_typeof(round(2.345, 2)) AS t_round_n;
 t_round_num |  t_round_float   | t_round_n 
-------------+------------------+-----------
 numeric     | double precision | numeric
(1 row)

SELECT trunc(2.7) AS t1, trunc(-2.7) AS t2, trunc(2.345, 2) AS t3, ceil(-2.5) AS c1, floor(-2.5) AS f1;
 t1 | t2 |  t3  | c1 | f1 
----+----+------+----+----
  2 | -2 | 2.34 | -2 | -3
(1 row)

SELECT 2.5::int AS num_to_int, (-2.5)::int AS neg_num_to_int, 3.5::int AS num_to_int2, 2.5::float8::int AS float_to_int, 3.5::float8::int AS float_to_int2;
 num_to_int | neg_num_to_int | num_to_int2 | float_to_int | float_to_int2 
------------+----------------+-------------+--------------+---------------
          3 |             -3 |           4 |            2 |             4
(1 row)

-- 4. NUMERIC の桁とスケール
SELECT 1::numeric / 3 AS one_third, 10::numeric(10,2) / 3 AS div_scale, 1.10::numeric(5,2) * 1.1 AS mul_scale;
       one_third        |     div_scale      | mul_scale 
------------------------+--------------------+-----------
 0.33333333333333333333 | 3.3333333333333333 |     1.210
(1 row)

SELECT 0.1 + 0.2 AS num_sum, 0.1 + 0.2 = 0.3 AS num_exact, 0.1::float8 + 0.2::float8 = 0.3::float8 AS float_exact;
 num_sum | num_exact | float_exact 
---------+-----------+-------------
     0.3 | t         | f
(1 row)

SELECT 123.456::numeric(5,2) AS cast_rounds, 123.455::numeric(5,2) AS cast_half;
 cast_rounds | cast_half 
-------------+-----------
      123.46 |    123.46
(1 row)

SELECT 12345.6::numeric(5,2) AS cast_overflow;
ERROR:  22003: numeric field overflow
SELECT 1e20::numeric * 1e20 AS big_mul, sqrt(2::numeric) AS sqrt2;
ERROR:  22003: numeric field overflow: result of multiplication exceeds numeric capacity
SELECT 'NaN'::numeric AS nan, 'Infinity'::float8 AS inf;
ERROR:  22P02: invalid input syntax for type numeric: "NaN"
-- 5. 税込金額（税率 10%）
DROP TABLE IF EXISTS r2_price;
NOTICE:  00000: table "r2_price" does not exist, skipping
DROP TABLE
CREATE TABLE r2_price (id INT PRIMARY KEY, price NUMERIC(10,0));
CREATE TABLE
INSERT INTO r2_price VALUES (1, 198), (2, 1980), (3, 105), (4, 15), (5, 5);
INSERT 0 5
SELECT id, price, price * 1.10 AS with_tax, round(price * 1.10) AS rounded, trunc(price * 1.10) AS truncated,
       floor(price * 1.1) AS floored, ceil(price * 1.1) AS ceiled, (price * 1.1)::int AS cast_int
  FROM r2_price ORDER BY id;
 id | price | with_tax | rounded | truncated | floored | ceiled | cast_int 
----+-------+----------+---------+-----------+---------+--------+----------
  1 |   198 |   217.80 |     218 |       217 |     217 |    218 |      218
  2 |  1980 |  2178.00 |    2178 |      2178 |    2178 |   2178 |     2178
  3 |   105 |   115.50 |     116 |       115 |     115 |    116 |      116
  4 |    15 |    16.50 |      17 |        16 |      16 |     17 |       17
  5 |     5 |     5.50 |       6 |         5 |       5 |      6 |        6
(5 rows)

SELECT id, price * 110 / 100 AS numeric_style, price::int * 110 / 100 AS int_style FROM r2_price ORDER BY id;
 id |     numeric_style     | int_style 
----+-----------------------+-----------
  1 |  217.8000000000000000 |       217
  2 | 2178.0000000000000000 |      2178
  3 |  115.5000000000000000 |       115
  4 |   16.5000000000000000 |        16
  5 |    5.5000000000000000 |         5
(5 rows)

SELECT sum(round(price * 1.1)) AS sum_rounded, round(sum(price) * 1.1) AS rounded_sum FROM r2_price;
 sum_rounded | rounded_sum 
-------------+-------------
        2535 |        2533
(1 row)

-- 6. 按分（1000 円を 3 人で分ける）
SELECT 1000 / 3 AS each_int, 1000 % 3 AS remainder, 1000::numeric / 3 AS each_numeric, round(1000::numeric / 3) * 3 AS total_after_round;
 each_int | remainder |     each_numeric     | total_after_round 
----------+-----------+----------------------+-------------------
      333 |         1 | 333.3333333333333333 |               999
(1 row)

SELECT g, round(1000::numeric * g / 3) - round(1000::numeric * (g - 1) / 3) AS share FROM generate_series(1, 3) AS g ORDER BY g;
 g | share 
---+-------
 1 |   333
 2 |   334
 3 |   333
(3 rows)

DROP TABLE r2_price;
DROP TABLE

# psql exit code: 0
```

### 5.5 Digits of numbers and exponent notation (`sql/r2_probe_numlit.sql`)

A check added after seeing the results of `r2_p1_types` and `r2_p1_numeric`. TiDB's NUMERIC goes up to an integer part of `79228162514264337593543950335` (2 to the power 96, minus 1), and beyond that gives `22P02 invalid input syntax for type numeric`. Literals in exponent notation from `1e29` up give the same error. Values with more than about 29 significant digits are rounded and stored without an error. Putting `'123456789012345678.12345678901234567890'` into a NUMERIC(38,20) column gives `123456789012345678.12345678901`, and everything from decimal place 12 on is lost. A NUMERIC column without a precision behaves the same, and a value with 40 decimal places was rounded to 28. The constant in the sent value is rounded the same way, so comparing them with `=` in SQL gives t. `'Infinity'::numeric` also gives `22P02`.

The official types page says that a 96-bit coefficient is used, that there are about 28 to 29 significant digits with up to 28 decimal places, and that this limit applies even when the declared precision or scale is larger.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-04 05:58:34 JST (2026-12-03T20:58:34Z) / PostgreSQL 18 2026-12-04 05:58:36 JST (2026-12-03T20:58:36Z) / TiDB 2026-12-04 05:58:39 JST (2026-12-03T20:58:39Z) |
| What was run | [sql/r2_probe_numlit.sql](sql/r2_probe_numlit.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_probe_numlit_20261204-055854.txt`, `results/tidb/r2_probe_numlit_20261204-055908.txt`, `results/tidb/r2_probe_numlit_20261204-055923.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_probe_numlit_20261204-055838.txt](results/pg18/r2_probe_numlit_20261204-055838.txt) |

PostgreSQL 17 ([r2_probe_numlit_20261204-055836.txt](results/pg17/r2_probe_numlit_20261204-055836.txt)):

```text
-- 指数表記の数値リテラルと numeric の桁数
-- （r2_p1_types で TiDB の 1e39::real が「invalid input syntax for type NUMERIC: "1e39"」になり、
--   r2_p1_numeric で 1e20::numeric * 1e20 が「exceeds numeric capacity」になった。どこからそうなるかを見る）
-- 1. 指数表記のリテラル（PostgreSQL では numeric の定数）
SELECT 1e3 AS e3, 1.5e3 AS e3_frac, 1e-5 AS e_minus5, 1E10 AS e10_upper;
  e3  | e3_frac | e_minus5 |  e10_upper  
------+---------+----------+-------------
 1000 |    1500 |  0.00001 | 10000000000
(1 row)

SELECT 1e38 AS e38;
                   e38                   
-----------------------------------------
 100000000000000000000000000000000000000
(1 row)

SELECT 1e39 AS e39;
                   e39                    
------------------------------------------
 1000000000000000000000000000000000000000
(1 row)

SELECT 1e100 AS e100;
                                                 e100                                                  
-------------------------------------------------------------------------------------------------------
 10000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000
(1 row)

SELECT pg_typeof(1e3) AS e3_type;
 e3_type 
---------
 numeric
(1 row)

-- 2. 文字列から浮動小数点へ
SELECT '1e39'::float8 AS str_e39_float8, '1e39'::real AS str_e39_real;
ERROR:  22003: "1e39" is out of range for type real
LINE 1: SELECT '1e39'::float8 AS str_e39_float8, '1e39'::real AS str...
                                                 ^
LOCATION:  float4in_internal, float.c:278
SELECT 1e39::float8 AS lit_e39_float8;
 lit_e39_float8 
----------------
          1e+39
(1 row)

-- 3. numeric の桁数（積の桁数: 1e18*1e18 は 37 桁、1e19*1e19 は 39 桁、1e32*1e32 は 65 桁）
SELECT 1e18::numeric * 1e18 AS digits37;
               digits37                
---------------------------------------
 1000000000000000000000000000000000000
(1 row)

SELECT 1e19::numeric * 1e19 AS digits39;
                digits39                 
-----------------------------------------
 100000000000000000000000000000000000000
(1 row)

SELECT 1e32::numeric * 1e32 AS digits65;
                             digits65                              
-------------------------------------------------------------------
 10000000000000000000000000000000000000000000000000000000000000000
(1 row)

SELECT 12345678901234567890123456789012345678901234567890::numeric AS literal50;
                     literal50                      
----------------------------------------------------
 12345678901234567890123456789012345678901234567890
(1 row)

SELECT length((10::numeric ^ 40)::text) AS pow40_len;
 pow40_len 
-----------
        41
(1 row)

-- 4. 特殊な値
SELECT 'Infinity'::float8 AS inf, '-Infinity'::float8 AS neg_inf, 'NaN'::float8 AS nan_float8;
   inf    |  neg_inf  | nan_float8 
----------+-----------+------------
 Infinity | -Infinity |        NaN
(1 row)

SELECT 'Infinity'::numeric AS inf_numeric;
 inf_numeric 
-------------
    Infinity
(1 row)

-- 5. 桁数の境目（整数部の桁数を 1 桁ずつ増やす）
SELECT 1e29 AS e29;
              e29               
--------------------------------
 100000000000000000000000000000
(1 row)

SELECT 1e30 AS e30;
               e30               
---------------------------------
 1000000000000000000000000000000
(1 row)

SELECT 1e31 AS e31;
               e31                
----------------------------------
 10000000000000000000000000000000
(1 row)

SELECT 1e35 AS e35;
                 e35                  
--------------------------------------
 100000000000000000000000000000000000
(1 row)

SELECT 1e36 AS e36;
                  e36                  
---------------------------------------
 1000000000000000000000000000000000000
(1 row)

SELECT 1e37 AS e37;
                  e37                   
----------------------------------------
 10000000000000000000000000000000000000
(1 row)

SELECT '1e38'::numeric AS str_e38;
                 str_e38                 
-----------------------------------------
 100000000000000000000000000000000000000
(1 row)

SELECT 1e17::numeric * 1e17 AS digits35;
              digits35               
-------------------------------------
 10000000000000000000000000000000000
(1 row)

SELECT 1e17::numeric * 1e18 AS digits36;
               digits36               
--------------------------------------
 100000000000000000000000000000000000
(1 row)

-- 6. 小数部の桁数（PostgreSQL は numeric の割り算の結果を少なくとも 16 桁の有効数字で返し、入力の桁は丸めない）
SELECT 1::numeric / 3 AS one_third, 2::numeric / 3 AS two_thirds;
       one_third        |       two_thirds       
------------------------+------------------------
 0.33333333333333333333 | 0.66666666666666666667
(1 row)

SELECT 0.1234567890123456789012345678901234567890::numeric AS frac40;
                   frac40                   
--------------------------------------------
 0.1234567890123456789012345678901234567890
(1 row)

SELECT 0.12345678901234567890123456789012::numeric AS frac32;
               frac32               
------------------------------------
 0.12345678901234567890123456789012
(1 row)

SELECT 1::numeric / 3 * 3 AS third_times_3;
     third_times_3      
------------------------
 0.99999999999999999999
(1 row)

-- 7. 列に入れる（精度を指定しない NUMERIC 列と NUMERIC(40,0) 列）
DROP TABLE IF EXISTS r2_nl;
NOTICE:  00000: table "r2_nl" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_nl (id INT PRIMARY KEY, n NUMERIC, n40 NUMERIC(40,0));
CREATE TABLE
INSERT INTO r2_nl (id, n) VALUES (1, '1234567890123456789012345678901234567890');
INSERT 0 1
INSERT INTO r2_nl (id, n40) VALUES (2, '1234567890123456789012345678901234567890');
INSERT 0 1
INSERT INTO r2_nl (id, n) VALUES (3, '0.1234567890123456789012345678901234567890');
INSERT 0 1
INSERT INTO r2_nl (id, n) VALUES (4, '123456789012345678901234567890');
INSERT 0 1
SELECT id, n, n40 FROM r2_nl ORDER BY id;
 id |                     n                      |                   n40                    
----+--------------------------------------------+------------------------------------------
  1 |   1234567890123456789012345678901234567890 |                                         
  2 |                                            | 1234567890123456789012345678901234567890
  3 | 0.1234567890123456789012345678901234567890 |                                         
  4 |             123456789012345678901234567890 |                                         
(4 rows)

DROP TABLE r2_nl;
DROP TABLE
-- 8. 整数部の境目と、有効桁数での丸め
SELECT '9999999999999999999999999999'::numeric AS nines28;
           nines28            
------------------------------
 9999999999999999999999999999
(1 row)

SELECT '99999999999999999999999999999'::numeric AS nines29;
            nines29            
-------------------------------
 99999999999999999999999999999
(1 row)

SELECT '79228162514264337593543950335'::numeric AS max96;
             max96             
-------------------------------
 79228162514264337593543950335
(1 row)

SELECT '79228162514264337593543950336'::numeric AS max96_plus_1;
         max96_plus_1          
-------------------------------
 79228162514264337593543950336
(1 row)

SELECT '1234567890.1234567890123456789012'::numeric AS sig32;
               sig32               
-----------------------------------
 1234567890.1234567890123456789012
(1 row)

SELECT '123456789012345678.12345678901234'::numeric AS sig32b;
              sig32b               
-----------------------------------
 123456789012345678.12345678901234
(1 row)

SELECT '1234567890.1234567890123456789012'::numeric = '1234567890.123456789012345678901'::numeric AS sig32_eq_sig31;
 sig32_eq_sig31 
----------------
 f
(1 row)

DROP TABLE IF EXISTS r2_nl2;
NOTICE:  00000: table "r2_nl2" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_nl2 (id INT PRIMARY KEY, n NUMERIC(38,20), m NUMERIC);
CREATE TABLE
INSERT INTO r2_nl2 VALUES (1, '1234567890.12345678901234567890', '1234567890.12345678901234567890');
INSERT 0 1
INSERT INTO r2_nl2 VALUES (2, '123456789012345678.12345678901234567890', '123456789012345678.12345678901234567890');
INSERT 0 1
-- 送った文字列と、列の値を文字列にしたものを比べる（numeric 同士で比べると、右辺の定数も同じように丸められる）
SELECT id, n, m, n::text = sent AS n_text_is_sent, m::text = sent AS m_text_is_sent
  FROM r2_nl2 JOIN (VALUES (1, '1234567890.12345678901234567890'), (2, '123456789012345678.12345678901234567890')) AS s(sid, sent)
    ON id = sid ORDER BY id;
 id |                    n                    |                    m                    | n_text_is_sent | m_text_is_sent 
----+-----------------------------------------+-----------------------------------------+----------------+----------------
  1 |         1234567890.12345678901234567890 |         1234567890.12345678901234567890 | t              | t
  2 | 123456789012345678.12345678901234567890 | 123456789012345678.12345678901234567890 | t              | t
(2 rows)

SELECT '123456789012345678.12345678901234567890'::numeric = '123456789012345678.12345678901'::numeric AS sent_eq_rounded;
 sent_eq_rounded 
-----------------
 f
(1 row)

DROP TABLE r2_nl2;
DROP TABLE

# psql exit code: 0
```

TiDB ([r2_probe_numlit_20261204-055854.txt](results/tidb/r2_probe_numlit_20261204-055854.txt)):

```text
-- 指数表記の数値リテラルと numeric の桁数
-- （r2_p1_types で TiDB の 1e39::real が「invalid input syntax for type NUMERIC: "1e39"」になり、
--   r2_p1_numeric で 1e20::numeric * 1e20 が「exceeds numeric capacity」になった。どこからそうなるかを見る）
-- 1. 指数表記のリテラル（PostgreSQL では numeric の定数）
SELECT 1e3 AS e3, 1.5e3 AS e3_frac, 1e-5 AS e_minus5, 1E10 AS e10_upper;
  e3  | e3_frac | e_minus5 |  e10_upper  
------+---------+----------+-------------
 1000 |    1500 |  0.00001 | 10000000000
(1 row)

SELECT 1e38 AS e38;
ERROR:  22P02: invalid input syntax for type NUMERIC: "1e38"
SELECT 1e39 AS e39;
ERROR:  22P02: invalid input syntax for type NUMERIC: "1e39"
SELECT 1e100 AS e100;
ERROR:  22P02: invalid input syntax for type NUMERIC: "1e100"
SELECT pg_typeof(1e3) AS e3_type;
 e3_type 
---------
 numeric
(1 row)

-- 2. 文字列から浮動小数点へ
SELECT '1e39'::float8 AS str_e39_float8, '1e39'::real AS str_e39_real;
 str_e39_float8 | str_e39_real 
----------------+--------------
          1e+39 |        1e+39
(1 row)

SELECT 1e39::float8 AS lit_e39_float8;
ERROR:  22P02: invalid input syntax for type NUMERIC: "1e39"
-- 3. numeric の桁数（積の桁数: 1e18*1e18 は 37 桁、1e19*1e19 は 39 桁、1e32*1e32 は 65 桁）
SELECT 1e18::numeric * 1e18 AS digits37;
ERROR:  22003: numeric field overflow: result of multiplication exceeds numeric capacity
SELECT 1e19::numeric * 1e19 AS digits39;
ERROR:  22003: numeric field overflow: result of multiplication exceeds numeric capacity
SELECT 1e32::numeric * 1e32 AS digits65;
ERROR:  22P02: invalid input syntax for type NUMERIC: "1e32"
SELECT 12345678901234567890123456789012345678901234567890::numeric AS literal50;
ERROR:  22P02: invalid input syntax for type NUMERIC: "12345678901234567890123456789012345678901234567890"
SELECT length((10::numeric ^ 40)::text) AS pow40_len;
ERROR:  22003: value overflows numeric format
-- 4. 特殊な値
SELECT 'Infinity'::float8 AS inf, '-Infinity'::float8 AS neg_inf, 'NaN'::float8 AS nan_float8;
   inf    |  neg_inf  | nan_float8 
----------+-----------+------------
 Infinity | -Infinity |        NaN
(1 row)

SELECT 'Infinity'::numeric AS inf_numeric;
ERROR:  22P02: invalid input syntax for type numeric: "Infinity"
-- 5. 桁数の境目（整数部の桁数を 1 桁ずつ増やす）
SELECT 1e29 AS e29;
ERROR:  22P02: invalid input syntax for type NUMERIC: "1e29"
SELECT 1e30 AS e30;
ERROR:  22P02: invalid input syntax for type NUMERIC: "1e30"
SELECT 1e31 AS e31;
ERROR:  22P02: invalid input syntax for type NUMERIC: "1e31"
SELECT 1e35 AS e35;
ERROR:  22P02: invalid input syntax for type NUMERIC: "1e35"
SELECT 1e36 AS e36;
ERROR:  22P02: invalid input syntax for type NUMERIC: "1e36"
SELECT 1e37 AS e37;
ERROR:  22P02: invalid input syntax for type NUMERIC: "1e37"
SELECT '1e38'::numeric AS str_e38;
ERROR:  22P02: invalid input syntax for type numeric: "1e38"
SELECT 1e17::numeric * 1e17 AS digits35;
ERROR:  22003: numeric field overflow: result of multiplication exceeds numeric capacity
SELECT 1e17::numeric * 1e18 AS digits36;
ERROR:  22003: numeric field overflow: result of multiplication exceeds numeric capacity
-- 6. 小数部の桁数（PostgreSQL は numeric の割り算の結果を少なくとも 16 桁の有効数字で返し、入力の桁は丸めない）
SELECT 1::numeric / 3 AS one_third, 2::numeric / 3 AS two_thirds;
       one_third        |       two_thirds       
------------------------+------------------------
 0.33333333333333333333 | 0.66666666666666666667
(1 row)

SELECT 0.1234567890123456789012345678901234567890::numeric AS frac40;
             frac40             
--------------------------------
 0.1234567890123456789012345679
(1 row)

SELECT 0.12345678901234567890123456789012::numeric AS frac32;
             frac32             
--------------------------------
 0.1234567890123456789012345679
(1 row)

SELECT 1::numeric / 3 * 3 AS third_times_3;
     third_times_3      
------------------------
 0.99999999999999999999
(1 row)

-- 7. 列に入れる（精度を指定しない NUMERIC 列と NUMERIC(40,0) 列）
DROP TABLE IF EXISTS r2_nl;
NOTICE:  00000: table "r2_nl" does not exist, skipping
DROP TABLE
CREATE TABLE r2_nl (id INT PRIMARY KEY, n NUMERIC, n40 NUMERIC(40,0));
CREATE TABLE
INSERT INTO r2_nl (id, n) VALUES (1, '1234567890123456789012345678901234567890');
ERROR:  22P02: invalid input syntax for type numeric: "1234567890123456789012345678901234567890"
INSERT INTO r2_nl (id, n40) VALUES (2, '1234567890123456789012345678901234567890');
ERROR:  22P02: invalid input syntax for type numeric: "1234567890123456789012345678901234567890"
INSERT INTO r2_nl (id, n) VALUES (3, '0.1234567890123456789012345678901234567890');
INSERT 0 1
INSERT INTO r2_nl (id, n) VALUES (4, '123456789012345678901234567890');
ERROR:  22P02: invalid input syntax for type numeric: "123456789012345678901234567890"
SELECT id, n, n40 FROM r2_nl ORDER BY id;
 id |               n                | n40 
----+--------------------------------+-----
  3 | 0.1234567890123456789012345679 |    
(1 row)

DROP TABLE r2_nl;
DROP TABLE
-- 8. 整数部の境目と、有効桁数での丸め
SELECT '9999999999999999999999999999'::numeric AS nines28;
           nines28            
------------------------------
 9999999999999999999999999999
(1 row)

SELECT '99999999999999999999999999999'::numeric AS nines29;
ERROR:  22P02: invalid input syntax for type numeric: "99999999999999999999999999999"
SELECT '79228162514264337593543950335'::numeric AS max96;
             max96             
-------------------------------
 79228162514264337593543950335
(1 row)

SELECT '79228162514264337593543950336'::numeric AS max96_plus_1;
ERROR:  22P02: invalid input syntax for type numeric: "79228162514264337593543950336"
SELECT '1234567890.1234567890123456789012'::numeric AS sig32;
             sig32              
--------------------------------
 1234567890.1234567890123456789
(1 row)

SELECT '123456789012345678.12345678901234'::numeric AS sig32b;
             sig32b             
--------------------------------
 123456789012345678.12345678901
(1 row)

SELECT '1234567890.1234567890123456789012'::numeric = '1234567890.123456789012345678901'::numeric AS sig32_eq_sig31;
 sig32_eq_sig31 
----------------
 t
(1 row)

DROP TABLE IF EXISTS r2_nl2;
NOTICE:  00000: table "r2_nl2" does not exist, skipping
DROP TABLE
CREATE TABLE r2_nl2 (id INT PRIMARY KEY, n NUMERIC(38,20), m NUMERIC);
CREATE TABLE
INSERT INTO r2_nl2 VALUES (1, '1234567890.12345678901234567890', '1234567890.12345678901234567890');
INSERT 0 1
INSERT INTO r2_nl2 VALUES (2, '123456789012345678.12345678901234567890', '123456789012345678.12345678901234567890');
INSERT 0 1
-- 送った文字列と、列の値を文字列にしたものを比べる（numeric 同士で比べると、右辺の定数も同じように丸められる）
SELECT id, n, m, n::text = sent AS n_text_is_sent, m::text = sent AS m_text_is_sent
  FROM r2_nl2 JOIN (VALUES (1, '1234567890.12345678901234567890'), (2, '123456789012345678.12345678901234567890')) AS s(sid, sent)
    ON id = sid ORDER BY id;
 id |               n                |               m                | n_text_is_sent | m_text_is_sent 
----+--------------------------------+--------------------------------+----------------+----------------
  1 | 1234567890.1234567890123456789 | 1234567890.1234567890123456789 | f              | f
  2 | 123456789012345678.12345678901 | 123456789012345678.12345678901 | f              | f
(2 rows)

SELECT '123456789012345678.12345678901234567890'::numeric = '123456789012345678.12345678901'::numeric AS sent_eq_rounded;
 sent_eq_rounded 
-----------------
 t
(1 row)

DROP TABLE r2_nl2;
DROP TABLE

# psql exit code: 0
```

### 5.6 Date-times (`sql/r2_p1_datetime.sql`)

`now()` staying fixed within a transaction, `clock_timestamp()` and `statement_timestamp()` moving on, month-end and leap-year arithmetic, `age`, the number patterns of `to_char`, `infinity`, and INTERVAL arithmetic are the same. What differed:

- In an Asia/Tokyo session, `'2026-12-03 12:00:00'::timestamptz` without an offset becomes `21:00:00+09` (PostgreSQL: `12:00:00+09`). We looked at this in detail in `r2_probe_tz` below
- In `to_char` date-time patterns, `HH12`, `Day`, `Mon`, `FM`, `IYYY`, `IW`, `ID`, `DDD` and `Q` are not replaced correctly. `'FMMonth FMDD'` gives `F12onth FM03` (the `MM` inside `Month` becomes the month number), and `'IYYY-IW-ID DDD Q'` gives `IYYY-IW-ID 03D Q`. With `'YYYY/MM/DD HH12:MI AM'`, 21:05 gives `2026/12/03 HH12:05 AM` (PostgreSQL: `2026/12/03 09:05 PM`). There is no error
- `to_date(text, text)` and `to_timestamp(text, text)` give `42883`
- `'2026-12-03 24:00:00'::timestamp` gives `22P02` (PostgreSQL: hour 0 of the next day). Because of this error, the rounding of 7-digit fractional seconds in the same statement was not seen on TiDB
- The result of `date_trunc('month', DATE ...)` is timestamp (PostgreSQL: timestamptz)
- The column name of `SHOW TimeZone` is `timezone`, and the default value is `UTC` (the PostgreSQL container: `Etc/UTC`)

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:51:53 JST (2026-12-03T13:51:53Z) / PostgreSQL 18 2026-12-03 22:52:12 JST (2026-12-03T13:52:12Z) / TiDB 2026-12-04 05:37:46 JST (2026-12-03T20:37:46Z) |
| What was run | [sql/r2_p1_datetime.sql](sql/r2_p1_datetime.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_p1_datetime_20261204-053800.txt`, `results/tidb/r2_p1_datetime_20261204-054132.txt`, `results/tidb/r2_p1_datetime_20261204-054506.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_p1_datetime_20261203-225216.txt](results/pg18/r2_p1_datetime_20261203-225216.txt) |

PostgreSQL 17 ([r2_p1_datetime_20261203-225156.txt](results/pg17/r2_p1_datetime_20261203-225156.txt)):

```text
-- 日時（指示書 5.6）。時刻そのものは毎回変わるので、比べた結果だけを出す
DROP TABLE IF EXISTS r2_dt;
NOTICE:  00000: table "r2_dt" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_dt (k TEXT PRIMARY KEY, t TIMESTAMPTZ, c TIMESTAMPTZ, s TIMESTAMPTZ);
CREATE TABLE
-- 1. now() はトランザクションの中で一定か（間にクライアント側で 2 秒待つ）
BEGIN;
BEGIN
INSERT INTO r2_dt VALUES ('first', now(), clock_timestamp(), statement_timestamp());
INSERT 0 1
\! sleep 2
INSERT INTO r2_dt VALUES ('second', now(), clock_timestamp(), statement_timestamp());
INSERT 0 1
COMMIT;
COMMIT
SELECT b.t = a.t AS now_unchanged,
       b.c - a.c >= INTERVAL '2 seconds' AS clock_moved,
       b.s - a.s >= INTERVAL '2 seconds' AS statement_ts_moved
  FROM r2_dt a, r2_dt b WHERE a.k = 'first' AND b.k = 'second';
 now_unchanged | clock_moved | statement_ts_moved 
---------------+-------------+--------------------
 t             | t           | t
(1 row)

SELECT now() = transaction_timestamp() AS now_is_tx_ts, current_timestamp = now() AS current_ts_is_now;
 now_is_tx_ts | current_ts_is_now 
--------------+-------------------
 t            | t
(1 row)

-- 2. timestamptz とタイムゾーン
SHOW TimeZone;
 TimeZone 
----------
 Etc/UTC
(1 row)

SET TIME ZONE 'UTC';
SET
SELECT '2026-12-03 12:00:00+09'::timestamptz AS shown_in_utc;
      shown_in_utc      
------------------------
 2026-12-03 03:00:00+00
(1 row)

SET TIME ZONE 'Asia/Tokyo';
SET
SHOW TimeZone;
  TimeZone  
------------
 Asia/Tokyo
(1 row)

SELECT '2026-12-03 12:00:00+00'::timestamptz AS shown_in_tokyo, '2026-12-03 12:00:00'::timestamptz AS input_without_offset;
     shown_in_tokyo     |  input_without_offset  
------------------------+------------------------
 2026-12-03 21:00:00+09 | 2026-12-03 12:00:00+09
(1 row)

INSERT INTO r2_dt (k, t) VALUES ('tz', '2026-12-03 12:00:00+00');
INSERT 0 1
SELECT k, t FROM r2_dt WHERE k = 'tz';
 k  |           t            
----+------------------------
 tz | 2026-12-03 21:00:00+09
(1 row)

SET TIME ZONE 'UTC';
SET
SELECT k, t FROM r2_dt WHERE k = 'tz';
 k  |           t            
----+------------------------
 tz | 2026-12-03 12:00:00+00
(1 row)

SELECT extract(epoch FROM '2026-12-03 12:00:00+00'::timestamptz) AS epoch;
       epoch       
-------------------
 1796299200.000000
(1 row)

SELECT '2026-12-03 12:00:00'::timestamp AT TIME ZONE 'Asia/Tokyo' AS tokyo_wall_to_tstz;
   tokyo_wall_to_tstz   
------------------------
 2026-12-03 03:00:00+00
(1 row)

SELECT '2026-12-03 12:00:00+00'::timestamptz AT TIME ZONE 'Asia/Tokyo' AS tstz_to_tokyo_wall;
 tstz_to_tokyo_wall  
---------------------
 2026-12-03 21:00:00
(1 row)

SELECT '2026-03-08 02:30:00'::timestamp AT TIME ZONE 'America/New_York' AS dst_gap;
        dst_gap         
------------------------
 2026-03-08 07:30:00+00
(1 row)

SET TIME ZONE 'Asia/Tokyo';
SET
SELECT '2026-12-03'::date::timestamptz AS date_to_tstz;
      date_to_tstz      
------------------------
 2026-12-03 00:00:00+09
(1 row)

RESET TIME ZONE;
RESET
-- 3. 月末の計算
SELECT DATE '2026-01-31' + INTERVAL '1 month' AS jan31_plus_1m,
       DATE '2026-01-31' + INTERVAL '1 month' + INTERVAL '1 month' AS plus_1m_twice,
       DATE '2026-01-31' + INTERVAL '2 months' AS plus_2m,
       DATE '2024-02-29' + INTERVAL '1 year' AS leap_plus_1y,
       DATE '2026-03-31' - INTERVAL '1 month' AS mar31_minus_1m;
    jan31_plus_1m    |    plus_1m_twice    |       plus_2m       |    leap_plus_1y     |   mar31_minus_1m    
---------------------+---------------------+---------------------+---------------------+---------------------
 2026-02-28 00:00:00 | 2026-03-28 00:00:00 | 2026-03-31 00:00:00 | 2025-02-28 00:00:00 | 2026-02-28 00:00:00
(1 row)

SELECT pg_typeof(DATE '2026-01-31' + INTERVAL '1 month') AS date_plus_interval_type;
   date_plus_interval_type   
-----------------------------
 timestamp without time zone
(1 row)

SELECT DATE '2026-03-01' - DATE '2026-02-01' AS feb_days, pg_typeof(DATE '2026-03-01' - DATE '2026-02-01') AS date_minus_type;
 feb_days | date_minus_type 
----------+-----------------
       28 | integer
(1 row)

SELECT DATE '2026-12-03' + 1 AS date_plus_int;
 date_plus_int 
---------------
 2026-12-04
(1 row)

SELECT date_trunc('month', DATE '2026-02-15') + INTERVAL '1 month' - INTERVAL '1 day' AS feb_end;
        feb_end         
------------------------
 2026-02-28 00:00:00+00
(1 row)

SELECT age(DATE '2026-03-31', DATE '2026-01-31') AS age_months, age(TIMESTAMP '2026-03-01', TIMESTAMP '2026-01-31') AS age_days;
 age_months |  age_days   
------------+-------------
 2 mons     | 1 mon 1 day
(1 row)

-- 4. to_char の書式
SELECT to_char(TIMESTAMP '2026-12-03 09:05:07.123', 'YYYY-MM-DD HH24:MI:SS.MS') AS f1,
       to_char(TIMESTAMP '2026-12-03 21:05:07', 'YYYY/MM/DD HH12:MI AM') AS f2,
       to_char(TIMESTAMP '2026-12-03 09:05:07', 'Day, DD Mon YYYY') AS f3,
       to_char(TIMESTAMP '2026-12-03', 'FMMonth FMDD') AS f4,
       to_char(TIMESTAMP '2026-12-03', 'IYYY-IW-ID DDD Q') AS f5;
           f1            |         f2          |           f3           |     f4     |       f5        
-------------------------+---------------------+------------------------+------------+-----------------
 2026-12-03 09:05:07.123 | 2026/12/03 09:05 PM | Thursday , 03 Dec 2026 | December 3 | 2026-49-4 337 4
(1 row)

SELECT to_char(1234567.891, 'FM9,999,999.00') AS n1, to_char(-5, '000') AS n2, to_char(0.5, '0.0') AS n3, to_char(1234.5, '9G999D9') AS n4;
      n1      |  n2  |  n3  |    n4    
--------------+------+------+----------
 1,234,567.89 | -005 |  0.5 |  1,234.5
(1 row)

SELECT to_date('2026-02-30', 'YYYY-MM-DD') AS bad_date;
ERROR:  22008: date/time field value out of range: "2026-02-30"
LOCATION:  DateTimeParseError, datetime.c:4099
SELECT to_timestamp('2026-12-03 09:05', 'YYYY-MM-DD HH24:MI') AS parsed;
         parsed         
------------------------
 2026-12-03 09:05:00+00
(1 row)

-- 5. 精度と特殊な値
SELECT '2026-12-03 12:00:00.1234567'::timestamp AS seven_digits, '2026-12-03 24:00:00'::timestamp AS hour_24;
        seven_digits        |       hour_24       
----------------------------+---------------------
 2026-12-03 12:00:00.123457 | 2026-12-04 00:00:00
(1 row)

SELECT 'infinity'::timestamp AS inf, '-infinity'::date AS neg_inf;
   inf    |  neg_inf  
----------+-----------
 infinity | -infinity
(1 row)

SELECT INTERVAL '1 day 2 hours' * 2 AS doubled, INTERVAL '90 minutes' AS ninety, justify_hours(INTERVAL '27 hours') AS justified;
     doubled     |  ninety  |   justified    
-----------------+----------+----------------
 2 days 04:00:00 | 01:30:00 | 1 day 03:00:00
(1 row)

DROP TABLE r2_dt;
DROP TABLE

# psql exit code: 0
```

TiDB ([r2_p1_datetime_20261204-053800.txt](results/tidb/r2_p1_datetime_20261204-053800.txt)):

```text
-- 日時（指示書 5.6）。時刻そのものは毎回変わるので、比べた結果だけを出す
DROP TABLE IF EXISTS r2_dt;
NOTICE:  00000: table "r2_dt" does not exist, skipping
DROP TABLE
CREATE TABLE r2_dt (k TEXT PRIMARY KEY, t TIMESTAMPTZ, c TIMESTAMPTZ, s TIMESTAMPTZ);
CREATE TABLE
-- 1. now() はトランザクションの中で一定か（間にクライアント側で 2 秒待つ）
BEGIN;
BEGIN
INSERT INTO r2_dt VALUES ('first', now(), clock_timestamp(), statement_timestamp());
INSERT 0 1
\! sleep 2
INSERT INTO r2_dt VALUES ('second', now(), clock_timestamp(), statement_timestamp());
INSERT 0 1
COMMIT;
COMMIT
SELECT b.t = a.t AS now_unchanged,
       b.c - a.c >= INTERVAL '2 seconds' AS clock_moved,
       b.s - a.s >= INTERVAL '2 seconds' AS statement_ts_moved
  FROM r2_dt a, r2_dt b WHERE a.k = 'first' AND b.k = 'second';
 now_unchanged | clock_moved | statement_ts_moved 
---------------+-------------+--------------------
 t             | t           | t
(1 row)

SELECT now() = transaction_timestamp() AS now_is_tx_ts, current_timestamp = now() AS current_ts_is_now;
 now_is_tx_ts | current_ts_is_now 
--------------+-------------------
 t            | t
(1 row)

-- 2. timestamptz とタイムゾーン
SHOW TimeZone;
 timezone 
----------
 UTC
(1 row)

SET TIME ZONE 'UTC';
SET
SELECT '2026-12-03 12:00:00+09'::timestamptz AS shown_in_utc;
      shown_in_utc      
------------------------
 2026-12-03 03:00:00+00
(1 row)

SET TIME ZONE 'Asia/Tokyo';
SET
SHOW TimeZone;
  timezone  
------------
 Asia/Tokyo
(1 row)

SELECT '2026-12-03 12:00:00+00'::timestamptz AS shown_in_tokyo, '2026-12-03 12:00:00'::timestamptz AS input_without_offset;
     shown_in_tokyo     |  input_without_offset  
------------------------+------------------------
 2026-12-03 21:00:00+09 | 2026-12-03 21:00:00+09
(1 row)

INSERT INTO r2_dt (k, t) VALUES ('tz', '2026-12-03 12:00:00+00');
INSERT 0 1
SELECT k, t FROM r2_dt WHERE k = 'tz';
 k  |           t            
----+------------------------
 tz | 2026-12-03 21:00:00+09
(1 row)

SET TIME ZONE 'UTC';
SET
SELECT k, t FROM r2_dt WHERE k = 'tz';
 k  |           t            
----+------------------------
 tz | 2026-12-03 12:00:00+00
(1 row)

SELECT extract(epoch FROM '2026-12-03 12:00:00+00'::timestamptz) AS epoch;
       epoch       
-------------------
 1796299200.000000
(1 row)

SELECT '2026-12-03 12:00:00'::timestamp AT TIME ZONE 'Asia/Tokyo' AS tokyo_wall_to_tstz;
   tokyo_wall_to_tstz   
------------------------
 2026-12-03 03:00:00+00
(1 row)

SELECT '2026-12-03 12:00:00+00'::timestamptz AT TIME ZONE 'Asia/Tokyo' AS tstz_to_tokyo_wall;
 tstz_to_tokyo_wall  
---------------------
 2026-12-03 21:00:00
(1 row)

SELECT '2026-03-08 02:30:00'::timestamp AT TIME ZONE 'America/New_York' AS dst_gap;
        dst_gap         
------------------------
 2026-03-08 07:30:00+00
(1 row)

SET TIME ZONE 'Asia/Tokyo';
SET
SELECT '2026-12-03'::date::timestamptz AS date_to_tstz;
      date_to_tstz      
------------------------
 2026-12-03 00:00:00+09
(1 row)

RESET TIME ZONE;
RESET
-- 3. 月末の計算
SELECT DATE '2026-01-31' + INTERVAL '1 month' AS jan31_plus_1m,
       DATE '2026-01-31' + INTERVAL '1 month' + INTERVAL '1 month' AS plus_1m_twice,
       DATE '2026-01-31' + INTERVAL '2 months' AS plus_2m,
       DATE '2024-02-29' + INTERVAL '1 year' AS leap_plus_1y,
       DATE '2026-03-31' - INTERVAL '1 month' AS mar31_minus_1m;
    jan31_plus_1m    |    plus_1m_twice    |       plus_2m       |    leap_plus_1y     |   mar31_minus_1m    
---------------------+---------------------+---------------------+---------------------+---------------------
 2026-02-28 00:00:00 | 2026-03-28 00:00:00 | 2026-03-31 00:00:00 | 2025-02-28 00:00:00 | 2026-02-28 00:00:00
(1 row)

SELECT pg_typeof(DATE '2026-01-31' + INTERVAL '1 month') AS date_plus_interval_type;
   date_plus_interval_type   
-----------------------------
 timestamp without time zone
(1 row)

SELECT DATE '2026-03-01' - DATE '2026-02-01' AS feb_days, pg_typeof(DATE '2026-03-01' - DATE '2026-02-01') AS date_minus_type;
 feb_days | date_minus_type 
----------+-----------------
       28 | integer
(1 row)

SELECT DATE '2026-12-03' + 1 AS date_plus_int;
 date_plus_int 
---------------
 2026-12-04
(1 row)

SELECT date_trunc('month', DATE '2026-02-15') + INTERVAL '1 month' - INTERVAL '1 day' AS feb_end;
       feb_end       
---------------------
 2026-02-28 00:00:00
(1 row)

SELECT age(DATE '2026-03-31', DATE '2026-01-31') AS age_months, age(TIMESTAMP '2026-03-01', TIMESTAMP '2026-01-31') AS age_days;
 age_months |  age_days   
------------+-------------
 2 mons     | 1 mon 1 day
(1 row)

-- 4. to_char の書式
SELECT to_char(TIMESTAMP '2026-12-03 09:05:07.123', 'YYYY-MM-DD HH24:MI:SS.MS') AS f1,
       to_char(TIMESTAMP '2026-12-03 21:05:07', 'YYYY/MM/DD HH12:MI AM') AS f2,
       to_char(TIMESTAMP '2026-12-03 09:05:07', 'Day, DD Mon YYYY') AS f3,
       to_char(TIMESTAMP '2026-12-03', 'FMMonth FMDD') AS f4,
       to_char(TIMESTAMP '2026-12-03', 'IYYY-IW-ID DDD Q') AS f5;
           f1            |          f2           |        f3        |      f4      |        f5        
-------------------------+-----------------------+------------------+--------------+------------------
 2026-12-03 09:05:07.123 | 2026/12/03 HH12:05 AM | Day, 03 Mon 2026 | F12onth FM03 | IYYY-IW-ID 03D Q
(1 row)

SELECT to_char(1234567.891, 'FM9,999,999.00') AS n1, to_char(-5, '000') AS n2, to_char(0.5, '0.0') AS n3, to_char(1234.5, '9G999D9') AS n4;
      n1      |  n2  |  n3  |    n4    
--------------+------+------+----------
 1,234,567.89 | -005 |  0.5 |  1,234.5
(1 row)

SELECT to_date('2026-02-30', 'YYYY-MM-DD') AS bad_date;
ERROR:  42883: function TO_DATE(text, text) does not exist
SELECT to_timestamp('2026-12-03 09:05', 'YYYY-MM-DD HH24:MI') AS parsed;
ERROR:  42883: function to_timestamp(unknown, unknown) does not exist
HINT:  No function matches the given name and argument types. You might need to add explicit type casts.
-- 5. 精度と特殊な値
SELECT '2026-12-03 12:00:00.1234567'::timestamp AS seven_digits, '2026-12-03 24:00:00'::timestamp AS hour_24;
ERROR:  22P02: invalid input syntax for type timestamp: "2026-12-03 24:00:00"
SELECT 'infinity'::timestamp AS inf, '-infinity'::date AS neg_inf;
   inf    |  neg_inf  
----------+-----------
 infinity | -infinity
(1 row)

SELECT INTERVAL '1 day 2 hours' * 2 AS doubled, INTERVAL '90 minutes' AS ninety, justify_hours(INTERVAL '27 hours') AS justified;
     doubled     |  ninety  |   justified    
-----------------+----------+----------------
 2 days 04:00:00 | 01:30:00 | 1 day 03:00:00
(1 row)

DROP TABLE r2_dt;
DROP TABLE

# psql exit code: 0
```

### 5.6 Date-times without an offset and timestamptz (`sql/r2_probe_tz.sql`)

A check added after seeing the results of `r2_p1_datetime`. With the session at Asia/Tokyo, `'2026-12-03 12:00:00'`, meant as noon in Tokyo, was put into a timestamptz column by 5 routes, and the stored times were compared as UTC epoch seconds. On PostgreSQL all 5 are 1796266800 (12:00 in Tokyo). On TiDB only the one with an offset (`+09`) is 1796266800. The other 4 (the literal, the value through `::timestamp`, assignment from a timestamp column, and a PREPARE argument) are 1796299200 (12:00 UTC, 21:00 in Tokyo). There is no error.

In the same session, a search with `WHERE t = '2026-12-03 12:00:00'` returns 5 rows on PostgreSQL. TiDB returns the 4 shifted rows and not the row that was stored correctly. With `WHERE t = '2026-12-03 12:00:00+09'`, TiDB returns only the 1 row that was stored correctly. In America/New_York, `'2026-12-03 12:00:00'::timestamptz` becomes `07:00:00-05` (PostgreSQL: `12:00:00-05`), and the shift equals the offset. Conversion from `date` to timestamptz gives hour 0 in Tokyo on both. The official pages we looked at (compatibility, types, FAQ) say nothing about how input without an offset is interpreted or about the session time zone. The Session Parameters page, fetched after the round 3 audit (https://docs.pingcap.com/tidbcloud/pg-session-parameters/ ), says "The session time zone affects display and interpretation of `TIMESTAMPTZ` values." and gives `UTC` as the default of `timezone`. This measurement does not match that statement either (No. 2 in FINDINGS.md).

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-04 05:46:03 JST (2026-12-03T20:46:03Z) / PostgreSQL 18 2026-12-04 05:46:50 JST (2026-12-03T20:46:50Z) / TiDB 2026-12-04 05:46:10 JST (2026-12-03T20:46:10Z) |
| What was run | [sql/r2_probe_tz.sql](sql/r2_probe_tz.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_probe_tz_20261204-054619.txt`, `results/tidb/r2_probe_tz_20261204-054641.txt`, `results/tidb/r2_probe_tz_20261204-054649.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_probe_tz_20261204-054651.txt](results/pg18/r2_probe_tz_20261204-054651.txt) |

PostgreSQL 17 ([r2_probe_tz_20261204-054605.txt](results/pg17/r2_probe_tz_20261204-054605.txt)):

```text
-- オフセットの無い日時の文字列を timestamptz にするとき、セッションのタイムゾーンで解釈されるか
-- （r2_p1_datetime で、Asia/Tokyo のセッションの '2026-12-03 12:00:00'::timestamptz が TiDB では 21:00+09 になった）
-- 列へ入る経路ごとに、入った時刻を UTC のエポック秒で比べる。PostgreSQL では、オフセットの無い入力はセッションのタイムゾーンの時刻になる
DROP TABLE IF EXISTS r2_tz;
NOTICE:  00000: table "r2_tz" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_tz (k TEXT PRIMARY KEY, t TIMESTAMPTZ, ts TIMESTAMP);
CREATE TABLE
SET TIME ZONE 'Asia/Tokyo';
SET
SHOW TimeZone;
  TimeZone  
------------
 Asia/Tokyo
(1 row)

-- 1. 式
SELECT '2026-12-03 12:00:00'::timestamptz AS naive_literal,
       '2026-12-03 12:00:00+09'::timestamptz AS with_offset,
       '2026-12-03 12:00:00'::timestamp::timestamptz AS via_timestamp,
       '2026-12-03'::date::timestamptz AS via_date;
     naive_literal      |      with_offset       |     via_timestamp      |        via_date        
------------------------+------------------------+------------------------+------------------------
 2026-12-03 12:00:00+09 | 2026-12-03 12:00:00+09 | 2026-12-03 12:00:00+09 | 2026-12-03 00:00:00+09
(1 row)

-- 2. 列へ入れる
INSERT INTO r2_tz (k, t) VALUES ('naive', '2026-12-03 12:00:00');
INSERT 0 1
INSERT INTO r2_tz (k, t) VALUES ('offset+09', '2026-12-03 12:00:00+09');
INSERT 0 1
INSERT INTO r2_tz (k, t) VALUES ('via_timestamp', '2026-12-03 12:00:00'::timestamp);
INSERT 0 1
INSERT INTO r2_tz (k, t, ts) VALUES ('ts_column', NULL, '2026-12-03 12:00:00');
INSERT 0 1
UPDATE r2_tz SET t = ts WHERE k = 'ts_column';
UPDATE 1
PREPARE r2_tz_ins(text, timestamptz) AS INSERT INTO r2_tz (k, t) VALUES ($1, $2);
PREPARE
EXECUTE r2_tz_ins('prepared', '2026-12-03 12:00:00');
INSERT 0 1
DEALLOCATE r2_tz_ins;
DEALLOCATE
-- 3. 入った時刻（UTC のエポック秒。東京の 12:00 は 1796266800、UTC の 12:00 は 1796299200）
SELECT k, t, extract(epoch FROM t) AS epoch_utc FROM r2_tz ORDER BY k;
       k       |           t            |     epoch_utc     
---------------+------------------------+-------------------
 naive         | 2026-12-03 12:00:00+09 | 1796266800.000000
 offset+09     | 2026-12-03 12:00:00+09 | 1796266800.000000
 prepared      | 2026-12-03 12:00:00+09 | 1796266800.000000
 ts_column     | 2026-12-03 12:00:00+09 | 1796266800.000000
 via_timestamp | 2026-12-03 12:00:00+09 | 1796266800.000000
(5 rows)

SET TIME ZONE 'UTC';
SET
SELECT k, t FROM r2_tz ORDER BY k;
       k       |           t            
---------------+------------------------
 naive         | 2026-12-03 03:00:00+00
 offset+09     | 2026-12-03 03:00:00+00
 prepared      | 2026-12-03 03:00:00+00
 ts_column     | 2026-12-03 03:00:00+00
 via_timestamp | 2026-12-03 03:00:00+00
(5 rows)

-- 4. 条件で探す（東京の 12:00 として入れた行が見つかるか）
SET TIME ZONE 'Asia/Tokyo';
SET
SELECT k FROM r2_tz WHERE t = '2026-12-03 12:00:00' ORDER BY k;
       k       
---------------
 naive
 offset+09
 prepared
 ts_column
 via_timestamp
(5 rows)

SELECT k FROM r2_tz WHERE t = '2026-12-03 12:00:00+09' ORDER BY k;
       k       
---------------
 naive
 offset+09
 prepared
 ts_column
 via_timestamp
(5 rows)

-- 5. 別のタイムゾーン（ずれる幅がオフセットと同じか）
SET TIME ZONE 'America/New_York';
SET
SELECT '2026-12-03 12:00:00'::timestamptz AS ny_naive, extract(epoch FROM '2026-12-03 12:00:00'::timestamptz) AS ny_epoch;
        ny_naive        |     ny_epoch      
------------------------+-------------------
 2026-12-03 12:00:00-05 | 1796317200.000000
(1 row)

RESET TIME ZONE;
RESET
DROP TABLE r2_tz;
DROP TABLE

# psql exit code: 0
```

TiDB ([r2_probe_tz_20261204-054619.txt](results/tidb/r2_probe_tz_20261204-054619.txt)):

```text
-- オフセットの無い日時の文字列を timestamptz にするとき、セッションのタイムゾーンで解釈されるか
-- （r2_p1_datetime で、Asia/Tokyo のセッションの '2026-12-03 12:00:00'::timestamptz が TiDB では 21:00+09 になった）
-- 列へ入る経路ごとに、入った時刻を UTC のエポック秒で比べる。PostgreSQL では、オフセットの無い入力はセッションのタイムゾーンの時刻になる
DROP TABLE IF EXISTS r2_tz;
NOTICE:  00000: table "r2_tz" does not exist, skipping
DROP TABLE
CREATE TABLE r2_tz (k TEXT PRIMARY KEY, t TIMESTAMPTZ, ts TIMESTAMP);
CREATE TABLE
SET TIME ZONE 'Asia/Tokyo';
SET
SHOW TimeZone;
  timezone  
------------
 Asia/Tokyo
(1 row)

-- 1. 式
SELECT '2026-12-03 12:00:00'::timestamptz AS naive_literal,
       '2026-12-03 12:00:00+09'::timestamptz AS with_offset,
       '2026-12-03 12:00:00'::timestamp::timestamptz AS via_timestamp,
       '2026-12-03'::date::timestamptz AS via_date;
     naive_literal      |      with_offset       |     via_timestamp      |        via_date        
------------------------+------------------------+------------------------+------------------------
 2026-12-03 21:00:00+09 | 2026-12-03 12:00:00+09 | 2026-12-03 21:00:00+09 | 2026-12-03 00:00:00+09
(1 row)

-- 2. 列へ入れる
INSERT INTO r2_tz (k, t) VALUES ('naive', '2026-12-03 12:00:00');
INSERT 0 1
INSERT INTO r2_tz (k, t) VALUES ('offset+09', '2026-12-03 12:00:00+09');
INSERT 0 1
INSERT INTO r2_tz (k, t) VALUES ('via_timestamp', '2026-12-03 12:00:00'::timestamp);
INSERT 0 1
INSERT INTO r2_tz (k, t, ts) VALUES ('ts_column', NULL, '2026-12-03 12:00:00');
INSERT 0 1
UPDATE r2_tz SET t = ts WHERE k = 'ts_column';
UPDATE 1
PREPARE r2_tz_ins(text, timestamptz) AS INSERT INTO r2_tz (k, t) VALUES ($1, $2);
PREPARE
EXECUTE r2_tz_ins('prepared', '2026-12-03 12:00:00');
INSERT 0 1
DEALLOCATE r2_tz_ins;
DEALLOCATE
-- 3. 入った時刻（UTC のエポック秒。東京の 12:00 は 1796266800、UTC の 12:00 は 1796299200）
SELECT k, t, extract(epoch FROM t) AS epoch_utc FROM r2_tz ORDER BY k;
       k       |           t            |     epoch_utc     
---------------+------------------------+-------------------
 naive         | 2026-12-03 21:00:00+09 | 1796299200.000000
 offset+09     | 2026-12-03 12:00:00+09 | 1796266800.000000
 prepared      | 2026-12-03 21:00:00+09 | 1796299200.000000
 ts_column     | 2026-12-03 21:00:00+09 | 1796299200.000000
 via_timestamp | 2026-12-03 21:00:00+09 | 1796299200.000000
(5 rows)

SET TIME ZONE 'UTC';
SET
SELECT k, t FROM r2_tz ORDER BY k;
       k       |           t            
---------------+------------------------
 naive         | 2026-12-03 12:00:00+00
 offset+09     | 2026-12-03 03:00:00+00
 prepared      | 2026-12-03 12:00:00+00
 ts_column     | 2026-12-03 12:00:00+00
 via_timestamp | 2026-12-03 12:00:00+00
(5 rows)

-- 4. 条件で探す（東京の 12:00 として入れた行が見つかるか）
SET TIME ZONE 'Asia/Tokyo';
SET
SELECT k FROM r2_tz WHERE t = '2026-12-03 12:00:00' ORDER BY k;
       k       
---------------
 naive
 prepared
 ts_column
 via_timestamp
(4 rows)

SELECT k FROM r2_tz WHERE t = '2026-12-03 12:00:00+09' ORDER BY k;
     k     
-----------
 offset+09
(1 row)

-- 5. 別のタイムゾーン（ずれる幅がオフセットと同じか）
SET TIME ZONE 'America/New_York';
SET
SELECT '2026-12-03 12:00:00'::timestamptz AS ny_naive, extract(epoch FROM '2026-12-03 12:00:00'::timestamptz) AS ny_epoch;
        ny_naive        |     ny_epoch      
------------------------+-------------------
 2026-12-03 07:00:00-05 | 1796299200.000000
(1 row)

RESET TIME ZONE;
RESET
DROP TABLE r2_tz;
DROP TABLE

# psql exit code: 0
```

### 5.6 Converting timestamptz to a string (`sql/r2_probe_tztext.sql`)

Added because, in the JDBC check (item 6 of `P1Jdbc` below), `t::text` in an Asia/Tokyo session was `2026-12-03 12:00:00` on TiDB. The value is 2026-12-03 12:00 UTC (21:00 in Tokyo). `to_char`, `to_json`, `json_build_object`, `row_to_json`, `json_agg` and `jsonb_build_object` returned the Tokyo time, as on PostgreSQL. On TiDB, `::text`, `CAST(t AS varchar)`, `||`, `concat()` and `format('%s')` returned the UTC time without an offset (`2026-12-03 12:00:00`; PostgreSQL: `2026-12-03 21:00:00+09`). In America/New_York, `::text` stays `2026-12-03 12:00:00`. `t::text::timestamptz = t` is t on both (TiDB also reads the input side as UTC, so the round trip gives back the original).

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-04 06:02:42 JST (2026-12-03T21:02:42Z) / PostgreSQL 18 2026-12-04 06:02:44 JST (2026-12-03T21:02:44Z) / TiDB 2026-12-04 06:02:45 JST (2026-12-03T21:02:45Z) |
| What was run | [sql/r2_probe_tztext.sql](sql/r2_probe_tztext.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_probe_tztext_20261204-060253.txt`, `results/tidb/r2_probe_tztext_20261204-060301.txt`, `results/tidb/r2_probe_tztext_20261204-060309.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_probe_tztext_20261204-060245.txt](results/pg18/r2_probe_tztext_20261204-060245.txt) |

PostgreSQL 17 ([r2_probe_tztext_20261204-060243.txt](results/pg17/r2_probe_tztext_20261204-060243.txt)):

```text
-- timestamptz を文字列にしたときのタイムゾーン
-- （P1Jdbc で、Asia/Tokyo のセッションの t::text が TiDB では「2026-12-03 12:00:00」になった。PostgreSQL は「2026-12-03 21:00:00+09」）
-- 値は 2026-12-03 12:00 UTC（東京の 21:00）。文字列にする経路ごとに比べる
DROP TABLE IF EXISTS r2_tzt;
NOTICE:  00000: table "r2_tzt" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_tzt (id INT PRIMARY KEY, t TIMESTAMPTZ);
CREATE TABLE
INSERT INTO r2_tzt VALUES (1, '2026-12-03 12:00:00+00');
INSERT 0 1
SET TIME ZONE 'Asia/Tokyo';
SET
-- 1. 列そのもの（psql が受け取る文字列）
SELECT t FROM r2_tzt;
           t            
------------------------
 2026-12-03 21:00:00+09
(1 row)

-- 2. 文字列へのキャストと連結
SELECT t::text AS cast_text, CAST(t AS varchar) AS cast_varchar FROM r2_tzt;
       cast_text        |      cast_varchar      
------------------------+------------------------
 2026-12-03 21:00:00+09 | 2026-12-03 21:00:00+09
(1 row)

SELECT 'at ' || t AS concat_op, concat('at ', t) AS concat_fn, format('%s', t) AS format_fn FROM r2_tzt;
         concat_op         |         concat_fn         |       format_fn        
---------------------------+---------------------------+------------------------
 at 2026-12-03 21:00:00+09 | at 2026-12-03 21:00:00+09 | 2026-12-03 21:00:00+09
(1 row)

-- 3. to_char
SELECT to_char(t, 'YYYY-MM-DD HH24:MI:SS') AS to_char_t FROM r2_tzt;
      to_char_t      
---------------------
 2026-12-03 21:00:00
(1 row)

-- 4. JSON にする
SELECT to_json(t) AS to_json_t, json_build_object('t', t) AS json_obj FROM r2_tzt;
          to_json_t          |              json_obj               
-----------------------------+-------------------------------------
 "2026-12-03T21:00:00+09:00" | {"t" : "2026-12-03T21:00:00+09:00"}
(1 row)

SELECT row_to_json(r) AS row_json FROM r2_tzt AS r;
                 row_json                 
------------------------------------------
 {"id":1,"t":"2026-12-03T21:00:00+09:00"}
(1 row)

SELECT json_agg(t) AS json_agg_t FROM r2_tzt;
          json_agg_t           
-------------------------------
 ["2026-12-03T21:00:00+09:00"]
(1 row)

SELECT jsonb_build_object('t', t) AS jsonb_obj FROM r2_tzt;
             jsonb_obj              
------------------------------------
 {"t": "2026-12-03T21:00:00+09:00"}
(1 row)

-- 5. 文字列を timestamptz に戻す（往復）
SELECT t::text::timestamptz = t AS roundtrip_eq, t::text::timestamptz AS roundtrip FROM r2_tzt;
 roundtrip_eq |       roundtrip        
--------------+------------------------
 t            | 2026-12-03 21:00:00+09
(1 row)

-- 6. 別のタイムゾーン
SET TIME ZONE 'America/New_York';
SET
SELECT t, t::text AS cast_text, to_char(t, 'YYYY-MM-DD HH24:MI:SS') AS to_char_t, to_json(t) AS to_json_t FROM r2_tzt;
           t            |       cast_text        |      to_char_t      |          to_json_t          
------------------------+------------------------+---------------------+-----------------------------
 2026-12-03 07:00:00-05 | 2026-12-03 07:00:00-05 | 2026-12-03 07:00:00 | "2026-12-03T07:00:00-05:00"
(1 row)

RESET TIME ZONE;
RESET
DROP TABLE r2_tzt;
DROP TABLE

# psql exit code: 0
```

TiDB ([r2_probe_tztext_20261204-060253.txt](results/tidb/r2_probe_tztext_20261204-060253.txt)):

```text
-- timestamptz を文字列にしたときのタイムゾーン
-- （P1Jdbc で、Asia/Tokyo のセッションの t::text が TiDB では「2026-12-03 12:00:00」になった。PostgreSQL は「2026-12-03 21:00:00+09」）
-- 値は 2026-12-03 12:00 UTC（東京の 21:00）。文字列にする経路ごとに比べる
DROP TABLE IF EXISTS r2_tzt;
NOTICE:  00000: table "r2_tzt" does not exist, skipping
DROP TABLE
CREATE TABLE r2_tzt (id INT PRIMARY KEY, t TIMESTAMPTZ);
CREATE TABLE
INSERT INTO r2_tzt VALUES (1, '2026-12-03 12:00:00+00');
INSERT 0 1
SET TIME ZONE 'Asia/Tokyo';
SET
-- 1. 列そのもの（psql が受け取る文字列）
SELECT t FROM r2_tzt;
           t            
------------------------
 2026-12-03 21:00:00+09
(1 row)

-- 2. 文字列へのキャストと連結
SELECT t::text AS cast_text, CAST(t AS varchar) AS cast_varchar FROM r2_tzt;
      cast_text      |    cast_varchar     
---------------------+---------------------
 2026-12-03 12:00:00 | 2026-12-03 12:00:00
(1 row)

SELECT 'at ' || t AS concat_op, concat('at ', t) AS concat_fn, format('%s', t) AS format_fn FROM r2_tzt;
       concat_op        |       concat_fn        |      format_fn      
------------------------+------------------------+---------------------
 at 2026-12-03 12:00:00 | at 2026-12-03 12:00:00 | 2026-12-03 12:00:00
(1 row)

-- 3. to_char
SELECT to_char(t, 'YYYY-MM-DD HH24:MI:SS') AS to_char_t FROM r2_tzt;
      to_char_t      
---------------------
 2026-12-03 21:00:00
(1 row)

-- 4. JSON にする
SELECT to_json(t) AS to_json_t, json_build_object('t', t) AS json_obj FROM r2_tzt;
          to_json_t          |              json_obj               
-----------------------------+-------------------------------------
 "2026-12-03T21:00:00+09:00" | {"t" : "2026-12-03T21:00:00+09:00"}
(1 row)

SELECT row_to_json(r) AS row_json FROM r2_tzt AS r;
                 row_json                 
------------------------------------------
 {"id":1,"t":"2026-12-03T21:00:00+09:00"}
(1 row)

SELECT json_agg(t) AS json_agg_t FROM r2_tzt;
          json_agg_t           
-------------------------------
 ["2026-12-03T21:00:00+09:00"]
(1 row)

SELECT jsonb_build_object('t', t) AS jsonb_obj FROM r2_tzt;
             jsonb_obj              
------------------------------------
 {"t": "2026-12-03T21:00:00+09:00"}
(1 row)

-- 5. 文字列を timestamptz に戻す（往復）
SELECT t::text::timestamptz = t AS roundtrip_eq, t::text::timestamptz AS roundtrip FROM r2_tzt;
 roundtrip_eq |       roundtrip        
--------------+------------------------
 t            | 2026-12-03 21:00:00+09
(1 row)

-- 6. 別のタイムゾーン
SET TIME ZONE 'America/New_York';
SET
SELECT t, t::text AS cast_text, to_char(t, 'YYYY-MM-DD HH24:MI:SS') AS to_char_t, to_json(t) AS to_json_t FROM r2_tzt;
           t            |      cast_text      |      to_char_t      |          to_json_t          
------------------------+---------------------+---------------------+-----------------------------
 2026-12-03 07:00:00-05 | 2026-12-03 12:00:00 | 2026-12-03 07:00:00 | "2026-12-03T07:00:00-05:00"
(1 row)

RESET TIME ZONE;
RESET
DROP TABLE r2_tzt;
DROP TABLE

# psql exit code: 0
```

### 5.6 JDBC with the JVM on Japan time (`java/TzJdbc.java`)

The JVM's default time zone was set to Asia/Tokyo before connecting. Right after connecting, `SHOW TimeZone` is `Asia/Tokyo` on PostgreSQL, the same as the JVM (the server default is `Etc/UTC`), and `UTC` on TiDB. A value meant as 12:00 in Tokyo was put into a timestamptz column in 5 ways, and 1 more row got `LOCALTIMESTAMP`.

PostgreSQL rejects `setString` with `42804`, and the other 4 are 1796266800. On TiDB, `setTimestamp` and `setObject(OffsetDateTime)` are 1796266800, and the 3 others (`setObject(LocalDateTime)`, `setString`, and a literal written in the SQL) are 1796299200 (9 hours later), with no error. The TiDB session was UTC. This experiment alone cannot tell whether the 3 shifts come from the different session time zone or from the handling of input without an offset (`r2_probe_tz` above). In rounds 3 and 4 the same 3 were shifted by 9 hours even with the session at Asia/Tokyo ([ROUND3-RESULTS.md](ROUND3-RESULTS.md), [ROUND4-RESULTS.md](ROUND4-RESULTS.md)), so the shift remains when the session time zone is matched. The `LOCALTIMESTAMP` row differs from `now()` by 0 hours on both. `t::text` is `2026-12-03 12:00:00+09` on PostgreSQL, and TiDB returned the UTC time without an offset.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-04 05:47:46 JST (2026-12-03T20:47:46Z) / PostgreSQL 18 2026-12-04 05:48:35 JST (2026-12-03T20:48:35Z) / TiDB 2026-12-04 05:47:53 JST (2026-12-03T20:47:53Z) |
| What was run | [java/TzJdbc.java](java/TzJdbc.java) |
| Reproduced on TiDB | 3 runs give the same output: `results/tidb/r2_tz_jdbc_20261204-054802.txt`, `results/tidb/r2_tz_jdbc_20261204-054825.txt`, `results/tidb/r2_tz_jdbc_20261204-054835.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_tz_jdbc_20261204-054839.txt](results/pg18/r2_tz_jdbc_20261204-054839.txt) |

PostgreSQL 17 ([r2_tz_jdbc_20261204-054749.txt](results/pg17/r2_tz_jdbc_20261204-054749.txt)):

```text
JVM default time zone: Asia/Tokyo
SHOW TimeZone right after connecting: Asia/Tokyo
== inserts (each one means 2026-12-03 12:00 in Tokyo)
  insert d: error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
  Hint: You will need to rewrite or cast the expression.
  Position: 48
  (row f holds LOCALTIMESTAMP; only its offset from now() is printed below)
== what was stored (expected epoch 1796266800 for rows a to e)
  a setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800 (as meant), t::text 2026-12-03 12:00:00+09
  b setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800 (as meant), t::text 2026-12-03 12:00:00+09
  c setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800 (as meant), t::text 2026-12-03 12:00:00+09
  e literal in the SQL text: epoch 1796266800 (as meant), t::text 2026-12-03 12:00:00+09
  f LOCALTIMESTAMP into timestamptz: now() - t, rounded to hours = 0
== read back through JDBC (JVM in Asia/Tokyo)
  a: getTimestamp 2026-12-03 12:00:00.0, getObject(OffsetDateTime) 2026-12-03T03:00Z
  c: getTimestamp 2026-12-03 12:00:00.0, getObject(OffsetDateTime) 2026-12-03T03:00Z

# exit code: 0
```

TiDB ([r2_tz_jdbc_20261204-054802.txt](results/tidb/r2_tz_jdbc_20261204-054802.txt)):

```text
JVM default time zone: Asia/Tokyo
SHOW TimeZone right after connecting: UTC
== inserts (each one means 2026-12-03 12:00 in Tokyo)
  (row f holds LOCALTIMESTAMP; only its offset from now() is printed below)
== what was stored (expected epoch 1796266800 for rows a to e)
  a setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800 (as meant), t::text 2026-12-03 03:00:00
  b setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200 (off by 9 h), t::text 2026-12-03 12:00:00
  c setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800 (as meant), t::text 2026-12-03 03:00:00
  d setString("2026-12-03 12:00:00") on a timestamptz column: epoch 1796299200 (off by 9 h), t::text 2026-12-03 12:00:00
  e literal in the SQL text: epoch 1796299200 (off by 9 h), t::text 2026-12-03 12:00:00
  f LOCALTIMESTAMP into timestamptz: now() - t, rounded to hours = 0
== read back through JDBC (JVM in Asia/Tokyo)
  a: getTimestamp 2026-12-03 12:00:00.0, getObject(OffsetDateTime) 2026-12-03T03:00Z
  c: getTimestamp 2026-12-03 12:00:00.0, getObject(OffsetDateTime) 2026-12-03T03:00Z

# exit code: 0
```

### 5.4 Identifiers, schemas, collation (`sql/r2_p1_ident.sql`)

The case of identifiers, schemas and `search_path`, comparison of strings with trailing spaces, LIKE/ILIKE, and the position of NULLs in ordering are the same. What differed:

- The database collation is `C` (the PostgreSQL container: `en_US.utf8`). So `ORDER BY` follows code order, `'a' < 'B'` is f and `'B' < 'a'` is t. Uppercase letters come before lowercase (in the order `A`, `B`, `_x`, `a`, `b`, `z`). For the same reason, the order of a sorted UNIQUE column changes. The order with `COLLATE "C"` is the same on both. On PostgreSQL too, a database created with `C` gives the same order as TiDB
- Errors have no `LINE` and `^` lines

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:51:56 JST (2026-12-03T13:51:56Z) / PostgreSQL 18 2026-12-03 22:52:16 JST (2026-12-03T13:52:16Z) / TiDB 2026-12-04 05:38:00 JST (2026-12-03T20:38:00Z) |
| What was run | [sql/r2_p1_ident.sql](sql/r2_p1_ident.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_p1_ident_20261204-053820.txt`, `results/tidb/r2_p1_ident_20261204-054153.txt`, `results/tidb/r2_p1_ident_20261204-054526.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_p1_ident_20261203-225218.txt](results/pg18/r2_p1_ident_20261203-225218.txt) |

PostgreSQL 17 ([r2_p1_ident_20261203-225158.txt](results/pg17/r2_p1_ident_20261203-225158.txt)):

```text
-- 識別子、スキーマ、照合順序、NULL の並び順（指示書 5.4）
\pset null '(null)'
Null display is "(null)".
-- 1. 識別子の大文字小文字
DROP TABLE IF EXISTS "R2User";
NOTICE:  00000: table "R2User" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r2user;
NOTICE:  00000: table "r2user" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE "R2User" (id INT PRIMARY KEY, "Name" TEXT);
CREATE TABLE
CREATE TABLE r2user (id INT PRIMARY KEY, name TEXT);
CREATE TABLE
INSERT INTO "R2User" VALUES (1, 'quoted');
INSERT 0 1
INSERT INTO r2user VALUES (1, 'plain');
INSERT 0 1
SELECT id, "Name" FROM "R2User";
 id |  Name  
----+--------
  1 | quoted
(1 row)

SELECT id, name FROM r2user;
 id | name  
----+-------
  1 | plain
(1 row)

SELECT id, name FROM R2User;
 id | name  
----+-------
  1 | plain
(1 row)

SELECT name FROM "R2User";
ERROR:  42703: column "name" does not exist
LINE 1: SELECT name FROM "R2User";
               ^
HINT:  Perhaps you meant to reference the column "R2User.Name".
LOCATION:  errorMissingColumn, parse_relation.c:3723
SELECT table_name FROM information_schema.tables WHERE lower(table_name) = 'r2user' ORDER BY table_name;
 table_name 
------------
 R2User
 r2user
(2 rows)

DROP TABLE "R2User";
DROP TABLE
DROP TABLE r2user;
DROP TABLE
-- 2. スキーマと search_path（テナントごとにスキーマを分ける設計）
DROP TABLE IF EXISTS r2_tenant_x.r2_doc;
NOTICE:  00000: schema "r2_tenant_x" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1431
DROP TABLE
DROP SCHEMA IF EXISTS r2_tenant_x;
NOTICE:  00000: schema "r2_tenant_x" does not exist, skipping
LOCATION:  does_not_exist_skipping, dropcmds.c:521
DROP SCHEMA
DROP TABLE IF EXISTS public.r2_doc;
NOTICE:  00000: table "r2_doc" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE SCHEMA r2_tenant_x;
CREATE SCHEMA
CREATE TABLE r2_tenant_x.r2_doc (id INT PRIMARY KEY, v TEXT);
CREATE TABLE
CREATE TABLE public.r2_doc (id INT PRIMARY KEY, v TEXT);
CREATE TABLE
INSERT INTO r2_tenant_x.r2_doc VALUES (1, 'tenant x');
INSERT 0 1
INSERT INTO public.r2_doc VALUES (1, 'public');
INSERT 0 1
SHOW search_path;
   search_path   
-----------------
 "$user", public
(1 row)

SELECT v FROM r2_doc;
   v    
--------
 public
(1 row)

SET search_path TO r2_tenant_x, public;
SET
SHOW search_path;
     search_path     
---------------------
 r2_tenant_x, public
(1 row)

SELECT current_schema();
 current_schema 
----------------
 r2_tenant_x
(1 row)

SELECT v FROM r2_doc;
    v     
----------
 tenant x
(1 row)

INSERT INTO r2_doc VALUES (2, 'unqualified insert');
INSERT 0 1
RESET search_path;
RESET
SELECT 'r2_tenant_x' AS schema_name, id, v FROM r2_tenant_x.r2_doc
UNION ALL SELECT 'public', id, v FROM public.r2_doc ORDER BY 1, 2;
 schema_name | id |         v          
-------------+----+--------------------
 public      |  1 | public
 r2_tenant_x |  1 | tenant x
 r2_tenant_x |  2 | unqualified insert
(3 rows)

SELECT schema_name FROM information_schema.schemata WHERE schema_name = 'r2_tenant_x';
 schema_name 
-------------
 r2_tenant_x
(1 row)

DROP TABLE r2_tenant_x.r2_doc;
DROP TABLE
DROP SCHEMA r2_tenant_x;
DROP SCHEMA
DROP TABLE public.r2_doc;
DROP TABLE
-- 3. 文字列の比較（末尾の空白、大文字小文字）
SELECT 'a' = 'a ' AS text_trailing, 'a'::varchar = 'a '::varchar AS varchar_trailing, 'A' = 'a' AS upper_eq_lower;
 text_trailing | varchar_trailing | upper_eq_lower 
---------------+------------------+----------------
 f             | f                | f
(1 row)

SELECT 'a' < 'B' AS a_lt_upper_b, 'a' < 'b' AS a_lt_b, 'B' < 'a' AS upper_b_lt_a;
 a_lt_upper_b | a_lt_b | upper_b_lt_a 
--------------+--------+--------------
 t            | t      | f
(1 row)

DROP TABLE IF EXISTS r2_u;
NOTICE:  00000: table "r2_u" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_u (s TEXT UNIQUE, vs VARCHAR(10) UNIQUE);
CREATE TABLE
INSERT INTO r2_u VALUES ('a', 'a');
INSERT 0 1
INSERT INTO r2_u VALUES ('a ', 'a ');
INSERT 0 1
INSERT INTO r2_u VALUES ('A', 'A');
INSERT 0 1
SELECT '[' || s || ']' AS s, '[' || vs || ']' AS vs FROM r2_u ORDER BY s;
  s   |  vs  
------+------
 [a ] | [a ]
 [a]  | [a]
 [A]  | [A]
(3 rows)

SELECT count(*) AS rows_eq_a FROM r2_u WHERE s = 'a';
 rows_eq_a 
-----------
         1
(1 row)

DROP TABLE r2_u;
DROP TABLE
-- 4. 並び順（英字、記号、数字、ひらがな、カタカナ、漢字、半角カナ、アクセント付き）
SELECT datcollate, datctype FROM pg_database WHERE datname = current_database();
 datcollate |  datctype  
------------+------------
 en_US.utf8 | en_US.utf8
(1 row)

SELECT s FROM (VALUES ('b'), ('B'), ('a'), ('A'), ('_x'), ('1'), ('あ'), ('ア'), ('亜'), ('ｱ'), ('é'), ('z'), ('い'), ('か')) AS t(s) ORDER BY s;
 s  
----
 1
 a
 A
 b
 B
 é
 _x
 z
 あ
 ア
 ｱ
 い
 か
 亜
(14 rows)

SELECT s FROM (VALUES ('b'), ('B'), ('a'), ('A'), ('_x'), ('1'), ('あ'), ('ア'), ('亜'), ('ｱ'), ('é'), ('z'), ('い'), ('か')) AS t(s) ORDER BY s COLLATE "C";
 s  
----
 1
 A
 B
 _x
 a
 b
 z
 é
 あ
 い
 か
 ア
 亜
 ｱ
(14 rows)

SELECT upper('é') AS upper_e_acute, lower('Ä') AS lower_a_umlaut, length('あいう') AS len_ja, octet_length('あいう') AS octets_ja;
 upper_e_acute | lower_a_umlaut | len_ja | octets_ja 
---------------+----------------+--------+-----------
 É             | ä              |      3 |         9
(1 row)

-- 5. LIKE と ILIKE
SELECT 'Tokyo' LIKE 'tok%' AS like_lower, 'Tokyo' LIKE 'Tok%' AS like_exact, 'Tokyo' ILIKE 'tok%' AS ilike;
 like_lower | like_exact | ilike 
------------+------------+-------
 f          | t          | t
(1 row)

SELECT 'a_b' LIKE 'a\_b' AS escaped_underscore, 'axb' LIKE 'a\_b' AS escaped_no_match, 'TOKYO' ~* 'tokyo' AS regex_ci, 'ÉCOLE' ILIKE 'école' AS ilike_accent;
 escaped_underscore | escaped_no_match | regex_ci | ilike_accent 
--------------------+------------------+----------+--------------
 t                  | f                | t        | t
(1 row)

SELECT 'あいう' LIKE 'あ%' AS like_ja, 'アイウ' ILIKE 'あ%' AS ilike_kana;
 like_ja | ilike_kana 
---------+------------
 t       | f
(1 row)

-- 6. NULL の並び順（PostgreSQL は昇順で NULL が最後、降順で最初）
SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v;
   v    
--------
      1
      2
 (null)
(3 rows)

SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v DESC;
   v    
--------
 (null)
      2
      1
(3 rows)

SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v NULLS FIRST;
   v    
--------
 (null)
      1
      2
(3 rows)

SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v DESC NULLS LAST;
   v    
--------
      2
      1
 (null)
(3 rows)

DROP TABLE IF EXISTS r2_n;
NOTICE:  00000: table "r2_n" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_n (id INT PRIMARY KEY, v INT);
CREATE TABLE
CREATE INDEX r2_n_v ON r2_n (v);
CREATE INDEX
INSERT INTO r2_n VALUES (1, 2), (2, NULL), (3, 1);
INSERT 0 3
SELECT id, v FROM r2_n ORDER BY v;
 id |   v    
----+--------
  3 |      1
  1 |      2
  2 | (null)
(3 rows)

SELECT id, v FROM r2_n ORDER BY v DESC;
 id |   v    
----+--------
  2 | (null)
  1 |      2
  3 |      1
(3 rows)

SELECT id, v FROM r2_n ORDER BY v LIMIT 1;
 id | v 
----+---
  3 | 1
(1 row)

SELECT min(v) AS min_v, max(v) AS max_v FROM r2_n;
 min_v | max_v 
-------+-------
     1 |     2
(1 row)

DROP TABLE r2_n;
DROP TABLE

# psql exit code: 0
```

TiDB ([r2_p1_ident_20261204-053820.txt](results/tidb/r2_p1_ident_20261204-053820.txt)):

```text
-- 識別子、スキーマ、照合順序、NULL の並び順（指示書 5.4）
\pset null '(null)'
Null display is "(null)".
-- 1. 識別子の大文字小文字
DROP TABLE IF EXISTS "R2User";
NOTICE:  00000: table "R2User" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r2user;
NOTICE:  00000: table "r2user" does not exist, skipping
DROP TABLE
CREATE TABLE "R2User" (id INT PRIMARY KEY, "Name" TEXT);
CREATE TABLE
CREATE TABLE r2user (id INT PRIMARY KEY, name TEXT);
CREATE TABLE
INSERT INTO "R2User" VALUES (1, 'quoted');
INSERT 0 1
INSERT INTO r2user VALUES (1, 'plain');
INSERT 0 1
SELECT id, "Name" FROM "R2User";
 id |  Name  
----+--------
  1 | quoted
(1 row)

SELECT id, name FROM r2user;
 id | name  
----+-------
  1 | plain
(1 row)

SELECT id, name FROM R2User;
 id | name  
----+-------
  1 | plain
(1 row)

SELECT name FROM "R2User";
ERROR:  42703: column "name" does not exist
HINT:  Perhaps you meant to reference the column "R2User.Name".
SELECT table_name FROM information_schema.tables WHERE lower(table_name) = 'r2user' ORDER BY table_name;
 table_name 
------------
 R2User
 r2user
(2 rows)

DROP TABLE "R2User";
DROP TABLE
DROP TABLE r2user;
DROP TABLE
-- 2. スキーマと search_path（テナントごとにスキーマを分ける設計）
DROP TABLE IF EXISTS r2_tenant_x.r2_doc;
NOTICE:  00000: table "r2_doc" does not exist, skipping
DROP TABLE
DROP SCHEMA IF EXISTS r2_tenant_x;
DROP SCHEMA
DROP TABLE IF EXISTS public.r2_doc;
NOTICE:  00000: table "r2_doc" does not exist, skipping
DROP TABLE
CREATE SCHEMA r2_tenant_x;
CREATE SCHEMA
CREATE TABLE r2_tenant_x.r2_doc (id INT PRIMARY KEY, v TEXT);
CREATE TABLE
CREATE TABLE public.r2_doc (id INT PRIMARY KEY, v TEXT);
CREATE TABLE
INSERT INTO r2_tenant_x.r2_doc VALUES (1, 'tenant x');
INSERT 0 1
INSERT INTO public.r2_doc VALUES (1, 'public');
INSERT 0 1
SHOW search_path;
   search_path   
-----------------
 "$user", public
(1 row)

SELECT v FROM r2_doc;
   v    
--------
 public
(1 row)

SET search_path TO r2_tenant_x, public;
SET
SHOW search_path;
     search_path     
---------------------
 r2_tenant_x, public
(1 row)

SELECT current_schema();
 current_schema 
----------------
 r2_tenant_x
(1 row)

SELECT v FROM r2_doc;
    v     
----------
 tenant x
(1 row)

INSERT INTO r2_doc VALUES (2, 'unqualified insert');
INSERT 0 1
RESET search_path;
RESET
SELECT 'r2_tenant_x' AS schema_name, id, v FROM r2_tenant_x.r2_doc
UNION ALL SELECT 'public', id, v FROM public.r2_doc ORDER BY 1, 2;
 schema_name | id |         v          
-------------+----+--------------------
 public      |  1 | public
 r2_tenant_x |  1 | tenant x
 r2_tenant_x |  2 | unqualified insert
(3 rows)

SELECT schema_name FROM information_schema.schemata WHERE schema_name = 'r2_tenant_x';
 schema_name 
-------------
 r2_tenant_x
(1 row)

DROP TABLE r2_tenant_x.r2_doc;
DROP TABLE
DROP SCHEMA r2_tenant_x;
DROP SCHEMA
DROP TABLE public.r2_doc;
DROP TABLE
-- 3. 文字列の比較（末尾の空白、大文字小文字）
SELECT 'a' = 'a ' AS text_trailing, 'a'::varchar = 'a '::varchar AS varchar_trailing, 'A' = 'a' AS upper_eq_lower;
 text_trailing | varchar_trailing | upper_eq_lower 
---------------+------------------+----------------
 f             | f                | f
(1 row)

SELECT 'a' < 'B' AS a_lt_upper_b, 'a' < 'b' AS a_lt_b, 'B' < 'a' AS upper_b_lt_a;
 a_lt_upper_b | a_lt_b | upper_b_lt_a 
--------------+--------+--------------
 f            | t      | t
(1 row)

DROP TABLE IF EXISTS r2_u;
NOTICE:  00000: table "r2_u" does not exist, skipping
DROP TABLE
CREATE TABLE r2_u (s TEXT UNIQUE, vs VARCHAR(10) UNIQUE);
CREATE TABLE
INSERT INTO r2_u VALUES ('a', 'a');
INSERT 0 1
INSERT INTO r2_u VALUES ('a ', 'a ');
INSERT 0 1
INSERT INTO r2_u VALUES ('A', 'A');
INSERT 0 1
SELECT '[' || s || ']' AS s, '[' || vs || ']' AS vs FROM r2_u ORDER BY s;
  s   |  vs  
------+------
 [A]  | [A]
 [a ] | [a ]
 [a]  | [a]
(3 rows)

SELECT count(*) AS rows_eq_a FROM r2_u WHERE s = 'a';
 rows_eq_a 
-----------
         1
(1 row)

DROP TABLE r2_u;
DROP TABLE
-- 4. 並び順（英字、記号、数字、ひらがな、カタカナ、漢字、半角カナ、アクセント付き）
SELECT datcollate, datctype FROM pg_database WHERE datname = current_database();
 datcollate | datctype 
------------+----------
 C          | C
(1 row)

SELECT s FROM (VALUES ('b'), ('B'), ('a'), ('A'), ('_x'), ('1'), ('あ'), ('ア'), ('亜'), ('ｱ'), ('é'), ('z'), ('い'), ('か')) AS t(s) ORDER BY s;
 s  
----
 1
 A
 B
 _x
 a
 b
 z
 é
 あ
 い
 か
 ア
 亜
 ｱ
(14 rows)

SELECT s FROM (VALUES ('b'), ('B'), ('a'), ('A'), ('_x'), ('1'), ('あ'), ('ア'), ('亜'), ('ｱ'), ('é'), ('z'), ('い'), ('か')) AS t(s) ORDER BY s COLLATE "C";
 s  
----
 1
 A
 B
 _x
 a
 b
 z
 é
 あ
 い
 か
 ア
 亜
 ｱ
(14 rows)

SELECT upper('é') AS upper_e_acute, lower('Ä') AS lower_a_umlaut, length('あいう') AS len_ja, octet_length('あいう') AS octets_ja;
 upper_e_acute | lower_a_umlaut | len_ja | octets_ja 
---------------+----------------+--------+-----------
 É             | ä              |      3 |         9
(1 row)

-- 5. LIKE と ILIKE
SELECT 'Tokyo' LIKE 'tok%' AS like_lower, 'Tokyo' LIKE 'Tok%' AS like_exact, 'Tokyo' ILIKE 'tok%' AS ilike;
 like_lower | like_exact | ilike 
------------+------------+-------
 f          | t          | t
(1 row)

SELECT 'a_b' LIKE 'a\_b' AS escaped_underscore, 'axb' LIKE 'a\_b' AS escaped_no_match, 'TOKYO' ~* 'tokyo' AS regex_ci, 'ÉCOLE' ILIKE 'école' AS ilike_accent;
 escaped_underscore | escaped_no_match | regex_ci | ilike_accent 
--------------------+------------------+----------+--------------
 t                  | f                | t        | t
(1 row)

SELECT 'あいう' LIKE 'あ%' AS like_ja, 'アイウ' ILIKE 'あ%' AS ilike_kana;
 like_ja | ilike_kana 
---------+------------
 t       | f
(1 row)

-- 6. NULL の並び順（PostgreSQL は昇順で NULL が最後、降順で最初）
SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v;
   v    
--------
      1
      2
 (null)
(3 rows)

SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v DESC;
   v    
--------
 (null)
      2
      1
(3 rows)

SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v NULLS FIRST;
   v    
--------
 (null)
      1
      2
(3 rows)

SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v DESC NULLS LAST;
   v    
--------
      2
      1
 (null)
(3 rows)

DROP TABLE IF EXISTS r2_n;
NOTICE:  00000: table "r2_n" does not exist, skipping
DROP TABLE
CREATE TABLE r2_n (id INT PRIMARY KEY, v INT);
CREATE TABLE
CREATE INDEX r2_n_v ON r2_n (v);
CREATE INDEX
INSERT INTO r2_n VALUES (1, 2), (2, NULL), (3, 1);
INSERT 0 3
SELECT id, v FROM r2_n ORDER BY v;
 id |   v    
----+--------
  3 |      1
  1 |      2
  2 | (null)
(3 rows)

SELECT id, v FROM r2_n ORDER BY v DESC;
 id |   v    
----+--------
  2 | (null)
  1 |      2
  3 |      1
(3 rows)

SELECT id, v FROM r2_n ORDER BY v LIMIT 1;
 id | v 
----+---
  3 | 1
(1 row)

SELECT min(v) AS min_v, max(v) AS max_v FROM r2_n;
 min_v | max_v 
-------+-------
     1 |     2
(1 row)

DROP TABLE r2_n;
DROP TABLE

# psql exit code: 0
```

### 5.3 and 5.8 Advisory locks, LISTEN/NOTIFY, READ ONLY, timeouts (`sql/r2_p1_session.sql`)

The advisory lock functions, LISTEN/NOTIFY in the same session (the notification arrives), READ ONLY transactions and `default_transaction_read_only`, `57014` with `statement_timeout` at 1 second, and the connection being closed (`25P03`) with `idle_in_transaction_session_timeout` at 1 second are the same. What differed:

- No WARNING when releasing an advisory lock that is not held
- The default `statement_timeout` is `43200000ms` (12 hours) and the default `idle_in_transaction_session_timeout` is `300000ms` (5 minutes). PostgreSQL's default for both is 0 (no limit). With the defaults, a connection that keeps a transaction open and does nothing for 5 minutes should be closed (we did not run an experiment that waits 5 minutes). The official pages we looked at (compatibility, types, FAQ) do not give these defaults. The 2 pages fetched after the round 3 audit give defaults, and they differ from the values observed on this instance. The Session Parameters page (https://docs.pingcap.com/tidbcloud/pg-session-parameters/ ) gives `60000ms` as the default of `statement_timeout`. The Limits and Constraints page (https://docs.pingcap.com/tidbcloud/pg-limits-constraints/ ) says "60 seconds by default" in the "Statement timeout" row of its table and "600 seconds (10 minutes) by default" in the "Idle transaction timeout" row. Settings per instance may override them, and we have not checked which value is the real default (No. 30 in FINDINGS.md)
- When the connection is closed, psql shows `SSL connection has been closed unexpectedly` (because the connection uses TLS)

LISTEN/NOTIFY was not checked for notifications to another session.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:55:08 JST (2026-12-03T13:55:08Z) / PostgreSQL 18 2026-12-03 22:55:46 JST (2026-12-03T13:55:46Z) / TiDB 2026-12-04 05:38:20 JST (2026-12-03T20:38:20Z) |
| What was run | [sql/r2_p1_session.sql](sql/r2_p1_session.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_p1_session_20261204-053840.txt`, `results/tidb/r2_p1_session_20261204-054214.txt`, `results/tidb/r2_p1_session_20261204-054546.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_p1_session_20261203-225552.txt](results/pg18/r2_p1_session_20261203-225552.txt) |

PostgreSQL 17 ([r2_p1_session_20261203-225513.txt](results/pg17/r2_p1_session_20261203-225513.txt)):

```text
-- 1セッションで確かめるもの: アドバイザリーロックの関数、LISTEN/NOTIFY、READ ONLY、タイムアウト（指示書 5.3、5.8）
-- 2セッションでの排他は harness/scenarios.py の p1-adv-session と p1-adv-xact、lock_timeout は p1-lock-timeout
-- 1. アドバイザリーロックの関数
SELECT pg_try_advisory_lock(42) AS try_lock;
 try_lock 
----------
 t
(1 row)

SELECT pg_advisory_unlock(42) AS unlock;
 unlock 
--------
 t
(1 row)

SELECT pg_advisory_unlock(42) AS unlock_again;
WARNING:  01000: you don't own a lock of type ExclusiveLock
LOCATION:  LockRelease, lock.c:2005
 unlock_again 
--------------
 f
(1 row)

SELECT pg_advisory_lock(42);
 pg_advisory_lock 
------------------
 
(1 row)

SELECT pg_advisory_unlock_all();
 pg_advisory_unlock_all 
------------------------
 
(1 row)

SELECT pg_try_advisory_lock(1, 2) AS try_lock_two_keys;
 try_lock_two_keys 
-------------------
 t
(1 row)

SELECT pg_advisory_unlock(1, 2) AS unlock_two_keys;
 unlock_two_keys 
-----------------
 t
(1 row)

SELECT pg_try_advisory_lock_shared(42) AS try_shared;
 try_shared 
------------
 t
(1 row)

SELECT pg_advisory_unlock_shared(42) AS unlock_shared;
 unlock_shared 
---------------
 t
(1 row)

BEGIN;
BEGIN
SELECT pg_advisory_xact_lock(43);
 pg_advisory_xact_lock 
-----------------------
 
(1 row)

SELECT pg_try_advisory_xact_lock(44) AS try_xact_lock;
 try_xact_lock 
---------------
 t
(1 row)

SELECT count(*) AS advisory_locks_held FROM pg_locks WHERE locktype = 'advisory' AND pid = pg_backend_pid();
 advisory_locks_held 
---------------------
                   2
(1 row)

COMMIT;
COMMIT
SELECT count(*) AS advisory_locks_after_commit FROM pg_locks WHERE locktype = 'advisory' AND pid = pg_backend_pid();
 advisory_locks_after_commit 
-----------------------------
                           0
(1 row)

-- 2. LISTEN と NOTIFY（同じセッションで受け取る。psql は受け取った通知を次の文の後に表示する）
LISTEN r2_chan;
LISTEN
NOTIFY r2_chan, 'hello';
NOTIFY
Asynchronous notification "r2_chan" with payload "hello" received from server process with PID 1494.
SELECT 1 AS after_notify;
 after_notify 
--------------
            1
(1 row)

SELECT pg_notify('r2_chan', 'hello2');
 pg_notify 
-----------
 
(1 row)

Asynchronous notification "r2_chan" with payload "hello2" received from server process with PID 1494.
SELECT 1 AS after_pg_notify;
 after_pg_notify 
-----------------
               1
(1 row)

UNLISTEN r2_chan;
UNLISTEN
NOTIFY r2_chan, 'not received';
NOTIFY
SELECT 1 AS after_unlisten;
 after_unlisten 
----------------
              1
(1 row)

-- 3. READ ONLY
DROP TABLE IF EXISTS r2_ro;
NOTICE:  00000: table "r2_ro" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_ro (id INT PRIMARY KEY);
CREATE TABLE
BEGIN READ ONLY;
BEGIN
SELECT count(*) AS rows_in_read_only FROM r2_ro;
 rows_in_read_only 
-------------------
                 0
(1 row)

INSERT INTO r2_ro VALUES (1);
ERROR:  25006: cannot execute INSERT in a read-only transaction
LOCATION:  PreventCommandIfReadOnly, utility.c:407
ROLLBACK;
ROLLBACK
BEGIN READ ONLY;
BEGIN
CREATE TABLE r2_ro2 (id INT);
ERROR:  25006: cannot execute CREATE TABLE in a read-only transaction
LOCATION:  PreventCommandIfReadOnly, utility.c:407
ROLLBACK;
ROLLBACK
BEGIN;
BEGIN
SET TRANSACTION READ ONLY;
SET
UPDATE r2_ro SET id = 2;
ERROR:  25006: cannot execute UPDATE in a read-only transaction
LOCATION:  PreventCommandIfReadOnly, utility.c:407
ROLLBACK;
ROLLBACK
SET default_transaction_read_only = on;
SET
INSERT INTO r2_ro VALUES (3);
ERROR:  25006: cannot execute INSERT in a read-only transaction
LOCATION:  PreventCommandIfReadOnly, utility.c:407
SHOW transaction_read_only;
 transaction_read_only 
-----------------------
 on
(1 row)

RESET default_transaction_read_only;
RESET
INSERT INTO r2_ro VALUES (4);
INSERT 0 1
SELECT id FROM r2_ro ORDER BY id;
 id 
----
  4
(1 row)

DROP TABLE r2_ro;
DROP TABLE
DROP TABLE IF EXISTS r2_ro2;
NOTICE:  00000: table "r2_ro2" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
-- 4. タイムアウトの設定
SHOW statement_timeout;
 statement_timeout 
-------------------
 0
(1 row)

SHOW lock_timeout;
 lock_timeout 
--------------
 0
(1 row)

SHOW idle_in_transaction_session_timeout;
 idle_in_transaction_session_timeout 
-------------------------------------
 0
(1 row)

SET statement_timeout = '1s';
SET
SELECT pg_sleep(3);
ERROR:  57014: canceling statement due to statement timeout
LOCATION:  ProcessInterrupts, postgres.c:3410
RESET statement_timeout;
RESET
SELECT pg_sleep(0.1);
 pg_sleep 
----------
 
(1 row)

-- 5. idle_in_transaction_session_timeout（PostgreSQL はセッションを切る。psql はそこで終わるので最後に置く）
SET idle_in_transaction_session_timeout = '1s';
SET
BEGIN;
BEGIN
SELECT 1 AS in_transaction;
 in_transaction 
----------------
              1
(1 row)

\! sleep 3
SELECT 2 AS after_idle;
FATAL:  25P03: terminating connection due to idle-in-transaction timeout
LOCATION:  ProcessInterrupts, postgres.c:3451
server closed the connection unexpectedly
	This probably means the server terminated abnormally
	before or while processing the request.
connection to server was lost

# psql exit code: 2
```

TiDB ([r2_p1_session_20261204-053840.txt](results/tidb/r2_p1_session_20261204-053840.txt)):

```text
-- 1セッションで確かめるもの: アドバイザリーロックの関数、LISTEN/NOTIFY、READ ONLY、タイムアウト（指示書 5.3、5.8）
-- 2セッションでの排他は harness/scenarios.py の p1-adv-session と p1-adv-xact、lock_timeout は p1-lock-timeout
-- 1. アドバイザリーロックの関数
SELECT pg_try_advisory_lock(42) AS try_lock;
 try_lock 
----------
 t
(1 row)

SELECT pg_advisory_unlock(42) AS unlock;
 unlock 
--------
 t
(1 row)

SELECT pg_advisory_unlock(42) AS unlock_again;
 unlock_again 
--------------
 f
(1 row)

SELECT pg_advisory_lock(42);
 pg_advisory_lock 
------------------
 
(1 row)

SELECT pg_advisory_unlock_all();
 pg_advisory_unlock_all 
------------------------
 
(1 row)

SELECT pg_try_advisory_lock(1, 2) AS try_lock_two_keys;
 try_lock_two_keys 
-------------------
 t
(1 row)

SELECT pg_advisory_unlock(1, 2) AS unlock_two_keys;
 unlock_two_keys 
-----------------
 t
(1 row)

SELECT pg_try_advisory_lock_shared(42) AS try_shared;
 try_shared 
------------
 t
(1 row)

SELECT pg_advisory_unlock_shared(42) AS unlock_shared;
 unlock_shared 
---------------
 t
(1 row)

BEGIN;
BEGIN
SELECT pg_advisory_xact_lock(43);
 pg_advisory_xact_lock 
-----------------------
 
(1 row)

SELECT pg_try_advisory_xact_lock(44) AS try_xact_lock;
 try_xact_lock 
---------------
 t
(1 row)

SELECT count(*) AS advisory_locks_held FROM pg_locks WHERE locktype = 'advisory' AND pid = pg_backend_pid();
 advisory_locks_held 
---------------------
                   2
(1 row)

COMMIT;
COMMIT
SELECT count(*) AS advisory_locks_after_commit FROM pg_locks WHERE locktype = 'advisory' AND pid = pg_backend_pid();
 advisory_locks_after_commit 
-----------------------------
                           0
(1 row)

-- 2. LISTEN と NOTIFY（同じセッションで受け取る。psql は受け取った通知を次の文の後に表示する）
LISTEN r2_chan;
LISTEN
NOTIFY r2_chan, 'hello';
NOTIFY
Asynchronous notification "r2_chan" with payload "hello" received from server process with PID 1114576976.
SELECT 1 AS after_notify;
 after_notify 
--------------
            1
(1 row)

SELECT pg_notify('r2_chan', 'hello2');
 pg_notify 
-----------
 
(1 row)

Asynchronous notification "r2_chan" with payload "hello2" received from server process with PID 1114576976.
SELECT 1 AS after_pg_notify;
 after_pg_notify 
-----------------
               1
(1 row)

UNLISTEN r2_chan;
UNLISTEN
NOTIFY r2_chan, 'not received';
NOTIFY
SELECT 1 AS after_unlisten;
 after_unlisten 
----------------
              1
(1 row)

-- 3. READ ONLY
DROP TABLE IF EXISTS r2_ro;
NOTICE:  00000: table "r2_ro" does not exist, skipping
DROP TABLE
CREATE TABLE r2_ro (id INT PRIMARY KEY);
CREATE TABLE
BEGIN READ ONLY;
BEGIN
SELECT count(*) AS rows_in_read_only FROM r2_ro;
 rows_in_read_only 
-------------------
                 0
(1 row)

INSERT INTO r2_ro VALUES (1);
ERROR:  25006: cannot execute INSERT in a read-only transaction
ROLLBACK;
ROLLBACK
BEGIN READ ONLY;
BEGIN
CREATE TABLE r2_ro2 (id INT);
ERROR:  25006: cannot execute CREATE TABLE in a read-only transaction
ROLLBACK;
ROLLBACK
BEGIN;
BEGIN
SET TRANSACTION READ ONLY;
SET
UPDATE r2_ro SET id = 2;
ERROR:  25006: cannot execute UPDATE in a read-only transaction
ROLLBACK;
ROLLBACK
SET default_transaction_read_only = on;
SET
INSERT INTO r2_ro VALUES (3);
ERROR:  25006: cannot execute INSERT in a read-only transaction
SHOW transaction_read_only;
 transaction_read_only 
-----------------------
 on
(1 row)

RESET default_transaction_read_only;
RESET
INSERT INTO r2_ro VALUES (4);
INSERT 0 1
SELECT id FROM r2_ro ORDER BY id;
 id 
----
  4
(1 row)

DROP TABLE r2_ro;
DROP TABLE
DROP TABLE IF EXISTS r2_ro2;
NOTICE:  00000: table "r2_ro2" does not exist, skipping
DROP TABLE
-- 4. タイムアウトの設定
SHOW statement_timeout;
 statement_timeout 
-------------------
 43200000ms
(1 row)

SHOW lock_timeout;
 lock_timeout 
--------------
 0
(1 row)

SHOW idle_in_transaction_session_timeout;
 idle_in_transaction_session_timeout 
-------------------------------------
 300000ms
(1 row)

SET statement_timeout = '1s';
SET
SELECT pg_sleep(3);
ERROR:  57014: canceling statement due to statement timeout
RESET statement_timeout;
RESET
SELECT pg_sleep(0.1);
 pg_sleep 
----------
 
(1 row)

-- 5. idle_in_transaction_session_timeout（PostgreSQL はセッションを切る。psql はそこで終わるので最後に置く）
SET idle_in_transaction_session_timeout = '1s';
SET
BEGIN;
BEGIN
SELECT 1 AS in_transaction;
 in_transaction 
----------------
              1
(1 row)

\! sleep 3
SELECT 2 AS after_idle;
FATAL:  25P03: terminating connection due to idle-in-transaction timeout
SSL connection has been closed unexpectedly
connection to server was lost

# psql exit code: 2
```

### 3.5 Metadata (`sql/r2_p1_meta.sql`)

`information_schema.columns`, the rows of primary key, foreign key and UNIQUE constraints, `key_column_usage`, `referential_constraints`, `pg_attribute`, `pg_indexes` and `pg_get_serial_sequence` are the same apart from the CHAR and REAL columns. What differed:

- CHAR(3) and REAL columns appear as `character varying` and `double precision` in both `information_schema.columns` and `format_type` (as the type rewriting implies)
- `information_schema.table_constraints` has no NOT NULL rows (PostgreSQL has 4, the same as round 1's Case 3)
- `start_value` and `increment` in `information_schema.sequences` come back as a numeric type (PostgreSQL: a string type)

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:57:14 JST (2026-12-03T13:57:14Z) / PostgreSQL 18 2026-12-03 22:57:17 JST (2026-12-03T13:57:17Z) / TiDB 2026-12-04 05:38:41 JST (2026-12-03T20:38:41Z) |
| What was run | [sql/r2_p1_meta.sql](sql/r2_p1_meta.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_p1_meta_20261204-053852.txt`, `results/tidb/r2_p1_meta_20261204-054225.txt`, `results/tidb/r2_p1_meta_20261204-054557.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_p1_meta_20261203-225718.txt](results/pg18/r2_p1_meta_20261203-225718.txt) |

PostgreSQL 17 ([r2_p1_meta_20261203-225716.txt](results/pg17/r2_p1_meta_20261203-225716.txt)):

```text
-- メタデータの細部（指示書 3.5）。JDBC の DatabaseMetaData は java/P1Jdbc.java、pg_dump は別に流す
\pset null '(null)'
Null display is "(null)".
DROP TABLE IF EXISTS r2_md_child;
NOTICE:  00000: table "r2_md_child" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r2_md;
NOTICE:  00000: table "r2_md" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TYPE IF EXISTS r2_md_kind;
NOTICE:  00000: type "r2_md_kind" does not exist, skipping
LOCATION:  does_not_exist_skipping, dropcmds.c:521
DROP TYPE
CREATE TYPE r2_md_kind AS ENUM ('a', 'b');
CREATE TYPE
CREATE TABLE r2_md (
  id SERIAL PRIMARY KEY,
  ident INT GENERATED ALWAYS AS IDENTITY,
  s SMALLINT DEFAULT 1,
  c CHAR(3),
  vc VARCHAR(20) NOT NULL DEFAULT 'x',
  n NUMERIC(10,2),
  r REAL,
  t TIMESTAMPTZ DEFAULT now(),
  k r2_md_kind,
  j JSONB,
  b BYTEA
);
CREATE TABLE
CREATE TABLE r2_md_child (id INT PRIMARY KEY, md_id INT REFERENCES r2_md (id) ON DELETE CASCADE);
CREATE TABLE
CREATE INDEX r2_md_vc ON r2_md (vc);
CREATE INDEX
-- 1. information_schema.columns
SELECT column_name, ordinal_position AS pos, data_type, udt_name, column_default, is_nullable, is_identity, identity_generation,
       character_maximum_length AS char_len, numeric_precision AS num_prec, numeric_scale AS num_scale, datetime_precision AS dt_prec
  FROM information_schema.columns WHERE table_schema = 'public' AND table_name = 'r2_md' ORDER BY ordinal_position;
 column_name | pos |        data_type         |  udt_name   |          column_default           | is_nullable | is_identity | identity_generation | char_len | num_prec | num_scale | dt_prec 
-------------+-----+--------------------------+-------------+-----------------------------------+-------------+-------------+---------------------+----------+----------+-----------+---------
 id          |   1 | integer                  | int4        | nextval('r2_md_id_seq'::regclass) | NO          | NO          | (null)              |   (null) |       32 |         0 |  (null)
 ident       |   2 | integer                  | int4        | (null)                            | NO          | YES         | ALWAYS              |   (null) |       32 |         0 |  (null)
 s           |   3 | smallint                 | int2        | 1                                 | YES         | NO          | (null)              |   (null) |       16 |         0 |  (null)
 c           |   4 | character                | bpchar      | (null)                            | YES         | NO          | (null)              |        3 |   (null) |    (null) |  (null)
 vc          |   5 | character varying        | varchar     | 'x'::character varying            | NO          | NO          | (null)              |       20 |   (null) |    (null) |  (null)
 n           |   6 | numeric                  | numeric     | (null)                            | YES         | NO          | (null)              |   (null) |       10 |         2 |  (null)
 r           |   7 | real                     | float4      | (null)                            | YES         | NO          | (null)              |   (null) |       24 |    (null) |  (null)
 t           |   8 | timestamp with time zone | timestamptz | now()                             | YES         | NO          | (null)              |   (null) |   (null) |    (null) |       6
 k           |   9 | USER-DEFINED             | r2_md_kind  | (null)                            | YES         | NO          | (null)              |   (null) |   (null) |    (null) |  (null)
 j           |  10 | jsonb                    | jsonb       | (null)                            | YES         | NO          | (null)              |   (null) |   (null) |    (null) |  (null)
 b           |  11 | bytea                    | bytea       | (null)                            | YES         | NO          | (null)              |   (null) |   (null) |    (null) |  (null)
(11 rows)

-- 2. 制約とキー（NOT NULL の CHECK は除く。PostgreSQL 17 は内部番号入りの名前で毎回変わり、18 は列名から付ける）
SELECT constraint_name, constraint_type FROM information_schema.table_constraints
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') AND constraint_name NOT LIKE '%not\_null'
 ORDER BY table_name, constraint_type, constraint_name;
    constraint_name     | constraint_type 
------------------------+-----------------
 r2_md_pkey             | PRIMARY KEY
 r2_md_child_md_id_fkey | FOREIGN KEY
 r2_md_child_pkey       | PRIMARY KEY
(3 rows)

SELECT count(*) AS not_null_checks FROM information_schema.table_constraints
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') AND constraint_name LIKE '%not\_null';
 not_null_checks 
-----------------
               4
(1 row)

SELECT constraint_name, table_name, column_name, ordinal_position FROM information_schema.key_column_usage
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') ORDER BY table_name, constraint_name, ordinal_position;
    constraint_name     | table_name  | column_name | ordinal_position 
------------------------+-------------+-------------+------------------
 r2_md_pkey             | r2_md       | id          |                1
 r2_md_child_md_id_fkey | r2_md_child | md_id       |                1
 r2_md_child_pkey       | r2_md_child | id          |                1
(3 rows)

SELECT constraint_name, unique_constraint_name, update_rule, delete_rule FROM information_schema.referential_constraints
 WHERE constraint_schema = 'public' AND constraint_name LIKE 'r2_md%' ORDER BY constraint_name;
    constraint_name     | unique_constraint_name | update_rule | delete_rule 
------------------------+------------------------+-------------+-------------
 r2_md_child_md_id_fkey | r2_md_pkey             | NO ACTION   | CASCADE
(1 row)

-- 3. pg_catalog
SELECT a.attname, format_type(a.atttypid, a.atttypmod) AS formatted, a.attnotnull, a.attidentity
  FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace
 WHERE n.nspname = 'public' AND c.relname = 'r2_md' AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum;
 attname |        formatted         | attnotnull | attidentity 
---------+--------------------------+------------+-------------
 id      | integer                  | t          | 
 ident   | integer                  | t          | a
 s       | smallint                 | f          | 
 c       | character(3)             | f          | 
 vc      | character varying(20)    | t          | 
 n       | numeric(10,2)            | f          | 
 r       | real                     | f          | 
 t       | timestamp with time zone | f          | 
 k       | r2_md_kind               | f          | 
 j       | jsonb                    | f          | 
 b       | bytea                    | f          | 
(11 rows)

SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = 'public' AND tablename = 'r2_md' ORDER BY indexname;
 indexname  |                            indexdef                             
------------+-----------------------------------------------------------------
 r2_md_pkey | CREATE UNIQUE INDEX r2_md_pkey ON public.r2_md USING btree (id)
 r2_md_vc   | CREATE INDEX r2_md_vc ON public.r2_md USING btree (vc)
(2 rows)

SELECT pg_get_serial_sequence('r2_md', 'id') AS serial_seq, pg_get_serial_sequence('r2_md', 'ident') AS identity_seq;
     serial_seq      |      identity_seq      
---------------------+------------------------
 public.r2_md_id_seq | public.r2_md_ident_seq
(1 row)

SELECT sequence_name, data_type, start_value, increment FROM information_schema.sequences
 WHERE sequence_schema = 'public' AND sequence_name LIKE 'r2_md%' ORDER BY sequence_name;
 sequence_name | data_type | start_value | increment 
---------------+-----------+-------------+-----------
 r2_md_id_seq  | integer   | 1           | 1
(1 row)

DROP TABLE r2_md_child;
DROP TABLE
DROP TABLE r2_md;
DROP TABLE
DROP TYPE r2_md_kind;
DROP TYPE

# psql exit code: 0
```

TiDB ([r2_p1_meta_20261204-053852.txt](results/tidb/r2_p1_meta_20261204-053852.txt)):

```text
-- メタデータの細部（指示書 3.5）。JDBC の DatabaseMetaData は java/P1Jdbc.java、pg_dump は別に流す
\pset null '(null)'
Null display is "(null)".
DROP TABLE IF EXISTS r2_md_child;
NOTICE:  00000: table "r2_md_child" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r2_md;
NOTICE:  00000: table "r2_md" does not exist, skipping
DROP TABLE
DROP TYPE IF EXISTS r2_md_kind;
DROP TYPE
CREATE TYPE r2_md_kind AS ENUM ('a', 'b');
CREATE TYPE
CREATE TABLE r2_md (
  id SERIAL PRIMARY KEY,
  ident INT GENERATED ALWAYS AS IDENTITY,
  s SMALLINT DEFAULT 1,
  c CHAR(3),
  vc VARCHAR(20) NOT NULL DEFAULT 'x',
  n NUMERIC(10,2),
  r REAL,
  t TIMESTAMPTZ DEFAULT now(),
  k r2_md_kind,
  j JSONB,
  b BYTEA
);
CREATE TABLE
CREATE TABLE r2_md_child (id INT PRIMARY KEY, md_id INT REFERENCES r2_md (id) ON DELETE CASCADE);
CREATE TABLE
CREATE INDEX r2_md_vc ON r2_md (vc);
CREATE INDEX
-- 1. information_schema.columns
SELECT column_name, ordinal_position AS pos, data_type, udt_name, column_default, is_nullable, is_identity, identity_generation,
       character_maximum_length AS char_len, numeric_precision AS num_prec, numeric_scale AS num_scale, datetime_precision AS dt_prec
  FROM information_schema.columns WHERE table_schema = 'public' AND table_name = 'r2_md' ORDER BY ordinal_position;
 column_name | pos |        data_type         |  udt_name   |          column_default           | is_nullable | is_identity | identity_generation | char_len | num_prec | num_scale | dt_prec 
-------------+-----+--------------------------+-------------+-----------------------------------+-------------+-------------+---------------------+----------+----------+-----------+---------
 id          |   1 | integer                  | int4        | nextval('r2_md_id_seq'::regclass) | NO          | NO          | (null)              |   (null) |       32 |         0 |  (null)
 ident       |   2 | integer                  | int4        | (null)                            | NO          | YES         | ALWAYS              |   (null) |       32 |         0 |  (null)
 s           |   3 | smallint                 | int2        | 1                                 | YES         | NO          | (null)              |   (null) |       16 |         0 |  (null)
 c           |   4 | character varying        | varchar     | (null)                            | YES         | NO          | (null)              |        3 |   (null) |    (null) |  (null)
 vc          |   5 | character varying        | varchar     | 'x'::character varying            | NO          | NO          | (null)              |       20 |   (null) |    (null) |  (null)
 n           |   6 | numeric                  | numeric     | (null)                            | YES         | NO          | (null)              |   (null) |       10 |         2 |  (null)
 r           |   7 | double precision         | float8      | (null)                            | YES         | NO          | (null)              |   (null) |       53 |    (null) |  (null)
 t           |   8 | timestamp with time zone | timestamptz | now()                             | YES         | NO          | (null)              |   (null) |   (null) |    (null) |       6
 k           |   9 | USER-DEFINED             | r2_md_kind  | (null)                            | YES         | NO          | (null)              |   (null) |   (null) |    (null) |  (null)
 j           |  10 | jsonb                    | jsonb       | (null)                            | YES         | NO          | (null)              |   (null) |   (null) |    (null) |  (null)
 b           |  11 | bytea                    | bytea       | (null)                            | YES         | NO          | (null)              |   (null) |   (null) |    (null) |  (null)
(11 rows)

-- 2. 制約とキー（NOT NULL の CHECK は除く。PostgreSQL 17 は内部番号入りの名前で毎回変わり、18 は列名から付ける）
SELECT constraint_name, constraint_type FROM information_schema.table_constraints
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') AND constraint_name NOT LIKE '%not\_null'
 ORDER BY table_name, constraint_type, constraint_name;
    constraint_name     | constraint_type 
------------------------+-----------------
 r2_md_pkey             | PRIMARY KEY
 r2_md_child_md_id_fkey | FOREIGN KEY
 r2_md_child_pkey       | PRIMARY KEY
(3 rows)

SELECT count(*) AS not_null_checks FROM information_schema.table_constraints
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') AND constraint_name LIKE '%not\_null';
 not_null_checks 
-----------------
               0
(1 row)

SELECT constraint_name, table_name, column_name, ordinal_position FROM information_schema.key_column_usage
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') ORDER BY table_name, constraint_name, ordinal_position;
    constraint_name     | table_name  | column_name | ordinal_position 
------------------------+-------------+-------------+------------------
 r2_md_pkey             | r2_md       | id          |                1
 r2_md_child_md_id_fkey | r2_md_child | md_id       |                1
 r2_md_child_pkey       | r2_md_child | id          |                1
(3 rows)

SELECT constraint_name, unique_constraint_name, update_rule, delete_rule FROM information_schema.referential_constraints
 WHERE constraint_schema = 'public' AND constraint_name LIKE 'r2_md%' ORDER BY constraint_name;
    constraint_name     | unique_constraint_name | update_rule | delete_rule 
------------------------+------------------------+-------------+-------------
 r2_md_child_md_id_fkey | r2_md_pkey             | NO ACTION   | CASCADE
(1 row)

-- 3. pg_catalog
SELECT a.attname, format_type(a.atttypid, a.atttypmod) AS formatted, a.attnotnull, a.attidentity
  FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace
 WHERE n.nspname = 'public' AND c.relname = 'r2_md' AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum;
 attname |        formatted         | attnotnull | attidentity 
---------+--------------------------+------------+-------------
 id      | integer                  | t          | 
 ident   | integer                  | t          | a
 s       | smallint                 | f          | 
 c       | character varying(3)     | f          | 
 vc      | character varying(20)    | t          | 
 n       | numeric(10,2)            | f          | 
 r       | double precision         | f          | 
 t       | timestamp with time zone | f          | 
 k       | r2_md_kind               | f          | 
 j       | jsonb                    | f          | 
 b       | bytea                    | f          | 
(11 rows)

SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = 'public' AND tablename = 'r2_md' ORDER BY indexname;
 indexname  |                            indexdef                             
------------+-----------------------------------------------------------------
 r2_md_pkey | CREATE UNIQUE INDEX r2_md_pkey ON public.r2_md USING btree (id)
 r2_md_vc   | CREATE INDEX r2_md_vc ON public.r2_md USING btree (vc)
(2 rows)

SELECT pg_get_serial_sequence('r2_md', 'id') AS serial_seq, pg_get_serial_sequence('r2_md', 'ident') AS identity_seq;
     serial_seq      |      identity_seq      
---------------------+------------------------
 public.r2_md_id_seq | public.r2_md_ident_seq
(1 row)

SELECT sequence_name, data_type, start_value, increment FROM information_schema.sequences
 WHERE sequence_schema = 'public' AND sequence_name LIKE 'r2_md%' ORDER BY sequence_name;
 sequence_name | data_type | start_value | increment 
---------------+-----------+-------------+-----------
 r2_md_id_seq  | integer   |           1 |         1
(1 row)

DROP TABLE r2_md_child;
DROP TABLE
DROP TABLE r2_md;
DROP TABLE
DROP TYPE r2_md_kind;
DROP TYPE

# psql exit code: 0
```

### JDBC for 3.3 to 3.5 and 5.8 (`java/P1Jdbc.java`)

What pgJDBC sees. Each part prints what the driver returned or the error it raised. The same as PostgreSQL: `getObject`/`getString` of ENUM values, `setQueryTimeout(2)` giving `57014` with the connection still usable, the results of using a PreparedStatement 7 times, adding a column with ALTER TABLE and using it 2 more times, the rows of `getTables`, and the rows of `getColumns` other than CHAR and REAL. What differed:

- `getColumnTypeName` of an ENUM column is `text` (PostgreSQL: the type name `r2_j_prio`). Passing an ENUM argument with `setString` gives `42883` on both, but TiDB's message has `public.` before the type name and no `Position`
- The result of `v::smallint` is INTEGER (int4). `40000::smallint` gives no error, and the driver raises `22003` in `getShort()`
- A CHAR(3) column is VARCHAR and a REAL column is DOUBLE (`getObject` returns a Double, not a Float)
- In an Asia/Tokyo session, `t::text` is `2026-12-03 12:00:00` (PostgreSQL: `2026-12-03 21:00:00+09`). `getString` on the column itself and `getObject(OffsetDateTime)` are the same
- `getDatabaseMajorVersion.Minor` is `17.0`
- DatabaseMetaData's `getPrimaryKeys` gives `42883 function information_schema._pg_expandarray(pg_catalog.int2[]) does not exist`. This part stopped here, so the later calls were checked one at a time in `MetaJdbc` below

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:58:56 JST (2026-12-03T13:58:56Z) / PostgreSQL 18 2026-12-03 22:59:02 JST (2026-12-03T13:59:02Z) / TiDB 2026-12-04 05:38:52 JST (2026-12-03T20:38:52Z) |
| What was run | [java/P1Jdbc.java](java/P1Jdbc.java) |
| Reproduced on TiDB | 3 runs give the same output: `results/tidb/p1jdbc_20261204-053912.txt`, `results/tidb/p1jdbc_20261204-054246.txt`, `results/tidb/p1jdbc_20261204-054618.txt` |
| PostgreSQL 18 | The only difference from PostgreSQL 17 is that `getDatabaseMajorVersion.Minor` is `18.7` (checked with a diff; not checked by script at generation). Log: [p1jdbc_20261203-225908.txt](results/pg18/p1jdbc_20261203-225908.txt) |

PostgreSQL 17 ([p1jdbc_20261203-225902.txt](results/pg17/p1jdbc_20261203-225902.txt)):

```text
== 1. ENUM through JDBC
  p: getColumnType VARCHAR, getColumnTypeName r2_j_prio, getColumnClassName java.lang.String, getObject java.lang.String high
  p_text: getColumnType VARCHAR, getColumnTypeName text, getColumnClassName java.lang.String, getObject java.lang.String high
  getString: high
  WHERE p = ? with setString("high"): error 42883 ERROR: operator does not exist: r2_j_prio = character varying /   Hint: No operator matches the given name and argument types. You might need to add explicit type casts. /   Position: 35
  WHERE p = ?::r2_j_prio with setString("high"): 1
== 2. ResultSetMetaData of expressions
  v: getColumnType SMALLINT, getColumnTypeName int2, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32767
  cast_v: getColumnType SMALLINT, getColumnTypeName int2, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32767
  plus_1: getColumnType INTEGER, getColumnTypeName int4, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32768
  c: getColumnType CHAR, getColumnTypeName bpchar, getColumnClassName java.lang.String, getObject java.lang.String a  
  r: getColumnType REAL, getColumnTypeName float4, getColumnClassName java.lang.Float, getObject java.lang.Float 0.1
  n: getColumnType NUMERIC, getColumnTypeName numeric, getColumnClassName java.math.BigDecimal, getObject java.math.BigDecimal 1.25
  sum_v: getColumnType BIGINT, getColumnTypeName int8, getColumnClassName java.lang.Long, getObject java.lang.Long 32767
  avg_v: getColumnType NUMERIC, getColumnTypeName numeric, getColumnClassName java.math.BigDecimal, getObject java.math.BigDecimal 32767.000000000000
  count_all: getColumnType BIGINT, getColumnTypeName int8, getColumnClassName java.lang.Long, getObject java.lang.Long 1
  max_v: getColumnType SMALLINT, getColumnTypeName int2, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32767
== 3. getShort() outside the SMALLINT range
  SELECT v FROM r2_j -> type int2, getString 32767, getShort 32767
  SELECT v + 1 AS v_plus_1 FROM r2_j -> type int4, getString 32768, getShort error 22003 Bad value for type short : 32768
  SELECT 40000::smallint AS cast_40000 -> error 22003 ERROR: smallint out of range
== 4. setQueryTimeout(2) on SELECT pg_sleep(30)
  error 57014 ERROR: canceling statement due to user request
  elapsed, rounded to whole seconds: 2
  the connection still works: SELECT 1 -> 1
== 5. PreparedStatement 7 times, ALTER TABLE, then 2 more times
  execution 1: 2 columns, id=1 a=one
  execution 2: 2 columns, id=1 a=one
  execution 3: 2 columns, id=1 a=one
  execution 4: 2 columns, id=1 a=one
  execution 5: 2 columns, id=1 a=one
  execution 6: 2 columns, id=1 a=one
  execution 7: 2 columns, id=1 a=one
  ALTER TABLE r2_jps ADD COLUMN b TEXT DEFAULT 'bee'
  execution 8: 3 columns, id=1 a=one b=bee
  execution 9: 3 columns, id=1 a=one b=bee
== 6. timestamptz with SET TIME ZONE 'Asia/Tokyo' (the JVM runs in UTC)
  getString: 2026-12-03 21:00:00+09
  t::text: 2026-12-03 21:00:00+09
  getObject(OffsetDateTime): 2026-12-03T12:00Z
  getTimestamp().toInstant(): 2026-12-03T12:00:00Z
  setObject(OffsetDateTime 2026-12-03T21:00+09:00) read back as text: 2026-12-03 21:00:00+09
== 7. DatabaseMetaData
  getDatabaseProductName: PostgreSQL
  getDatabaseMajorVersion.Minor: 17.12
  getTables: r2_j TABLE
  getTables: r2_j_child TABLE
  getTables: r2_jps TABLE
  getColumns: id DATA_TYPE INTEGER TYPE_NAME serial COLUMN_SIZE 10 DECIMAL_DIGITS 0 NULLABLE 0 COLUMN_DEF nextval('r2_j_id_seq'::regclass) IS_AUTOINCREMENT YES
  getColumns: v DATA_TYPE SMALLINT TYPE_NAME int2 COLUMN_SIZE 5 DECIMAL_DIGITS 0 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: p DATA_TYPE VARCHAR TYPE_NAME r2_j_prio COLUMN_SIZE 2147483647 DECIMAL_DIGITS 0 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: c DATA_TYPE CHAR TYPE_NAME bpchar COLUMN_SIZE 3 DECIMAL_DIGITS 0 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: r DATA_TYPE REAL TYPE_NAME float4 COLUMN_SIZE 8 DECIMAL_DIGITS 8 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: n DATA_TYPE NUMERIC TYPE_NAME numeric COLUMN_SIZE 10 DECIMAL_DIGITS 2 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: t DATA_TYPE TIMESTAMP TYPE_NAME timestamptz COLUMN_SIZE 35 DECIMAL_DIGITS 6 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: vc DATA_TYPE VARCHAR TYPE_NAME varchar COLUMN_SIZE 20 DECIMAL_DIGITS 0 NULLABLE 0 COLUMN_DEF 'x'::character varying IS_AUTOINCREMENT NO
  getPrimaryKeys: id KEY_SEQ 1 PK_NAME r2_j_pkey
  getImportedKeys: j_id -> r2_j.id FK_NAME r2_j_child_j_id_fkey PK_NAME r2_j_pkey UPDATE_RULE 3 DELETE_RULE 0 DEFERRABILITY 7
  getIndexInfo: r2_j_pkey NON_UNIQUE false COLUMN_NAME id ORDINAL_POSITION 1 TYPE 3
  getIndexInfo: r2_j_vc NON_UNIQUE true COLUMN_NAME vc ORDINAL_POSITION 1 TYPE 3
  getTypeInfo: some rows; of the 16 checked names, found {bool=BIT, bpchar=CHAR, bytea=BINARY, date=DATE, float4=REAL, float8=DOUBLE, int2=SMALLINT, int4=INTEGER, int8=BIGINT, jsonb=OTHER, numeric=NUMERIC, r2_j_prio=VARCHAR, text=VARCHAR, timestamptz=TIMESTAMP, uuid=OTHER, varchar=VARCHAR}

# exit code: 0
```

TiDB ([p1jdbc_20261204-053912.txt](results/tidb/p1jdbc_20261204-053912.txt)):

```text
== 1. ENUM through JDBC
  p: getColumnType VARCHAR, getColumnTypeName text, getColumnClassName java.lang.String, getObject java.lang.String high
  p_text: getColumnType VARCHAR, getColumnTypeName text, getColumnClassName java.lang.String, getObject java.lang.String high
  getString: high
  WHERE p = ? with setString("high"): error 42883 ERROR: operator does not exist: public.r2_j_prio = character varying /   Hint: No operator matches the given name and argument types. You might need to add explicit type casts.
  WHERE p = ?::r2_j_prio with setString("high"): 1
== 2. ResultSetMetaData of expressions
  v: getColumnType SMALLINT, getColumnTypeName int2, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32767
  cast_v: getColumnType INTEGER, getColumnTypeName int4, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32767
  plus_1: getColumnType INTEGER, getColumnTypeName int4, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32768
  c: getColumnType VARCHAR, getColumnTypeName varchar, getColumnClassName java.lang.String, getObject java.lang.String a
  r: getColumnType DOUBLE, getColumnTypeName float8, getColumnClassName java.lang.Double, getObject java.lang.Double 0.1
  n: getColumnType NUMERIC, getColumnTypeName numeric, getColumnClassName java.math.BigDecimal, getObject java.math.BigDecimal 1.25
  sum_v: getColumnType BIGINT, getColumnTypeName int8, getColumnClassName java.lang.Long, getObject java.lang.Long 32767
  avg_v: getColumnType NUMERIC, getColumnTypeName numeric, getColumnClassName java.math.BigDecimal, getObject java.math.BigDecimal 32767.000000000000
  count_all: getColumnType BIGINT, getColumnTypeName int8, getColumnClassName java.lang.Long, getObject java.lang.Long 1
  max_v: getColumnType SMALLINT, getColumnTypeName int2, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32767
== 3. getShort() outside the SMALLINT range
  SELECT v FROM r2_j -> type int2, getString 32767, getShort 32767
  SELECT v + 1 AS v_plus_1 FROM r2_j -> type int4, getString 32768, getShort error 22003 Bad value for type short : 32768
  SELECT 40000::smallint AS cast_40000 -> type int4, getString 40000, getShort error 22003 Bad value for type short : 40000
== 4. setQueryTimeout(2) on SELECT pg_sleep(30)
  error 57014 ERROR: canceling statement due to user request
  elapsed, rounded to whole seconds: 2
  the connection still works: SELECT 1 -> 1
== 5. PreparedStatement 7 times, ALTER TABLE, then 2 more times
  execution 1: 2 columns, id=1 a=one
  execution 2: 2 columns, id=1 a=one
  execution 3: 2 columns, id=1 a=one
  execution 4: 2 columns, id=1 a=one
  execution 5: 2 columns, id=1 a=one
  execution 6: 2 columns, id=1 a=one
  execution 7: 2 columns, id=1 a=one
  ALTER TABLE r2_jps ADD COLUMN b TEXT DEFAULT 'bee'
  execution 8: 3 columns, id=1 a=one b=bee
  execution 9: 3 columns, id=1 a=one b=bee
== 6. timestamptz with SET TIME ZONE 'Asia/Tokyo' (the JVM runs in UTC)
  getString: 2026-12-03 21:00:00+09
  t::text: 2026-12-03 12:00:00
  getObject(OffsetDateTime): 2026-12-03T12:00Z
  getTimestamp().toInstant(): 2026-12-03T12:00:00Z
  setObject(OffsetDateTime 2026-12-03T21:00+09:00) read back as text: 2026-12-03 12:00:00
== 7. DatabaseMetaData
  getDatabaseProductName: PostgreSQL
  getDatabaseMajorVersion.Minor: 17.0
  getTables: r2_j TABLE
  getTables: r2_j_child TABLE
  getTables: r2_jps TABLE
  getColumns: id DATA_TYPE INTEGER TYPE_NAME serial COLUMN_SIZE 10 DECIMAL_DIGITS 0 NULLABLE 0 COLUMN_DEF nextval('r2_j_id_seq'::regclass) IS_AUTOINCREMENT YES
  getColumns: v DATA_TYPE SMALLINT TYPE_NAME int2 COLUMN_SIZE 5 DECIMAL_DIGITS 0 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: p DATA_TYPE VARCHAR TYPE_NAME r2_j_prio COLUMN_SIZE 2147483647 DECIMAL_DIGITS 0 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: c DATA_TYPE VARCHAR TYPE_NAME varchar COLUMN_SIZE 3 DECIMAL_DIGITS 0 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: r DATA_TYPE DOUBLE TYPE_NAME float8 COLUMN_SIZE 17 DECIMAL_DIGITS 17 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: n DATA_TYPE NUMERIC TYPE_NAME numeric COLUMN_SIZE 10 DECIMAL_DIGITS 2 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: t DATA_TYPE TIMESTAMP TYPE_NAME timestamptz COLUMN_SIZE 35 DECIMAL_DIGITS 6 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: vc DATA_TYPE VARCHAR TYPE_NAME varchar COLUMN_SIZE 20 DECIMAL_DIGITS 0 NULLABLE 0 COLUMN_DEF 'x'::character varying IS_AUTOINCREMENT NO
  error 42883 ERROR: function information_schema._pg_expandarray(pg_catalog.int2[]) does not exist /   Hint: No function matches the given name and argument types. You might need to add explicit type casts.

# exit code: 0
```

### 3.5 JDBC DatabaseMetaData one call at a time (`java/MetaJdbc.java`)

Item 7 of `P1Jdbc` stopped at the `getPrimaryKeys` error, so the JDBC DatabaseMetaData calls were run one at a time. On TiDB, `getPrimaryKeys`, `getIndexInfo` and `getBestRowIdentifier` give `42883` (there is no `information_schema._pg_expandarray`). The row count of `getSchemas`, `getTables`, `getColumns`, `getImportedKeys`, `getExportedKeys`, `getCrossReference`, `getVersionColumns`, `getTablePrivileges`, `getColumnPrivileges`, `getProcedures` and `getTypeInfo` are the same as on PostgreSQL. Looking up `pg_catalog.lower` with `getFunctions` gives 3 rows on PostgreSQL and 1 row on TiDB. We have not checked which tools use these 3 calls. The Spring app's `ddl-auto=validate` passed on TiDB too (section ② above).

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-04 05:53:58 JST (2026-12-03T20:53:58Z) / PostgreSQL 18 2026-12-04 05:54:02 JST (2026-12-03T20:54:02Z) / TiDB 2026-12-04 05:54:06 JST (2026-12-03T20:54:06Z) |
| What was run | [java/MetaJdbc.java](java/MetaJdbc.java) |
| Reproduced on TiDB | 3 runs give the same output: `results/tidb/r2_meta_jdbc_20261204-055422.txt`, `results/tidb/r2_meta_jdbc_20261204-055439.txt`, `results/tidb/r2_meta_jdbc_20261204-055454.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_meta_jdbc_20261204-055406.txt](results/pg18/r2_meta_jdbc_20261204-055406.txt) |

PostgreSQL 17 ([r2_meta_jdbc_20261204-055402.txt](results/pg17/r2_meta_jdbc_20261204-055402.txt)):

```text
== schemas and tables
  getSchemas: 3 rows, 2 columns
  getTables: TABLE_NAME=r2_m TABLE_TYPE=TABLE
  getTables: TABLE_NAME=r2_m_child TABLE_TYPE=TABLE
  getTables: 2 rows for our tables, 10 columns
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=id TYPE_NAME=int4 NULLABLE=0
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=code TYPE_NAME=text NULLABLE=0
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=ver TYPE_NAME=int4 NULLABLE=1
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=note TYPE_NAME=text NULLABLE=1
  getColumns: 4 rows for our tables, 24 columns
== keys and indexes
  getPrimaryKeys(r2_m): TABLE_NAME=r2_m COLUMN_NAME=id KEY_SEQ=1 PK_NAME=r2_m_pkey
  getPrimaryKeys(r2_m): 1 rows for our tables, 6 columns
  getPrimaryKeys(r2_m_child): TABLE_NAME=r2_m_child COLUMN_NAME=id KEY_SEQ=1 PK_NAME=r2_m_child_pkey
  getPrimaryKeys(r2_m_child): TABLE_NAME=r2_m_child COLUMN_NAME=seq KEY_SEQ=2 PK_NAME=r2_m_child_pkey
  getPrimaryKeys(r2_m_child): 2 rows for our tables, 6 columns
  getImportedKeys(r2_m_child): FKTABLE_NAME=r2_m_child FKCOLUMN_NAME=m_id PKTABLE_NAME=r2_m PKCOLUMN_NAME=id FK_NAME=r2_m_child_m_id_fkey PK_NAME=r2_m_pkey UPDATE_RULE=3 DELETE_RULE=0 DEFERRABILITY=7
  getImportedKeys(r2_m_child): 1 rows for our tables, 14 columns
  getExportedKeys(r2_m): FKTABLE_NAME=r2_m_child FKCOLUMN_NAME=m_id PKTABLE_NAME=r2_m PKCOLUMN_NAME=id FK_NAME=r2_m_child_m_id_fkey PK_NAME=r2_m_pkey UPDATE_RULE=3 DELETE_RULE=0 DEFERRABILITY=7
  getExportedKeys(r2_m): 1 rows for our tables, 14 columns
  getCrossReference(r2_m, r2_m_child): FKTABLE_NAME=r2_m_child FKCOLUMN_NAME=m_id PKTABLE_NAME=r2_m PKCOLUMN_NAME=id FK_NAME=r2_m_child_m_id_fkey PK_NAME=r2_m_pkey UPDATE_RULE=3 DELETE_RULE=0 DEFERRABILITY=7
  getCrossReference(r2_m, r2_m_child): 1 rows for our tables, 14 columns
  getIndexInfo(r2_m, unique=false): TABLE_NAME=r2_m INDEX_NAME=r2_m_code NON_UNIQUE=f COLUMN_NAME=code ORDINAL_POSITION=1 TYPE=3
  getIndexInfo(r2_m, unique=false): TABLE_NAME=r2_m INDEX_NAME=r2_m_pkey NON_UNIQUE=f COLUMN_NAME=id ORDINAL_POSITION=1 TYPE=3
  getIndexInfo(r2_m, unique=false): TABLE_NAME=r2_m INDEX_NAME=r2_m_note NON_UNIQUE=t COLUMN_NAME=note ORDINAL_POSITION=1 TYPE=3
  getIndexInfo(r2_m, unique=false): 3 rows for our tables, 14 columns
  getIndexInfo(r2_m, unique=true): TABLE_NAME=r2_m INDEX_NAME=r2_m_code NON_UNIQUE=f COLUMN_NAME=code ORDINAL_POSITION=1 TYPE=3
  getIndexInfo(r2_m, unique=true): TABLE_NAME=r2_m INDEX_NAME=r2_m_pkey NON_UNIQUE=f COLUMN_NAME=id ORDINAL_POSITION=1 TYPE=3
  getIndexInfo(r2_m, unique=true): 2 rows for our tables, 14 columns
  getBestRowIdentifier(r2_m): COLUMN_NAME=id TYPE_NAME=int4
  getBestRowIdentifier(r2_m): 1 rows, 8 columns
  getVersionColumns(r2_m): COLUMN_NAME=ctid
  getVersionColumns(r2_m): 1 rows, 8 columns
== privileges, functions, types
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=DELETE
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=INSERT
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=REFERENCES
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=SELECT
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=TRIGGER
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=TRUNCATE
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=UPDATE
  getTablePrivileges(r2_m): 7 rows for our tables, 7 columns
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=DELETE
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=INSERT
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=REFERENCES
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=SELECT
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=TRIGGER
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=TRUNCATE
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=UPDATE
  getColumnPrivileges(r2_m.code): 7 rows for our tables, 8 columns
  getFunctions(lower): FUNCTION_NAME=lower
  getFunctions(lower): FUNCTION_NAME=lower
  getFunctions(lower): FUNCTION_NAME=lower
  getFunctions(lower): 3 rows, 6 columns
  getProcedures(lower): 0 rows, 9 columns
  getTypeInfo: some rows; of the 7 checked names, found {bool=BIT, int2=SMALLINT, int4=INTEGER, int8=BIGINT, numeric=NUMERIC, text=VARCHAR, timestamptz=TIMESTAMP}

# exit code: 0
```

TiDB ([r2_meta_jdbc_20261204-055422.txt](results/tidb/r2_meta_jdbc_20261204-055422.txt)):

```text
== schemas and tables
  getSchemas: 3 rows, 2 columns
  getTables: TABLE_NAME=r2_m TABLE_TYPE=TABLE
  getTables: TABLE_NAME=r2_m_child TABLE_TYPE=TABLE
  getTables: 2 rows for our tables, 10 columns
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=id TYPE_NAME=int4 NULLABLE=0
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=code TYPE_NAME=text NULLABLE=0
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=ver TYPE_NAME=int4 NULLABLE=1
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=note TYPE_NAME=text NULLABLE=1
  getColumns: 4 rows for our tables, 24 columns
== keys and indexes
  getPrimaryKeys(r2_m): error 42883 ERROR: function information_schema._pg_expandarray(pg_catalog.int2[]) does not exist
  getPrimaryKeys(r2_m_child): error 42883 ERROR: function information_schema._pg_expandarray(pg_catalog.int2[]) does not exist
  getImportedKeys(r2_m_child): FKTABLE_NAME=r2_m_child FKCOLUMN_NAME=m_id PKTABLE_NAME=r2_m PKCOLUMN_NAME=id FK_NAME=r2_m_child_m_id_fkey PK_NAME=r2_m_pkey UPDATE_RULE=3 DELETE_RULE=0 DEFERRABILITY=7
  getImportedKeys(r2_m_child): 1 rows for our tables, 14 columns
  getExportedKeys(r2_m): FKTABLE_NAME=r2_m_child FKCOLUMN_NAME=m_id PKTABLE_NAME=r2_m PKCOLUMN_NAME=id FK_NAME=r2_m_child_m_id_fkey PK_NAME=r2_m_pkey UPDATE_RULE=3 DELETE_RULE=0 DEFERRABILITY=7
  getExportedKeys(r2_m): 1 rows for our tables, 14 columns
  getCrossReference(r2_m, r2_m_child): FKTABLE_NAME=r2_m_child FKCOLUMN_NAME=m_id PKTABLE_NAME=r2_m PKCOLUMN_NAME=id FK_NAME=r2_m_child_m_id_fkey PK_NAME=r2_m_pkey UPDATE_RULE=3 DELETE_RULE=0 DEFERRABILITY=7
  getCrossReference(r2_m, r2_m_child): 1 rows for our tables, 14 columns
  getIndexInfo(r2_m, unique=false): error 42883 ERROR: function information_schema._pg_expandarray(int2vector) does not exist
  getIndexInfo(r2_m, unique=true): error 42883 ERROR: function information_schema._pg_expandarray(int2vector) does not exist
  getBestRowIdentifier(r2_m): error 42883 ERROR: function information_schema._pg_expandarray(int2vector) does not exist
  getVersionColumns(r2_m): COLUMN_NAME=ctid
  getVersionColumns(r2_m): 1 rows, 8 columns
== privileges, functions, types
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=DELETE
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=INSERT
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=REFERENCES
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=SELECT
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=TRIGGER
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=TRUNCATE
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=UPDATE
  getTablePrivileges(r2_m): 7 rows for our tables, 7 columns
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=DELETE
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=INSERT
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=REFERENCES
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=SELECT
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=TRIGGER
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=TRUNCATE
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=UPDATE
  getColumnPrivileges(r2_m.code): 7 rows for our tables, 8 columns
  getFunctions(lower): FUNCTION_NAME=lower
  getFunctions(lower): 1 rows, 6 columns
  getProcedures(lower): 0 rows, 9 columns
  getTypeInfo: some rows; of the 7 checked names, found {bool=BIT, int2=SMALLINT, int4=INTEGER, int8=BIGINT, numeric=NUMERIC, text=VARCHAR, timestamptz=TIMESTAMP}

# exit code: 0
```

### 3.5 pg_dump and restoring into PostgreSQL (`harness/run_dump.py`)

With pg_dump 17.12, only `public.r2_dump*` was dumped, schema and data separately, and restored with psql into an empty PostgreSQL 17 database. The dump taken from TiDB restored without errors (2 tables, a sequence, a VIEW, indexes, constraints, data). The differences in the dump contents: there is no `SET default_table_access_method = heap;`, the parentheses in CHECK and VIEW expressions differ (`CHECK ((qty >= 0))` becomes `CHECK (qty >= 0)`, `WHERE (qty > 0)` becomes `WHERE qty > 0`), and `Dumped from database version` is `17.0`.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:59:50 JST (2026-12-03T13:59:50Z) / PostgreSQL 18 2026-12-03 23:02:00 JST (2026-12-03T14:02:00Z) / TiDB 2026-12-04 05:39:13 JST (2026-12-03T20:39:13Z) |
| What was run | [harness/run_dump.py](harness/run_dump.py) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines and the `\restrict` key that pg_dump changes on every run): `results/tidb/r2_p1_dump_20261204-053956.txt`, `results/tidb/r2_p1_dump_20261204-054329.txt`, `results/tidb/r2_p1_dump_20261204-054702.txt` |
| PostgreSQL 18 | pg_dump 17.12 refuses PostgreSQL 18 with `server version mismatch`, so no dump could be taken. Log: [r2_p1_dump_20261203-230204.txt](results/pg18/r2_p1_dump_20261203-230204.txt) |

PostgreSQL 17 ([r2_p1_dump_20261203-225955.txt](results/pg17/r2_p1_dump_20261203-225955.txt)):

```text
## 1. setup on the target (sql/r2_p1_dump_setup.sql)
-- pg_dump で取り出すテーブル（harness/run_dump.py が使う）。型は組み込みのものだけにする
-- （-t で絞ると ENUM などの型は出力に入らず、戻す側で失敗するため）
DROP VIEW IF EXISTS r2_dump_view;
NOTICE:  00000: view "r2_dump_view" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP VIEW
DROP TABLE IF EXISTS r2_dump_child;
NOTICE:  00000: table "r2_dump_child" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r2_dump;
NOTICE:  00000: table "r2_dump" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_dump (
  id SERIAL PRIMARY KEY,
  name VARCHAR(50) NOT NULL UNIQUE,
  qty SMALLINT NOT NULL DEFAULT 0 CHECK (qty >= 0),
  price NUMERIC(10,2),
  created_at TIMESTAMPTZ NOT NULL DEFAULT '2026-12-03 12:00:00+00'
);
CREATE TABLE
CREATE INDEX r2_dump_price ON r2_dump (price);
CREATE INDEX
CREATE TABLE r2_dump_child (id INT PRIMARY KEY, dump_id INT REFERENCES r2_dump (id));
CREATE TABLE
CREATE VIEW r2_dump_view AS SELECT id, name FROM r2_dump WHERE qty > 0;
CREATE VIEW
INSERT INTO r2_dump (name, qty, price) VALUES ('apple', 3, 120.00), ('banana', 0, 98.50), ('it''s "quoted"', 1, NULL);
INSERT 0 3
INSERT INTO r2_dump_child VALUES (1, 1), (2, 3);
INSERT 0 2
SELECT count(*) AS rows_in_r2_dump FROM r2_dump;
 rows_in_r2_dump 
-----------------
               3
(1 row)


# psql exit code: 0

## 2a. pg_dump --schema-only --no-owner --no-privileges -t 'public.r2_dump*' (exit code 0)
--
-- PostgreSQL database dump
--

\restrict Ho2rhpjY1aGIcxQKSyMYQPZbnSIIOWZpM7Xe0GKrYOsdkGRjqZZ6a1fun6BgxNs

-- Dumped from database version 17.12 (Debian 17.12-1.pgdg13+1)
-- Dumped by pg_dump version 17.12 (Debian 17.12-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: r2_dump; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.r2_dump (
    id integer NOT NULL,
    name character varying(50) NOT NULL,
    qty smallint DEFAULT 0 NOT NULL,
    price numeric(10,2),
    created_at timestamp with time zone DEFAULT '2026-12-03 12:00:00+00'::timestamp with time zone NOT NULL,
    CONSTRAINT r2_dump_qty_check CHECK ((qty >= 0))
);


--
-- Name: r2_dump_child; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.r2_dump_child (
    id integer NOT NULL,
    dump_id integer
);


--
-- Name: r2_dump_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.r2_dump_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: r2_dump_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.r2_dump_id_seq OWNED BY public.r2_dump.id;


--
-- Name: r2_dump_view; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.r2_dump_view AS
 SELECT id,
    name
   FROM public.r2_dump
  WHERE (qty > 0);


--
-- Name: r2_dump id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump ALTER COLUMN id SET DEFAULT nextval('public.r2_dump_id_seq'::regclass);


--
-- Name: r2_dump_child r2_dump_child_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump_child
    ADD CONSTRAINT r2_dump_child_pkey PRIMARY KEY (id);


--
-- Name: r2_dump r2_dump_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump
    ADD CONSTRAINT r2_dump_name_key UNIQUE (name);


--
-- Name: r2_dump r2_dump_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump
    ADD CONSTRAINT r2_dump_pkey PRIMARY KEY (id);


--
-- Name: r2_dump_price; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX r2_dump_price ON public.r2_dump USING btree (price);


--
-- Name: r2_dump_child r2_dump_child_dump_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump_child
    ADD CONSTRAINT r2_dump_child_dump_id_fkey FOREIGN KEY (dump_id) REFERENCES public.r2_dump(id);


--
-- PostgreSQL database dump complete
--

\unrestrict Ho2rhpjY1aGIcxQKSyMYQPZbnSIIOWZpM7Xe0GKrYOsdkGRjqZZ6a1fun6BgxNs


## 2b. pg_dump --data-only --no-owner --no-privileges -t 'public.r2_dump*' (exit code 0)
--
-- PostgreSQL database dump
--

\restrict N3aKbYYIHb1WKg1jQ3Eec6Oj1sbplMEeYWVJGCbOXyVHkMH74F7zodqDstXNRFY

-- Dumped from database version 17.12 (Debian 17.12-1.pgdg13+1)
-- Dumped by pg_dump version 17.12 (Debian 17.12-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Data for Name: r2_dump; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.r2_dump (id, name, qty, price, created_at) FROM stdin;
1	apple	3	120.00	2026-12-03 12:00:00+00
2	banana	0	98.50	2026-12-03 12:00:00+00
3	it's "quoted"	1	\N	2026-12-03 12:00:00+00
\.


--
-- Data for Name: r2_dump_child; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.r2_dump_child (id, dump_id) FROM stdin;
1	1
2	3
\.


--
-- Name: r2_dump_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.r2_dump_id_seq', 3, true);


--
-- PostgreSQL database dump complete
--

\unrestrict N3aKbYYIHb1WKg1jQ3Eec6Oj1sbplMEeYWVJGCbOXyVHkMH74F7zodqDstXNRFY


## 3a. recreate database r2_restore on pg17
DROP DATABASE
NOTICE:  database "r2_restore" does not exist, skipping
CREATE DATABASE
# exit code: 0

## 3b. restore the schema dump
SET
SET
SET
SET
SET
SET
 set_config 
------------
 
(1 row)

SET
SET
SET
SET
SET
SET
CREATE TABLE
CREATE TABLE
CREATE SEQUENCE
ALTER SEQUENCE
CREATE VIEW
ALTER TABLE
ALTER TABLE
ALTER TABLE
ALTER TABLE
CREATE INDEX
ALTER TABLE
# psql exit code: 0

## 3c. restore the data dump
SET
SET
SET
SET
SET
SET
 set_config 
------------
 
(1 row)

SET
SET
SET
SET
COPY 3
COPY 2
 setval 
--------
      3
(1 row)

# psql exit code: 0

## 3d. what arrived in r2_restore
             List of relations
 Schema |     Name      | Type  |  Owner   
--------+---------------+-------+----------
 public | r2_dump       | table | postgres
 public | r2_dump_child | table | postgres
(2 rows)

            List of relations
 Schema |     Name     | Type |  Owner   
--------+--------------+------+----------
 public | r2_dump_view | view | postgres
(1 row)

 id |     name      | qty | price  |       created_at       
----+---------------+-----+--------+------------------------
  1 | apple         |   3 | 120.00 | 2026-12-03 12:00:00+00
  2 | banana        |   0 |  98.50 | 2026-12-03 12:00:00+00
  3 | it's "quoted" |   1 |        | 2026-12-03 12:00:00+00
(3 rows)

 id | dump_id 
----+---------
  1 |       1
  2 |       3
(2 rows)

          conname           | contype 
----------------------------+---------
 r2_dump_child_dump_id_fkey | f
 r2_dump_child_pkey         | p
 r2_dump_name_key           | u
 r2_dump_pkey               | p
 r2_dump_qty_check          | c
(5 rows)

     indexname      
--------------------
 r2_dump_child_pkey
 r2_dump_name_key
 r2_dump_pkey
 r2_dump_price
(4 rows)

 last_value | is_called 
------------+-----------
          3 | t
(1 row)

 id 
----
  4
(1 row)

INSERT 0 1
# psql exit code: 0

## 4. cleanup on the target
DROP VIEW IF EXISTS r2_dump_view;
DROP VIEW
DROP TABLE IF EXISTS r2_dump_child;
DROP TABLE
DROP TABLE IF EXISTS r2_dump;
DROP TABLE

# psql exit code: 0
```

TiDB ([r2_p1_dump_20261204-053956.txt](results/tidb/r2_p1_dump_20261204-053956.txt)):

```text
## 1. setup on the target (sql/r2_p1_dump_setup.sql)
-- pg_dump で取り出すテーブル（harness/run_dump.py が使う）。型は組み込みのものだけにする
-- （-t で絞ると ENUM などの型は出力に入らず、戻す側で失敗するため）
DROP VIEW IF EXISTS r2_dump_view;
DROP VIEW
DROP TABLE IF EXISTS r2_dump_child;
NOTICE:  00000: table "r2_dump_child" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r2_dump;
NOTICE:  00000: table "r2_dump" does not exist, skipping
DROP TABLE
CREATE TABLE r2_dump (
  id SERIAL PRIMARY KEY,
  name VARCHAR(50) NOT NULL UNIQUE,
  qty SMALLINT NOT NULL DEFAULT 0 CHECK (qty >= 0),
  price NUMERIC(10,2),
  created_at TIMESTAMPTZ NOT NULL DEFAULT '2026-12-03 12:00:00+00'
);
CREATE TABLE
CREATE INDEX r2_dump_price ON r2_dump (price);
CREATE INDEX
CREATE TABLE r2_dump_child (id INT PRIMARY KEY, dump_id INT REFERENCES r2_dump (id));
CREATE TABLE
CREATE VIEW r2_dump_view AS SELECT id, name FROM r2_dump WHERE qty > 0;
CREATE VIEW
INSERT INTO r2_dump (name, qty, price) VALUES ('apple', 3, 120.00), ('banana', 0, 98.50), ('it''s "quoted"', 1, NULL);
INSERT 0 3
INSERT INTO r2_dump_child VALUES (1, 1), (2, 3);
INSERT 0 2
SELECT count(*) AS rows_in_r2_dump FROM r2_dump;
 rows_in_r2_dump 
-----------------
               3
(1 row)


# psql exit code: 0

## 2a. pg_dump --schema-only --no-owner --no-privileges -t 'public.r2_dump*' (exit code 0)
--
-- PostgreSQL database dump
--

\restrict R0JSp1YXVAAQtgZDVRoaqVt6jTCmMMJrvP8RxYsQJl2fubGbvIE0uRCGqfaa9u3

-- Dumped from database version 17.0
-- Dumped by pg_dump version 17.12 (Debian 17.12-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

--
-- Name: r2_dump; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.r2_dump (
    id integer NOT NULL,
    name character varying(50) NOT NULL,
    qty smallint DEFAULT 0 NOT NULL,
    price numeric(10,2),
    created_at timestamp with time zone DEFAULT '2026-12-03 12:00:00+00'::timestamp with time zone NOT NULL,
    CONSTRAINT r2_dump_qty_check CHECK (qty >= 0)
);


--
-- Name: r2_dump_child; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.r2_dump_child (
    id integer NOT NULL,
    dump_id integer
);


--
-- Name: r2_dump_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.r2_dump_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: r2_dump_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.r2_dump_id_seq OWNED BY public.r2_dump.id;


--
-- Name: r2_dump_view; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.r2_dump_view AS
 SELECT id,
    name
   FROM public.r2_dump
  WHERE qty > 0;


--
-- Name: r2_dump id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump ALTER COLUMN id SET DEFAULT nextval('public.r2_dump_id_seq'::regclass);


--
-- Name: r2_dump_child r2_dump_child_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump_child
    ADD CONSTRAINT r2_dump_child_pkey PRIMARY KEY (id);


--
-- Name: r2_dump r2_dump_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump
    ADD CONSTRAINT r2_dump_name_key UNIQUE (name);


--
-- Name: r2_dump r2_dump_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump
    ADD CONSTRAINT r2_dump_pkey PRIMARY KEY (id);


--
-- Name: r2_dump_price; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX r2_dump_price ON public.r2_dump USING btree (price);


--
-- Name: r2_dump_child r2_dump_child_dump_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump_child
    ADD CONSTRAINT r2_dump_child_dump_id_fkey FOREIGN KEY (dump_id) REFERENCES public.r2_dump(id);


--
-- PostgreSQL database dump complete
--

\unrestrict R0JSp1YXVAAQtgZDVRoaqVt6jTCmMMJrvP8RxYsQJl2fubGbvIE0uRCGqfaa9u3


## 2b. pg_dump --data-only --no-owner --no-privileges -t 'public.r2_dump*' (exit code 0)
--
-- PostgreSQL database dump
--

\restrict IkomN8jhByCThoifARjXU93PKKsYTEhKhBXUGBcjwohSbk1HEsFt5xEIOCpqjPQ

-- Dumped from database version 17.0
-- Dumped by pg_dump version 17.12 (Debian 17.12-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Data for Name: r2_dump; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.r2_dump (id, name, qty, price, created_at) FROM stdin;
1	apple	3	120.00	2026-12-03 12:00:00+00
2	banana	0	98.50	2026-12-03 12:00:00+00
3	it's "quoted"	1	\N	2026-12-03 12:00:00+00
\.


--
-- Data for Name: r2_dump_child; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.r2_dump_child (id, dump_id) FROM stdin;
1	1
2	3
\.


--
-- Name: r2_dump_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.r2_dump_id_seq', 3, true);


--
-- PostgreSQL database dump complete
--

\unrestrict IkomN8jhByCThoifARjXU93PKKsYTEhKhBXUGBcjwohSbk1HEsFt5xEIOCpqjPQ


## 3a. recreate database r2_restore on pg17
DROP DATABASE
CREATE DATABASE
# exit code: 0

## 3b. restore the schema dump
SET
SET
SET
SET
SET
SET
 set_config 
------------
 
(1 row)

SET
SET
SET
SET
SET
CREATE TABLE
CREATE TABLE
CREATE SEQUENCE
ALTER SEQUENCE
CREATE VIEW
ALTER TABLE
ALTER TABLE
ALTER TABLE
ALTER TABLE
CREATE INDEX
ALTER TABLE
# psql exit code: 0

## 3c. restore the data dump
SET
SET
SET
SET
SET
SET
 set_config 
------------
 
(1 row)

SET
SET
SET
SET
COPY 3
COPY 2
 setval 
--------
      3
(1 row)

# psql exit code: 0

## 3d. what arrived in r2_restore
             List of relations
 Schema |     Name      | Type  |  Owner   
--------+---------------+-------+----------
 public | r2_dump       | table | postgres
 public | r2_dump_child | table | postgres
(2 rows)

            List of relations
 Schema |     Name     | Type |  Owner   
--------+--------------+------+----------
 public | r2_dump_view | view | postgres
(1 row)

 id |     name      | qty | price  |       created_at       
----+---------------+-----+--------+------------------------
  1 | apple         |   3 | 120.00 | 2026-12-03 12:00:00+00
  2 | banana        |   0 |  98.50 | 2026-12-03 12:00:00+00
  3 | it's "quoted" |   1 |        | 2026-12-03 12:00:00+00
(3 rows)

 id | dump_id 
----+---------
  1 |       1
  2 |       3
(2 rows)

          conname           | contype 
----------------------------+---------
 r2_dump_child_dump_id_fkey | f
 r2_dump_child_pkey         | p
 r2_dump_name_key           | u
 r2_dump_pkey               | p
 r2_dump_qty_check          | c
(5 rows)

     indexname      
--------------------
 r2_dump_child_pkey
 r2_dump_name_key
 r2_dump_pkey
 r2_dump_price
(4 rows)

 last_value | is_called 
------------+-----------
          3 | t
(1 row)

 id 
----
  4
(1 row)

INSERT 0 1
# psql exit code: 0

## 4. cleanup on the target
DROP VIEW IF EXISTS r2_dump_view;
DROP VIEW
DROP TABLE IF EXISTS r2_dump_child;
DROP TABLE
DROP TABLE IF EXISTS r2_dump;
DROP TABLE

# psql exit code: 0
```

### `p1-adv-session`

Session-level advisory locks. While A holds the lock, B's `pg_try_advisory_lock` is f, and `pg_advisory_lock` waits until A releases it. No transaction is opened, so the isolation level is not used.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:55:22 JST (2026-12-03T13:55:22Z) / TiDB 2026-12-04 05:48:28 JST (2026-12-03T20:48:28Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-adv-session_RR_run1_20261204-054841.txt`, `results/tidb/p1-adv-session_RR_run2_20261204-054854.txt`, `results/tidb/p1-adv-session_RR_run3_20261204-054908.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([p1-adv-session_RR_run1_20261204-054841.txt](results/tidb/p1-adv-session_RR_run1_20261204-054841.txt); PostgreSQL 17: [p1-adv-session_RR_run1_20261203-225530.txt](results/pg17/p1-adv-session_RR_run1_20261203-225530.txt)):

```text
## p1-adv-session / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.019s, done   2.282s]
        | SELECT pg_advisory_lock(7001);
        |  pg_advisory_lock 
        | ------------------
        |  
        | (1 row)
        | 
step  2 B  [sent   2.282s, done   2.545s]
        | SELECT pg_try_advisory_lock(7001) AS b_try;
        |  b_try 
        | -------
        |  f
        | (1 row)
        | 
step  3 B  [sent   2.545s, done   8.078s]  WAITED (no reply within threshold)
        | SELECT pg_advisory_lock(7001);
        |  pg_advisory_lock 
        | ------------------
        |  
        | (1 row)
        | 
step  4 A  [sent   7.553s, done   7.861s]
        | SELECT pg_advisory_unlock(7001) AS a_unlock;
        |  a_unlock 
        | ----------
        |  t
        | (1 row)
        | 
step  5 B  (record) result of step 3 is shown there
step  6 A  [sent   8.078s, done   8.440s]
        | SELECT pg_try_advisory_lock(7001) AS a_try_while_b_holds;
        |  a_try_while_b_holds 
        | ---------------------
        |  f
        | (1 row)
        | 
step  7 B  [sent   8.441s, done   8.774s]
        | SELECT pg_advisory_unlock(7001) AS b_unlock;
        |  b_unlock 
        | ----------
        |  t
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:55:14 JST (2026-12-03T13:55:14Z) / TiDB 2026-12-04 05:47:47 JST (2026-12-03T20:47:47Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-adv-session_RC_run1_20261204-054801.txt`, `results/tidb/p1-adv-session_RC_run2_20261204-054814.txt`, `results/tidb/p1-adv-session_RC_run3_20261204-054827.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([p1-adv-session_RC_run1_20261204-054801.txt](results/tidb/p1-adv-session_RC_run1_20261204-054801.txt); PostgreSQL 17: [p1-adv-session_RC_run1_20261203-225521.txt](results/pg17/p1-adv-session_RC_run1_20261203-225521.txt)):

```text
## p1-adv-session / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.071s, done   2.338s]
        | SELECT pg_advisory_lock(7001);
        |  pg_advisory_lock 
        | ------------------
        |  
        | (1 row)
        | 
step  2 B  [sent   2.338s, done   2.604s]
        | SELECT pg_try_advisory_lock(7001) AS b_try;
        |  b_try 
        | -------
        |  f
        | (1 row)
        | 
step  3 B  [sent   2.604s, done   7.977s]  WAITED (no reply within threshold)
        | SELECT pg_advisory_lock(7001);
        |  pg_advisory_lock 
        | ------------------
        |  
        | (1 row)
        | 
step  4 A  [sent   7.616s, done   7.879s]
        | SELECT pg_advisory_unlock(7001) AS a_unlock;
        |  a_unlock 
        | ----------
        |  t
        | (1 row)
        | 
step  5 B  (record) result of step 3 is shown there
step  6 A  [sent   7.977s, done   8.223s]
        | SELECT pg_try_advisory_lock(7001) AS a_try_while_b_holds;
        |  a_try_while_b_holds 
        | ---------------------
        |  f
        | (1 row)
        | 
step  7 B  [sent   8.223s, done   8.470s]
        | SELECT pg_advisory_unlock(7001) AS b_unlock;
        |  b_unlock 
        | ----------
        |  t
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
SELECT 1 AS no_prep;
 no_prep 
---------
       1
(1 row)


# psql exit code: 0
```

### `p1-adv-xact`

Transaction-level advisory locks. The lock is held until A's COMMIT, and B's `pg_advisory_xact_lock` waits until A's COMMIT.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:55:38 JST (2026-12-03T13:55:38Z) / TiDB 2026-12-04 05:49:50 JST (2026-12-03T20:49:50Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt`, `results/tidb/p1-adv-xact_RR_run2_20261204-055017.txt`, `results/tidb/p1-adv-xact_RR_run3_20261204-055031.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([p1-adv-xact_RR_run1_20261204-055004.txt](results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt); PostgreSQL 17: [p1-adv-xact_RR_run1_20261203-225546.txt](results/pg17/p1-adv-xact_RR_run1_20261203-225546.txt)):

```text
## p1-adv-xact / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.203s, done   2.407s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 A  [sent   2.407s, done   2.677s]
        | SELECT pg_advisory_xact_lock(7002);
        |  pg_advisory_xact_lock 
        | -----------------------
        |  
        | (1 row)
        | 
step  3 B  [sent   2.677s, done   2.927s]
        | SELECT pg_try_advisory_xact_lock(7002) AS b_try;
        |  b_try 
        | -------
        |  f
        | (1 row)
        | 
step  4 B  [sent   2.927s, done   3.119s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  5 B  [sent   3.119s, done   8.479s]  WAITED (no reply within threshold)
        | SELECT pg_advisory_xact_lock(7002);
        |  pg_advisory_xact_lock 
        | -----------------------
        |  
        | (1 row)
        | 
step  6 A  [sent   8.122s, done   8.393s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 5 is shown there
step  8 B  [sent   8.479s, done   8.722s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   8.722s, done   9.019s]
        | SELECT pg_try_advisory_xact_lock(7002) AS a_try_after_b_commit;
        |  a_try_after_b_commit 
        | ----------------------
        |  t
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:55:30 JST (2026-12-03T13:55:30Z) / TiDB 2026-12-04 05:49:08 JST (2026-12-03T20:49:08Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-adv-xact_RC_run1_20261204-054922.txt`, `results/tidb/p1-adv-xact_RC_run2_20261204-054936.txt`, `results/tidb/p1-adv-xact_RC_run3_20261204-054949.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([p1-adv-xact_RC_run1_20261204-054922.txt](results/tidb/p1-adv-xact_RC_run1_20261204-054922.txt); PostgreSQL 17: [p1-adv-xact_RC_run1_20261203-225538.txt](results/pg17/p1-adv-xact_RC_run1_20261203-225538.txt)):

```text
## p1-adv-xact / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.067s, done   2.263s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 A  [sent   2.263s, done   2.547s]
        | SELECT pg_advisory_xact_lock(7002);
        |  pg_advisory_xact_lock 
        | -----------------------
        |  
        | (1 row)
        | 
step  3 B  [sent   2.547s, done   2.813s]
        | SELECT pg_try_advisory_xact_lock(7002) AS b_try;
        |  b_try 
        | -------
        |  f
        | (1 row)
        | 
step  4 B  [sent   2.813s, done   3.013s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  5 B  [sent   3.013s, done   8.447s]  WAITED (no reply within threshold)
        | SELECT pg_advisory_xact_lock(7002);
        |  pg_advisory_xact_lock 
        | -----------------------
        |  
        | (1 row)
        | 
step  6 A  [sent   8.025s, done   8.310s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 5 is shown there
step  8 B  [sent   8.447s, done   8.717s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   8.717s, done   9.044s]
        | SELECT pg_try_advisory_xact_lock(7002) AS a_try_after_b_commit;
        |  a_try_after_b_commit 
        | ----------------------
        |  t
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
SELECT 1 AS no_prep;
 no_prep 
---------
       1
(1 row)


# psql exit code: 0
```

### `p1-lock-timeout`

B sets `lock_timeout = '1s'` and updates the row that A is updating.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:54:33 JST (2026-12-03T13:54:33Z) / TiDB 2026-12-04 05:51:03 JST (2026-12-03T20:51:03Z) |
| PostgreSQL 17 vs TiDB | On both, B's UPDATE (step 5) gives `55P03` after about 1 second. The `CONTEXT:  while updating tuple (0,1) in relation "r2_items"` line in PostgreSQL's error is not there on TiDB. The final value is 5 on both |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt`, `results/tidb/p1-lock-timeout_RR_run2_20261204-055124.txt`, `results/tidb/p1-lock-timeout_RR_run3_20261204-055135.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([p1-lock-timeout_RR_run1_20261203-225437.txt](results/pg17/p1-lock-timeout_RR_run1_20261203-225437.txt)):

```text
## p1-lock-timeout / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.573s, done   0.577s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 A  [sent   0.577s, done   0.582s]
        | UPDATE r2_items SET qty = 5 WHERE id = 1;
        | UPDATE 1
step  3 B  [sent   0.583s, done   0.586s]
        | SET lock_timeout = '1s';
        | SET
step  4 B  [sent   0.586s, done   0.590s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  5 B  [sent   0.590s, done   1.595s]
        | UPDATE r2_items SET qty = 7 WHERE id = 1;
        | ERROR:  55P03: canceling statement due to lock timeout
        | CONTEXT:  while updating tuple (0,1) in relation "r2_items"
        | LOCATION:  ProcessInterrupts, postgres.c:3403
step  6 A  [sent   1.595s, done   1.600s]
        | COMMIT;
        | COMMIT
step  7 B  (record) nothing was waiting (the earlier step had already finished)
step  8 B  [sent   1.600s, done   1.602s]
        | ROLLBACK;
        | ROLLBACK
step  9 A  [sent   1.602s, done   1.605s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    5
        | (1 row)
        |
```

TiDB ([p1-lock-timeout_RR_run1_20261204-055114.txt](results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt)):

```text
## p1-lock-timeout / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.214s, done   2.406s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 A  [sent   2.406s, done   2.602s]
        | UPDATE r2_items SET qty = 5 WHERE id = 1;
        | UPDATE 1
step  3 B  [sent   2.602s, done   2.800s]
        | SET lock_timeout = '1s';
        | SET
step  4 B  [sent   2.800s, done   2.997s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  5 B  [sent   2.997s, done   4.208s]
        | UPDATE r2_items SET qty = 7 WHERE id = 1;
        | ERROR:  55P03: canceling statement due to lock timeout
step  6 A  [sent   4.208s, done   4.405s]
        | COMMIT;
        | COMMIT
step  7 B  (record) nothing was waiting (the earlier step had already finished)
step  8 B  [sent   4.405s, done   4.603s]
        | ROLLBACK;
        | ROLLBACK
step  9 A  [sent   4.603s, done   4.799s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    5
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:54:29 JST (2026-12-03T13:54:29Z) / TiDB 2026-12-04 05:50:31 JST (2026-12-03T20:50:31Z) |
| PostgreSQL 17 vs TiDB | The same as REPEATABLE READ. The only difference is the `CONTEXT` line |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-lock-timeout_RC_run1_20261204-055042.txt`, `results/tidb/p1-lock-timeout_RC_run2_20261204-055053.txt`, `results/tidb/p1-lock-timeout_RC_run3_20261204-055103.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([p1-lock-timeout_RC_run1_20261203-225433.txt](results/pg17/p1-lock-timeout_RC_run1_20261203-225433.txt)):

```text
## p1-lock-timeout / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.555s, done   0.557s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 A  [sent   0.557s, done   0.560s]
        | UPDATE r2_items SET qty = 5 WHERE id = 1;
        | UPDATE 1
step  3 B  [sent   0.560s, done   0.562s]
        | SET lock_timeout = '1s';
        | SET
step  4 B  [sent   0.562s, done   0.563s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  5 B  [sent   0.563s, done   1.567s]
        | UPDATE r2_items SET qty = 7 WHERE id = 1;
        | ERROR:  55P03: canceling statement due to lock timeout
        | CONTEXT:  while updating tuple (0,1) in relation "r2_items"
        | LOCATION:  ProcessInterrupts, postgres.c:3403
step  6 A  [sent   1.567s, done   1.573s]
        | COMMIT;
        | COMMIT
step  7 B  (record) nothing was waiting (the earlier step had already finished)
step  8 B  [sent   1.573s, done   1.575s]
        | ROLLBACK;
        | ROLLBACK
step  9 A  [sent   1.575s, done   1.577s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    5
        | (1 row)
        |
```

TiDB ([p1-lock-timeout_RC_run1_20261204-055042.txt](results/tidb/p1-lock-timeout_RC_run1_20261204-055042.txt)):

```text
## p1-lock-timeout / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.199s, done   2.402s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 A  [sent   2.402s, done   2.608s]
        | UPDATE r2_items SET qty = 5 WHERE id = 1;
        | UPDATE 1
step  3 B  [sent   2.608s, done   2.801s]
        | SET lock_timeout = '1s';
        | SET
step  4 B  [sent   2.801s, done   2.993s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  5 B  [sent   2.993s, done   4.195s]
        | UPDATE r2_items SET qty = 7 WHERE id = 1;
        | ERROR:  55P03: canceling statement due to lock timeout
step  6 A  [sent   4.196s, done   4.403s]
        | COMMIT;
        | COMMIT
step  7 B  (record) nothing was waiting (the earlier step had already finished)
step  8 B  [sent   4.403s, done   4.595s]
        | ROLLBACK;
        | ROLLBACK
step  9 A  [sent   4.595s, done   4.798s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    5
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

### `p1-seq`

2 sessions take numbers alternately from SERIAL, IDENTITY and a plain sequence. A rolls back 1 row, and 1 row of B fails with a NOT NULL violation.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:54:40 JST (2026-12-03T13:54:40Z) / TiDB 2026-12-04 05:52:16 JST (2026-12-03T20:52:16Z) |
| PostgreSQL 17 vs TiDB | Within a few alternating rounds with 2 sessions, the numbers are the same on both (SERIAL gives 1 to 4, then skips the rolled-back 5 and the failed 6 and gives 7 and 8; IDENTITY gives 1 to 3, and the sequence 1 to 3). The only difference is that the error of the NOT NULL violation (step 10) has no `SCHEMA NAME`, `TABLE NAME` or `COLUMN NAME` fields. We did not try the case where several nodes reserve ranges of numbers in bulk, which tends to cause problems in a distributed DB |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-seq_RR_run1_20261204-055230.txt`, `results/tidb/p1-seq_RR_run2_20261204-055244.txt`, `results/tidb/p1-seq_RR_run3_20261204-055258.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([p1-seq_RR_run1_20261203-225443.txt](results/pg17/p1-seq_RR_run1_20261203-225443.txt)):

```text
## p1-seq / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.622s, done   0.627s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step  2 B  [sent   0.627s, done   0.634s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step  3 A  [sent   0.634s, done   0.637s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step  4 B  [sent   0.637s, done   0.641s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B2') RETURNING id;
        |  id 
        | ----
        |   4
        | (1 row)
        | 
        | INSERT 0 1
step  5 A  [sent   0.641s, done   0.644s]
        | SELECT currval('r2_seq_serial_id_seq') AS a_currval, lastval() AS a_lastval;
        |  a_currval | a_lastval 
        | -----------+-----------
        |          3 |         3
        | (1 row)
        | 
step  6 B  [sent   0.644s, done   0.646s]
        | SELECT currval('r2_seq_serial_id_seq') AS b_currval, lastval() AS b_lastval;
        |  b_currval | b_lastval 
        | -----------+-----------
        |          4 |         4
        | (1 row)
        | 
step  7 A  [sent   0.646s, done   0.648s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  8 A  [sent   0.648s, done   0.651s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A3 rolled back') RETURNING id;
        |  id 
        | ----
        |   5
        | (1 row)
        | 
        | INSERT 0 1
step  9 A  [sent   0.651s, done   0.653s]
        | ROLLBACK;
        | ROLLBACK
step 10 B  [sent   0.653s, done   0.655s]
        | INSERT INTO r2_seq_serial (who) VALUES (NULL) RETURNING id;
        | ERROR:  23502: null value in column "who" of relation "r2_seq_serial" violates not-null constraint
        | DETAIL:  Failing row contains (6, null).
        | SCHEMA NAME:  public
        | TABLE NAME:  r2_seq_serial
        | COLUMN NAME:  who
        | LOCATION:  ExecConstraints, execMain.c:2038
step 11 B  [sent   0.655s, done   0.659s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B3') RETURNING id;
        |  id 
        | ----
        |   7
        | (1 row)
        | 
        | INSERT 0 1
step 12 A  [sent   0.659s, done   0.662s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A4') RETURNING id;
        |  id 
        | ----
        |   8
        | (1 row)
        | 
        | INSERT 0 1
step 13 A  [sent   0.662s, done   0.666s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step 14 B  [sent   0.666s, done   0.670s]
        | INSERT INTO r2_seq_ident (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step 15 A  [sent   0.670s, done   0.674s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step 16 B  [sent   0.674s, done   0.677s]
        | SELECT nextval('r2_seq') AS b_next;
        |  b_next 
        | --------
        |       1
        | (1 row)
        | 
step 17 A  [sent   0.677s, done   0.680s]
        | SELECT nextval('r2_seq') AS a_next;
        |  a_next 
        | --------
        |       2
        | (1 row)
        | 
step 18 B  [sent   0.680s, done   0.682s]
        | SELECT nextval('r2_seq') AS b_next2;
        |  b_next2 
        | ---------
        |        3
        | (1 row)
        | 
step 19 A  [sent   0.682s, done   0.685s]
        | SELECT id, who FROM r2_seq_serial ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        |   4 | B2
        |   7 | B3
        |   8 | A4
        | (6 rows)
        | 
step 20 A  [sent   0.685s, done   0.687s]
        | SELECT id, who FROM r2_seq_ident ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        | (3 rows)
        |
```

TiDB ([p1-seq_RR_run1_20261204-055230.txt](results/tidb/p1-seq_RR_run1_20261204-055230.txt)):

```text
## p1-seq / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.151s, done   2.381s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step  2 B  [sent   2.381s, done   2.609s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step  3 A  [sent   2.609s, done   2.837s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step  4 B  [sent   2.837s, done   3.052s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B2') RETURNING id;
        |  id 
        | ----
        |   4
        | (1 row)
        | 
        | INSERT 0 1
step  5 A  [sent   3.052s, done   3.279s]
        | SELECT currval('r2_seq_serial_id_seq') AS a_currval, lastval() AS a_lastval;
        |  a_currval | a_lastval 
        | -----------+-----------
        |          3 |         3
        | (1 row)
        | 
step  6 B  [sent   3.279s, done   3.504s]
        | SELECT currval('r2_seq_serial_id_seq') AS b_currval, lastval() AS b_lastval;
        |  b_currval | b_lastval 
        | -----------+-----------
        |          4 |         4
        | (1 row)
        | 
step  7 A  [sent   3.504s, done   3.703s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  8 A  [sent   3.703s, done   3.918s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A3 rolled back') RETURNING id;
        |  id 
        | ----
        |   5
        | (1 row)
        | 
        | INSERT 0 1
step  9 A  [sent   3.918s, done   4.119s]
        | ROLLBACK;
        | ROLLBACK
step 10 B  [sent   4.119s, done   4.333s]
        | INSERT INTO r2_seq_serial (who) VALUES (NULL) RETURNING id;
        | ERROR:  23502: null value in column "who" of relation "r2_seq_serial" violates not-null constraint
        | DETAIL:  Failing row contains (6, null).
step 11 B  [sent   4.333s, done   4.554s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B3') RETURNING id;
        |  id 
        | ----
        |   7
        | (1 row)
        | 
        | INSERT 0 1
step 12 A  [sent   4.554s, done   4.776s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A4') RETURNING id;
        |  id 
        | ----
        |   8
        | (1 row)
        | 
        | INSERT 0 1
step 13 A  [sent   4.776s, done   5.017s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step 14 B  [sent   5.017s, done   5.260s]
        | INSERT INTO r2_seq_ident (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step 15 A  [sent   5.260s, done   5.496s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step 16 B  [sent   5.496s, done   5.738s]
        | SELECT nextval('r2_seq') AS b_next;
        |  b_next 
        | --------
        |       1
        | (1 row)
        | 
step 17 A  [sent   5.738s, done   5.977s]
        | SELECT nextval('r2_seq') AS a_next;
        |  a_next 
        | --------
        |       2
        | (1 row)
        | 
step 18 B  [sent   5.978s, done   6.203s]
        | SELECT nextval('r2_seq') AS b_next2;
        |  b_next2 
        | ---------
        |        3
        | (1 row)
        | 
step 19 A  [sent   6.203s, done   6.407s]
        | SELECT id, who FROM r2_seq_serial ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        |   4 | B2
        |   7 | B3
        |   8 | A4
        | (6 rows)
        | 
step 20 A  [sent   6.407s, done   6.609s]
        | SELECT id, who FROM r2_seq_ident ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        | (3 rows)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:54:37 JST (2026-12-03T13:54:37Z) / TiDB 2026-12-04 05:51:35 JST (2026-12-03T20:51:35Z) |
| PostgreSQL 17 vs TiDB | The same as REPEATABLE READ |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-seq_RC_run1_20261204-055148.txt`, `results/tidb/p1-seq_RC_run2_20261204-055202.txt`, `results/tidb/p1-seq_RC_run3_20261204-055216.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([p1-seq_RC_run1_20261203-225440.txt](results/pg17/p1-seq_RC_run1_20261203-225440.txt)):

```text
## p1-seq / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.614s, done   0.618s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step  2 B  [sent   0.618s, done   0.622s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step  3 A  [sent   0.622s, done   0.625s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step  4 B  [sent   0.625s, done   0.628s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B2') RETURNING id;
        |  id 
        | ----
        |   4
        | (1 row)
        | 
        | INSERT 0 1
step  5 A  [sent   0.628s, done   0.631s]
        | SELECT currval('r2_seq_serial_id_seq') AS a_currval, lastval() AS a_lastval;
        |  a_currval | a_lastval 
        | -----------+-----------
        |          3 |         3
        | (1 row)
        | 
step  6 B  [sent   0.631s, done   0.633s]
        | SELECT currval('r2_seq_serial_id_seq') AS b_currval, lastval() AS b_lastval;
        |  b_currval | b_lastval 
        | -----------+-----------
        |          4 |         4
        | (1 row)
        | 
step  7 A  [sent   0.633s, done   0.635s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  8 A  [sent   0.635s, done   0.638s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A3 rolled back') RETURNING id;
        |  id 
        | ----
        |   5
        | (1 row)
        | 
        | INSERT 0 1
step  9 A  [sent   0.638s, done   0.640s]
        | ROLLBACK;
        | ROLLBACK
step 10 B  [sent   0.640s, done   0.642s]
        | INSERT INTO r2_seq_serial (who) VALUES (NULL) RETURNING id;
        | ERROR:  23502: null value in column "who" of relation "r2_seq_serial" violates not-null constraint
        | DETAIL:  Failing row contains (6, null).
        | SCHEMA NAME:  public
        | TABLE NAME:  r2_seq_serial
        | COLUMN NAME:  who
        | LOCATION:  ExecConstraints, execMain.c:2038
step 11 B  [sent   0.643s, done   0.645s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B3') RETURNING id;
        |  id 
        | ----
        |   7
        | (1 row)
        | 
        | INSERT 0 1
step 12 A  [sent   0.646s, done   0.649s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A4') RETURNING id;
        |  id 
        | ----
        |   8
        | (1 row)
        | 
        | INSERT 0 1
step 13 A  [sent   0.649s, done   0.652s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step 14 B  [sent   0.653s, done   0.656s]
        | INSERT INTO r2_seq_ident (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step 15 A  [sent   0.656s, done   0.659s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step 16 B  [sent   0.659s, done   0.663s]
        | SELECT nextval('r2_seq') AS b_next;
        |  b_next 
        | --------
        |       1
        | (1 row)
        | 
step 17 A  [sent   0.663s, done   0.665s]
        | SELECT nextval('r2_seq') AS a_next;
        |  a_next 
        | --------
        |       2
        | (1 row)
        | 
step 18 B  [sent   0.665s, done   0.667s]
        | SELECT nextval('r2_seq') AS b_next2;
        |  b_next2 
        | ---------
        |        3
        | (1 row)
        | 
step 19 A  [sent   0.667s, done   0.670s]
        | SELECT id, who FROM r2_seq_serial ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        |   4 | B2
        |   7 | B3
        |   8 | A4
        | (6 rows)
        | 
step 20 A  [sent   0.670s, done   0.673s]
        | SELECT id, who FROM r2_seq_ident ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        | (3 rows)
        |
```

TiDB ([p1-seq_RC_run1_20261204-055148.txt](results/tidb/p1-seq_RC_run1_20261204-055148.txt)):

```text
## p1-seq / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.107s, done   2.347s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step  2 B  [sent   2.347s, done   2.581s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step  3 A  [sent   2.581s, done   2.809s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step  4 B  [sent   2.809s, done   3.036s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B2') RETURNING id;
        |  id 
        | ----
        |   4
        | (1 row)
        | 
        | INSERT 0 1
step  5 A  [sent   3.036s, done   3.273s]
        | SELECT currval('r2_seq_serial_id_seq') AS a_currval, lastval() AS a_lastval;
        |  a_currval | a_lastval 
        | -----------+-----------
        |          3 |         3
        | (1 row)
        | 
step  6 B  [sent   3.273s, done   3.497s]
        | SELECT currval('r2_seq_serial_id_seq') AS b_currval, lastval() AS b_lastval;
        |  b_currval | b_lastval 
        | -----------+-----------
        |          4 |         4
        | (1 row)
        | 
step  7 A  [sent   3.497s, done   3.695s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  8 A  [sent   3.695s, done   3.915s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A3 rolled back') RETURNING id;
        |  id 
        | ----
        |   5
        | (1 row)
        | 
        | INSERT 0 1
step  9 A  [sent   3.915s, done   4.121s]
        | ROLLBACK;
        | ROLLBACK
step 10 B  [sent   4.121s, done   4.338s]
        | INSERT INTO r2_seq_serial (who) VALUES (NULL) RETURNING id;
        | ERROR:  23502: null value in column "who" of relation "r2_seq_serial" violates not-null constraint
        | DETAIL:  Failing row contains (6, null).
step 11 B  [sent   4.338s, done   4.556s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B3') RETURNING id;
        |  id 
        | ----
        |   7
        | (1 row)
        | 
        | INSERT 0 1
step 12 A  [sent   4.556s, done   4.795s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A4') RETURNING id;
        |  id 
        | ----
        |   8
        | (1 row)
        | 
        | INSERT 0 1
step 13 A  [sent   4.795s, done   5.038s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step 14 B  [sent   5.038s, done   5.278s]
        | INSERT INTO r2_seq_ident (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step 15 A  [sent   5.278s, done   5.500s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step 16 B  [sent   5.500s, done   5.731s]
        | SELECT nextval('r2_seq') AS b_next;
        |  b_next 
        | --------
        |       1
        | (1 row)
        | 
step 17 A  [sent   5.731s, done   5.972s]
        | SELECT nextval('r2_seq') AS a_next;
        |  a_next 
        | --------
        |       2
        | (1 row)
        | 
step 18 B  [sent   5.972s, done   6.188s]
        | SELECT nextval('r2_seq') AS b_next2;
        |  b_next2 
        | ---------
        |        3
        | (1 row)
        | 
step 19 A  [sent   6.188s, done   6.393s]
        | SELECT id, who FROM r2_seq_serial ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        |   4 | B2
        |   7 | B3
        |   8 | A4
        | (6 rows)
        | 
step 20 A  [sent   6.393s, done   6.596s]
        | SELECT id, who FROM r2_seq_ident ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        | (3 rows)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS r2_seq_serial;
DROP TABLE
DROP TABLE IF EXISTS r2_seq_ident;
DROP TABLE
DROP SEQUENCE IF EXISTS r2_seq;
DROP SEQUENCE
CREATE TABLE r2_seq_serial (id SERIAL PRIMARY KEY, who TEXT NOT NULL);
CREATE TABLE
CREATE TABLE r2_seq_ident (id INT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, who TEXT NOT NULL);
CREATE TABLE
CREATE SEQUENCE r2_seq;
CREATE SEQUENCE

# psql exit code: 0
```

---

## Stage 5: rerunning round 1's Cases 1 to 7 on TiDB

At the end of round 2, round 1's Cases 1 to 7 were run on TiDB once each and compared with the first TiDB run of round 1. The build was `20261201-0dbe462`, the same as in round 1 (round 1's logs have no version line, so it was compared with the `version()` in [env_20261203-171516.txt](results/tidb/env_20261203-171516.txt), taken right before Case 1). The log file names start with `s5_` to keep them apart from round 1's logs.

| Case | First TiDB run of round 1 | Rerun | Comparison |
|---|---|---|---|
| `case1_smallint` | [case1_smallint_20261203-171556.txt](results/tidb/case1_smallint_20261203-171556.txt) | [s5_case1_smallint_20261204-060849.txt](results/tidb/s5_case1_smallint_20261204-060849.txt) | The same apart from LOCATION lines (checked by script) |
| `case2_enum` | [case2_enum_20261203-171601.txt](results/tidb/case2_enum_20261203-171601.txt) | [s5_case2_enum_20261204-060856.txt](results/tidb/s5_case2_enum_20261204-060856.txt) | The same apart from LOCATION lines (checked by script) |
| `case3_check` | [case3_check_20261203-171614.txt](results/tidb/case3_check_20261203-171614.txt) | [s5_case3_check_20261204-060905.txt](results/tidb/s5_case3_check_20261204-060905.txt) | Different (below) |
| `case4_serializable` | [case4_serializable_20261203-171619.txt](results/tidb/case4_serializable_20261203-171619.txt) | [s5_case4_serializable_20261204-060911.txt](results/tidb/s5_case4_serializable_20261204-060911.txt) | The same apart from LOCATION lines (checked by script) |
| `case5_S` | [case5_S_run1_20261203-171638.txt](results/tidb/case5_S_run1_20261203-171638.txt) | [s5_case5_S_run1_20261204-060920.txt](results/tidb/s5_case5_S_run1_20261204-060920.txt) | The same apart from LOCATION lines (checked by script) |
| `case5_RR` | [case5_RR_run1_20261203-171710.txt](results/tidb/case5_RR_run1_20261203-171710.txt) | [s5_case5_RR_run1_20261204-060930.txt](results/tidb/s5_case5_RR_run1_20261204-060930.txt) | The same apart from LOCATION lines (checked by script) |
| `case6_RR` | [case6_RR_run1_20261203-171741.txt](results/tidb/case6_RR_run1_20261203-171741.txt) | [s5_case6_RR_run1_20261204-060944.txt](results/tidb/s5_case6_RR_run1_20261204-060944.txt) | The same apart from LOCATION lines (checked by script) |
| `case6_RC` | [case6_RC_run1_20261203-171821.txt](results/tidb/case6_RC_run1_20261203-171821.txt) | [s5_case6_RC_run1_20261204-060958.txt](results/tidb/s5_case6_RC_run1_20261204-060958.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-1_RR` | [case7-1_RR_run1_20261203-171901.txt](results/tidb/case7-1_RR_run1_20261203-171901.txt) | [s5_case7-1_RR_run1_20261204-061013.txt](results/tidb/s5_case7-1_RR_run1_20261204-061013.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-1_RC` | [case7-1_RC_run1_20261203-171942.txt](results/tidb/case7-1_RC_run1_20261203-171942.txt) | [s5_case7-1_RC_run1_20261204-061027.txt](results/tidb/s5_case7-1_RC_run1_20261204-061027.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-2_RR` | [case7-2_RR_run1_20261203-172023.txt](results/tidb/case7-2_RR_run1_20261203-172023.txt) | [s5_case7-2_RR_run1_20261204-061041.txt](results/tidb/s5_case7-2_RR_run1_20261204-061041.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-2_RC` | [case7-2_RC_run1_20261203-172104.txt](results/tidb/case7-2_RC_run1_20261203-172104.txt) | [s5_case7-2_RC_run1_20261204-061055.txt](results/tidb/s5_case7-2_RC_run1_20261204-061055.txt) | The same apart from LOCATION lines (checked by script) |

In Case 3, the output of `information_schema.check_constraints` differed. This view lists the CHECK constraints of the whole schema, so it has 3 more rows: the CHECK constraints of tables that round 2 experiments created and left in the public schema (`ef_main`, `r2app_member`). `ef_main` has a `price_or_stock` with the same name as the one in `products`, so this name appears in 2 rows. The 3 rows of `products` are the same as in round 1. A diff shows that the only other difference is that the `DROP TABLE IF EXISTS products` at the start gives no NOTICE that it skips a missing table (`products` was already there before the rerun).

Case 3 rerun ([s5_case3_check_20261204-060905.txt](results/tidb/s5_case3_check_20261204-060905.txt)):

```text
DROP TABLE IF EXISTS products;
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
    constraint_name     |         check_clause         
------------------------+------------------------------
 ef_main_price_check    | price > 0
 price_or_stock         | price < 1000000 OR stock = 0
 price_or_stock         | price < 1000000 OR stock = 0
 price_positive         | price > 0
 products_stock_check   | stock >= 0
 r2app_member_age_check | age >= 0
(6 rows)


# psql exit code: 0
```

---

## Correction record

On 2026-12-04, after the round 2 audit, we fixed the following (the response to each point is in "Response to the round 2 audit" in [AUDIT-LOG.md](AUDIT-LOG.md)).

- Added to the summary and to the parallel experiments section that the parallel counts are not numbers to compare with PostgreSQL (M-03)
- Limited the conclusion on numbering to "the same within 2 sessions and a few rounds" (M-18)
- DEFERRABLE UNIQUE was described as "checked per row". Changed this to "does not defer the check to the end of the statement or to COMMIT". Observing from outside cannot tell whether it is checked per row internally (M-05)
- Added to the environment section that `Java <ip>` in the Spring logs is the JDK version (M-10)
- Added to `r2-queue-stale` that it was run again with changed steps in round 3 (M-17)
- In the explanation of the 3-run match, changed "apart from NOTICE" to "apart from NOTICE lines" (a wording fix in the generation script; what is compared did not change)

On 2026-12-04, after the audit of the round 3 deliverables, we also fixed the following.

- Removed the claim in `r2_tz_jdbc` that "these 3 shifts happen from the different session time zone alone, even without the handling of input without an offset". In rounds 3 and 4 the values shifted even with the session at Asia/Tokyo, so the different session time zone alone does not explain them (F-03)

On 2026-12-04, after the audit of the round 4 deliverables, we also fixed the following.

- To the sentence in `r2_probe_tz` saying that "the official pages we looked at say nothing about how input without an offset is interpreted or about the session time zone", added what the Session Parameters page says (the time zone affects display and interpretation of TIMESTAMPTZ values, and the default is `UTC`) and that the measurement does not match it either. After the round 3 audit we had fixed the classification in FINDINGS.md to match this page, but not this document (G-02)
- To the sentence in `r2_p1_session` saying that "the official pages we looked at do not give these defaults", added the defaults on the Session Parameters and Limits and Constraints pages (60 seconds, 600 seconds) and that they differ from the observed values. The reason is the same as above (G-02)
- Generation now also checks the number of logs (3 for TiDB) and the exit code at the end of each log (G-06, G-07). The checks in this document give the same result
