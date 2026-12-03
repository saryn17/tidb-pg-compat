-- 1セッションで確かめるもの: アドバイザリーロックの関数、LISTEN/NOTIFY、READ ONLY、タイムアウト（指示書 5.3、5.8）
-- 2セッションでの排他は harness/scenarios.py の p1-adv-session と p1-adv-xact、lock_timeout は p1-lock-timeout

-- 1. アドバイザリーロックの関数
SELECT pg_try_advisory_lock(42) AS try_lock;
SELECT pg_advisory_unlock(42) AS unlock;
SELECT pg_advisory_unlock(42) AS unlock_again;
SELECT pg_advisory_lock(42);
SELECT pg_advisory_unlock_all();
SELECT pg_try_advisory_lock(1, 2) AS try_lock_two_keys;
SELECT pg_advisory_unlock(1, 2) AS unlock_two_keys;
SELECT pg_try_advisory_lock_shared(42) AS try_shared;
SELECT pg_advisory_unlock_shared(42) AS unlock_shared;
BEGIN;
SELECT pg_advisory_xact_lock(43);
SELECT pg_try_advisory_xact_lock(44) AS try_xact_lock;
SELECT count(*) AS advisory_locks_held FROM pg_locks WHERE locktype = 'advisory' AND pid = pg_backend_pid();
COMMIT;
SELECT count(*) AS advisory_locks_after_commit FROM pg_locks WHERE locktype = 'advisory' AND pid = pg_backend_pid();

-- 2. LISTEN と NOTIFY（同じセッションで受け取る。psql は受け取った通知を次の文の後に表示する）
LISTEN r2_chan;
NOTIFY r2_chan, 'hello';
SELECT 1 AS after_notify;
SELECT pg_notify('r2_chan', 'hello2');
SELECT 1 AS after_pg_notify;
UNLISTEN r2_chan;
NOTIFY r2_chan, 'not received';
SELECT 1 AS after_unlisten;

-- 3. READ ONLY
DROP TABLE IF EXISTS r2_ro;
CREATE TABLE r2_ro (id INT PRIMARY KEY);
BEGIN READ ONLY;
SELECT count(*) AS rows_in_read_only FROM r2_ro;
INSERT INTO r2_ro VALUES (1);
ROLLBACK;
BEGIN READ ONLY;
CREATE TABLE r2_ro2 (id INT);
ROLLBACK;
BEGIN;
SET TRANSACTION READ ONLY;
UPDATE r2_ro SET id = 2;
ROLLBACK;
SET default_transaction_read_only = on;
INSERT INTO r2_ro VALUES (3);
SHOW transaction_read_only;
RESET default_transaction_read_only;
INSERT INTO r2_ro VALUES (4);
SELECT id FROM r2_ro ORDER BY id;
DROP TABLE r2_ro;
DROP TABLE IF EXISTS r2_ro2;

-- 4. タイムアウトの設定
SHOW statement_timeout;
SHOW lock_timeout;
SHOW idle_in_transaction_session_timeout;
SET statement_timeout = '1s';
SELECT pg_sleep(3);
RESET statement_timeout;
SELECT pg_sleep(0.1);

-- 5. idle_in_transaction_session_timeout（PostgreSQL はセッションを切る。psql はそこで終わるので最後に置く）
SET idle_in_transaction_session_timeout = '1s';
BEGIN;
SELECT 1 AS in_transaction;
\! sleep 3
SELECT 2 AS after_idle;
ROLLBACK;
