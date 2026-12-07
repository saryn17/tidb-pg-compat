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
{{body:results/pg18/env_20261203-181402.txt}}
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
| `case1_smallint` | [case1_smallint_20261203-165931.txt](results/pg17/case1_smallint_20261203-165931.txt) | [case1_smallint_20261203-181404.txt](results/pg18/case1_smallint_20261203-181404.txt) | {{eq:results/pg17/case1_smallint_20261203-165931.txt|results/pg18/case1_smallint_20261203-181404.txt}} |
| `probe_smallint` | [probe_smallint_20261203-173036.txt](results/pg17/probe_smallint_20261203-173036.txt) | [probe_smallint_20261203-181406.txt](results/pg18/probe_smallint_20261203-181406.txt) | {{eq:results/pg17/probe_smallint_20261203-173036.txt|results/pg18/probe_smallint_20261203-181406.txt}} |
| `probe_smallint2` | [probe_smallint2_20261203-173052.txt](results/pg17/probe_smallint2_20261203-173052.txt) | [probe_smallint2_20261203-181407.txt](results/pg18/probe_smallint2_20261203-181407.txt) | {{eq:results/pg17/probe_smallint2_20261203-173052.txt|results/pg18/probe_smallint2_20261203-181407.txt}} |
| `case2_enum` | [case2_enum_20261203-165932.txt](results/pg17/case2_enum_20261203-165932.txt) | [case2_enum_20261203-181409.txt](results/pg18/case2_enum_20261203-181409.txt) | {{eq:results/pg17/case2_enum_20261203-165932.txt|results/pg18/case2_enum_20261203-181409.txt}} |
| `probe_droptype` | [probe_droptype_20261203-173239.txt](results/pg17/probe_droptype_20261203-173239.txt) | [probe_droptype_20261203-181411.txt](results/pg18/probe_droptype_20261203-181411.txt) | {{eq:results/pg17/probe_droptype_20261203-173239.txt|results/pg18/probe_droptype_20261203-181411.txt}} |
| `case4_serializable` | [case4_serializable_20261203-165934.txt](results/pg17/case4_serializable_20261203-165934.txt) | [case4_serializable_20261203-181415.txt](results/pg18/case4_serializable_20261203-181415.txt) | {{eq:results/pg17/case4_serializable_20261203-165934.txt|results/pg18/case4_serializable_20261203-181415.txt}} |
| `case8_isowarn` | [case8_isowarn_20261203-171248.txt](results/pg17/case8_isowarn_20261203-171248.txt) | [case8_isowarn_20261203-181552.txt](results/pg18/case8_isowarn_20261203-181552.txt) | {{eqj:results/pg17/case8_isowarn_20261203-171248.txt|results/pg18/case8_isowarn_20261203-181552.txt}} |
| `case5_S` | [case5_S_run1_20261203-170029.txt](results/pg17/case5_S_run1_20261203-170029.txt) | [case5_S_run1_20261203-181417.txt](results/pg18/case5_S_run1_20261203-181417.txt) | {{eq:results/pg17/case5_S_run1_20261203-170029.json|results/pg18/case5_S_run1_20261203-181417.json}} |
| `case5_RR` | [case5_RR_run1_20261203-170032.txt](results/pg17/case5_RR_run1_20261203-170032.txt) | [case5_RR_run1_20261203-181420.txt](results/pg18/case5_RR_run1_20261203-181420.txt) | {{eq:results/pg17/case5_RR_run1_20261203-170032.json|results/pg18/case5_RR_run1_20261203-181420.json}} |
| `case6_RR` | [case6_RR_run1_20261203-170039.txt](results/pg17/case6_RR_run1_20261203-170039.txt) | [case6_RR_run1_20261203-181428.txt](results/pg18/case6_RR_run1_20261203-181428.txt) | {{eq:results/pg17/case6_RR_run1_20261203-170039.json|results/pg18/case6_RR_run1_20261203-181428.json}} |
| `case6_RC` | [case6_RC_run1_20261203-170046.txt](results/pg17/case6_RC_run1_20261203-170046.txt) | [case6_RC_run1_20261203-181436.txt](results/pg18/case6_RC_run1_20261203-181436.txt) | {{eq:results/pg17/case6_RC_run1_20261203-170046.json|results/pg18/case6_RC_run1_20261203-181436.json}} |
| `case7-1_RR` | [case7-1_RR_run1_20261203-170054.txt](results/pg17/case7-1_RR_run1_20261203-170054.txt) | [case7-1_RR_run1_20261203-181444.txt](results/pg18/case7-1_RR_run1_20261203-181444.txt) | {{eq:results/pg17/case7-1_RR_run1_20261203-170054.json|results/pg18/case7-1_RR_run1_20261203-181444.json}} |
| `case7-1_RC` | [case7-1_RC_run1_20261203-170101.txt](results/pg17/case7-1_RC_run1_20261203-170101.txt) | [case7-1_RC_run1_20261203-181452.txt](results/pg18/case7-1_RC_run1_20261203-181452.txt) | {{eq:results/pg17/case7-1_RC_run1_20261203-170101.json|results/pg18/case7-1_RC_run1_20261203-181452.json}} |
| `case7-2_RR` | [case7-2_RR_run1_20261203-170109.txt](results/pg17/case7-2_RR_run1_20261203-170109.txt) | [case7-2_RR_run1_20261203-181501.txt](results/pg18/case7-2_RR_run1_20261203-181501.txt) | {{eq:results/pg17/case7-2_RR_run1_20261203-170109.json|results/pg18/case7-2_RR_run1_20261203-181501.json}} |
| `case7-2_RC` | [case7-2_RC_run1_20261203-170116.txt](results/pg17/case7-2_RC_run1_20261203-170116.txt) | [case7-2_RC_run1_20261203-181509.txt](results/pg18/case7-2_RC_run1_20261203-181509.txt) | {{eq:results/pg17/case7-2_RC_run1_20261203-170116.json|results/pg18/case7-2_RC_run1_20261203-181509.json}} |
| `case6-detail_RR` | [case6-detail_RR_run1_20261203-172344.txt](results/pg17/case6-detail_RR_run1_20261203-172344.txt) | [case6-detail_RR_run1_20261203-181517.txt](results/pg18/case6-detail_RR_run1_20261203-181517.txt) | {{eq:results/pg17/case6-detail_RR_run1_20261203-172344.json|results/pg18/case6-detail_RR_run1_20261203-181517.json}} |
| `case6-detail_RC` | [case6-detail_RC_run1_20261203-172406.txt](results/pg17/case6-detail_RC_run1_20261203-172406.txt) | [case6-detail_RC_run1_20261203-181525.txt](results/pg18/case6-detail_RC_run1_20261203-181525.txt) | {{eq:results/pg17/case6-detail_RC_run1_20261203-172406.json|results/pg18/case6-detail_RC_run1_20261203-181525.json}} |
| `mr-forupdate_RR` | [mr-forupdate_RR_run1_20261203-172427.txt](results/pg17/mr-forupdate_RR_run1_20261203-172427.txt) | [mr-forupdate_RR_run1_20261203-181533.txt](results/pg18/mr-forupdate_RR_run1_20261203-181533.txt) | {{eq:results/pg17/mr-forupdate_RR_run1_20261203-172427.json|results/pg18/mr-forupdate_RR_run1_20261203-181533.json}} |
| `mr-forupdate_RC` | [mr-forupdate_RC_run1_20261203-172449.txt](results/pg17/mr-forupdate_RC_run1_20261203-172449.txt) | [mr-forupdate_RC_run1_20261203-181541.txt](results/pg18/mr-forupdate_RC_run1_20261203-181541.txt) | {{eq:results/pg17/mr-forupdate_RC_run1_20261203-172449.json|results/pg18/mr-forupdate_RC_run1_20261203-181541.json}} |
| `mr-forupdate-nowrite_RR` | [mr-forupdate-nowrite_RR_run1_20261203-172834.txt](results/pg17/mr-forupdate-nowrite_RR_run1_20261203-172834.txt) | [mr-forupdate-nowrite_RR_run1_20261203-181549.txt](results/pg18/mr-forupdate-nowrite_RR_run1_20261203-181549.txt) | {{eq:results/pg17/mr-forupdate-nowrite_RR_run1_20261203-172834.json|results/pg18/mr-forupdate-nowrite_RR_run1_20261203-181549.json}} |
| `case3_check` | [case3_check_20261203-165933.txt](results/pg17/case3_check_20261203-165933.txt) | [case3_check_20261203-181413.txt](results/pg18/case3_check_20261203-181413.txt) | Different (below) |

In Case 3, PostgreSQL 18 records NOT NULL as a constraint. `pg_constraint` gets a row `products_id_not_null` (contype `n`, definition `NOT NULL id`), and the names of the NOT NULL rows in `information_schema` change from `2200_..._not_null` to the form `products_id_not_null`. TiDB has a row with the same name in `pg_constraint` (definition `NOT NULL`), but does not list NOT NULL rows in `information_schema`. TiDB's output for Case 3 is under Case 3 in [RESULTS.md](RESULTS.md).

PostgreSQL 18.7 ([case3_check_20261203-181413.txt](results/pg18/case3_check_20261203-181413.txt)):

```text
{{body:results/pg18/case3_check_20261203-181413.txt}}
```

---

## P0-2: all error fields

### `java/ErrFields.java`

For each SQLSTATE an app branches on, every item of pgJDBC's `getServerErrorMessage()` was printed.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/errfields_20261203-181824.txt}} / PostgreSQL 18 {{runat:results/pg18/errfields_20261203-181830.txt}} / TiDB {{runat:results/tidb/errfields_20261203-181908.txt}} |
| What was run | [java/ErrFields.java](java/ErrFields.java) |
| Reproduced on TiDB | {{same:results/tidb/errfields_2*.txt :: 3}} |
| PostgreSQL 18 | The only differences from PostgreSQL 17 are the source line numbers and function names (for a NOT NULL violation, `ExecConstraints` becomes `ReportNotNullViolationError`) and the process and transaction numbers in the deadlock DETAIL (not checked by script; compared by eye). Log: [errfields_20261203-181830.txt](results/pg18/errfields_20261203-181830.txt) |

PostgreSQL 17 ([errfields_20261203-181824.txt](results/pg17/errfields_20261203-181824.txt)):

```text
{{body:results/pg17/errfields_20261203-181824.txt}}
```

TiDB ([errfields_20261203-181908.txt](results/tidb/errfields_20261203-181908.txt)):

```text
{{body:results/tidb/errfields_20261203-181908.txt}}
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
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-c7-returning_RR_run1_20261203-182328.txt}} / TiDB {{runat:results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's UPDATE (step 6) waits for A, then gives `40001`. On TiDB, step 6 waits for A, then gives `UPDATE 1`, and `RETURNING` is 80 (100 from the snapshot minus 20, not the 90 that A committed). The SELECT at step 9 is also 80. `40001` at COMMIT. The final value is 90 on both |
| Reproduced on TiDB | {{same:results/tidb/r2-c7-returning_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-c7-returning_RR_run1_20261203-182328.json|results/pg18/r2-c7-returning_RR_run1_20261203-182834.json}} |

PostgreSQL 17 ([r2-c7-returning_RR_run1_20261203-182328.txt](results/pg17/r2-c7-returning_RR_run1_20261203-182328.txt)):

```text
{{steps:results/pg17/r2-c7-returning_RR_run1_20261203-182328.txt}}
```

TiDB ([r2-c7-returning_RR_run1_20261203-182844.txt](results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt)):

```text
{{steps:results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-c7-returning_RC_run1_20261203-182335.txt}} / TiDB {{runat:results/tidb/r2-c7-returning_RC_run1_20261203-182934.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-c7-returning_RC_run1_20261203-182335.json|results/tidb/r2-c7-returning_RC_run1_20261203-182934.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-c7-returning_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-c7-returning_RC_run1_20261203-182335.json|results/pg18/r2-c7-returning_RC_run1_20261203-182842.json}} |

TiDB ([r2-c7-returning_RC_run1_20261203-182934.txt](results/tidb/r2-c7-returning_RC_run1_20261203-182934.txt); PostgreSQL 17: [r2-c7-returning_RC_run1_20261203-182335.txt](results/pg17/r2-c7-returning_RC_run1_20261203-182335.txt)):

```text
{{steps:results/tidb/r2-c7-returning_RC_run1_20261203-182934.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt}}
```

### `r2-mr-returning`

`RETURNING` was added to B's UPDATE in round 1's minimal repro `mr-forupdate`, followed by a SELECT.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-mr-returning_RR_run1_20261203-182343.txt}} / TiDB {{runat:results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's `FOR UPDATE` (step 4) waits for A, then gives `40001`. On TiDB, step 4 waits for A, then returns `(1, 0)`, the SELECT at step 7 is also 0, the UPDATE at step 8 gives `UPDATE 1` with `RETURNING` 10, and step 9 is 10. `40001` at COMMIT. The final value is 1 on both |
| Reproduced on TiDB | {{same:results/tidb/r2-mr-returning_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-mr-returning_RR_run1_20261203-182343.json|results/pg18/r2-mr-returning_RR_run1_20261203-182851.json}} |

PostgreSQL 17 ([r2-mr-returning_RR_run1_20261203-182343.txt](results/pg17/r2-mr-returning_RR_run1_20261203-182343.txt)):

```text
{{steps:results/pg17/r2-mr-returning_RR_run1_20261203-182343.txt}}
```

TiDB ([r2-mr-returning_RR_run1_20261203-183025.txt](results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt)):

```text
{{steps:results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-mr-returning_RC_run1_20261203-182351.txt}} / TiDB {{runat:results/tidb/r2-mr-returning_RC_run1_20261203-183117.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-mr-returning_RC_run1_20261203-182351.json|results/tidb/r2-mr-returning_RC_run1_20261203-183117.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-mr-returning_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-mr-returning_RC_run1_20261203-182351.json|results/pg18/r2-mr-returning_RC_run1_20261203-182859.json}} |

TiDB ([r2-mr-returning_RC_run1_20261203-183117.txt](results/tidb/r2-mr-returning_RC_run1_20261203-183117.txt); PostgreSQL 17: [r2-mr-returning_RC_run1_20261203-182351.txt](results/pg17/r2-mr-returning_RC_run1_20261203-182351.txt)):

```text
{{steps:results/tidb/r2-mr-returning_RC_run1_20261203-183117.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt}}
```

### Control experiments (3.2)

The round 1 hypothesis (TiDB turns lock conflicts in REPEATABLE READ into 40001 at COMMIT) was tested by changing one condition at a time. Experiments with a third session C were added to the control experiments that review 2 proposed.

### `r2-cx-plain`

B reads with a plain SELECT instead of `FOR UPDATE`, then updates the same row.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-plain_RR_run1_20261203-182354.txt}} / TiDB {{runat:results/tidb/r2-cx-plain_RR_run1_20261203-183205.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, the UPDATE at step 8 gives `40001`. On TiDB, step 8 gives `UPDATE 1` (`RETURNING` is 10), and COMMIT gives `40001`. The final value is 1 on both |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-plain_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-plain_RR_run1_20261203-182354.json|results/pg18/r2-cx-plain_RR_run1_20261203-182902.json}} |

PostgreSQL 17 ([r2-cx-plain_RR_run1_20261203-182354.txt](results/pg17/r2-cx-plain_RR_run1_20261203-182354.txt)):

```text
{{steps:results/pg17/r2-cx-plain_RR_run1_20261203-182354.txt}}
```

TiDB ([r2-cx-plain_RR_run1_20261203-183205.txt](results/tidb/r2-cx-plain_RR_run1_20261203-183205.txt)):

```text
{{steps:results/tidb/r2-cx-plain_RR_run1_20261203-183205.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-plain_RC_run1_20261203-182357.txt}} / TiDB {{runat:results/tidb/r2-cx-plain_RC_run1_20261203-183243.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-plain_RC_run1_20261203-182357.json|results/tidb/r2-cx-plain_RC_run1_20261203-183243.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-plain_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-plain_RC_run1_20261203-182357.json|results/pg18/r2-cx-plain_RC_run1_20261203-182905.json}} |

TiDB ([r2-cx-plain_RC_run1_20261203-183243.txt](results/tidb/r2-cx-plain_RC_run1_20261203-183243.txt); PostgreSQL 17: [r2-cx-plain_RC_run1_20261203-182357.txt](results/pg17/r2-cx-plain_RC_run1_20261203-182357.txt)):

```text
{{steps:results/tidb/r2-cx-plain_RC_run1_20261203-183243.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-plain_RR_run1_20261203-183205.txt}}
```

### `r2-cx-plain-nowrite`

B reads with a plain SELECT and commits without writing anything.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-plain-nowrite_RR_run1_20261203-182400.txt}} / TiDB {{runat:results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-plain-nowrite_RR_run1_20261203-182400.json|results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-plain-nowrite_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-plain-nowrite_RR_run1_20261203-182400.json|results/pg18/r2-cx-plain-nowrite_RR_run1_20261203-182908.json}} |

TiDB ([r2-cx-plain-nowrite_RR_run1_20261203-183318.txt](results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt); PostgreSQL 17: [r2-cx-plain-nowrite_RR_run1_20261203-182400.txt](results/pg17/r2-cx-plain-nowrite_RR_run1_20261203-182400.txt)):

```text
{{steps:results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-plain-nowrite_RC_run1_20261203-182403.txt}} / TiDB {{runat:results/tidb/r2-cx-plain-nowrite_RC_run1_20261203-183351.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-plain-nowrite_RC_run1_20261203-182403.json|results/tidb/r2-cx-plain-nowrite_RC_run1_20261203-183351.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-plain-nowrite_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-plain-nowrite_RC_run1_20261203-182403.json|results/pg18/r2-cx-plain-nowrite_RC_run1_20261203-182911.json}} |

TiDB ([r2-cx-plain-nowrite_RC_run1_20261203-183351.txt](results/tidb/r2-cx-plain-nowrite_RC_run1_20261203-183351.txt); PostgreSQL 17: [r2-cx-plain-nowrite_RC_run1_20261203-182403.txt](results/pg17/r2-cx-plain-nowrite_RC_run1_20261203-182403.txt)):

```text
{{steps:results/tidb/r2-cx-plain-nowrite_RC_run1_20261203-183351.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt}}
```

### `r2-cx-rollback`

A does ROLLBACK instead of COMMIT.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-rollback_RR_run1_20261203-182411.txt}} / TiDB {{runat:results/tidb/r2-cx-rollback_RR_run1_20261203-183428.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-rollback_RR_run1_20261203-182411.json|results/tidb/r2-cx-rollback_RR_run1_20261203-183428.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-rollback_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-rollback_RR_run1_20261203-182411.json|results/pg18/r2-cx-rollback_RR_run1_20261203-182919.json}} |

TiDB ([r2-cx-rollback_RR_run1_20261203-183428.txt](results/tidb/r2-cx-rollback_RR_run1_20261203-183428.txt); PostgreSQL 17: [r2-cx-rollback_RR_run1_20261203-182411.txt](results/pg17/r2-cx-rollback_RR_run1_20261203-182411.txt)):

```text
{{steps:results/tidb/r2-cx-rollback_RR_run1_20261203-183428.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-rollback_RC_run1_20261203-182419.txt}} / TiDB {{runat:results/tidb/r2-cx-rollback_RC_run1_20261203-183519.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-rollback_RC_run1_20261203-182419.json|results/tidb/r2-cx-rollback_RC_run1_20261203-183519.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-rollback_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-rollback_RC_run1_20261203-182419.json|results/pg18/r2-cx-rollback_RC_run1_20261203-182928.json}} |

TiDB ([r2-cx-rollback_RC_run1_20261203-183519.txt](results/tidb/r2-cx-rollback_RC_run1_20261203-183519.txt); PostgreSQL 17: [r2-cx-rollback_RC_run1_20261203-182419.txt](results/pg17/r2-cx-rollback_RC_run1_20261203-182419.txt)):

```text
{{steps:results/tidb/r2-cx-rollback_RC_run1_20261203-183519.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-rollback_RR_run1_20261203-183428.txt}}
```

### `r2-cx-lockonly`

A only locks the row with `FOR UPDATE` and commits without changing it. B waits, then updates the same row.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-lockonly_RR_run1_20261203-182427.txt}} / TiDB {{runat:results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt}} |
| PostgreSQL 17 vs TiDB | On both, B's `FOR UPDATE` waits for A and then returns `(1, 0)`, and the UPDATE gives `UPDATE 1` (`RETURNING` 10). On PostgreSQL, COMMIT succeeds and the final value is 10. On TiDB, COMMIT gives `40001` and the final value is 0. A wrote nothing, so on PostgreSQL there is no conflict |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-lockonly_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-lockonly_RR_run1_20261203-182427.json|results/pg18/r2-cx-lockonly_RR_run1_20261203-182936.json}} |

PostgreSQL 17 ([r2-cx-lockonly_RR_run1_20261203-182427.txt](results/pg17/r2-cx-lockonly_RR_run1_20261203-182427.txt)):

```text
{{steps:results/pg17/r2-cx-lockonly_RR_run1_20261203-182427.txt}}
```

TiDB ([r2-cx-lockonly_RR_run1_20261203-183608.txt](results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt)):

```text
{{steps:results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-lockonly_RC_run1_20261203-182435.txt}} / TiDB {{runat:results/tidb/r2-cx-lockonly_RC_run1_20261203-183655.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-lockonly_RC_run1_20261203-182435.json|results/tidb/r2-cx-lockonly_RC_run1_20261203-183655.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-lockonly_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-lockonly_RC_run1_20261203-182435.json|results/pg18/r2-cx-lockonly_RC_run1_20261203-182944.json}} |

TiDB ([r2-cx-lockonly_RC_run1_20261203-183655.txt](results/tidb/r2-cx-lockonly_RC_run1_20261203-183655.txt); PostgreSQL 17: [r2-cx-lockonly_RC_run1_20261203-182435.txt](results/pg17/r2-cx-lockonly_RC_run1_20261203-182435.txt)):

```text
{{steps:results/tidb/r2-cx-lockonly_RC_run1_20261203-183655.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt}}
```

### `r2-cx-after-commit`

A changes the row and commits after B's BEGIN but before B's first statement. This checks that the snapshot is taken at the first statement, not at BEGIN.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-after-commit_RR_run1_20261203-182438.txt}} / TiDB {{runat:results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-after-commit_RR_run1_20261203-182438.json|results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-after-commit_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-after-commit_RR_run1_20261203-182438.json|results/pg18/r2-cx-after-commit_RR_run1_20261203-182947.json}} |

TiDB ([r2-cx-after-commit_RR_run1_20261203-183741.txt](results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.txt); PostgreSQL 17: [r2-cx-after-commit_RR_run1_20261203-182438.txt](results/pg17/r2-cx-after-commit_RR_run1_20261203-182438.txt)):

```text
{{steps:results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-after-commit_RC_run1_20261203-182441.txt}} / TiDB {{runat:results/tidb/r2-cx-after-commit_RC_run1_20261203-183819.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-after-commit_RC_run1_20261203-182441.json|results/tidb/r2-cx-after-commit_RC_run1_20261203-183819.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-after-commit_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-after-commit_RC_run1_20261203-182441.json|results/pg18/r2-cx-after-commit_RC_run1_20261203-182950.json}} |

TiDB ([r2-cx-after-commit_RC_run1_20261203-183819.txt](results/tidb/r2-cx-after-commit_RC_run1_20261203-183819.txt); PostgreSQL 17: [r2-cx-after-commit_RC_run1_20261203-182441.txt](results/pg17/r2-cx-after-commit_RC_run1_20261203-182441.txt)):

```text
{{steps:results/tidb/r2-cx-after-commit_RC_run1_20261203-183819.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.txt}}
```

### `r2-cx-after-commit-plain`

B's first statement in `r2-cx-after-commit`, changed to a plain SELECT.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-after-commit-plain_RR_run1_20261203-182445.txt}} / TiDB {{runat:results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-after-commit-plain_RR_run1_20261203-182445.json|results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-after-commit-plain_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-after-commit-plain_RR_run1_20261203-182445.json|results/pg18/r2-cx-after-commit-plain_RR_run1_20261203-182953.json}} |

TiDB ([r2-cx-after-commit-plain_RR_run1_20261203-183849.txt](results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.txt); PostgreSQL 17: [r2-cx-after-commit-plain_RR_run1_20261203-182445.txt](results/pg17/r2-cx-after-commit-plain_RR_run1_20261203-182445.txt)):

```text
{{steps:results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-after-commit-plain_RC_run1_20261203-182447.txt}} / TiDB {{runat:results/tidb/r2-cx-after-commit-plain_RC_run1_20261203-183919.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-after-commit-plain_RC_run1_20261203-182447.json|results/tidb/r2-cx-after-commit-plain_RC_run1_20261203-183919.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-after-commit-plain_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-after-commit-plain_RC_run1_20261203-182447.json|results/pg18/r2-cx-after-commit-plain_RC_run1_20261203-182956.json}} |

TiDB ([r2-cx-after-commit-plain_RC_run1_20261203-183919.txt](results/tidb/r2-cx-after-commit-plain_RC_run1_20261203-183919.txt); PostgreSQL 17: [r2-cx-after-commit-plain_RC_run1_20261203-182447.txt](results/pg17/r2-cx-after-commit-plain_RC_run1_20261203-182447.txt)):

```text
{{steps:results/tidb/r2-cx-after-commit-plain_RC_run1_20261203-183919.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.txt}}
```

### `r2-cx-c-lock`

A third session C's UPDATE checks whether B still holds the row lock after B's `FOR UPDATE` returns.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.txt}} / TiDB {{runat:results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's `FOR UPDATE` (step 4) gives `40001`, so C's UPDATE does not wait. On TiDB, step 4 returns `(1, 0)`, and C's UPDATE (step 7) waited until B's COMMIT. B's COMMIT gives `40001`. The final value is 101 on both |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-c-lock_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.json|results/pg18/r2-cx-c-lock_RR_run1_20261203-183005.json}} |

PostgreSQL 17 ([r2-cx-c-lock_RR_run1_20261203-182456.txt](results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.txt)):

```text
{{steps:results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.txt}}
```

TiDB ([r2-cx-c-lock_RR_run1_20261203-183958.txt](results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt)):

```text
{{steps:results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-c-lock_RC_run1_20261203-182509.txt}} / TiDB {{runat:results/tidb/r2-cx-c-lock_RC_run1_20261203-184100.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-c-lock_RC_run1_20261203-182509.json|results/tidb/r2-cx-c-lock_RC_run1_20261203-184100.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-c-lock_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-c-lock_RC_run1_20261203-182509.json|results/pg18/r2-cx-c-lock_RC_run1_20261203-183019.json}} |

TiDB ([r2-cx-c-lock_RC_run1_20261203-184100.txt](results/tidb/r2-cx-c-lock_RC_run1_20261203-184100.txt); PostgreSQL 17: [r2-cx-c-lock_RC_run1_20261203-182509.txt](results/pg17/r2-cx-c-lock_RC_run1_20261203-182509.txt)):

```text
{{steps:results/tidb/r2-cx-c-lock_RC_run1_20261203-184100.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt}}
```

### `r2-cx-lock-other`

A control experiment for the Case 6 hypothesis. B locks only bob, A changes alice and commits, and B updates bob and commits.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-lock-other_RR_run1_20261203-182512.txt}} / TiDB {{runat:results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-lock-other_RR_run1_20261203-182512.json|results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-lock-other_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-lock-other_RR_run1_20261203-182512.json|results/pg18/r2-cx-lock-other_RR_run1_20261203-183022.json}} |

TiDB ([r2-cx-lock-other_RR_run1_20261203-184151.txt](results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.txt); PostgreSQL 17: [r2-cx-lock-other_RR_run1_20261203-182512.txt](results/pg17/r2-cx-lock-other_RR_run1_20261203-182512.txt)):

```text
{{steps:results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-lock-other_RC_run1_20261203-182515.txt}} / TiDB {{runat:results/tidb/r2-cx-lock-other_RC_run1_20261203-184224.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-lock-other_RC_run1_20261203-182515.json|results/tidb/r2-cx-lock-other_RC_run1_20261203-184224.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-lock-other_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-lock-other_RC_run1_20261203-182515.json|results/pg18/r2-cx-lock-other_RC_run1_20261203-183025.json}} |

TiDB ([r2-cx-lock-other_RC_run1_20261203-184224.txt](results/tidb/r2-cx-lock-other_RC_run1_20261203-184224.txt); PostgreSQL 17: [r2-cx-lock-other_RC_run1_20261203-182515.txt](results/pg17/r2-cx-lock-other_RC_run1_20261203-182515.txt)):

```text
{{steps:results/tidb/r2-cx-lock-other_RC_run1_20261203-184224.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.txt}}
```

### `r2-cx-lock-changed`

A direct test of the Case 6 hypothesis. After A changes alice and commits, B reads alice with `FOR UPDATE` (no wait). B commits without writing anything.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-lock-changed_RR_run1_20261203-182518.txt}} / TiDB {{runat:results/tidb/r2-cx-lock-changed_RR_run1_20261203-184258.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, the `FOR UPDATE` at step 6 gives `40001`. On TiDB, step 6 returns alice's old value (`t`), and COMMIT gives `40001` |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-lock-changed_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-lock-changed_RR_run1_20261203-182518.json|results/pg18/r2-cx-lock-changed_RR_run1_20261203-183028.json}} |

PostgreSQL 17 ([r2-cx-lock-changed_RR_run1_20261203-182518.txt](results/pg17/r2-cx-lock-changed_RR_run1_20261203-182518.txt)):

```text
{{steps:results/pg17/r2-cx-lock-changed_RR_run1_20261203-182518.txt}}
```

TiDB ([r2-cx-lock-changed_RR_run1_20261203-184258.txt](results/tidb/r2-cx-lock-changed_RR_run1_20261203-184258.txt)):

```text
{{steps:results/tidb/r2-cx-lock-changed_RR_run1_20261203-184258.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-lock-changed_RC_run1_20261203-182522.txt}} / TiDB {{runat:results/tidb/r2-cx-lock-changed_RC_run1_20261203-184331.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-lock-changed_RC_run1_20261203-182522.json|results/tidb/r2-cx-lock-changed_RC_run1_20261203-184331.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-lock-changed_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-lock-changed_RC_run1_20261203-182522.json|results/pg18/r2-cx-lock-changed_RC_run1_20261203-183031.json}} |

TiDB ([r2-cx-lock-changed_RC_run1_20261203-184331.txt](results/tidb/r2-cx-lock-changed_RC_run1_20261203-184331.txt); PostgreSQL 17: [r2-cx-lock-changed_RC_run1_20261203-182522.txt](results/pg17/r2-cx-lock-changed_RC_run1_20261203-182522.txt)):

```text
{{steps:results/tidb/r2-cx-lock-changed_RC_run1_20261203-184331.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-lock-changed_RR_run1_20261203-184258.txt}}
```

### Lock kinds, NOWAIT, SKIP LOCKED (3.2)

In `r2-lockwait-*`, B reads `WHERE v = 0` with a lock while A has changed the row and not yet committed (a form with a wait). In `r2-lockchanged-*`, A changes the row and commits after B has taken its snapshot, and then B reads with a lock (a form without a wait).

### `r2-lockwait-update`

B uses `FOR UPDATE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-update_RR_run1_20261203-182529.txt}} / TiDB {{runat:results/tidb/r2-lockwait-update_RR_run1_20261203-184410.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, step 4 waits for A, then gives `40001`. On TiDB, step 4 waits for A, then returns `(1, 0)`, the UPDATE at step 8 gives `UPDATE 1`, and COMMIT gives `40001` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-update_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-update_RR_run1_20261203-182529.json|results/pg18/r2-lockwait-update_RR_run1_20261203-183040.json}} |

PostgreSQL 17 ([r2-lockwait-update_RR_run1_20261203-182529.txt](results/pg17/r2-lockwait-update_RR_run1_20261203-182529.txt)):

```text
{{steps:results/pg17/r2-lockwait-update_RR_run1_20261203-182529.txt}}
```

TiDB ([r2-lockwait-update_RR_run1_20261203-184410.txt](results/tidb/r2-lockwait-update_RR_run1_20261203-184410.txt)):

```text
{{steps:results/tidb/r2-lockwait-update_RR_run1_20261203-184410.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-update_RC_run1_20261203-182538.txt}} / TiDB {{runat:results/tidb/r2-lockwait-update_RC_run1_20261203-184458.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockwait-update_RC_run1_20261203-182538.json|results/tidb/r2-lockwait-update_RC_run1_20261203-184458.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-update_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-update_RC_run1_20261203-182538.json|results/pg18/r2-lockwait-update_RC_run1_20261203-183048.json}} |

TiDB ([r2-lockwait-update_RC_run1_20261203-184458.txt](results/tidb/r2-lockwait-update_RC_run1_20261203-184458.txt); PostgreSQL 17: [r2-lockwait-update_RC_run1_20261203-182538.txt](results/pg17/r2-lockwait-update_RC_run1_20261203-182538.txt)):

```text
{{steps:results/tidb/r2-lockwait-update_RC_run1_20261203-184458.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockwait-update_RR_run1_20261203-184410.txt}}
```

### `r2-lockwait-nokey`

B uses `FOR NO KEY UPDATE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-nokey_RR_run1_20261203-182546.txt}} / TiDB {{runat:results/tidb/r2-lockwait-nokey_RR_run1_20261203-184545.txt}} |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockwait-update`. PostgreSQL gives `40001` at step 4. On TiDB, step 4 gives `(1, 0)`, and COMMIT gives `40001` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-nokey_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-nokey_RR_run1_20261203-182546.json|results/pg18/r2-lockwait-nokey_RR_run1_20261203-183056.json}} |

PostgreSQL 17 ([r2-lockwait-nokey_RR_run1_20261203-182546.txt](results/pg17/r2-lockwait-nokey_RR_run1_20261203-182546.txt)):

```text
{{steps:results/pg17/r2-lockwait-nokey_RR_run1_20261203-182546.txt}}
```

TiDB ([r2-lockwait-nokey_RR_run1_20261203-184545.txt](results/tidb/r2-lockwait-nokey_RR_run1_20261203-184545.txt)):

```text
{{steps:results/tidb/r2-lockwait-nokey_RR_run1_20261203-184545.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-nokey_RC_run1_20261203-182554.txt}} / TiDB {{runat:results/tidb/r2-lockwait-nokey_RC_run1_20261203-184633.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockwait-nokey_RC_run1_20261203-182554.json|results/tidb/r2-lockwait-nokey_RC_run1_20261203-184633.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-nokey_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-nokey_RC_run1_20261203-182554.json|results/pg18/r2-lockwait-nokey_RC_run1_20261203-183104.json}} |

TiDB ([r2-lockwait-nokey_RC_run1_20261203-184633.txt](results/tidb/r2-lockwait-nokey_RC_run1_20261203-184633.txt); PostgreSQL 17: [r2-lockwait-nokey_RC_run1_20261203-182554.txt](results/pg17/r2-lockwait-nokey_RC_run1_20261203-182554.txt)):

```text
{{steps:results/tidb/r2-lockwait-nokey_RC_run1_20261203-184633.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockwait-nokey_RR_run1_20261203-184545.txt}}
```

### `r2-lockwait-share`

B uses `FOR SHARE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-share_RR_run1_20261203-182602.txt}} / TiDB {{runat:results/tidb/r2-lockwait-share_RR_run1_20261203-184721.txt}} |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockwait-update`. PostgreSQL gives `40001` at step 4. On TiDB, step 4 gives `(1, 0)`, and COMMIT gives `40001` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-share_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-share_RR_run1_20261203-182602.json|results/pg18/r2-lockwait-share_RR_run1_20261203-183112.json}} |

PostgreSQL 17 ([r2-lockwait-share_RR_run1_20261203-182602.txt](results/pg17/r2-lockwait-share_RR_run1_20261203-182602.txt)):

```text
{{steps:results/pg17/r2-lockwait-share_RR_run1_20261203-182602.txt}}
```

TiDB ([r2-lockwait-share_RR_run1_20261203-184721.txt](results/tidb/r2-lockwait-share_RR_run1_20261203-184721.txt)):

```text
{{steps:results/tidb/r2-lockwait-share_RR_run1_20261203-184721.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-share_RC_run1_20261203-182610.txt}} / TiDB {{runat:results/tidb/r2-lockwait-share_RC_run1_20261203-184809.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockwait-share_RC_run1_20261203-182610.json|results/tidb/r2-lockwait-share_RC_run1_20261203-184809.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-share_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-share_RC_run1_20261203-182610.json|results/pg18/r2-lockwait-share_RC_run1_20261203-183120.json}} |

TiDB ([r2-lockwait-share_RC_run1_20261203-184809.txt](results/tidb/r2-lockwait-share_RC_run1_20261203-184809.txt); PostgreSQL 17: [r2-lockwait-share_RC_run1_20261203-182610.txt](results/pg17/r2-lockwait-share_RC_run1_20261203-182610.txt)):

```text
{{steps:results/tidb/r2-lockwait-share_RC_run1_20261203-184809.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockwait-share_RR_run1_20261203-184721.txt}}
```

### `r2-lockwait-keyshare`

B uses `FOR KEY SHARE`. On PostgreSQL, an UPDATE of a non-key column does not conflict with `FOR KEY SHARE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-keyshare_RR_run1_20261203-182613.txt}} / TiDB {{runat:results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, step 4 returns `(1, 0)` without waiting, and the UPDATE at step 8 gives `40001`. On TiDB, step 4 waits for A, then returns `(1, 0)`, step 8 gives `UPDATE 1`, and COMMIT gives `40001` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-keyshare_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-keyshare_RR_run1_20261203-182613.json|results/pg18/r2-lockwait-keyshare_RR_run1_20261203-183123.json}} |

PostgreSQL 17 ([r2-lockwait-keyshare_RR_run1_20261203-182613.txt](results/pg17/r2-lockwait-keyshare_RR_run1_20261203-182613.txt)):

```text
{{steps:results/pg17/r2-lockwait-keyshare_RR_run1_20261203-182613.txt}}
```

TiDB ([r2-lockwait-keyshare_RR_run1_20261203-184900.txt](results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt)):

```text
{{steps:results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-keyshare_RC_run1_20261203-182616.txt}} / TiDB {{runat:results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, step 4 returns `(1, 0)` without waiting. On TiDB, step 4 waits for A, and after A's COMMIT it evaluates the WHERE on the new value and returns 0 rows. The final value is 11 on both |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-keyshare_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-keyshare_RC_run1_20261203-182616.json|results/pg18/r2-lockwait-keyshare_RC_run1_20261203-183126.json}} |

PostgreSQL 17 ([r2-lockwait-keyshare_RC_run1_20261203-182616.txt](results/pg17/r2-lockwait-keyshare_RC_run1_20261203-182616.txt)):

```text
{{steps:results/pg17/r2-lockwait-keyshare_RC_run1_20261203-182616.txt}}
```

TiDB ([r2-lockwait-keyshare_RC_run1_20261203-184949.txt](results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt)):

```text
{{steps:results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt}}
```

### `r2-lockchanged-update`

B uses `FOR UPDATE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-update_RR_run1_20261203-182619.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-update_RR_run1_20261203-185031.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, step 4 gives `40001`. On TiDB, step 4 returns the old value `(1, 0)`, and COMMIT (step 6) gives `40001` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-update_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-update_RR_run1_20261203-182619.json|results/pg18/r2-lockchanged-update_RR_run1_20261203-183130.json}} |

PostgreSQL 17 ([r2-lockchanged-update_RR_run1_20261203-182619.txt](results/pg17/r2-lockchanged-update_RR_run1_20261203-182619.txt)):

```text
{{steps:results/pg17/r2-lockchanged-update_RR_run1_20261203-182619.txt}}
```

TiDB ([r2-lockchanged-update_RR_run1_20261203-185031.txt](results/tidb/r2-lockchanged-update_RR_run1_20261203-185031.txt)):

```text
{{steps:results/tidb/r2-lockchanged-update_RR_run1_20261203-185031.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-update_RC_run1_20261203-182622.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-update_RC_run1_20261203-185104.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockchanged-update_RC_run1_20261203-182622.json|results/tidb/r2-lockchanged-update_RC_run1_20261203-185104.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-update_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-update_RC_run1_20261203-182622.json|results/pg18/r2-lockchanged-update_RC_run1_20261203-183133.json}} |

TiDB ([r2-lockchanged-update_RC_run1_20261203-185104.txt](results/tidb/r2-lockchanged-update_RC_run1_20261203-185104.txt); PostgreSQL 17: [r2-lockchanged-update_RC_run1_20261203-182622.txt](results/pg17/r2-lockchanged-update_RC_run1_20261203-182622.txt)):

```text
{{steps:results/tidb/r2-lockchanged-update_RC_run1_20261203-185104.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockchanged-update_RR_run1_20261203-185031.txt}}
```

### `r2-lockchanged-nokey`

B uses `FOR NO KEY UPDATE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-nokey_RR_run1_20261203-182626.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt}} |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockchanged-update` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-nokey_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-nokey_RR_run1_20261203-182626.json|results/pg18/r2-lockchanged-nokey_RR_run1_20261203-183136.json}} |

PostgreSQL 17 ([r2-lockchanged-nokey_RR_run1_20261203-182626.txt](results/pg17/r2-lockchanged-nokey_RR_run1_20261203-182626.txt)):

```text
{{steps:results/pg17/r2-lockchanged-nokey_RR_run1_20261203-182626.txt}}
```

TiDB ([r2-lockchanged-nokey_RR_run1_20261203-185138.txt](results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt)):

```text
{{steps:results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-nokey_RC_run1_20261203-182629.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-nokey_RC_run1_20261203-185212.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockchanged-nokey_RC_run1_20261203-182629.json|results/tidb/r2-lockchanged-nokey_RC_run1_20261203-185212.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-nokey_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-nokey_RC_run1_20261203-182629.json|results/pg18/r2-lockchanged-nokey_RC_run1_20261203-183139.json}} |

TiDB ([r2-lockchanged-nokey_RC_run1_20261203-185212.txt](results/tidb/r2-lockchanged-nokey_RC_run1_20261203-185212.txt); PostgreSQL 17: [r2-lockchanged-nokey_RC_run1_20261203-182629.txt](results/pg17/r2-lockchanged-nokey_RC_run1_20261203-182629.txt)):

```text
{{steps:results/tidb/r2-lockchanged-nokey_RC_run1_20261203-185212.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt}}
```

### `r2-lockchanged-share`

B uses `FOR SHARE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-share_RR_run1_20261203-182632.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-share_RR_run1_20261203-185245.txt}} |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockchanged-update` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-share_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-share_RR_run1_20261203-182632.json|results/pg18/r2-lockchanged-share_RR_run1_20261203-183142.json}} |

PostgreSQL 17 ([r2-lockchanged-share_RR_run1_20261203-182632.txt](results/pg17/r2-lockchanged-share_RR_run1_20261203-182632.txt)):

```text
{{steps:results/pg17/r2-lockchanged-share_RR_run1_20261203-182632.txt}}
```

TiDB ([r2-lockchanged-share_RR_run1_20261203-185245.txt](results/tidb/r2-lockchanged-share_RR_run1_20261203-185245.txt)):

```text
{{steps:results/tidb/r2-lockchanged-share_RR_run1_20261203-185245.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-share_RC_run1_20261203-182635.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-share_RC_run1_20261203-185317.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockchanged-share_RC_run1_20261203-182635.json|results/tidb/r2-lockchanged-share_RC_run1_20261203-185317.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-share_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-share_RC_run1_20261203-182635.json|results/pg18/r2-lockchanged-share_RC_run1_20261203-183145.json}} |

TiDB ([r2-lockchanged-share_RC_run1_20261203-185317.txt](results/tidb/r2-lockchanged-share_RC_run1_20261203-185317.txt); PostgreSQL 17: [r2-lockchanged-share_RC_run1_20261203-182635.txt](results/pg17/r2-lockchanged-share_RC_run1_20261203-182635.txt)):

```text
{{steps:results/tidb/r2-lockchanged-share_RC_run1_20261203-185317.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockchanged-share_RR_run1_20261203-185245.txt}}
```

### `r2-lockchanged-keyshare`

B uses `FOR KEY SHARE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-keyshare_RR_run1_20261203-182638.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt}} |
| PostgreSQL 17 vs TiDB | Step 4 returns `(1, 0)` on both. On PostgreSQL, COMMIT succeeds. On TiDB, COMMIT gives `40001` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-keyshare_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-keyshare_RR_run1_20261203-182638.json|results/pg18/r2-lockchanged-keyshare_RR_run1_20261203-183148.json}} |

PostgreSQL 17 ([r2-lockchanged-keyshare_RR_run1_20261203-182638.txt](results/pg17/r2-lockchanged-keyshare_RR_run1_20261203-182638.txt)):

```text
{{steps:results/pg17/r2-lockchanged-keyshare_RR_run1_20261203-182638.txt}}
```

TiDB ([r2-lockchanged-keyshare_RR_run1_20261203-185350.txt](results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt)):

```text
{{steps:results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-keyshare_RC_run1_20261203-182641.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-keyshare_RC_run1_20261203-185422.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockchanged-keyshare_RC_run1_20261203-182641.json|results/tidb/r2-lockchanged-keyshare_RC_run1_20261203-185422.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-keyshare_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-keyshare_RC_run1_20261203-182641.json|results/pg18/r2-lockchanged-keyshare_RC_run1_20261203-183151.json}} |

TiDB ([r2-lockchanged-keyshare_RC_run1_20261203-185422.txt](results/tidb/r2-lockchanged-keyshare_RC_run1_20261203-185422.txt); PostgreSQL 17: [r2-lockchanged-keyshare_RC_run1_20261203-182641.txt](results/pg17/r2-lockchanged-keyshare_RC_run1_20261203-182641.txt)):

```text
{{steps:results/tidb/r2-lockchanged-keyshare_RC_run1_20261203-185422.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt}}
```

### `r2-lockchanged-nowait`

B uses `FOR UPDATE NOWAIT`. A has already committed, so there is no lock wait.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-nowait_RR_run1_20261203-182644.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-nowait_RR_run1_20261203-185455.txt}} |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockchanged-update`. PostgreSQL gives `40001`, not `55P03` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-nowait_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-nowait_RR_run1_20261203-182644.json|results/pg18/r2-lockchanged-nowait_RR_run1_20261203-183154.json}} |

PostgreSQL 17 ([r2-lockchanged-nowait_RR_run1_20261203-182644.txt](results/pg17/r2-lockchanged-nowait_RR_run1_20261203-182644.txt)):

```text
{{steps:results/pg17/r2-lockchanged-nowait_RR_run1_20261203-182644.txt}}
```

TiDB ([r2-lockchanged-nowait_RR_run1_20261203-185455.txt](results/tidb/r2-lockchanged-nowait_RR_run1_20261203-185455.txt)):

```text
{{steps:results/tidb/r2-lockchanged-nowait_RR_run1_20261203-185455.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-nowait_RC_run1_20261203-182647.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-nowait_RC_run1_20261203-185527.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockchanged-nowait_RC_run1_20261203-182647.json|results/tidb/r2-lockchanged-nowait_RC_run1_20261203-185527.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-nowait_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-nowait_RC_run1_20261203-182647.json|results/pg18/r2-lockchanged-nowait_RC_run1_20261203-183157.json}} |

TiDB ([r2-lockchanged-nowait_RC_run1_20261203-185527.txt](results/tidb/r2-lockchanged-nowait_RC_run1_20261203-185527.txt); PostgreSQL 17: [r2-lockchanged-nowait_RC_run1_20261203-182647.txt](results/pg17/r2-lockchanged-nowait_RC_run1_20261203-182647.txt)):

```text
{{steps:results/tidb/r2-lockchanged-nowait_RC_run1_20261203-185527.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockchanged-nowait_RR_run1_20261203-185455.txt}}
```

### `r2-lockchanged-skip`

B uses `FOR UPDATE SKIP LOCKED`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-skip_RR_run1_20261203-182650.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-skip_RR_run1_20261203-185559.txt}} |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockchanged-update`. TiDB does not skip the changed row and returns it with the old value |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-skip_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-skip_RR_run1_20261203-182650.json|results/pg18/r2-lockchanged-skip_RR_run1_20261203-183201.json}} |

PostgreSQL 17 ([r2-lockchanged-skip_RR_run1_20261203-182650.txt](results/pg17/r2-lockchanged-skip_RR_run1_20261203-182650.txt)):

```text
{{steps:results/pg17/r2-lockchanged-skip_RR_run1_20261203-182650.txt}}
```

TiDB ([r2-lockchanged-skip_RR_run1_20261203-185559.txt](results/tidb/r2-lockchanged-skip_RR_run1_20261203-185559.txt)):

```text
{{steps:results/tidb/r2-lockchanged-skip_RR_run1_20261203-185559.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-skip_RC_run1_20261203-182653.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-skip_RC_run1_20261203-185631.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockchanged-skip_RC_run1_20261203-182653.json|results/tidb/r2-lockchanged-skip_RC_run1_20261203-185631.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-skip_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-skip_RC_run1_20261203-182653.json|results/pg18/r2-lockchanged-skip_RC_run1_20261203-183203.json}} |

TiDB ([r2-lockchanged-skip_RC_run1_20261203-185631.txt](results/tidb/r2-lockchanged-skip_RC_run1_20261203-185631.txt); PostgreSQL 17: [r2-lockchanged-skip_RC_run1_20261203-182653.txt](results/pg17/r2-lockchanged-skip_RC_run1_20261203-182653.txt)):

```text
{{steps:results/tidb/r2-lockchanged-skip_RC_run1_20261203-185631.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockchanged-skip_RR_run1_20261203-185559.txt}}
```

### Business patterns (3.2, ②)

Seeds of the scenarios in §4.3 of the brief, built from database responses only. What apps do with them is in [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.md).

### `r2-stock`

2 people take the 1 item in stock at the same time with `UPDATE ... WHERE qty > 0 RETURNING qty`. B's UPDATE waits for A (scenario 1).

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-stock_RR_run1_20261203-182701.txt}} / TiDB {{runat:results/tidb/r2-stock_RR_run1_20261203-185710.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's UPDATE waits for A, then gives `40001`. On TiDB, B's UPDATE waits for A, then gives `UPDATE 1`, `RETURNING` is 0, the SELECT after it is also 0, and COMMIT gives `40001`. The final stock is 0 on both |
| Reproduced on TiDB | {{same:results/tidb/r2-stock_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-stock_RR_run1_20261203-182701.json|results/pg18/r2-stock_RR_run1_20261203-183212.json}} |

PostgreSQL 17 ([r2-stock_RR_run1_20261203-182701.txt](results/pg17/r2-stock_RR_run1_20261203-182701.txt)):

```text
{{steps:results/pg17/r2-stock_RR_run1_20261203-182701.txt}}
```

TiDB ([r2-stock_RR_run1_20261203-185710.txt](results/tidb/r2-stock_RR_run1_20261203-185710.txt)):

```text
{{steps:results/tidb/r2-stock_RR_run1_20261203-185710.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-stock_RC_run1_20261203-182709.txt}} / TiDB {{runat:results/tidb/r2-stock_RC_run1_20261203-185758.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-stock_RC_run1_20261203-182709.json|results/tidb/r2-stock_RC_run1_20261203-185758.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-stock_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-stock_RC_run1_20261203-182709.json|results/pg18/r2-stock_RC_run1_20261203-183220.json}} |

TiDB ([r2-stock_RC_run1_20261203-185758.txt](results/tidb/r2-stock_RC_run1_20261203-185758.txt); PostgreSQL 17: [r2-stock_RC_run1_20261203-182709.txt](results/pg17/r2-stock_RC_run1_20261203-182709.txt)):

```text
{{steps:results/tidb/r2-stock_RC_run1_20261203-185758.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-stock_RR_run1_20261203-185710.txt}}
```

### `r2-stock-read`

Both read a stock of 1, then A decrements it and commits, and then B decrements it (no wait).

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-stock-read_RR_run1_20261203-182712.txt}} / TiDB {{runat:results/tidb/r2-stock-read_RR_run1_20261203-185843.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's UPDATE gives `40001`. On TiDB, B's UPDATE gives `UPDATE 1`, `RETURNING` is 0, and COMMIT gives `40001`. The final stock is 0 on both |
| Reproduced on TiDB | {{same:results/tidb/r2-stock-read_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-stock-read_RR_run1_20261203-182712.json|results/pg18/r2-stock-read_RR_run1_20261203-183223.json}} |

PostgreSQL 17 ([r2-stock-read_RR_run1_20261203-182712.txt](results/pg17/r2-stock-read_RR_run1_20261203-182712.txt)):

```text
{{steps:results/pg17/r2-stock-read_RR_run1_20261203-182712.txt}}
```

TiDB ([r2-stock-read_RR_run1_20261203-185843.txt](results/tidb/r2-stock-read_RR_run1_20261203-185843.txt)):

```text
{{steps:results/tidb/r2-stock-read_RR_run1_20261203-185843.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-stock-read_RC_run1_20261203-182715.txt}} / TiDB {{runat:results/tidb/r2-stock-read_RC_run1_20261203-185919.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-stock-read_RC_run1_20261203-182715.json|results/tidb/r2-stock-read_RC_run1_20261203-185919.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-stock-read_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-stock-read_RC_run1_20261203-182715.json|results/pg18/r2-stock-read_RC_run1_20261203-183226.json}} |

TiDB ([r2-stock-read_RC_run1_20261203-185919.txt](results/tidb/r2-stock-read_RC_run1_20261203-185919.txt); PostgreSQL 17: [r2-stock-read_RC_run1_20261203-182715.txt](results/pg17/r2-stock-read_RC_run1_20261203-182715.txt)):

```text
{{steps:results/tidb/r2-stock-read_RC_run1_20261203-185919.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-stock-read_RR_run1_20261203-185843.txt}}
```

### `r2-version`

Optimistic locking with a `version` column (the same pattern as JPA's `@Version`). Both read version 0, and A updates first and commits.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-version_RR_run1_20261203-182718.txt}} / TiDB {{runat:results/tidb/r2-version_RR_run1_20261203-185954.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's `UPDATE ... WHERE version = 0` gives `40001`. On TiDB it gives `UPDATE 1` (PostgreSQL's READ COMMITTED would give `UPDATE 0`), and COMMIT gives `40001`. The final value is A's update on both |
| Reproduced on TiDB | {{same:results/tidb/r2-version_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-version_RR_run1_20261203-182718.json|results/pg18/r2-version_RR_run1_20261203-183229.json}} |

PostgreSQL 17 ([r2-version_RR_run1_20261203-182718.txt](results/pg17/r2-version_RR_run1_20261203-182718.txt)):

```text
{{steps:results/pg17/r2-version_RR_run1_20261203-182718.txt}}
```

TiDB ([r2-version_RR_run1_20261203-185954.txt](results/tidb/r2-version_RR_run1_20261203-185954.txt)):

```text
{{steps:results/tidb/r2-version_RR_run1_20261203-185954.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-version_RC_run1_20261203-182721.txt}} / TiDB {{runat:results/tidb/r2-version_RC_run1_20261203-190029.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-version_RC_run1_20261203-182721.json|results/tidb/r2-version_RC_run1_20261203-190029.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-version_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-version_RC_run1_20261203-182721.json|results/pg18/r2-version_RC_run1_20261203-183232.json}} |

TiDB ([r2-version_RC_run1_20261203-190029.txt](results/tidb/r2-version_RC_run1_20261203-190029.txt); PostgreSQL 17: [r2-version_RC_run1_20261203-182721.txt](results/pg17/r2-version_RC_run1_20261203-182721.txt)):

```text
{{steps:results/tidb/r2-version_RC_run1_20261203-190029.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-version_RR_run1_20261203-185954.txt}}
```

### `r2-upsert-update`

2 people send `INSERT ... ON CONFLICT (k) DO UPDATE ... RETURNING v` for the same key. A inserts `'a'` (no conflict), and B updates to `v = r2_kv.v || '+b'` on conflict. B's snapshot does not contain A's row.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-upsert-update_RR_run1_20261203-182729.txt}} / TiDB {{runat:results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's statement waits for A, then gives `40001`. On TiDB, B's statement waits for A, then gives `INSERT 0 1`, `RETURNING` is `a+b` (the value updated from the `a` that A committed), and COMMIT gives `40001`. The final value is `a` on both |
| Reproduced on TiDB | {{same:results/tidb/r2-upsert-update_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-upsert-update_RR_run1_20261203-182729.json|results/pg18/r2-upsert-update_RR_run1_20261203-183240.json}} |

PostgreSQL 17 ([r2-upsert-update_RR_run1_20261203-182729.txt](results/pg17/r2-upsert-update_RR_run1_20261203-182729.txt)):

```text
{{steps:results/pg17/r2-upsert-update_RR_run1_20261203-182729.txt}}
```

TiDB ([r2-upsert-update_RR_run1_20261203-190109.txt](results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt)):

```text
{{steps:results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-upsert-update_RC_run1_20261203-182737.txt}} / TiDB {{runat:results/tidb/r2-upsert-update_RC_run1_20261203-190156.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-upsert-update_RC_run1_20261203-182737.json|results/tidb/r2-upsert-update_RC_run1_20261203-190156.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-upsert-update_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-upsert-update_RC_run1_20261203-182737.json|results/pg18/r2-upsert-update_RC_run1_20261203-183248.json}} |

TiDB ([r2-upsert-update_RC_run1_20261203-190156.txt](results/tidb/r2-upsert-update_RC_run1_20261203-190156.txt); PostgreSQL 17: [r2-upsert-update_RC_run1_20261203-182737.txt](results/pg17/r2-upsert-update_RC_run1_20261203-182737.txt)):

```text
{{steps:results/tidb/r2-upsert-update_RC_run1_20261203-190156.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt}}
```

### `r2-upsert-nothing`

2 people send `INSERT ... ON CONFLICT DO NOTHING` for the same key.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-upsert-nothing_RR_run1_20261203-182745.txt}} / TiDB {{runat:results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-upsert-nothing_RR_run1_20261203-182745.json|results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-upsert-nothing_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-upsert-nothing_RR_run1_20261203-182745.json|results/pg18/r2-upsert-nothing_RR_run1_20261203-183256.json}} |

TiDB ([r2-upsert-nothing_RR_run1_20261203-190243.txt](results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.txt); PostgreSQL 17: [r2-upsert-nothing_RR_run1_20261203-182745.txt](results/pg17/r2-upsert-nothing_RR_run1_20261203-182745.txt)):

```text
{{steps:results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-upsert-nothing_RC_run1_20261203-182753.txt}} / TiDB {{runat:results/tidb/r2-upsert-nothing_RC_run1_20261203-190332.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-upsert-nothing_RC_run1_20261203-182753.json|results/tidb/r2-upsert-nothing_RC_run1_20261203-190332.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-upsert-nothing_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-upsert-nothing_RC_run1_20261203-182753.json|results/pg18/r2-upsert-nothing_RC_run1_20261203-183304.json}} |

TiDB ([r2-upsert-nothing_RC_run1_20261203-190332.txt](results/tidb/r2-upsert-nothing_RC_run1_20261203-190332.txt); PostgreSQL 17: [r2-upsert-nothing_RC_run1_20261203-182753.txt](results/pg17/r2-upsert-nothing_RC_run1_20261203-182753.txt)):

```text
{{steps:results/tidb/r2-upsert-nothing_RC_run1_20261203-190332.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.txt}}
```

### `r2-queue`

2 workers take the next job at the same time with `FOR UPDATE SKIP LOCKED` (scenario 3).

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-queue_RR_run1_20261203-182757.txt}} / TiDB {{runat:results/tidb/r2-queue_RR_run1_20261203-190415.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-queue_RR_run1_20261203-182757.json|results/tidb/r2-queue_RR_run1_20261203-190415.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-queue_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-queue_RR_run1_20261203-182757.json|results/pg18/r2-queue_RR_run1_20261203-183308.json}} |

TiDB ([r2-queue_RR_run1_20261203-190415.txt](results/tidb/r2-queue_RR_run1_20261203-190415.txt); PostgreSQL 17: [r2-queue_RR_run1_20261203-182757.txt](results/pg17/r2-queue_RR_run1_20261203-182757.txt)):

```text
{{steps:results/tidb/r2-queue_RR_run1_20261203-190415.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-queue_RC_run1_20261203-182800.txt}} / TiDB {{runat:results/tidb/r2-queue_RC_run1_20261203-190455.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-queue_RC_run1_20261203-182800.json|results/tidb/r2-queue_RC_run1_20261203-190455.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-queue_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-queue_RC_run1_20261203-182800.json|results/pg18/r2-queue_RC_run1_20261203-183311.json}} |

TiDB ([r2-queue_RC_run1_20261203-190455.txt](results/tidb/r2-queue_RC_run1_20261203-190455.txt); PostgreSQL 17: [r2-queue_RC_run1_20261203-182800.txt](results/pg17/r2-queue_RC_run1_20261203-182800.txt)):

```text
{{steps:results/tidb/r2-queue_RC_run1_20261203-190455.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-queue_RR_run1_20261203-190415.txt}}
```

### `r2-queue-stale`

After worker B has taken its snapshot, A finishes job 1 and commits, and then B takes the next job (scenario 3).

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-queue-stale_RR_run1_20261203-182803.txt}} / TiDB {{runat:results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's `SKIP LOCKED` read gives `40001`. TiDB returns the finished job 1, and COMMIT gives `40001`. The audit pointed out that the premise of B reading a count before taking a job is somewhat contrived. In round 3 we changed it to a form that processes 2 jobs in a row in one transaction (`r3-queue-batch`) and ran it again. The same difference appeared ([ROUND3-RESULTS.md](ROUND3-RESULTS.md)) |
| Reproduced on TiDB | {{same:results/tidb/r2-queue-stale_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-queue-stale_RR_run1_20261203-182803.json|results/pg18/r2-queue-stale_RR_run1_20261203-183314.json}} |

PostgreSQL 17 ([r2-queue-stale_RR_run1_20261203-182803.txt](results/pg17/r2-queue-stale_RR_run1_20261203-182803.txt)):

```text
{{steps:results/pg17/r2-queue-stale_RR_run1_20261203-182803.txt}}
```

TiDB ([r2-queue-stale_RR_run1_20261203-190530.txt](results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt)):

```text
{{steps:results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-queue-stale_RC_run1_20261203-182806.txt}} / TiDB {{runat:results/tidb/r2-queue-stale_RC_run1_20261203-190603.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-queue-stale_RC_run1_20261203-182806.json|results/tidb/r2-queue-stale_RC_run1_20261203-190603.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-queue-stale_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-queue-stale_RC_run1_20261203-182806.json|results/pg18/r2-queue-stale_RC_run1_20261203-183317.json}} |

TiDB ([r2-queue-stale_RC_run1_20261203-190603.txt](results/tidb/r2-queue-stale_RC_run1_20261203-190603.txt); PostgreSQL 17: [r2-queue-stale_RC_run1_20261203-182806.txt](results/pg17/r2-queue-stale_RC_run1_20261203-182806.txt)):

```text
{{steps:results/tidb/r2-queue-stale_RC_run1_20261203-190603.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt}}
```

---

## 3.2: parallel experiments (8 sessions, 100 times each)

With `java/Parallel.java`, 8 sessions each updated the same row 100 times. The counts vary from run to run, so the 3 runs were not compared for a match. What was compared is the kinds of results (which statement gave which error) and a check of the final value. "Check" in the tables says whether the final value matches the value computed from the number of successes.

The counts are not numbers to compare with PostgreSQL as success or conflict rates. PostgreSQL runs in local Docker and TiDB is in us-east-1, so the round-trip time of one statement differs by orders of magnitude, and so does the number of transactions that overlap in the same time. In the logs of the two-session experiments, the median time from sending a statement that did not wait to its completion is 0.003 s for PostgreSQL 17 (763 statements) and 0.236 s for TiDB (1982 statements).

#### `counter`

`UPDATE r2_par SET n = n + 1 WHERE id = 1` in autocommit (scenario 13).

{{par:results/pg17/r2_par_counter_20261203-215819.txt,results/pg18/r2_par_counter_20261203-215901.txt,results/tidb/r2_par_counter_20261203-220037.txt,results/tidb/r2_par_counter_20261203-224933.txt,results/tidb/r2_par_counter_20261203-230510.txt}}

#### `counter-rc`

The same UPDATE in a READ COMMITTED transaction.

{{par:results/pg17/r2_par_counter-rc_20261203-215824.txt,results/pg18/r2_par_counter-rc_20261203-215907.txt,results/tidb/r2_par_counter-rc_20261203-220528.txt,results/tidb/r2_par_counter-rc_20261203-225231.txt,results/tidb/r2_par_counter-rc_20261203-230807.txt}}

#### `counter-rr`

The same UPDATE after a SELECT in a REPEATABLE READ transaction. PostgreSQL gives 40001 at the UPDATE, and TiDB at COMMIT.

{{par:results/pg17/r2_par_counter-rr_20261203-215829.txt,results/pg18/r2_par_counter-rr_20261203-215912.txt,results/tidb/r2_par_counter-rr_20261203-221008.txt,results/tidb/r2_par_counter-rr_20261203-225526.txt,results/tidb/r2_par_counter-rr_20261203-231102.txt}}

#### `lost-update`

Read the value in READ COMMITTED, add 1 in the app and write it back. Updates are lost on both (this also happens on PostgreSQL, so it is not a difference).

{{par:results/pg17/r2_par_lost-update_20261203-215835.txt,results/pg18/r2_par_lost-update_20261203-215917.txt,results/tidb/r2_par_lost-update_20261203-223429.txt,results/tidb/r2_par_lost-update_20261203-225828.txt,results/tidb/r2_par_lost-update_20261203-231403.txt}}

#### `stock`

`UPDATE r2_par SET n = n - 1 WHERE id = 1 AND n > 0` in autocommit (stock of 400).

{{par:results/pg17/r2_par_stock_20261203-215840.txt,results/pg18/r2_par_stock_20261203-215922.txt,results/tidb/r2_par_stock_20261203-224826.txt,results/tidb/r2_par_stock_20261203-225901.txt,results/tidb/r2_par_stock_20261203-231435.txt}}

#### `stock-rc`

The same UPDATE in a READ COMMITTED transaction.

{{par:results/pg17/r2_par_stock-rc_20261203-215845.txt,results/pg18/r2_par_stock-rc_20261203-215928.txt,results/tidb/r2_par_stock-rc_20261203-223722.txt,results/tidb/r2_par_stock-rc_20261203-230108.txt,results/tidb/r2_par_stock-rc_20261203-231642.txt}}

#### `stock-rr`

The same UPDATE in a REPEATABLE READ transaction (scenario 1). PostgreSQL gives 40001 at the UPDATE, and TiDB at the COMMIT after `UPDATE 1`.

{{par:results/pg17/r2_par_stock-rr_20261203-215850.txt,results/pg18/r2_par_stock-rr_20261203-215933.txt,results/tidb/r2_par_stock-rr_20261203-224016.txt,results/tidb/r2_par_stock-rr_20261203-230404.txt,results/tidb/r2_par_stock-rr_20261203-231937.txt}}

#### `upsert`

`INSERT ... ON CONFLICT (k) DO UPDATE SET n = r2_par_kv.n + 1` in autocommit, with 5 keys.

{{par:results/pg17/r2_par_upsert_20261203-215855.txt,results/pg18/r2_par_upsert_20261203-215937.txt,results/tidb/r2_par_upsert_20261203-224900.txt,results/tidb/r2_par_upsert_20261203-230437.txt,results/tidb/r2_par_upsert_20261203-232010.txt}}

In the first TiDB run of `stock`, the connection dropped partway (2026-12-03 22:34 to 22:35 JST: `08003` 223 times, `08006` 8 times, and `UnknownHostException` on the connection for the final check). This met a stop condition of the brief (the service is unstable), so we stopped there, reported to the requester, and ran it again after being told to resume. The log of the dropped run is kept in [r2_par_stock_20261203-223512.txt](results/tidb/r2_par_stock_20261203-223512.txt) and is not in the table above.

---

## 5.1: errors in a transaction

### SQL (`sql/r2_txerror.sql`)

What happens after a statement fails inside a transaction (the failed state, COMMIT, SAVEPOINT, READ ONLY).

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_txerror_20261203-183445.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_txerror_20261203-183553.txt}} / TiDB {{runat:results/tidb/r2_txerror_20261203-214918.txt}} |
| What was run | [sql/r2_txerror.sql](sql/r2_txerror.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_txerror_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_txerror_20261203-183445.txt|results/pg18/r2_txerror_20261203-183553.txt}}. Log: [r2_txerror_20261203-183553.txt](results/pg18/r2_txerror_20261203-183553.txt) |

PostgreSQL 17 ([r2_txerror_20261203-183445.txt](results/pg17/r2_txerror_20261203-183445.txt)):

```text
{{body:results/pg17/r2_txerror_20261203-183445.txt}}
```

TiDB ([r2_txerror_20261203-214918.txt](results/tidb/r2_txerror_20261203-214918.txt)):

```text
{{body:results/tidb/r2_txerror_20261203-214918.txt}}
```

### JDBC (`java/TxError.java`)

With pgJDBC, an error inside a transaction is caught and swallowed, and `commit()` is called anyway. This was also run with `autosave=always`.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_txerror_jdbc_20261203-183544.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_txerror_jdbc_20261203-183551.txt}} / TiDB {{runat:results/tidb/r2_txerror_jdbc_20261203-215040.txt}} |
| What was run | [java/TxError.java](java/TxError.java) |
| Reproduced on TiDB | {{same:results/tidb/r2_txerror_jdbc_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_txerror_jdbc_20261203-183544.txt|results/pg18/r2_txerror_jdbc_20261203-183551.txt}}. Log: [r2_txerror_jdbc_20261203-183551.txt](results/pg18/r2_txerror_jdbc_20261203-183551.txt) |

PostgreSQL 17 ([r2_txerror_jdbc_20261203-183544.txt](results/pg17/r2_txerror_jdbc_20261203-183544.txt)):

```text
{{body:results/pg17/r2_txerror_jdbc_20261203-183544.txt}}
```

TiDB ([r2_txerror_jdbc_20261203-215040.txt](results/tidb/r2_txerror_jdbc_20261203-215040.txt)):

```text
{{body:results/tidb/r2_txerror_jdbc_20261203-215040.txt}}
```

---

## 5.2: DDL that is accepted but has no effect

### Constraints and DDL (`sql/r2_ddl.sql`)

This checks whether a constraint stops a violation, not whether the syntax is accepted.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_ddl_20261203-183541.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_ddl_20261203-183547.txt}} / TiDB {{runat:results/tidb/r2_ddl_20261203-215005.txt}} |
| What was run | [sql/r2_ddl.sql](sql/r2_ddl.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_ddl_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_ddl_20261203-183541.txt|results/pg18/r2_ddl_20261203-183547.txt}}. Log: [r2_ddl_20261203-183547.txt](results/pg18/r2_ddl_20261203-183547.txt) |

PostgreSQL 17 ([r2_ddl_20261203-183541.txt](results/pg17/r2_ddl_20261203-183541.txt)):

```text
{{body:results/pg17/r2_ddl_20261203-183541.txt}}
```

TiDB ([r2_ddl_20261203-215005.txt](results/tidb/r2_ddl_20261203-215005.txt)):

```text
{{body:results/tidb/r2_ddl_20261203-215005.txt}}
```

### Deferred foreign keys (`sql/r2_probe_fk.sql`)

When a `DEFERRABLE INITIALLY DEFERRED` foreign key is checked. The official compatibility page says it is accepted but checked immediately.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_probe_fk_20261203-215620.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_fk_20261203-215623.txt}} / TiDB {{runat:results/tidb/r2_probe_fk_20261203-215649.txt}} |
| What was run | [sql/r2_probe_fk.sql](sql/r2_probe_fk.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_probe_fk_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_probe_fk_20261203-215620.txt|results/pg18/r2_probe_fk_20261203-215623.txt}}. Log: [r2_probe_fk_20261203-215623.txt](results/pg18/r2_probe_fk_20261203-215623.txt) |

PostgreSQL 17 ([r2_probe_fk_20261203-215620.txt](results/pg17/r2_probe_fk_20261203-215620.txt)):

```text
{{body:results/pg17/r2_probe_fk_20261203-215620.txt}}
```

TiDB ([r2_probe_fk_20261203-215649.txt](results/tidb/r2_probe_fk_20261203-215649.txt)):

```text
{{body:results/tidb/r2_probe_fk_20261203-215649.txt}}
```

### Statement-level triggers (`sql/r2_probe_trigger.sql`)

How many times a `FOR EACH STATEMENT` trigger fires per statement. The official compatibility page says it runs with row-level semantics.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_probe_trigger_20261203-221204.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_trigger_20261203-221206.txt}} / TiDB {{runat:results/tidb/r2_probe_trigger_20261203-221411.txt}} |
| What was run | [sql/r2_probe_trigger.sql](sql/r2_probe_trigger.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_probe_trigger_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_probe_trigger_20261203-221204.txt|results/pg18/r2_probe_trigger_20261203-221206.txt}}. Log: [r2_probe_trigger_20261203-221206.txt](results/pg18/r2_probe_trigger_20261203-221206.txt) |

PostgreSQL 17 ([r2_probe_trigger_20261203-221204.txt](results/pg17/r2_probe_trigger_20261203-221204.txt)):

```text
{{body:results/pg17/r2_probe_trigger_20261203-221204.txt}}
```

TiDB ([r2_probe_trigger_20261203-221411.txt](results/tidb/r2_probe_trigger_20261203-221411.txt)):

```text
{{body:results/tidb/r2_probe_trigger_20261203-221411.txt}}
```

### Row-level security and column-level GRANT (`sql/r2_rls.sql`)

We created 2 roles (NOLOGIN) and switched between them with `SET ROLE` to check whether row-level security hides the other role's rows and whether column-level GRANT denies access to columns without the privilege. This was done only inside our own instance.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_rls_20261203-220809.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_rls_20261203-220816.txt}} / TiDB {{runat:results/tidb/r2_rls_20261203-222859.txt}} |
| What was run | [sql/r2_rls.sql](sql/r2_rls.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_rls_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_rls_20261203-220809.txt|results/pg18/r2_rls_20261203-220816.txt}}. Log: [r2_rls_20261203-220816.txt](results/pg18/r2_rls_20261203-220816.txt) |

PostgreSQL 17 ([r2_rls_20261203-220809.txt](results/pg17/r2_rls_20261203-220809.txt)):

```text
{{body:results/pg17/r2_rls_20261203-220809.txt}}
```

TiDB ([r2_rls_20261203-222859.txt](results/tidb/r2_rls_20261203-222859.txt)):

```text
{{body:results/tidb/r2_rls_20261203-222859.txt}}
```

### SQL-standard functions without parentheses (`sql/r2_probe_sqlfuncs.sql`)

SQL-standard functions that can be called without parentheses. We looked at them because Flyway 12.11.0 sends `SELECT current_schema` at startup.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_probe_sqlfuncs_20261203-221656.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_sqlfuncs_20261203-221659.txt}} / TiDB {{runat:results/tidb/r2_probe_sqlfuncs_20261203-221713.txt}} |
| What was run | [sql/r2_probe_sqlfuncs.sql](sql/r2_probe_sqlfuncs.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_probe_sqlfuncs_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_probe_sqlfuncs_20261203-221656.txt|results/pg18/r2_probe_sqlfuncs_20261203-221659.txt}}. Log: [r2_probe_sqlfuncs_20261203-221659.txt](results/pg18/r2_probe_sqlfuncs_20261203-221659.txt) |

PostgreSQL 17 ([r2_probe_sqlfuncs_20261203-221656.txt](results/pg17/r2_probe_sqlfuncs_20261203-221656.txt)):

```text
{{body:results/pg17/r2_probe_sqlfuncs_20261203-221656.txt}}
```

TiDB ([r2_probe_sqlfuncs_20261203-221713.txt](results/tidb/r2_probe_sqlfuncs_20261203-221713.txt)):

```text
{{body:results/tidb/r2_probe_sqlfuncs_20261203-221713.txt}}
```

---

## ②: Spring Boot app (`apps/spring-jpa`)

The app of §4.2 of the brief. One startup runs, in order, scenarios 2 (@Version), 5 (constraint names), 6 (migration at startup) and 8 (swallowed exceptions), the exception and retry for 40001 at COMMIT, and ENUM extraction. How to read the results is in [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.md).

### Startup without extra settings

Startup without extra settings. On TiDB, Flyway stops with a syntax error on `SELECT current_schema`, and the app does not start.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/spring_all_20261203-222702.txt}} / PostgreSQL 18 {{runat:results/pg18/spring_all_20261203-222719.txt}} / TiDB {{runat:results/tidb/spring_all_20261203-221515.txt}} |
| Reproduced on TiDB | {{ssame:results/tidb/spring_all_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{seq:results/pg17/spring_all_20261203-222702.txt|results/pg18/spring_all_20261203-222719.txt}}. Log: [spring_all_20261203-222719.txt](results/pg18/spring_all_20261203-222719.txt) |

PostgreSQL 17 ([spring_all_20261203-222702.txt](results/pg17/spring_all_20261203-222702.txt); timestamps, startup times and stack-trace lines are left out):

```text
{{sbody:results/pg17/spring_all_20261203-222702.txt}}
```

TiDB ([spring_all_20261203-221515.txt](results/tidb/spring_all_20261203-221515.txt); the same):

```text
{{sbody:results/tidb/spring_all_20261203-221515.txt}}
```

### Startup with `spring.flyway.default-schema=public`

Startup with `spring.flyway.default-schema=public` added. The app starts on TiDB too, and all scenarios ran.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/spring_all_defaultschema_20261203-221930.txt}} / PostgreSQL 18 {{runat:results/pg18/spring_all_defaultschema_20261203-222735.txt}} / TiDB {{runat:results/tidb/spring_all_defaultschema_20261203-222146.txt}} |
| Reproduced on TiDB | {{ssame:results/tidb/spring_all_defaultschema_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{seq:results/pg17/spring_all_defaultschema_20261203-221930.txt|results/pg18/spring_all_defaultschema_20261203-222735.txt}}. Log: [spring_all_defaultschema_20261203-222735.txt](results/pg18/spring_all_defaultschema_20261203-222735.txt) |

PostgreSQL 17 ([spring_all_defaultschema_20261203-221930.txt](results/pg17/spring_all_defaultschema_20261203-221930.txt); timestamps, startup times and stack-trace lines are left out):

```text
{{sbody:results/pg17/spring_all_defaultschema_20261203-221930.txt}}
```

TiDB ([spring_all_defaultschema_20261203-222146.txt](results/tidb/spring_all_defaultschema_20261203-222146.txt); the same):

```text
{{sbody:results/tidb/spring_all_defaultschema_20261203-222146.txt}}
```

### Startup with `ddl-auto=validate` (3.5)

With Hibernate's `ddl-auto=validate`, the entities were checked against the table definitions after the migration (3.5). On TiDB, `spring.flyway.default-schema=public` was added too.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/spring_migrate_validate_20261203-230023.txt}} / PostgreSQL 18 {{runat:results/pg18/spring_migrate_validate_20261203-230035.txt}} / TiDB {{runat:results/tidb/spring_migrate_validate_20261204-054041.txt}} |
| Reproduced on TiDB | {{ssame:results/tidb/spring_migrate_validate_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{seq:results/pg17/spring_migrate_validate_20261203-230023.txt|results/pg18/spring_migrate_validate_20261203-230035.txt}}. Log: [spring_migrate_validate_20261203-230035.txt](results/pg18/spring_migrate_validate_20261203-230035.txt) |

PostgreSQL 17 ([spring_migrate_validate_20261203-230023.txt](results/pg17/spring_migrate_validate_20261203-230023.txt); timestamps, startup times and stack-trace lines are left out):

```text
{{sbody:results/pg17/spring_migrate_validate_20261203-230023.txt}}
```

TiDB ([spring_migrate_validate_20261204-054041.txt](results/tidb/spring_migrate_validate_20261204-054041.txt); the same):

```text
{{sbody:results/tidb/spring_migrate_validate_20261204-054041.txt}}
```

---

## P1

P1 of the brief (3.3 to 3.5, 5.3 to 5.8). Single-session SQL was run with psql, what JDBC sees with Java, and the two-session cases with the same runner as the experiments above. TiDB was run 3 times, PostgreSQL 17 and 18 once each. The checks added after seeing the P1 results (`r2_probe_numlit`, `r2_probe_tz`, `r2_probe_tztext`, `TzJdbc`, `MetaJdbc`) are in this section too.

### 3.3 ENUM (`sql/r2_p1_enum.sql`)

The declared order is low < medium < high, and the string order of the labels is high < low < medium. On TiDB, comparison operators, ORDER BY, min/max and greatest/least followed the string order. An index does not change this (`BETWEEN 'low' AND 'medium'` shows no difference, because both orders give the same result for this pair). `enum_range`, `enum_first` and `enum_last` give `42883`. The BEFORE/AFTER of `ALTER TYPE ... ADD VALUE` are accepted, and `pg_enum.enumsortorder` is renumbered from 1 in the declared order. Comparison stays in string order.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_p1_enum_20261203-225149.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_enum_20261203-225208.txt}} / TiDB {{runat:results/tidb/r2_p1_enum_20261204-053724.txt}} |
| What was run | [sql/r2_p1_enum.sql](sql/r2_p1_enum.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_p1_enum_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_p1_enum_20261203-225149.txt|results/pg18/r2_p1_enum_20261203-225208.txt}}. Log: [r2_p1_enum_20261203-225208.txt](results/pg18/r2_p1_enum_20261203-225208.txt) |

PostgreSQL 17 ([r2_p1_enum_20261203-225149.txt](results/pg17/r2_p1_enum_20261203-225149.txt)):

```text
{{body:results/pg17/r2_p1_enum_20261203-225149.txt}}
```

TiDB ([r2_p1_enum_20261204-053724.txt](results/tidb/r2_p1_enum_20261204-053724.txt)):

```text
{{body:results/tidb/r2_p1_enum_20261204-053724.txt}}
```

### 3.4 Types (`sql/r2_p1_types.sql`)

`pg_typeof(1::smallint)` is integer. A SMALLINT column itself is smallint, but expressions such as `v::smallint` and `v + v` are integer and give no error when out of range (`v + v` is 65534, `32768::smallint` is 32768, `'40000'::smallint` is 40000). `2147483648::smallint` gives `integer out of range`. Assignment to the column is the same as round 1's Case 1, and out-of-range values were rejected.

CHAR(3) becomes `character varying` and is not padded with spaces. `'a'::char(3) = 'a  '` is f (PostgreSQL: t), `octet_length('a'::char(3))` is 1 (PostgreSQL: 3), and inserting `'ab '` keeps the trailing space. REAL becomes `double precision`. `r = 0.1` is t (PostgreSQL: f), and `0.1::real + 0.2::real` is 0.30000000000000004 (PostgreSQL: 0.3). `1e39::real` gives `22P02 invalid input syntax for type NUMERIC` (from the handling of literals in exponent notation; see `r2_probe_numlit` below). INTEGER and BIGINT overflow is the same.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_p1_types_20261203-225151.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_types_20261203-225210.txt}} / TiDB {{runat:results/tidb/r2_p1_types_20261204-053736.txt}} |
| What was run | [sql/r2_p1_types.sql](sql/r2_p1_types.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_p1_types_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_p1_types_20261203-225151.txt|results/pg18/r2_p1_types_20261203-225210.txt}}. Log: [r2_p1_types_20261203-225210.txt](results/pg18/r2_p1_types_20261203-225210.txt) |

PostgreSQL 17 ([r2_p1_types_20261203-225151.txt](results/pg17/r2_p1_types_20261203-225151.txt)):

```text
{{body:results/pg17/r2_p1_types_20261203-225151.txt}}
```

TiDB ([r2_p1_types_20261204-053736.txt](results/tidb/r2_p1_types_20261204-053736.txt)):

```text
{{body:results/tidb/r2_p1_types_20261204-053736.txt}}
```

### 5.5 Numbers (`sql/r2_p1_numeric.sql`)

Division by zero, integer division and remainder, rounding, tax-inclusive amounts and pro-rating are the same. There were 3 differences. The `22003` for `12345.6::numeric(5,2)` has no DETAIL. `1e20::numeric * 1e20` gives `22003 numeric field overflow: result of multiplication exceeds numeric capacity` (PostgreSQL returns a 41-digit value). `'NaN'::numeric` gives `22P02`.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_p1_numeric_20261203-225153.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_numeric_20261203-225212.txt}} / TiDB {{runat:results/tidb/r2_p1_numeric_20261204-053746.txt}} |
| What was run | [sql/r2_p1_numeric.sql](sql/r2_p1_numeric.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_p1_numeric_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_p1_numeric_20261203-225153.txt|results/pg18/r2_p1_numeric_20261203-225212.txt}}. Log: [r2_p1_numeric_20261203-225212.txt](results/pg18/r2_p1_numeric_20261203-225212.txt) |

PostgreSQL 17 ([r2_p1_numeric_20261203-225153.txt](results/pg17/r2_p1_numeric_20261203-225153.txt)):

```text
{{body:results/pg17/r2_p1_numeric_20261203-225153.txt}}
```

TiDB ([r2_p1_numeric_20261204-053746.txt](results/tidb/r2_p1_numeric_20261204-053746.txt)):

```text
{{body:results/tidb/r2_p1_numeric_20261204-053746.txt}}
```

### 5.5 Digits of numbers and exponent notation (`sql/r2_probe_numlit.sql`)

A check added after seeing the results of `r2_p1_types` and `r2_p1_numeric`. TiDB's NUMERIC goes up to an integer part of `79228162514264337593543950335` (2 to the power 96, minus 1), and beyond that gives `22P02 invalid input syntax for type numeric`. Literals in exponent notation from `1e29` up give the same error. Values with more than about 29 significant digits are rounded and stored without an error. Putting `'123456789012345678.12345678901234567890'` into a NUMERIC(38,20) column gives `123456789012345678.12345678901`, and everything from decimal place 12 on is lost. A NUMERIC column without a precision behaves the same, and a value with 40 decimal places was rounded to 28. The constant in the sent value is rounded the same way, so comparing them with `=` in SQL gives t. `'Infinity'::numeric` also gives `22P02`.

The official types page says that a 96-bit coefficient is used, that there are about 28 to 29 significant digits with up to 28 decimal places, and that this limit applies even when the declared precision or scale is larger.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_probe_numlit_20261204-055836.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_numlit_20261204-055838.txt}} / TiDB {{runat:results/tidb/r2_probe_numlit_20261204-055854.txt}} |
| What was run | [sql/r2_probe_numlit.sql](sql/r2_probe_numlit.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_probe_numlit_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_probe_numlit_20261204-055836.txt|results/pg18/r2_probe_numlit_20261204-055838.txt}}. Log: [r2_probe_numlit_20261204-055838.txt](results/pg18/r2_probe_numlit_20261204-055838.txt) |

PostgreSQL 17 ([r2_probe_numlit_20261204-055836.txt](results/pg17/r2_probe_numlit_20261204-055836.txt)):

```text
{{body:results/pg17/r2_probe_numlit_20261204-055836.txt}}
```

TiDB ([r2_probe_numlit_20261204-055854.txt](results/tidb/r2_probe_numlit_20261204-055854.txt)):

```text
{{body:results/tidb/r2_probe_numlit_20261204-055854.txt}}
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
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_p1_datetime_20261203-225156.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_datetime_20261203-225216.txt}} / TiDB {{runat:results/tidb/r2_p1_datetime_20261204-053800.txt}} |
| What was run | [sql/r2_p1_datetime.sql](sql/r2_p1_datetime.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_p1_datetime_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_p1_datetime_20261203-225156.txt|results/pg18/r2_p1_datetime_20261203-225216.txt}}. Log: [r2_p1_datetime_20261203-225216.txt](results/pg18/r2_p1_datetime_20261203-225216.txt) |

PostgreSQL 17 ([r2_p1_datetime_20261203-225156.txt](results/pg17/r2_p1_datetime_20261203-225156.txt)):

```text
{{body:results/pg17/r2_p1_datetime_20261203-225156.txt}}
```

TiDB ([r2_p1_datetime_20261204-053800.txt](results/tidb/r2_p1_datetime_20261204-053800.txt)):

```text
{{body:results/tidb/r2_p1_datetime_20261204-053800.txt}}
```

### 5.6 Date-times without an offset and timestamptz (`sql/r2_probe_tz.sql`)

A check added after seeing the results of `r2_p1_datetime`. With the session at Asia/Tokyo, `'2026-12-03 12:00:00'`, meant as noon in Tokyo, was put into a timestamptz column by 5 routes, and the stored times were compared as UTC epoch seconds. On PostgreSQL all 5 are 1796266800 (12:00 in Tokyo). On TiDB only the one with an offset (`+09`) is 1796266800. The other 4 (the literal, the value through `::timestamp`, assignment from a timestamp column, and a PREPARE argument) are 1796299200 (12:00 UTC, 21:00 in Tokyo). There is no error.

In the same session, a search with `WHERE t = '2026-12-03 12:00:00'` returns 5 rows on PostgreSQL. TiDB returns the 4 shifted rows and not the row that was stored correctly. With `WHERE t = '2026-12-03 12:00:00+09'`, TiDB returns only the 1 row that was stored correctly. In America/New_York, `'2026-12-03 12:00:00'::timestamptz` becomes `07:00:00-05` (PostgreSQL: `12:00:00-05`), and the shift equals the offset. Conversion from `date` to timestamptz gives hour 0 in Tokyo on both. The official pages we looked at (compatibility, types, FAQ) say nothing about how input without an offset is interpreted or about the session time zone. The Session Parameters page, fetched after the round 3 audit (https://docs.pingcap.com/tidbcloud/pg-session-parameters/ ), says "The session time zone affects display and interpretation of `TIMESTAMPTZ` values." and gives `UTC` as the default of `timezone`. This measurement does not match that statement either (No. 2 in FINDINGS.md).

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_probe_tz_20261204-054605.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_tz_20261204-054651.txt}} / TiDB {{runat:results/tidb/r2_probe_tz_20261204-054619.txt}} |
| What was run | [sql/r2_probe_tz.sql](sql/r2_probe_tz.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_probe_tz_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_probe_tz_20261204-054605.txt|results/pg18/r2_probe_tz_20261204-054651.txt}}. Log: [r2_probe_tz_20261204-054651.txt](results/pg18/r2_probe_tz_20261204-054651.txt) |

PostgreSQL 17 ([r2_probe_tz_20261204-054605.txt](results/pg17/r2_probe_tz_20261204-054605.txt)):

```text
{{body:results/pg17/r2_probe_tz_20261204-054605.txt}}
```

TiDB ([r2_probe_tz_20261204-054619.txt](results/tidb/r2_probe_tz_20261204-054619.txt)):

```text
{{body:results/tidb/r2_probe_tz_20261204-054619.txt}}
```

### 5.6 Converting timestamptz to a string (`sql/r2_probe_tztext.sql`)

Added because, in the JDBC check (item 6 of `P1Jdbc` below), `t::text` in an Asia/Tokyo session was `2026-12-03 12:00:00` on TiDB. The value is 2026-12-03 12:00 UTC (21:00 in Tokyo). `to_char`, `to_json`, `json_build_object`, `row_to_json`, `json_agg` and `jsonb_build_object` returned the Tokyo time, as on PostgreSQL. On TiDB, `::text`, `CAST(t AS varchar)`, `||`, `concat()` and `format('%s')` returned the UTC time without an offset (`2026-12-03 12:00:00`; PostgreSQL: `2026-12-03 21:00:00+09`). In America/New_York, `::text` stays `2026-12-03 12:00:00`. `t::text::timestamptz = t` is t on both (TiDB also reads the input side as UTC, so the round trip gives back the original).

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_probe_tztext_20261204-060243.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_tztext_20261204-060245.txt}} / TiDB {{runat:results/tidb/r2_probe_tztext_20261204-060253.txt}} |
| What was run | [sql/r2_probe_tztext.sql](sql/r2_probe_tztext.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_probe_tztext_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_probe_tztext_20261204-060243.txt|results/pg18/r2_probe_tztext_20261204-060245.txt}}. Log: [r2_probe_tztext_20261204-060245.txt](results/pg18/r2_probe_tztext_20261204-060245.txt) |

PostgreSQL 17 ([r2_probe_tztext_20261204-060243.txt](results/pg17/r2_probe_tztext_20261204-060243.txt)):

```text
{{body:results/pg17/r2_probe_tztext_20261204-060243.txt}}
```

TiDB ([r2_probe_tztext_20261204-060253.txt](results/tidb/r2_probe_tztext_20261204-060253.txt)):

```text
{{body:results/tidb/r2_probe_tztext_20261204-060253.txt}}
```

### 5.6 JDBC with the JVM on Japan time (`java/TzJdbc.java`)

The JVM's default time zone was set to Asia/Tokyo before connecting. Right after connecting, `SHOW TimeZone` is `Asia/Tokyo` on PostgreSQL, the same as the JVM (the server default is `Etc/UTC`), and `UTC` on TiDB. A value meant as 12:00 in Tokyo was put into a timestamptz column in 5 ways, and 1 more row got `LOCALTIMESTAMP`.

PostgreSQL rejects `setString` with `42804`, and the other 4 are 1796266800. On TiDB, `setTimestamp` and `setObject(OffsetDateTime)` are 1796266800, and the 3 others (`setObject(LocalDateTime)`, `setString`, and a literal written in the SQL) are 1796299200 (9 hours later), with no error. The TiDB session was UTC. This experiment alone cannot tell whether the 3 shifts come from the different session time zone or from the handling of input without an offset (`r2_probe_tz` above). In rounds 3 and 4 the same 3 were shifted by 9 hours even with the session at Asia/Tokyo ([ROUND3-RESULTS.md](ROUND3-RESULTS.md), [ROUND4-RESULTS.md](ROUND4-RESULTS.md)), so the shift remains when the session time zone is matched. The `LOCALTIMESTAMP` row differs from `now()` by 0 hours on both. `t::text` is `2026-12-03 12:00:00+09` on PostgreSQL, and TiDB returned the UTC time without an offset.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_tz_jdbc_20261204-054749.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_tz_jdbc_20261204-054839.txt}} / TiDB {{runat:results/tidb/r2_tz_jdbc_20261204-054802.txt}} |
| What was run | [java/TzJdbc.java](java/TzJdbc.java) |
| Reproduced on TiDB | {{same:results/tidb/r2_tz_jdbc_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_tz_jdbc_20261204-054749.txt|results/pg18/r2_tz_jdbc_20261204-054839.txt}}. Log: [r2_tz_jdbc_20261204-054839.txt](results/pg18/r2_tz_jdbc_20261204-054839.txt) |

PostgreSQL 17 ([r2_tz_jdbc_20261204-054749.txt](results/pg17/r2_tz_jdbc_20261204-054749.txt)):

```text
{{body:results/pg17/r2_tz_jdbc_20261204-054749.txt}}
```

TiDB ([r2_tz_jdbc_20261204-054802.txt](results/tidb/r2_tz_jdbc_20261204-054802.txt)):

```text
{{body:results/tidb/r2_tz_jdbc_20261204-054802.txt}}
```

### 5.4 Identifiers, schemas, collation (`sql/r2_p1_ident.sql`)

The case of identifiers, schemas and `search_path`, comparison of strings with trailing spaces, LIKE/ILIKE, and the position of NULLs in ordering are the same. What differed:

- The database collation is `C` (the PostgreSQL container: `en_US.utf8`). So `ORDER BY` follows code order, `'a' < 'B'` is f and `'B' < 'a'` is t. Uppercase letters come before lowercase (in the order `A`, `B`, `_x`, `a`, `b`, `z`). For the same reason, the order of a sorted UNIQUE column changes. The order with `COLLATE "C"` is the same on both. On PostgreSQL too, a database created with `C` gives the same order as TiDB
- Errors have no `LINE` and `^` lines

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_p1_ident_20261203-225158.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_ident_20261203-225218.txt}} / TiDB {{runat:results/tidb/r2_p1_ident_20261204-053820.txt}} |
| What was run | [sql/r2_p1_ident.sql](sql/r2_p1_ident.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_p1_ident_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_p1_ident_20261203-225158.txt|results/pg18/r2_p1_ident_20261203-225218.txt}}. Log: [r2_p1_ident_20261203-225218.txt](results/pg18/r2_p1_ident_20261203-225218.txt) |

PostgreSQL 17 ([r2_p1_ident_20261203-225158.txt](results/pg17/r2_p1_ident_20261203-225158.txt)):

```text
{{body:results/pg17/r2_p1_ident_20261203-225158.txt}}
```

TiDB ([r2_p1_ident_20261204-053820.txt](results/tidb/r2_p1_ident_20261204-053820.txt)):

```text
{{body:results/tidb/r2_p1_ident_20261204-053820.txt}}
```

### 5.3 and 5.8 Advisory locks, LISTEN/NOTIFY, READ ONLY, timeouts (`sql/r2_p1_session.sql`)

The advisory lock functions, LISTEN/NOTIFY in the same session (the notification arrives), READ ONLY transactions and `default_transaction_read_only`, `57014` with `statement_timeout` at 1 second, and the connection being closed (`25P03`) with `idle_in_transaction_session_timeout` at 1 second are the same. What differed:

- No WARNING when releasing an advisory lock that is not held
- The default `statement_timeout` is `43200000ms` (12 hours) and the default `idle_in_transaction_session_timeout` is `300000ms` (5 minutes). PostgreSQL's default for both is 0 (no limit). With the defaults, a connection that keeps a transaction open and does nothing for 5 minutes should be closed (we did not run an experiment that waits 5 minutes). The official pages we looked at (compatibility, types, FAQ) do not give these defaults. The 2 pages fetched after the round 3 audit give defaults, and they differ from the values observed on this instance. The Session Parameters page (https://docs.pingcap.com/tidbcloud/pg-session-parameters/ ) gives `60000ms` as the default of `statement_timeout`. The Limits and Constraints page (https://docs.pingcap.com/tidbcloud/pg-limits-constraints/ ) says "60 seconds by default" in the "Statement timeout" row of its table and "600 seconds (10 minutes) by default" in the "Idle transaction timeout" row. Settings per instance may override them, and we have not checked which value is the real default (No. 30 in FINDINGS.md)
- When the connection is closed, psql shows `SSL connection has been closed unexpectedly` (because the connection uses TLS)

LISTEN/NOTIFY was not checked for notifications to another session.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_p1_session_20261203-225513.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_session_20261203-225552.txt}} / TiDB {{runat:results/tidb/r2_p1_session_20261204-053840.txt}} |
| What was run | [sql/r2_p1_session.sql](sql/r2_p1_session.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_p1_session_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_p1_session_20261203-225513.txt|results/pg18/r2_p1_session_20261203-225552.txt}}. Log: [r2_p1_session_20261203-225552.txt](results/pg18/r2_p1_session_20261203-225552.txt) |

PostgreSQL 17 ([r2_p1_session_20261203-225513.txt](results/pg17/r2_p1_session_20261203-225513.txt)):

```text
{{body:results/pg17/r2_p1_session_20261203-225513.txt}}
```

TiDB ([r2_p1_session_20261204-053840.txt](results/tidb/r2_p1_session_20261204-053840.txt)):

```text
{{body:results/tidb/r2_p1_session_20261204-053840.txt}}
```

### 3.5 Metadata (`sql/r2_p1_meta.sql`)

`information_schema.columns`, the rows of primary key, foreign key and UNIQUE constraints, `key_column_usage`, `referential_constraints`, `pg_attribute`, `pg_indexes` and `pg_get_serial_sequence` are the same apart from the CHAR and REAL columns. What differed:

- CHAR(3) and REAL columns appear as `character varying` and `double precision` in both `information_schema.columns` and `format_type` (as the type rewriting implies)
- `information_schema.table_constraints` has no NOT NULL rows (PostgreSQL has 4, the same as round 1's Case 3)
- `start_value` and `increment` in `information_schema.sequences` come back as a numeric type (PostgreSQL: a string type)

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_p1_meta_20261203-225716.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_meta_20261203-225718.txt}} / TiDB {{runat:results/tidb/r2_p1_meta_20261204-053852.txt}} |
| What was run | [sql/r2_p1_meta.sql](sql/r2_p1_meta.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_p1_meta_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_p1_meta_20261203-225716.txt|results/pg18/r2_p1_meta_20261203-225718.txt}}. Log: [r2_p1_meta_20261203-225718.txt](results/pg18/r2_p1_meta_20261203-225718.txt) |

PostgreSQL 17 ([r2_p1_meta_20261203-225716.txt](results/pg17/r2_p1_meta_20261203-225716.txt)):

```text
{{body:results/pg17/r2_p1_meta_20261203-225716.txt}}
```

TiDB ([r2_p1_meta_20261204-053852.txt](results/tidb/r2_p1_meta_20261204-053852.txt)):

```text
{{body:results/tidb/r2_p1_meta_20261204-053852.txt}}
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
| Run at | PostgreSQL 17 {{runat:results/pg17/p1jdbc_20261203-225902.txt}} / PostgreSQL 18 {{runat:results/pg18/p1jdbc_20261203-225908.txt}} / TiDB {{runat:results/tidb/p1jdbc_20261204-053912.txt}} |
| What was run | [java/P1Jdbc.java](java/P1Jdbc.java) |
| Reproduced on TiDB | {{same:results/tidb/p1jdbc_2*.txt :: 3}} |
| PostgreSQL 18 | The only difference from PostgreSQL 17 is that `getDatabaseMajorVersion.Minor` is `18.7` (checked with a diff; not checked by script at generation). Log: [p1jdbc_20261203-225908.txt](results/pg18/p1jdbc_20261203-225908.txt) |

PostgreSQL 17 ([p1jdbc_20261203-225902.txt](results/pg17/p1jdbc_20261203-225902.txt)):

```text
{{body:results/pg17/p1jdbc_20261203-225902.txt}}
```

TiDB ([p1jdbc_20261204-053912.txt](results/tidb/p1jdbc_20261204-053912.txt)):

```text
{{body:results/tidb/p1jdbc_20261204-053912.txt}}
```

### 3.5 JDBC DatabaseMetaData one call at a time (`java/MetaJdbc.java`)

Item 7 of `P1Jdbc` stopped at the `getPrimaryKeys` error, so the JDBC DatabaseMetaData calls were run one at a time. On TiDB, `getPrimaryKeys`, `getIndexInfo` and `getBestRowIdentifier` give `42883` (there is no `information_schema._pg_expandarray`). The row count of `getSchemas`, `getTables`, `getColumns`, `getImportedKeys`, `getExportedKeys`, `getCrossReference`, `getVersionColumns`, `getTablePrivileges`, `getColumnPrivileges`, `getProcedures` and `getTypeInfo` are the same as on PostgreSQL. Looking up `pg_catalog.lower` with `getFunctions` gives 3 rows on PostgreSQL and 1 row on TiDB. We have not checked which tools use these 3 calls. The Spring app's `ddl-auto=validate` passed on TiDB too (section ② above).

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_meta_jdbc_20261204-055402.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_meta_jdbc_20261204-055406.txt}} / TiDB {{runat:results/tidb/r2_meta_jdbc_20261204-055422.txt}} |
| What was run | [java/MetaJdbc.java](java/MetaJdbc.java) |
| Reproduced on TiDB | {{same:results/tidb/r2_meta_jdbc_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_meta_jdbc_20261204-055402.txt|results/pg18/r2_meta_jdbc_20261204-055406.txt}}. Log: [r2_meta_jdbc_20261204-055406.txt](results/pg18/r2_meta_jdbc_20261204-055406.txt) |

PostgreSQL 17 ([r2_meta_jdbc_20261204-055402.txt](results/pg17/r2_meta_jdbc_20261204-055402.txt)):

```text
{{body:results/pg17/r2_meta_jdbc_20261204-055402.txt}}
```

TiDB ([r2_meta_jdbc_20261204-055422.txt](results/tidb/r2_meta_jdbc_20261204-055422.txt)):

```text
{{body:results/tidb/r2_meta_jdbc_20261204-055422.txt}}
```

### 3.5 pg_dump and restoring into PostgreSQL (`harness/run_dump.py`)

With pg_dump 17.12, only `public.r2_dump*` was dumped, schema and data separately, and restored with psql into an empty PostgreSQL 17 database. The dump taken from TiDB restored without errors (2 tables, a sequence, a VIEW, indexes, constraints, data). The differences in the dump contents: there is no `SET default_table_access_method = heap;`, the parentheses in CHECK and VIEW expressions differ (`CHECK ((qty >= 0))` becomes `CHECK (qty >= 0)`, `WHERE (qty > 0)` becomes `WHERE qty > 0`), and `Dumped from database version` is `17.0`.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_p1_dump_20261203-225955.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_dump_20261203-230204.txt}} / TiDB {{runat:results/tidb/r2_p1_dump_20261204-053956.txt}} |
| What was run | [harness/run_dump.py](harness/run_dump.py) |
| Reproduced on TiDB | {{same:results/tidb/r2_p1_dump_2*.txt :: 3}} |
| PostgreSQL 18 | pg_dump 17.12 refuses PostgreSQL 18 with `server version mismatch`, so no dump could be taken. Log: [r2_p1_dump_20261203-230204.txt](results/pg18/r2_p1_dump_20261203-230204.txt) |

PostgreSQL 17 ([r2_p1_dump_20261203-225955.txt](results/pg17/r2_p1_dump_20261203-225955.txt)):

```text
{{body:results/pg17/r2_p1_dump_20261203-225955.txt}}
```

TiDB ([r2_p1_dump_20261204-053956.txt](results/tidb/r2_p1_dump_20261204-053956.txt)):

```text
{{body:results/tidb/r2_p1_dump_20261204-053956.txt}}
```

### `p1-adv-session`

Session-level advisory locks. While A holds the lock, B's `pg_try_advisory_lock` is f, and `pg_advisory_lock` waits until A releases it. No transaction is opened, so the isolation level is not used.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-adv-session_RR_run1_20261203-225530.txt}} / TiDB {{runat:results/tidb/p1-adv-session_RR_run1_20261204-054841.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/p1-adv-session_RR_run1_20261203-225530.json|results/tidb/p1-adv-session_RR_run1_20261204-054841.json}} |
| Reproduced on TiDB | {{same:results/tidb/p1-adv-session_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-adv-session_RR_run1_20261203-225530.json|results/pg18/p1-adv-session_RR_run1_20261203-225608.json}} |

TiDB ([p1-adv-session_RR_run1_20261204-054841.txt](results/tidb/p1-adv-session_RR_run1_20261204-054841.txt); PostgreSQL 17: [p1-adv-session_RR_run1_20261203-225530.txt](results/pg17/p1-adv-session_RR_run1_20261203-225530.txt)):

```text
{{steps:results/tidb/p1-adv-session_RR_run1_20261204-054841.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-adv-session_RC_run1_20261203-225521.txt}} / TiDB {{runat:results/tidb/p1-adv-session_RC_run1_20261204-054801.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/p1-adv-session_RC_run1_20261203-225521.json|results/tidb/p1-adv-session_RC_run1_20261204-054801.json}} |
| Reproduced on TiDB | {{same:results/tidb/p1-adv-session_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-adv-session_RC_run1_20261203-225521.json|results/pg18/p1-adv-session_RC_run1_20261203-225600.json}} |

TiDB ([p1-adv-session_RC_run1_20261204-054801.txt](results/tidb/p1-adv-session_RC_run1_20261204-054801.txt); PostgreSQL 17: [p1-adv-session_RC_run1_20261203-225521.txt](results/pg17/p1-adv-session_RC_run1_20261203-225521.txt)):

```text
{{steps:results/tidb/p1-adv-session_RC_run1_20261204-054801.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/p1-adv-session_RR_run1_20261204-054841.txt}}
```

### `p1-adv-xact`

Transaction-level advisory locks. The lock is held until A's COMMIT, and B's `pg_advisory_xact_lock` waits until A's COMMIT.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-adv-xact_RR_run1_20261203-225546.txt}} / TiDB {{runat:results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/p1-adv-xact_RR_run1_20261203-225546.json|results/tidb/p1-adv-xact_RR_run1_20261204-055004.json}} |
| Reproduced on TiDB | {{same:results/tidb/p1-adv-xact_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-adv-xact_RR_run1_20261203-225546.json|results/pg18/p1-adv-xact_RR_run1_20261203-225624.json}} |

TiDB ([p1-adv-xact_RR_run1_20261204-055004.txt](results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt); PostgreSQL 17: [p1-adv-xact_RR_run1_20261203-225546.txt](results/pg17/p1-adv-xact_RR_run1_20261203-225546.txt)):

```text
{{steps:results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-adv-xact_RC_run1_20261203-225538.txt}} / TiDB {{runat:results/tidb/p1-adv-xact_RC_run1_20261204-054922.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/p1-adv-xact_RC_run1_20261203-225538.json|results/tidb/p1-adv-xact_RC_run1_20261204-054922.json}} |
| Reproduced on TiDB | {{same:results/tidb/p1-adv-xact_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-adv-xact_RC_run1_20261203-225538.json|results/pg18/p1-adv-xact_RC_run1_20261203-225616.json}} |

TiDB ([p1-adv-xact_RC_run1_20261204-054922.txt](results/tidb/p1-adv-xact_RC_run1_20261204-054922.txt); PostgreSQL 17: [p1-adv-xact_RC_run1_20261203-225538.txt](results/pg17/p1-adv-xact_RC_run1_20261203-225538.txt)):

```text
{{steps:results/tidb/p1-adv-xact_RC_run1_20261204-054922.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt}}
```

### `p1-lock-timeout`

B sets `lock_timeout = '1s'` and updates the row that A is updating.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-lock-timeout_RR_run1_20261203-225437.txt}} / TiDB {{runat:results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt}} |
| PostgreSQL 17 vs TiDB | On both, B's UPDATE (step 5) gives `55P03` after about 1 second. The `CONTEXT:  while updating tuple (0,1) in relation "r2_items"` line in PostgreSQL's error is not there on TiDB. The final value is 5 on both |
| Reproduced on TiDB | {{same:results/tidb/p1-lock-timeout_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-lock-timeout_RR_run1_20261203-225437.json|results/pg18/p1-lock-timeout_RR_run1_20261203-225632.json}} |

PostgreSQL 17 ([p1-lock-timeout_RR_run1_20261203-225437.txt](results/pg17/p1-lock-timeout_RR_run1_20261203-225437.txt)):

```text
{{steps:results/pg17/p1-lock-timeout_RR_run1_20261203-225437.txt}}
```

TiDB ([p1-lock-timeout_RR_run1_20261204-055114.txt](results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt)):

```text
{{steps:results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-lock-timeout_RC_run1_20261203-225433.txt}} / TiDB {{runat:results/tidb/p1-lock-timeout_RC_run1_20261204-055042.txt}} |
| PostgreSQL 17 vs TiDB | The same as REPEATABLE READ. The only difference is the `CONTEXT` line |
| Reproduced on TiDB | {{same:results/tidb/p1-lock-timeout_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-lock-timeout_RC_run1_20261203-225433.json|results/pg18/p1-lock-timeout_RC_run1_20261203-225628.json}} |

PostgreSQL 17 ([p1-lock-timeout_RC_run1_20261203-225433.txt](results/pg17/p1-lock-timeout_RC_run1_20261203-225433.txt)):

```text
{{steps:results/pg17/p1-lock-timeout_RC_run1_20261203-225433.txt}}
```

TiDB ([p1-lock-timeout_RC_run1_20261204-055042.txt](results/tidb/p1-lock-timeout_RC_run1_20261204-055042.txt)):

```text
{{steps:results/tidb/p1-lock-timeout_RC_run1_20261204-055042.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt}}
```

### `p1-seq`

2 sessions take numbers alternately from SERIAL, IDENTITY and a plain sequence. A rolls back 1 row, and 1 row of B fails with a NOT NULL violation.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-seq_RR_run1_20261203-225443.txt}} / TiDB {{runat:results/tidb/p1-seq_RR_run1_20261204-055230.txt}} |
| PostgreSQL 17 vs TiDB | Within a few alternating rounds with 2 sessions, the numbers are the same on both (SERIAL gives 1 to 4, then skips the rolled-back 5 and the failed 6 and gives 7 and 8; IDENTITY gives 1 to 3, and the sequence 1 to 3). The only difference is that the error of the NOT NULL violation (step 10) has no `SCHEMA NAME`, `TABLE NAME` or `COLUMN NAME` fields. We did not try the case where several nodes reserve ranges of numbers in bulk, which tends to cause problems in a distributed DB |
| Reproduced on TiDB | {{same:results/tidb/p1-seq_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-seq_RR_run1_20261203-225443.json|results/pg18/p1-seq_RR_run1_20261203-225638.json}} |

PostgreSQL 17 ([p1-seq_RR_run1_20261203-225443.txt](results/pg17/p1-seq_RR_run1_20261203-225443.txt)):

```text
{{steps:results/pg17/p1-seq_RR_run1_20261203-225443.txt}}
```

TiDB ([p1-seq_RR_run1_20261204-055230.txt](results/tidb/p1-seq_RR_run1_20261204-055230.txt)):

```text
{{steps:results/tidb/p1-seq_RR_run1_20261204-055230.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-seq_RC_run1_20261203-225440.txt}} / TiDB {{runat:results/tidb/p1-seq_RC_run1_20261204-055148.txt}} |
| PostgreSQL 17 vs TiDB | The same as REPEATABLE READ |
| Reproduced on TiDB | {{same:results/tidb/p1-seq_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-seq_RC_run1_20261203-225440.json|results/pg18/p1-seq_RC_run1_20261203-225635.json}} |

PostgreSQL 17 ([p1-seq_RC_run1_20261203-225440.txt](results/pg17/p1-seq_RC_run1_20261203-225440.txt)):

```text
{{steps:results/pg17/p1-seq_RC_run1_20261203-225440.txt}}
```

TiDB ([p1-seq_RC_run1_20261204-055148.txt](results/tidb/p1-seq_RC_run1_20261204-055148.txt)):

```text
{{steps:results/tidb/p1-seq_RC_run1_20261204-055148.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/p1-seq_RR_run1_20261204-055230.txt}}
```

---

## Stage 5: rerunning round 1's Cases 1 to 7 on TiDB

At the end of round 2, round 1's Cases 1 to 7 were run on TiDB once each and compared with the first TiDB run of round 1. The build was `20261201-0dbe462`, the same as in round 1 (round 1's logs have no version line, so it was compared with the `version()` in [env_20261203-171516.txt](results/tidb/env_20261203-171516.txt), taken right before Case 1). The log file names start with `s5_` to keep them apart from round 1's logs.

| Case | First TiDB run of round 1 | Rerun | Comparison |
|---|---|---|---|
| `case1_smallint` | [case1_smallint_20261203-171556.txt](results/tidb/case1_smallint_20261203-171556.txt) | [s5_case1_smallint_20261204-060849.txt](results/tidb/s5_case1_smallint_20261204-060849.txt) | {{eq:results/tidb/case1_smallint_20261203-171556.txt|results/tidb/s5_case1_smallint_20261204-060849.txt}} |
| `case2_enum` | [case2_enum_20261203-171601.txt](results/tidb/case2_enum_20261203-171601.txt) | [s5_case2_enum_20261204-060856.txt](results/tidb/s5_case2_enum_20261204-060856.txt) | {{eq:results/tidb/case2_enum_20261203-171601.txt|results/tidb/s5_case2_enum_20261204-060856.txt}} |
| `case3_check` | [case3_check_20261203-171614.txt](results/tidb/case3_check_20261203-171614.txt) | [s5_case3_check_20261204-060905.txt](results/tidb/s5_case3_check_20261204-060905.txt) | Different (below) |
| `case4_serializable` | [case4_serializable_20261203-171619.txt](results/tidb/case4_serializable_20261203-171619.txt) | [s5_case4_serializable_20261204-060911.txt](results/tidb/s5_case4_serializable_20261204-060911.txt) | {{eq:results/tidb/case4_serializable_20261203-171619.txt|results/tidb/s5_case4_serializable_20261204-060911.txt}} |
| `case5_S` | [case5_S_run1_20261203-171638.txt](results/tidb/case5_S_run1_20261203-171638.txt) | [s5_case5_S_run1_20261204-060920.txt](results/tidb/s5_case5_S_run1_20261204-060920.txt) | {{eq:results/tidb/case5_S_run1_20261203-171638.json|results/tidb/s5_case5_S_run1_20261204-060920.json}} |
| `case5_RR` | [case5_RR_run1_20261203-171710.txt](results/tidb/case5_RR_run1_20261203-171710.txt) | [s5_case5_RR_run1_20261204-060930.txt](results/tidb/s5_case5_RR_run1_20261204-060930.txt) | {{eq:results/tidb/case5_RR_run1_20261203-171710.json|results/tidb/s5_case5_RR_run1_20261204-060930.json}} |
| `case6_RR` | [case6_RR_run1_20261203-171741.txt](results/tidb/case6_RR_run1_20261203-171741.txt) | [s5_case6_RR_run1_20261204-060944.txt](results/tidb/s5_case6_RR_run1_20261204-060944.txt) | {{eq:results/tidb/case6_RR_run1_20261203-171741.json|results/tidb/s5_case6_RR_run1_20261204-060944.json}} |
| `case6_RC` | [case6_RC_run1_20261203-171821.txt](results/tidb/case6_RC_run1_20261203-171821.txt) | [s5_case6_RC_run1_20261204-060958.txt](results/tidb/s5_case6_RC_run1_20261204-060958.txt) | {{eq:results/tidb/case6_RC_run1_20261203-171821.json|results/tidb/s5_case6_RC_run1_20261204-060958.json}} |
| `case7-1_RR` | [case7-1_RR_run1_20261203-171901.txt](results/tidb/case7-1_RR_run1_20261203-171901.txt) | [s5_case7-1_RR_run1_20261204-061013.txt](results/tidb/s5_case7-1_RR_run1_20261204-061013.txt) | {{eq:results/tidb/case7-1_RR_run1_20261203-171901.json|results/tidb/s5_case7-1_RR_run1_20261204-061013.json}} |
| `case7-1_RC` | [case7-1_RC_run1_20261203-171942.txt](results/tidb/case7-1_RC_run1_20261203-171942.txt) | [s5_case7-1_RC_run1_20261204-061027.txt](results/tidb/s5_case7-1_RC_run1_20261204-061027.txt) | {{eq:results/tidb/case7-1_RC_run1_20261203-171942.json|results/tidb/s5_case7-1_RC_run1_20261204-061027.json}} |
| `case7-2_RR` | [case7-2_RR_run1_20261203-172023.txt](results/tidb/case7-2_RR_run1_20261203-172023.txt) | [s5_case7-2_RR_run1_20261204-061041.txt](results/tidb/s5_case7-2_RR_run1_20261204-061041.txt) | {{eq:results/tidb/case7-2_RR_run1_20261203-172023.json|results/tidb/s5_case7-2_RR_run1_20261204-061041.json}} |
| `case7-2_RC` | [case7-2_RC_run1_20261203-172104.txt](results/tidb/case7-2_RC_run1_20261203-172104.txt) | [s5_case7-2_RC_run1_20261204-061055.txt](results/tidb/s5_case7-2_RC_run1_20261204-061055.txt) | {{eq:results/tidb/case7-2_RC_run1_20261203-172104.json|results/tidb/s5_case7-2_RC_run1_20261204-061055.json}} |

In Case 3, the output of `information_schema.check_constraints` differed. This view lists the CHECK constraints of the whole schema, so it has 3 more rows: the CHECK constraints of tables that round 2 experiments created and left in the public schema (`ef_main`, `r2app_member`). `ef_main` has a `price_or_stock` with the same name as the one in `products`, so this name appears in 2 rows. The 3 rows of `products` are the same as in round 1. A diff shows that the only other difference is that the `DROP TABLE IF EXISTS products` at the start gives no NOTICE that it skips a missing table (`products` was already there before the rerun).

Case 3 rerun ([s5_case3_check_20261204-060905.txt](results/tidb/s5_case3_check_20261204-060905.txt)):

```text
{{body:results/tidb/s5_case3_check_20261204-060905.txt}}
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
