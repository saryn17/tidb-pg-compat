# Results (round 4): measurements added after the round 3 audit

**English** | [日本語](ROUND4-RESULTS.ja.md)

The record of measurements added after the audit of the round 3 deliverables (consolidated audit of round 3, 2026-12-04). They answer F-01 (compare, in the same column, a time that came from a DEFAULT with a time the app wrote), F-02 (the workarounds `LOCALTIMESTAMP` and `now() AT TIME ZONE 'Asia/Tokyo'` placed in column DEFAULTs), F-04 (do not print the audit's numbers), F-06 (`tidb_version()`) and F-07 (pgJDBC's `stringtype=unspecified`). The format is the same as [ROUND3-RESULTS.md](ROUND3-RESULTS.md), and the log excerpts were embedded by script from the files in `results/`. The 3-run match and the expected values were checked by script at generation. If any of them does not hold, generation stops. An expected-value check looks at whether a given line is there, is not, or how many times it appears. In the JDBC logs, the check is done per connection-method block ((i) to (iv)). In the psql logs, it does not look at which condition a line belongs to. The number of logs (3) and the exit code at the end of each log (0) are checked too.

The response to each audit finding is in "Response to the round 3 audit" in [FINDINGS.md](FINDINGS.md). After the round 4 audit (2026-12-04), the JDBC expected values were changed to per-block checks, the checks of the number of logs and of the exit codes were added, and the wording of differences from the current time was changed to "about 9 hours earlier (the difference rounded to the minute is -32400 s)" ("Response to the round 4 audit").

## Environment

- Each was run 3 times on PostgreSQL 17.12 (local Docker) and TiDB Cloud Starter (PostgreSQL compatible, us-east-1) (`tidb_version()` once, on TiDB). TiDB build: `20261201-0dbe462` (checked by script in the headers of 7 logs)
- Java is `eclipse-temurin:21-jdk` (OpenJDK 21.0.13.1) with pgJDBC 42.7.15. The JVM was started with `-Duser.timezone=Asia/Tokyo`
- Items that compare with the current time print the difference rounded to the minute, so that the value does not change from run to run (Java prints it in seconds, rounded to units of 60 seconds)
- The server's default TimeZone is `Etc/UTC` in the PostgreSQL 17.12 container and `UTC` on TiDB

## Summary

The table definition is the same for Java and psql.

```sql
CREATE TABLE r4_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  c_local    TIMESTAMP NOT NULL DEFAULT LOCALTIMESTAMP,
  c_at_tz    TIMESTAMP NOT NULL DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')
);
```

The JDBC connections are the three of round 3 ((i) plain, (ii) `options=-c%20TimeZone=Asia/Tokyo` in the URL, (iii) `SET TIME ZONE 'Asia/Tokyo'` after connecting) and (iv) `stringtype=unspecified` in the URL.

| Experiment | PostgreSQL 17 | TiDB |
|---|---|---|
| JDBC. The difference between the values from the three DEFAULTs and the JVM's `LocalDateTime.now()` | In each of (i) to (iii), 0 for all three | `DEFAULT CURRENT_TIMESTAMP` is about 9 hours earlier in each of (i) to (iii) (the difference rounded to the minute is -32400 s). `DEFAULT LOCALTIMESTAMP` is about 9 hours earlier in (i) (again -32400 s), and 0 in (ii) and (iii). `DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` is 0 in each of (i) to (iii) |
| JDBC. In the same `created_at` column, the row that took the DEFAULT minus the row written with `setObject(LocalDateTime.now())` | 0 in each of (i) to (iii) | In each of (i) to (iii), the DEFAULT row is about 9 hours earlier (the difference rounded to the minute is -32400 s) |
| JDBC. (iv) `stringtype=unspecified`, `setString("2026-12-03 12:00:00")` into a timestamptz column | 1796266800 (difference 0). The session is Asia/Tokyo | 1796299200 (+32400 s). The session is UTC |
| JDBC. Writing to a timestamptz column in 5 ways (the same steps as round 3) | The same as round 3 | The same as round 3 |
| psql. Insert DEFAULTs in a session with nothing set, and compare with the Tokyo wall clock | `created_at` and `c_local` -540 minutes, `c_at_tz` 0 minutes | Same |
| psql. Insert DEFAULTs after `SET TIME ZONE 'Asia/Tokyo'`, and compare with the Tokyo wall clock | 0 minutes for all three | `created_at` -540 minutes, `c_local` and `c_at_tz` 0 minutes |
| `SELECT tidb_version();` | Not tried | `42883` (no such function) |

What we found:

- No. 45's "a time the app wrote and a time from the DEFAULT are 9 hours apart in the same column" was measured in the same `created_at` column. On TiDB, the DEFAULT row went in about 9 hours earlier than the app's row (the difference rounded to the minute is -32400 s). The same with the session in Asia/Tokyo, in (ii) and (iii). PostgreSQL: 0
- `DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` stored the Tokyo wall clock on TiDB too, with the session in UTC and in Asia/Tokyo (three JDBC cases and two psql cases)
- On TiDB, `DEFAULT LOCALTIMESTAMP` stored the Tokyo wall clock only when the session was Asia/Tokyo ((ii), (iii), and psql after `SET TIME ZONE`). In (i), a plain pgJDBC connection, the session is UTC, so it stored the UTC wall clock (about 9 hours earlier; the difference rounded to the minute is -32400 s). On PostgreSQL, pgJDBC passes the JVM's time zone to the session, so it stores the Tokyo wall clock in (i) too
- In psql with the session in UTC, the three DEFAULTs gave the same results on TiDB and PostgreSQL. The differences appeared where the PostgreSQL session is not UTC. TiDB's `DEFAULT CURRENT_TIMESTAMP` stored the UTC wall clock with the session in UTC and in Asia/Tokyo, and `DEFAULT LOCALTIMESTAMP` stored the UTC wall clock in a session from a plain pgJDBC connection (which is UTC; No. 7)
- With `stringtype=unspecified`, PostgreSQL accepted `setString` and stored 12:00 in Tokyo. TiDB stored 12:00 UTC (+32400 s). TiDB's session in (iv) was UTC. In (ii) and (iii), with the session in Asia/Tokyo, `setString` without `stringtype` was also +32400 s
- PostgreSQL-compatible TiDB has no `tidb_version()` (`42883`). `version()` returns the build

## JDBC: the DEFAULTs of a timestamp column, and the app's time in the same column

The program is [java/R4TzDefaults.java](java/R4TzDefaults.java). In each of (i) to (iii), after writing to a timestamptz column in 5 ways (as in round 3), it inserts row 1 of `r4_ts` with the three DEFAULTs and prints the difference of each from `LocalDateTime.now()`. Row 2 gets `setObject(LocalDateTime.now())` in `created_at`, and the program prints its difference from row 1's `created_at`. In (iv) it writes to a timestamptz column with `setString`. The output does not include the audit's numbers.

- PostgreSQL 17: 3 runs give the same output: `results/pg17/r4_tz_jdbc_20261204-190231.txt`, `results/pg17/r4_tz_jdbc_20261204-190236.txt`, `results/pg17/r4_tz_jdbc_20261204-190241.txt`
- TiDB: 3 runs give the same output: `results/tidb/r4_tz_jdbc_20261204-190354.txt`, `results/tidb/r4_tz_jdbc_20261204-190422.txt`, `results/tidb/r4_tz_jdbc_20261204-190450.txt`
- Expected values on PostgreSQL 17 (checked by script, per connection-method block):
  - block (i) has a line `SHOW TimeZone right after connecting: Asia/Tokyo`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line containing `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s`, a line containing `insert b setString("2026-12-03 12:00:00"): error 42804`, a line containing `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s`, a line containing `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s`, a line containing `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s`, a line `created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)`, a line `c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)`, a line `c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)`, a line `same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)` (checked in 3 logs)
  - block (ii) has a line `SHOW TimeZone right after connecting: Asia/Tokyo`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line containing `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s`, a line containing `insert b setString("2026-12-03 12:00:00"): error 42804`, a line containing `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s`, a line containing `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s`, a line containing `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s`, a line `created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)`, a line `c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)`, a line `c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)`, a line `same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)` (checked in 3 logs)
  - block (iii) has a line `SHOW TimeZone right after connecting: Asia/Tokyo`, a line `SHOW TimeZone after SET TIME ZONE: Asia/Tokyo`, a line containing `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s`, a line containing `insert b setString("2026-12-03 12:00:00"): error 42804`, a line containing `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s`, a line containing `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s`, a line containing `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s`, a line `created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)`, a line `c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)`, a line `c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)`, a line `same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)` (checked in 3 logs)
  - block (iv) has a line `SHOW TimeZone right after connecting: Asia/Tokyo`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line `b setString("2026-12-03 12:00:00"): epoch 1796266800, difference 0 s (as meant)`, no line containing `error` (checked in 3 logs)
- Expected values on TiDB (checked by script, per connection-method block):
  - block (i) has a line `SHOW TimeZone right after connecting: UTC`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line containing `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s`, a line containing `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s`, a line containing `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s`, a line containing `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s`, a line containing `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s`, a line `created_at DEFAULT CURRENT_TIMESTAMP: -32400 s`, a line `c_local DEFAULT LOCALTIMESTAMP: -32400 s`, a line `c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)`, a line `same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: -32400 s`, no line containing `error` (checked in 3 logs)
  - block (ii) has a line `SHOW TimeZone right after connecting: Asia/Tokyo`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line containing `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s`, a line containing `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s`, a line containing `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s`, a line containing `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s`, a line containing `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s`, a line `created_at DEFAULT CURRENT_TIMESTAMP: -32400 s`, a line `c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)`, a line `c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)`, a line `same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: -32400 s`, no line containing `error` (checked in 3 logs)
  - block (iii) has a line `SHOW TimeZone right after connecting: UTC`, a line `SHOW TimeZone after SET TIME ZONE: Asia/Tokyo`, a line containing `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s`, a line containing `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s`, a line containing `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s`, a line containing `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s`, a line containing `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s`, a line `created_at DEFAULT CURRENT_TIMESTAMP: -32400 s`, a line `c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)`, a line `c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)`, a line `same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: -32400 s`, no line containing `error` (checked in 3 logs)
  - block (iv) has a line `SHOW TimeZone right after connecting: UTC`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)`, no line containing `error` (checked in 3 logs)

The 5 ways of writing to the timestamptz column gave the same results as round 3 (M-06 in [ROUND3-RESULTS.md](ROUND3-RESULTS.md)). On TiDB, as the expected values above show, a, b and e are +32400 s and c and d are 0 in each of the blocks (i) to (iii), and b in (iv) is also +32400 s. The epoch values are the same as those checked in round 3. On PostgreSQL 17, in (i) to (iii) `setString` is `42804` and the other 4 are 0, also the same as round 3. In (iv), `setString` went in with a difference of 0.

TiDB, run 1 (`results/tidb/r4_tz_jdbc_20261204-190354.txt`):

```text
JVM: user.timezone=Asia/Tokyo, default zone Asia/Tokyo
== (i) connect as is
  SHOW TimeZone right after connecting: UTC
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: -32400 s
    c_local DEFAULT LOCALTIMESTAMP: -32400 s
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: -32400 s
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: -32400 s
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: -32400 s
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: UTC
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: -32400 s
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: -32400 s
== (iv) URL with stringtype=unspecified
  SHOW TimeZone right after connecting: UTC
  timestamptz column, the insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)

# exit code: 0
```

PostgreSQL 17, run 1 (`results/pg17/r4_tz_jdbc_20261204-190231.txt`):

```text
JVM: user.timezone=Asia/Tokyo, default zone Asia/Tokyo
== (i) connect as is
  SHOW TimeZone right after connecting: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: Asia/Tokyo
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (iv) URL with stringtype=unspecified
  SHOW TimeZone right after connecting: Asia/Tokyo
  timestamptz column, the insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    b setString("2026-12-03 12:00:00"): epoch 1796266800, difference 0 s (as meant)

# exit code: 0
```

## psql: a session with nothing set, and an Asia/Tokyo session

The SQL is [sql/r4_ts_psql.sql](sql/r4_ts_psql.sql). The table definition is the same as Java's `r4_ts`. Row 1 is inserted in the session as connected, and row 2 after `SET TIME ZONE 'Asia/Tokyo'`. The difference from the Tokyo wall clock (the epoch of `now()` plus 32400 s) is printed in minutes. `extract(epoch FROM timestamp)` counts a value without a time zone as a UTC time.

- PostgreSQL 17: 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/pg17/r4_ts_psql_20261204-190245.txt`, `results/pg17/r4_ts_psql_20261204-190248.txt`, `results/pg17/r4_ts_psql_20261204-190253.txt`
- TiDB: 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r4_ts_psql_20261204-190459.txt`, `results/tidb/r4_ts_psql_20261204-190508.txt`, `results/tidb/r4_ts_psql_20261204-190517.txt`
- Expected values on PostgreSQL 17 (checked by script): the output has a line `Etc/UTC`, a line `1 |           -540 |        -540 |           0`, a line `2 |              0 |           0 |           0`, no line containing `ERROR` (checked in 3 logs)
- Expected values on TiDB (checked by script): the output has a line `UTC`, a line `1 |           -540 |        -540 |           0`, a line `2 |           -540 |           0 |           0`, no line containing `ERROR` (checked in 3 logs)

TiDB, run 1 (`results/tidb/r4_ts_psql_20261204-190459.txt`):

```text
-- 第4ラウンド。timestamp（タイムゾーンなし）の列の3つの DEFAULT を、psql の2つのセッション設定で入れる
-- 表の定義は java/R4TzDefaults.java の r4_ts と同じ
-- 1行目は何も設定しないセッション（TimeZone はサーバーの既定のまま）、2行目は SET TIME ZONE 'Asia/Tokyo' の後に入れる
-- 現在時刻そのものは実行のたびに変わるので出さない。東京の壁時計との差を分で出す
-- 東京の壁時計は、now() の絶対時刻（エポック秒）に 32400 秒を足して作る。extract(epoch FROM timestamp) は、タイムゾーンなしの値を UTC の時刻として数える
DROP TABLE IF EXISTS r4_ts;
NOTICE:  00000: table "r4_ts" does not exist, skipping
DROP TABLE
CREATE TABLE r4_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  c_local    TIMESTAMP NOT NULL DEFAULT LOCALTIMESTAMP,
  c_at_tz    TIMESTAMP NOT NULL DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')
);
CREATE TABLE
SHOW TimeZone;
 timezone 
----------
 UTC
(1 row)

INSERT INTO r4_ts (id) VALUES (1);
INSERT 0 1
SET TIME ZONE 'Asia/Tokyo';
SET
SHOW TimeZone;
  timezone  
------------
 Asia/Tokyo
(1 row)

INSERT INTO r4_ts (id) VALUES (2);
INSERT 0 1
SELECT
  id,
  round((extract(epoch FROM created_at) - (extract(epoch FROM now()) + 32400)) / 60)::int AS created_at_min,
  round((extract(epoch FROM c_local) - (extract(epoch FROM now()) + 32400)) / 60)::int AS c_local_min,
  round((extract(epoch FROM c_at_tz) - (extract(epoch FROM now()) + 32400)) / 60)::int AS c_at_tz_min
FROM r4_ts ORDER BY id;
 id | created_at_min | c_local_min | c_at_tz_min 
----+----------------+-------------+-------------
  1 |           -540 |        -540 |           0
  2 |           -540 |           0 |           0
(2 rows)

DROP TABLE r4_ts;
DROP TABLE

# psql exit code: 0
```

PostgreSQL 17, run 1 (`results/pg17/r4_ts_psql_20261204-190245.txt`):

```text
-- 第4ラウンド。timestamp（タイムゾーンなし）の列の3つの DEFAULT を、psql の2つのセッション設定で入れる
-- 表の定義は java/R4TzDefaults.java の r4_ts と同じ
-- 1行目は何も設定しないセッション（TimeZone はサーバーの既定のまま）、2行目は SET TIME ZONE 'Asia/Tokyo' の後に入れる
-- 現在時刻そのものは実行のたびに変わるので出さない。東京の壁時計との差を分で出す
-- 東京の壁時計は、now() の絶対時刻（エポック秒）に 32400 秒を足して作る。extract(epoch FROM timestamp) は、タイムゾーンなしの値を UTC の時刻として数える
DROP TABLE IF EXISTS r4_ts;
NOTICE:  00000: table "r4_ts" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r4_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  c_local    TIMESTAMP NOT NULL DEFAULT LOCALTIMESTAMP,
  c_at_tz    TIMESTAMP NOT NULL DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')
);
CREATE TABLE
SHOW TimeZone;
 TimeZone 
----------
 Etc/UTC
(1 row)

INSERT INTO r4_ts (id) VALUES (1);
INSERT 0 1
SET TIME ZONE 'Asia/Tokyo';
SET
SHOW TimeZone;
  TimeZone  
------------
 Asia/Tokyo
(1 row)

INSERT INTO r4_ts (id) VALUES (2);
INSERT 0 1
SELECT
  id,
  round((extract(epoch FROM created_at) - (extract(epoch FROM now()) + 32400)) / 60)::int AS created_at_min,
  round((extract(epoch FROM c_local) - (extract(epoch FROM now()) + 32400)) / 60)::int AS c_local_min,
  round((extract(epoch FROM c_at_tz) - (extract(epoch FROM now()) + 32400)) / 60)::int AS c_at_tz_min
FROM r4_ts ORDER BY id;
 id | created_at_min | c_local_min | c_at_tz_min 
----+----------------+-------------+-------------
  1 |           -540 |        -540 |           0
  2 |              0 |           0 |           0
(2 rows)

DROP TABLE r4_ts;
DROP TABLE

# psql exit code: 0
```

## tidb_version()

The SQL is [sql/r4_tidb_version.sql](sql/r4_tidb_version.sql). It was run once, on TiDB only.

- Expected values on TiDB (checked by script): the output has exactly 1 line containing `TiDB Cloud Starter with PostgreSQL compatibility. 20261201-0dbe462)`, a line containing `ERROR:  42883: function tidb_version() does not exist` (checked in 1 log)

```text
-- 第4ラウンド。報告の下書きに書くバージョンの確認。version() と、MySQL 互換版にある tidb_version() を呼ぶ
SELECT version();
                                       version                                        
--------------------------------------------------------------------------------------
 PostgreSQL 17.0 (TiDB Cloud Starter with PostgreSQL compatibility. 20261201-0dbe462)
(1 row)

SELECT tidb_version();
ERROR:  42883: function tidb_version() does not exist
HINT:  No function matches the given name and argument types. You might need to add explicit type casts.

# psql exit code: 0
```
