-- オフセットの無い日時の文字列を timestamptz にするとき、セッションのタイムゾーンで解釈されるか
-- （r2_p1_datetime で、Asia/Tokyo のセッションの '2026-12-03 12:00:00'::timestamptz が TiDB では 21:00+09 になった）
-- 列へ入る経路ごとに、入った時刻を UTC のエポック秒で比べる。PostgreSQL では、オフセットの無い入力はセッションのタイムゾーンの時刻になる
DROP TABLE IF EXISTS r2_tz;
CREATE TABLE r2_tz (k TEXT PRIMARY KEY, t TIMESTAMPTZ, ts TIMESTAMP);
SET TIME ZONE 'Asia/Tokyo';
SHOW TimeZone;
-- 1. 式
SELECT '2026-12-03 12:00:00'::timestamptz AS naive_literal,
       '2026-12-03 12:00:00+09'::timestamptz AS with_offset,
       '2026-12-03 12:00:00'::timestamp::timestamptz AS via_timestamp,
       '2026-12-03'::date::timestamptz AS via_date;
-- 2. 列へ入れる
INSERT INTO r2_tz (k, t) VALUES ('naive', '2026-12-03 12:00:00');
INSERT INTO r2_tz (k, t) VALUES ('offset+09', '2026-12-03 12:00:00+09');
INSERT INTO r2_tz (k, t) VALUES ('via_timestamp', '2026-12-03 12:00:00'::timestamp);
INSERT INTO r2_tz (k, t, ts) VALUES ('ts_column', NULL, '2026-12-03 12:00:00');
UPDATE r2_tz SET t = ts WHERE k = 'ts_column';
PREPARE r2_tz_ins(text, timestamptz) AS INSERT INTO r2_tz (k, t) VALUES ($1, $2);
EXECUTE r2_tz_ins('prepared', '2026-12-03 12:00:00');
DEALLOCATE r2_tz_ins;
-- 3. 入った時刻（UTC のエポック秒。東京の 12:00 は 1796266800、UTC の 12:00 は 1796299200）
SELECT k, t, extract(epoch FROM t) AS epoch_utc FROM r2_tz ORDER BY k;
SET TIME ZONE 'UTC';
SELECT k, t FROM r2_tz ORDER BY k;
-- 4. 条件で探す（東京の 12:00 として入れた行が見つかるか）
SET TIME ZONE 'Asia/Tokyo';
SELECT k FROM r2_tz WHERE t = '2026-12-03 12:00:00' ORDER BY k;
SELECT k FROM r2_tz WHERE t = '2026-12-03 12:00:00+09' ORDER BY k;
-- 5. 別のタイムゾーン（ずれる幅がオフセットと同じか）
SET TIME ZONE 'America/New_York';
SELECT '2026-12-03 12:00:00'::timestamptz AS ny_naive, extract(epoch FROM '2026-12-03 12:00:00'::timestamptz) AS ny_epoch;
RESET TIME ZONE;
DROP TABLE r2_tz;
