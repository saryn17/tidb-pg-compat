-- ENUM の深掘り（指示書 3.3）。宣言順は low < medium < high。ラベルの文字列順は high < low < medium
DROP TABLE IF EXISTS r2_e;
DROP TYPE IF EXISTS r2_prio;
CREATE TYPE r2_prio AS ENUM ('low', 'medium', 'high');
CREATE TABLE r2_e (id INT PRIMARY KEY, p r2_prio);
INSERT INTO r2_e VALUES (1, 'high'), (2, 'low'), (3, 'medium'), (4, NULL);

-- 1. 比較演算子
SELECT id, p FROM r2_e WHERE p >= 'medium' ORDER BY id;
SELECT id, p FROM r2_e WHERE p > 'low' ORDER BY id;
SELECT id, p FROM r2_e WHERE p < 'high' ORDER BY id;
SELECT id, p FROM r2_e WHERE p BETWEEN 'low' AND 'medium' ORDER BY id;
SELECT id, p FROM r2_e WHERE p IN ('medium', 'high') ORDER BY id;
SELECT id, p FROM r2_e WHERE p <> 'low' ORDER BY id;
SELECT 'high'::r2_prio > 'low'::r2_prio AS high_gt_low, 'medium'::r2_prio < 'high'::r2_prio AS medium_lt_high;

-- 2. 並べ替えと集計
SELECT id, p FROM r2_e ORDER BY p, id;
SELECT id, p FROM r2_e ORDER BY p DESC NULLS LAST, id;
SELECT min(p) AS min_p, max(p) AS max_p FROM r2_e;
SELECT greatest('low'::r2_prio, 'high'::r2_prio) AS g, least('low'::r2_prio, 'high'::r2_prio) AS l;

-- 3. インデックスを張った後の並べ替えと範囲検索
CREATE INDEX r2_e_p ON r2_e (p);
SELECT id, p FROM r2_e ORDER BY p, id;
SELECT id, p FROM r2_e WHERE p >= 'medium' ORDER BY id;
SELECT id, p FROM r2_e WHERE p BETWEEN 'low' AND 'medium' ORDER BY id;
-- 索引を使わせる（PostgreSQL の設定。TiDB で効くかは分からない）
SET enable_seqscan = off;
SELECT id, p FROM r2_e WHERE p >= 'medium' ORDER BY p, id;
SELECT id, p FROM r2_e ORDER BY p, id;
RESET enable_seqscan;

-- 4. ENUM の関数
SELECT enum_range(NULL::r2_prio) AS all_values;
SELECT enum_first(NULL::r2_prio) AS first_value, enum_last(NULL::r2_prio) AS last_value;
SELECT enum_range('low'::r2_prio, 'medium'::r2_prio) AS low_to_medium;

-- 5. テキストにキャストした比較（両方とも文字列の順になるはず）
SELECT id, p FROM r2_e WHERE p::text >= 'medium' ORDER BY id;
SELECT id, p::text AS p_text FROM r2_e WHERE p IS NOT NULL ORDER BY p::text;

-- 6. ALTER TYPE ... ADD VALUE（BEFORE、AFTER、末尾）
ALTER TYPE r2_prio ADD VALUE 'urgent' AFTER 'high';
ALTER TYPE r2_prio ADD VALUE 'none' BEFORE 'low';
ALTER TYPE r2_prio ADD VALUE 'normal' AFTER 'low';
SELECT enum_range(NULL::r2_prio) AS all_values;
SELECT enumlabel, enumsortorder FROM pg_enum
 WHERE enumtypid = (SELECT oid FROM pg_type WHERE typname = 'r2_prio') ORDER BY enumsortorder;
INSERT INTO r2_e VALUES (5, 'urgent'), (6, 'none'), (7, 'normal');
SELECT id, p FROM r2_e ORDER BY p, id;
SELECT id, p FROM r2_e WHERE p > 'high' ORDER BY id;
SELECT id, p FROM r2_e WHERE p < 'medium' ORDER BY id;

-- 7. 宣言に無い値
INSERT INTO r2_e VALUES (8, 'unknown');

DROP TABLE r2_e;
DROP TYPE r2_prio;
