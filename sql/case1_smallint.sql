DROP TABLE IF EXISTS t_smallint;
CREATE TABLE t_smallint (v SMALLINT);
INSERT INTO t_smallint VALUES (32767);
INSERT INTO t_smallint VALUES (32768);
INSERT INTO t_smallint VALUES (-32769);
SELECT v FROM t_smallint ORDER BY v;
SELECT v, pg_typeof(v) FROM t_smallint;
SELECT column_name, data_type
FROM information_schema.columns
WHERE table_name = 't_smallint';
