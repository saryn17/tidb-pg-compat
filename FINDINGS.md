# Differences: PostgreSQL and the PostgreSQL-compatible TiDB Cloud Starter

**English** | [日本語](FINDINGS.ja.md)

Every point where TiDB gave a different result from PostgreSQL. They come from round 1 ([RESULTS.md](RESULTS.md)), round 2 ([ROUND2-RESULTS.md](ROUND2-RESULTS.md), a contents page for 7 result pages, and [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.md)), round 3 ([ROUND3-RESULTS.md](ROUND3-RESULTS.md)) and round 4 ([ROUND4-RESULTS.md](ROUND4-RESULTS.md)). The steps of No. 11 and No. 12 run on Aurora DSQL are in [ROUND5-RESULTS.md](ROUND5-RESULTS.md), and No. 2, 6, 7, 45 and 46 measured with the JVM in UTC are in [ROUND6-RESULTS.md](ROUND6-RESULTS.md). After the summary come a time zone summary, the details of each difference, where the official docs and the measurements disagree, five findings to watch in practice, and the items not done.

The method is in [README.md](README.md#method).

## How to read

- Compared: PostgreSQL 17.12 and PostgreSQL 18.7 (both in local Docker) and TiDB Cloud Starter (PostgreSQL compatible, us-east-1, build `20261201-0dbe462`, `server_version_num` 170000)
- A "difference" is a result that differs from PostgreSQL 17.12. The 119 logs run on PostgreSQL 18.7 were compared by script with the 17.12 logs of the same name ([tools/sweep1718.py](tools/sweep1718.py), LOCATION lines dropped). 9 differed: the NOT NULL constraint metadata (Case 3; No. 25 and No. 31), the version strings (5 logs), the line numbers and function names in the LOCATION field and the transaction numbers of a deadlock, the local pg_dump 17.12 refusing 18.7, and the round 1 Java runner printing the JDK version. Apart from the NOT NULL metadata, the SQL tested means the same on 18.7 as on 17.12
- Each TiDB experiment was run 3 times and gave the same result each time (pg_dump output is the same apart from the `\restrict` key, which changes on every run). The exceptions are the round 1 environment check, the reruns of round 1's Cases 1 to 7 in round 2 and `tidb_version()` in round 4, which were run once (each result page says so). The counts of the parallel runs vary, so for them the comparison covers which statements raise errors and whether the final value matches the number of successes
- There are five layers: 1 connection, 2 syntax, 3 semantics, 4 metadata (catalog, error fields, tools), 5 transactions
- Other documents refer to the numbers, so each finding keeps its number. The summary is in order of severity (S, A, B, C, D), and by number within the same severity. The details are in order of number. By severity: S 4, A 7, B 11, C 11, D 13
- Severity is the impact on an app written in the way that triggers it, on five levels
  - S: data is silently corrupted, lost, or visible to others
  - A: no error, and the app goes on with a wrong result
  - B: an error is raised, but at a different place, of a different kind, or with different content
  - C: operations and tools. A statement that succeeds on PostgreSQL and always fails on TiDB (missing syntax or function) is noticed on the first run, so it is C. A failure that depends on the value is B
  - D: display and messages
- Severity is rated on the state left in the database and on the results the app receives. Side effects on external systems (email, payment APIs and so on) are not part of the severity
- Official docs: the classification of what TiDB's official docs say. "Documented specifically" (the docs name the behavior), "General statement only" (the section that covers it has only a general statement), "Not documented". Each finding links to the sections the classification rests on (the quotes are not copied here). Where the docs state PostgreSQL's behavior and the measurement does not match, the parentheses after the classification say "contradicts the measurement"
- Pages checked: the [compatibility page](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/), the [data types page](https://docs.pingcap.com/tidbcloud/pg-data-types/), the [transactions page](https://docs.pingcap.com/tidbcloud/pg-transactions-copy/), the [FAQ](https://docs.pingcap.com/tidbcloud/pg-faq/), the [extensions page](https://docs.pingcap.com/tidbcloud/pg-extensions-overview/), "[PostgreSQL Session Parameters](https://docs.pingcap.com/tidbcloud/pg-session-parameters/)" and "[PostgreSQL Limits and Constraints](https://docs.pingcap.com/tidbcloud/pg-limits-constraints/)". No. 2, 3, 6 to 9, 19, 20, 26 to 30 and 41 to 44 were checked against the compatibility page, the data types page and the FAQ. No. 45 was checked against the text of the compatibility, data types and transactions pages and the FAQ, fetched on 2026-12-04. The other rows from No. 1 to No. 44 were checked against the compatibility page, the data types page, the transactions page, the FAQ and the extensions page. Every row was also checked against the Session Parameters and Limits and Constraints pages, fetched on 2026-12-04
- Confidence: "Measured" when the database's responses were measured. "Partly measured" when the finding includes app or library behavior that was not run
- Minimal repro: the TiDB log. It holds the SQL as run and its output. Two-session logs also show which session sent what, in which order, and when

## Summary

| No. | Summary | Severity | Official docs | Details |
|---|---|---|---|---|
| 1 | SERIALIZABLE does not prevent write skew | S | Documented specifically | [Details](#no-1) |
| 2 | timestamptz input without an offset is read as UTC | S | Documented specifically (contradicts the measurement) | [Details](#no-2) |
| 3 | NUMERIC rounds values beyond about 29 significant digits without an error | S | Documented specifically | [Details](#no-3) |
| 45 | timestamptz converted to timestamp gives UTC time | S | Not documented | [Details](#no-45) |
| 4 | ENUM comparison operators and MIN/MAX follow the label text | A | Documented specifically | [Details](#no-4) |
| 5 | ENUM ORDER BY follows the label text | A | Documented specifically | [Details](#no-5) |
| 6 | timestamptz converted to text is UTC time without an offset | A | Documented specifically (contradicts the measurement) | [Details](#no-6) |
| 7 | The TimeZone parameter sent at connection is not used, so a pgJDBC session starts in UTC | A | General statement only | [Details](#no-7) |
| 8 | `to_char` mishandles some date-time patterns | A | Not documented | [Details](#no-8) |
| 9 | CHAR(n) is treated as VARCHAR and not padded with spaces | A | Documented specifically | [Details](#no-9) |
| 41 | REAL is treated as DOUBLE PRECISION | A | Documented specifically | [Details](#no-41) |
| 10 | `FOR KEY SHARE` waits for an uncommitted UPDATE of a non-key column | B | Not documented | [Details](#no-10) |
| 11 | In REPEATABLE READ, locking reads succeed with old values | B | General statement only | [Details](#no-11) |
| 12 | In REPEATABLE READ, UPDATEs succeed on snapshot values | B | Not documented | [Details](#no-12) |
| 13 | A transaction with only a locking read fails at COMMIT | B | Not documented | [Details](#no-13) |
| 14 | Two combinations that pass on PostgreSQL fail at COMMIT | B | Not documented | [Details](#no-14) |
| 15 | Under some Spring settings, the COMMIT-time `40001` is not retried | B | Not documented | [Details](#no-15) |
| 16 | Table-constraint violations leave the error's constraint fields empty | B | Not documented | [Details](#no-16) |
| 17 | `UNIQUE DEFERRABLE` is accepted, but the check is not deferred | B | Not documented | [Details](#no-17) |
| 18 | Out-of-range SMALLINT values pass in expressions without a column | B | Documented specifically | [Details](#no-18) |
| 19 | NUMERIC values over the limit, NaN and Infinity give `22P02` | B | Documented specifically | [Details](#no-19) |
| 20 | A timestamp at 24:00:00 gives `22P02` | B | Not documented | [Details](#no-20) |
| 21 | `current_schema` and `current_role` without parentheses are syntax errors | C | Not documented | [Details](#no-21) |
| 22 | `EXCLUDE USING gist` is a syntax error | C | General statement only | [Details](#no-22) |
| 23 | OVERRIDING SYSTEM VALUE is a syntax error | C | Not documented | [Details](#no-23) |
| 24 | Constraint definitions are not normalized | C | General statement only | [Details](#no-24) |
| 25 | information_schema has no NOT NULL constraint rows | C | General statement only | [Details](#no-25) |
| 26 | `enum_range` and the other ENUM functions do not exist | C | Not documented | [Details](#no-26) |
| 27 | `to_date` and `to_timestamp` with a format do not exist | C | Not documented | [Details](#no-27) |
| 28 | Three `DatabaseMetaData` calls fail | C | General statement only | [Details](#no-28) |
| 29 | The collation is `C`, so text sorts by character code | C | Documented specifically | [Details](#no-29) |
| 30 | Defaults such as `statement_timeout` differ | C | Documented specifically | [Details](#no-30) |
| 46 | `setString` can write to a timestamptz column | C | Not documented | [Details](#no-46) |
| 31 | `pg_constraint` has a NOT NULL row | D | General statement only | [Details](#no-31) |
| 32 | SERIALIZABLE gives a warning and is downgraded to REPEATABLE READ | D | Documented specifically | [Details](#no-32) |
| 33 | An expression UNIQUE index violation leaves the expression out of DETAIL | D | Not documented | [Details](#no-33) |
| 34 | Other DETAIL and HINT differences | D | Not documented | [Details](#no-34) |
| 35 | Errors have no LOCATION field, and psql shows no LINE or CONTEXT lines | D | Not documented | [Details](#no-35) |
| 36 | The message for an out-of-range SMALLINT value differs | D | Not documented | [Details](#no-36) |
| 37 | A different session receives `40P01` in a deadlock | D | Not documented | [Details](#no-37) |
| 38 | COMMIT or ROLLBACK outside a transaction gives no warning | D | Not documented | [Details](#no-38) |
| 39 | `DROP TYPE IF EXISTS` on a missing type gives no NOTICE | D | Not documented | [Details](#no-39) |
| 40 | The command tags of `DROP DOMAIN` and a role `GRANT` differ | D | Not documented | [Details](#no-40) |
| 42 | The type date_trunc returns, and the column name and default of `SHOW TimeZone`, differ | D | Documented specifically | [Details](#no-42) |
| 43 | Releasing an advisory lock that is not held gives no warning | D | Not documented | [Details](#no-43) |
| 44 | Small metadata differences | D | General statement only | [Details](#no-44) |

Nothing that looked like a security problem was found. Row-level security and column-level GRANT, checked with two roles, gave the same results as PostgreSQL 17. The only difference was the `GRANT` command tag, listed as No. 40.

## Time zone summary

Conversions and operations on dates and times, measured in a session set to Asia/Tokyo. The JDBC rows were measured with the JVM in Asia/Tokyo, on a connection that sends `SET TIME ZONE 'Asia/Tokyo'` after connecting (except the No. 7 row). The logs are the first run on TiDB and the first on PostgreSQL 17.

| Conversion or operation | TiDB result in an Asia/Tokyo session | Differs from PostgreSQL | Related No. | Logs |
|---|---|---|---|---|
| A string without an offset to timestamptz (`'2026-12-03 12:00:00'::timestamptz`) | `2026-12-03 21:00:00+09` (12:00 UTC) | Yes. PostgreSQL: `2026-12-03 12:00:00+09` | 2 | [TiDB](results/tidb/r2_probe_tz_20261204-054619.txt), [PostgreSQL 17](results/pg17/r2_probe_tz_20261204-054605.txt) |
| A string without an offset into a timestamptz column (a literal, a PREPARE argument) | Stored as 12:00 UTC (epoch 1796299200) | Yes. PostgreSQL: 12:00 in Tokyo (1796266800) | 2 | [TiDB](results/tidb/r2_probe_tz_20261204-054619.txt), [PostgreSQL 17](results/pg17/r2_probe_tz_20261204-054605.txt) |
| timestamp to timestamptz (`::timestamp::timestamptz`, assignment from a timestamp column) | 12:00 UTC | Yes. PostgreSQL: 12:00 in Tokyo | 2 | [TiDB](results/tidb/r2_probe_tz_20261204-054619.txt), [PostgreSQL 17](results/pg17/r2_probe_tz_20261204-054605.txt) |
| A search with a string without an offset (`WHERE t = '2026-12-03 12:00:00'`) | Returns the 4 rows stored as 12:00 UTC, and not the row stored as 12:00 in Tokyo | Yes. PostgreSQL returns 5 rows | 2 | [TiDB](results/tidb/r2_probe_tz_20261204-054619.txt), [PostgreSQL 17](results/pg17/r2_probe_tz_20261204-054605.txt) |
| A string with an offset to timestamptz (`'2026-12-03 12:00:00+09'`) | 12:00 in Tokyo | No | None | [TiDB](results/tidb/r2_probe_tz_20261204-054619.txt), [PostgreSQL 17](results/pg17/r2_probe_tz_20261204-054605.txt) |
| date to timestamptz (`'2026-12-03'::date::timestamptz`) | `2026-12-03 00:00:00+09` | No | None | [TiDB](results/tidb/r2_probe_tz_20261204-054619.txt), [PostgreSQL 17](results/pg17/r2_probe_tz_20261204-054605.txt) |
| Reading a timestamptz column as is (psql display) | `2026-12-03 21:00:00+09` (the value is 12:00 UTC) | No | None | [TiDB](results/tidb/r2_probe_tztext_20261204-060253.txt), [PostgreSQL 17](results/pg17/r2_probe_tztext_20261204-060243.txt) |
| timestamptz to a string (`::text`, `CAST(t AS varchar)`, `\|\|`, `concat()`, `format('%s')`) | `2026-12-03 12:00:00` (UTC time, with no offset) | Yes. PostgreSQL: `2026-12-03 21:00:00+09` | 6 | [TiDB](results/tidb/r2_probe_tztext_20261204-060253.txt), [PostgreSQL 17](results/pg17/r2_probe_tztext_20261204-060243.txt) |
| timestamptz to a string with `to_char` | `2026-12-03 21:00:00` | No | None | [TiDB](results/tidb/r2_probe_tztext_20261204-060253.txt), [PostgreSQL 17](results/pg17/r2_probe_tztext_20261204-060243.txt) |
| timestamptz to JSON (`to_json`, `json_build_object`, `row_to_json`, `json_agg`, `jsonb_build_object`) | `2026-12-03T21:00:00+09:00` | No | None | [TiDB](results/tidb/r2_probe_tztext_20261204-060253.txt), [PostgreSQL 17](results/pg17/r2_probe_tztext_20261204-060243.txt) |
| The string back to timestamptz, compared (`t::text::timestamptz = t`) | `t` | No | 6 | [TiDB](results/tidb/r2_probe_tztext_20261204-060253.txt), [PostgreSQL 17](results/pg17/r2_probe_tztext_20261204-060243.txt) |
| `now()` to timestamp (`now()::timestamp`) | 9 hours earlier than the current time in Tokyo (UTC time) | Yes. PostgreSQL: the current time in Tokyo | 45 | [TiDB](results/tidb/r3_ts_psql_20261204-104722.txt), [PostgreSQL 17](results/pg17/r3_ts_psql_20261204-104527.txt) |
| `DEFAULT CURRENT_TIMESTAMP` of a timestamp column | 9 hours earlier than the current time in Tokyo (UTC time) | Yes. PostgreSQL: the current time in Tokyo | 45 | [TiDB](results/tidb/r3_ts_psql_20261204-104722.txt), [PostgreSQL 17](results/pg17/r3_ts_psql_20261204-104527.txt); [TiDB](results/tidb/r4_ts_psql_20261204-190459.txt), [PostgreSQL 17](results/pg17/r4_ts_psql_20261204-190245.txt) |
| `LOCALTIMESTAMP`, and `DEFAULT LOCALTIMESTAMP` of a timestamp column | The current time in Tokyo | No | None | [TiDB](results/tidb/r3_ts_psql_20261204-104722.txt), [PostgreSQL 17](results/pg17/r3_ts_psql_20261204-104527.txt); [TiDB](results/tidb/r4_ts_psql_20261204-190459.txt), [PostgreSQL 17](results/pg17/r4_ts_psql_20261204-190245.txt) |
| `now() AT TIME ZONE 'Asia/Tokyo'`, and a timestamp column with it as DEFAULT | The current time in Tokyo | No | None | [TiDB](results/tidb/r3_ts_psql_20261204-104722.txt), [PostgreSQL 17](results/pg17/r3_ts_psql_20261204-104527.txt); [TiDB](results/tidb/r4_ts_psql_20261204-190459.txt), [PostgreSQL 17](results/pg17/r4_ts_psql_20261204-190245.txt) |
| JDBC, `setObject(LocalDateTime)` into a timestamptz column; the same for a literal without an offset in the SQL text | Stored as 12:00 UTC (+32400 s) | Yes. PostgreSQL: 12:00 in Tokyo | 2 | [TiDB](results/tidb/r3_tz_jdbc_20261204-104618.txt), [PostgreSQL 17](results/pg17/r3_tz_jdbc_20261204-104510.txt) |
| JDBC, `setString` into a timestamptz column | Accepted and stored as 12:00 UTC (+32400 s) | Yes. PostgreSQL rejects it with `42804` | 46 | [TiDB](results/tidb/r3_tz_jdbc_20261204-104618.txt), [PostgreSQL 17](results/pg17/r3_tz_jdbc_20261204-104510.txt) |
| JDBC, `setTimestamp` and `setObject(OffsetDateTime)` into a timestamptz column | Stored as 12:00 in Tokyo | No | None | [TiDB](results/tidb/r3_tz_jdbc_20261204-104618.txt), [PostgreSQL 17](results/pg17/r3_tz_jdbc_20261204-104510.txt) |
| JDBC, `setObject(LocalDateTime)` into a timestamp column, read back | Stays `2026-12-03T12:00` | No | None | [TiDB](results/tidb/r3_tz_jdbc_20261204-104618.txt), [PostgreSQL 17](results/pg17/r3_tz_jdbc_20261204-104510.txt) |
| A plain pgJDBC connection (the JVM in Asia/Tokyo) | The session's TimeZone is `UTC` | Yes. PostgreSQL: `Asia/Tokyo` | 7 | [TiDB](results/tidb/r3_tz_jdbc_20261204-104618.txt), [PostgreSQL 17](results/pg17/r3_tz_jdbc_20261204-104510.txt) |

Every date and time value that differed was UTC time instead of Tokyo time (9 hours from Tokyo time). Input with an offset, the display of timestamptz, `to_char`, JSON, `LOCALTIMESTAMP` and `AT TIME ZONE` showed no difference.

## Details of each difference

<a id="no-1"></a>
### No. 1 SERIALIZABLE does not prevent write skew

SERIALIZABLE does not prevent write skew. In the on-call roster (Case 5), PostgreSQL fails the later COMMIT with `40001`, and one doctor stays on call. TiDB downgrades to REPEATABLE READ, both transactions commit, and nobody is on call. The downgrade's `WARNING 01000` is sent, but in JDBC it only goes to the Connection's warnings and raises no exception (No. 32).

- Severity: S
- Layer: 5 (transactions)
- Official docs: Documented specifically (no SSI, and the downgrade. It does not say that write skew happens). Basis: [compatibility page, Transaction isolation](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#transaction-isolation)
- Confidence: Measured
- Minimal repro: [Case 5](results/tidb/case5_S_run1_20261203-171638.txt)

<a id="no-2"></a>
### No. 2 timestamptz input without an offset is read as UTC

A date-time string without an offset, converted to timestamptz, is read as UTC whatever the session TimeZone. In psql after `SET TIME ZONE 'Asia/Tokyo'`, inserting `'2026-12-03 12:00:00'` stores 12:00 in Tokyo (epoch 1796266800) on PostgreSQL and 12:00 UTC (21:00 in Tokyo, 1796299200) on TiDB. No error. The same happens with a literal, through `::timestamp`, on assignment from a timestamp column, and with a PREPARE parameter. Input with an offset and conversion from `date` are correct. In the same session, `WHERE t = '2026-12-03 12:00:00'` matches the shifted row and not the correct one.

As an effect that shows up on migration, values written through pgJDBC (JVM in Asia/Tokyo) with `setObject(LocalDateTime)`, `setString` and a literal in the SQL text were also 9 hours off. Setting the session to Asia/Tokyo with the URL's `options` or `SET TIME ZONE` gives the same result, so this happens without No. 7 (round 3). `setTimestamp` and `setObject(OffsetDateTime)` are correct. For `setString`, see No. 46.

- Severity: S
- Layer: 3 (semantics)
- Official docs: Documented specifically (Session Parameters page: the session time zone affects how TIMESTAMPTZ values are interpreted. Contradicts the measurement). Basis: [Session Parameters page, Time zone](https://docs.pingcap.com/tidbcloud/pg-session-parameters/#time-zone)
- Confidence: Measured
- Minimal repro: [r2_probe_tz](results/tidb/r2_probe_tz_20261204-054619.txt) (main evidence), [R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt), [R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt)
- Configurations affected: differences appeared with psql in an Asia/Tokyo session, with pgJDBC and the JVM in Asia/Tokyo (rounds 3 and 4), and with pgJDBC, the JVM in UTC and `SET TIME ZONE 'Asia/Tokyo'` sent after connecting. With both the JVM and the session in UTC (psql after `SET TIME ZONE 'UTC'`, and pgJDBC with the JVM in UTC on a plain connection, or with `stringtype=unspecified` in the URL and `setString`), there was no difference. [ROUND6-RESULTS.md](ROUND6-RESULTS.md)

<a id="no-3"></a>
### No. 3 NUMERIC rounds values beyond about 29 significant digits without an error

NUMERIC keeps about 29 significant digits and rounds longer values without an error. `123456789012345678.12345678901234567890` in a NUMERIC(38,20) column becomes `123456789012345678.12345678901`. In a NUMERIC column without a precision, a value with 40 decimal places keeps 28. The declared precision and scale do not raise the limit. The constant sent in the SQL is rounded the same way, so an `=` comparison in SQL matches. A value whose integer part is over the limit gives an error (No. 19).

- Severity: S
- Layer: 3 (semantics)
- Official docs: Documented specifically (96-bit coefficient, up to 28 decimal places, applies whatever precision is declared, an example of rounding). Basis: [Data Types page, Numeric types](https://docs.pingcap.com/tidbcloud/pg-data-types/#numeric-types)
- Confidence: Measured
- Minimal repro: [r2_probe_numlit](results/tidb/r2_probe_numlit_20261204-055854.txt)

<a id="no-4"></a>
### No. 4 ENUM comparison operators and MIN/MAX follow the label text

ENUM comparison operators, MIN/MAX and greatest/least follow the label text, not the declared order. `p > 'low'` gives medium and high on PostgreSQL and only medium on TiDB. Selecting `priority >= 'medium'` misses high (scenario 4). An index does not change this. `ALTER TYPE ... ADD VALUE` with BEFORE/AFTER renumbers `pg_enum.enumsortorder` in the declared order, but comparison stays in text order.

- Severity: A
- Layer: 3 (semantics)
- Official docs: Documented specifically (Limits and Constraints page: comparison and ordering use the label text, not the declaration order. MIN/MAX and greatest/least are not named. The compatibility page has one sentence, on sorting). Basis: [Limits and Constraints page, Custom type constraints](https://docs.pingcap.com/tidbcloud/pg-limits-constraints/#custom-type-constraints), [compatibility page, DDL and schema behavior](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#ddl-and-schema-behavior)
- Confidence: Measured
- Minimal repro: [Case 2](results/tidb/case2_enum_20261203-171601.txt), [r2_p1_enum](results/tidb/r2_p1_enum_20261204-053724.txt)

<a id="no-5"></a>
### No. 5 ENUM ORDER BY follows the label text

ENUM ORDER BY follows the label text (high → low → medium). PostgreSQL follows the declared order (low → medium → high).

- Severity: A
- Layer: 3 (semantics)
- Official docs: Documented specifically. Basis: [compatibility page, DDL and schema behavior](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#ddl-and-schema-behavior), [Limits and Constraints page, Custom type constraints](https://docs.pingcap.com/tidbcloud/pg-limits-constraints/#custom-type-constraints)
- Confidence: Measured
- Minimal repro: [Case 2](results/tidb/case2_enum_20261203-171601.txt)

<a id="no-6"></a>
### No. 6 timestamptz converted to text is UTC time without an offset

Converting timestamptz to text with `::text`, `CAST(... AS varchar)`, `||`, `concat()` or `format()` gives the UTC time without an offset, whatever the session TimeZone. In an Asia/Tokyo session, 21:00 in Tokyo comes out as `2026-12-03 12:00:00` (PostgreSQL: `2026-12-03 21:00:00+09`). Returning the column as is, `to_char`, `to_json`, `json_build_object`, `row_to_json` and `json_agg` give the same as PostgreSQL.

- Severity: A
- Layer: 3 (semantics)
- Official docs: Documented specifically (Session Parameters page: the session time zone affects how TIMESTAMPTZ values are displayed. Contradicts the measurement). Basis: [Session Parameters page, Time zone](https://docs.pingcap.com/tidbcloud/pg-session-parameters/#time-zone)
- Confidence: Measured
- Minimal repro: [r2_probe_tztext](results/tidb/r2_probe_tztext_20261204-060253.txt), [P1Jdbc part 6](results/tidb/p1jdbc_20261204-053912.txt)
- Configurations affected: a difference appeared in each of the three configurations measured. They are psql in an Asia/Tokyo session (round 2), pgJDBC with the JVM in UTC and `SET TIME ZONE 'Asia/Tokyo'` (part 6 of `P1Jdbc`, round 2), and psql after `SET TIME ZONE 'UTC'`. In the UTC session, TiDB returned `2026-12-03 12:00:00` and PostgreSQL returned `2026-12-03 12:00:00+00`, so they differed in the offset. pgJDBC with the JVM in Asia/Tokyo was not measured. [ROUND6-RESULTS.md](ROUND6-RESULTS.md)

<a id="no-7"></a>
### No. 7 The TimeZone parameter sent at connection is not used, so a pgJDBC session starts in UTC

A session opened by pgJDBC gets the TimeZone UTC, not the JVM's time zone. With the JVM in Asia/Tokyo, `SHOW TimeZone` right after connecting gives `Asia/Tokyo` on PostgreSQL and `UTC` on TiDB.

On a plain connection, anything computed in the session time zone is computed in UTC. A timestamp column's `DEFAULT LOCALTIMESTAMP` got UTC time on a plain connection (about 9 hours before `LocalDateTime.now()`; the difference rounded to the minute is -32400 s), and Tokyo time with the session set to Asia/Tokyo (round 4). Day boundaries, `to_char`, `extract(hour ...)` and the like were not tried from JDBC.

With the JVM in Asia/Tokyo and `options=-c%20TimeZone=Asia/Tokyo` in the URL (connection (ii)), `SHOW TimeZone` right after connecting was `Asia/Tokyo` on both (round 3). With the JVM in UTC, it was `UTC` on PostgreSQL 17 and `Asia/Tokyo` on TiDB (round 6). With `SET TIME ZONE 'Asia/Tokyo'` sent after connecting (connection (iii)), it was `Asia/Tokyo` on both, with the JVM in either zone (rounds 3 and 6).

On PostgreSQL, a TimeZone in `options` that differs from the JVM's time zone leaves the session in the JVM's time zone (connection (ii) in round 6). The only connection that gave the same TimeZone on both databases with the JVM in either zone was (iii), `SET TIME ZONE` after connecting. Even with the session in Asia/Tokyo, the shifts of No. 2 and No. 45 remain.

The explanation below comes from reading the source. Only the results above were measured. pgJDBC 42.7.15 always puts the JVM's time zone in the startup packet as `TimeZone`, and sends the URL's `options` as a separate parameter ([`ConnectionFactoryImpl.getParametersForStartup`](https://github.com/pgjdbc/pgjdbc/blob/REL42.7.15/pgjdbc/src/main/java/org/postgresql/core/v3/ConnectionFactoryImpl.java#L465-L502)). PostgreSQL 17.12 keeps the startup packet's `options` apart from the other parameters ([`ProcessStartupPacket`](https://github.com/postgres/postgres/blob/REL_17_12/src/backend/tcop/backend_startup.c#L742-L786)), and sets the `-c` switches in `options` first and the other parameters after them ([`process_startup_options`](https://github.com/postgres/postgres/blob/REL_17_12/src/backend/utils/init/postinit.c#L1262-L1318)). Both are set with the same priority (`PGC_S_CLIENT`), and the later setting stays, so the session gets the JVM's time zone. TiDB's source was not read. The results above suggest that TiDB does not use the `TimeZone` in the startup packet but does use the `-c` in `options`.

- Severity: A
- Layer: 1 (connection)
- Official docs: General statement only (the Session Parameters page gives `UTC` as the default of `timezone`. It does not say that the TimeZone sent at connection is not used). Basis: [Session Parameters page, Common PostgreSQL-compatible parameters](https://docs.pingcap.com/tidbcloud/pg-session-parameters/#common-postgresql-compatible-parameters)
- Confidence: Partly measured
- Minimal repro: [TzJdbc](results/tidb/r2_tz_jdbc_20261204-054802.txt), [R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt), [R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt)
- Configurations affected: the difference appeared with the JVM in Asia/Tokyo. With the JVM in UTC, `SHOW TimeZone` right after a plain connection was `UTC` on both, and after `SET TIME ZONE 'Asia/Tokyo'` it was `Asia/Tokyo` on both, so there was no difference. With `options` in the URL (connection (ii)), the difference appeared with the JVM in UTC. [ROUND6-RESULTS.md](ROUND6-RESULTS.md)

<a id="no-8"></a>
### No. 8 `to_char` mishandles some date-time patterns

`to_char` does not handle the date-time patterns `HH12`, `AM`, `Day`, `Mon`, `FM`, `IYYY`, `IW`, `ID`, `DDD` and `Q`. They come out as literal text or are partly replaced. `'FMMonth FMDD'` gives `F12onth FM03`, and `'YYYY/MM/DD HH12:MI AM'` at 21:05 gives `2026/12/03 HH12:05 AM` (PostgreSQL: `2026/12/03 09:05 PM`). No error. `YYYY-MM-DD HH24:MI:SS.MS` and numeric `to_char` give the same as PostgreSQL.

- Severity: A
- Layer: 3 (semantics)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [r2_p1_datetime part 4](results/tidb/r2_p1_datetime_20261204-053800.txt)

<a id="no-9"></a>
### No. 9 CHAR(n) is treated as VARCHAR and not padded with spaces

CHAR(n) is treated as VARCHAR and not padded with spaces. `'a'::char(3) = 'a  '` is f (PostgreSQL: t). `'ab '` keeps its trailing space. `octet_length('a'::char(3))` is 1 (PostgreSQL: 3). `pg_typeof`, information_schema and JDBC also show VARCHAR.

- Severity: A
- Layer: 3 (semantics)
- Official docs: Documented specifically (no padding, and comparison with padded strings may differ). Basis: [compatibility page, Data types](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#data-types)
- Confidence: Measured
- Minimal repro: [r2_p1_types part 5](results/tidb/r2_p1_types_20261204-053736.txt)

<a id="no-10"></a>
### No. 10 `FOR KEY SHARE` waits for an uncommitted UPDATE of a non-key column

`FOR KEY SHARE` waits for another session's uncommitted UPDATE of a non-key column. PostgreSQL does not wait. In READ COMMITTED, TiDB waits, then checks the WHERE against the new value and returns 0 rows; PostgreSQL returns the committed row without waiting. In REPEATABLE READ, TiDB waits, then returns the old row (the same row PostgreSQL returns).

The results after the wait are consistent with the isolation level, and the difference from PostgreSQL is whether it waits, so this is B. More waiting may change lock-wait timeouts and how deadlocks happen (not tried).

- Severity: B
- Layer: 5 (transactions)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [READ COMMITTED](results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt), [REPEATABLE READ](results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt)

<a id="no-11"></a>
### No. 11 In REPEATABLE READ, locking reads succeed with old values

In REPEATABLE READ, a locking read of a row that another session changed and committed after the snapshot returns the old value and succeeds. `40001` comes at COMMIT. PostgreSQL gives `40001` at that read. The same with `FOR UPDATE`, `FOR NO KEY UPDATE`, `FOR SHARE`, `NOWAIT` and `SKIP LOCKED`. A `FOR UPDATE` that returned the old value still holds the row lock (an UPDATE from a third session waited).

On Aurora DSQL too, `FOR UPDATE` returned the value from before the other session's change, and `40001` came at COMMIT. TiDB waited for the other session's COMMIT before returning the old value, and DSQL did not wait ([ROUND5-RESULTS.md](ROUND5-RESULTS.md); only `FOR UPDATE` was tried on DSQL).

- Severity: B
  - Where a process has a side effect outside the database between reading the old value and failing at COMMIT, treat this as A. On PostgreSQL in REPEATABLE READ, `40001` comes at the locking read itself, so a side effect placed after that statement is stopped before it runs
- Layer: 5 (transactions)
- Official docs: General statement only (a general sentence that explicit row locks can protect specific invariants). Basis: [compatibility page, Transaction isolation](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#transaction-isolation)
- Confidence: Measured
- Minimal repro: [mr-forupdate](results/tidb/mr-forupdate_RR_run1_20261203-172641.txt), [FOR NO KEY UPDATE](results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt), [SKIP LOCKED](results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt), [third session](results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt)

<a id="no-12"></a>
### No. 12 In REPEATABLE READ, UPDATEs succeed on snapshot values

In REPEATABLE READ, an UPDATE in the same situation (conditional, optimistic locking on a `version` column, with `RETURNING`) decides on the snapshot value and returns `UPDATE 1`. `RETURNING` also returns a value computed from the snapshot. `INSERT ... ON CONFLICT DO UPDATE` conflicts with a row that is not in the snapshot (committed by another session), updates from that row's value and returns `INSERT 0 1`. In every case `40001` comes at COMMIT. PostgreSQL gives `40001` at the statement. The final data is the same, and no update is lost.

On Aurora DSQL too, the UPDATE decided on the snapshot value and returned `UPDATE 1`, and `40001` came at COMMIT. When the other session had not committed yet (the RETURNING repro), TiDB's UPDATE waited for that COMMIT and DSQL's did not. When it had committed before the UPDATE (the `version` column), neither waited ([ROUND5-RESULTS.md](ROUND5-RESULTS.md); only these two were tried on DSQL).

- Severity: B
  - Where a process has a side effect outside the database between reading the old value and failing at COMMIT, treat this as A. On PostgreSQL in REPEATABLE READ, `40001` comes at the UPDATE (or `INSERT ... ON CONFLICT DO UPDATE`) itself, so a side effect placed after that statement is stopped before it runs
- Layer: 5 (transactions)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [Case 7-1](results/tidb/case7-1_RR_run1_20261203-171901.txt), [RETURNING](results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt), [version column](results/tidb/r2-version_RR_run1_20261203-185954.txt), [ON CONFLICT](results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt)

<a id="no-13"></a>
### No. 13 A transaction with only a locking read fails at COMMIT

In REPEATABLE READ, a transaction that only does a locking read and writes nothing fails at COMMIT with `40001`. With only a plain SELECT, COMMIT succeeds (as on PostgreSQL).

- Severity: B
- Layer: 5 (transactions)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [mr-forupdate-nowrite](results/tidb/mr-forupdate-nowrite_RR_run1_20261203-172902.txt), [plain SELECT](results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt)

<a id="no-14"></a>
### No. 14 Two combinations that pass on PostgreSQL fail at COMMIT

In REPEATABLE READ, some combinations that succeed on PostgreSQL fail at COMMIT with `40001` on TiDB. One: after a wait, updating a row that the other session only read with `FOR UPDATE` and committed without writing. Two: reading with `FOR KEY SHARE` a row whose non-key column the other session changed.

- Severity: B
- Layer: 5 (transactions)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [r2-cx-lockonly](results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt), [r2-lockchanged-keyshare](results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt)

<a id="no-15"></a>
### No. 15 Under some Spring settings, the COMMIT-time `40001` is not retried

Under Spring's DataSourceTransactionManager, the COMMIT-time `40001` of No. 12 becomes `TransactionSystemException`, so a `@Retryable` set for `ConcurrencyFailureException` does not retry. JPA and JdbcTransactionManager turn it into `CannotAcquireLockException`, which is retried (extra 1).

- Severity: B
- Layer: 5 (transactions)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [Spring retry](results/tidb/spring_all_defaultschema_20261203-222146.txt)

<a id="no-16"></a>
### No. 16 Table-constraint violations leave the error's constraint fields empty

On table-constraint violations (`23505`, `23503`, `23502`, `23514`), the error's SCHEMA, TABLE, COLUMN and CONSTRAINT fields are empty. The message text has the constraint name. pgJDBC's `getServerErrorMessage().getConstraint()` returns `null`, and code that branches on the constraint name falls back to a generic message (scenario 5). Hibernate's `getConstraintName()` returns the name. On a domain CHECK violation, the SCHEMA, DATATYPE and CONSTRAINT fields are set.

- Severity: B
- Layer: 4 (metadata)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [all error fields](results/tidb/errfields_20261203-182028.txt)

<a id="no-17"></a>
### No. 17 `UNIQUE DEFERRABLE` is accepted, but the check is not deferred

`UNIQUE DEFERRABLE` is accepted, but the check was not seen to wait until the end of the statement or COMMIT. Swapping the values of two rows: with INITIALLY IMMEDIATE, a single UPDATE fails with `23505` (PostgreSQL checks at the end of the statement and passes). With INITIALLY DEFERRED and two UPDATEs, the first UPDATE fails with `23505` (PostgreSQL checks at COMMIT and passes) (extra 2).

- Severity: B
- Layer: 3 (semantics)
- Official docs: Not documented (deferral is documented for foreign keys only). Basis: [compatibility page, DDL and schema behavior](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#ddl-and-schema-behavior)
- Confidence: Measured
- Minimal repro: [r2_ddl part 5](results/tidb/r2_ddl_20261203-215402.txt)

<a id="no-18"></a>
### No. 18 Out-of-range SMALLINT values pass in expressions without a column

Expressions that do not go through a column return SMALLINT values out of range. `SELECT 32768::smallint` gives 32768, `32767::smallint + 1::smallint` gives 32768, `'40000'::smallint` gives 40000, and `pg_typeof(32768::smallint)` is integer. JDBC's ResultSetMetaData also reports `v::smallint` as int4. PostgreSQL gives `22003` for all of them (type smallint). Writing to a column gives `22003` on TiDB too, so the error moves from the expression to the write.

- Severity: B
- Layer: 3 (semantics)
- Official docs: Documented specifically (the range is not enforced; explicit casts are looser than assignment). That `pg_typeof` gives integer is not documented. Basis: [compatibility page, Data types](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#data-types), [Data Types page, Supported data types](https://docs.pingcap.com/tidbcloud/pg-data-types/#supported-data-types), [Data Types page, Type casts](https://docs.pingcap.com/tidbcloud/pg-data-types/#type-casts)
- Confidence: Measured
- Minimal repro: [expressions without a column](results/tidb/probe_smallint2_20261203-173056.txt), [r2_p1_types parts 1 and 2](results/tidb/r2_p1_types_20261204-053736.txt)

<a id="no-19"></a>
### No. 19 NUMERIC values over the limit, NaN and Infinity give `22P02`

NUMERIC values whose integer part exceeds `79228162514264337593543950335` (2 to the 96th power minus 1), and exponent literals from `1e29` up, give `22P02 invalid input syntax for type numeric`. The message says the syntax is wrong, not that a limit was exceeded. A product with many digits (`1e20::numeric * 1e20`) gives `22003`. PostgreSQL returns a value for all of them. `'NaN'::numeric` and `'Infinity'::numeric` also give `22P02`.

- Severity: B
- Layer: 3 (semantics)
- Official docs: Documented specifically (the integer limit). NaN, Infinity and the kind of error are not documented. Basis: [Data Types page, Numeric types](https://docs.pingcap.com/tidbcloud/pg-data-types/#numeric-types)
- Confidence: Measured
- Minimal repro: [r2_probe_numlit](results/tidb/r2_probe_numlit_20261204-055854.txt), [r2_p1_numeric part 4](results/tidb/r2_p1_numeric_20261204-053746.txt)

<a id="no-20"></a>
### No. 20 A timestamp at 24:00:00 gives `22P02`

`'2026-12-03 24:00:00'::timestamp` gives `22P02`. PostgreSQL accepts it as 0:00 on the next day.

- Severity: B
- Layer: 3 (semantics)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [r2_p1_datetime part 5](results/tidb/r2_p1_datetime_20261204-053800.txt)

<a id="no-21"></a>
### No. 21 `current_schema` and `current_role` without parentheses are syntax errors

`current_schema` and `current_role` without parentheses give the syntax error `42601`. `current_schema()`, `CURRENT_USER`, `session_user`, `current_catalog` and others work. Flyway 12.11.0 sends `SELECT current_schema` at startup, so a Spring Boot app does not start without an extra setting (scenario 6). It starts with `spring.flyway.default-schema=public`.

- Severity: C
- Layer: 2 (syntax)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [functions without parentheses](results/tidb/r2_probe_sqlfuncs_20261203-221738.txt), [Spring startup](results/tidb/spring_all_20261203-221515.txt)

<a id="no-22"></a>
### No. 22 `EXCLUDE USING gist` is a syntax error

`EXCLUDE USING gist` gives the syntax error `42601`. The table is not created (scenario 15).

- Severity: C
- Layer: 2 (syntax)
- Official docs: General statement only (GiST is documented as unsupported. EXCLUDE constraints are not named). Basis: [compatibility page, Indexes](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#indexes)
- Confidence: Measured
- Minimal repro: [r2_ddl part 7](results/tidb/r2_ddl_20261203-215402.txt)

<a id="no-23"></a>
### No. 23 OVERRIDING SYSTEM VALUE is a syntax error

`INSERT ... OVERRIDING SYSTEM VALUE` gives the syntax error `42601`. A `GENERATED ALWAYS AS IDENTITY` column can be created, and an INSERT that gives it a value fails with `428C9`, as on PostgreSQL.

- Severity: C
- Layer: 2 (syntax)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [r2_ddl part 9](results/tidb/r2_ddl_20261203-215402.txt)

<a id="no-24"></a>
### No. 24 Constraint definitions are not normalized

Constraint definitions are not normalized. `pg_get_constraintdef` and `\d` give `CHECK (price > 0)`; PostgreSQL gives `CHECK ((price > (0)::numeric))`. The `check_clause` of `information_schema.check_constraints` is the same. pg_dump also writes CHECK and VIEW expressions with fewer parentheses (the dump restored into PostgreSQL 17). Schema diff tools that compare strings may report a difference.

- Severity: C
- Layer: 4 (metadata)
- Official docs: General statement only (the catalog is not identical to PostgreSQL). Basis: [compatibility page, System catalogs and tooling](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#system-catalogs-and-tooling)
- Confidence: Measured
- Minimal repro: [Case 3](results/tidb/case3_check_20261203-171614.txt), [pg_dump](results/tidb/r2_p1_dump_20261204-053956.txt)

<a id="no-25"></a>
### No. 25 information_schema has no NOT NULL constraint rows

`information_schema.table_constraints` and `check_constraints` have no NOT NULL rows. PostgreSQL 17 lists them as `2200_..._not_null`, and 18 as `products_id_not_null`.

- Severity: C
- Layer: 4 (metadata)
- Official docs: General statement only (the catalog is not identical to PostgreSQL). Basis: [compatibility page, System catalogs and tooling](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#system-catalogs-and-tooling)
- Confidence: Measured
- Minimal repro: [Case 3](results/tidb/case3_check_20261203-171614.txt), [r2_p1_meta part 2](results/tidb/r2_p1_meta_20261204-053852.txt)

<a id="no-26"></a>
### No. 26 `enum_range` and the other ENUM functions do not exist

`enum_range`, `enum_first` and `enum_last` give `42883` (no such function).

- Severity: C
- Layer: 2 (syntax)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [r2_p1_enum part 4](results/tidb/r2_p1_enum_20261204-053724.txt)

<a id="no-27"></a>
### No. 27 `to_date` and `to_timestamp` with a format do not exist

`to_date(text, text)` and `to_timestamp(text, text)` give `42883` (no such function).

- Severity: C
- Layer: 2 (syntax)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [r2_p1_datetime part 4](results/tidb/r2_p1_datetime_20261204-053800.txt)

<a id="no-28"></a>
### No. 28 Three `DatabaseMetaData` calls fail

The pgJDBC `DatabaseMetaData` calls `getPrimaryKeys`, `getIndexInfo` and `getBestRowIdentifier` give `42883` (`information_schema._pg_expandarray` does not exist). `getTables`, `getColumns`, `getImportedKeys`, `getExportedKeys`, `getCrossReference`, the two privilege calls and `getTypeInfo` return the same rows as PostgreSQL. Which tools call the three failing ones was not checked. Hibernate's `ddl-auto=validate` passed.

- Severity: C
- Layer: 4 (metadata)
- Official docs: General statement only (the catalog is partly implemented, and tools should be checked before use). Basis: [compatibility page, System catalogs and tooling](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#system-catalogs-and-tooling)
- Confidence: Measured
- Minimal repro: [MetaJdbc](results/tidb/r2_meta_jdbc_20261204-055422.txt)

<a id="no-29"></a>
### No. 29 The collation is `C`, so text sorts by character code

The database collation is `C`. ORDER BY and comparisons on text follow the character code order (`'a' < 'B'` is f, and upper case sorts before lower case). The PostgreSQL container used for the comparison uses `en_US.utf8`. PostgreSQL gives the same order on a database created with `C`, so this is C, a difference in defaults.

- Severity: C
- Layer: 3 (semantics)
- Official docs: Documented specifically (Limits and Constraints page: text without an explicit collation sorts byte by byte). Basis: [Limits and Constraints page, Collation constraints](https://docs.pingcap.com/tidbcloud/pg-limits-constraints/#collation-constraints)
- Confidence: Measured
- Minimal repro: [r2_p1_ident parts 3 and 4](results/tidb/r2_p1_ident_20261204-053820.txt)

<a id="no-30"></a>
### No. 30 Defaults such as `statement_timeout` differ

The default `statement_timeout` is 12 hours (`43200000ms`), and `idle_in_transaction_session_timeout` is 5 minutes (`300000ms`). PostgreSQL's defaults are both 0 (no limit). With these defaults, a transaction left open and idle for 5 minutes should lose its connection (waiting 5 minutes was not tried; with the timeout set to 1 second, the connection is closed with `25P03`, as on PostgreSQL).

The documented defaults (`statement_timeout` 60 seconds, idle transactions 600 seconds) are different too. The values may be overridden per instance. Which values are the real defaults was not checked.

- Severity: C
- Layer: 1 (connection)
- Official docs: Documented specifically (Session Parameters and Limits and Constraints pages. The defaults differ from the measured values). Basis: [Session Parameters page, Common PostgreSQL-compatible parameters](https://docs.pingcap.com/tidbcloud/pg-session-parameters/#common-postgresql-compatible-parameters), [Session Parameters page, Statement timeout](https://docs.pingcap.com/tidbcloud/pg-session-parameters/#statement-timeout), [Limits and Constraints page, Engine limits](https://docs.pingcap.com/tidbcloud/pg-limits-constraints/#engine-limits)
- Confidence: Partly measured
- Minimal repro: [r2_p1_session parts 4 and 5](results/tidb/r2_p1_session_20261204-053840.txt)

<a id="no-31"></a>
### No. 31 `pg_constraint` has a NOT NULL row

`pg_constraint` has a NOT NULL row (contype `n`, `products_id_not_null`). PostgreSQL 17 has none, and 18 has one. The definition string is `NOT NULL id` on 18 and `NOT NULL` on TiDB.

- Severity: D
- Layer: 4 (metadata)
- Official docs: General statement only (the catalog is not identical to PostgreSQL). Basis: [compatibility page, System catalogs and tooling](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#system-catalogs-and-tooling)
- Confidence: Measured
- Minimal repro: [Case 3](results/tidb/case3_check_20261203-171614.txt)

<a id="no-32"></a>
### No. 32 SERIALIZABLE gives a warning and is downgraded to REPEATABLE READ

Asking for SERIALIZABLE, at BEGIN or with `SET SESSION CHARACTERISTICS`, gives `WARNING 01000: SERIALIZABLE has been downgraded to REPEATABLE READ`, and `SHOW` gives `repeatable read`. In JDBC the warning goes on the Connection after `setTransactionIsolation`, and `getTransactionIsolation()` returns 4.

- Severity: D
- Layer: 5 (transactions)
- Official docs: Documented specifically (the downgrade and the warning). The wording, and that SET gives it too, are not documented. Basis: [compatibility page, Transaction isolation](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#transaction-isolation)
- Confidence: Measured
- Minimal repro: [Case 4](results/tidb/case4_serializable_20261203-171619.txt), [Case 8](results/tidb/case8_isowarn_20261203-172206.txt)

<a id="no-33"></a>
### No. 33 An expression UNIQUE index violation leaves the expression out of DETAIL

A violation of a UNIQUE index on an expression (`lower(email)`) gives the DETAIL `Key ()=(foo) already exists.` The expression part is empty. PostgreSQL: `Key (lower(email))=(foo)`.

- Severity: D
- Layer: 4 (metadata)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [r2_ddl part 2](results/tidb/r2_ddl_20261203-215402.txt)

<a id="no-34"></a>
### No. 34 Other DETAIL and HINT differences

Other DETAIL and HINT differences. The DETAIL for `NULLS NOT DISTINCT` shows `(NULL)` (PostgreSQL: `(null)`). Violations of `WITH CHECK OPTION`, NUMERIC overflow and deadlocks have no DETAIL (deadlocks have no HINT either).

- Severity: D
- Layer: 4 (metadata)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [r2_ddl](results/tidb/r2_ddl_20261203-215402.txt), [all error fields](results/tidb/errfields_20261203-182028.txt)

<a id="no-35"></a>
### No. 35 Errors have no LOCATION field, and psql shows no LINE or CONTEXT lines

Errors have no LOCATION field (source file, line, function). psql's `LINE` and `^` lines (the error position) are missing, and so is the `CONTEXT` line (PostgreSQL's `while updating tuple` on a lock-wait timeout).

- Severity: D
- Layer: 4 (metadata)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [all error fields](results/tidb/errfields_20261203-182028.txt), [r2_p1_ident part 1](results/tidb/r2_p1_ident_20261204-053820.txt), [p1-lock-timeout](results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt)

<a id="no-36"></a>
### No. 36 The message for an out-of-range SMALLINT value differs

Storing an out-of-range value in a SMALLINT column from a text literal or COPY gives the message `smallint out of range` (PostgreSQL: `value "32768" is out of range for type smallint`). The bigint 2147483648 gives `integer out of range` (PostgreSQL: `smallint out of range`). The SQLSTATE is `22003` in every case.

- Severity: D
- Layer: 4 (metadata)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [paths into the column](results/tidb/probe_smallint_20261203-173042.txt)

<a id="no-37"></a>
### No. 37 A different session receives `40P01` in a deadlock

In a deadlock (A takes row 1 then row 2, B takes row 2 then row 1), a different session receives `40P01`. On PostgreSQL it is A, which started waiting first. On TiDB it is B, which closed the cycle. Both give `40P01`, and the other session succeeds. Which session fails is not something an app may rely on, so this is listed as an observed implementation difference, not a compatibility defect.

- Severity: D
- Layer: 5 (transactions)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [all error fields](results/tidb/errfields_20261203-182028.txt)

<a id="no-38"></a>
### No. 38 COMMIT or ROLLBACK outside a transaction gives no warning

COMMIT or ROLLBACK outside a transaction does not give `WARNING 25P01: there is no transaction in progress`.

- Severity: D
- Layer: 2 (syntax)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [r2_txerror](results/tidb/r2_txerror_20261203-215306.txt)

<a id="no-39"></a>
### No. 39 `DROP TYPE IF EXISTS` on a missing type gives no NOTICE

`DROP TYPE IF EXISTS` on a missing type gives no NOTICE. `DROP TABLE IF EXISTS` does.

- Severity: D
- Layer: 2 (syntax)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [DROP TYPE](results/tidb/probe_droptype_20261203-173242.txt)

<a id="no-40"></a>
### No. 40 The command tags of `DROP DOMAIN` and a role `GRANT` differ

Command tag differences. `DROP DOMAIN` returns `DROP TYPE`, and `GRANT` of a role returns `GRANT` (PostgreSQL: `GRANT ROLE`).

- Severity: D
- Layer: 2 (syntax)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [r2_ddl part 11](results/tidb/r2_ddl_20261203-215402.txt), [r2_rls](results/tidb/r2_rls_20261203-222956.txt)

<a id="no-41"></a>
### No. 41 REAL is treated as DOUBLE PRECISION

REAL is treated as DOUBLE PRECISION. `r = 0.1` is t (PostgreSQL: f), `0.1::real + 0.2::real` is `0.30000000000000004` (PostgreSQL: `0.3`), and `'1e39'::real` is `1e+39` (PostgreSQL: `22003`). JDBC `getObject` returns Double, not Float.

Equality results and arithmetic change, and values that overflow on PostgreSQL pass, so this is A. Whether it is documented and its practical severity were rated separately (No. 9 too).

- Severity: A
- Layer: 3 (semantics)
- Official docs: Documented specifically. Basis: [compatibility page, Data types](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#data-types)
- Confidence: Measured
- Minimal repro: [r2_p1_types part 6](results/tidb/r2_p1_types_20261204-053736.txt), [r2_probe_numlit part 2](results/tidb/r2_probe_numlit_20261204-055854.txt)

<a id="no-42"></a>
### No. 42 The type date_trunc returns, and the column name and default of `SHOW TimeZone`, differ

`date_trunc('month', DATE ...)` returns timestamp (PostgreSQL: timestamptz). The column of `SHOW TimeZone` is named `timezone`, and the default value is `UTC` (the PostgreSQL container used for the comparison: `Etc/UTC`).

- Severity: D
- Layer: 3 (semantics)
- Official docs: Documented specifically (the Session Parameters page gives `UTC` as the default of `timezone`). The type from `date_trunc` and the column name of `SHOW` are not documented. Basis: [Session Parameters page, Common PostgreSQL-compatible parameters](https://docs.pingcap.com/tidbcloud/pg-session-parameters/#common-postgresql-compatible-parameters)
- Confidence: Measured
- Minimal repro: [r2_p1_datetime parts 2 and 3](results/tidb/r2_p1_datetime_20261204-053800.txt)

<a id="no-43"></a>
### No. 43 Releasing an advisory lock that is not held gives no warning

Releasing an advisory lock that the session does not hold with `pg_advisory_unlock` gives `WARNING 01000: you don't own a lock of type ExclusiveLock` on PostgreSQL. TiDB gives no warning (both return f).

- Severity: D
- Layer: 2 (syntax)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [r2_p1_session part 1](results/tidb/r2_p1_session_20261204-053840.txt)

<a id="no-44"></a>
### No. 44 Small metadata differences

Small metadata differences. ResultSetMetaData `getColumnTypeName` for an ENUM column is `text` (PostgreSQL: the type's name). `getDatabaseMinorVersion` is 0. `start_value` and `increment` in `information_schema.sequences` have a numeric type (PostgreSQL: a character type). `getFunctions` for `pg_catalog.lower` returns 1 row (PostgreSQL: 3). pg_dump output has no `SET default_table_access_method`.

- Severity: D
- Layer: 4 (metadata)
- Official docs: General statement only (the catalog is not identical to PostgreSQL). Basis: [compatibility page, System catalogs and tooling](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#system-catalogs-and-tooling)
- Confidence: Measured
- Minimal repro: [P1Jdbc](results/tidb/p1jdbc_20261204-053912.txt), [r2_p1_meta](results/tidb/r2_p1_meta_20261204-053852.txt), [MetaJdbc](results/tidb/r2_meta_jdbc_20261204-055422.txt), [pg_dump](results/tidb/r2_p1_dump_20261204-053956.txt)

<a id="no-45"></a>
### No. 45 timestamptz converted to timestamp gives UTC time

Converting a timestamptz value to timestamp (without time zone) gives the time in UTC, not in the session TimeZone. In psql after `SET TIME ZONE 'Asia/Tokyo'`, a timestamp column's `DEFAULT CURRENT_TIMESTAMP` value and `now()::timestamp` are 540 minutes behind the current time in Tokyo (PostgreSQL: 0 minutes). `LOCALTIMESTAMP` and `now() AT TIME ZONE 'Asia/Tokyo'` return Tokyo time.

Through pgJDBC (JVM in Asia/Tokyo), on a plain connection and also with the session set to Asia/Tokyo by the URL's `options` or `SET TIME ZONE`, the `DEFAULT CURRENT_TIMESTAMP` value is about 9 hours before `LocalDateTime.now()` (the difference rounded to the minute is -32400 s; rounds 3 and 4). Compared with a row whose `created_at` was set with `setObject(LocalDateTime.now())`, the row that took the DEFAULT is about 9 hours earlier (again -32400 s), so the same column holds times on different bases (round 4; PostgreSQL: 0). `DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` gave Tokyo time with the session in UTC and in Asia/Tokyo. No error.

- Severity: S
- Layer: 3 (semantics)
- Official docs: Not documented (the Session Parameters page's "affects display and interpretation" does not name conversion to timestamp). Basis: [Session Parameters page, Time zone](https://docs.pingcap.com/tidbcloud/pg-session-parameters/#time-zone)
- Confidence: Measured
- Minimal repro: [r3_ts_psql](results/tidb/r3_ts_psql_20261204-104722.txt), [r4_ts_psql](results/tidb/r4_ts_psql_20261204-190459.txt), [R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt)
- Configurations affected: differences appeared with psql in an Asia/Tokyo session, with pgJDBC and the JVM in Asia/Tokyo (rounds 3 and 4), and with pgJDBC, the JVM in UTC and `SET TIME ZONE 'Asia/Tokyo'` sent after connecting. In the last of these, `DEFAULT CURRENT_TIMESTAMP` minus `LocalDateTime.now()` was 32400 s on PostgreSQL and 0 s on TiDB. With both the JVM and the session in UTC (psql after `SET TIME ZONE 'UTC'`, and pgJDBC with the JVM in UTC on a plain connection), both gave 0 minutes in psql and 0 s in pgJDBC, so there was no difference. [ROUND6-RESULTS.md](ROUND6-RESULTS.md)

<a id="no-46"></a>
### No. 46 `setString` can write to a timestamptz column

Writing a date-time string to a timestamptz column with pgJDBC `setString`: PostgreSQL rejects it with `42804` (the column is timestamp with time zone, the expression is character varying), and TiDB accepts it. On TiDB the stored time is 9 hours later (that shift is counted under No. 2).

With `stringtype=unspecified` in the URL, PostgreSQL accepts it too and stores 12:00 in Tokyo, using the session TimeZone (Asia/Tokyo, passed by pgJDBC from the JVM). TiDB with the same setting stored 12:00 UTC (+32400 s) (round 4).

An app built on TiDB that uses `setString` without `stringtype` stops with `42804` when moved to PostgreSQL. A statement that fails on PostgreSQL passes on TiDB, so this is C.

- Severity: C
- Layer: 3 (semantics)
- Official docs: Not documented
- Confidence: Measured
- Minimal repro: [R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt), [R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt)
- Configurations affected: on connections without `stringtype`, PostgreSQL rejected the value with `42804` and TiDB accepted it, in every configuration measured. With `stringtype=unspecified` in the URL, the stored time differed with the JVM in Asia/Tokyo (round 4). With the JVM and the session in UTC, both stored 1796299200 (12:00 UTC), so there was no difference. [ROUND6-RESULTS.md](ROUND6-RESULTS.md)

## Where the official docs and the measurements disagree

These are not differences from PostgreSQL. TiDB returned the same result as PostgreSQL, but the official docs describe different behavior. Each row links to where the docs say it (the quotes are not copied here). That one build (`20261201-0dbe462`) behaved like PostgreSQL does not guarantee that later builds will.

| Item | Official docs | Measured (same as PostgreSQL 17) | Minimal repro |
|---|---|---|---|
| Foreign keys with `DEFERRABLE INITIALLY DEFERRED` | Compatibility page: accepted, but checked immediately, not at COMMIT. Migration guide (English and Japanese): deferred foreign key checks are not supported, and `DEFERRABLE` foreign keys are checked immediately. Basis: [compatibility page, DDL and schema behavior](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#ddl-and-schema-behavior), [migration guide, Check deferred foreign-key constraints](https://docs.pingcap.com/tidbcloud/import-with-psql/#check-deferred-foreign-key-constraints) | An INSERT of a child without a parent returns `INSERT 0 1`, and COMMIT gives `23503`. Inserting the child first and the parent later in the same transaction commits. `SET CONSTRAINTS` also behaves as on PostgreSQL | [r2_probe_fk](results/tidb/r2_probe_fk_20261203-215735.txt) |
| `FOR EACH STATEMENT` triggers | Compatibility page: accepted, but run with row-level semantics. Limits and Constraints page: accepted, but currently run per row. Basis: [compatibility page, Triggers](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#triggers), [Limits and Constraints page, Trigger constraints](https://docs.pingcap.com/tidbcloud/pg-limits-constraints/#trigger-constraints) | For a 3-row INSERT ... SELECT, UPDATE and DELETE, the statement-level BEFORE and AFTER triggers each ran once. They also ran once each for a DELETE of 0 rows | [r2_probe_trigger](results/tidb/r2_probe_trigger_20261203-221444.txt) |
| SMALLINT range | Compatibility page and data types page: PostgreSQL's SMALLINT range is not enforced. Basis: [compatibility page, Data types](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#data-types), [Data Types page, Supported data types](https://docs.pingcap.com/tidbcloud/pg-data-types/#supported-data-types) | Storing in a column is rejected with `22003` on every path: UPDATE, INSERT ... SELECT, text and COPY. Out-of-range values pass only in expressions that do not go through a column (No. 18) | [paths into the column](results/tidb/probe_smallint_20261203-173042.txt) |

## Five findings to watch in practice

1. **[No. 2](#no-2): a date-time without an offset goes in as UTC (S)**. An app that runs on Japan time and uses `LocalDateTime` or date-time literals stores times 9 hours off. Setting the session time zone to Asia/Tokyo does not fix it. A search with a string of the same form matches the shifted rows
2. **[No. 45](#no-45): a timestamp column's `DEFAULT CURRENT_TIMESTAMP` stores UTC time (S)**. An app that keeps the creation time in `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP` gets a time 9 hours earlier, even with the session in Asia/Tokyo. Compared with rows the app wrote to the same column with `LocalDateTime`, the DEFAULT rows are 9 hours earlier (round 4). With the DEFAULT changed to `now() AT TIME ZONE 'Asia/Tokyo'`, TiDB also stored the Tokyo time
3. **[No. 1](#no-1): write skew under SERIALIZABLE (S)**. In an app that relies on SERIALIZABLE to keep an invariant (such as at least one doctor on call), both transactions commit. The downgrade is documented, but in JDBC its warning does not become an exception
4. **[No. 4](#no-4): ENUM comparison in text order (A)**. An app that keeps a status or priority in an ENUM and selects with `>=` or `<` returns the wrong rows. The Limits and Constraints page documents this, but the compatibility page mentions only the sort order
5. **[No. 6](#no-6): timestamptz converted to text is UTC without an offset (A)**. Anything that builds strings in SQL (concatenation with `||`, CSV output and so on) writes times 9 hours off, without an offset

No. 3 (NUMERIC rounding, S) is not in the list. It only affects values with more than 29 significant digits, and it is documented.

## Items not done

| Item | Reason |
|---|---|
| Long-running and large transactions | Not tried. The console of this instance does not show RU, so what large updates consume cannot be checked either |
| JSONB, MERGE, bytea | Not tried. For JSONB, the only check was the result of putting a timestamptz into `jsonb_build_object` (part of checking No. 6) |
| Apps other than Spring Boot (Rails, Prisma and others) | There is one app, with Spring Boot, JPA and Flyway. How other frameworks and drivers behave was not checked |
| pg_dump from PostgreSQL 18 | The local pg_dump 17.12 refuses PostgreSQL 18 with `server version mismatch`. The point to check is whether a dump taken from TiDB restores into PostgreSQL, so TiDB and PostgreSQL 17 were used |
| Resuming from scale-to-zero, dropped connections and reconnecting | Not tried. A connection dropped once during a parallel experiment (the parallel experiments section of [ROUND2-RESULTS-3.md](ROUND2-RESULTS-3.md)) |
| LISTEN/NOTIFY between different sessions | Only checked that a notification arrives in the same session |
| Waiting out the default `idle_in_transaction_session_timeout` (5 minutes) | With 1 second it behaves as on PostgreSQL. The default was read with `SHOW` |
| `pg_cancel_backend` and `pg_terminate_backend` | Cancellation was checked with pgJDBC's `setQueryTimeout` (which sends a cancel request) |
| Sorting with a collation given by `COLLATE` (other than `"C"`) | Only `COLLATE "C"` was checked |
| Calculations in the session time zone, from JDBC (No. 7) | Checked: `SHOW TimeZone` right after connecting and after `SET TIME ZONE`, writing to and reading back timestamptz and timestamp columns (round 3), and the three DEFAULTs of a timestamp column (round 4). Day boundaries, `to_char`, `extract(hour ...)` and other calculations were not tried from JDBC |
| Timestamp column DEFAULTs in sessions other than UTC and Asia/Tokyo | Round 4 used these two sessions. Whether `DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` gives the Tokyo time in other sessions was not checked |
| Measuring RU | The console of this instance does not show RU (checked on the screen) |
| Sequences where several nodes reserve ranges of numbers | Only a few alternating inserts from two sessions were checked (`p1-seq`). Within that, numbers were assigned as on PostgreSQL. The case that tends to cause trouble in a distributed database, where connections land on different nodes and each node reserves a range |
| Rounds 3 and 4 on PostgreSQL 18 | Rounds 3 and 4 ran on PostgreSQL 17 and TiDB |
