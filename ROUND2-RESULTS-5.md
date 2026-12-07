# Results (round 2, page 5): ENUM, types, numbers, date-times

**English** | [日本語](ROUND2-RESULTS-5.ja.md)

This page has the results of ENUM, types, numbers and date-times, measured with psql and JDBC (first half of area P1). The environment, the other pages, and how the log excerpts and checks are made are on the [round 2 contents page](ROUND2-RESULTS.md).

## P1

The P1 checks (3.3 to 3.5, 5.3 to 5.8). Single-session SQL was run with psql, what JDBC sees with Java, and the two-session cases with the same runner as the experiments in [ROUND2-RESULTS-2.md](ROUND2-RESULTS-2.md). TiDB was run 3 times, PostgreSQL 17 and 18 once each. The checks that look closer at the P1 results (`r2_probe_numlit`, `r2_probe_tz`, `r2_probe_tztext`, `TzJdbc`, `MetaJdbc`) are in this section too.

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

A closer look at the results of `r2_p1_types` and `r2_p1_numeric`. TiDB's NUMERIC goes up to an integer part of `79228162514264337593543950335` (2 to the power 96, minus 1), and beyond that gives `22P02 invalid input syntax for type numeric`. Literals in exponent notation from `1e29` up give the same error. Values with more than about 29 significant digits are rounded and stored without an error. Putting `'123456789012345678.12345678901234567890'` into a NUMERIC(38,20) column gives `123456789012345678.12345678901`, and everything from decimal place 12 on is lost. A NUMERIC column without a precision behaves the same, and a value with 40 decimal places was rounded to 28. The constant in the sent value is rounded the same way, so comparing them with `=` in SQL gives t. `'Infinity'::numeric` also gives `22P02`.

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

- In an Asia/Tokyo session, `'2026-12-03 12:00:00'::timestamptz` without an offset becomes `21:00:00+09` (PostgreSQL: `12:00:00+09`). `r2_probe_tz` below looks at this in detail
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

A closer look at the results of `r2_p1_datetime`. With the session at Asia/Tokyo, `'2026-12-03 12:00:00'`, meant as noon in Tokyo, was put into a timestamptz column by 5 routes, and the stored times were compared as UTC epoch seconds. On PostgreSQL all 5 are 1796266800 (12:00 in Tokyo). On TiDB only the one with an offset (`+09`) is 1796266800. The other 4 (the literal, the value through `::timestamp`, assignment from a timestamp column, and a PREPARE argument) are 1796299200 (12:00 UTC, 21:00 in Tokyo). There is no error.

In the same session, a search with `WHERE t = '2026-12-03 12:00:00'` returns 5 rows on PostgreSQL. TiDB returns the 4 shifted rows and not the row that was stored correctly. With `WHERE t = '2026-12-03 12:00:00+09'`, TiDB returns only the 1 row that was stored correctly. In America/New_York, `'2026-12-03 12:00:00'::timestamptz` becomes `07:00:00-05` (PostgreSQL: `12:00:00-05`), and the shift equals the offset. Conversion from `date` to timestamptz gives hour 0 in Tokyo on both. The compatibility page, the data types page and the FAQ say nothing about how input without an offset is interpreted or about the session time zone. The Session Parameters page, fetched on 2026-12-04 (https://docs.pingcap.com/tidbcloud/pg-session-parameters/ ), says "The session time zone affects display and interpretation of `TIMESTAMPTZ` values." and gives `UTC` as the default of `timezone`. This measurement does not match that statement either (No. 2 in FINDINGS.md).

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

In the JDBC check (item 6 of `P1Jdbc` in [ROUND2-RESULTS-6.md](ROUND2-RESULTS-6.md)), `t::text` in an Asia/Tokyo session was `2026-12-03 12:00:00` on TiDB. This check looks at whether other conversions to text and JSON give the same. The value is 2026-12-03 12:00 UTC (21:00 in Tokyo). `to_char`, `to_json`, `json_build_object`, `row_to_json`, `json_agg` and `jsonb_build_object` returned the Tokyo time, as on PostgreSQL. On TiDB, `::text`, `CAST(t AS varchar)`, `||`, `concat()` and `format('%s')` returned the UTC time without an offset (`2026-12-03 12:00:00`; PostgreSQL: `2026-12-03 21:00:00+09`). In America/New_York, `::text` stays `2026-12-03 12:00:00`. `t::text::timestamptz = t` is t on both (TiDB also reads the input side as UTC, so the round trip gives back the original).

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
