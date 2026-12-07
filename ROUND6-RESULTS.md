# Results (round 6): the JVM in UTC

**English** | [日本語](ROUND6-RESULTS.ja.md)

This page has the results of running the checks of findings No. 2, 6, 7, 45 and 46 in [FINDINGS.md](FINDINGS.md) with the JVM in UTC (`-Duser.timezone=UTC`) and, in psql, with the session in UTC. Those findings were measured with the JVM or the psql session in Asia/Tokyo. The JDBC programs are the ones of rounds 3 and 4, unchanged. The format is the same as [ROUND4-RESULTS.md](ROUND4-RESULTS.md), and the log excerpts were embedded by script from the files in `results/`. At generation, a script checked that the runs give the same output, the expected values, the number of logs and the exit code at the end of each log. If any of them does not hold, generation stops. In the JDBC logs, the expected values are checked per connection-method block ((i) to (iv)). In the psql logs, the check looks at whether a given line is there, is not, or how many times it appears, and not at which part of the log it is in.

## Findings and configurations

"Differs" means that TiDB gave a different result from PostgreSQL 17 in that configuration. The second column links the logs of rounds 2 to 4, which for No. 2 and No. 6 include psql logs with the session in Asia/Tokyo. "JVM and session in UTC" covers psql with `SET TIME ZONE 'UTC'` and JDBC connections (i) and (iv) below, whose sessions were UTC on both databases. "JVM in UTC, session in Asia/Tokyo" is JDBC connection (iii), which sends `SET TIME ZONE 'Asia/Tokyo'` after connecting.

| Finding | JVM in Asia/Tokyo (rounds 3 and 4) | JVM and session in UTC | JVM in UTC, session in Asia/Tokyo |
|---|---|---|---|
| No. 2 (input without an offset goes in as UTC) | Differs. [r2_probe_tz](results/tidb/r2_probe_tz_20261204-054619.txt), [R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt), [R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | No difference. In psql, the expressions and the five rows gave the same epochs on both. In JDBC (i), `setObject(LocalDateTime)`, `setTimestamp`, `setObject(OffsetDateTime)` and the literal gave the same epochs on both | Differs. `setObject(LocalDateTime)` and the literal went in as 12:00 in Tokyo (1796266800) on PostgreSQL and as 12:00 UTC (1796299200) on TiDB |
| No. 6 (timestamptz converted to text has no offset) | Not measured with JDBC and the JVM in Asia/Tokyo. In psql with the session in Asia/Tokyo (round 2), differs. [r2_probe_tztext](results/tidb/r2_probe_tztext_20261204-060253.txt) | Differs. In psql, `::text`, `CAST(... AS varchar)`, `\|\|`, `concat()` and `format()` gave `2026-12-03 12:00:00` on TiDB and `2026-12-03 12:00:00+00` on PostgreSQL | Differs, measured in round 2: part 6 of `P1Jdbc` ran with the JVM in UTC and `SET TIME ZONE 'Asia/Tokyo'`, and `t::text` was `2026-12-03 12:00:00` on TiDB and `2026-12-03 21:00:00+09` on PostgreSQL. [P1Jdbc](results/tidb/p1jdbc_20261204-053912.txt). Round 6 did not measure it again |
| No. 7 (a pgJDBC session starts in UTC) | Differs. [TzJdbc](results/tidb/r2_tz_jdbc_20261204-054802.txt), [R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt), [R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | No difference. In (i) and (iv), `SHOW TimeZone` right after connecting was `UTC` on both | No difference. After `SET TIME ZONE`, `SHOW TimeZone` was `Asia/Tokyo` on both |
| No. 45 (timestamptz converted to timestamp gives UTC time) | Differs. [r3_ts_psql](results/tidb/r3_ts_psql_20261204-104722.txt), [r4_ts_psql](results/tidb/r4_ts_psql_20261204-190459.txt), [R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | No difference. In psql, `DEFAULT CURRENT_TIMESTAMP` and `now()::timestamp` were 0 minutes from the current time in UTC on both. In JDBC (i), the DEFAULT minus `LocalDateTime.now()`, and the DEFAULT row minus the `setObject(LocalDateTime.now())` row in the same column, were 0 s on both | Differs. The DEFAULT minus `LocalDateTime.now()` was 32400 s on PostgreSQL and 0 s on TiDB. The DEFAULT row minus the `setObject(LocalDateTime.now())` row was also 32400 s on PostgreSQL and 0 s on TiDB |
| No. 46 (`setString` into timestamptz) | Differs. [R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt), [R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt) | Differs in (i): PostgreSQL rejected it with `42804`, and TiDB stored 1796299200. No difference in (iv), with `stringtype=unspecified`: both stored 1796299200 | Differs. PostgreSQL rejected it with `42804`, and TiDB stored 1796299200 |

Connection (ii), with `options=-c%20TimeZone=Asia/Tokyo` in the URL, is not in the table. With the JVM in UTC, `SHOW TimeZone` right after connecting was `UTC` on PostgreSQL and `Asia/Tokyo` on TiDB, so the two databases did not run in the same configuration. (In round 3, with the JVM in Asia/Tokyo, it was `Asia/Tokyo` on both.) An explanation of this difference, read from the source, is in [No. 7 of FINDINGS.md](FINDINGS.md#no-7). In (ii), the timestamptz inputs other than `setString` gave the same epochs on both. `setString` was `42804` on PostgreSQL and 1796299200 on TiDB. `DEFAULT LOCALTIMESTAMP` minus `LocalDateTime.now()` was 0 s on PostgreSQL and 32400 s on TiDB. The other two DEFAULTs and the same-column comparison gave the same values on both.

## Environment

- psql: once on PostgreSQL 17.12 (local Docker) and 3 times on TiDB Cloud Starter (PostgreSQL compatible, us-east-1), the same counts as for `r2_probe_tz.sql`. JDBC: each program 3 times on each, the same as in rounds 3 and 4. TiDB build: `20261201-0dbe462` (checked by script in the headers of 9 logs)
- Java is `eclipse-temurin:21-jdk` (OpenJDK 21.0.13.1) with pgJDBC 42.7.15. The JVM was started with `-Duser.timezone=UTC`. Each JDBC log starts with the JVM's time zone: the output has a line `JVM: user.timezone=UTC, default zone UTC` (checked in 12 logs)
- The programs print each stored epoch and its difference from 1796266800 (12:00 in Tokyo), and write "as meant" when that difference is 0. The programs were written for a JVM in Asia/Tokyo, and that reference point was kept. In this round, compare the epochs of the two databases
- Items that compare with the current time print the difference rounded to the minute, as in round 4

## psql: a session in UTC

The SQL is [sql/r6_tz_utc.sql](sql/r6_tz_utc.sql). Parts 1 to 4 are the statements of parts 1 to 4 of `r2_probe_tz.sql` (No. 2), with `SET TIME ZONE 'UTC'` in place of `'Asia/Tokyo'`. Part 5 is parts 1 to 5 of `r2_probe_tztext.sql` (No. 6). Part 6 uses the table of `r3_ts_psql.sql` (No. 45) and prints the difference from the current time in UTC (the epoch of `now()`) in minutes.

- TiDB: 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r6_tz_utc_20261207-125510.txt`, `results/tidb/r6_tz_utc_20261207-125527.txt`, `results/tidb/r6_tz_utc_20261207-125543.txt`
- Expected values on PostgreSQL 17 (checked by script): the output has a line `UTC`, a line `2026-12-03 12:00:00+00 | 2026-12-03 03:00:00+00 | 2026-12-03 12:00:00+00 | 2026-12-03 00:00:00+00`, a line `naive         | 2026-12-03 12:00:00+00 | 1796299200.000000`, a line `offset+09     | 2026-12-03 03:00:00+00 | 1796266800.000000`, a line `prepared      | 2026-12-03 12:00:00+00 | 1796299200.000000`, a line `ts_column     | 2026-12-03 12:00:00+00 | 1796299200.000000`, a line `via_timestamp | 2026-12-03 12:00:00+00 | 1796299200.000000`, exactly 2 lines `naive`, no line `offset+09`, exactly 1 line `2026-12-03 12:00:00+00`, a line `2026-12-03 12:00:00+00 | 2026-12-03 12:00:00+00`, a line `at 2026-12-03 12:00:00+00 | at 2026-12-03 12:00:00+00 | 2026-12-03 12:00:00+00`, exactly 1 line `2026-12-03 12:00:00`, exactly 4 lines containing `"2026-12-03T12:00:00+00:00"`, a line `t            | 2026-12-03 12:00:00+00`, a line `0 |          0 |                  0`, no line containing `ERROR` (checked in 1 log)
- Expected values on TiDB (checked by script): the output has a line `UTC`, a line `2026-12-03 12:00:00+00 | 2026-12-03 03:00:00+00 | 2026-12-03 12:00:00+00 | 2026-12-03 00:00:00+00`, a line `naive         | 2026-12-03 12:00:00+00 | 1796299200.000000`, a line `offset+09     | 2026-12-03 03:00:00+00 | 1796266800.000000`, a line `prepared      | 2026-12-03 12:00:00+00 | 1796299200.000000`, a line `ts_column     | 2026-12-03 12:00:00+00 | 1796299200.000000`, a line `via_timestamp | 2026-12-03 12:00:00+00 | 1796299200.000000`, exactly 2 lines `naive`, no line `offset+09`, exactly 1 line `2026-12-03 12:00:00+00`, a line `2026-12-03 12:00:00 | 2026-12-03 12:00:00`, a line `at 2026-12-03 12:00:00 | at 2026-12-03 12:00:00 | 2026-12-03 12:00:00`, exactly 1 line `2026-12-03 12:00:00`, exactly 4 lines containing `"2026-12-03T12:00:00+00:00"`, a line `t            | 2026-12-03 12:00:00+00`, a line `0 |          0 |                  0`, no line containing `ERROR` (checked in 3 logs)

On both, the expressions in part 1, the epochs in part 3 and the rows found in part 4 were the same. The three values of part 6 (`DEFAULT CURRENT_TIMESTAMP`, `now()::timestamp`, `LOCALTIMESTAMP`) were 0 minutes on both. In part 5, returning the column, `to_char`, the JSON functions and the round trip gave the same. The conversions to text differed. TiDB gave `2026-12-03 12:00:00` without an offset, and PostgreSQL gave `2026-12-03 12:00:00+00`.

TiDB, run 1 (`results/tidb/r6_tz_utc_20261207-125510.txt`):

```text
-- 第6ラウンド。セッションの TimeZone を UTC にして、r2_probe_tz.sql（No. 2）、r2_probe_tztext.sql（No. 6）、r3_ts_psql.sql（No. 45）と同じ確認をする
-- 1〜4 は r2_probe_tz.sql の 1〜4 と同じ文（SET TIME ZONE の値だけが違う）。5 は r2_probe_tztext.sql の 1〜5 と同じ文。6 は r3_ts_psql.sql と同じ表の定義
-- エポック秒: UTC の 12:00 は 1796299200、東京の 12:00 は 1796266800
DROP TABLE IF EXISTS r6_tz;
NOTICE:  00000: table "r6_tz" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r6_tzt;
NOTICE:  00000: table "r6_tzt" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r6_ts;
NOTICE:  00000: table "r6_ts" does not exist, skipping
DROP TABLE
CREATE TABLE r6_tz (k TEXT PRIMARY KEY, t TIMESTAMPTZ, ts TIMESTAMP);
CREATE TABLE
SET TIME ZONE 'UTC';
SET
SHOW TimeZone;
 timezone 
----------
 UTC
(1 row)

-- 1. 式
SELECT '2026-12-03 12:00:00'::timestamptz AS naive_literal,
       '2026-12-03 12:00:00+09'::timestamptz AS with_offset,
       '2026-12-03 12:00:00'::timestamp::timestamptz AS via_timestamp,
       '2026-12-03'::date::timestamptz AS via_date;
     naive_literal      |      with_offset       |     via_timestamp      |        via_date        
------------------------+------------------------+------------------------+------------------------
 2026-12-03 12:00:00+00 | 2026-12-03 03:00:00+00 | 2026-12-03 12:00:00+00 | 2026-12-03 00:00:00+00
(1 row)

-- 2. 列へ入れる
INSERT INTO r6_tz (k, t) VALUES ('naive', '2026-12-03 12:00:00');
INSERT 0 1
INSERT INTO r6_tz (k, t) VALUES ('offset+09', '2026-12-03 12:00:00+09');
INSERT 0 1
INSERT INTO r6_tz (k, t) VALUES ('via_timestamp', '2026-12-03 12:00:00'::timestamp);
INSERT 0 1
INSERT INTO r6_tz (k, t, ts) VALUES ('ts_column', NULL, '2026-12-03 12:00:00');
INSERT 0 1
UPDATE r6_tz SET t = ts WHERE k = 'ts_column';
UPDATE 1
PREPARE r6_tz_ins(text, timestamptz) AS INSERT INTO r6_tz (k, t) VALUES ($1, $2);
PREPARE
EXECUTE r6_tz_ins('prepared', '2026-12-03 12:00:00');
INSERT 0 1
DEALLOCATE r6_tz_ins;
DEALLOCATE
-- 3. 入った時刻（UTC のエポック秒）
SELECT k, t, extract(epoch FROM t) AS epoch_utc FROM r6_tz ORDER BY k;
       k       |           t            |     epoch_utc     
---------------+------------------------+-------------------
 naive         | 2026-12-03 12:00:00+00 | 1796299200.000000
 offset+09     | 2026-12-03 03:00:00+00 | 1796266800.000000
 prepared      | 2026-12-03 12:00:00+00 | 1796299200.000000
 ts_column     | 2026-12-03 12:00:00+00 | 1796299200.000000
 via_timestamp | 2026-12-03 12:00:00+00 | 1796299200.000000
(5 rows)

-- 4. 条件で探す（UTC の 12:00 として入れた行が見つかるか）
SELECT k FROM r6_tz WHERE t = '2026-12-03 12:00:00' ORDER BY k;
       k       
---------------
 naive
 prepared
 ts_column
 via_timestamp
(4 rows)

SELECT k FROM r6_tz WHERE t = '2026-12-03 12:00:00+00' ORDER BY k;
       k       
---------------
 naive
 prepared
 ts_column
 via_timestamp
(4 rows)

-- 5. timestamptz を文字列にする。値は 2026-12-03 12:00 UTC
CREATE TABLE r6_tzt (id INT PRIMARY KEY, t TIMESTAMPTZ);
CREATE TABLE
INSERT INTO r6_tzt VALUES (1, '2026-12-03 12:00:00+00');
INSERT 0 1
SELECT t FROM r6_tzt;
           t            
------------------------
 2026-12-03 12:00:00+00
(1 row)

SELECT t::text AS cast_text, CAST(t AS varchar) AS cast_varchar FROM r6_tzt;
      cast_text      |    cast_varchar     
---------------------+---------------------
 2026-12-03 12:00:00 | 2026-12-03 12:00:00
(1 row)

SELECT 'at ' || t AS concat_op, concat('at ', t) AS concat_fn, format('%s', t) AS format_fn FROM r6_tzt;
       concat_op        |       concat_fn        |      format_fn      
------------------------+------------------------+---------------------
 at 2026-12-03 12:00:00 | at 2026-12-03 12:00:00 | 2026-12-03 12:00:00
(1 row)

SELECT to_char(t, 'YYYY-MM-DD HH24:MI:SS') AS to_char_t FROM r6_tzt;
      to_char_t      
---------------------
 2026-12-03 12:00:00
(1 row)

SELECT to_json(t) AS to_json_t, json_build_object('t', t) AS json_obj FROM r6_tzt;
          to_json_t          |              json_obj               
-----------------------------+-------------------------------------
 "2026-12-03T12:00:00+00:00" | {"t" : "2026-12-03T12:00:00+00:00"}
(1 row)

SELECT row_to_json(r) AS row_json FROM r6_tzt AS r;
                 row_json                 
------------------------------------------
 {"id":1,"t":"2026-12-03T12:00:00+00:00"}
(1 row)

SELECT json_agg(t) AS json_agg_t FROM r6_tzt;
          json_agg_t           
-------------------------------
 ["2026-12-03T12:00:00+00:00"]
(1 row)

SELECT jsonb_build_object('t', t) AS jsonb_obj FROM r6_tzt;
             jsonb_obj              
------------------------------------
 {"t": "2026-12-03T12:00:00+00:00"}
(1 row)

SELECT t::text::timestamptz = t AS roundtrip_eq, t::text::timestamptz AS roundtrip FROM r6_tzt;
 roundtrip_eq |       roundtrip        
--------------+------------------------
 t            | 2026-12-03 12:00:00+00
(1 row)

-- 6. タイムゾーンなしの timestamp 列の DEFAULT CURRENT_TIMESTAMP と、now()::timestamp
-- 現在時刻そのものは実行のたびに変わるので出さない。UTC の壁時計（now() のエポック秒）との差を分で出す
-- extract(epoch FROM timestamp) は、タイムゾーンなしの値を UTC の時刻として数える
CREATE TABLE r6_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ldt TIMESTAMP
);
CREATE TABLE
INSERT INTO r6_ts (id) VALUES (1);
INSERT 0 1
SELECT
  round((extract(epoch FROM created_at) - extract(epoch FROM now())) / 60)::int AS created_at_min,
  round((extract(epoch FROM now()::timestamp) - extract(epoch FROM now())) / 60)::int AS now_ts_min,
  round((extract(epoch FROM LOCALTIMESTAMP) - extract(epoch FROM now())) / 60)::int AS localtimestamp_min
FROM r6_ts WHERE id = 1;
 created_at_min | now_ts_min | localtimestamp_min 
----------------+------------+--------------------
              0 |          0 |                  0
(1 row)

DROP TABLE r6_ts;
DROP TABLE
DROP TABLE r6_tzt;
DROP TABLE
DROP TABLE r6_tz;
DROP TABLE

# psql exit code: 0
```

PostgreSQL 17 (`results/pg17/r6_tz_utc_20261207-125409.txt`):

```text
-- 第6ラウンド。セッションの TimeZone を UTC にして、r2_probe_tz.sql（No. 2）、r2_probe_tztext.sql（No. 6）、r3_ts_psql.sql（No. 45）と同じ確認をする
-- 1〜4 は r2_probe_tz.sql の 1〜4 と同じ文（SET TIME ZONE の値だけが違う）。5 は r2_probe_tztext.sql の 1〜5 と同じ文。6 は r3_ts_psql.sql と同じ表の定義
-- エポック秒: UTC の 12:00 は 1796299200、東京の 12:00 は 1796266800
DROP TABLE IF EXISTS r6_tz;
NOTICE:  00000: table "r6_tz" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r6_tzt;
NOTICE:  00000: table "r6_tzt" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r6_ts;
NOTICE:  00000: table "r6_ts" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r6_tz (k TEXT PRIMARY KEY, t TIMESTAMPTZ, ts TIMESTAMP);
CREATE TABLE
SET TIME ZONE 'UTC';
SET
SHOW TimeZone;
 TimeZone 
----------
 UTC
(1 row)

-- 1. 式
SELECT '2026-12-03 12:00:00'::timestamptz AS naive_literal,
       '2026-12-03 12:00:00+09'::timestamptz AS with_offset,
       '2026-12-03 12:00:00'::timestamp::timestamptz AS via_timestamp,
       '2026-12-03'::date::timestamptz AS via_date;
     naive_literal      |      with_offset       |     via_timestamp      |        via_date        
------------------------+------------------------+------------------------+------------------------
 2026-12-03 12:00:00+00 | 2026-12-03 03:00:00+00 | 2026-12-03 12:00:00+00 | 2026-12-03 00:00:00+00
(1 row)

-- 2. 列へ入れる
INSERT INTO r6_tz (k, t) VALUES ('naive', '2026-12-03 12:00:00');
INSERT 0 1
INSERT INTO r6_tz (k, t) VALUES ('offset+09', '2026-12-03 12:00:00+09');
INSERT 0 1
INSERT INTO r6_tz (k, t) VALUES ('via_timestamp', '2026-12-03 12:00:00'::timestamp);
INSERT 0 1
INSERT INTO r6_tz (k, t, ts) VALUES ('ts_column', NULL, '2026-12-03 12:00:00');
INSERT 0 1
UPDATE r6_tz SET t = ts WHERE k = 'ts_column';
UPDATE 1
PREPARE r6_tz_ins(text, timestamptz) AS INSERT INTO r6_tz (k, t) VALUES ($1, $2);
PREPARE
EXECUTE r6_tz_ins('prepared', '2026-12-03 12:00:00');
INSERT 0 1
DEALLOCATE r6_tz_ins;
DEALLOCATE
-- 3. 入った時刻（UTC のエポック秒）
SELECT k, t, extract(epoch FROM t) AS epoch_utc FROM r6_tz ORDER BY k;
       k       |           t            |     epoch_utc     
---------------+------------------------+-------------------
 naive         | 2026-12-03 12:00:00+00 | 1796299200.000000
 offset+09     | 2026-12-03 03:00:00+00 | 1796266800.000000
 prepared      | 2026-12-03 12:00:00+00 | 1796299200.000000
 ts_column     | 2026-12-03 12:00:00+00 | 1796299200.000000
 via_timestamp | 2026-12-03 12:00:00+00 | 1796299200.000000
(5 rows)

-- 4. 条件で探す（UTC の 12:00 として入れた行が見つかるか）
SELECT k FROM r6_tz WHERE t = '2026-12-03 12:00:00' ORDER BY k;
       k       
---------------
 naive
 prepared
 ts_column
 via_timestamp
(4 rows)

SELECT k FROM r6_tz WHERE t = '2026-12-03 12:00:00+00' ORDER BY k;
       k       
---------------
 naive
 prepared
 ts_column
 via_timestamp
(4 rows)

-- 5. timestamptz を文字列にする。値は 2026-12-03 12:00 UTC
CREATE TABLE r6_tzt (id INT PRIMARY KEY, t TIMESTAMPTZ);
CREATE TABLE
INSERT INTO r6_tzt VALUES (1, '2026-12-03 12:00:00+00');
INSERT 0 1
SELECT t FROM r6_tzt;
           t            
------------------------
 2026-12-03 12:00:00+00
(1 row)

SELECT t::text AS cast_text, CAST(t AS varchar) AS cast_varchar FROM r6_tzt;
       cast_text        |      cast_varchar      
------------------------+------------------------
 2026-12-03 12:00:00+00 | 2026-12-03 12:00:00+00
(1 row)

SELECT 'at ' || t AS concat_op, concat('at ', t) AS concat_fn, format('%s', t) AS format_fn FROM r6_tzt;
         concat_op         |         concat_fn         |       format_fn        
---------------------------+---------------------------+------------------------
 at 2026-12-03 12:00:00+00 | at 2026-12-03 12:00:00+00 | 2026-12-03 12:00:00+00
(1 row)

SELECT to_char(t, 'YYYY-MM-DD HH24:MI:SS') AS to_char_t FROM r6_tzt;
      to_char_t      
---------------------
 2026-12-03 12:00:00
(1 row)

SELECT to_json(t) AS to_json_t, json_build_object('t', t) AS json_obj FROM r6_tzt;
          to_json_t          |              json_obj               
-----------------------------+-------------------------------------
 "2026-12-03T12:00:00+00:00" | {"t" : "2026-12-03T12:00:00+00:00"}
(1 row)

SELECT row_to_json(r) AS row_json FROM r6_tzt AS r;
                 row_json                 
------------------------------------------
 {"id":1,"t":"2026-12-03T12:00:00+00:00"}
(1 row)

SELECT json_agg(t) AS json_agg_t FROM r6_tzt;
          json_agg_t           
-------------------------------
 ["2026-12-03T12:00:00+00:00"]
(1 row)

SELECT jsonb_build_object('t', t) AS jsonb_obj FROM r6_tzt;
             jsonb_obj              
------------------------------------
 {"t": "2026-12-03T12:00:00+00:00"}
(1 row)

SELECT t::text::timestamptz = t AS roundtrip_eq, t::text::timestamptz AS roundtrip FROM r6_tzt;
 roundtrip_eq |       roundtrip        
--------------+------------------------
 t            | 2026-12-03 12:00:00+00
(1 row)

-- 6. タイムゾーンなしの timestamp 列の DEFAULT CURRENT_TIMESTAMP と、now()::timestamp
-- 現在時刻そのものは実行のたびに変わるので出さない。UTC の壁時計（now() のエポック秒）との差を分で出す
-- extract(epoch FROM timestamp) は、タイムゾーンなしの値を UTC の時刻として数える
CREATE TABLE r6_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ldt TIMESTAMP
);
CREATE TABLE
INSERT INTO r6_ts (id) VALUES (1);
INSERT 0 1
SELECT
  round((extract(epoch FROM created_at) - extract(epoch FROM now())) / 60)::int AS created_at_min,
  round((extract(epoch FROM now()::timestamp) - extract(epoch FROM now())) / 60)::int AS now_ts_min,
  round((extract(epoch FROM LOCALTIMESTAMP) - extract(epoch FROM now())) / 60)::int AS localtimestamp_min
FROM r6_ts WHERE id = 1;
 created_at_min | now_ts_min | localtimestamp_min 
----------------+------------+--------------------
              0 |          0 |                  0
(1 row)

DROP TABLE r6_ts;
DROP TABLE
DROP TABLE r6_tzt;
DROP TABLE
DROP TABLE r6_tz;
DROP TABLE

# psql exit code: 0
```

## JDBC: R3TzJdbc with the JVM in UTC

The program is [java/R3TzJdbc.java](java/R3TzJdbc.java) (round 3). On each of the connections (i) plain, (ii) `options=-c%20TimeZone=Asia/Tokyo` in the URL and (iii) `SET TIME ZONE 'Asia/Tokyo'` after connecting, it writes "12:00 on 2026-12-03 in Tokyo" to a timestamptz column in 5 ways. On (i) and (iii) it also compares a timestamp column's `DEFAULT CURRENT_TIMESTAMP` with `LocalDateTime.now()`.

- PostgreSQL 17: 3 runs give the same output: `results/pg17/r6_r3_tz_jdbc_utc_20261207-125419.txt`, `results/pg17/r6_r3_tz_jdbc_utc_20261207-125423.txt`, `results/pg17/r6_r3_tz_jdbc_utc_20261207-125428.txt`
- TiDB: 3 runs give the same output: `results/tidb/r6_r3_tz_jdbc_utc_20261207-125626.txt`, `results/tidb/r6_r3_tz_jdbc_utc_20261207-125652.txt`, `results/tidb/r6_r3_tz_jdbc_utc_20261207-125721.txt`
- Expected values on PostgreSQL 17 (checked by script, per connection-method block):
  - block (i) has a line `SHOW TimeZone right after connecting: UTC`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line containing `insert b setString("2026-12-03 12:00:00"): error 42804`, a line `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)`, a line `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)` (checked in 3 logs)
  - block (ii) has a line `SHOW TimeZone right after connecting: UTC`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line containing `insert b setString("2026-12-03 12:00:00"): error 42804`, a line `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)`, a line `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)` (checked in 3 logs)
  - block (iii) has a line `SHOW TimeZone right after connecting: UTC`, a line `SHOW TimeZone after SET TIME ZONE: Asia/Tokyo`, a line containing `insert b setString("2026-12-03 12:00:00"): error 42804`, a line `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)`, a line `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)`, a line `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)`, a line `1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 32400 s` (checked in 3 logs)
- Expected values on TiDB (checked by script, per connection-method block):
  - block (i) has a line `SHOW TimeZone right after connecting: UTC`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)`, a line `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)`, no line containing `error` (checked in 3 logs)
  - block (ii) has a line `SHOW TimeZone right after connecting: Asia/Tokyo`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)`, a line `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)`, no line containing `error` (checked in 3 logs)
  - block (iii) has a line `SHOW TimeZone right after connecting: UTC`, a line `SHOW TimeZone after SET TIME ZONE: Asia/Tokyo`, a line `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)`, a line `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)`, no line containing `error` (checked in 3 logs)

TiDB, run 1 (`results/tidb/r6_r3_tz_jdbc_utc_20261207-125626.txt`):

```text
JVM: user.timezone=UTC, default zone UTC
== (i) connect as is
  SHOW TimeZone right after connecting: UTC
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: UTC
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00

# exit code: 0
```

PostgreSQL 17, run 1 (`results/pg17/r6_r3_tz_jdbc_utc_20261207-125419.txt`):

```text
JVM: user.timezone=UTC, default zone UTC
== (i) connect as is
  SHOW TimeZone right after connecting: UTC
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: UTC
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: UTC
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 32400 s
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00

# exit code: 0
```

## JDBC: R4TzDefaults with the JVM in UTC

The program is [java/R4TzDefaults.java](java/R4TzDefaults.java) (round 4). On (i) to (iii), after the same 5 writes, it inserts a row of `r4_ts` with the three DEFAULTs (`CURRENT_TIMESTAMP`, `LOCALTIMESTAMP`, `now() AT TIME ZONE 'Asia/Tokyo'`) and prints the difference of each from `LocalDateTime.now()`, then the DEFAULT row's `created_at` minus that of a row written with `setObject(LocalDateTime.now())`. On (iv), `stringtype=unspecified` in the URL, it writes with `setString`.

- PostgreSQL 17: 3 runs give the same output: `results/pg17/r6_r4_tz_jdbc_utc_20261207-125432.txt`, `results/pg17/r6_r4_tz_jdbc_utc_20261207-125436.txt`, `results/pg17/r6_r4_tz_jdbc_utc_20261207-125441.txt`
- TiDB: 3 runs give the same output: `results/tidb/r6_r4_tz_jdbc_utc_20261207-125753.txt`, `results/tidb/r6_r4_tz_jdbc_utc_20261207-125827.txt`, `results/tidb/r6_r4_tz_jdbc_utc_20261207-125901.txt`
- Expected values on PostgreSQL 17 (checked by script, per connection-method block):
  - block (i) has a line `SHOW TimeZone right after connecting: UTC`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line containing `insert b setString("2026-12-03 12:00:00"): error 42804`, a line `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)`, a line `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)`, a line `c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)`, a line `c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s`, a line `same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)` (checked in 3 logs)
  - block (ii) has a line `SHOW TimeZone right after connecting: UTC`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line containing `insert b setString("2026-12-03 12:00:00"): error 42804`, a line `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)`, a line `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)`, a line `c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)`, a line `c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s`, a line `same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)` (checked in 3 logs)
  - block (iii) has a line `SHOW TimeZone right after connecting: UTC`, a line `SHOW TimeZone after SET TIME ZONE: Asia/Tokyo`, a line containing `insert b setString("2026-12-03 12:00:00"): error 42804`, a line `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)`, a line `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)`, a line `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)`, a line `created_at DEFAULT CURRENT_TIMESTAMP: 32400 s`, a line `c_local DEFAULT LOCALTIMESTAMP: 32400 s`, a line `c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s`, a line `same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 32400 s` (checked in 3 logs)
  - block (iv) has a line `SHOW TimeZone right after connecting: UTC`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)`, no line containing `error` (checked in 3 logs)
- Expected values on TiDB (checked by script, per connection-method block):
  - block (i) has a line `SHOW TimeZone right after connecting: UTC`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)`, a line `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)`, a line `c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)`, a line `c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s`, a line `same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)`, no line containing `error` (checked in 3 logs)
  - block (ii) has a line `SHOW TimeZone right after connecting: Asia/Tokyo`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)`, a line `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)`, a line `c_local DEFAULT LOCALTIMESTAMP: 32400 s`, a line `c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s`, a line `same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)`, no line containing `error` (checked in 3 logs)
  - block (iii) has a line `SHOW TimeZone right after connecting: UTC`, a line `SHOW TimeZone after SET TIME ZONE: Asia/Tokyo`, a line `a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)`, a line `e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)`, a line `created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)`, a line `c_local DEFAULT LOCALTIMESTAMP: 32400 s`, a line `c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s`, a line `same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)`, no line containing `error` (checked in 3 logs)
  - block (iv) has a line `SHOW TimeZone right after connecting: UTC`, no line containing `SHOW TimeZone after SET TIME ZONE`, a line `b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)`, no line containing `error` (checked in 3 logs)

TiDB, run 1 (`results/tidb/r6_r4_tz_jdbc_utc_20261207-125753.txt`):

```text
JVM: user.timezone=UTC, default zone UTC
== (i) connect as is
  SHOW TimeZone right after connecting: UTC
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 32400 s
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: UTC
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 32400 s
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (iv) URL with stringtype=unspecified
  SHOW TimeZone right after connecting: UTC
  timestamptz column, the insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)

# exit code: 0
```

PostgreSQL 17, run 1 (`results/pg17/r6_r4_tz_jdbc_utc_20261207-125432.txt`):

```text
JVM: user.timezone=UTC, default zone UTC
== (i) connect as is
  SHOW TimeZone right after connecting: UTC
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: UTC
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: UTC
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 32400 s
    c_local DEFAULT LOCALTIMESTAMP: 32400 s
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 32400 s
== (iv) URL with stringtype=unspecified
  SHOW TimeZone right after connecting: UTC
  timestamptz column, the insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)

# exit code: 0
```
