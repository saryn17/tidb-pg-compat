# Results (round 2, page 5): ENUM, types, numbers, date-times

**English** | [日本語](ROUND2-RESULTS-5.ja.md)

This page has the results of ENUM, types, numbers and date-times, measured with psql and JDBC. The environment, the other pages, and how the log excerpts and checks are made are on the [round 2 contents page](ROUND2-RESULTS.md).

## ENUM, types, numbers, date-times

On this page and on [ROUND2-RESULTS-6.md](ROUND2-RESULTS-6.md), single-session SQL was run with psql, what JDBC sees with Java, and the two-session cases with the same runner as the experiments in [ROUND2-RESULTS-2.md](ROUND2-RESULTS-2.md). TiDB was run 3 times, PostgreSQL 17 and 18 once each. The checks that look closer at these results (`r2_probe_numlit`, `r2_probe_tz`, `r2_probe_tztext`, `TzJdbc`, `MetaJdbc`) are on these two pages too.

### ENUM (`sql/r2_p1_enum.sql`)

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

### Types (`sql/r2_p1_types.sql`)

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

### Numbers (`sql/r2_p1_numeric.sql`)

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

### Digits of numbers and exponent notation (`sql/r2_probe_numlit.sql`)

A closer look at the results of `r2_p1_types` and `r2_p1_numeric`. TiDB's NUMERIC goes up to an integer part of `79228162514264337593543950335` (2 to the power 96, minus 1), and beyond that gives `22P02 invalid input syntax for type numeric`. Literals in exponent notation from `1e29` up give the same error. Values with more than about 29 significant digits are rounded and stored without an error. Putting `'123456789012345678.12345678901234567890'` into a NUMERIC(38,20) column gives `123456789012345678.12345678901`, and everything from decimal place 12 on is lost. A NUMERIC column without a precision behaves the same, and a value with 40 decimal places was rounded to 28. The constant in the sent value is rounded the same way, so comparing them with `=` in SQL gives t. `'Infinity'::numeric` also gives `22P02`.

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

### Date-times (`sql/r2_p1_datetime.sql`)

`now()` staying fixed within a transaction, `clock_timestamp()` and `statement_timestamp()` moving on, month-end and leap-year arithmetic, `age`, the number patterns of `to_char`, `infinity`, and INTERVAL arithmetic are the same. What differed:

- In an Asia/Tokyo session, `'2026-12-03 12:00:00'::timestamptz` without an offset becomes `21:00:00+09` (PostgreSQL: `12:00:00+09`). `r2_probe_tz` below looks at this in detail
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

### Date-times without an offset and timestamptz (`sql/r2_probe_tz.sql`)

A closer look at the results of `r2_p1_datetime`. With the session at Asia/Tokyo, `'2026-12-03 12:00:00'`, meant as noon in Tokyo, was put into a timestamptz column by 5 routes, and the stored times were compared as UTC epoch seconds. On PostgreSQL all 5 are 1796266800 (12:00 in Tokyo). On TiDB only the one with an offset (`+09`) is 1796266800. The other 4 (the literal, the value through `::timestamp`, assignment from a timestamp column, and a PREPARE argument) are 1796299200 (12:00 UTC, 21:00 in Tokyo). There is no error.

In the same session, a search with `WHERE t = '2026-12-03 12:00:00'` returns 5 rows on PostgreSQL. TiDB returns the 4 shifted rows and not the row that was stored correctly. With `WHERE t = '2026-12-03 12:00:00+09'`, TiDB returns only the 1 row that was stored correctly. In America/New_York, `'2026-12-03 12:00:00'::timestamptz` becomes `07:00:00-05` (PostgreSQL: `12:00:00-05`), and the shift equals the offset. Conversion from `date` to timestamptz gives hour 0 in Tokyo on both. The compatibility page, the data types page and the FAQ say nothing about how input without an offset is interpreted or about the session time zone. The Session Parameters page, fetched on 2026-12-04 (https://docs.pingcap.com/tidbcloud/pg-session-parameters/ ), says "The session time zone affects display and interpretation of `TIMESTAMPTZ` values." and gives `UTC` as the default of `timezone`. This measurement does not match that statement either (No. 2 in FINDINGS.md).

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

### Converting timestamptz to a string (`sql/r2_probe_tztext.sql`)

In the JDBC check (item 6 of `P1Jdbc` in [ROUND2-RESULTS-6.md](ROUND2-RESULTS-6.md)), `t::text` in an Asia/Tokyo session was `2026-12-03 12:00:00` on TiDB. This check looks at whether other conversions to text and JSON give the same. The value is 2026-12-03 12:00 UTC (21:00 in Tokyo). `to_char`, `to_json`, `json_build_object`, `row_to_json`, `json_agg` and `jsonb_build_object` returned the Tokyo time, as on PostgreSQL. On TiDB, `::text`, `CAST(t AS varchar)`, `||`, `concat()` and `format('%s')` returned the UTC time without an offset (`2026-12-03 12:00:00`; PostgreSQL: `2026-12-03 21:00:00+09`). In America/New_York, `::text` stays `2026-12-03 12:00:00`. `t::text::timestamptz = t` is t on both (TiDB also reads the input side as UTC, so the round trip gives back the original).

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

### JDBC with the JVM on Japan time (`java/TzJdbc.java`)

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
