-- timestamptz を文字列にしたときのタイムゾーン
-- （P1Jdbc で、Asia/Tokyo のセッションの t::text が TiDB では「2026-12-03 12:00:00」になった。PostgreSQL は「2026-12-03 21:00:00+09」）
-- 値は 2026-12-03 12:00 UTC（東京の 21:00）。文字列にする経路ごとに比べる
DROP TABLE IF EXISTS r2_tzt;
CREATE TABLE r2_tzt (id INT PRIMARY KEY, t TIMESTAMPTZ);
INSERT INTO r2_tzt VALUES (1, '2026-12-03 12:00:00+00');
SET TIME ZONE 'Asia/Tokyo';
-- 1. 列そのもの（psql が受け取る文字列）
SELECT t FROM r2_tzt;
-- 2. 文字列へのキャストと連結
SELECT t::text AS cast_text, CAST(t AS varchar) AS cast_varchar FROM r2_tzt;
SELECT 'at ' || t AS concat_op, concat('at ', t) AS concat_fn, format('%s', t) AS format_fn FROM r2_tzt;
-- 3. to_char
SELECT to_char(t, 'YYYY-MM-DD HH24:MI:SS') AS to_char_t FROM r2_tzt;
-- 4. JSON にする
SELECT to_json(t) AS to_json_t, json_build_object('t', t) AS json_obj FROM r2_tzt;
SELECT row_to_json(r) AS row_json FROM r2_tzt AS r;
SELECT json_agg(t) AS json_agg_t FROM r2_tzt;
SELECT jsonb_build_object('t', t) AS jsonb_obj FROM r2_tzt;
-- 5. 文字列を timestamptz に戻す（往復）
SELECT t::text::timestamptz = t AS roundtrip_eq, t::text::timestamptz AS roundtrip FROM r2_tzt;
-- 6. 別のタイムゾーン
SET TIME ZONE 'America/New_York';
SELECT t, t::text AS cast_text, to_char(t, 'YYYY-MM-DD HH24:MI:SS') AS to_char_t, to_json(t) AS to_json_t FROM r2_tzt;
RESET TIME ZONE;
DROP TABLE r2_tzt;
