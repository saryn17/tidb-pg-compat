-- 括弧なしで呼べる SQL 標準の関数。Flyway 12.11.0 は起動時に SELECT CURRENT_USER と SELECT current_schema を送る
-- （results/tools/flyway-database-postgresql-12.11.0_javap.txt）。TiDB では Flyway が current_schema で止まった
SELECT current_schema;
SELECT current_schema();
SELECT current_schemas(false);
SELECT CURRENT_USER;
SELECT current_user;
SELECT session_user;
SELECT current_role;
SELECT user;
SELECT current_catalog;
SELECT current_database();
SELECT current_date IS NOT NULL AS has_date;
SELECT current_time IS NOT NULL AS has_time;
SELECT current_timestamp IS NOT NULL AS has_ts;
SELECT localtime IS NOT NULL AS has_localtime;
SELECT localtimestamp IS NOT NULL AS has_localts;
SHOW search_path;
SELECT current_setting('search_path');
