-- pg_dump で取り出すテーブル（harness/run_dump.py が使う）。型は組み込みのものだけにする
-- （-t で絞ると ENUM などの型は出力に入らず、戻す側で失敗するため）
DROP VIEW IF EXISTS r2_dump_view;
DROP TABLE IF EXISTS r2_dump_child;
DROP TABLE IF EXISTS r2_dump;
CREATE TABLE r2_dump (
  id SERIAL PRIMARY KEY,
  name VARCHAR(50) NOT NULL UNIQUE,
  qty SMALLINT NOT NULL DEFAULT 0 CHECK (qty >= 0),
  price NUMERIC(10,2),
  created_at TIMESTAMPTZ NOT NULL DEFAULT '2026-12-03 12:00:00+00'
);
CREATE INDEX r2_dump_price ON r2_dump (price);
CREATE TABLE r2_dump_child (id INT PRIMARY KEY, dump_id INT REFERENCES r2_dump (id));
CREATE VIEW r2_dump_view AS SELECT id, name FROM r2_dump WHERE qty > 0;
INSERT INTO r2_dump (name, qty, price) VALUES ('apple', 3, 120.00), ('banana', 0, 98.50), ('it''s "quoted"', 1, NULL);
INSERT INTO r2_dump_child VALUES (1, 1), (2, 3);
SELECT count(*) AS rows_in_r2_dump FROM r2_dump;
