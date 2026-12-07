# Results (round 2, page 6): identifiers, sessions, metadata, JDBC, pg_dump, two-session checks

**English** | [日本語](ROUND2-RESULTS-6.ja.md)

This page has the results of identifiers, session settings, metadata, JDBC's DatabaseMetaData, pg_dump, and the two-session checks of advisory locks, `lock_timeout` and sequences. The environment, the other pages, and how the log excerpts and checks are made are on the [round 2 contents page](ROUND2-RESULTS.md).

## Identifiers, sessions, metadata, JDBC, pg_dump, two-session checks

How these checks were run, and how many times, is at the start of [ROUND2-RESULTS-5.md](ROUND2-RESULTS-5.md).

### Identifiers, schemas, collation (`sql/r2_p1_ident.sql`)

The case of identifiers, schemas and `search_path`, comparison of strings with trailing spaces, LIKE/ILIKE, and the position of NULLs in ordering are the same. What differed:

- The database collation is `C` (the PostgreSQL container: `en_US.utf8`). So `ORDER BY` follows code order, `'a' < 'B'` is f and `'B' < 'a'` is t. Uppercase letters come before lowercase (in the order `A`, `B`, `_x`, `a`, `b`, `z`). For the same reason, the order of a sorted UNIQUE column changes. The order with `COLLATE "C"` is the same on both. On PostgreSQL too, a database created with `C` gives the same order as TiDB
- Errors have no `LINE` and `^` lines

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:51:56 JST (2026-12-03T13:51:56Z) / PostgreSQL 18 2026-12-03 22:52:16 JST (2026-12-03T13:52:16Z) / TiDB 2026-12-04 05:38:00 JST (2026-12-03T20:38:00Z) |
| What was run | [sql/r2_p1_ident.sql](sql/r2_p1_ident.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_p1_ident_20261204-053820.txt`, `results/tidb/r2_p1_ident_20261204-054153.txt`, `results/tidb/r2_p1_ident_20261204-054526.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_p1_ident_20261203-225218.txt](results/pg18/r2_p1_ident_20261203-225218.txt) |

PostgreSQL 17 ([r2_p1_ident_20261203-225158.txt](results/pg17/r2_p1_ident_20261203-225158.txt)):

```text
-- 識別子、スキーマ、照合順序、NULL の並び順（指示書 5.4）
\pset null '(null)'
Null display is "(null)".
-- 1. 識別子の大文字小文字
DROP TABLE IF EXISTS "R2User";
NOTICE:  00000: table "R2User" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r2user;
NOTICE:  00000: table "r2user" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE "R2User" (id INT PRIMARY KEY, "Name" TEXT);
CREATE TABLE
CREATE TABLE r2user (id INT PRIMARY KEY, name TEXT);
CREATE TABLE
INSERT INTO "R2User" VALUES (1, 'quoted');
INSERT 0 1
INSERT INTO r2user VALUES (1, 'plain');
INSERT 0 1
SELECT id, "Name" FROM "R2User";
 id |  Name  
----+--------
  1 | quoted
(1 row)

SELECT id, name FROM r2user;
 id | name  
----+-------
  1 | plain
(1 row)

SELECT id, name FROM R2User;
 id | name  
----+-------
  1 | plain
(1 row)

SELECT name FROM "R2User";
ERROR:  42703: column "name" does not exist
LINE 1: SELECT name FROM "R2User";
               ^
HINT:  Perhaps you meant to reference the column "R2User.Name".
LOCATION:  errorMissingColumn, parse_relation.c:3723
SELECT table_name FROM information_schema.tables WHERE lower(table_name) = 'r2user' ORDER BY table_name;
 table_name 
------------
 R2User
 r2user
(2 rows)

DROP TABLE "R2User";
DROP TABLE
DROP TABLE r2user;
DROP TABLE
-- 2. スキーマと search_path（テナントごとにスキーマを分ける設計）
DROP TABLE IF EXISTS r2_tenant_x.r2_doc;
NOTICE:  00000: schema "r2_tenant_x" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1431
DROP TABLE
DROP SCHEMA IF EXISTS r2_tenant_x;
NOTICE:  00000: schema "r2_tenant_x" does not exist, skipping
LOCATION:  does_not_exist_skipping, dropcmds.c:521
DROP SCHEMA
DROP TABLE IF EXISTS public.r2_doc;
NOTICE:  00000: table "r2_doc" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE SCHEMA r2_tenant_x;
CREATE SCHEMA
CREATE TABLE r2_tenant_x.r2_doc (id INT PRIMARY KEY, v TEXT);
CREATE TABLE
CREATE TABLE public.r2_doc (id INT PRIMARY KEY, v TEXT);
CREATE TABLE
INSERT INTO r2_tenant_x.r2_doc VALUES (1, 'tenant x');
INSERT 0 1
INSERT INTO public.r2_doc VALUES (1, 'public');
INSERT 0 1
SHOW search_path;
   search_path   
-----------------
 "$user", public
(1 row)

SELECT v FROM r2_doc;
   v    
--------
 public
(1 row)

SET search_path TO r2_tenant_x, public;
SET
SHOW search_path;
     search_path     
---------------------
 r2_tenant_x, public
(1 row)

SELECT current_schema();
 current_schema 
----------------
 r2_tenant_x
(1 row)

SELECT v FROM r2_doc;
    v     
----------
 tenant x
(1 row)

INSERT INTO r2_doc VALUES (2, 'unqualified insert');
INSERT 0 1
RESET search_path;
RESET
SELECT 'r2_tenant_x' AS schema_name, id, v FROM r2_tenant_x.r2_doc
UNION ALL SELECT 'public', id, v FROM public.r2_doc ORDER BY 1, 2;
 schema_name | id |         v          
-------------+----+--------------------
 public      |  1 | public
 r2_tenant_x |  1 | tenant x
 r2_tenant_x |  2 | unqualified insert
(3 rows)

SELECT schema_name FROM information_schema.schemata WHERE schema_name = 'r2_tenant_x';
 schema_name 
-------------
 r2_tenant_x
(1 row)

DROP TABLE r2_tenant_x.r2_doc;
DROP TABLE
DROP SCHEMA r2_tenant_x;
DROP SCHEMA
DROP TABLE public.r2_doc;
DROP TABLE
-- 3. 文字列の比較（末尾の空白、大文字小文字）
SELECT 'a' = 'a ' AS text_trailing, 'a'::varchar = 'a '::varchar AS varchar_trailing, 'A' = 'a' AS upper_eq_lower;
 text_trailing | varchar_trailing | upper_eq_lower 
---------------+------------------+----------------
 f             | f                | f
(1 row)

SELECT 'a' < 'B' AS a_lt_upper_b, 'a' < 'b' AS a_lt_b, 'B' < 'a' AS upper_b_lt_a;
 a_lt_upper_b | a_lt_b | upper_b_lt_a 
--------------+--------+--------------
 t            | t      | f
(1 row)

DROP TABLE IF EXISTS r2_u;
NOTICE:  00000: table "r2_u" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_u (s TEXT UNIQUE, vs VARCHAR(10) UNIQUE);
CREATE TABLE
INSERT INTO r2_u VALUES ('a', 'a');
INSERT 0 1
INSERT INTO r2_u VALUES ('a ', 'a ');
INSERT 0 1
INSERT INTO r2_u VALUES ('A', 'A');
INSERT 0 1
SELECT '[' || s || ']' AS s, '[' || vs || ']' AS vs FROM r2_u ORDER BY s;
  s   |  vs  
------+------
 [a ] | [a ]
 [a]  | [a]
 [A]  | [A]
(3 rows)

SELECT count(*) AS rows_eq_a FROM r2_u WHERE s = 'a';
 rows_eq_a 
-----------
         1
(1 row)

DROP TABLE r2_u;
DROP TABLE
-- 4. 並び順（英字、記号、数字、ひらがな、カタカナ、漢字、半角カナ、アクセント付き）
SELECT datcollate, datctype FROM pg_database WHERE datname = current_database();
 datcollate |  datctype  
------------+------------
 en_US.utf8 | en_US.utf8
(1 row)

SELECT s FROM (VALUES ('b'), ('B'), ('a'), ('A'), ('_x'), ('1'), ('あ'), ('ア'), ('亜'), ('ｱ'), ('é'), ('z'), ('い'), ('か')) AS t(s) ORDER BY s;
 s  
----
 1
 a
 A
 b
 B
 é
 _x
 z
 あ
 ア
 ｱ
 い
 か
 亜
(14 rows)

SELECT s FROM (VALUES ('b'), ('B'), ('a'), ('A'), ('_x'), ('1'), ('あ'), ('ア'), ('亜'), ('ｱ'), ('é'), ('z'), ('い'), ('か')) AS t(s) ORDER BY s COLLATE "C";
 s  
----
 1
 A
 B
 _x
 a
 b
 z
 é
 あ
 い
 か
 ア
 亜
 ｱ
(14 rows)

SELECT upper('é') AS upper_e_acute, lower('Ä') AS lower_a_umlaut, length('あいう') AS len_ja, octet_length('あいう') AS octets_ja;
 upper_e_acute | lower_a_umlaut | len_ja | octets_ja 
---------------+----------------+--------+-----------
 É             | ä              |      3 |         9
(1 row)

-- 5. LIKE と ILIKE
SELECT 'Tokyo' LIKE 'tok%' AS like_lower, 'Tokyo' LIKE 'Tok%' AS like_exact, 'Tokyo' ILIKE 'tok%' AS ilike;
 like_lower | like_exact | ilike 
------------+------------+-------
 f          | t          | t
(1 row)

SELECT 'a_b' LIKE 'a\_b' AS escaped_underscore, 'axb' LIKE 'a\_b' AS escaped_no_match, 'TOKYO' ~* 'tokyo' AS regex_ci, 'ÉCOLE' ILIKE 'école' AS ilike_accent;
 escaped_underscore | escaped_no_match | regex_ci | ilike_accent 
--------------------+------------------+----------+--------------
 t                  | f                | t        | t
(1 row)

SELECT 'あいう' LIKE 'あ%' AS like_ja, 'アイウ' ILIKE 'あ%' AS ilike_kana;
 like_ja | ilike_kana 
---------+------------
 t       | f
(1 row)

-- 6. NULL の並び順（PostgreSQL は昇順で NULL が最後、降順で最初）
SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v;
   v    
--------
      1
      2
 (null)
(3 rows)

SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v DESC;
   v    
--------
 (null)
      2
      1
(3 rows)

SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v NULLS FIRST;
   v    
--------
 (null)
      1
      2
(3 rows)

SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v DESC NULLS LAST;
   v    
--------
      2
      1
 (null)
(3 rows)

DROP TABLE IF EXISTS r2_n;
NOTICE:  00000: table "r2_n" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_n (id INT PRIMARY KEY, v INT);
CREATE TABLE
CREATE INDEX r2_n_v ON r2_n (v);
CREATE INDEX
INSERT INTO r2_n VALUES (1, 2), (2, NULL), (3, 1);
INSERT 0 3
SELECT id, v FROM r2_n ORDER BY v;
 id |   v    
----+--------
  3 |      1
  1 |      2
  2 | (null)
(3 rows)

SELECT id, v FROM r2_n ORDER BY v DESC;
 id |   v    
----+--------
  2 | (null)
  1 |      2
  3 |      1
(3 rows)

SELECT id, v FROM r2_n ORDER BY v LIMIT 1;
 id | v 
----+---
  3 | 1
(1 row)

SELECT min(v) AS min_v, max(v) AS max_v FROM r2_n;
 min_v | max_v 
-------+-------
     1 |     2
(1 row)

DROP TABLE r2_n;
DROP TABLE

# psql exit code: 0
```

TiDB ([r2_p1_ident_20261204-053820.txt](results/tidb/r2_p1_ident_20261204-053820.txt)):

```text
-- 識別子、スキーマ、照合順序、NULL の並び順（指示書 5.4）
\pset null '(null)'
Null display is "(null)".
-- 1. 識別子の大文字小文字
DROP TABLE IF EXISTS "R2User";
NOTICE:  00000: table "R2User" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r2user;
NOTICE:  00000: table "r2user" does not exist, skipping
DROP TABLE
CREATE TABLE "R2User" (id INT PRIMARY KEY, "Name" TEXT);
CREATE TABLE
CREATE TABLE r2user (id INT PRIMARY KEY, name TEXT);
CREATE TABLE
INSERT INTO "R2User" VALUES (1, 'quoted');
INSERT 0 1
INSERT INTO r2user VALUES (1, 'plain');
INSERT 0 1
SELECT id, "Name" FROM "R2User";
 id |  Name  
----+--------
  1 | quoted
(1 row)

SELECT id, name FROM r2user;
 id | name  
----+-------
  1 | plain
(1 row)

SELECT id, name FROM R2User;
 id | name  
----+-------
  1 | plain
(1 row)

SELECT name FROM "R2User";
ERROR:  42703: column "name" does not exist
HINT:  Perhaps you meant to reference the column "R2User.Name".
SELECT table_name FROM information_schema.tables WHERE lower(table_name) = 'r2user' ORDER BY table_name;
 table_name 
------------
 R2User
 r2user
(2 rows)

DROP TABLE "R2User";
DROP TABLE
DROP TABLE r2user;
DROP TABLE
-- 2. スキーマと search_path（テナントごとにスキーマを分ける設計）
DROP TABLE IF EXISTS r2_tenant_x.r2_doc;
NOTICE:  00000: table "r2_doc" does not exist, skipping
DROP TABLE
DROP SCHEMA IF EXISTS r2_tenant_x;
DROP SCHEMA
DROP TABLE IF EXISTS public.r2_doc;
NOTICE:  00000: table "r2_doc" does not exist, skipping
DROP TABLE
CREATE SCHEMA r2_tenant_x;
CREATE SCHEMA
CREATE TABLE r2_tenant_x.r2_doc (id INT PRIMARY KEY, v TEXT);
CREATE TABLE
CREATE TABLE public.r2_doc (id INT PRIMARY KEY, v TEXT);
CREATE TABLE
INSERT INTO r2_tenant_x.r2_doc VALUES (1, 'tenant x');
INSERT 0 1
INSERT INTO public.r2_doc VALUES (1, 'public');
INSERT 0 1
SHOW search_path;
   search_path   
-----------------
 "$user", public
(1 row)

SELECT v FROM r2_doc;
   v    
--------
 public
(1 row)

SET search_path TO r2_tenant_x, public;
SET
SHOW search_path;
     search_path     
---------------------
 r2_tenant_x, public
(1 row)

SELECT current_schema();
 current_schema 
----------------
 r2_tenant_x
(1 row)

SELECT v FROM r2_doc;
    v     
----------
 tenant x
(1 row)

INSERT INTO r2_doc VALUES (2, 'unqualified insert');
INSERT 0 1
RESET search_path;
RESET
SELECT 'r2_tenant_x' AS schema_name, id, v FROM r2_tenant_x.r2_doc
UNION ALL SELECT 'public', id, v FROM public.r2_doc ORDER BY 1, 2;
 schema_name | id |         v          
-------------+----+--------------------
 public      |  1 | public
 r2_tenant_x |  1 | tenant x
 r2_tenant_x |  2 | unqualified insert
(3 rows)

SELECT schema_name FROM information_schema.schemata WHERE schema_name = 'r2_tenant_x';
 schema_name 
-------------
 r2_tenant_x
(1 row)

DROP TABLE r2_tenant_x.r2_doc;
DROP TABLE
DROP SCHEMA r2_tenant_x;
DROP SCHEMA
DROP TABLE public.r2_doc;
DROP TABLE
-- 3. 文字列の比較（末尾の空白、大文字小文字）
SELECT 'a' = 'a ' AS text_trailing, 'a'::varchar = 'a '::varchar AS varchar_trailing, 'A' = 'a' AS upper_eq_lower;
 text_trailing | varchar_trailing | upper_eq_lower 
---------------+------------------+----------------
 f             | f                | f
(1 row)

SELECT 'a' < 'B' AS a_lt_upper_b, 'a' < 'b' AS a_lt_b, 'B' < 'a' AS upper_b_lt_a;
 a_lt_upper_b | a_lt_b | upper_b_lt_a 
--------------+--------+--------------
 f            | t      | t
(1 row)

DROP TABLE IF EXISTS r2_u;
NOTICE:  00000: table "r2_u" does not exist, skipping
DROP TABLE
CREATE TABLE r2_u (s TEXT UNIQUE, vs VARCHAR(10) UNIQUE);
CREATE TABLE
INSERT INTO r2_u VALUES ('a', 'a');
INSERT 0 1
INSERT INTO r2_u VALUES ('a ', 'a ');
INSERT 0 1
INSERT INTO r2_u VALUES ('A', 'A');
INSERT 0 1
SELECT '[' || s || ']' AS s, '[' || vs || ']' AS vs FROM r2_u ORDER BY s;
  s   |  vs  
------+------
 [A]  | [A]
 [a ] | [a ]
 [a]  | [a]
(3 rows)

SELECT count(*) AS rows_eq_a FROM r2_u WHERE s = 'a';
 rows_eq_a 
-----------
         1
(1 row)

DROP TABLE r2_u;
DROP TABLE
-- 4. 並び順（英字、記号、数字、ひらがな、カタカナ、漢字、半角カナ、アクセント付き）
SELECT datcollate, datctype FROM pg_database WHERE datname = current_database();
 datcollate | datctype 
------------+----------
 C          | C
(1 row)

SELECT s FROM (VALUES ('b'), ('B'), ('a'), ('A'), ('_x'), ('1'), ('あ'), ('ア'), ('亜'), ('ｱ'), ('é'), ('z'), ('い'), ('か')) AS t(s) ORDER BY s;
 s  
----
 1
 A
 B
 _x
 a
 b
 z
 é
 あ
 い
 か
 ア
 亜
 ｱ
(14 rows)

SELECT s FROM (VALUES ('b'), ('B'), ('a'), ('A'), ('_x'), ('1'), ('あ'), ('ア'), ('亜'), ('ｱ'), ('é'), ('z'), ('い'), ('か')) AS t(s) ORDER BY s COLLATE "C";
 s  
----
 1
 A
 B
 _x
 a
 b
 z
 é
 あ
 い
 か
 ア
 亜
 ｱ
(14 rows)

SELECT upper('é') AS upper_e_acute, lower('Ä') AS lower_a_umlaut, length('あいう') AS len_ja, octet_length('あいう') AS octets_ja;
 upper_e_acute | lower_a_umlaut | len_ja | octets_ja 
---------------+----------------+--------+-----------
 É             | ä              |      3 |         9
(1 row)

-- 5. LIKE と ILIKE
SELECT 'Tokyo' LIKE 'tok%' AS like_lower, 'Tokyo' LIKE 'Tok%' AS like_exact, 'Tokyo' ILIKE 'tok%' AS ilike;
 like_lower | like_exact | ilike 
------------+------------+-------
 f          | t          | t
(1 row)

SELECT 'a_b' LIKE 'a\_b' AS escaped_underscore, 'axb' LIKE 'a\_b' AS escaped_no_match, 'TOKYO' ~* 'tokyo' AS regex_ci, 'ÉCOLE' ILIKE 'école' AS ilike_accent;
 escaped_underscore | escaped_no_match | regex_ci | ilike_accent 
--------------------+------------------+----------+--------------
 t                  | f                | t        | t
(1 row)

SELECT 'あいう' LIKE 'あ%' AS like_ja, 'アイウ' ILIKE 'あ%' AS ilike_kana;
 like_ja | ilike_kana 
---------+------------
 t       | f
(1 row)

-- 6. NULL の並び順（PostgreSQL は昇順で NULL が最後、降順で最初）
SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v;
   v    
--------
      1
      2
 (null)
(3 rows)

SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v DESC;
   v    
--------
 (null)
      2
      1
(3 rows)

SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v NULLS FIRST;
   v    
--------
 (null)
      1
      2
(3 rows)

SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v DESC NULLS LAST;
   v    
--------
      2
      1
 (null)
(3 rows)

DROP TABLE IF EXISTS r2_n;
NOTICE:  00000: table "r2_n" does not exist, skipping
DROP TABLE
CREATE TABLE r2_n (id INT PRIMARY KEY, v INT);
CREATE TABLE
CREATE INDEX r2_n_v ON r2_n (v);
CREATE INDEX
INSERT INTO r2_n VALUES (1, 2), (2, NULL), (3, 1);
INSERT 0 3
SELECT id, v FROM r2_n ORDER BY v;
 id |   v    
----+--------
  3 |      1
  1 |      2
  2 | (null)
(3 rows)

SELECT id, v FROM r2_n ORDER BY v DESC;
 id |   v    
----+--------
  2 | (null)
  1 |      2
  3 |      1
(3 rows)

SELECT id, v FROM r2_n ORDER BY v LIMIT 1;
 id | v 
----+---
  3 | 1
(1 row)

SELECT min(v) AS min_v, max(v) AS max_v FROM r2_n;
 min_v | max_v 
-------+-------
     1 |     2
(1 row)

DROP TABLE r2_n;
DROP TABLE

# psql exit code: 0
```

### Advisory locks, LISTEN/NOTIFY, READ ONLY, timeouts (`sql/r2_p1_session.sql`)

The advisory lock functions, LISTEN/NOTIFY in the same session (the notification arrives), READ ONLY transactions and `default_transaction_read_only`, `57014` with `statement_timeout` at 1 second, and the connection being closed (`25P03`) with `idle_in_transaction_session_timeout` at 1 second are the same. What differed:

- No WARNING when releasing an advisory lock that is not held
- The default `statement_timeout` is `43200000ms` (12 hours) and the default `idle_in_transaction_session_timeout` is `300000ms` (5 minutes). PostgreSQL's default for both is 0 (no limit). With the defaults, a connection that keeps a transaction open and does nothing for 5 minutes should be closed (no experiment waited 5 minutes). The compatibility page, the data types page and the FAQ do not give these defaults. The 2 pages below, fetched on 2026-12-04, give defaults, and they differ from the values observed on this instance. The Session Parameters page (https://docs.pingcap.com/tidbcloud/pg-session-parameters/ ) gives `60000ms` as the default of `statement_timeout`. The Limits and Constraints page (https://docs.pingcap.com/tidbcloud/pg-limits-constraints/ ) says "60 seconds by default" in the "Statement timeout" row of its table and "600 seconds (10 minutes) by default" in the "Idle transaction timeout" row. Settings per instance may override them, and which value is the real default has not been checked (No. 30 in FINDINGS.md)
- When the connection is closed, psql shows `SSL connection has been closed unexpectedly` (because the connection uses TLS)

LISTEN/NOTIFY was not checked for notifications to another session.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:55:08 JST (2026-12-03T13:55:08Z) / PostgreSQL 18 2026-12-03 22:55:46 JST (2026-12-03T13:55:46Z) / TiDB 2026-12-04 05:38:20 JST (2026-12-03T20:38:20Z) |
| What was run | [sql/r2_p1_session.sql](sql/r2_p1_session.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_p1_session_20261204-053840.txt`, `results/tidb/r2_p1_session_20261204-054214.txt`, `results/tidb/r2_p1_session_20261204-054546.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_p1_session_20261203-225552.txt](results/pg18/r2_p1_session_20261203-225552.txt) |

PostgreSQL 17 ([r2_p1_session_20261203-225513.txt](results/pg17/r2_p1_session_20261203-225513.txt)):

```text
-- 1セッションで確かめるもの: アドバイザリーロックの関数、LISTEN/NOTIFY、READ ONLY、タイムアウト（指示書 5.3、5.8）
-- 2セッションでの排他は harness/scenarios.py の p1-adv-session と p1-adv-xact、lock_timeout は p1-lock-timeout
-- 1. アドバイザリーロックの関数
SELECT pg_try_advisory_lock(42) AS try_lock;
 try_lock 
----------
 t
(1 row)

SELECT pg_advisory_unlock(42) AS unlock;
 unlock 
--------
 t
(1 row)

SELECT pg_advisory_unlock(42) AS unlock_again;
WARNING:  01000: you don't own a lock of type ExclusiveLock
LOCATION:  LockRelease, lock.c:2005
 unlock_again 
--------------
 f
(1 row)

SELECT pg_advisory_lock(42);
 pg_advisory_lock 
------------------
 
(1 row)

SELECT pg_advisory_unlock_all();
 pg_advisory_unlock_all 
------------------------
 
(1 row)

SELECT pg_try_advisory_lock(1, 2) AS try_lock_two_keys;
 try_lock_two_keys 
-------------------
 t
(1 row)

SELECT pg_advisory_unlock(1, 2) AS unlock_two_keys;
 unlock_two_keys 
-----------------
 t
(1 row)

SELECT pg_try_advisory_lock_shared(42) AS try_shared;
 try_shared 
------------
 t
(1 row)

SELECT pg_advisory_unlock_shared(42) AS unlock_shared;
 unlock_shared 
---------------
 t
(1 row)

BEGIN;
BEGIN
SELECT pg_advisory_xact_lock(43);
 pg_advisory_xact_lock 
-----------------------
 
(1 row)

SELECT pg_try_advisory_xact_lock(44) AS try_xact_lock;
 try_xact_lock 
---------------
 t
(1 row)

SELECT count(*) AS advisory_locks_held FROM pg_locks WHERE locktype = 'advisory' AND pid = pg_backend_pid();
 advisory_locks_held 
---------------------
                   2
(1 row)

COMMIT;
COMMIT
SELECT count(*) AS advisory_locks_after_commit FROM pg_locks WHERE locktype = 'advisory' AND pid = pg_backend_pid();
 advisory_locks_after_commit 
-----------------------------
                           0
(1 row)

-- 2. LISTEN と NOTIFY（同じセッションで受け取る。psql は受け取った通知を次の文の後に表示する）
LISTEN r2_chan;
LISTEN
NOTIFY r2_chan, 'hello';
NOTIFY
Asynchronous notification "r2_chan" with payload "hello" received from server process with PID 1494.
SELECT 1 AS after_notify;
 after_notify 
--------------
            1
(1 row)

SELECT pg_notify('r2_chan', 'hello2');
 pg_notify 
-----------
 
(1 row)

Asynchronous notification "r2_chan" with payload "hello2" received from server process with PID 1494.
SELECT 1 AS after_pg_notify;
 after_pg_notify 
-----------------
               1
(1 row)

UNLISTEN r2_chan;
UNLISTEN
NOTIFY r2_chan, 'not received';
NOTIFY
SELECT 1 AS after_unlisten;
 after_unlisten 
----------------
              1
(1 row)

-- 3. READ ONLY
DROP TABLE IF EXISTS r2_ro;
NOTICE:  00000: table "r2_ro" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_ro (id INT PRIMARY KEY);
CREATE TABLE
BEGIN READ ONLY;
BEGIN
SELECT count(*) AS rows_in_read_only FROM r2_ro;
 rows_in_read_only 
-------------------
                 0
(1 row)

INSERT INTO r2_ro VALUES (1);
ERROR:  25006: cannot execute INSERT in a read-only transaction
LOCATION:  PreventCommandIfReadOnly, utility.c:407
ROLLBACK;
ROLLBACK
BEGIN READ ONLY;
BEGIN
CREATE TABLE r2_ro2 (id INT);
ERROR:  25006: cannot execute CREATE TABLE in a read-only transaction
LOCATION:  PreventCommandIfReadOnly, utility.c:407
ROLLBACK;
ROLLBACK
BEGIN;
BEGIN
SET TRANSACTION READ ONLY;
SET
UPDATE r2_ro SET id = 2;
ERROR:  25006: cannot execute UPDATE in a read-only transaction
LOCATION:  PreventCommandIfReadOnly, utility.c:407
ROLLBACK;
ROLLBACK
SET default_transaction_read_only = on;
SET
INSERT INTO r2_ro VALUES (3);
ERROR:  25006: cannot execute INSERT in a read-only transaction
LOCATION:  PreventCommandIfReadOnly, utility.c:407
SHOW transaction_read_only;
 transaction_read_only 
-----------------------
 on
(1 row)

RESET default_transaction_read_only;
RESET
INSERT INTO r2_ro VALUES (4);
INSERT 0 1
SELECT id FROM r2_ro ORDER BY id;
 id 
----
  4
(1 row)

DROP TABLE r2_ro;
DROP TABLE
DROP TABLE IF EXISTS r2_ro2;
NOTICE:  00000: table "r2_ro2" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
-- 4. タイムアウトの設定
SHOW statement_timeout;
 statement_timeout 
-------------------
 0
(1 row)

SHOW lock_timeout;
 lock_timeout 
--------------
 0
(1 row)

SHOW idle_in_transaction_session_timeout;
 idle_in_transaction_session_timeout 
-------------------------------------
 0
(1 row)

SET statement_timeout = '1s';
SET
SELECT pg_sleep(3);
ERROR:  57014: canceling statement due to statement timeout
LOCATION:  ProcessInterrupts, postgres.c:3410
RESET statement_timeout;
RESET
SELECT pg_sleep(0.1);
 pg_sleep 
----------
 
(1 row)

-- 5. idle_in_transaction_session_timeout（PostgreSQL はセッションを切る。psql はそこで終わるので最後に置く）
SET idle_in_transaction_session_timeout = '1s';
SET
BEGIN;
BEGIN
SELECT 1 AS in_transaction;
 in_transaction 
----------------
              1
(1 row)

\! sleep 3
SELECT 2 AS after_idle;
FATAL:  25P03: terminating connection due to idle-in-transaction timeout
LOCATION:  ProcessInterrupts, postgres.c:3451
server closed the connection unexpectedly
	This probably means the server terminated abnormally
	before or while processing the request.
connection to server was lost

# psql exit code: 2
```

TiDB ([r2_p1_session_20261204-053840.txt](results/tidb/r2_p1_session_20261204-053840.txt)):

```text
-- 1セッションで確かめるもの: アドバイザリーロックの関数、LISTEN/NOTIFY、READ ONLY、タイムアウト（指示書 5.3、5.8）
-- 2セッションでの排他は harness/scenarios.py の p1-adv-session と p1-adv-xact、lock_timeout は p1-lock-timeout
-- 1. アドバイザリーロックの関数
SELECT pg_try_advisory_lock(42) AS try_lock;
 try_lock 
----------
 t
(1 row)

SELECT pg_advisory_unlock(42) AS unlock;
 unlock 
--------
 t
(1 row)

SELECT pg_advisory_unlock(42) AS unlock_again;
 unlock_again 
--------------
 f
(1 row)

SELECT pg_advisory_lock(42);
 pg_advisory_lock 
------------------
 
(1 row)

SELECT pg_advisory_unlock_all();
 pg_advisory_unlock_all 
------------------------
 
(1 row)

SELECT pg_try_advisory_lock(1, 2) AS try_lock_two_keys;
 try_lock_two_keys 
-------------------
 t
(1 row)

SELECT pg_advisory_unlock(1, 2) AS unlock_two_keys;
 unlock_two_keys 
-----------------
 t
(1 row)

SELECT pg_try_advisory_lock_shared(42) AS try_shared;
 try_shared 
------------
 t
(1 row)

SELECT pg_advisory_unlock_shared(42) AS unlock_shared;
 unlock_shared 
---------------
 t
(1 row)

BEGIN;
BEGIN
SELECT pg_advisory_xact_lock(43);
 pg_advisory_xact_lock 
-----------------------
 
(1 row)

SELECT pg_try_advisory_xact_lock(44) AS try_xact_lock;
 try_xact_lock 
---------------
 t
(1 row)

SELECT count(*) AS advisory_locks_held FROM pg_locks WHERE locktype = 'advisory' AND pid = pg_backend_pid();
 advisory_locks_held 
---------------------
                   2
(1 row)

COMMIT;
COMMIT
SELECT count(*) AS advisory_locks_after_commit FROM pg_locks WHERE locktype = 'advisory' AND pid = pg_backend_pid();
 advisory_locks_after_commit 
-----------------------------
                           0
(1 row)

-- 2. LISTEN と NOTIFY（同じセッションで受け取る。psql は受け取った通知を次の文の後に表示する）
LISTEN r2_chan;
LISTEN
NOTIFY r2_chan, 'hello';
NOTIFY
Asynchronous notification "r2_chan" with payload "hello" received from server process with PID 1114576976.
SELECT 1 AS after_notify;
 after_notify 
--------------
            1
(1 row)

SELECT pg_notify('r2_chan', 'hello2');
 pg_notify 
-----------
 
(1 row)

Asynchronous notification "r2_chan" with payload "hello2" received from server process with PID 1114576976.
SELECT 1 AS after_pg_notify;
 after_pg_notify 
-----------------
               1
(1 row)

UNLISTEN r2_chan;
UNLISTEN
NOTIFY r2_chan, 'not received';
NOTIFY
SELECT 1 AS after_unlisten;
 after_unlisten 
----------------
              1
(1 row)

-- 3. READ ONLY
DROP TABLE IF EXISTS r2_ro;
NOTICE:  00000: table "r2_ro" does not exist, skipping
DROP TABLE
CREATE TABLE r2_ro (id INT PRIMARY KEY);
CREATE TABLE
BEGIN READ ONLY;
BEGIN
SELECT count(*) AS rows_in_read_only FROM r2_ro;
 rows_in_read_only 
-------------------
                 0
(1 row)

INSERT INTO r2_ro VALUES (1);
ERROR:  25006: cannot execute INSERT in a read-only transaction
ROLLBACK;
ROLLBACK
BEGIN READ ONLY;
BEGIN
CREATE TABLE r2_ro2 (id INT);
ERROR:  25006: cannot execute CREATE TABLE in a read-only transaction
ROLLBACK;
ROLLBACK
BEGIN;
BEGIN
SET TRANSACTION READ ONLY;
SET
UPDATE r2_ro SET id = 2;
ERROR:  25006: cannot execute UPDATE in a read-only transaction
ROLLBACK;
ROLLBACK
SET default_transaction_read_only = on;
SET
INSERT INTO r2_ro VALUES (3);
ERROR:  25006: cannot execute INSERT in a read-only transaction
SHOW transaction_read_only;
 transaction_read_only 
-----------------------
 on
(1 row)

RESET default_transaction_read_only;
RESET
INSERT INTO r2_ro VALUES (4);
INSERT 0 1
SELECT id FROM r2_ro ORDER BY id;
 id 
----
  4
(1 row)

DROP TABLE r2_ro;
DROP TABLE
DROP TABLE IF EXISTS r2_ro2;
NOTICE:  00000: table "r2_ro2" does not exist, skipping
DROP TABLE
-- 4. タイムアウトの設定
SHOW statement_timeout;
 statement_timeout 
-------------------
 43200000ms
(1 row)

SHOW lock_timeout;
 lock_timeout 
--------------
 0
(1 row)

SHOW idle_in_transaction_session_timeout;
 idle_in_transaction_session_timeout 
-------------------------------------
 300000ms
(1 row)

SET statement_timeout = '1s';
SET
SELECT pg_sleep(3);
ERROR:  57014: canceling statement due to statement timeout
RESET statement_timeout;
RESET
SELECT pg_sleep(0.1);
 pg_sleep 
----------
 
(1 row)

-- 5. idle_in_transaction_session_timeout（PostgreSQL はセッションを切る。psql はそこで終わるので最後に置く）
SET idle_in_transaction_session_timeout = '1s';
SET
BEGIN;
BEGIN
SELECT 1 AS in_transaction;
 in_transaction 
----------------
              1
(1 row)

\! sleep 3
SELECT 2 AS after_idle;
FATAL:  25P03: terminating connection due to idle-in-transaction timeout
SSL connection has been closed unexpectedly
connection to server was lost

# psql exit code: 2
```

### Metadata (`sql/r2_p1_meta.sql`)

`information_schema.columns`, the rows of primary key, foreign key and UNIQUE constraints, `key_column_usage`, `referential_constraints`, `pg_attribute`, `pg_indexes` and `pg_get_serial_sequence` are the same apart from the CHAR and REAL columns. What differed:

- CHAR(3) and REAL columns appear as `character varying` and `double precision` in both `information_schema.columns` and `format_type` (as the type rewriting implies)
- `information_schema.table_constraints` has no NOT NULL rows (PostgreSQL has 4, the same as round 1's Case 3)
- `start_value` and `increment` in `information_schema.sequences` come back as a numeric type (PostgreSQL: a string type)

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:57:14 JST (2026-12-03T13:57:14Z) / PostgreSQL 18 2026-12-03 22:57:17 JST (2026-12-03T13:57:17Z) / TiDB 2026-12-04 05:38:41 JST (2026-12-03T20:38:41Z) |
| What was run | [sql/r2_p1_meta.sql](sql/r2_p1_meta.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines): `results/tidb/r2_p1_meta_20261204-053852.txt`, `results/tidb/r2_p1_meta_20261204-054225.txt`, `results/tidb/r2_p1_meta_20261204-054557.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_p1_meta_20261203-225718.txt](results/pg18/r2_p1_meta_20261203-225718.txt) |

PostgreSQL 17 ([r2_p1_meta_20261203-225716.txt](results/pg17/r2_p1_meta_20261203-225716.txt)):

```text
-- メタデータの細部（指示書 3.5）。JDBC の DatabaseMetaData は java/P1Jdbc.java、pg_dump は別に流す
\pset null '(null)'
Null display is "(null)".
DROP TABLE IF EXISTS r2_md_child;
NOTICE:  00000: table "r2_md_child" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r2_md;
NOTICE:  00000: table "r2_md" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TYPE IF EXISTS r2_md_kind;
NOTICE:  00000: type "r2_md_kind" does not exist, skipping
LOCATION:  does_not_exist_skipping, dropcmds.c:521
DROP TYPE
CREATE TYPE r2_md_kind AS ENUM ('a', 'b');
CREATE TYPE
CREATE TABLE r2_md (
  id SERIAL PRIMARY KEY,
  ident INT GENERATED ALWAYS AS IDENTITY,
  s SMALLINT DEFAULT 1,
  c CHAR(3),
  vc VARCHAR(20) NOT NULL DEFAULT 'x',
  n NUMERIC(10,2),
  r REAL,
  t TIMESTAMPTZ DEFAULT now(),
  k r2_md_kind,
  j JSONB,
  b BYTEA
);
CREATE TABLE
CREATE TABLE r2_md_child (id INT PRIMARY KEY, md_id INT REFERENCES r2_md (id) ON DELETE CASCADE);
CREATE TABLE
CREATE INDEX r2_md_vc ON r2_md (vc);
CREATE INDEX
-- 1. information_schema.columns
SELECT column_name, ordinal_position AS pos, data_type, udt_name, column_default, is_nullable, is_identity, identity_generation,
       character_maximum_length AS char_len, numeric_precision AS num_prec, numeric_scale AS num_scale, datetime_precision AS dt_prec
  FROM information_schema.columns WHERE table_schema = 'public' AND table_name = 'r2_md' ORDER BY ordinal_position;
 column_name | pos |        data_type         |  udt_name   |          column_default           | is_nullable | is_identity | identity_generation | char_len | num_prec | num_scale | dt_prec 
-------------+-----+--------------------------+-------------+-----------------------------------+-------------+-------------+---------------------+----------+----------+-----------+---------
 id          |   1 | integer                  | int4        | nextval('r2_md_id_seq'::regclass) | NO          | NO          | (null)              |   (null) |       32 |         0 |  (null)
 ident       |   2 | integer                  | int4        | (null)                            | NO          | YES         | ALWAYS              |   (null) |       32 |         0 |  (null)
 s           |   3 | smallint                 | int2        | 1                                 | YES         | NO          | (null)              |   (null) |       16 |         0 |  (null)
 c           |   4 | character                | bpchar      | (null)                            | YES         | NO          | (null)              |        3 |   (null) |    (null) |  (null)
 vc          |   5 | character varying        | varchar     | 'x'::character varying            | NO          | NO          | (null)              |       20 |   (null) |    (null) |  (null)
 n           |   6 | numeric                  | numeric     | (null)                            | YES         | NO          | (null)              |   (null) |       10 |         2 |  (null)
 r           |   7 | real                     | float4      | (null)                            | YES         | NO          | (null)              |   (null) |       24 |    (null) |  (null)
 t           |   8 | timestamp with time zone | timestamptz | now()                             | YES         | NO          | (null)              |   (null) |   (null) |    (null) |       6
 k           |   9 | USER-DEFINED             | r2_md_kind  | (null)                            | YES         | NO          | (null)              |   (null) |   (null) |    (null) |  (null)
 j           |  10 | jsonb                    | jsonb       | (null)                            | YES         | NO          | (null)              |   (null) |   (null) |    (null) |  (null)
 b           |  11 | bytea                    | bytea       | (null)                            | YES         | NO          | (null)              |   (null) |   (null) |    (null) |  (null)
(11 rows)

-- 2. 制約とキー（NOT NULL の CHECK は除く。PostgreSQL 17 は内部番号入りの名前で毎回変わり、18 は列名から付ける）
SELECT constraint_name, constraint_type FROM information_schema.table_constraints
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') AND constraint_name NOT LIKE '%not\_null'
 ORDER BY table_name, constraint_type, constraint_name;
    constraint_name     | constraint_type 
------------------------+-----------------
 r2_md_pkey             | PRIMARY KEY
 r2_md_child_md_id_fkey | FOREIGN KEY
 r2_md_child_pkey       | PRIMARY KEY
(3 rows)

SELECT count(*) AS not_null_checks FROM information_schema.table_constraints
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') AND constraint_name LIKE '%not\_null';
 not_null_checks 
-----------------
               4
(1 row)

SELECT constraint_name, table_name, column_name, ordinal_position FROM information_schema.key_column_usage
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') ORDER BY table_name, constraint_name, ordinal_position;
    constraint_name     | table_name  | column_name | ordinal_position 
------------------------+-------------+-------------+------------------
 r2_md_pkey             | r2_md       | id          |                1
 r2_md_child_md_id_fkey | r2_md_child | md_id       |                1
 r2_md_child_pkey       | r2_md_child | id          |                1
(3 rows)

SELECT constraint_name, unique_constraint_name, update_rule, delete_rule FROM information_schema.referential_constraints
 WHERE constraint_schema = 'public' AND constraint_name LIKE 'r2_md%' ORDER BY constraint_name;
    constraint_name     | unique_constraint_name | update_rule | delete_rule 
------------------------+------------------------+-------------+-------------
 r2_md_child_md_id_fkey | r2_md_pkey             | NO ACTION   | CASCADE
(1 row)

-- 3. pg_catalog
SELECT a.attname, format_type(a.atttypid, a.atttypmod) AS formatted, a.attnotnull, a.attidentity
  FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace
 WHERE n.nspname = 'public' AND c.relname = 'r2_md' AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum;
 attname |        formatted         | attnotnull | attidentity 
---------+--------------------------+------------+-------------
 id      | integer                  | t          | 
 ident   | integer                  | t          | a
 s       | smallint                 | f          | 
 c       | character(3)             | f          | 
 vc      | character varying(20)    | t          | 
 n       | numeric(10,2)            | f          | 
 r       | real                     | f          | 
 t       | timestamp with time zone | f          | 
 k       | r2_md_kind               | f          | 
 j       | jsonb                    | f          | 
 b       | bytea                    | f          | 
(11 rows)

SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = 'public' AND tablename = 'r2_md' ORDER BY indexname;
 indexname  |                            indexdef                             
------------+-----------------------------------------------------------------
 r2_md_pkey | CREATE UNIQUE INDEX r2_md_pkey ON public.r2_md USING btree (id)
 r2_md_vc   | CREATE INDEX r2_md_vc ON public.r2_md USING btree (vc)
(2 rows)

SELECT pg_get_serial_sequence('r2_md', 'id') AS serial_seq, pg_get_serial_sequence('r2_md', 'ident') AS identity_seq;
     serial_seq      |      identity_seq      
---------------------+------------------------
 public.r2_md_id_seq | public.r2_md_ident_seq
(1 row)

SELECT sequence_name, data_type, start_value, increment FROM information_schema.sequences
 WHERE sequence_schema = 'public' AND sequence_name LIKE 'r2_md%' ORDER BY sequence_name;
 sequence_name | data_type | start_value | increment 
---------------+-----------+-------------+-----------
 r2_md_id_seq  | integer   | 1           | 1
(1 row)

DROP TABLE r2_md_child;
DROP TABLE
DROP TABLE r2_md;
DROP TABLE
DROP TYPE r2_md_kind;
DROP TYPE

# psql exit code: 0
```

TiDB ([r2_p1_meta_20261204-053852.txt](results/tidb/r2_p1_meta_20261204-053852.txt)):

```text
-- メタデータの細部（指示書 3.5）。JDBC の DatabaseMetaData は java/P1Jdbc.java、pg_dump は別に流す
\pset null '(null)'
Null display is "(null)".
DROP TABLE IF EXISTS r2_md_child;
NOTICE:  00000: table "r2_md_child" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r2_md;
NOTICE:  00000: table "r2_md" does not exist, skipping
DROP TABLE
DROP TYPE IF EXISTS r2_md_kind;
DROP TYPE
CREATE TYPE r2_md_kind AS ENUM ('a', 'b');
CREATE TYPE
CREATE TABLE r2_md (
  id SERIAL PRIMARY KEY,
  ident INT GENERATED ALWAYS AS IDENTITY,
  s SMALLINT DEFAULT 1,
  c CHAR(3),
  vc VARCHAR(20) NOT NULL DEFAULT 'x',
  n NUMERIC(10,2),
  r REAL,
  t TIMESTAMPTZ DEFAULT now(),
  k r2_md_kind,
  j JSONB,
  b BYTEA
);
CREATE TABLE
CREATE TABLE r2_md_child (id INT PRIMARY KEY, md_id INT REFERENCES r2_md (id) ON DELETE CASCADE);
CREATE TABLE
CREATE INDEX r2_md_vc ON r2_md (vc);
CREATE INDEX
-- 1. information_schema.columns
SELECT column_name, ordinal_position AS pos, data_type, udt_name, column_default, is_nullable, is_identity, identity_generation,
       character_maximum_length AS char_len, numeric_precision AS num_prec, numeric_scale AS num_scale, datetime_precision AS dt_prec
  FROM information_schema.columns WHERE table_schema = 'public' AND table_name = 'r2_md' ORDER BY ordinal_position;
 column_name | pos |        data_type         |  udt_name   |          column_default           | is_nullable | is_identity | identity_generation | char_len | num_prec | num_scale | dt_prec 
-------------+-----+--------------------------+-------------+-----------------------------------+-------------+-------------+---------------------+----------+----------+-----------+---------
 id          |   1 | integer                  | int4        | nextval('r2_md_id_seq'::regclass) | NO          | NO          | (null)              |   (null) |       32 |         0 |  (null)
 ident       |   2 | integer                  | int4        | (null)                            | NO          | YES         | ALWAYS              |   (null) |       32 |         0 |  (null)
 s           |   3 | smallint                 | int2        | 1                                 | YES         | NO          | (null)              |   (null) |       16 |         0 |  (null)
 c           |   4 | character varying        | varchar     | (null)                            | YES         | NO          | (null)              |        3 |   (null) |    (null) |  (null)
 vc          |   5 | character varying        | varchar     | 'x'::character varying            | NO          | NO          | (null)              |       20 |   (null) |    (null) |  (null)
 n           |   6 | numeric                  | numeric     | (null)                            | YES         | NO          | (null)              |   (null) |       10 |         2 |  (null)
 r           |   7 | double precision         | float8      | (null)                            | YES         | NO          | (null)              |   (null) |       53 |    (null) |  (null)
 t           |   8 | timestamp with time zone | timestamptz | now()                             | YES         | NO          | (null)              |   (null) |   (null) |    (null) |       6
 k           |   9 | USER-DEFINED             | r2_md_kind  | (null)                            | YES         | NO          | (null)              |   (null) |   (null) |    (null) |  (null)
 j           |  10 | jsonb                    | jsonb       | (null)                            | YES         | NO          | (null)              |   (null) |   (null) |    (null) |  (null)
 b           |  11 | bytea                    | bytea       | (null)                            | YES         | NO          | (null)              |   (null) |   (null) |    (null) |  (null)
(11 rows)

-- 2. 制約とキー（NOT NULL の CHECK は除く。PostgreSQL 17 は内部番号入りの名前で毎回変わり、18 は列名から付ける）
SELECT constraint_name, constraint_type FROM information_schema.table_constraints
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') AND constraint_name NOT LIKE '%not\_null'
 ORDER BY table_name, constraint_type, constraint_name;
    constraint_name     | constraint_type 
------------------------+-----------------
 r2_md_pkey             | PRIMARY KEY
 r2_md_child_md_id_fkey | FOREIGN KEY
 r2_md_child_pkey       | PRIMARY KEY
(3 rows)

SELECT count(*) AS not_null_checks FROM information_schema.table_constraints
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') AND constraint_name LIKE '%not\_null';
 not_null_checks 
-----------------
               0
(1 row)

SELECT constraint_name, table_name, column_name, ordinal_position FROM information_schema.key_column_usage
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') ORDER BY table_name, constraint_name, ordinal_position;
    constraint_name     | table_name  | column_name | ordinal_position 
------------------------+-------------+-------------+------------------
 r2_md_pkey             | r2_md       | id          |                1
 r2_md_child_md_id_fkey | r2_md_child | md_id       |                1
 r2_md_child_pkey       | r2_md_child | id          |                1
(3 rows)

SELECT constraint_name, unique_constraint_name, update_rule, delete_rule FROM information_schema.referential_constraints
 WHERE constraint_schema = 'public' AND constraint_name LIKE 'r2_md%' ORDER BY constraint_name;
    constraint_name     | unique_constraint_name | update_rule | delete_rule 
------------------------+------------------------+-------------+-------------
 r2_md_child_md_id_fkey | r2_md_pkey             | NO ACTION   | CASCADE
(1 row)

-- 3. pg_catalog
SELECT a.attname, format_type(a.atttypid, a.atttypmod) AS formatted, a.attnotnull, a.attidentity
  FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace
 WHERE n.nspname = 'public' AND c.relname = 'r2_md' AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum;
 attname |        formatted         | attnotnull | attidentity 
---------+--------------------------+------------+-------------
 id      | integer                  | t          | 
 ident   | integer                  | t          | a
 s       | smallint                 | f          | 
 c       | character varying(3)     | f          | 
 vc      | character varying(20)    | t          | 
 n       | numeric(10,2)            | f          | 
 r       | double precision         | f          | 
 t       | timestamp with time zone | f          | 
 k       | r2_md_kind               | f          | 
 j       | jsonb                    | f          | 
 b       | bytea                    | f          | 
(11 rows)

SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = 'public' AND tablename = 'r2_md' ORDER BY indexname;
 indexname  |                            indexdef                             
------------+-----------------------------------------------------------------
 r2_md_pkey | CREATE UNIQUE INDEX r2_md_pkey ON public.r2_md USING btree (id)
 r2_md_vc   | CREATE INDEX r2_md_vc ON public.r2_md USING btree (vc)
(2 rows)

SELECT pg_get_serial_sequence('r2_md', 'id') AS serial_seq, pg_get_serial_sequence('r2_md', 'ident') AS identity_seq;
     serial_seq      |      identity_seq      
---------------------+------------------------
 public.r2_md_id_seq | public.r2_md_ident_seq
(1 row)

SELECT sequence_name, data_type, start_value, increment FROM information_schema.sequences
 WHERE sequence_schema = 'public' AND sequence_name LIKE 'r2_md%' ORDER BY sequence_name;
 sequence_name | data_type | start_value | increment 
---------------+-----------+-------------+-----------
 r2_md_id_seq  | integer   |           1 |         1
(1 row)

DROP TABLE r2_md_child;
DROP TABLE
DROP TABLE r2_md;
DROP TABLE
DROP TYPE r2_md_kind;
DROP TYPE

# psql exit code: 0
```

### ENUM, types, timeouts, prepared statements, date-times and metadata seen from JDBC (`java/P1Jdbc.java`)

What pgJDBC sees. Each part prints what the driver returned or the error it raised. The same as PostgreSQL: `getObject`/`getString` of ENUM values, `setQueryTimeout(2)` giving `57014` with the connection still usable, the results of using a PreparedStatement 7 times, adding a column with ALTER TABLE and using it 2 more times, the rows of `getTables`, and the rows of `getColumns` other than CHAR and REAL. What differed:

- `getColumnTypeName` of an ENUM column is `text` (PostgreSQL: the type name `r2_j_prio`). Passing an ENUM argument with `setString` gives `42883` on both, but TiDB's message has `public.` before the type name and no `Position`
- The result of `v::smallint` is INTEGER (int4). `40000::smallint` gives no error, and the driver raises `22003` in `getShort()`
- A CHAR(3) column is VARCHAR and a REAL column is DOUBLE (`getObject` returns a Double, not a Float)
- In an Asia/Tokyo session, `t::text` is `2026-12-03 12:00:00` (PostgreSQL: `2026-12-03 21:00:00+09`). `getString` on the column itself and `getObject(OffsetDateTime)` are the same
- `getDatabaseMajorVersion.Minor` is `17.0`
- DatabaseMetaData's `getPrimaryKeys` gives `42883 function information_schema._pg_expandarray(pg_catalog.int2[]) does not exist`. This part stopped here, so the later calls were checked one at a time in `MetaJdbc` below

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:58:56 JST (2026-12-03T13:58:56Z) / PostgreSQL 18 2026-12-03 22:59:02 JST (2026-12-03T13:59:02Z) / TiDB 2026-12-04 05:38:52 JST (2026-12-03T20:38:52Z) |
| What was run | [java/P1Jdbc.java](java/P1Jdbc.java) |
| Reproduced on TiDB | 3 runs give the same output: `results/tidb/p1jdbc_20261204-053912.txt`, `results/tidb/p1jdbc_20261204-054246.txt`, `results/tidb/p1jdbc_20261204-054618.txt` |
| PostgreSQL 18 | The only difference from PostgreSQL 17 is that `getDatabaseMajorVersion.Minor` is `18.7` (checked with a diff; not checked by script at generation). Log: [p1jdbc_20261203-225908.txt](results/pg18/p1jdbc_20261203-225908.txt) |

PostgreSQL 17 ([p1jdbc_20261203-225902.txt](results/pg17/p1jdbc_20261203-225902.txt)):

```text
== 1. ENUM through JDBC
  p: getColumnType VARCHAR, getColumnTypeName r2_j_prio, getColumnClassName java.lang.String, getObject java.lang.String high
  p_text: getColumnType VARCHAR, getColumnTypeName text, getColumnClassName java.lang.String, getObject java.lang.String high
  getString: high
  WHERE p = ? with setString("high"): error 42883 ERROR: operator does not exist: r2_j_prio = character varying /   Hint: No operator matches the given name and argument types. You might need to add explicit type casts. /   Position: 35
  WHERE p = ?::r2_j_prio with setString("high"): 1
== 2. ResultSetMetaData of expressions
  v: getColumnType SMALLINT, getColumnTypeName int2, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32767
  cast_v: getColumnType SMALLINT, getColumnTypeName int2, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32767
  plus_1: getColumnType INTEGER, getColumnTypeName int4, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32768
  c: getColumnType CHAR, getColumnTypeName bpchar, getColumnClassName java.lang.String, getObject java.lang.String a  
  r: getColumnType REAL, getColumnTypeName float4, getColumnClassName java.lang.Float, getObject java.lang.Float 0.1
  n: getColumnType NUMERIC, getColumnTypeName numeric, getColumnClassName java.math.BigDecimal, getObject java.math.BigDecimal 1.25
  sum_v: getColumnType BIGINT, getColumnTypeName int8, getColumnClassName java.lang.Long, getObject java.lang.Long 32767
  avg_v: getColumnType NUMERIC, getColumnTypeName numeric, getColumnClassName java.math.BigDecimal, getObject java.math.BigDecimal 32767.000000000000
  count_all: getColumnType BIGINT, getColumnTypeName int8, getColumnClassName java.lang.Long, getObject java.lang.Long 1
  max_v: getColumnType SMALLINT, getColumnTypeName int2, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32767
== 3. getShort() outside the SMALLINT range
  SELECT v FROM r2_j -> type int2, getString 32767, getShort 32767
  SELECT v + 1 AS v_plus_1 FROM r2_j -> type int4, getString 32768, getShort error 22003 Bad value for type short : 32768
  SELECT 40000::smallint AS cast_40000 -> error 22003 ERROR: smallint out of range
== 4. setQueryTimeout(2) on SELECT pg_sleep(30)
  error 57014 ERROR: canceling statement due to user request
  elapsed, rounded to whole seconds: 2
  the connection still works: SELECT 1 -> 1
== 5. PreparedStatement 7 times, ALTER TABLE, then 2 more times
  execution 1: 2 columns, id=1 a=one
  execution 2: 2 columns, id=1 a=one
  execution 3: 2 columns, id=1 a=one
  execution 4: 2 columns, id=1 a=one
  execution 5: 2 columns, id=1 a=one
  execution 6: 2 columns, id=1 a=one
  execution 7: 2 columns, id=1 a=one
  ALTER TABLE r2_jps ADD COLUMN b TEXT DEFAULT 'bee'
  execution 8: 3 columns, id=1 a=one b=bee
  execution 9: 3 columns, id=1 a=one b=bee
== 6. timestamptz with SET TIME ZONE 'Asia/Tokyo' (the JVM runs in UTC)
  getString: 2026-12-03 21:00:00+09
  t::text: 2026-12-03 21:00:00+09
  getObject(OffsetDateTime): 2026-12-03T12:00Z
  getTimestamp().toInstant(): 2026-12-03T12:00:00Z
  setObject(OffsetDateTime 2026-12-03T21:00+09:00) read back as text: 2026-12-03 21:00:00+09
== 7. DatabaseMetaData
  getDatabaseProductName: PostgreSQL
  getDatabaseMajorVersion.Minor: 17.12
  getTables: r2_j TABLE
  getTables: r2_j_child TABLE
  getTables: r2_jps TABLE
  getColumns: id DATA_TYPE INTEGER TYPE_NAME serial COLUMN_SIZE 10 DECIMAL_DIGITS 0 NULLABLE 0 COLUMN_DEF nextval('r2_j_id_seq'::regclass) IS_AUTOINCREMENT YES
  getColumns: v DATA_TYPE SMALLINT TYPE_NAME int2 COLUMN_SIZE 5 DECIMAL_DIGITS 0 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: p DATA_TYPE VARCHAR TYPE_NAME r2_j_prio COLUMN_SIZE 2147483647 DECIMAL_DIGITS 0 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: c DATA_TYPE CHAR TYPE_NAME bpchar COLUMN_SIZE 3 DECIMAL_DIGITS 0 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: r DATA_TYPE REAL TYPE_NAME float4 COLUMN_SIZE 8 DECIMAL_DIGITS 8 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: n DATA_TYPE NUMERIC TYPE_NAME numeric COLUMN_SIZE 10 DECIMAL_DIGITS 2 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: t DATA_TYPE TIMESTAMP TYPE_NAME timestamptz COLUMN_SIZE 35 DECIMAL_DIGITS 6 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: vc DATA_TYPE VARCHAR TYPE_NAME varchar COLUMN_SIZE 20 DECIMAL_DIGITS 0 NULLABLE 0 COLUMN_DEF 'x'::character varying IS_AUTOINCREMENT NO
  getPrimaryKeys: id KEY_SEQ 1 PK_NAME r2_j_pkey
  getImportedKeys: j_id -> r2_j.id FK_NAME r2_j_child_j_id_fkey PK_NAME r2_j_pkey UPDATE_RULE 3 DELETE_RULE 0 DEFERRABILITY 7
  getIndexInfo: r2_j_pkey NON_UNIQUE false COLUMN_NAME id ORDINAL_POSITION 1 TYPE 3
  getIndexInfo: r2_j_vc NON_UNIQUE true COLUMN_NAME vc ORDINAL_POSITION 1 TYPE 3
  getTypeInfo: some rows; of the 16 checked names, found {bool=BIT, bpchar=CHAR, bytea=BINARY, date=DATE, float4=REAL, float8=DOUBLE, int2=SMALLINT, int4=INTEGER, int8=BIGINT, jsonb=OTHER, numeric=NUMERIC, r2_j_prio=VARCHAR, text=VARCHAR, timestamptz=TIMESTAMP, uuid=OTHER, varchar=VARCHAR}

# exit code: 0
```

TiDB ([p1jdbc_20261204-053912.txt](results/tidb/p1jdbc_20261204-053912.txt)):

```text
== 1. ENUM through JDBC
  p: getColumnType VARCHAR, getColumnTypeName text, getColumnClassName java.lang.String, getObject java.lang.String high
  p_text: getColumnType VARCHAR, getColumnTypeName text, getColumnClassName java.lang.String, getObject java.lang.String high
  getString: high
  WHERE p = ? with setString("high"): error 42883 ERROR: operator does not exist: public.r2_j_prio = character varying /   Hint: No operator matches the given name and argument types. You might need to add explicit type casts.
  WHERE p = ?::r2_j_prio with setString("high"): 1
== 2. ResultSetMetaData of expressions
  v: getColumnType SMALLINT, getColumnTypeName int2, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32767
  cast_v: getColumnType INTEGER, getColumnTypeName int4, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32767
  plus_1: getColumnType INTEGER, getColumnTypeName int4, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32768
  c: getColumnType VARCHAR, getColumnTypeName varchar, getColumnClassName java.lang.String, getObject java.lang.String a
  r: getColumnType DOUBLE, getColumnTypeName float8, getColumnClassName java.lang.Double, getObject java.lang.Double 0.1
  n: getColumnType NUMERIC, getColumnTypeName numeric, getColumnClassName java.math.BigDecimal, getObject java.math.BigDecimal 1.25
  sum_v: getColumnType BIGINT, getColumnTypeName int8, getColumnClassName java.lang.Long, getObject java.lang.Long 32767
  avg_v: getColumnType NUMERIC, getColumnTypeName numeric, getColumnClassName java.math.BigDecimal, getObject java.math.BigDecimal 32767.000000000000
  count_all: getColumnType BIGINT, getColumnTypeName int8, getColumnClassName java.lang.Long, getObject java.lang.Long 1
  max_v: getColumnType SMALLINT, getColumnTypeName int2, getColumnClassName java.lang.Integer, getObject java.lang.Integer 32767
== 3. getShort() outside the SMALLINT range
  SELECT v FROM r2_j -> type int2, getString 32767, getShort 32767
  SELECT v + 1 AS v_plus_1 FROM r2_j -> type int4, getString 32768, getShort error 22003 Bad value for type short : 32768
  SELECT 40000::smallint AS cast_40000 -> type int4, getString 40000, getShort error 22003 Bad value for type short : 40000
== 4. setQueryTimeout(2) on SELECT pg_sleep(30)
  error 57014 ERROR: canceling statement due to user request
  elapsed, rounded to whole seconds: 2
  the connection still works: SELECT 1 -> 1
== 5. PreparedStatement 7 times, ALTER TABLE, then 2 more times
  execution 1: 2 columns, id=1 a=one
  execution 2: 2 columns, id=1 a=one
  execution 3: 2 columns, id=1 a=one
  execution 4: 2 columns, id=1 a=one
  execution 5: 2 columns, id=1 a=one
  execution 6: 2 columns, id=1 a=one
  execution 7: 2 columns, id=1 a=one
  ALTER TABLE r2_jps ADD COLUMN b TEXT DEFAULT 'bee'
  execution 8: 3 columns, id=1 a=one b=bee
  execution 9: 3 columns, id=1 a=one b=bee
== 6. timestamptz with SET TIME ZONE 'Asia/Tokyo' (the JVM runs in UTC)
  getString: 2026-12-03 21:00:00+09
  t::text: 2026-12-03 12:00:00
  getObject(OffsetDateTime): 2026-12-03T12:00Z
  getTimestamp().toInstant(): 2026-12-03T12:00:00Z
  setObject(OffsetDateTime 2026-12-03T21:00+09:00) read back as text: 2026-12-03 12:00:00
== 7. DatabaseMetaData
  getDatabaseProductName: PostgreSQL
  getDatabaseMajorVersion.Minor: 17.0
  getTables: r2_j TABLE
  getTables: r2_j_child TABLE
  getTables: r2_jps TABLE
  getColumns: id DATA_TYPE INTEGER TYPE_NAME serial COLUMN_SIZE 10 DECIMAL_DIGITS 0 NULLABLE 0 COLUMN_DEF nextval('r2_j_id_seq'::regclass) IS_AUTOINCREMENT YES
  getColumns: v DATA_TYPE SMALLINT TYPE_NAME int2 COLUMN_SIZE 5 DECIMAL_DIGITS 0 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: p DATA_TYPE VARCHAR TYPE_NAME r2_j_prio COLUMN_SIZE 2147483647 DECIMAL_DIGITS 0 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: c DATA_TYPE VARCHAR TYPE_NAME varchar COLUMN_SIZE 3 DECIMAL_DIGITS 0 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: r DATA_TYPE DOUBLE TYPE_NAME float8 COLUMN_SIZE 17 DECIMAL_DIGITS 17 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: n DATA_TYPE NUMERIC TYPE_NAME numeric COLUMN_SIZE 10 DECIMAL_DIGITS 2 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: t DATA_TYPE TIMESTAMP TYPE_NAME timestamptz COLUMN_SIZE 35 DECIMAL_DIGITS 6 NULLABLE 1 COLUMN_DEF null IS_AUTOINCREMENT NO
  getColumns: vc DATA_TYPE VARCHAR TYPE_NAME varchar COLUMN_SIZE 20 DECIMAL_DIGITS 0 NULLABLE 0 COLUMN_DEF 'x'::character varying IS_AUTOINCREMENT NO
  error 42883 ERROR: function information_schema._pg_expandarray(pg_catalog.int2[]) does not exist /   Hint: No function matches the given name and argument types. You might need to add explicit type casts.

# exit code: 0
```

### JDBC DatabaseMetaData one call at a time (`java/MetaJdbc.java`)

Item 7 of `P1Jdbc` stopped at the `getPrimaryKeys` error, so the JDBC DatabaseMetaData calls were run one at a time. On TiDB, `getPrimaryKeys`, `getIndexInfo` and `getBestRowIdentifier` give `42883` (there is no `information_schema._pg_expandarray`). The row count of `getSchemas`, `getTables`, `getColumns`, `getImportedKeys`, `getExportedKeys`, `getCrossReference`, `getVersionColumns`, `getTablePrivileges`, `getColumnPrivileges`, `getProcedures` and `getTypeInfo` are the same as on PostgreSQL. Looking up `pg_catalog.lower` with `getFunctions` gives 3 rows on PostgreSQL and 1 row on TiDB. Which tools use these 3 calls has not been checked. The Spring app's `ddl-auto=validate` passed on TiDB too (the `ddl-auto=validate` section of [ROUND2-RESULTS-4.md](ROUND2-RESULTS-4.md)).

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-04 05:53:58 JST (2026-12-03T20:53:58Z) / PostgreSQL 18 2026-12-04 05:54:02 JST (2026-12-03T20:54:02Z) / TiDB 2026-12-04 05:54:06 JST (2026-12-03T20:54:06Z) |
| What was run | [java/MetaJdbc.java](java/MetaJdbc.java) |
| Reproduced on TiDB | 3 runs give the same output: `results/tidb/r2_meta_jdbc_20261204-055422.txt`, `results/tidb/r2_meta_jdbc_20261204-055439.txt`, `results/tidb/r2_meta_jdbc_20261204-055454.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script). Log: [r2_meta_jdbc_20261204-055406.txt](results/pg18/r2_meta_jdbc_20261204-055406.txt) |

PostgreSQL 17 ([r2_meta_jdbc_20261204-055402.txt](results/pg17/r2_meta_jdbc_20261204-055402.txt)):

```text
== schemas and tables
  getSchemas: 3 rows, 2 columns
  getTables: TABLE_NAME=r2_m TABLE_TYPE=TABLE
  getTables: TABLE_NAME=r2_m_child TABLE_TYPE=TABLE
  getTables: 2 rows for our tables, 10 columns
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=id TYPE_NAME=int4 NULLABLE=0
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=code TYPE_NAME=text NULLABLE=0
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=ver TYPE_NAME=int4 NULLABLE=1
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=note TYPE_NAME=text NULLABLE=1
  getColumns: 4 rows for our tables, 24 columns
== keys and indexes
  getPrimaryKeys(r2_m): TABLE_NAME=r2_m COLUMN_NAME=id KEY_SEQ=1 PK_NAME=r2_m_pkey
  getPrimaryKeys(r2_m): 1 rows for our tables, 6 columns
  getPrimaryKeys(r2_m_child): TABLE_NAME=r2_m_child COLUMN_NAME=id KEY_SEQ=1 PK_NAME=r2_m_child_pkey
  getPrimaryKeys(r2_m_child): TABLE_NAME=r2_m_child COLUMN_NAME=seq KEY_SEQ=2 PK_NAME=r2_m_child_pkey
  getPrimaryKeys(r2_m_child): 2 rows for our tables, 6 columns
  getImportedKeys(r2_m_child): FKTABLE_NAME=r2_m_child FKCOLUMN_NAME=m_id PKTABLE_NAME=r2_m PKCOLUMN_NAME=id FK_NAME=r2_m_child_m_id_fkey PK_NAME=r2_m_pkey UPDATE_RULE=3 DELETE_RULE=0 DEFERRABILITY=7
  getImportedKeys(r2_m_child): 1 rows for our tables, 14 columns
  getExportedKeys(r2_m): FKTABLE_NAME=r2_m_child FKCOLUMN_NAME=m_id PKTABLE_NAME=r2_m PKCOLUMN_NAME=id FK_NAME=r2_m_child_m_id_fkey PK_NAME=r2_m_pkey UPDATE_RULE=3 DELETE_RULE=0 DEFERRABILITY=7
  getExportedKeys(r2_m): 1 rows for our tables, 14 columns
  getCrossReference(r2_m, r2_m_child): FKTABLE_NAME=r2_m_child FKCOLUMN_NAME=m_id PKTABLE_NAME=r2_m PKCOLUMN_NAME=id FK_NAME=r2_m_child_m_id_fkey PK_NAME=r2_m_pkey UPDATE_RULE=3 DELETE_RULE=0 DEFERRABILITY=7
  getCrossReference(r2_m, r2_m_child): 1 rows for our tables, 14 columns
  getIndexInfo(r2_m, unique=false): TABLE_NAME=r2_m INDEX_NAME=r2_m_code NON_UNIQUE=f COLUMN_NAME=code ORDINAL_POSITION=1 TYPE=3
  getIndexInfo(r2_m, unique=false): TABLE_NAME=r2_m INDEX_NAME=r2_m_pkey NON_UNIQUE=f COLUMN_NAME=id ORDINAL_POSITION=1 TYPE=3
  getIndexInfo(r2_m, unique=false): TABLE_NAME=r2_m INDEX_NAME=r2_m_note NON_UNIQUE=t COLUMN_NAME=note ORDINAL_POSITION=1 TYPE=3
  getIndexInfo(r2_m, unique=false): 3 rows for our tables, 14 columns
  getIndexInfo(r2_m, unique=true): TABLE_NAME=r2_m INDEX_NAME=r2_m_code NON_UNIQUE=f COLUMN_NAME=code ORDINAL_POSITION=1 TYPE=3
  getIndexInfo(r2_m, unique=true): TABLE_NAME=r2_m INDEX_NAME=r2_m_pkey NON_UNIQUE=f COLUMN_NAME=id ORDINAL_POSITION=1 TYPE=3
  getIndexInfo(r2_m, unique=true): 2 rows for our tables, 14 columns
  getBestRowIdentifier(r2_m): COLUMN_NAME=id TYPE_NAME=int4
  getBestRowIdentifier(r2_m): 1 rows, 8 columns
  getVersionColumns(r2_m): COLUMN_NAME=ctid
  getVersionColumns(r2_m): 1 rows, 8 columns
== privileges, functions, types
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=DELETE
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=INSERT
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=REFERENCES
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=SELECT
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=TRIGGER
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=TRUNCATE
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=UPDATE
  getTablePrivileges(r2_m): 7 rows for our tables, 7 columns
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=DELETE
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=INSERT
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=REFERENCES
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=SELECT
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=TRIGGER
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=TRUNCATE
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=UPDATE
  getColumnPrivileges(r2_m.code): 7 rows for our tables, 8 columns
  getFunctions(lower): FUNCTION_NAME=lower
  getFunctions(lower): FUNCTION_NAME=lower
  getFunctions(lower): FUNCTION_NAME=lower
  getFunctions(lower): 3 rows, 6 columns
  getProcedures(lower): 0 rows, 9 columns
  getTypeInfo: some rows; of the 7 checked names, found {bool=BIT, int2=SMALLINT, int4=INTEGER, int8=BIGINT, numeric=NUMERIC, text=VARCHAR, timestamptz=TIMESTAMP}

# exit code: 0
```

TiDB ([r2_meta_jdbc_20261204-055422.txt](results/tidb/r2_meta_jdbc_20261204-055422.txt)):

```text
== schemas and tables
  getSchemas: 3 rows, 2 columns
  getTables: TABLE_NAME=r2_m TABLE_TYPE=TABLE
  getTables: TABLE_NAME=r2_m_child TABLE_TYPE=TABLE
  getTables: 2 rows for our tables, 10 columns
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=id TYPE_NAME=int4 NULLABLE=0
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=code TYPE_NAME=text NULLABLE=0
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=ver TYPE_NAME=int4 NULLABLE=1
  getColumns: TABLE_NAME=r2_m COLUMN_NAME=note TYPE_NAME=text NULLABLE=1
  getColumns: 4 rows for our tables, 24 columns
== keys and indexes
  getPrimaryKeys(r2_m): error 42883 ERROR: function information_schema._pg_expandarray(pg_catalog.int2[]) does not exist
  getPrimaryKeys(r2_m_child): error 42883 ERROR: function information_schema._pg_expandarray(pg_catalog.int2[]) does not exist
  getImportedKeys(r2_m_child): FKTABLE_NAME=r2_m_child FKCOLUMN_NAME=m_id PKTABLE_NAME=r2_m PKCOLUMN_NAME=id FK_NAME=r2_m_child_m_id_fkey PK_NAME=r2_m_pkey UPDATE_RULE=3 DELETE_RULE=0 DEFERRABILITY=7
  getImportedKeys(r2_m_child): 1 rows for our tables, 14 columns
  getExportedKeys(r2_m): FKTABLE_NAME=r2_m_child FKCOLUMN_NAME=m_id PKTABLE_NAME=r2_m PKCOLUMN_NAME=id FK_NAME=r2_m_child_m_id_fkey PK_NAME=r2_m_pkey UPDATE_RULE=3 DELETE_RULE=0 DEFERRABILITY=7
  getExportedKeys(r2_m): 1 rows for our tables, 14 columns
  getCrossReference(r2_m, r2_m_child): FKTABLE_NAME=r2_m_child FKCOLUMN_NAME=m_id PKTABLE_NAME=r2_m PKCOLUMN_NAME=id FK_NAME=r2_m_child_m_id_fkey PK_NAME=r2_m_pkey UPDATE_RULE=3 DELETE_RULE=0 DEFERRABILITY=7
  getCrossReference(r2_m, r2_m_child): 1 rows for our tables, 14 columns
  getIndexInfo(r2_m, unique=false): error 42883 ERROR: function information_schema._pg_expandarray(int2vector) does not exist
  getIndexInfo(r2_m, unique=true): error 42883 ERROR: function information_schema._pg_expandarray(int2vector) does not exist
  getBestRowIdentifier(r2_m): error 42883 ERROR: function information_schema._pg_expandarray(int2vector) does not exist
  getVersionColumns(r2_m): COLUMN_NAME=ctid
  getVersionColumns(r2_m): 1 rows, 8 columns
== privileges, functions, types
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=DELETE
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=INSERT
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=REFERENCES
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=SELECT
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=TRIGGER
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=TRUNCATE
  getTablePrivileges(r2_m): TABLE_NAME=r2_m PRIVILEGE=UPDATE
  getTablePrivileges(r2_m): 7 rows for our tables, 7 columns
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=DELETE
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=INSERT
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=REFERENCES
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=SELECT
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=TRIGGER
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=TRUNCATE
  getColumnPrivileges(r2_m.code): TABLE_NAME=r2_m COLUMN_NAME=code PRIVILEGE=UPDATE
  getColumnPrivileges(r2_m.code): 7 rows for our tables, 8 columns
  getFunctions(lower): FUNCTION_NAME=lower
  getFunctions(lower): 1 rows, 6 columns
  getProcedures(lower): 0 rows, 9 columns
  getTypeInfo: some rows; of the 7 checked names, found {bool=BIT, int2=SMALLINT, int4=INTEGER, int8=BIGINT, numeric=NUMERIC, text=VARCHAR, timestamptz=TIMESTAMP}

# exit code: 0
```

### pg_dump and restoring into PostgreSQL (`harness/run_dump.py`)

With pg_dump 17.12, only `public.r2_dump*` was dumped, schema and data separately, and restored with psql into an empty PostgreSQL 17 database. The dump taken from TiDB restored without errors (2 tables, a sequence, a VIEW, indexes, constraints, data). The differences in the dump contents: there is no `SET default_table_access_method = heap;`, the parentheses in CHECK and VIEW expressions differ (`CHECK ((qty >= 0))` becomes `CHECK (qty >= 0)`, `WHERE (qty > 0)` becomes `WHERE qty > 0`), and `Dumped from database version` is `17.0`.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:59:50 JST (2026-12-03T13:59:50Z) / PostgreSQL 18 2026-12-03 23:02:00 JST (2026-12-03T14:02:00Z) / TiDB 2026-12-04 05:39:13 JST (2026-12-03T20:39:13Z) |
| What was run | [harness/run_dump.py](harness/run_dump.py) |
| Reproduced on TiDB | 3 runs give the same output (apart from the "does not exist, skipping" NOTICE lines and the `\restrict` key that pg_dump changes on every run): `results/tidb/r2_p1_dump_20261204-053956.txt`, `results/tidb/r2_p1_dump_20261204-054329.txt`, `results/tidb/r2_p1_dump_20261204-054702.txt` |
| PostgreSQL 18 | pg_dump 17.12 refuses PostgreSQL 18 with `server version mismatch`, so no dump could be taken. Log: [r2_p1_dump_20261203-230204.txt](results/pg18/r2_p1_dump_20261203-230204.txt) |

PostgreSQL 17 ([r2_p1_dump_20261203-225955.txt](results/pg17/r2_p1_dump_20261203-225955.txt)):

```text
## 1. setup on the target (sql/r2_p1_dump_setup.sql)
-- pg_dump で取り出すテーブル（harness/run_dump.py が使う）。型は組み込みのものだけにする
-- （-t で絞ると ENUM などの型は出力に入らず、戻す側で失敗するため）
DROP VIEW IF EXISTS r2_dump_view;
NOTICE:  00000: view "r2_dump_view" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP VIEW
DROP TABLE IF EXISTS r2_dump_child;
NOTICE:  00000: table "r2_dump_child" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r2_dump;
NOTICE:  00000: table "r2_dump" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r2_dump (
  id SERIAL PRIMARY KEY,
  name VARCHAR(50) NOT NULL UNIQUE,
  qty SMALLINT NOT NULL DEFAULT 0 CHECK (qty >= 0),
  price NUMERIC(10,2),
  created_at TIMESTAMPTZ NOT NULL DEFAULT '2026-12-03 12:00:00+00'
);
CREATE TABLE
CREATE INDEX r2_dump_price ON r2_dump (price);
CREATE INDEX
CREATE TABLE r2_dump_child (id INT PRIMARY KEY, dump_id INT REFERENCES r2_dump (id));
CREATE TABLE
CREATE VIEW r2_dump_view AS SELECT id, name FROM r2_dump WHERE qty > 0;
CREATE VIEW
INSERT INTO r2_dump (name, qty, price) VALUES ('apple', 3, 120.00), ('banana', 0, 98.50), ('it''s "quoted"', 1, NULL);
INSERT 0 3
INSERT INTO r2_dump_child VALUES (1, 1), (2, 3);
INSERT 0 2
SELECT count(*) AS rows_in_r2_dump FROM r2_dump;
 rows_in_r2_dump 
-----------------
               3
(1 row)


# psql exit code: 0

## 2a. pg_dump --schema-only --no-owner --no-privileges -t 'public.r2_dump*' (exit code 0)
--
-- PostgreSQL database dump
--

\restrict Ho2rhpjY1aGIcxQKSyMYQPZbnSIIOWZpM7Xe0GKrYOsdkGRjqZZ6a1fun6BgxNs

-- Dumped from database version 17.12 (Debian 17.12-1.pgdg13+1)
-- Dumped by pg_dump version 17.12 (Debian 17.12-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: r2_dump; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.r2_dump (
    id integer NOT NULL,
    name character varying(50) NOT NULL,
    qty smallint DEFAULT 0 NOT NULL,
    price numeric(10,2),
    created_at timestamp with time zone DEFAULT '2026-12-03 12:00:00+00'::timestamp with time zone NOT NULL,
    CONSTRAINT r2_dump_qty_check CHECK ((qty >= 0))
);


--
-- Name: r2_dump_child; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.r2_dump_child (
    id integer NOT NULL,
    dump_id integer
);


--
-- Name: r2_dump_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.r2_dump_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: r2_dump_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.r2_dump_id_seq OWNED BY public.r2_dump.id;


--
-- Name: r2_dump_view; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.r2_dump_view AS
 SELECT id,
    name
   FROM public.r2_dump
  WHERE (qty > 0);


--
-- Name: r2_dump id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump ALTER COLUMN id SET DEFAULT nextval('public.r2_dump_id_seq'::regclass);


--
-- Name: r2_dump_child r2_dump_child_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump_child
    ADD CONSTRAINT r2_dump_child_pkey PRIMARY KEY (id);


--
-- Name: r2_dump r2_dump_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump
    ADD CONSTRAINT r2_dump_name_key UNIQUE (name);


--
-- Name: r2_dump r2_dump_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump
    ADD CONSTRAINT r2_dump_pkey PRIMARY KEY (id);


--
-- Name: r2_dump_price; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX r2_dump_price ON public.r2_dump USING btree (price);


--
-- Name: r2_dump_child r2_dump_child_dump_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump_child
    ADD CONSTRAINT r2_dump_child_dump_id_fkey FOREIGN KEY (dump_id) REFERENCES public.r2_dump(id);


--
-- PostgreSQL database dump complete
--

\unrestrict Ho2rhpjY1aGIcxQKSyMYQPZbnSIIOWZpM7Xe0GKrYOsdkGRjqZZ6a1fun6BgxNs


## 2b. pg_dump --data-only --no-owner --no-privileges -t 'public.r2_dump*' (exit code 0)
--
-- PostgreSQL database dump
--

\restrict N3aKbYYIHb1WKg1jQ3Eec6Oj1sbplMEeYWVJGCbOXyVHkMH74F7zodqDstXNRFY

-- Dumped from database version 17.12 (Debian 17.12-1.pgdg13+1)
-- Dumped by pg_dump version 17.12 (Debian 17.12-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Data for Name: r2_dump; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.r2_dump (id, name, qty, price, created_at) FROM stdin;
1	apple	3	120.00	2026-12-03 12:00:00+00
2	banana	0	98.50	2026-12-03 12:00:00+00
3	it's "quoted"	1	\N	2026-12-03 12:00:00+00
\.


--
-- Data for Name: r2_dump_child; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.r2_dump_child (id, dump_id) FROM stdin;
1	1
2	3
\.


--
-- Name: r2_dump_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.r2_dump_id_seq', 3, true);


--
-- PostgreSQL database dump complete
--

\unrestrict N3aKbYYIHb1WKg1jQ3Eec6Oj1sbplMEeYWVJGCbOXyVHkMH74F7zodqDstXNRFY


## 3a. recreate database r2_restore on pg17
DROP DATABASE
NOTICE:  database "r2_restore" does not exist, skipping
CREATE DATABASE
# exit code: 0

## 3b. restore the schema dump
SET
SET
SET
SET
SET
SET
 set_config 
------------
 
(1 row)

SET
SET
SET
SET
SET
SET
CREATE TABLE
CREATE TABLE
CREATE SEQUENCE
ALTER SEQUENCE
CREATE VIEW
ALTER TABLE
ALTER TABLE
ALTER TABLE
ALTER TABLE
CREATE INDEX
ALTER TABLE
# psql exit code: 0

## 3c. restore the data dump
SET
SET
SET
SET
SET
SET
 set_config 
------------
 
(1 row)

SET
SET
SET
SET
COPY 3
COPY 2
 setval 
--------
      3
(1 row)

# psql exit code: 0

## 3d. what arrived in r2_restore
             List of relations
 Schema |     Name      | Type  |  Owner   
--------+---------------+-------+----------
 public | r2_dump       | table | postgres
 public | r2_dump_child | table | postgres
(2 rows)

            List of relations
 Schema |     Name     | Type |  Owner   
--------+--------------+------+----------
 public | r2_dump_view | view | postgres
(1 row)

 id |     name      | qty | price  |       created_at       
----+---------------+-----+--------+------------------------
  1 | apple         |   3 | 120.00 | 2026-12-03 12:00:00+00
  2 | banana        |   0 |  98.50 | 2026-12-03 12:00:00+00
  3 | it's "quoted" |   1 |        | 2026-12-03 12:00:00+00
(3 rows)

 id | dump_id 
----+---------
  1 |       1
  2 |       3
(2 rows)

          conname           | contype 
----------------------------+---------
 r2_dump_child_dump_id_fkey | f
 r2_dump_child_pkey         | p
 r2_dump_name_key           | u
 r2_dump_pkey               | p
 r2_dump_qty_check          | c
(5 rows)

     indexname      
--------------------
 r2_dump_child_pkey
 r2_dump_name_key
 r2_dump_pkey
 r2_dump_price
(4 rows)

 last_value | is_called 
------------+-----------
          3 | t
(1 row)

 id 
----
  4
(1 row)

INSERT 0 1
# psql exit code: 0

## 4. cleanup on the target
DROP VIEW IF EXISTS r2_dump_view;
DROP VIEW
DROP TABLE IF EXISTS r2_dump_child;
DROP TABLE
DROP TABLE IF EXISTS r2_dump;
DROP TABLE

# psql exit code: 0
```

TiDB ([r2_p1_dump_20261204-053956.txt](results/tidb/r2_p1_dump_20261204-053956.txt)):

```text
## 1. setup on the target (sql/r2_p1_dump_setup.sql)
-- pg_dump で取り出すテーブル（harness/run_dump.py が使う）。型は組み込みのものだけにする
-- （-t で絞ると ENUM などの型は出力に入らず、戻す側で失敗するため）
DROP VIEW IF EXISTS r2_dump_view;
DROP VIEW
DROP TABLE IF EXISTS r2_dump_child;
NOTICE:  00000: table "r2_dump_child" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r2_dump;
NOTICE:  00000: table "r2_dump" does not exist, skipping
DROP TABLE
CREATE TABLE r2_dump (
  id SERIAL PRIMARY KEY,
  name VARCHAR(50) NOT NULL UNIQUE,
  qty SMALLINT NOT NULL DEFAULT 0 CHECK (qty >= 0),
  price NUMERIC(10,2),
  created_at TIMESTAMPTZ NOT NULL DEFAULT '2026-12-03 12:00:00+00'
);
CREATE TABLE
CREATE INDEX r2_dump_price ON r2_dump (price);
CREATE INDEX
CREATE TABLE r2_dump_child (id INT PRIMARY KEY, dump_id INT REFERENCES r2_dump (id));
CREATE TABLE
CREATE VIEW r2_dump_view AS SELECT id, name FROM r2_dump WHERE qty > 0;
CREATE VIEW
INSERT INTO r2_dump (name, qty, price) VALUES ('apple', 3, 120.00), ('banana', 0, 98.50), ('it''s "quoted"', 1, NULL);
INSERT 0 3
INSERT INTO r2_dump_child VALUES (1, 1), (2, 3);
INSERT 0 2
SELECT count(*) AS rows_in_r2_dump FROM r2_dump;
 rows_in_r2_dump 
-----------------
               3
(1 row)


# psql exit code: 0

## 2a. pg_dump --schema-only --no-owner --no-privileges -t 'public.r2_dump*' (exit code 0)
--
-- PostgreSQL database dump
--

\restrict R0JSp1YXVAAQtgZDVRoaqVt6jTCmMMJrvP8RxYsQJl2fubGbvIE0uRCGqfaa9u3

-- Dumped from database version 17.0
-- Dumped by pg_dump version 17.12 (Debian 17.12-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

--
-- Name: r2_dump; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.r2_dump (
    id integer NOT NULL,
    name character varying(50) NOT NULL,
    qty smallint DEFAULT 0 NOT NULL,
    price numeric(10,2),
    created_at timestamp with time zone DEFAULT '2026-12-03 12:00:00+00'::timestamp with time zone NOT NULL,
    CONSTRAINT r2_dump_qty_check CHECK (qty >= 0)
);


--
-- Name: r2_dump_child; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.r2_dump_child (
    id integer NOT NULL,
    dump_id integer
);


--
-- Name: r2_dump_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.r2_dump_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: r2_dump_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.r2_dump_id_seq OWNED BY public.r2_dump.id;


--
-- Name: r2_dump_view; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.r2_dump_view AS
 SELECT id,
    name
   FROM public.r2_dump
  WHERE qty > 0;


--
-- Name: r2_dump id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump ALTER COLUMN id SET DEFAULT nextval('public.r2_dump_id_seq'::regclass);


--
-- Name: r2_dump_child r2_dump_child_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump_child
    ADD CONSTRAINT r2_dump_child_pkey PRIMARY KEY (id);


--
-- Name: r2_dump r2_dump_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump
    ADD CONSTRAINT r2_dump_name_key UNIQUE (name);


--
-- Name: r2_dump r2_dump_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump
    ADD CONSTRAINT r2_dump_pkey PRIMARY KEY (id);


--
-- Name: r2_dump_price; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX r2_dump_price ON public.r2_dump USING btree (price);


--
-- Name: r2_dump_child r2_dump_child_dump_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.r2_dump_child
    ADD CONSTRAINT r2_dump_child_dump_id_fkey FOREIGN KEY (dump_id) REFERENCES public.r2_dump(id);


--
-- PostgreSQL database dump complete
--

\unrestrict R0JSp1YXVAAQtgZDVRoaqVt6jTCmMMJrvP8RxYsQJl2fubGbvIE0uRCGqfaa9u3


## 2b. pg_dump --data-only --no-owner --no-privileges -t 'public.r2_dump*' (exit code 0)
--
-- PostgreSQL database dump
--

\restrict IkomN8jhByCThoifARjXU93PKKsYTEhKhBXUGBcjwohSbk1HEsFt5xEIOCpqjPQ

-- Dumped from database version 17.0
-- Dumped by pg_dump version 17.12 (Debian 17.12-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Data for Name: r2_dump; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.r2_dump (id, name, qty, price, created_at) FROM stdin;
1	apple	3	120.00	2026-12-03 12:00:00+00
2	banana	0	98.50	2026-12-03 12:00:00+00
3	it's "quoted"	1	\N	2026-12-03 12:00:00+00
\.


--
-- Data for Name: r2_dump_child; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.r2_dump_child (id, dump_id) FROM stdin;
1	1
2	3
\.


--
-- Name: r2_dump_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.r2_dump_id_seq', 3, true);


--
-- PostgreSQL database dump complete
--

\unrestrict IkomN8jhByCThoifARjXU93PKKsYTEhKhBXUGBcjwohSbk1HEsFt5xEIOCpqjPQ


## 3a. recreate database r2_restore on pg17
DROP DATABASE
CREATE DATABASE
# exit code: 0

## 3b. restore the schema dump
SET
SET
SET
SET
SET
SET
 set_config 
------------
 
(1 row)

SET
SET
SET
SET
SET
CREATE TABLE
CREATE TABLE
CREATE SEQUENCE
ALTER SEQUENCE
CREATE VIEW
ALTER TABLE
ALTER TABLE
ALTER TABLE
ALTER TABLE
CREATE INDEX
ALTER TABLE
# psql exit code: 0

## 3c. restore the data dump
SET
SET
SET
SET
SET
SET
 set_config 
------------
 
(1 row)

SET
SET
SET
SET
COPY 3
COPY 2
 setval 
--------
      3
(1 row)

# psql exit code: 0

## 3d. what arrived in r2_restore
             List of relations
 Schema |     Name      | Type  |  Owner   
--------+---------------+-------+----------
 public | r2_dump       | table | postgres
 public | r2_dump_child | table | postgres
(2 rows)

            List of relations
 Schema |     Name     | Type |  Owner   
--------+--------------+------+----------
 public | r2_dump_view | view | postgres
(1 row)

 id |     name      | qty | price  |       created_at       
----+---------------+-----+--------+------------------------
  1 | apple         |   3 | 120.00 | 2026-12-03 12:00:00+00
  2 | banana        |   0 |  98.50 | 2026-12-03 12:00:00+00
  3 | it's "quoted" |   1 |        | 2026-12-03 12:00:00+00
(3 rows)

 id | dump_id 
----+---------
  1 |       1
  2 |       3
(2 rows)

          conname           | contype 
----------------------------+---------
 r2_dump_child_dump_id_fkey | f
 r2_dump_child_pkey         | p
 r2_dump_name_key           | u
 r2_dump_pkey               | p
 r2_dump_qty_check          | c
(5 rows)

     indexname      
--------------------
 r2_dump_child_pkey
 r2_dump_name_key
 r2_dump_pkey
 r2_dump_price
(4 rows)

 last_value | is_called 
------------+-----------
          3 | t
(1 row)

 id 
----
  4
(1 row)

INSERT 0 1
# psql exit code: 0

## 4. cleanup on the target
DROP VIEW IF EXISTS r2_dump_view;
DROP VIEW
DROP TABLE IF EXISTS r2_dump_child;
DROP TABLE
DROP TABLE IF EXISTS r2_dump;
DROP TABLE

# psql exit code: 0
```

### `p1-adv-session`

Session-level advisory locks. While A holds the lock, B's `pg_try_advisory_lock` is f, and `pg_advisory_lock` waits until A releases it. No transaction is opened, so the isolation level is not used.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:55:22 JST (2026-12-03T13:55:22Z) / TiDB 2026-12-04 05:48:28 JST (2026-12-03T20:48:28Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-adv-session_RR_run1_20261204-054841.txt`, `results/tidb/p1-adv-session_RR_run2_20261204-054854.txt`, `results/tidb/p1-adv-session_RR_run3_20261204-054908.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([p1-adv-session_RR_run1_20261204-054841.txt](results/tidb/p1-adv-session_RR_run1_20261204-054841.txt); PostgreSQL 17: [p1-adv-session_RR_run1_20261203-225530.txt](results/pg17/p1-adv-session_RR_run1_20261203-225530.txt)):

```text
## p1-adv-session / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.019s, done   2.282s]
        | SELECT pg_advisory_lock(7001);
        |  pg_advisory_lock 
        | ------------------
        |  
        | (1 row)
        | 
step  2 B  [sent   2.282s, done   2.545s]
        | SELECT pg_try_advisory_lock(7001) AS b_try;
        |  b_try 
        | -------
        |  f
        | (1 row)
        | 
step  3 B  [sent   2.545s, done   8.078s]  WAITED (no reply within threshold)
        | SELECT pg_advisory_lock(7001);
        |  pg_advisory_lock 
        | ------------------
        |  
        | (1 row)
        | 
step  4 A  [sent   7.553s, done   7.861s]
        | SELECT pg_advisory_unlock(7001) AS a_unlock;
        |  a_unlock 
        | ----------
        |  t
        | (1 row)
        | 
step  5 B  (record) result of step 3 is shown there
step  6 A  [sent   8.078s, done   8.440s]
        | SELECT pg_try_advisory_lock(7001) AS a_try_while_b_holds;
        |  a_try_while_b_holds 
        | ---------------------
        |  f
        | (1 row)
        | 
step  7 B  [sent   8.441s, done   8.774s]
        | SELECT pg_advisory_unlock(7001) AS b_unlock;
        |  b_unlock 
        | ----------
        |  t
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:55:14 JST (2026-12-03T13:55:14Z) / TiDB 2026-12-04 05:47:47 JST (2026-12-03T20:47:47Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-adv-session_RC_run1_20261204-054801.txt`, `results/tidb/p1-adv-session_RC_run2_20261204-054814.txt`, `results/tidb/p1-adv-session_RC_run3_20261204-054827.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([p1-adv-session_RC_run1_20261204-054801.txt](results/tidb/p1-adv-session_RC_run1_20261204-054801.txt); PostgreSQL 17: [p1-adv-session_RC_run1_20261203-225521.txt](results/pg17/p1-adv-session_RC_run1_20261203-225521.txt)):

```text
## p1-adv-session / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.071s, done   2.338s]
        | SELECT pg_advisory_lock(7001);
        |  pg_advisory_lock 
        | ------------------
        |  
        | (1 row)
        | 
step  2 B  [sent   2.338s, done   2.604s]
        | SELECT pg_try_advisory_lock(7001) AS b_try;
        |  b_try 
        | -------
        |  f
        | (1 row)
        | 
step  3 B  [sent   2.604s, done   7.977s]  WAITED (no reply within threshold)
        | SELECT pg_advisory_lock(7001);
        |  pg_advisory_lock 
        | ------------------
        |  
        | (1 row)
        | 
step  4 A  [sent   7.616s, done   7.879s]
        | SELECT pg_advisory_unlock(7001) AS a_unlock;
        |  a_unlock 
        | ----------
        |  t
        | (1 row)
        | 
step  5 B  (record) result of step 3 is shown there
step  6 A  [sent   7.977s, done   8.223s]
        | SELECT pg_try_advisory_lock(7001) AS a_try_while_b_holds;
        |  a_try_while_b_holds 
        | ---------------------
        |  f
        | (1 row)
        | 
step  7 B  [sent   8.223s, done   8.470s]
        | SELECT pg_advisory_unlock(7001) AS b_unlock;
        |  b_unlock 
        | ----------
        |  t
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
SELECT 1 AS no_prep;
 no_prep 
---------
       1
(1 row)


# psql exit code: 0
```

### `p1-adv-xact`

Transaction-level advisory locks. The lock is held until A's COMMIT, and B's `pg_advisory_xact_lock` waits until A's COMMIT.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:55:38 JST (2026-12-03T13:55:38Z) / TiDB 2026-12-04 05:49:50 JST (2026-12-03T20:49:50Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt`, `results/tidb/p1-adv-xact_RR_run2_20261204-055017.txt`, `results/tidb/p1-adv-xact_RR_run3_20261204-055031.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([p1-adv-xact_RR_run1_20261204-055004.txt](results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt); PostgreSQL 17: [p1-adv-xact_RR_run1_20261203-225546.txt](results/pg17/p1-adv-xact_RR_run1_20261203-225546.txt)):

```text
## p1-adv-xact / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.203s, done   2.407s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 A  [sent   2.407s, done   2.677s]
        | SELECT pg_advisory_xact_lock(7002);
        |  pg_advisory_xact_lock 
        | -----------------------
        |  
        | (1 row)
        | 
step  3 B  [sent   2.677s, done   2.927s]
        | SELECT pg_try_advisory_xact_lock(7002) AS b_try;
        |  b_try 
        | -------
        |  f
        | (1 row)
        | 
step  4 B  [sent   2.927s, done   3.119s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  5 B  [sent   3.119s, done   8.479s]  WAITED (no reply within threshold)
        | SELECT pg_advisory_xact_lock(7002);
        |  pg_advisory_xact_lock 
        | -----------------------
        |  
        | (1 row)
        | 
step  6 A  [sent   8.122s, done   8.393s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 5 is shown there
step  8 B  [sent   8.479s, done   8.722s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   8.722s, done   9.019s]
        | SELECT pg_try_advisory_xact_lock(7002) AS a_try_after_b_commit;
        |  a_try_after_b_commit 
        | ----------------------
        |  t
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:55:30 JST (2026-12-03T13:55:30Z) / TiDB 2026-12-04 05:49:08 JST (2026-12-03T20:49:08Z) |
| PostgreSQL 17 vs TiDB | The same apart from LOCATION lines (checked by script) |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-adv-xact_RC_run1_20261204-054922.txt`, `results/tidb/p1-adv-xact_RC_run2_20261204-054936.txt`, `results/tidb/p1-adv-xact_RC_run3_20261204-054949.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

TiDB ([p1-adv-xact_RC_run1_20261204-054922.txt](results/tidb/p1-adv-xact_RC_run1_20261204-054922.txt); PostgreSQL 17: [p1-adv-xact_RC_run1_20261203-225538.txt](results/pg17/p1-adv-xact_RC_run1_20261203-225538.txt)):

```text
## p1-adv-xact / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.067s, done   2.263s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 A  [sent   2.263s, done   2.547s]
        | SELECT pg_advisory_xact_lock(7002);
        |  pg_advisory_xact_lock 
        | -----------------------
        |  
        | (1 row)
        | 
step  3 B  [sent   2.547s, done   2.813s]
        | SELECT pg_try_advisory_xact_lock(7002) AS b_try;
        |  b_try 
        | -------
        |  f
        | (1 row)
        | 
step  4 B  [sent   2.813s, done   3.013s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  5 B  [sent   3.013s, done   8.447s]  WAITED (no reply within threshold)
        | SELECT pg_advisory_xact_lock(7002);
        |  pg_advisory_xact_lock 
        | -----------------------
        |  
        | (1 row)
        | 
step  6 A  [sent   8.025s, done   8.310s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 5 is shown there
step  8 B  [sent   8.447s, done   8.717s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   8.717s, done   9.044s]
        | SELECT pg_try_advisory_xact_lock(7002) AS a_try_after_b_commit;
        |  a_try_after_b_commit 
        | ----------------------
        |  t
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
SELECT 1 AS no_prep;
 no_prep 
---------
       1
(1 row)


# psql exit code: 0
```

### `p1-lock-timeout`

B sets `lock_timeout = '1s'` and updates the row that A is updating.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:54:33 JST (2026-12-03T13:54:33Z) / TiDB 2026-12-04 05:51:03 JST (2026-12-03T20:51:03Z) |
| PostgreSQL 17 vs TiDB | On both, B's UPDATE (step 5) gives `55P03` after about 1 second. The `CONTEXT:  while updating tuple (0,1) in relation "r2_items"` line in PostgreSQL's error is not there on TiDB. The final value is 5 on both |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt`, `results/tidb/p1-lock-timeout_RR_run2_20261204-055124.txt`, `results/tidb/p1-lock-timeout_RR_run3_20261204-055135.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([p1-lock-timeout_RR_run1_20261203-225437.txt](results/pg17/p1-lock-timeout_RR_run1_20261203-225437.txt)):

```text
## p1-lock-timeout / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.573s, done   0.577s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 A  [sent   0.577s, done   0.582s]
        | UPDATE r2_items SET qty = 5 WHERE id = 1;
        | UPDATE 1
step  3 B  [sent   0.583s, done   0.586s]
        | SET lock_timeout = '1s';
        | SET
step  4 B  [sent   0.586s, done   0.590s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  5 B  [sent   0.590s, done   1.595s]
        | UPDATE r2_items SET qty = 7 WHERE id = 1;
        | ERROR:  55P03: canceling statement due to lock timeout
        | CONTEXT:  while updating tuple (0,1) in relation "r2_items"
        | LOCATION:  ProcessInterrupts, postgres.c:3403
step  6 A  [sent   1.595s, done   1.600s]
        | COMMIT;
        | COMMIT
step  7 B  (record) nothing was waiting (the earlier step had already finished)
step  8 B  [sent   1.600s, done   1.602s]
        | ROLLBACK;
        | ROLLBACK
step  9 A  [sent   1.602s, done   1.605s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    5
        | (1 row)
        |
```

TiDB ([p1-lock-timeout_RR_run1_20261204-055114.txt](results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt)):

```text
## p1-lock-timeout / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.214s, done   2.406s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 A  [sent   2.406s, done   2.602s]
        | UPDATE r2_items SET qty = 5 WHERE id = 1;
        | UPDATE 1
step  3 B  [sent   2.602s, done   2.800s]
        | SET lock_timeout = '1s';
        | SET
step  4 B  [sent   2.800s, done   2.997s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  5 B  [sent   2.997s, done   4.208s]
        | UPDATE r2_items SET qty = 7 WHERE id = 1;
        | ERROR:  55P03: canceling statement due to lock timeout
step  6 A  [sent   4.208s, done   4.405s]
        | COMMIT;
        | COMMIT
step  7 B  (record) nothing was waiting (the earlier step had already finished)
step  8 B  [sent   4.405s, done   4.603s]
        | ROLLBACK;
        | ROLLBACK
step  9 A  [sent   4.603s, done   4.799s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    5
        | (1 row)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:54:29 JST (2026-12-03T13:54:29Z) / TiDB 2026-12-04 05:50:31 JST (2026-12-03T20:50:31Z) |
| PostgreSQL 17 vs TiDB | The same as REPEATABLE READ. The only difference is the `CONTEXT` line |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-lock-timeout_RC_run1_20261204-055042.txt`, `results/tidb/p1-lock-timeout_RC_run2_20261204-055053.txt`, `results/tidb/p1-lock-timeout_RC_run3_20261204-055103.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([p1-lock-timeout_RC_run1_20261203-225433.txt](results/pg17/p1-lock-timeout_RC_run1_20261203-225433.txt)):

```text
## p1-lock-timeout / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.555s, done   0.557s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 A  [sent   0.557s, done   0.560s]
        | UPDATE r2_items SET qty = 5 WHERE id = 1;
        | UPDATE 1
step  3 B  [sent   0.560s, done   0.562s]
        | SET lock_timeout = '1s';
        | SET
step  4 B  [sent   0.562s, done   0.563s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  5 B  [sent   0.563s, done   1.567s]
        | UPDATE r2_items SET qty = 7 WHERE id = 1;
        | ERROR:  55P03: canceling statement due to lock timeout
        | CONTEXT:  while updating tuple (0,1) in relation "r2_items"
        | LOCATION:  ProcessInterrupts, postgres.c:3403
step  6 A  [sent   1.567s, done   1.573s]
        | COMMIT;
        | COMMIT
step  7 B  (record) nothing was waiting (the earlier step had already finished)
step  8 B  [sent   1.573s, done   1.575s]
        | ROLLBACK;
        | ROLLBACK
step  9 A  [sent   1.575s, done   1.577s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    5
        | (1 row)
        |
```

TiDB ([p1-lock-timeout_RC_run1_20261204-055042.txt](results/tidb/p1-lock-timeout_RC_run1_20261204-055042.txt)):

```text
## p1-lock-timeout / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.199s, done   2.402s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 A  [sent   2.402s, done   2.608s]
        | UPDATE r2_items SET qty = 5 WHERE id = 1;
        | UPDATE 1
step  3 B  [sent   2.608s, done   2.801s]
        | SET lock_timeout = '1s';
        | SET
step  4 B  [sent   2.801s, done   2.993s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  5 B  [sent   2.993s, done   4.195s]
        | UPDATE r2_items SET qty = 7 WHERE id = 1;
        | ERROR:  55P03: canceling statement due to lock timeout
step  6 A  [sent   4.196s, done   4.403s]
        | COMMIT;
        | COMMIT
step  7 B  (record) nothing was waiting (the earlier step had already finished)
step  8 B  [sent   4.403s, done   4.595s]
        | ROLLBACK;
        | ROLLBACK
step  9 A  [sent   4.595s, done   4.798s]
        | SELECT qty FROM r2_items WHERE id = 1;
        |  qty 
        | -----
        |    5
        | (1 row)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS r2_items;
DROP TABLE
CREATE TABLE r2_items (id INT PRIMARY KEY, qty INT NOT NULL, version INT NOT NULL);
CREATE TABLE
INSERT INTO r2_items VALUES (1, 1, 0);
INSERT 0 1

# psql exit code: 0
```

### `p1-seq`

2 sessions take numbers alternately from SERIAL, IDENTITY and a plain sequence. A rolls back 1 row, and 1 row of B fails with a NOT NULL violation.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:54:40 JST (2026-12-03T13:54:40Z) / TiDB 2026-12-04 05:52:16 JST (2026-12-03T20:52:16Z) |
| PostgreSQL 17 vs TiDB | Within a few alternating rounds with 2 sessions, the numbers are the same on both (SERIAL gives 1 to 4, then skips the rolled-back 5 and the failed 6 and gives 7 and 8; IDENTITY gives 1 to 3, and the sequence 1 to 3). The only difference is that the error of the NOT NULL violation (step 10) has no `SCHEMA NAME`, `TABLE NAME` or `COLUMN NAME` fields. The case where several nodes reserve ranges of numbers in bulk, which tends to cause problems in a distributed DB, was not tried |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-seq_RR_run1_20261204-055230.txt`, `results/tidb/p1-seq_RR_run2_20261204-055244.txt`, `results/tidb/p1-seq_RR_run3_20261204-055258.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([p1-seq_RR_run1_20261203-225443.txt](results/pg17/p1-seq_RR_run1_20261203-225443.txt)):

```text
## p1-seq / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.622s, done   0.627s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step  2 B  [sent   0.627s, done   0.634s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step  3 A  [sent   0.634s, done   0.637s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step  4 B  [sent   0.637s, done   0.641s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B2') RETURNING id;
        |  id 
        | ----
        |   4
        | (1 row)
        | 
        | INSERT 0 1
step  5 A  [sent   0.641s, done   0.644s]
        | SELECT currval('r2_seq_serial_id_seq') AS a_currval, lastval() AS a_lastval;
        |  a_currval | a_lastval 
        | -----------+-----------
        |          3 |         3
        | (1 row)
        | 
step  6 B  [sent   0.644s, done   0.646s]
        | SELECT currval('r2_seq_serial_id_seq') AS b_currval, lastval() AS b_lastval;
        |  b_currval | b_lastval 
        | -----------+-----------
        |          4 |         4
        | (1 row)
        | 
step  7 A  [sent   0.646s, done   0.648s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  8 A  [sent   0.648s, done   0.651s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A3 rolled back') RETURNING id;
        |  id 
        | ----
        |   5
        | (1 row)
        | 
        | INSERT 0 1
step  9 A  [sent   0.651s, done   0.653s]
        | ROLLBACK;
        | ROLLBACK
step 10 B  [sent   0.653s, done   0.655s]
        | INSERT INTO r2_seq_serial (who) VALUES (NULL) RETURNING id;
        | ERROR:  23502: null value in column "who" of relation "r2_seq_serial" violates not-null constraint
        | DETAIL:  Failing row contains (6, null).
        | SCHEMA NAME:  public
        | TABLE NAME:  r2_seq_serial
        | COLUMN NAME:  who
        | LOCATION:  ExecConstraints, execMain.c:2038
step 11 B  [sent   0.655s, done   0.659s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B3') RETURNING id;
        |  id 
        | ----
        |   7
        | (1 row)
        | 
        | INSERT 0 1
step 12 A  [sent   0.659s, done   0.662s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A4') RETURNING id;
        |  id 
        | ----
        |   8
        | (1 row)
        | 
        | INSERT 0 1
step 13 A  [sent   0.662s, done   0.666s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step 14 B  [sent   0.666s, done   0.670s]
        | INSERT INTO r2_seq_ident (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step 15 A  [sent   0.670s, done   0.674s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step 16 B  [sent   0.674s, done   0.677s]
        | SELECT nextval('r2_seq') AS b_next;
        |  b_next 
        | --------
        |       1
        | (1 row)
        | 
step 17 A  [sent   0.677s, done   0.680s]
        | SELECT nextval('r2_seq') AS a_next;
        |  a_next 
        | --------
        |       2
        | (1 row)
        | 
step 18 B  [sent   0.680s, done   0.682s]
        | SELECT nextval('r2_seq') AS b_next2;
        |  b_next2 
        | ---------
        |        3
        | (1 row)
        | 
step 19 A  [sent   0.682s, done   0.685s]
        | SELECT id, who FROM r2_seq_serial ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        |   4 | B2
        |   7 | B3
        |   8 | A4
        | (6 rows)
        | 
step 20 A  [sent   0.685s, done   0.687s]
        | SELECT id, who FROM r2_seq_ident ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        | (3 rows)
        |
```

TiDB ([p1-seq_RR_run1_20261204-055230.txt](results/tidb/p1-seq_RR_run1_20261204-055230.txt)):

```text
## p1-seq / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.151s, done   2.381s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step  2 B  [sent   2.381s, done   2.609s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step  3 A  [sent   2.609s, done   2.837s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step  4 B  [sent   2.837s, done   3.052s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B2') RETURNING id;
        |  id 
        | ----
        |   4
        | (1 row)
        | 
        | INSERT 0 1
step  5 A  [sent   3.052s, done   3.279s]
        | SELECT currval('r2_seq_serial_id_seq') AS a_currval, lastval() AS a_lastval;
        |  a_currval | a_lastval 
        | -----------+-----------
        |          3 |         3
        | (1 row)
        | 
step  6 B  [sent   3.279s, done   3.504s]
        | SELECT currval('r2_seq_serial_id_seq') AS b_currval, lastval() AS b_lastval;
        |  b_currval | b_lastval 
        | -----------+-----------
        |          4 |         4
        | (1 row)
        | 
step  7 A  [sent   3.504s, done   3.703s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  8 A  [sent   3.703s, done   3.918s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A3 rolled back') RETURNING id;
        |  id 
        | ----
        |   5
        | (1 row)
        | 
        | INSERT 0 1
step  9 A  [sent   3.918s, done   4.119s]
        | ROLLBACK;
        | ROLLBACK
step 10 B  [sent   4.119s, done   4.333s]
        | INSERT INTO r2_seq_serial (who) VALUES (NULL) RETURNING id;
        | ERROR:  23502: null value in column "who" of relation "r2_seq_serial" violates not-null constraint
        | DETAIL:  Failing row contains (6, null).
step 11 B  [sent   4.333s, done   4.554s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B3') RETURNING id;
        |  id 
        | ----
        |   7
        | (1 row)
        | 
        | INSERT 0 1
step 12 A  [sent   4.554s, done   4.776s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A4') RETURNING id;
        |  id 
        | ----
        |   8
        | (1 row)
        | 
        | INSERT 0 1
step 13 A  [sent   4.776s, done   5.017s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step 14 B  [sent   5.017s, done   5.260s]
        | INSERT INTO r2_seq_ident (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step 15 A  [sent   5.260s, done   5.496s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step 16 B  [sent   5.496s, done   5.738s]
        | SELECT nextval('r2_seq') AS b_next;
        |  b_next 
        | --------
        |       1
        | (1 row)
        | 
step 17 A  [sent   5.738s, done   5.977s]
        | SELECT nextval('r2_seq') AS a_next;
        |  a_next 
        | --------
        |       2
        | (1 row)
        | 
step 18 B  [sent   5.978s, done   6.203s]
        | SELECT nextval('r2_seq') AS b_next2;
        |  b_next2 
        | ---------
        |        3
        | (1 row)
        | 
step 19 A  [sent   6.203s, done   6.407s]
        | SELECT id, who FROM r2_seq_serial ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        |   4 | B2
        |   7 | B3
        |   8 | A4
        | (6 rows)
        | 
step 20 A  [sent   6.407s, done   6.609s]
        | SELECT id, who FROM r2_seq_ident ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        | (3 rows)
        |
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:54:37 JST (2026-12-03T13:54:37Z) / TiDB 2026-12-04 05:51:35 JST (2026-12-03T20:51:35Z) |
| PostgreSQL 17 vs TiDB | The same as REPEATABLE READ |
| Reproduced on TiDB | 3 runs match in the SQL, output and waiting of every step: `results/tidb/p1-seq_RC_run1_20261204-055148.txt`, `results/tidb/p1-seq_RC_run2_20261204-055202.txt`, `results/tidb/p1-seq_RC_run3_20261204-055216.txt` |
| PostgreSQL 18 vs 17 | The same apart from LOCATION lines (checked by script) |

PostgreSQL 17 ([p1-seq_RC_run1_20261203-225440.txt](results/pg17/p1-seq_RC_run1_20261203-225440.txt)):

```text
## p1-seq / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   0.614s, done   0.618s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step  2 B  [sent   0.618s, done   0.622s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step  3 A  [sent   0.622s, done   0.625s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step  4 B  [sent   0.625s, done   0.628s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B2') RETURNING id;
        |  id 
        | ----
        |   4
        | (1 row)
        | 
        | INSERT 0 1
step  5 A  [sent   0.628s, done   0.631s]
        | SELECT currval('r2_seq_serial_id_seq') AS a_currval, lastval() AS a_lastval;
        |  a_currval | a_lastval 
        | -----------+-----------
        |          3 |         3
        | (1 row)
        | 
step  6 B  [sent   0.631s, done   0.633s]
        | SELECT currval('r2_seq_serial_id_seq') AS b_currval, lastval() AS b_lastval;
        |  b_currval | b_lastval 
        | -----------+-----------
        |          4 |         4
        | (1 row)
        | 
step  7 A  [sent   0.633s, done   0.635s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  8 A  [sent   0.635s, done   0.638s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A3 rolled back') RETURNING id;
        |  id 
        | ----
        |   5
        | (1 row)
        | 
        | INSERT 0 1
step  9 A  [sent   0.638s, done   0.640s]
        | ROLLBACK;
        | ROLLBACK
step 10 B  [sent   0.640s, done   0.642s]
        | INSERT INTO r2_seq_serial (who) VALUES (NULL) RETURNING id;
        | ERROR:  23502: null value in column "who" of relation "r2_seq_serial" violates not-null constraint
        | DETAIL:  Failing row contains (6, null).
        | SCHEMA NAME:  public
        | TABLE NAME:  r2_seq_serial
        | COLUMN NAME:  who
        | LOCATION:  ExecConstraints, execMain.c:2038
step 11 B  [sent   0.643s, done   0.645s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B3') RETURNING id;
        |  id 
        | ----
        |   7
        | (1 row)
        | 
        | INSERT 0 1
step 12 A  [sent   0.646s, done   0.649s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A4') RETURNING id;
        |  id 
        | ----
        |   8
        | (1 row)
        | 
        | INSERT 0 1
step 13 A  [sent   0.649s, done   0.652s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step 14 B  [sent   0.653s, done   0.656s]
        | INSERT INTO r2_seq_ident (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step 15 A  [sent   0.656s, done   0.659s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step 16 B  [sent   0.659s, done   0.663s]
        | SELECT nextval('r2_seq') AS b_next;
        |  b_next 
        | --------
        |       1
        | (1 row)
        | 
step 17 A  [sent   0.663s, done   0.665s]
        | SELECT nextval('r2_seq') AS a_next;
        |  a_next 
        | --------
        |       2
        | (1 row)
        | 
step 18 B  [sent   0.665s, done   0.667s]
        | SELECT nextval('r2_seq') AS b_next2;
        |  b_next2 
        | ---------
        |        3
        | (1 row)
        | 
step 19 A  [sent   0.667s, done   0.670s]
        | SELECT id, who FROM r2_seq_serial ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        |   4 | B2
        |   7 | B3
        |   8 | A4
        | (6 rows)
        | 
step 20 A  [sent   0.670s, done   0.673s]
        | SELECT id, who FROM r2_seq_ident ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        | (3 rows)
        |
```

TiDB ([p1-seq_RC_run1_20261204-055148.txt](results/tidb/p1-seq_RC_run1_20261204-055148.txt)):

```text
## p1-seq / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.107s, done   2.347s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step  2 B  [sent   2.347s, done   2.581s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step  3 A  [sent   2.581s, done   2.809s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step  4 B  [sent   2.809s, done   3.036s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B2') RETURNING id;
        |  id 
        | ----
        |   4
        | (1 row)
        | 
        | INSERT 0 1
step  5 A  [sent   3.036s, done   3.273s]
        | SELECT currval('r2_seq_serial_id_seq') AS a_currval, lastval() AS a_lastval;
        |  a_currval | a_lastval 
        | -----------+-----------
        |          3 |         3
        | (1 row)
        | 
step  6 B  [sent   3.273s, done   3.497s]
        | SELECT currval('r2_seq_serial_id_seq') AS b_currval, lastval() AS b_lastval;
        |  b_currval | b_lastval 
        | -----------+-----------
        |          4 |         4
        | (1 row)
        | 
step  7 A  [sent   3.497s, done   3.695s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  8 A  [sent   3.695s, done   3.915s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A3 rolled back') RETURNING id;
        |  id 
        | ----
        |   5
        | (1 row)
        | 
        | INSERT 0 1
step  9 A  [sent   3.915s, done   4.121s]
        | ROLLBACK;
        | ROLLBACK
step 10 B  [sent   4.121s, done   4.338s]
        | INSERT INTO r2_seq_serial (who) VALUES (NULL) RETURNING id;
        | ERROR:  23502: null value in column "who" of relation "r2_seq_serial" violates not-null constraint
        | DETAIL:  Failing row contains (6, null).
step 11 B  [sent   4.338s, done   4.556s]
        | INSERT INTO r2_seq_serial (who) VALUES ('B3') RETURNING id;
        |  id 
        | ----
        |   7
        | (1 row)
        | 
        | INSERT 0 1
step 12 A  [sent   4.556s, done   4.795s]
        | INSERT INTO r2_seq_serial (who) VALUES ('A4') RETURNING id;
        |  id 
        | ----
        |   8
        | (1 row)
        | 
        | INSERT 0 1
step 13 A  [sent   4.795s, done   5.038s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A1') RETURNING id;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
        | INSERT 0 1
step 14 B  [sent   5.038s, done   5.278s]
        | INSERT INTO r2_seq_ident (who) VALUES ('B1') RETURNING id;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
        | INSERT 0 1
step 15 A  [sent   5.278s, done   5.500s]
        | INSERT INTO r2_seq_ident (who) VALUES ('A2') RETURNING id;
        |  id 
        | ----
        |   3
        | (1 row)
        | 
        | INSERT 0 1
step 16 B  [sent   5.500s, done   5.731s]
        | SELECT nextval('r2_seq') AS b_next;
        |  b_next 
        | --------
        |       1
        | (1 row)
        | 
step 17 A  [sent   5.731s, done   5.972s]
        | SELECT nextval('r2_seq') AS a_next;
        |  a_next 
        | --------
        |       2
        | (1 row)
        | 
step 18 B  [sent   5.972s, done   6.188s]
        | SELECT nextval('r2_seq') AS b_next2;
        |  b_next2 
        | ---------
        |        3
        | (1 row)
        | 
step 19 A  [sent   6.188s, done   6.393s]
        | SELECT id, who FROM r2_seq_serial ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        |   4 | B2
        |   7 | B3
        |   8 | A4
        | (6 rows)
        | 
step 20 A  [sent   6.393s, done   6.596s]
        | SELECT id, who FROM r2_seq_ident ORDER BY id;
        |  id | who 
        | ----+-----
        |   1 | A1
        |   2 | B1
        |   3 | A2
        | (3 rows)
        |
```

Setup (the TiDB RR run):

```text
DROP TABLE IF EXISTS r2_seq_serial;
DROP TABLE
DROP TABLE IF EXISTS r2_seq_ident;
DROP TABLE
DROP SEQUENCE IF EXISTS r2_seq;
DROP SEQUENCE
CREATE TABLE r2_seq_serial (id SERIAL PRIMARY KEY, who TEXT NOT NULL);
CREATE TABLE
CREATE TABLE r2_seq_ident (id INT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, who TEXT NOT NULL);
CREATE TABLE
CREATE SEQUENCE r2_seq;
CREATE SEQUENCE

# psql exit code: 0
```
