-- 日時（指示書 5.6）。時刻そのものは毎回変わるので、比べた結果だけを出す
DROP TABLE IF EXISTS r2_dt;
CREATE TABLE r2_dt (k TEXT PRIMARY KEY, t TIMESTAMPTZ, c TIMESTAMPTZ, s TIMESTAMPTZ);

-- 1. now() はトランザクションの中で一定か（間にクライアント側で 2 秒待つ）
BEGIN;
INSERT INTO r2_dt VALUES ('first', now(), clock_timestamp(), statement_timestamp());
\! sleep 2
INSERT INTO r2_dt VALUES ('second', now(), clock_timestamp(), statement_timestamp());
COMMIT;
SELECT b.t = a.t AS now_unchanged,
       b.c - a.c >= INTERVAL '2 seconds' AS clock_moved,
       b.s - a.s >= INTERVAL '2 seconds' AS statement_ts_moved
  FROM r2_dt a, r2_dt b WHERE a.k = 'first' AND b.k = 'second';
SELECT now() = transaction_timestamp() AS now_is_tx_ts, current_timestamp = now() AS current_ts_is_now;

-- 2. timestamptz とタイムゾーン
SHOW TimeZone;
SET TIME ZONE 'UTC';
SELECT '2026-12-03 12:00:00+09'::timestamptz AS shown_in_utc;
SET TIME ZONE 'Asia/Tokyo';
SHOW TimeZone;
SELECT '2026-12-03 12:00:00+00'::timestamptz AS shown_in_tokyo, '2026-12-03 12:00:00'::timestamptz AS input_without_offset;
INSERT INTO r2_dt (k, t) VALUES ('tz', '2026-12-03 12:00:00+00');
SELECT k, t FROM r2_dt WHERE k = 'tz';
SET TIME ZONE 'UTC';
SELECT k, t FROM r2_dt WHERE k = 'tz';
SELECT extract(epoch FROM '2026-12-03 12:00:00+00'::timestamptz) AS epoch;
SELECT '2026-12-03 12:00:00'::timestamp AT TIME ZONE 'Asia/Tokyo' AS tokyo_wall_to_tstz;
SELECT '2026-12-03 12:00:00+00'::timestamptz AT TIME ZONE 'Asia/Tokyo' AS tstz_to_tokyo_wall;
SELECT '2026-03-08 02:30:00'::timestamp AT TIME ZONE 'America/New_York' AS dst_gap;
SET TIME ZONE 'Asia/Tokyo';
SELECT '2026-12-03'::date::timestamptz AS date_to_tstz;
RESET TIME ZONE;

-- 3. 月末の計算
SELECT DATE '2026-01-31' + INTERVAL '1 month' AS jan31_plus_1m,
       DATE '2026-01-31' + INTERVAL '1 month' + INTERVAL '1 month' AS plus_1m_twice,
       DATE '2026-01-31' + INTERVAL '2 months' AS plus_2m,
       DATE '2024-02-29' + INTERVAL '1 year' AS leap_plus_1y,
       DATE '2026-03-31' - INTERVAL '1 month' AS mar31_minus_1m;
SELECT pg_typeof(DATE '2026-01-31' + INTERVAL '1 month') AS date_plus_interval_type;
SELECT DATE '2026-03-01' - DATE '2026-02-01' AS feb_days, pg_typeof(DATE '2026-03-01' - DATE '2026-02-01') AS date_minus_type;
SELECT DATE '2026-12-03' + 1 AS date_plus_int;
SELECT date_trunc('month', DATE '2026-02-15') + INTERVAL '1 month' - INTERVAL '1 day' AS feb_end;
SELECT age(DATE '2026-03-31', DATE '2026-01-31') AS age_months, age(TIMESTAMP '2026-03-01', TIMESTAMP '2026-01-31') AS age_days;

-- 4. to_char の書式
SELECT to_char(TIMESTAMP '2026-12-03 09:05:07.123', 'YYYY-MM-DD HH24:MI:SS.MS') AS f1,
       to_char(TIMESTAMP '2026-12-03 21:05:07', 'YYYY/MM/DD HH12:MI AM') AS f2,
       to_char(TIMESTAMP '2026-12-03 09:05:07', 'Day, DD Mon YYYY') AS f3,
       to_char(TIMESTAMP '2026-12-03', 'FMMonth FMDD') AS f4,
       to_char(TIMESTAMP '2026-12-03', 'IYYY-IW-ID DDD Q') AS f5;
SELECT to_char(1234567.891, 'FM9,999,999.00') AS n1, to_char(-5, '000') AS n2, to_char(0.5, '0.0') AS n3, to_char(1234.5, '9G999D9') AS n4;
SELECT to_date('2026-02-30', 'YYYY-MM-DD') AS bad_date;
SELECT to_timestamp('2026-12-03 09:05', 'YYYY-MM-DD HH24:MI') AS parsed;

-- 5. 精度と特殊な値
SELECT '2026-12-03 12:00:00.1234567'::timestamp AS seven_digits, '2026-12-03 24:00:00'::timestamp AS hour_24;
SELECT 'infinity'::timestamp AS inf, '-infinity'::date AS neg_inf;
SELECT INTERVAL '1 day 2 hours' * 2 AS doubled, INTERVAL '90 minutes' AS ninety, justify_hours(INTERVAL '27 hours') AS justified;

DROP TABLE r2_dt;
