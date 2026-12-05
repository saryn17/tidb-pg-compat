-- Round 5, after the scenarios: drop the tables that the scenarios made on Aurora DSQL, then list what is left.
DROP TABLE IF EXISTS t_lock;
DROP TABLE IF EXISTS accounts;
DROP TABLE IF EXISTS r2_items;
SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY 1;
