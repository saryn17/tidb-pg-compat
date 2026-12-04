-- 第3ラウンド（監査 M-07 の 3）。タイムゾーンなしの timestamp 列の DEFAULT CURRENT_TIMESTAMP を、psql の Asia/Tokyo のセッションで入れる
-- 表の定義は java/R3TzJdbc.java の r3_ts と同じ
-- 現在時刻そのものは実行のたびに変わるので出さない。東京の壁時計との差を分で出す
-- 東京の壁時計は、now() の絶対時刻（エポック秒）に 32400 秒を足して作る。extract(epoch FROM timestamp) は、タイムゾーンなしの値を UTC の時刻として数える
DROP TABLE IF EXISTS r3_ts;
CREATE TABLE r3_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ldt TIMESTAMP
);
SHOW TimeZone;
SET TIME ZONE 'Asia/Tokyo';
SHOW TimeZone;
INSERT INTO r3_ts (id) VALUES (1);
SELECT
  round((extract(epoch FROM created_at) - (extract(epoch FROM now()) + 32400)) / 60)::int AS created_at_min,
  round((extract(epoch FROM now()::timestamp) - (extract(epoch FROM now()) + 32400)) / 60)::int AS now_ts_min,
  round((extract(epoch FROM LOCALTIMESTAMP) - (extract(epoch FROM now()) + 32400)) / 60)::int AS localtimestamp_min,
  round((extract(epoch FROM (now() AT TIME ZONE 'Asia/Tokyo')) - (extract(epoch FROM now()) + 32400)) / 60)::int AS at_time_zone_min
FROM r3_ts WHERE id = 1;
DROP TABLE r3_ts;
