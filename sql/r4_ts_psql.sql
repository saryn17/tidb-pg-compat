-- 第4ラウンド。timestamp（タイムゾーンなし）の列の3つの DEFAULT を、psql の2つのセッション設定で入れる
-- 表の定義は java/R4TzDefaults.java の r4_ts と同じ
-- 1行目は何も設定しないセッション（TimeZone はサーバーの既定のまま）、2行目は SET TIME ZONE 'Asia/Tokyo' の後に入れる
-- 現在時刻そのものは実行のたびに変わるので出さない。東京の壁時計との差を分で出す
-- 東京の壁時計は、now() の絶対時刻（エポック秒）に 32400 秒を足して作る。extract(epoch FROM timestamp) は、タイムゾーンなしの値を UTC の時刻として数える
DROP TABLE IF EXISTS r4_ts;
CREATE TABLE r4_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  c_local    TIMESTAMP NOT NULL DEFAULT LOCALTIMESTAMP,
  c_at_tz    TIMESTAMP NOT NULL DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')
);
SHOW TimeZone;
INSERT INTO r4_ts (id) VALUES (1);
SET TIME ZONE 'Asia/Tokyo';
SHOW TimeZone;
INSERT INTO r4_ts (id) VALUES (2);
SELECT
  id,
  round((extract(epoch FROM created_at) - (extract(epoch FROM now()) + 32400)) / 60)::int AS created_at_min,
  round((extract(epoch FROM c_local) - (extract(epoch FROM now()) + 32400)) / 60)::int AS c_local_min,
  round((extract(epoch FROM c_at_tz) - (extract(epoch FROM now()) + 32400)) / 60)::int AS c_at_tz_min
FROM r4_ts ORDER BY id;
DROP TABLE r4_ts;
