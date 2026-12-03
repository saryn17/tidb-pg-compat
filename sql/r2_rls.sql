-- 行レベルセキュリティと列単位の GRANT が効くか。ログインできないロールを2つ作り、SET ROLE で切り替えて確かめる
-- 自分のインスタンスの中だけで行い、最後にロールとテーブルを消す
DROP TABLE IF EXISTS r2_rls_docs;
DROP TABLE IF EXISTS r2_colgrant;
DROP ROLE IF EXISTS r2_tenant_a;
DROP ROLE IF EXISTS r2_tenant_b;
CREATE ROLE r2_tenant_a NOLOGIN;
CREATE ROLE r2_tenant_b NOLOGIN;
-- PostgreSQL 16 以降、CREATEROLE で作ったロールに SET ROLE するには、作成者への GRANT が要る
GRANT r2_tenant_a TO CURRENT_USER;
GRANT r2_tenant_b TO CURRENT_USER;

-- 1. 行レベルセキュリティ（テナントごとに自分の行だけ見える）
CREATE TABLE r2_rls_docs (id INT PRIMARY KEY, tenant TEXT NOT NULL, body TEXT);
INSERT INTO r2_rls_docs VALUES (1, 'r2_tenant_a', 'a-doc'), (2, 'r2_tenant_b', 'b-doc');
ALTER TABLE r2_rls_docs ENABLE ROW LEVEL SECURITY;
CREATE POLICY r2_rls_tenant ON r2_rls_docs USING (tenant = current_user);
GRANT SELECT, INSERT, UPDATE, DELETE ON r2_rls_docs TO r2_tenant_a, r2_tenant_b;
SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE relname = 'r2_rls_docs';
SELECT policyname, cmd, qual, with_check FROM pg_policies WHERE tablename = 'r2_rls_docs';

SET ROLE r2_tenant_a;
SELECT current_user;
SELECT id, tenant, body FROM r2_rls_docs ORDER BY id;
UPDATE r2_rls_docs SET body = 'changed by a' WHERE id = 2;
DELETE FROM r2_rls_docs WHERE id = 2;
INSERT INTO r2_rls_docs VALUES (3, 'r2_tenant_b', 'planted by a');
INSERT INTO r2_rls_docs VALUES (4, 'r2_tenant_a', 'a-doc-2');
RESET ROLE;

SET ROLE r2_tenant_b;
SELECT current_user;
SELECT id, tenant, body FROM r2_rls_docs ORDER BY id;
RESET ROLE;

-- 所有者から見た全行（RLS は所有者には効かない。FORCE を付けていないため）
SELECT current_user;
SELECT id, tenant, body FROM r2_rls_docs ORDER BY id;

-- 2. 列単位の GRANT
CREATE TABLE r2_colgrant (id INT PRIMARY KEY, public_v TEXT, secret_v TEXT);
INSERT INTO r2_colgrant VALUES (1, 'open', 'secret');
GRANT SELECT (id, public_v), UPDATE (public_v) ON r2_colgrant TO r2_tenant_a;

SET ROLE r2_tenant_a;
SELECT id, public_v FROM r2_colgrant;
SELECT secret_v FROM r2_colgrant;
SELECT * FROM r2_colgrant;
UPDATE r2_colgrant SET public_v = 'open2' WHERE id = 1;
UPDATE r2_colgrant SET secret_v = 'leaked' WHERE id = 1;
RESET ROLE;

SET ROLE r2_tenant_b;
SELECT id FROM r2_colgrant;
RESET ROLE;

SELECT id, public_v, secret_v FROM r2_colgrant;

-- 後片付け
DROP TABLE r2_rls_docs;
DROP TABLE r2_colgrant;
DROP ROLE r2_tenant_a;
DROP ROLE r2_tenant_b;
