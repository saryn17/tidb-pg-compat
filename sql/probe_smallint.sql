-- Not in the brief. Case 1 follow-up: the TiDB docs say the SMALLINT range is not enforced,
-- but case1 rejected 32768 and -32769. Try other paths a value can reach the column by.
DROP TABLE IF EXISTS t_smallint2;
CREATE TABLE t_smallint2 (id INT PRIMARY KEY, v SMALLINT);
INSERT INTO t_smallint2 VALUES (1, 32767);
-- arithmetic on the stored value
UPDATE t_smallint2 SET v = v + 1 WHERE id = 1;
-- an INT-typed expression
INSERT INTO t_smallint2 VALUES (2, 32768::int);
-- INSERT ... SELECT
INSERT INTO t_smallint2 SELECT 3, 40000;
-- a text literal
INSERT INTO t_smallint2 VALUES (4, '32768');
-- a BIGINT-typed expression
INSERT INTO t_smallint2 VALUES (5, 2147483648::bigint);
-- COPY
COPY t_smallint2 (id, v) FROM STDIN;
6	32768
\.
-- casts and arithmetic without a table
SELECT 32768::smallint;
SELECT CAST(-32769 AS smallint);
SELECT 32767::smallint + 1::smallint;
SELECT id, v, pg_typeof(v) FROM t_smallint2 ORDER BY id;
