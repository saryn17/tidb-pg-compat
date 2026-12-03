-- 型の深掘り（指示書 3.4）。JDBC から見た型は java/P1Jdbc.java で確かめる
DROP TABLE IF EXISTS r2_t;
CREATE TABLE r2_t (id INT PRIMARY KEY, v SMALLINT, c CHAR(3), vc VARCHAR(3), r REAL, d DOUBLE PRECISION);
INSERT INTO r2_t VALUES (1, 32767, 'a', 'a', 0.1, 0.1);

-- 1. 式の結果の型
SELECT pg_typeof(1::smallint) AS lit_smallint, pg_typeof(1::int2) AS lit_int2, pg_typeof(1) AS lit_int;
SELECT pg_typeof(v) AS col, pg_typeof(v::smallint) AS cast_col, pg_typeof(v + 1) AS plus_int, pg_typeof(v + v) AS plus_self FROM r2_t;
SELECT pg_typeof(sum(v)) AS sum_t, pg_typeof(avg(v)) AS avg_t, pg_typeof(count(*)) AS count_t, pg_typeof(max(v)) AS max_t FROM r2_t;

-- 2. SMALLINT の範囲を超える式（列を通らない）
SELECT v + 1 AS v_plus_1 FROM r2_t;
SELECT v + v AS v_plus_v FROM r2_t;
SELECT v * 2::smallint AS v_times_2 FROM r2_t;
SELECT 32768::smallint AS s1;
SELECT (-32769)::smallint AS s2;
SELECT 2147483648::smallint AS s3;
SELECT '40000'::smallint AS s4;
SELECT CAST(40000 AS smallint) AS s5;

-- 3. 列への代入（第1ラウンドの Case 1 の再確認）
UPDATE r2_t SET v = v + 1 WHERE id = 1;
INSERT INTO r2_t (id, v) VALUES (2, 40000);
SELECT id, v FROM r2_t ORDER BY id;

-- 4. INTEGER と BIGINT のオーバーフロー
SELECT 2147483647 + 1 AS int_overflow;
SELECT 2147483647::int * 2 AS int_mul;
SELECT (-2147483648)::int / (-1) AS int_div;
SELECT 9223372036854775807 + 1 AS bigint_overflow;
SELECT 9223372036854775807::bigint * 2 AS bigint_mul;
SELECT sum(x) AS sum_int, pg_typeof(sum(x)) AS sum_type FROM (VALUES (2147483647), (1)) AS t(x);
SELECT abs((-2147483648)::int) AS abs_min_int;

-- 5. CHAR(n)（公式: VARCHAR として保存し、空白で埋めない）
SELECT 'a'::char(3) = 'a  ' AS eq_padded, 'a'::char(3) = 'a' AS eq_plain, 'a '::varchar = 'a' AS varchar_trailing;
SELECT length('a'::char(3)) AS len, octet_length('a'::char(3)) AS octets, 'a'::char(3) || 'b' AS concat;
SELECT '[' || c || ']' AS c_bracket, length(c) AS c_len, c = 'a  ' AS c_eq_padded, c = vc AS c_eq_vc FROM r2_t WHERE id = 1;
SELECT pg_typeof(c) AS c_type, pg_typeof('a'::char(3)) AS lit_type FROM r2_t WHERE id = 1;
SELECT 'abcd'::char(3) AS truncated_cast;
INSERT INTO r2_t (id, c) VALUES (3, 'abcd');
INSERT INTO r2_t (id, c) VALUES (4, 'ab ');
SELECT id, '[' || c || ']' AS c_bracket FROM r2_t WHERE id IN (3, 4) ORDER BY id;

-- 6. REAL（公式: DOUBLE PRECISION として保存）
SELECT r, d, r = d AS r_eq_d, r = 0.1 AS r_eq_lit, r::numeric AS r_numeric FROM r2_t WHERE id = 1;
SELECT pg_typeof(r) AS r_type, pg_typeof(r + 1) AS r_plus_type FROM r2_t WHERE id = 1;
SELECT 0.1::real AS real_lit, 16777217::real AS real_big, 1e39::real AS real_over;
SELECT 0.1::real + 0.2::real AS real_sum, 0.1::float8 + 0.2::float8 AS double_sum;

DROP TABLE r2_t;
