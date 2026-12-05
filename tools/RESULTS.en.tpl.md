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
{{body:results/tidb/txnmode_20261203-171523.txt}}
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
| Run at | PostgreSQL {{runat:results/pg17/case1_smallint_20261203-165931.txt}} / TiDB {{runat:results/tidb/case1_smallint_20261203-171556.txt}} |
| Version | As in the environment section |
| Difference | None |
| Official docs | Documented specifically. The `SMALLINT` / `INT2` row of the "Data types" table on the compatibility page: "Accepted and stored internally as a 32-bit integer. The PostgreSQL `SMALLINT` range (-32768 to 32767) is not enforced." The data types page also says "stored internally as `INTEGER`. The PostgreSQL `SMALLINT` range is not enforced." |
| Notes | Unlike the brief's prediction (both INSERTs succeed on TiDB), TiDB also rejected them with `22003`. The official docs and the measurement do not match. Out-of-range values pass in expressions (the extra check below) |
| Reproduced | {{same:results/tidb/case1_smallint_*.txt :: 3}} |

The SQL run (`sql/case1_smallint.sql`):

```sql
{{sql:sql/case1_smallint.sql}}
```

PostgreSQL:

```text
{{body:results/pg17/case1_smallint_20261203-165931.txt}}
```

TiDB:

```text
{{body:results/tidb/case1_smallint_20261203-171556.txt}}
```

### Extra check: paths into the column, and expressions that do not go through a column

Not in the brief. To see where the official "the range is not enforced" applies, the path by which an out-of-range value reaches the column was varied.

| Item | Content |
|---|---|
| Run at | PostgreSQL {{runat:results/pg17/probe_smallint_20261203-173036.txt}} / TiDB {{runat:results/tidb/probe_smallint_20261203-173042.txt}} |
| Difference | Yes |
| Official docs | Documented specifically. Besides "the range is not enforced", the "Type casts" section of the data types page says "Explicit casts are more permissive than assignment and implicit casts. For example, explicit casts can perform some conversions that an `INSERT` or `UPDATE` assignment rejects." This is a general statement that some conversions are rejected by assignment and allowed by explicit casts. It does not say that the SMALLINT range is one of them. That `pg_typeof` returns integer is not documented |
| Notes | Every path into the column (UPDATE arithmetic, INT and BIGINT expressions, INSERT ... SELECT, a string literal, COPY) gives `22003` on TiDB too. Some messages differ (for a string literal and COPY, PostgreSQL says `value "32768" is out of range for type smallint` and TiDB says `smallint out of range`. For the BIGINT 2147483648, TiDB says `integer out of range`). `32768::smallint`, `CAST(-32769 AS smallint)` and `32767::smallint + 1::smallint`, which do not go through a column, return out-of-range values on TiDB |
| Reproduced | {{same:results/tidb/probe_smallint_*.txt :: 3}} |

The SQL run (`sql/probe_smallint.sql`):

```sql
{{sql:sql/probe_smallint.sql}}
```

PostgreSQL:

```text
{{body:results/pg17/probe_smallint_20261203-173036.txt}}
```

TiDB:

```text
{{body:results/tidb/probe_smallint_20261203-173042.txt}}
```

Next, the type of an out-of-range value made by an expression, and what happens when it is put into a column (using the same table `t_smallint2`).

PostgreSQL:

```text
{{body:results/pg17/probe_smallint2_20261203-173052.txt}}
```

TiDB:

```text
{{body:results/tidb/probe_smallint2_20261203-173056.txt}}
```

Reproduced on TiDB: {{same:results/tidb/probe_smallint2_*.txt :: 3}}

---

## Case 2: ENUM sort order and comparison

| Item | Content |
|---|---|
| Case | Case 2 |
| Run at | PostgreSQL {{runat:results/pg17/case2_enum_20261203-165932.txt}} / TiDB {{runat:results/tidb/case2_enum_20261203-171601.txt}} |
| Version | As in the environment section |
| Difference | Yes |
| Official docs | ORDER BY is documented specifically. "DDL and schema behavior": "Enum types are supported, but enum values sort by label text rather than declaration order." This is the only sentence on enums on the compatibility page. Comparison operators are documented specifically. The Limits and Constraints page (https://docs.pingcap.com/tidbcloud/pg-limits-constraints/ , fetched 2026-12-04): "For enum types, comparison and ordering use label text rather than declaration order." MIN/MAX are not named (the results match the comparison order). The `DROP TYPE IF EXISTS` NOTICE is not documented |
| Notes | Comparison operators and MIN/MAX also follow the text order. `p > 'low'` gives only id 3, MIN is high and MAX is medium. One more point: TiDB gives no NOTICE for `DROP TYPE IF EXISTS priority` on a missing type (the extra check below) |
| Reproduced | {{same:results/tidb/case2_enum_*.txt :: 3}} |

The SQL run (`sql/case2_enum.sql`):

```sql
{{sql:sql/case2_enum.sql}}
```

PostgreSQL:

```text
{{body:results/pg17/case2_enum_20261203-165932.txt}}
```

TiDB:

```text
{{body:results/tidb/case2_enum_20261203-171601.txt}}
```

### Extra check: `DROP TYPE IF EXISTS` on a missing type

From the second run of Case 2 on, the type already exists, so this was run 3 times separately with a name that does not exist.

PostgreSQL:

```text
{{body:results/pg17/probe_droptype_20261203-173239.txt}}
```

TiDB:

```text
{{body:results/tidb/probe_droptype_20261203-173242.txt}}
```

Reproduced on TiDB: {{same:results/tidb/probe_droptype_*.txt :: 3}}

---

## Case 3: CHECK constraints and metadata

| Item | Content |
|---|---|
| Case | Case 3 |
| Run at | PostgreSQL {{runat:results/pg17/case3_check_20261203-165933.txt}} / TiDB {{runat:results/tidb/case3_check_20261203-171614.txt}} |
| Version | As in the environment section |
| Difference | Yes (how the constraints apply and their automatic names are the same. The metadata and the error detail fields differ) |
| Official docs | Constraint definition strings and how NOT NULL appears: general statement only. The "System catalogs and tooling" section says "The catalog surface is not identical to PostgreSQL." Error detail fields: not documented. Nothing names CHECK constraints, `pg_get_constraintdef`, `table_constraints`, `check_constraints` or `\d`. `pg_constraint` appears only in the context that queries can fail because of orphaned foreign key constraints |
| Notes | (1) Errors have no `SCHEMA NAME`, `TABLE NAME`, `CONSTRAINT NAME` or `LOCATION` fields. (2) None of `pg_get_constraintdef`, `\d` and `check_clause` has the `::numeric` cast. `pg_get_constraintdef` and `check_clause` also lack the outer parentheses that PostgreSQL adds. (3) `pg_constraint` has a NOT NULL row (contype `n`, name `products_id_not_null`). PostgreSQL 17 has none. The PostgreSQL 18 release notes include a change that records NOT NULL constraints in `pg_constraint`. (4) `table_constraints` and `check_constraints` have no NOT NULL rows. PostgreSQL 17 shows `2200_16404_1_not_null` as a CHECK, and `check_constraints` also shows `2200_16399_1_not_null` of the other table, tasks. `'products'::regclass` and `pg_get_constraintdef` worked on TiDB too, so they were not rewritten as a JOIN with `pg_class`. (5) What was checked: 2 INSERTs, violating only `price_positive` (id 1) and the unnamed `stock >= 0` (id 2). The composite constraint `price_or_stock`, violations by UPDATE and NULL handling were not tried. The `check_constraints` query looks at the whole schema, not only products, so the PostgreSQL output includes rows of the other table, tasks. TiDB does not list NOT NULL there, so it shows only the 3 rows of products |
| Reproduced | {{same:results/tidb/case3_check_*.txt :: 3}} |

The SQL run (`sql/case3_check.sql`):

```sql
{{sql:sql/case3_check.sql}}
```

PostgreSQL:

```text
{{body:results/pg17/case3_check_20261203-165933.txt}}
```

TiDB:

```text
{{body:results/tidb/case3_check_20261203-171614.txt}}
```

---

## Case 4: SERIALIZABLE downgrade

| Item | Content |
|---|---|
| Case | Case 4 |
| Run at | PostgreSQL {{runat:results/pg17/case4_serializable_20261203-165934.txt}} / TiDB {{runat:results/tidb/case4_serializable_20261203-171619.txt}} |
| Version | As in the environment section |
| Difference | Yes |
| Official docs | Documented specifically (the downgrade and the warning): "If you request `SERIALIZABLE` over the PostgreSQL wire protocol, the transaction is downgraded to `REPEATABLE READ` and a warning is returned." The transactions page also describes the downgrade (it does not mention the warning). The wording of the warning, which statements give it, and how `SET SESSION CHARACTERISTICS` is handled are not documented |
| Notes | The warning appears for both `BEGIN ISOLATION LEVEL SERIALIZABLE` and `SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL SERIALIZABLE`. It does not appear for a `BEGIN` after the SET. `default_transaction_isolation` also becomes `repeatable read` |
| Reproduced | {{same:results/tidb/case4_serializable_*.txt :: 3}} |

The SQL run (`sql/case4_serializable.sql`):

```sql
{{sql:sql/case4_serializable.sql}}
```

PostgreSQL:

```text
{{body:results/pg17/case4_serializable_20261203-165934.txt}}
```

TiDB:

```text
{{body:results/tidb/case4_serializable_20261203-171619.txt}}
```

---

## Case 5: write skew

Setup (run before each run; below is the output of TiDB run 1):

```text
{{prep:results/tidb/case5_S_run1_20261203-171638.txt}}
```

### 5-a / 5-c: SERIALIZABLE

| Item | Content |
|---|---|
| Case | 5-a (PostgreSQL), 5-c (TiDB) |
| Run at | PostgreSQL {{runat:results/pg17/case5_S_run1_20261203-170029.txt}} / TiDB {{runat:results/tidb/case5_S_run1_20261203-171638.txt}} |
| Difference | Yes |
| Official docs | Documented specifically. The docs say SSI is not provided and SERIALIZABLE is downgraded to REPEATABLE READ. They do not use the term write skew or say that it happens |
| Notes | TiDB gave a warning at each BEGIN, both committed, and nobody was left on call. On PostgreSQL, B's COMMIT gave `40001` |
| Reproduced | {{same:results/tidb/case5_S_run*.json :: 3}} |

PostgreSQL:

```text
{{steps:results/pg17/case5_S_run1_20261203-170029.txt}}
```

TiDB:

```text
{{steps:results/tidb/case5_S_run1_20261203-171638.txt}}
```

### 5-b / 5-d: REPEATABLE READ

| Item | Content |
|---|---|
| Case | 5-b (PostgreSQL), 5-d (TiDB) |
| Run at | PostgreSQL {{runat:results/pg17/case5_RR_run1_20261203-170032.txt}} / TiDB {{runat:results/tidb/case5_RR_run1_20261203-171710.txt}} |
| Difference | None (both commit, nobody on call) |
| Official docs | N/A |
| Notes | None |
| Reproduced | {{same:results/tidb/case5_RR_run*.json :: 3}} |

PostgreSQL:

```text
{{steps:results/pg17/case5_RR_run1_20261203-170032.txt}}
```

TiDB:

```text
{{steps:results/tidb/case5_RR_run1_20261203-171710.txt}}
```

---

## Case 6: `SELECT ... FOR UPDATE`

The setup is the same as Case 5.

### 6-a / 6-c: REPEATABLE READ

| Item | Content |
|---|---|
| Case | 6-a (PostgreSQL), 6-c (TiDB) |
| Run at | PostgreSQL {{runat:results/pg17/case6_RR_run1_20261203-170039.txt}} / TiDB {{runat:results/tidb/case6_RR_run1_20261203-171741.txt}} |
| Difference | Yes |
| Official docs | General statement only. The "Transaction isolation" section of the compatibility page says "Explicit row locking or database constraints can protect specific invariants, but they do not provide PostgreSQL Serializable Snapshot Isolation (SSI) semantics." The term `FOR UPDATE`, what is returned after a lock wait, and where `40001` comes are not described anywhere in the compatibility page, the transactions page, the FAQ, the extensions page or the quick start |
| Notes | This differed both from PostgreSQL's `40001` and from what the brief predicted from the MySQL-compatible edition ("reads the latest data and returns only bob"). TiDB's step 4 waited until A's COMMIT and then returned two rows, alice and bob, without an error. alice is the row where A set on_call to false and committed. See the minimal repro section for details |
| Reproduced | {{same:results/tidb/case6_RR_run*.json :: 3}} |

PostgreSQL:

```text
{{steps:results/pg17/case6_RR_run1_20261203-170039.txt}}
```

TiDB:

```text
{{steps:results/tidb/case6_RR_run1_20261203-171741.txt}}
```

### 6-b / 6-d: READ COMMITTED

| Item | Content |
|---|---|
| Case | 6-b (PostgreSQL), 6-d (TiDB) |
| Run at | PostgreSQL {{runat:results/pg17/case6_RC_run1_20261203-170046.txt}} / TiDB {{runat:results/tidb/case6_RC_run1_20261203-171821.txt}} |
| Difference | None (step 4 waits, then returns one row, bob) |
| Official docs | N/A |
| Notes | None |
| Reproduced | {{same:results/tidb/case6_RC_run*.json :: 3}} |

PostgreSQL:

```text
{{steps:results/pg17/case6_RC_run1_20261203-170046.txt}}
```

TiDB:

```text
{{steps:results/tidb/case6_RC_run1_20261203-171821.txt}}
```

---

## Case 7: concurrent updates of the same row

Setup (run before each run; below is the output of TiDB run 1):

```text
{{prep:results/tidb/case7-1_RR_run1_20261203-171901.txt}}
```

Step 8 records the result of step 6, then sends `COMMIT;` if step 6 had no error and `ROLLBACK;` if it had one.

### 7-a / 7-c: REPEATABLE READ

| Item | Content |
|---|---|
| Case | 7-a (PostgreSQL), 7-c (TiDB) |
| Run at | 7-1: PostgreSQL {{runat:results/pg17/case7-1_RR_run1_20261203-170054.txt}} / TiDB {{runat:results/tidb/case7-1_RR_run1_20261203-171901.txt}}. 7-2: PostgreSQL {{runat:results/pg17/case7-2_RR_run1_20261203-170109.txt}} / TiDB {{runat:results/tidb/case7-2_RR_run1_20261203-172023.txt}} |
| Difference | Yes (the final value is the same, 90. The statement that raises the error differs) |
| Official docs | Not documented. `40001`, conflicts, retries and the behavior of concurrent updates are described neither on the compatibility page nor on the transactions page |
| Notes | The SQLSTATE is `40001` on both, and the message is the same, `could not serialize access due to concurrent update`. PostgreSQL returns it at the UPDATE of step 6. TiDB lets step 6 through with `UPDATE 1` and returns it at the COMMIT of step 8. B's update is not applied because the COMMIT fails, and no lost update happened |
| Reproduced | 7-1: {{same:results/tidb/case7-1_RR_run*.json :: 3}}. 7-2: {{same:results/tidb/case7-2_RR_run*.json :: 3}} |

7-1 PostgreSQL:

```text
{{steps:results/pg17/case7-1_RR_run1_20261203-170054.txt}}
```

7-1 TiDB:

```text
{{steps:results/tidb/case7-1_RR_run1_20261203-171901.txt}}
```

7-2 PostgreSQL:

```text
{{steps:results/pg17/case7-2_RR_run1_20261203-170109.txt}}
```

7-2 TiDB:

```text
{{steps:results/tidb/case7-2_RR_run1_20261203-172023.txt}}
```

### 7-b / 7-d: READ COMMITTED

| Item | Content |
|---|---|
| Case | 7-b (PostgreSQL), 7-d (TiDB) |
| Run at | 7-1: PostgreSQL {{runat:results/pg17/case7-1_RC_run1_20261203-170101.txt}} / TiDB {{runat:results/tidb/case7-1_RC_run1_20261203-171942.txt}}. 7-2: PostgreSQL {{runat:results/pg17/case7-2_RC_run1_20261203-170116.txt}} / TiDB {{runat:results/tidb/case7-2_RC_run1_20261203-172104.txt}} |
| Difference | None (80 for 7-1, 70 for 7-2) |
| Official docs | N/A |
| Notes | None |
| Reproduced | 7-1: {{same:results/tidb/case7-1_RC_run*.json :: 3}}. 7-2: {{same:results/tidb/case7-2_RC_run*.json :: 3}} |

7-1 PostgreSQL:

```text
{{steps:results/pg17/case7-1_RC_run1_20261203-170101.txt}}
```

7-1 TiDB:

```text
{{steps:results/tidb/case7-1_RC_run1_20261203-171942.txt}}
```

7-2 PostgreSQL:

```text
{{steps:results/pg17/case7-2_RC_run1_20261203-170116.txt}}
```

7-2 TiDB:

```text
{{steps:results/tidb/case7-2_RC_run1_20261203-172104.txt}}
```

---

## Case 8: the warning when SERIALIZABLE is requested in JDBC

| Item | Content |
|---|---|
| Case | Case 8 |
| Run at | PostgreSQL {{runat:results/pg17/case8_isowarn_20261203-171248.txt}} / TiDB {{runat:results/tidb/case8_isowarn_20261203-172206.txt}} |
| Driver | pgJDBC 42.7.15 (`java/lib/postgresql-42.7.15.jar`), OpenJDK 21.0.13.1 |
| Difference | Yes |
| Official docs | Documented specifically (a warning is returned). JDBC and `SQLWarning` are not mentioned |
| Notes | The warning is put on the Connection right after `setTransactionIsolation`. It is not on the Statement. `SHOW transaction_isolation` and `getTransactionIsolation()` both return REPEATABLE READ, so the driver does not keep the value SERIALIZABLE. An app that looks at `getWarnings()` or `getTransactionIsolation()` can notice the downgrade |
| Reproduced | {{same:results/tidb/case8_isowarn_*.txt :: 3}} |

The code run: `java/IsoWarn.java` (as in the brief)

```java
{{sql:java/IsoWarn.java}}
```

PostgreSQL:

```text
{{body:results/pg17/case8_isowarn_20261203-171248.txt}}
```

TiDB:

```text
{{body:results/tidb/case8_isowarn_20261203-172206.txt}}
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

Reproduced on TiDB: {{same:results/tidb/mr-forupdate_RR_run*.json :: 3}}

Reproduced on PostgreSQL: {{same:results/pg17/mr-forupdate_RR_run*.json :: 3}}

PostgreSQL (REPEATABLE READ):

```text
{{steps:results/pg17/mr-forupdate_RR_run1_20261203-172427.txt}}
```

TiDB (REPEATABLE READ):

```text
{{steps:results/tidb/mr-forupdate_RR_run1_20261203-172641.txt}}
```

PostgreSQL (READ COMMITTED):

```text
{{steps:results/pg17/mr-forupdate_RC_run1_20261203-172449.txt}}
```

TiDB (READ COMMITTED):

```text
{{steps:results/tidb/mr-forupdate_RC_run1_20261203-172722.txt}}
```

Reproduced on TiDB (READ COMMITTED): {{same:results/tidb/mr-forupdate_RC_run*.json :: 3}}

### When B commits without writing anything (`mr-forupdate-nowrite`)

Steps 1 to 6 are as above, and B commits right after step 4. On TiDB, COMMIT gave `40001` even without a write.

PostgreSQL:

```text
{{steps:results/pg17/mr-forupdate-nowrite_RR_run1_20261203-172834.txt}}
```

TiDB:

```text
{{steps:results/tidb/mr-forupdate-nowrite_RR_run1_20261203-172902.txt}}
```

Reproduced on TiDB: {{same:results/tidb/mr-forupdate-nowrite_RR_run*.json :: 3}}

### In the form of Case 6, when B updates only a row that A did not update (`case6-detail`)

Showing on_call, a re-read without locks, an UPDATE that takes bob off call, and COMMIT were added to the steps of Case 6. TiDB's B reads on_call = t for both alice and bob at steps 4 and 8, and the UPDATE of bob at step 9 also succeeds, but the COMMIT at step 10 gives `40001`. The final state is alice f, bob t, and one doctor stays on call.

B updated only bob's row, which A did not update. However, B's FOR UPDATE at step 4 returned both alice and bob, so bob is also among the rows B locked. What the COMMIT conflicted with cannot be told from the error message. "The row of alice that B locked conflicted with A's update" is a hypothesis and was not checked. The control experiments of round 2 will separate the causes.

PostgreSQL (REPEATABLE READ):

```text
{{steps:results/pg17/case6-detail_RR_run1_20261203-172344.txt}}
```

TiDB (REPEATABLE READ):

```text
{{steps:results/tidb/case6-detail_RR_run1_20261203-172518.txt}}
```

Reproduced on TiDB: {{same:results/tidb/case6-detail_RR_run*.json :: 3}}

In READ COMMITTED, on both, step 4 waits and then returns only bob, and at step 8 alice is seen as f. Step 9 of this scenario is an unconditional UPDATE that takes bob off call without looking at what B read, so B's COMMIT succeeds and both become false (nobody on call). This zero comes from how the scenario is written and is the same on both databases. An app that decides by the number it read would see the result of step 4 (one person) and not take bob off call. In round 2, this is rebuilt to branch on what was read.

PostgreSQL (READ COMMITTED):

```text
{{steps:results/pg17/case6-detail_RC_run1_20261203-172406.txt}}
```

TiDB (READ COMMITTED):

```text
{{steps:results/tidb/case6-detail_RC_run1_20261203-172600.txt}}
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
