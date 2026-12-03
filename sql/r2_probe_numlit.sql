-- 指数表記の数値リテラルと numeric の桁数
-- （r2_p1_types で TiDB の 1e39::real が「invalid input syntax for type NUMERIC: "1e39"」になり、
--   r2_p1_numeric で 1e20::numeric * 1e20 が「exceeds numeric capacity」になった。どこからそうなるかを見る）
-- 1. 指数表記のリテラル（PostgreSQL では numeric の定数）
SELECT 1e3 AS e3, 1.5e3 AS e3_frac, 1e-5 AS e_minus5, 1E10 AS e10_upper;
SELECT 1e38 AS e38;
SELECT 1e39 AS e39;
SELECT 1e100 AS e100;
SELECT pg_typeof(1e3) AS e3_type;
-- 2. 文字列から浮動小数点へ
SELECT '1e39'::float8 AS str_e39_float8, '1e39'::real AS str_e39_real;
SELECT 1e39::float8 AS lit_e39_float8;
-- 3. numeric の桁数（積の桁数: 1e18*1e18 は 37 桁、1e19*1e19 は 39 桁、1e32*1e32 は 65 桁）
SELECT 1e18::numeric * 1e18 AS digits37;
SELECT 1e19::numeric * 1e19 AS digits39;
SELECT 1e32::numeric * 1e32 AS digits65;
SELECT 12345678901234567890123456789012345678901234567890::numeric AS literal50;
SELECT length((10::numeric ^ 40)::text) AS pow40_len;
-- 4. 特殊な値
SELECT 'Infinity'::float8 AS inf, '-Infinity'::float8 AS neg_inf, 'NaN'::float8 AS nan_float8;
SELECT 'Infinity'::numeric AS inf_numeric;
-- 5. 桁数の境目（整数部の桁数を 1 桁ずつ増やす）
SELECT 1e29 AS e29;
SELECT 1e30 AS e30;
SELECT 1e31 AS e31;
SELECT 1e35 AS e35;
SELECT 1e36 AS e36;
SELECT 1e37 AS e37;
SELECT '1e38'::numeric AS str_e38;
SELECT 1e17::numeric * 1e17 AS digits35;
SELECT 1e17::numeric * 1e18 AS digits36;
-- 6. 小数部の桁数（PostgreSQL は numeric の割り算の結果を少なくとも 16 桁の有効数字で返し、入力の桁は丸めない）
SELECT 1::numeric / 3 AS one_third, 2::numeric / 3 AS two_thirds;
SELECT 0.1234567890123456789012345678901234567890::numeric AS frac40;
SELECT 0.12345678901234567890123456789012::numeric AS frac32;
SELECT 1::numeric / 3 * 3 AS third_times_3;
-- 7. 列に入れる（精度を指定しない NUMERIC 列と NUMERIC(40,0) 列）
DROP TABLE IF EXISTS r2_nl;
CREATE TABLE r2_nl (id INT PRIMARY KEY, n NUMERIC, n40 NUMERIC(40,0));
INSERT INTO r2_nl (id, n) VALUES (1, '1234567890123456789012345678901234567890');
INSERT INTO r2_nl (id, n40) VALUES (2, '1234567890123456789012345678901234567890');
INSERT INTO r2_nl (id, n) VALUES (3, '0.1234567890123456789012345678901234567890');
INSERT INTO r2_nl (id, n) VALUES (4, '123456789012345678901234567890');
SELECT id, n, n40 FROM r2_nl ORDER BY id;
DROP TABLE r2_nl;
-- 8. 整数部の境目と、有効桁数での丸め
SELECT '9999999999999999999999999999'::numeric AS nines28;
SELECT '99999999999999999999999999999'::numeric AS nines29;
SELECT '79228162514264337593543950335'::numeric AS max96;
SELECT '79228162514264337593543950336'::numeric AS max96_plus_1;
SELECT '1234567890.1234567890123456789012'::numeric AS sig32;
SELECT '123456789012345678.12345678901234'::numeric AS sig32b;
SELECT '1234567890.1234567890123456789012'::numeric = '1234567890.123456789012345678901'::numeric AS sig32_eq_sig31;
DROP TABLE IF EXISTS r2_nl2;
CREATE TABLE r2_nl2 (id INT PRIMARY KEY, n NUMERIC(38,20), m NUMERIC);
INSERT INTO r2_nl2 VALUES (1, '1234567890.12345678901234567890', '1234567890.12345678901234567890');
INSERT INTO r2_nl2 VALUES (2, '123456789012345678.12345678901234567890', '123456789012345678.12345678901234567890');
-- 送った文字列と、列の値を文字列にしたものを比べる（numeric 同士で比べると、右辺の定数も同じように丸められる）
SELECT id, n, m, n::text = sent AS n_text_is_sent, m::text = sent AS m_text_is_sent
  FROM r2_nl2 JOIN (VALUES (1, '1234567890.12345678901234567890'), (2, '123456789012345678.12345678901234567890')) AS s(sid, sent)
    ON id = sid ORDER BY id;
SELECT '123456789012345678.12345678901234567890'::numeric = '123456789012345678.12345678901'::numeric AS sent_eq_rounded;
DROP TABLE r2_nl2;
