-- 第6ラウンド。セッションの TimeZone を UTC にして、r2_probe_tz.sql（No. 2）、r2_probe_tztext.sql（No. 6）、r3_ts_psql.sql（No. 45）と同じ確認をする
-- 1〜4 は r2_probe_tz.sql の 1〜4 と同じ文（SET TIME ZONE の値だけが違う）。5 は r2_probe_tztext.sql の 1〜5 と同じ文。6 は r3_ts_psql.sql と同じ表の定義
-- エポック秒: UTC の 12:00 は 1796299200、東京の 12:00 は 1796266800
DROP TABLE IF EXISTS r6_tz;
DROP TABLE IF EXISTS r6_tzt;
DROP TABLE IF EXISTS r6_ts;
CREATE TABLE r6_tz (k TEXT PRIMARY KEY, t TIMESTAMPTZ, ts TIMESTAMP);
SET TIME ZONE 'UTC';
SHOW TimeZone;
-- 1. 式
SELECT '2026-12-03 12:00:00'::timestamptz AS naive_literal,
       '2026-12-03 12:00:00+09'::timestamptz AS with_offset,
       '2026-12-03 12:00:00'::timestamp::timestamptz AS via_timestamp,
       '2026-12-03'::date::timestamptz AS via_date;
-- 2. 列へ入れる
INSERT INTO r6_tz (k, t) VALUES ('naive', '2026-12-03 12:00:00');
INSERT INTO r6_tz (k, t) VALUES ('offset+09', '2026-12-03 12:00:00+09');
INSERT INTO r6_tz (k, t) VALUES ('via_timestamp', '2026-12-03 12:00:00'::timestamp);
INSERT INTO r6_tz (k, t, ts) VALUES ('ts_column', NULL, '2026-12-03 12:00:00');
UPDATE r6_tz SET t = ts WHERE k = 'ts_column';
PREPARE r6_tz_ins(text, timestamptz) AS INSERT INTO r6_tz (k, t) VALUES ($1, $2);
EXECUTE r6_tz_ins('prepared', '2026-12-03 12:00:00');
DEALLOCATE r6_tz_ins;
-- 3. 入った時刻（UTC のエポック秒）
SELECT k, t, extract(epoch FROM t) AS epoch_utc FROM r6_tz ORDER BY k;
-- 4. 条件で探す（UTC の 12:00 として入れた行が見つかるか）
SELECT k FROM r6_tz WHERE t = '2026-12-03 12:00:00' ORDER BY k;
SELECT k FROM r6_tz WHERE t = '2026-12-03 12:00:00+00' ORDER BY k;
-- 5. timestamptz を文字列にする。値は 2026-12-03 12:00 UTC
CREATE TABLE r6_tzt (id INT PRIMARY KEY, t TIMESTAMPTZ);
INSERT INTO r6_tzt VALUES (1, '2026-12-03 12:00:00+00');
SELECT t FROM r6_tzt;
SELECT t::text AS cast_text, CAST(t AS varchar) AS cast_varchar FROM r6_tzt;
SELECT 'at ' || t AS concat_op, concat('at ', t) AS concat_fn, format('%s', t) AS format_fn FROM r6_tzt;
SELECT to_char(t, 'YYYY-MM-DD HH24:MI:SS') AS to_char_t FROM r6_tzt;
SELECT to_json(t) AS to_json_t, json_build_object('t', t) AS json_obj FROM r6_tzt;
SELECT row_to_json(r) AS row_json FROM r6_tzt AS r;
SELECT json_agg(t) AS json_agg_t FROM r6_tzt;
SELECT jsonb_build_object('t', t) AS jsonb_obj FROM r6_tzt;
SELECT t::text::timestamptz = t AS roundtrip_eq, t::text::timestamptz AS roundtrip FROM r6_tzt;
-- 6. タイムゾーンなしの timestamp 列の DEFAULT CURRENT_TIMESTAMP と、now()::timestamp
-- 現在時刻そのものは実行のたびに変わるので出さない。UTC の壁時計（now() のエポック秒）との差を分で出す
-- extract(epoch FROM timestamp) は、タイムゾーンなしの値を UTC の時刻として数える
CREATE TABLE r6_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ldt TIMESTAMP
);
INSERT INTO r6_ts (id) VALUES (1);
SELECT
  round((extract(epoch FROM created_at) - extract(epoch FROM now())) / 60)::int AS created_at_min,
  round((extract(epoch FROM now()::timestamp) - extract(epoch FROM now())) / 60)::int AS now_ts_min,
  round((extract(epoch FROM LOCALTIMESTAMP) - extract(epoch FROM now())) / 60)::int AS localtimestamp_min
FROM r6_ts WHERE id = 1;
DROP TABLE r6_ts;
DROP TABLE r6_tzt;
DROP TABLE r6_tz;
