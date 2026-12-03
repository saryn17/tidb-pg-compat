-- 文単位トリガー（FOR EACH STATEMENT）が文ごとに1回動くか。公式は「受け付けるが行単位の意味で実行される」と書く
-- r2_ddl.sql の 12 では、3行の INSERT で1回だった。UPDATE、0行の DELETE、INSERT ... SELECT、BEFORE でも確かめる
DROP TABLE IF EXISTS r2_pt;
DROP TABLE IF EXISTS r2_pt_log;
CREATE TABLE r2_pt (id INT PRIMARY KEY, v INT);
CREATE TABLE r2_pt_log (seq SERIAL PRIMARY KEY, kind TEXT, op TEXT);
CREATE OR REPLACE FUNCTION r2_pt_stmt() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO r2_pt_log (kind, op) VALUES ('statement ' || TG_WHEN, TG_OP);
  RETURN NULL;
END $$;
CREATE OR REPLACE FUNCTION r2_pt_row() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO r2_pt_log (kind, op) VALUES ('row', TG_OP);
  RETURN NULL;
END $$;
CREATE TRIGGER r2_pt_bs BEFORE INSERT OR UPDATE OR DELETE ON r2_pt FOR EACH STATEMENT EXECUTE FUNCTION r2_pt_stmt();
CREATE TRIGGER r2_pt_as AFTER INSERT OR UPDATE OR DELETE ON r2_pt FOR EACH STATEMENT EXECUTE FUNCTION r2_pt_stmt();
CREATE TRIGGER r2_pt_ar AFTER INSERT OR UPDATE OR DELETE ON r2_pt FOR EACH ROW EXECUTE FUNCTION r2_pt_row();

-- 1. 3行の INSERT ... SELECT
INSERT INTO r2_pt SELECT g, 0 FROM generate_series(1, 3) AS g;
SELECT kind, op, count(*) FROM r2_pt_log GROUP BY kind, op ORDER BY kind, op;
DELETE FROM r2_pt_log;

-- 2. 3行の UPDATE
UPDATE r2_pt SET v = v + 1;
SELECT kind, op, count(*) FROM r2_pt_log GROUP BY kind, op ORDER BY kind, op;
DELETE FROM r2_pt_log;

-- 3. 0行の DELETE（PostgreSQL は文単位トリガーを1回動かす）
DELETE FROM r2_pt WHERE id = 99;
SELECT kind, op, count(*) FROM r2_pt_log GROUP BY kind, op ORDER BY kind, op;
DELETE FROM r2_pt_log;

-- 4. 3行の DELETE
DELETE FROM r2_pt;
SELECT kind, op, count(*) FROM r2_pt_log GROUP BY kind, op ORDER BY kind, op;
