# Results (round 3): measurements added after the round 2 audit

**English** | [日本語](ROUND3-RESULTS.ja.md)

The record of measurements added after the audit of the round 2 deliverables (consolidated audit, 2026-12-04). They answer M-06 and M-07 (which apps the time zone claims apply to), M-17 (rewriting the job queue scenario) and M-30 (checking expected values by script). The format is the same as [ROUND2-RESULTS.md](ROUND2-RESULTS.md), and the log excerpts were embedded by script from the files in `results/`. The 3-run match, the match with PostgreSQL 17 and the expected values were checked by script at generation. If any of them does not hold, generation stops. An expected-value check looks at whether a given line is there, is not, or how many times it appears. In the JDBC logs, the check is done per connection-method block ((i) to (iii)). In the other logs (psql, two-session experiments), it does not look at which condition a line belongs to. The number of logs (3) and the exit code at the end of each log (0) are checked too. After the round 4 audit (2026-12-04), the JDBC expected values were changed to per-block checks, the checks of the number of logs and of the exit codes were added, and the difference for `DEFAULT CURRENT_TIMESTAMP` is now written as "about 9 hours earlier (the difference rounded to the minute is -32400 s)".

The response to each audit finding is in "Response to the round 2 audit" in [FINDINGS.md](FINDINGS.md).

## Environment

- Each was run 3 times on PostgreSQL 17.12 (local Docker) and TiDB Cloud Starter (PostgreSQL compatible, us-east-1). TiDB build: {{build:results/tidb/r3*.txt}}
- Java is `eclipse-temurin:21-jdk` (OpenJDK 21.0.13.1) with pgJDBC 42.7.15. The JVM was started with `-Duser.timezone=Asia/Tokyo`
- Items that compare with the current time print the difference rounded to the minute, so that the value does not change from run to run (Java prints it in seconds, rounded to units of 60 seconds)

## Summary

| Experiment | PostgreSQL 17 | TiDB |
|---|---|---|
| M-06 With JDBC, write "2026-12-03 12:00 in Tokyo" to a timestamptz column. Connections: (i) plain, (ii) `options=-c%20TimeZone=Asia/Tokyo` in the URL, (iii) `SET TIME ZONE 'Asia/Tokyo'` after connecting | With all three, `setString` is rejected with `42804`, and the other 4 ways give the right time | The session is UTC in (i) and Asia/Tokyo in (ii) and (iii). With all three, `setObject(LocalDateTime)`, `setString` and the literal in the SQL text are +32400 s (9 hours later). `setTimestamp` and `setObject(OffsetDateTime)` give the right time |
| M-07 `DEFAULT CURRENT_TIMESTAMP` of a timestamp (without time zone) column | In (i) and (iii), the same wall clock as the JVM's `LocalDateTime.now()` | In (i) and (iii), about 9 hours earlier than `LocalDateTime.now()` (the difference rounded to the minute is -32400 s; the UTC wall clock) |
| M-07 Write a `LocalDateTime` to a timestamp column and read it back | Stays `2026-12-03T12:00` | Same |
| M-07 In psql after `SET TIME ZONE 'Asia/Tokyo'`, compare with the Tokyo wall clock | `DEFAULT CURRENT_TIMESTAMP`, `now()::timestamp`, `LOCALTIMESTAMP` and `now() AT TIME ZONE 'Asia/Tokyo'` are all 0 minutes apart | `DEFAULT CURRENT_TIMESTAMP` and `now()::timestamp` are -540 minutes. `LOCALTIMESTAMP` and `now() AT TIME ZONE 'Asia/Tokyo'` are 0 minutes apart |
| M-17 Job queue. Process two jobs in a row in one transaction (REPEATABLE READ) | B's second take is `40001` | B's second take returns job 2, which A has finished. `40001` at B's COMMIT |
| M-17 The same steps (READ COMMITTED) | B takes job 3, and COMMIT succeeds | Same |

What we found:

- No. 2 (input without an offset is read as UTC) also hits ordinary JDBC use. With the session time zone set to Asia/Tokyo ((ii) and (iii)), `LocalDateTime` and the literal were still 9 hours off. Setting the session TimeZone is not a workaround for this input. Round 2's FINDINGS.md said "the JDBC shift happens from No. 7 alone (the JDBC session is UTC)" and did not separate it from No. 2. The shift remained with the session in Asia/Tokyo, so the JDBC shift happens through No. 2 even without No. 7
- A timestamp column with `DEFAULT CURRENT_TIMESTAMP` gets the UTC wall clock even with the session in Asia/Tokyo. The same in psql, where `now()::timestamp` also returned the UTC wall clock. `LOCALTIMESTAMP` and `now() AT TIME ZONE 'Asia/Tokyo'` returned the Tokyo wall clock
- The round trip of writing a `LocalDateTime` to a timestamp column and reading it back was not shifted on either
- The `options` setting of (ii) was applied to the session TimeZone on TiDB too (`SHOW TimeZone` is Asia/Tokyo)
- The job queue showed the same difference as round 2's `r2-queue-stale` when two jobs are processed in a row in one REPEATABLE READ transaction

## M-06, M-07: JDBC

The program is [java/R3TzJdbc.java](java/R3TzJdbc.java). With each of the three connections, it writes to a timestamptz column in 5 ways and prints, in seconds, the difference between the stored epoch and 1796266800 (12:00 in Tokyo). In (i) and (iii) it then tries a timestamp column.

- PostgreSQL 17: {{same:results/pg17/r3_tz_jdbc_*.txt :: 3}}
- TiDB: {{same:results/tidb/r3_tz_jdbc_*.txt :: 3}}
- Expected values on PostgreSQL 17 (checked by script, per connection-method block):
  - {{expectb:results/pg17/r3_tz_jdbc_*.txt :: (i) :: =SHOW TimeZone right after connecting: Asia/Tokyo :: !SHOW TimeZone after SET TIME ZONE :: a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s :: insert b setString("2026-12-03 12:00:00"): error 42804 :: c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s :: d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s :: e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s :: 1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock) :: 2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00}}
  - {{expectb:results/pg17/r3_tz_jdbc_*.txt :: (ii) :: =SHOW TimeZone right after connecting: Asia/Tokyo :: !SHOW TimeZone after SET TIME ZONE :: a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s :: insert b setString("2026-12-03 12:00:00"): error 42804 :: c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s :: d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s :: e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s :: !M-07}}
  - {{expectb:results/pg17/r3_tz_jdbc_*.txt :: (iii) :: =SHOW TimeZone right after connecting: Asia/Tokyo :: =SHOW TimeZone after SET TIME ZONE: Asia/Tokyo :: a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s :: insert b setString("2026-12-03 12:00:00"): error 42804 :: c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s :: d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s :: e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s :: 1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock) :: 2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00}}
- Expected values on TiDB (checked by script, per connection-method block):
  - {{expectb:results/tidb/r3_tz_jdbc_*.txt :: (i) :: =SHOW TimeZone right after connecting: UTC :: !SHOW TimeZone after SET TIME ZONE :: a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s :: b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s :: c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s :: d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s :: e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s :: 1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: -32400 s :: 2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00 :: !error}}
  - {{expectb:results/tidb/r3_tz_jdbc_*.txt :: (ii) :: =SHOW TimeZone right after connecting: Asia/Tokyo :: !SHOW TimeZone after SET TIME ZONE :: a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s :: b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s :: c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s :: d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s :: e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s :: !M-07 :: !error}}
  - {{expectb:results/tidb/r3_tz_jdbc_*.txt :: (iii) :: =SHOW TimeZone right after connecting: UTC :: =SHOW TimeZone after SET TIME ZONE: Asia/Tokyo :: a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s :: b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s :: c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s :: d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s :: e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s :: 1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: -32400 s :: 2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00 :: !error}}

TiDB, run 1 (`results/tidb/r3_tz_jdbc_20261204-104618.txt`):

```text
{{body:results/tidb/r3_tz_jdbc_20261204-104618.txt}}
```

PostgreSQL 17, run 1 (`results/pg17/r3_tz_jdbc_20261204-104510.txt`):

```text
{{body:results/pg17/r3_tz_jdbc_20261204-104510.txt}}
```

## M-07: an Asia/Tokyo session in psql

The SQL is [sql/r3_ts_psql.sql](sql/r3_ts_psql.sql). The table definition is the same as Java's `r3_ts`. The current time itself changes on every run, so the difference from the Tokyo wall clock (the epoch of `now()` plus 32400 s) is printed in minutes. `extract(epoch FROM timestamp)` counts a value without a time zone as a UTC time.

- PostgreSQL 17: {{same:results/pg17/r3_ts_psql_*.txt :: 3}}
- TiDB: {{same:results/tidb/r3_ts_psql_*.txt :: 3}}
- Expected values on PostgreSQL 17 (checked by script): {{expectl:results/pg17/r3_ts_psql_*.txt :: =0 |          0 |                  0 |                0}}
- Expected values on TiDB (checked by script): {{expectl:results/tidb/r3_ts_psql_*.txt :: =-540 |       -540 |                  0 |                0}}

TiDB, run 1 (`results/tidb/r3_ts_psql_20261204-104722.txt`):

```text
{{body:results/tidb/r3_ts_psql_20261204-104722.txt}}
```

On PostgreSQL 17, all four values in the result row were `0` (see the expected-value check above).

## M-17: job queue (processing two jobs in a row in one transaction)

Round 2's `r2-queue-stale` had worker B read `count(*)` before taking a job, and the audit pointed out that this was contrived. Here, worker B processes two jobs in a row in one transaction. While B has taken job 1 and is processing it, worker A takes the next free job, job 2, finishes it and commits. After that, B finishes job 1 and goes for the next job in the same transaction. The definition is `r3_queue_batch` in [harness/scenarios.py](harness/scenarios.py). The table is `r2_jobs`, the same as in `r2-queue-stale` (jobs 1 to 3 are `new`).

- PostgreSQL 17, REPEATABLE READ: {{same:results/pg17/r3-queue-batch_RR_run*.json :: 3}}
- TiDB, REPEATABLE READ: {{same:results/tidb/r3-queue-batch_RR_run*.json :: 3}}
- PostgreSQL 17, READ COMMITTED: {{same:results/pg17/r3-queue-batch_RC_run*.json :: 3}}
- TiDB, READ COMMITTED: {{same:results/tidb/r3-queue-batch_RC_run*.json :: 3}}
- PostgreSQL 17 and TiDB in READ COMMITTED: {{eq:results/pg17/r3-queue-batch_RC_run1_20261204-104543.json|results/tidb/r3-queue-batch_RC_run1_20261204-104825.json}}
- Expected values on PostgreSQL 17, REPEATABLE READ (checked by script): {{expect:results/pg17/r3-queue-batch_RR_run*.json :: 8 :: 40001}}; {{expect:results/pg17/r3-queue-batch_RR_run*.json :: 10 :: =1 | new :: =2 | done :: =3 | new}}
- Expected values on TiDB, REPEATABLE READ (checked by script): {{expect:results/tidb/r3-queue-batch_RR_run*.json :: 8 :: !ERROR :: #1 =2}}; {{expect:results/tidb/r3-queue-batch_RR_run*.json :: 9 :: 40001}}; {{expect:results/tidb/r3-queue-batch_RR_run*.json :: 10 :: =1 | new :: =2 | done :: =3 | new}}

TiDB, REPEATABLE READ, run 1 (`results/tidb/r3-queue-batch_RR_run1_20261204-104755.txt`):

```text
{{steps:results/tidb/r3-queue-batch_RR_run1_20261204-104755.txt}}
```

PostgreSQL 17, REPEATABLE READ, run 1 (`results/pg17/r3-queue-batch_RR_run1_20261204-104534.txt`):

```text
{{steps:results/pg17/r3-queue-batch_RR_run1_20261204-104534.txt}}
```

On TiDB, B receives at step 8 job 2, which A has already finished. In this experiment B commits without processing job 2, but if the app processes the jobs it receives, work that leaves effects outside the database, such as sending email, runs twice, once by A and once by B. B's COMMIT fails with `40001`, so the `done` that B set on job 1 at step 7 is also undone, and job 1 stays `new`. On PostgreSQL, B's `done` on job 1 is undone as well, but B stops at step 8, before processing job 2. In READ COMMITTED, step 8 returned job 3 on both.

## Expected values of the main round 2 claims (M-30)

Getting the same result 3 times shows reproducibility, not that it is the intended result (3 runs that all hit an unintended error also match). For the claims used in the article and the reports, the expected SQLSTATEs, rows, command tags and final states were checked by script. The number in parentheses is the number of logs checked. Some PostgreSQL 17 experiments were run only once.

### No. 2: input without an offset (`r2_probe_tz`, Asia/Tokyo session)

- PostgreSQL 17: {{expectl:results/pg17/r2_probe_tz_*.txt :: naive         | 2026-12-03 12:00:00+09 | 1796266800 :: offset+09     | 2026-12-03 12:00:00+09 | 1796266800 :: prepared      | 2026-12-03 12:00:00+09 | 1796266800 :: ts_column     | 2026-12-03 12:00:00+09 | 1796266800 :: via_timestamp | 2026-12-03 12:00:00+09 | 1796266800}}
- TiDB: {{expectl:results/tidb/r2_probe_tz_*.txt :: naive         | 2026-12-03 21:00:00+09 | 1796299200 :: offset+09     | 2026-12-03 12:00:00+09 | 1796266800 :: prepared      | 2026-12-03 21:00:00+09 | 1796299200 :: ts_column     | 2026-12-03 21:00:00+09 | 1796299200 :: via_timestamp | 2026-12-03 21:00:00+09 | 1796299200}}

### No. 11: `FOR UPDATE` in REPEATABLE READ returns an old value (`mr-forupdate`)

- PostgreSQL 17: {{expect:results/pg17/mr-forupdate_RR_run*.json :: 4 :: 40001}}; {{expect:results/pg17/mr-forupdate_RR_run*.json :: 10 :: =1 | 1}}
- TiDB: {{expect:results/tidb/mr-forupdate_RR_run*.json :: 4 :: !ERROR :: =1 | 0}}; {{expect:results/tidb/mr-forupdate_RR_run*.json :: 8 :: =UPDATE 1}}; {{expect:results/tidb/mr-forupdate_RR_run*.json :: 9 :: 40001}}; {{expect:results/tidb/mr-forupdate_RR_run*.json :: 10 :: =1 | 1}}

### No. 12: an UPDATE in REPEATABLE READ reports success, and `40001` comes at COMMIT

- Round 1 Case 7-1, PostgreSQL 17: {{expect:results/pg17/case7-1_RR_run*.json :: 6 :: 40001}}; {{expect:results/pg17/case7-1_RR_run*.json :: 9 :: =90}}
- Round 1 Case 7-1, TiDB: {{expect:results/tidb/case7-1_RR_run*.json :: 6 :: =UPDATE 1 :: !ERROR}}; {{expect:results/tidb/case7-1_RR_run*.json :: 8 :: 40001}}; {{expect:results/tidb/case7-1_RR_run*.json :: 9 :: =90}}
- `RETURNING`, PostgreSQL 17: {{expect:results/pg17/r2-c7-returning_RR_run*.json :: 6 :: 40001}}
- `RETURNING`, TiDB: {{expect:results/tidb/r2-c7-returning_RR_run*.json :: 6 :: =80 :: =UPDATE 1}}; {{expect:results/tidb/r2-c7-returning_RR_run*.json :: 10 :: 40001}}; {{expect:results/tidb/r2-c7-returning_RR_run*.json :: 11 :: =90}}
- `version` column, PostgreSQL 17: {{expect:results/pg17/r2-version_RR_run*.json :: 7 :: 40001}}
- `version` column, TiDB: {{expect:results/tidb/r2-version_RR_run*.json :: 7 :: =UPDATE 1}}; {{expect:results/tidb/r2-version_RR_run*.json :: 8 :: 40001}}; {{expect:results/tidb/r2-version_RR_run*.json :: 9 :: =5 |       1}}
- `ON CONFLICT DO UPDATE`, PostgreSQL 17: {{expect:results/pg17/r2-upsert-update_RR_run*.json :: 4 :: 40001}}
- `ON CONFLICT DO UPDATE`, TiDB: {{expect:results/tidb/r2-upsert-update_RR_run*.json :: 4 :: =a+b :: =INSERT 0 1}}; {{expect:results/tidb/r2-upsert-update_RR_run*.json :: 7 :: 40001}}; {{expect:results/tidb/r2-upsert-update_RR_run*.json :: 8 :: =1 | a}}

### Scenario 1: reserving stock (`r2-stock`, REPEATABLE READ)

- PostgreSQL 17: {{expect:results/pg17/r2-stock_RR_run*.json :: 4 :: 40001}}; {{expect:results/pg17/r2-stock_RR_run*.json :: 9 :: #1 =0}}
- TiDB: {{expect:results/tidb/r2-stock_RR_run*.json :: 4 :: =UPDATE 1 :: #1 =0}}; {{expect:results/tidb/r2-stock_RR_run*.json :: 8 :: 40001}}; {{expect:results/tidb/r2-stock_RR_run*.json :: 9 :: #1 =0}}

### Scenario 3: job queue (`r2-queue-stale`, REPEATABLE READ)

- PostgreSQL 17: {{expect:results/pg17/r2-queue-stale_RR_run*.json :: 4 :: 40001}}; {{expect:results/pg17/r2-queue-stale_RR_run*.json :: 6 :: =1 | done :: =2 | new :: =3 | new}}
- TiDB: {{expect:results/tidb/r2-queue-stale_RR_run*.json :: 4 :: !ERROR :: #1 =1}}; {{expect:results/tidb/r2-queue-stale_RR_run*.json :: 5 :: 40001}}; {{expect:results/tidb/r2-queue-stale_RR_run*.json :: 6 :: =1 | done :: =2 | new :: =3 | new}}

The expected values of processing two jobs in one transaction (M-17) are in the M-17 section above.
