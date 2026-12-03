SELECT pg_typeof(32768::smallint), pg_typeof(32767::smallint + 1::smallint);
INSERT INTO t_smallint2 VALUES (7, 32768::smallint);
INSERT INTO t_smallint2 SELECT 8, 32767::smallint + 1::smallint;
SELECT id, v, pg_typeof(v) FROM t_smallint2 ORDER BY id;
