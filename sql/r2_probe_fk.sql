-- 外部キーをいつ検査するか。r2_ddl.sql の 6 で、遅延指定の FK が COMMIT で検査された。遅延指定の無い FK でも同じかを切り分ける
-- 子テーブルを先に消す（親を先に消すと、参照の残った FK でカタログの問い合わせが壊れると公式にある）
DROP TABLE IF EXISTS r2_pf_child_plain;
DROP TABLE IF EXISTS r2_pf_child_imm;
DROP TABLE IF EXISTS r2_pf_child_def;
DROP TABLE IF EXISTS r2_pf_parent;
CREATE TABLE r2_pf_parent (id INT PRIMARY KEY);
CREATE TABLE r2_pf_child_plain (id INT PRIMARY KEY, parent_id INT REFERENCES r2_pf_parent (id));
CREATE TABLE r2_pf_child_imm (id INT PRIMARY KEY, parent_id INT REFERENCES r2_pf_parent (id) DEFERRABLE INITIALLY IMMEDIATE);
CREATE TABLE r2_pf_child_def (id INT PRIMARY KEY, parent_id INT REFERENCES r2_pf_parent (id) DEFERRABLE INITIALLY DEFERRED);
INSERT INTO r2_pf_parent VALUES (1);

-- 1. 遅延指定の無い FK: 親の無い子をトランザクションの中で入れる
BEGIN;
INSERT INTO r2_pf_child_plain VALUES (1, 99);
SELECT id, parent_id FROM r2_pf_child_plain ORDER BY id;
COMMIT;
SELECT id, parent_id FROM r2_pf_child_plain ORDER BY id;

-- 2. 遅延指定の無い FK: 子のある親をトランザクションの中で消す
INSERT INTO r2_pf_child_plain VALUES (2, 1);
BEGIN;
DELETE FROM r2_pf_parent WHERE id = 1;
SELECT id FROM r2_pf_parent ORDER BY id;
COMMIT;
SELECT id FROM r2_pf_parent ORDER BY id;
DELETE FROM r2_pf_child_plain;

-- 3. DEFERRABLE INITIALLY IMMEDIATE の FK: 親の無い子を入れる
BEGIN;
INSERT INTO r2_pf_child_imm VALUES (1, 99);
SELECT id, parent_id FROM r2_pf_child_imm ORDER BY id;
COMMIT;
SELECT id, parent_id FROM r2_pf_child_imm ORDER BY id;

-- 4. DEFERRABLE INITIALLY IMMEDIATE の FK を SET CONSTRAINTS ALL DEFERRED で遅らせる
BEGIN;
SET CONSTRAINTS ALL DEFERRED;
INSERT INTO r2_pf_child_imm VALUES (2, 2);
INSERT INTO r2_pf_parent VALUES (2);
COMMIT;
SELECT id, parent_id FROM r2_pf_child_imm ORDER BY id;

-- 5. DEFERRABLE INITIALLY DEFERRED の FK を SET CONSTRAINTS ALL IMMEDIATE で即時に戻す
BEGIN;
SET CONSTRAINTS ALL IMMEDIATE;
INSERT INTO r2_pf_child_def VALUES (1, 99);
SELECT id, parent_id FROM r2_pf_child_def ORDER BY id;
COMMIT;
SELECT id, parent_id FROM r2_pf_child_def ORDER BY id;

-- 6. DEFERRABLE INITIALLY DEFERRED の FK: COMMIT 前に親を消し、同じトランザクションで入れ直す
INSERT INTO r2_pf_parent VALUES (3);
INSERT INTO r2_pf_child_def VALUES (3, 3);
BEGIN;
DELETE FROM r2_pf_parent WHERE id = 3;
INSERT INTO r2_pf_parent VALUES (3);
COMMIT;
SELECT id, parent_id FROM r2_pf_child_def ORDER BY id;

-- 7. 自動コミットの単文（比較用）
INSERT INTO r2_pf_child_plain VALUES (9, 99);
