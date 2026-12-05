# Results (round 3): measurements added after the round 2 audit

**English** | [日本語](ROUND3-RESULTS.ja.md)

The record of measurements added after the audit of the round 2 deliverables (consolidated audit, 2026-12-04). They answer M-06 and M-07 (which apps the time zone claims apply to), M-17 (rewriting the job queue scenario) and M-30 (checking expected values by script). The format is the same as [ROUND2-RESULTS.md](ROUND2-RESULTS.md), and the log excerpts were embedded by script from the files in `results/`. The 3-run match, the match with PostgreSQL 17 and the expected values were checked by script at generation. If any of them does not hold, generation stops. An expected-value check looks at whether a given line is there, is not, or how many times it appears. In the JDBC logs, the check is done per connection-method block ((i) to (iii)). In the other logs (psql, two-session experiments), it does not look at which condition a line belongs to. The number of logs (3) and the exit code at the end of each log (0) are checked too. After the round 4 audit (2026-12-04), the JDBC expected values were changed to per-block checks, the checks of the number of logs and of the exit codes were added, and the difference for `DEFAULT CURRENT_TIMESTAMP` is now written as "about 9 hours earlier (the difference rounded to the minute is -32400 s)".

The response to each audit finding is in "Response to the round 2 audit" in [FINDINGS.md](FINDINGS.md).

## Environment

- Each was run 3 times on PostgreSQL 17.12 (local Docker) and TiDB Cloud Starter (PostgreSQL compatible, us-east-1). TiDB build: `20261201-0dbe462` (checked by script in the headers of 12 logs)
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

- PostgreSQL 17: 3 runs give the same output: `results/pg17/r3_tz_jdbc_20261204-104510.txt`, `results/pg17/r3_tz_jdbc_20261204-104520.txt`, `results/pg17/r3_tz_jdbc_20261204-104525.txt`
- TiDB: 3 runs give the same output: `results/tidb/r3_tz_jdbc_20261204-104618.txt`, `results/tidb/r3_tz_jdbc_20261204-104654.txt`, `results/tidb/r3_tz_jdbc_20261204-104715.txt`
- Expected values on PostgreSQL 17 (checked by script, per connection-method block):
  - block (i) has a line `SHOW TimeZone right after connecting: Asia/Tokyo`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line containing `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s`, a line containing `insert b setString("2026-12-03 12:00:00"): error 42804`, a line containing `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s`, a line containing `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s`, a line containing `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s`, a line containing `1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)`, a line containing `2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00` (checked in 3 logs)
  - block (ii) has a line `SHOW TimeZone right after connecting: Asia/Tokyo`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line containing `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s`, a line containing `insert b setString("2026-12-03 12:00:00"): error 42804`, a line containing `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s`, a line containing `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s`, a line containing `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s`, no line containing `M-07` (checked in 3 logs)
  - block (iii) has a line `SHOW TimeZone right after connecting: Asia/Tokyo`, a line `SHOW TimeZone after SET TIME ZONE: Asia/Tokyo`, a line containing `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s`, a line containing `insert b setString("2026-12-03 12:00:00"): error 42804`, a line containing `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s`, a line containing `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s`, a line containing `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s`, a line containing `1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)`, a line containing `2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00` (checked in 3 logs)
- Expected values on TiDB (checked by script, per connection-method block):
  - block (i) has a line `SHOW TimeZone right after connecting: UTC`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line containing `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s`, a line containing `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s`, a line containing `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s`, a line containing `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s`, a line containing `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s`, a line containing `1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: -32400 s`, a line containing `2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00`, no line containing `error` (checked in 3 logs)
  - block (ii) has a line `SHOW TimeZone right after connecting: Asia/Tokyo`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line containing `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s`, a line containing `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s`, a line containing `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s`, a line containing `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s`, a line containing `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s`, no line containing `M-07`, no line containing `error` (checked in 3 logs)
  - block (iii) has a line `SHOW TimeZone right after connecting: UTC`, a line `SHOW TimeZone after SET TIME ZONE: Asia/Tokyo`, a line containing `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s`, a line containing `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s`, a line containing `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s`, a line containing `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s`, a line containing `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s`, a line containing `1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: -32400 s`, a line containing `2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00`, no line containing `error` (checked in 3 logs)

TiDB, run 1 (`results/tidb/r3_tz_jdbc_20261204-104618.txt`):

```text
JVM: user.timezone=Asia/Tokyo, default zone Asia/Tokyo
== (i) connect as is
  SHOW TimeZone right after connecting: UTC
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: -32400 s
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: UTC
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: -32400 s
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00

# exit code: 0
```

PostgreSQL 17, run 1 (`results/pg17/r3_tz_jdbc_20261204-104510.txt`):

```text
JVM: user.timezone=Asia/Tokyo, default zone Asia/Tokyo
== (i) connect as is
  SHOW TimeZone right after connecting: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: Asia/Tokyo
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00

# exit code: 0
```

## M-07: an Asia/Tokyo session in psql

The SQL is [sql/r3_ts_psql.sql](sql/r3_ts_psql.sql). The table definition is the same as Java's `r3_ts`. The current time itself changes on every run, so the difference from the Tokyo wall clock (the epoch of `now()` plus 32400 s) is printed in minutes. `extract(epoch FROM timestamp)` counts a value without a time zone as a UTC time.

- PostgreSQL 17: 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/pg17/r3_ts_psql_20261204-104527.txt`, `results/pg17/r3_ts_psql_20261204-104529.txt`, `results/pg17/r3_ts_psql_20261204-104531.txt`
- TiDB: 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r3_ts_psql_20261204-104722.txt`, `results/tidb/r3_ts_psql_20261204-104728.txt`, `results/tidb/r3_ts_psql_20261204-104734.txt`
- Expected values on PostgreSQL 17 (checked by script): the output has a line `0 |          0 |                  0 |                0` (checked in 3 logs)
- Expected values on TiDB (checked by script): the output has a line `-540 |       -540 |                  0 |                0` (checked in 3 logs)

TiDB, run 1 (`results/tidb/r3_ts_psql_20261204-104722.txt`):

```text
-- 第3ラウンド（監査 M-07 の 3）。タイムゾーンなしの timestamp 列の DEFAULT CURRENT_TIMESTAMP を、psql の Asia/Tokyo のセッションで入れる
-- 表の定義は java/R3TzJdbc.java の r3_ts と同じ
-- 現在時刻そのものは実行のたびに変わるので出さない。東京の壁時計との差を分で出す
-- 東京の壁時計は、now() の絶対時刻（エポック秒）に 32400 秒を足して作る。extract(epoch FROM timestamp) は、タイムゾーンなしの値を UTC の時刻として数える
DROP TABLE IF EXISTS r3_ts;
NOTICE:  00000: table "r3_ts" does not exist, skipping
DROP TABLE
CREATE TABLE r3_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ldt TIMESTAMP
);
CREATE TABLE
SHOW TimeZone;
 timezone 
----------
 UTC
(1 row)

SET TIME ZONE 'Asia/Tokyo';
SET
SHOW TimeZone;
  timezone  
------------
 Asia/Tokyo
(1 row)

INSERT INTO r3_ts (id) VALUES (1);
INSERT 0 1
SELECT
  round((extract(epoch FROM created_at) - (extract(epoch FROM now()) + 32400)) / 60)::int AS created_at_min,
  round((extract(epoch FROM now()::timestamp) - (extract(epoch FROM now()) + 32400)) / 60)::int AS now_ts_min,
  round((extract(epoch FROM LOCALTIMESTAMP) - (extract(epoch FROM now()) + 32400)) / 60)::int AS localtimestamp_min,
  round((extract(epoch FROM (now() AT TIME ZONE 'Asia/Tokyo')) - (extract(epoch FROM now()) + 32400)) / 60)::int AS at_time_zone_min
FROM r3_ts WHERE id = 1;
 created_at_min | now_ts_min | localtimestamp_min | at_time_zone_min 
----------------+------------+--------------------+------------------
           -540 |       -540 |                  0 |                0
(1 row)

DROP TABLE r3_ts;
DROP TABLE

# psql exit code: 0
```

On PostgreSQL 17, all four values in the result row were `0` (see the expected-value check above).

## M-17: job queue (processing two jobs in a row in one transaction)

Round 2's `r2-queue-stale` had worker B read `count(*)` before taking a job, and the audit pointed out that this was contrived. Here, worker B processes two jobs in a row in one transaction. While B has taken job 1 and is processing it, worker A takes the next free job, job 2, finishes it and commits. After that, B finishes job 1 and goes for the next job in the same transaction. The definition is `r3_queue_batch` in [harness/scenarios.py](harness/scenarios.py). The table is `r2_jobs`, the same as in `r2-queue-stale` (jobs 1 to 3 are `new`).

- PostgreSQL 17, REPEATABLE READ: 3 runs match in the SQL, output and waiting of every step: `results/pg17/r3-queue-batch_RR_run1_20261204-104534.txt`, `results/pg17/r3-queue-batch_RR_run2_20261204-104537.txt`, `results/pg17/r3-queue-batch_RR_run3_20261204-104540.txt`
- TiDB, REPEATABLE READ: 3 runs match in the SQL, output and waiting of every step: `results/tidb/r3-queue-batch_RR_run1_20261204-104755.txt`, `results/tidb/r3-queue-batch_RR_run2_20261204-104805.txt`, `results/tidb/r3-queue-batch_RR_run3_20261204-104815.txt`
- PostgreSQL 17, READ COMMITTED: 3 runs match in the SQL, output and waiting of every step: `results/pg17/r3-queue-batch_RC_run1_20261204-104543.txt`, `results/pg17/r3-queue-batch_RC_run2_20261204-104546.txt`, `results/pg17/r3-queue-batch_RC_run3_20261204-104549.txt`
- TiDB, READ COMMITTED: 3 runs match in the SQL, output and waiting of every step: `results/tidb/r3-queue-batch_RC_run1_20261204-104825.txt`, `results/tidb/r3-queue-batch_RC_run2_20261204-104835.txt`, `results/tidb/r3-queue-batch_RC_run3_20261204-104845.txt`
- PostgreSQL 17 and TiDB in READ COMMITTED: The same apart from LOCATION lines (checked by script)
- Expected values on PostgreSQL 17, REPEATABLE READ (checked by script): the output of step 8 has a line containing `40001` (checked in 3 logs); the output of step 10 has a line `1 | new`, a line `2 | done`, a line `3 | new` (checked in 3 logs)
- Expected values on TiDB, REPEATABLE READ (checked by script): the output of step 8 has no line containing `ERROR`, exactly 1 line `2` (checked in 3 logs); the output of step 9 has a line containing `40001` (checked in 3 logs); the output of step 10 has a line `1 | new`, a line `2 | done`, a line `3 | new` (checked in 3 logs)

TiDB, REPEATABLE READ, run 1 (`results/tidb/r3-queue-batch_RR_run1_20261204-104755.txt`):

```text
## r3-queue-batch / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.139s, done   2.332s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.332s, done   2.530s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
step  3 A  [sent   2.530s, done   2.721s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  4 A  [sent   2.721s, done   2.923s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
step  5 A  [sent   2.923s, done   3.121s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 2;
        | UPDATE 1
step  6 A  [sent   3.121s, done   3.317s]
        | COMMIT;
        | COMMIT
step  7 B  [sent   3.317s, done   3.513s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 1;
        | UPDATE 1
step  8 B  [sent   3.513s, done   3.708s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
step  9 B  [sent   3.708s, done   3.903s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 10 A  [sent   3.903s, done   4.099s]
        | SELECT id, status FROM r2_jobs ORDER BY id;
        |  id | status 
        | ----+--------
        |   1 | new
        |   2 | done
        |   3 | new
        | (3 rows)
        |
```

PostgreSQL 17, REPEATABLE READ, run 1 (`results/pg17/r3-queue-batch_RR_run1_20261204-104534.txt`):

```text
## r3-queue-batch / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   0.639s, done   0.642s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.642s, done   0.645s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
step  3 A  [sent   0.645s, done   0.648s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  4 A  [sent   0.648s, done   0.651s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
step  5 A  [sent   0.651s, done   0.654s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 2;
        | UPDATE 1
step  6 A  [sent   0.654s, done   0.657s]
        | COMMIT;
        | COMMIT
step  7 B  [sent   0.657s, done   0.660s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 1;
        | UPDATE 1
step  8 B  [sent   0.660s, done   0.662s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  9 B  [sent   0.662s, done   0.664s]
        | ROLLBACK;
        | ROLLBACK
step 10 A  [sent   0.665s, done   0.668s]
        | SELECT id, status FROM r2_jobs ORDER BY id;
        |  id | status 
        | ----+--------
        |   1 | new
        |   2 | done
        |   3 | new
        | (3 rows)
        |
```

On TiDB, B receives at step 8 job 2, which A has already finished. In this experiment B commits without processing job 2, but if the app processes the jobs it receives, work that leaves effects outside the database, such as sending email, runs twice, once by A and once by B. B's COMMIT fails with `40001`, so the `done` that B set on job 1 at step 7 is also undone, and job 1 stays `new`. On PostgreSQL, B's `done` on job 1 is undone as well, but B stops at step 8, before processing job 2. In READ COMMITTED, step 8 returned job 3 on both.

## Expected values of the main round 2 claims (M-30)

Getting the same result 3 times shows reproducibility, not that it is the intended result (3 runs that all hit an unintended error also match). For the claims used in the article and the reports, the expected SQLSTATEs, rows, command tags and final states were checked by script. The number in parentheses is the number of logs checked. Some PostgreSQL 17 experiments were run only once.

### No. 2: input without an offset (`r2_probe_tz`, Asia/Tokyo session)

- PostgreSQL 17: the output has a line containing `naive         | 2026-12-03 12:00:00+09 | 1796266800`, a line containing `offset+09     | 2026-12-03 12:00:00+09 | 1796266800`, a line containing `prepared      | 2026-12-03 12:00:00+09 | 1796266800`, a line containing `ts_column     | 2026-12-03 12:00:00+09 | 1796266800`, a line containing `via_timestamp | 2026-12-03 12:00:00+09 | 1796266800` (checked in 1 log)
- TiDB: the output has a line containing `naive         | 2026-12-03 21:00:00+09 | 1796299200`, a line containing `offset+09     | 2026-12-03 12:00:00+09 | 1796266800`, a line containing `prepared      | 2026-12-03 21:00:00+09 | 1796299200`, a line containing `ts_column     | 2026-12-03 21:00:00+09 | 1796299200`, a line containing `via_timestamp | 2026-12-03 21:00:00+09 | 1796299200` (checked in 3 logs)

### No. 11: `FOR UPDATE` in REPEATABLE READ returns an old value (`mr-forupdate`)

- PostgreSQL 17: the output of step 4 has a line containing `40001` (checked in 3 logs); the output of step 10 has a line `1 | 1` (checked in 3 logs)
- TiDB: the output of step 4 has no line containing `ERROR`, a line `1 | 0` (checked in 3 logs); the output of step 8 has a line `UPDATE 1` (checked in 3 logs); the output of step 9 has a line containing `40001` (checked in 3 logs); the output of step 10 has a line `1 | 1` (checked in 3 logs)

### No. 12: an UPDATE in REPEATABLE READ reports success, and `40001` comes at COMMIT

- Round 1 Case 7-1, PostgreSQL 17: the output of step 6 has a line containing `40001` (checked in 1 log); the output of step 9 has a line `90` (checked in 1 log)
- Round 1 Case 7-1, TiDB: the output of step 6 has a line `UPDATE 1`, no line containing `ERROR` (checked in 3 logs); the output of step 8 has a line containing `40001` (checked in 3 logs); the output of step 9 has a line `90` (checked in 3 logs)
- `RETURNING`, PostgreSQL 17: the output of step 6 has a line containing `40001` (checked in 1 log)
- `RETURNING`, TiDB: the output of step 6 has a line `80`, a line `UPDATE 1` (checked in 3 logs); the output of step 10 has a line containing `40001` (checked in 3 logs); the output of step 11 has a line `90` (checked in 3 logs)
- `version` column, PostgreSQL 17: the output of step 7 has a line containing `40001` (checked in 1 log)
- `version` column, TiDB: the output of step 7 has a line `UPDATE 1` (checked in 3 logs); the output of step 8 has a line containing `40001` (checked in 3 logs); the output of step 9 has a line `5 |       1` (checked in 3 logs)
- `ON CONFLICT DO UPDATE`, PostgreSQL 17: the output of step 4 has a line containing `40001` (checked in 1 log)
- `ON CONFLICT DO UPDATE`, TiDB: the output of step 4 has a line `a+b`, a line `INSERT 0 1` (checked in 3 logs); the output of step 7 has a line containing `40001` (checked in 3 logs); the output of step 8 has a line `1 | a` (checked in 3 logs)

### Scenario 1: reserving stock (`r2-stock`, REPEATABLE READ)

- PostgreSQL 17: the output of step 4 has a line containing `40001` (checked in 1 log); the output of step 9 has exactly 1 line `0` (checked in 1 log)
- TiDB: the output of step 4 has a line `UPDATE 1`, exactly 1 line `0` (checked in 3 logs); the output of step 8 has a line containing `40001` (checked in 3 logs); the output of step 9 has exactly 1 line `0` (checked in 3 logs)

### Scenario 3: job queue (`r2-queue-stale`, REPEATABLE READ)

- PostgreSQL 17: the output of step 4 has a line containing `40001` (checked in 1 log); the output of step 6 has a line `1 | done`, a line `2 | new`, a line `3 | new` (checked in 1 log)
- TiDB: the output of step 4 has no line containing `ERROR`, exactly 1 line `1` (checked in 3 logs); the output of step 5 has a line containing `40001` (checked in 3 logs); the output of step 6 has a line `1 | done`, a line `2 | new`, a line `3 | new` (checked in 3 logs)

The expected values of processing two jobs in one transaction (M-17) are in the M-17 section above.
