# Results (round 2): PostgreSQL 17.12 and 18.7 and PostgreSQL-compatible TiDB Cloud Starter

**English** | [日本語](ROUND2-RESULTS.ja.md)

This page has the contents of the round 2 results and the environment of the experiments. The format is the same as round 1's [RESULTS.md](RESULTS.md), and every log excerpt is embedded by script from the files in `results/`. The "3-run match" and "matches PostgreSQL 17" judgments were also checked by script at generation. The number of logs (3 for TiDB) and the exit code at the end of each log (the expected value for experiments that check a failure, 0 for the rest) are checked too. If any of them does not hold, generation stops, so every place where this document says that something matches has passed the check.

The list of differences and their severity is in [FINDINGS.md](FINDINGS.md), the impact seen from apps in [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.md), and the comparison with the official docs in the "Official docs" entry of each finding in FINDINGS.md.

The expected values (SQLSTATEs, rows, command tags, final states) of the main claims of No. 2, 11 and 12 and scenarios 1 and 3 are checked by script at generation in [ROUND3-RESULTS.md](ROUND3-RESULTS.md) and [ROUND4-RESULTS.md](ROUND4-RESULTS.md).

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
- In the TiDB logs, the host name, user name and password of the connection and strings in IPv4 form are replaced with `<redacted>` / `<ip>`. The `Java <ip>` in the Spring logs is the JDK version `21.0.13.1` hit by this redaction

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

| Area | Experiment | Difference between PostgreSQL 17 and TiDB | FINDINGS | Page |
|---|---|---|---|---|
| P0-1 | The round 1 cases on PostgreSQL 18.7 | PostgreSQL 18 differs from 17 only in the catalog rows of Case 3. The rest is the same as 17 | No. 25, 31 | [1](ROUND2-RESULTS-1.md) |
| P0-2 | All error fields (23505, 23503, 23502, 23514, 22001, 22003, 55P03, 40001, 40P01) | On table-constraint violations, the SCHEMA, TABLE, COLUMN and CONSTRAINT fields are empty. There is no LOCATION field. Some DETAILs are missing. 40001 comes at COMMIT. A different session receives 40P01 | No. 12, 16, 34, 35, 37 | [1](ROUND2-RESULTS-1.md) |
| P0-3 | What the app sees before COMMIT | In REPEATABLE READ, UPDATE and `FOR UPDATE` succeed and return old values, and COMMIT gives 40001 | No. 11, 12 | [2](ROUND2-RESULTS-2.md) |
| 3.2 | Control experiments, lock kinds, business patterns | In REPEATABLE READ, locking reads and UPDATEs succeed with snapshot values, ON CONFLICT DO UPDATE succeeds with the values of the committed row, and all of them get 40001 at COMMIT. Some combinations that succeed on PostgreSQL fail on TiDB. `FOR KEY SHARE` waits for updates of non-key columns. READ COMMITTED is the same apart from `FOR KEY SHARE` | No. 10 to 14 | [2](ROUND2-RESULTS-2.md) |
| 3.2 | Parallel experiments | Autocommit and READ COMMITTED are the same. In REPEATABLE READ, 40001 comes at COMMIT. The final values match the numbers of successes. The counts are not numbers to compare with PostgreSQL (see the parallel experiments section in [ROUND2-RESULTS-3.md](ROUND2-RESULTS-3.md)) | No. 12 | [3](ROUND2-RESULTS-3.md) |
| 5.1 | Errors in a transaction | The failed state, SAVEPOINT and JDBC's commit() are the same. COMMIT outside a transaction gives no WARNING | No. 38 | [3](ROUND2-RESULTS-3.md) |
| 5.2 | DDL that is accepted but has no effect | DEFERRABLE UNIQUE does not defer the check to the end of the statement or to COMMIT. EXCLUDE and OVERRIDING SYSTEM VALUE are syntax errors. Deferred foreign keys and statement-level triggers behave as on PostgreSQL (unlike what the official docs say). Row-level security gives the same results as PostgreSQL | No. 17, 22, 23, 33, 34, 40 | [3](ROUND2-RESULTS-3.md) |
| ② | Spring Boot app | Without a setting, Flyway stops. The 40001 at COMMIT is not retried with DataSourceTransactionManager. pgJDBC's constraint name is null | No. 15, 16, 21 | [4](ROUND2-RESULTS-4.md) |
| P1 | ENUM, types, numbers, date-times, identifiers, sessions, metadata, JDBC, pg_dump, sequences, advisory locks | Date-times without an offset are read as UTC, and timestamptz converted to a string is also UTC without an offset. The session of a JDBC connection is UTC. NUMERIC keeps about 29 significant digits and beyond that rounds or gives `22P02`. ENUM comparison and functions, `to_char` date-time patterns, `to_date`, CHAR padding, the `C` collation, the default timeouts, JDBC's `getPrimaryKeys` and others differ. Advisory locks, LISTEN/NOTIFY (same session), sequences (two sessions, a few rounds), `lock_timeout`, restoring a pg_dump into PostgreSQL and `ddl-auto=validate` are the same | No. 2 to 9, 18 to 20, 24, 26 to 30, 35, 41 to 44 | [5](ROUND2-RESULTS-5.md), [6](ROUND2-RESULTS-6.md) |
| Stage 5 | Rerunning round 1's Cases 1 to 7 | The same as round 1. In Case 3, `check_constraints` has more rows, from the CHECK constraints of tables that were left in place | None | [7](ROUND2-RESULTS-7.md) |
