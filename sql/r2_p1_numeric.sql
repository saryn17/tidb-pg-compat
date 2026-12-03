-- 数値の意味（指示書 5.5）
-- 1. 0 による割り算（PostgreSQL は 22012。MySQL 系は NULL を返す）
SELECT 1 / 0 AS int_div0;
SELECT 1.0 / 0 AS numeric_div0;
SELECT 1::float8 / 0 AS float_div0;
SELECT 5 % 0 AS mod0;

-- 2. 整数の割り算と剰余
SELECT 5 / 2 AS int_div, -5 / 2 AS neg_int_div, 5 % 3 AS mod, -5 % 3 AS neg_mod, pg_typeof(5 / 2) AS int_div_type;
SELECT 5.0 / 2 AS numeric_div, 5 / 2.0 AS numeric_div2, 5::float8 / 2 AS float_div;
SELECT div(5, 2) AS div_fn, div(-5, 2) AS div_neg, mod(-5, 3) AS mod_fn;

-- 3. 丸め
SELECT round(2.5) AS r_2_5, round(-2.5) AS r_m2_5, round(3.5) AS r_3_5, round(0.5) AS r_0_5;
SELECT round(2.5::float8) AS f_2_5, round(-2.5::float8) AS f_m2_5, round(3.5::float8) AS f_3_5, round(0.5::float8) AS f_0_5;
SELECT round(2.345, 2) AS r2_345, round(-2.345, 2) AS rm2_345, round(1234.5, -1) AS r_tens, round(1235, -1) AS r_tens_int;
SELECT pg_typeof(round(2.5)) AS t_round_num, pg_typeof(round(2.5::float8)) AS t_round_float, pg_typeof(round(2.345, 2)) AS t_round_n;
SELECT trunc(2.7) AS t1, trunc(-2.7) AS t2, trunc(2.345, 2) AS t3, ceil(-2.5) AS c1, floor(-2.5) AS f1;
SELECT 2.5::int AS num_to_int, (-2.5)::int AS neg_num_to_int, 3.5::int AS num_to_int2, 2.5::float8::int AS float_to_int, 3.5::float8::int AS float_to_int2;

-- 4. NUMERIC の桁とスケール
SELECT 1::numeric / 3 AS one_third, 10::numeric(10,2) / 3 AS div_scale, 1.10::numeric(5,2) * 1.1 AS mul_scale;
SELECT 0.1 + 0.2 AS num_sum, 0.1 + 0.2 = 0.3 AS num_exact, 0.1::float8 + 0.2::float8 = 0.3::float8 AS float_exact;
SELECT 123.456::numeric(5,2) AS cast_rounds, 123.455::numeric(5,2) AS cast_half;
SELECT 12345.6::numeric(5,2) AS cast_overflow;
SELECT 1e20::numeric * 1e20 AS big_mul, sqrt(2::numeric) AS sqrt2;
SELECT 'NaN'::numeric AS nan, 'Infinity'::float8 AS inf;

-- 5. 税込金額（税率 10%）
DROP TABLE IF EXISTS r2_price;
CREATE TABLE r2_price (id INT PRIMARY KEY, price NUMERIC(10,0));
INSERT INTO r2_price VALUES (1, 198), (2, 1980), (3, 105), (4, 15), (5, 5);
SELECT id, price, price * 1.10 AS with_tax, round(price * 1.10) AS rounded, trunc(price * 1.10) AS truncated,
       floor(price * 1.1) AS floored, ceil(price * 1.1) AS ceiled, (price * 1.1)::int AS cast_int
  FROM r2_price ORDER BY id;
SELECT id, price * 110 / 100 AS numeric_style, price::int * 110 / 100 AS int_style FROM r2_price ORDER BY id;
SELECT sum(round(price * 1.1)) AS sum_rounded, round(sum(price) * 1.1) AS rounded_sum FROM r2_price;

-- 6. 按分（1000 円を 3 人で分ける）
SELECT 1000 / 3 AS each_int, 1000 % 3 AS remainder, 1000::numeric / 3 AS each_numeric, round(1000::numeric / 3) * 3 AS total_after_round;
SELECT g, round(1000::numeric * g / 3) - round(1000::numeric * (g - 1) / 3) AS share FROM generate_series(1, 3) AS g ORDER BY g;

DROP TABLE r2_price;
