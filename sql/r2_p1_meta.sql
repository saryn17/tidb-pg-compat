-- メタデータの細部（指示書 3.5）。JDBC の DatabaseMetaData は java/P1Jdbc.java、pg_dump は別に流す
\pset null '(null)'
DROP TABLE IF EXISTS r2_md_child;
DROP TABLE IF EXISTS r2_md;
DROP TYPE IF EXISTS r2_md_kind;
CREATE TYPE r2_md_kind AS ENUM ('a', 'b');
CREATE TABLE r2_md (
  id SERIAL PRIMARY KEY,
  ident INT GENERATED ALWAYS AS IDENTITY,
  s SMALLINT DEFAULT 1,
  c CHAR(3),
  vc VARCHAR(20) NOT NULL DEFAULT 'x',
  n NUMERIC(10,2),
  r REAL,
  t TIMESTAMPTZ DEFAULT now(),
  k r2_md_kind,
  j JSONB,
  b BYTEA
);
CREATE TABLE r2_md_child (id INT PRIMARY KEY, md_id INT REFERENCES r2_md (id) ON DELETE CASCADE);
CREATE INDEX r2_md_vc ON r2_md (vc);

-- 1. information_schema.columns
SELECT column_name, ordinal_position AS pos, data_type, udt_name, column_default, is_nullable, is_identity, identity_generation,
       character_maximum_length AS char_len, numeric_precision AS num_prec, numeric_scale AS num_scale, datetime_precision AS dt_prec
  FROM information_schema.columns WHERE table_schema = 'public' AND table_name = 'r2_md' ORDER BY ordinal_position;

-- 2. 制約とキー（NOT NULL の CHECK は除く。PostgreSQL 17 は内部番号入りの名前で毎回変わり、18 は列名から付ける）
SELECT constraint_name, constraint_type FROM information_schema.table_constraints
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') AND constraint_name NOT LIKE '%not\_null'
 ORDER BY table_name, constraint_type, constraint_name;
SELECT count(*) AS not_null_checks FROM information_schema.table_constraints
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') AND constraint_name LIKE '%not\_null';
SELECT constraint_name, table_name, column_name, ordinal_position FROM information_schema.key_column_usage
 WHERE table_schema = 'public' AND table_name IN ('r2_md', 'r2_md_child') ORDER BY table_name, constraint_name, ordinal_position;
SELECT constraint_name, unique_constraint_name, update_rule, delete_rule FROM information_schema.referential_constraints
 WHERE constraint_schema = 'public' AND constraint_name LIKE 'r2_md%' ORDER BY constraint_name;

-- 3. pg_catalog
SELECT a.attname, format_type(a.atttypid, a.atttypmod) AS formatted, a.attnotnull, a.attidentity
  FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace
 WHERE n.nspname = 'public' AND c.relname = 'r2_md' AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum;
SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = 'public' AND tablename = 'r2_md' ORDER BY indexname;
SELECT pg_get_serial_sequence('r2_md', 'id') AS serial_seq, pg_get_serial_sequence('r2_md', 'ident') AS identity_seq;
SELECT sequence_name, data_type, start_value, increment FROM information_schema.sequences
 WHERE sequence_schema = 'public' AND sequence_name LIKE 'r2_md%' ORDER BY sequence_name;

DROP TABLE r2_md_child;
DROP TABLE r2_md;
DROP TYPE r2_md_kind;
