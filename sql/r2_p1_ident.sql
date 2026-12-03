-- 識別子、スキーマ、照合順序、NULL の並び順（指示書 5.4）
\pset null '(null)'

-- 1. 識別子の大文字小文字
DROP TABLE IF EXISTS "R2User";
DROP TABLE IF EXISTS r2user;
CREATE TABLE "R2User" (id INT PRIMARY KEY, "Name" TEXT);
CREATE TABLE r2user (id INT PRIMARY KEY, name TEXT);
INSERT INTO "R2User" VALUES (1, 'quoted');
INSERT INTO r2user VALUES (1, 'plain');
SELECT id, "Name" FROM "R2User";
SELECT id, name FROM r2user;
SELECT id, name FROM R2User;
SELECT name FROM "R2User";
SELECT table_name FROM information_schema.tables WHERE lower(table_name) = 'r2user' ORDER BY table_name;
DROP TABLE "R2User";
DROP TABLE r2user;

-- 2. スキーマと search_path（テナントごとにスキーマを分ける設計）
DROP TABLE IF EXISTS r2_tenant_x.r2_doc;
DROP SCHEMA IF EXISTS r2_tenant_x;
DROP TABLE IF EXISTS public.r2_doc;
CREATE SCHEMA r2_tenant_x;
CREATE TABLE r2_tenant_x.r2_doc (id INT PRIMARY KEY, v TEXT);
CREATE TABLE public.r2_doc (id INT PRIMARY KEY, v TEXT);
INSERT INTO r2_tenant_x.r2_doc VALUES (1, 'tenant x');
INSERT INTO public.r2_doc VALUES (1, 'public');
SHOW search_path;
SELECT v FROM r2_doc;
SET search_path TO r2_tenant_x, public;
SHOW search_path;
SELECT current_schema();
SELECT v FROM r2_doc;
INSERT INTO r2_doc VALUES (2, 'unqualified insert');
RESET search_path;
SELECT 'r2_tenant_x' AS schema_name, id, v FROM r2_tenant_x.r2_doc
UNION ALL SELECT 'public', id, v FROM public.r2_doc ORDER BY 1, 2;
SELECT schema_name FROM information_schema.schemata WHERE schema_name = 'r2_tenant_x';
DROP TABLE r2_tenant_x.r2_doc;
DROP SCHEMA r2_tenant_x;
DROP TABLE public.r2_doc;

-- 3. 文字列の比較（末尾の空白、大文字小文字）
SELECT 'a' = 'a ' AS text_trailing, 'a'::varchar = 'a '::varchar AS varchar_trailing, 'A' = 'a' AS upper_eq_lower;
SELECT 'a' < 'B' AS a_lt_upper_b, 'a' < 'b' AS a_lt_b, 'B' < 'a' AS upper_b_lt_a;
DROP TABLE IF EXISTS r2_u;
CREATE TABLE r2_u (s TEXT UNIQUE, vs VARCHAR(10) UNIQUE);
INSERT INTO r2_u VALUES ('a', 'a');
INSERT INTO r2_u VALUES ('a ', 'a ');
INSERT INTO r2_u VALUES ('A', 'A');
SELECT '[' || s || ']' AS s, '[' || vs || ']' AS vs FROM r2_u ORDER BY s;
SELECT count(*) AS rows_eq_a FROM r2_u WHERE s = 'a';
DROP TABLE r2_u;

-- 4. 並び順（英字、記号、数字、ひらがな、カタカナ、漢字、半角カナ、アクセント付き）
SELECT datcollate, datctype FROM pg_database WHERE datname = current_database();
SELECT s FROM (VALUES ('b'), ('B'), ('a'), ('A'), ('_x'), ('1'), ('あ'), ('ア'), ('亜'), ('ｱ'), ('é'), ('z'), ('い'), ('か')) AS t(s) ORDER BY s;
SELECT s FROM (VALUES ('b'), ('B'), ('a'), ('A'), ('_x'), ('1'), ('あ'), ('ア'), ('亜'), ('ｱ'), ('é'), ('z'), ('い'), ('か')) AS t(s) ORDER BY s COLLATE "C";
SELECT upper('é') AS upper_e_acute, lower('Ä') AS lower_a_umlaut, length('あいう') AS len_ja, octet_length('あいう') AS octets_ja;

-- 5. LIKE と ILIKE
SELECT 'Tokyo' LIKE 'tok%' AS like_lower, 'Tokyo' LIKE 'Tok%' AS like_exact, 'Tokyo' ILIKE 'tok%' AS ilike;
SELECT 'a_b' LIKE 'a\_b' AS escaped_underscore, 'axb' LIKE 'a\_b' AS escaped_no_match, 'TOKYO' ~* 'tokyo' AS regex_ci, 'ÉCOLE' ILIKE 'école' AS ilike_accent;
SELECT 'あいう' LIKE 'あ%' AS like_ja, 'アイウ' ILIKE 'あ%' AS ilike_kana;

-- 6. NULL の並び順（PostgreSQL は昇順で NULL が最後、降順で最初）
SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v;
SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v DESC;
SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v NULLS FIRST;
SELECT v FROM (VALUES (2), (NULL), (1)) AS t(v) ORDER BY v DESC NULLS LAST;
DROP TABLE IF EXISTS r2_n;
CREATE TABLE r2_n (id INT PRIMARY KEY, v INT);
CREATE INDEX r2_n_v ON r2_n (v);
INSERT INTO r2_n VALUES (1, 2), (2, NULL), (3, 1);
SELECT id, v FROM r2_n ORDER BY v;
SELECT id, v FROM r2_n ORDER BY v DESC;
SELECT id, v FROM r2_n ORDER BY v LIMIT 1;
SELECT min(v) AS min_v, max(v) AS max_v FROM r2_n;
DROP TABLE r2_n;
