# 検証結果（第2ラウンド・7）: 第1ラウンドの Case 1〜7 の再実行

[English](ROUND2-RESULTS-7.md) | **日本語**

このページは、第1ラウンドの Case 1〜7 を TiDB で実行し直し、第1ラウンドの結果と比べた結果。環境、ほかのページ、ログの抜粋と照合の作り方は、[第2ラウンドの目次](ROUND2-RESULTS.ja.md)にある。

## 段階5: 第1ラウンドの Case 1〜7 を TiDB で実行し直す

第2ラウンドの最後に、第1ラウンドの Case 1〜7 を TiDB で1回ずつ実行し直し、第1ラウンドの TiDB の1回目と照合した。ビルドは第1ラウンドと同じ `20261201-0dbe462`（第1ラウンドのログにはバージョンの行が無いので、Case 1 の直前に取った [env_20261203-171516.txt](results/tidb/env_20261203-171516.txt) の `version()` と比べた）。ログのファイル名の頭に `s5_` を付けて、第1ラウンドのログと分けた。

| Case | 第1ラウンドの TiDB の1回目 | 再実行 | 照合 |
|---|---|---|---|
| `case1_smallint` | [case1_smallint_20261203-171556.txt](results/tidb/case1_smallint_20261203-171556.txt) | [s5_case1_smallint_20261204-060849.txt](results/tidb/s5_case1_smallint_20261204-060849.txt) | LOCATION 行を除いて一致（機械で照合） |
| `case2_enum` | [case2_enum_20261203-171601.txt](results/tidb/case2_enum_20261203-171601.txt) | [s5_case2_enum_20261204-060856.txt](results/tidb/s5_case2_enum_20261204-060856.txt) | LOCATION 行を除いて一致（機械で照合） |
| `case3_check` | [case3_check_20261203-171614.txt](results/tidb/case3_check_20261203-171614.txt) | [s5_case3_check_20261204-060905.txt](results/tidb/s5_case3_check_20261204-060905.txt) | 違う（下） |
| `case4_serializable` | [case4_serializable_20261203-171619.txt](results/tidb/case4_serializable_20261203-171619.txt) | [s5_case4_serializable_20261204-060911.txt](results/tidb/s5_case4_serializable_20261204-060911.txt) | LOCATION 行を除いて一致（機械で照合） |
| `case5_S` | [case5_S_run1_20261203-171638.txt](results/tidb/case5_S_run1_20261203-171638.txt) | [s5_case5_S_run1_20261204-060920.txt](results/tidb/s5_case5_S_run1_20261204-060920.txt) | LOCATION 行を除いて一致（機械で照合） |
| `case5_RR` | [case5_RR_run1_20261203-171710.txt](results/tidb/case5_RR_run1_20261203-171710.txt) | [s5_case5_RR_run1_20261204-060930.txt](results/tidb/s5_case5_RR_run1_20261204-060930.txt) | LOCATION 行を除いて一致（機械で照合） |
| `case6_RR` | [case6_RR_run1_20261203-171741.txt](results/tidb/case6_RR_run1_20261203-171741.txt) | [s5_case6_RR_run1_20261204-060944.txt](results/tidb/s5_case6_RR_run1_20261204-060944.txt) | LOCATION 行を除いて一致（機械で照合） |
| `case6_RC` | [case6_RC_run1_20261203-171821.txt](results/tidb/case6_RC_run1_20261203-171821.txt) | [s5_case6_RC_run1_20261204-060958.txt](results/tidb/s5_case6_RC_run1_20261204-060958.txt) | LOCATION 行を除いて一致（機械で照合） |
| `case7-1_RR` | [case7-1_RR_run1_20261203-171901.txt](results/tidb/case7-1_RR_run1_20261203-171901.txt) | [s5_case7-1_RR_run1_20261204-061013.txt](results/tidb/s5_case7-1_RR_run1_20261204-061013.txt) | LOCATION 行を除いて一致（機械で照合） |
| `case7-1_RC` | [case7-1_RC_run1_20261203-171942.txt](results/tidb/case7-1_RC_run1_20261203-171942.txt) | [s5_case7-1_RC_run1_20261204-061027.txt](results/tidb/s5_case7-1_RC_run1_20261204-061027.txt) | LOCATION 行を除いて一致（機械で照合） |
| `case7-2_RR` | [case7-2_RR_run1_20261203-172023.txt](results/tidb/case7-2_RR_run1_20261203-172023.txt) | [s5_case7-2_RR_run1_20261204-061041.txt](results/tidb/s5_case7-2_RR_run1_20261204-061041.txt) | LOCATION 行を除いて一致（機械で照合） |
| `case7-2_RC` | [case7-2_RC_run1_20261203-172104.txt](results/tidb/case7-2_RC_run1_20261203-172104.txt) | [s5_case7-2_RC_run1_20261204-061055.txt](results/tidb/s5_case7-2_RC_run1_20261204-061055.txt) | LOCATION 行を除いて一致（機械で照合） |

Case 3 は、`information_schema.check_constraints` の出力が違った。このビューはスキーマ全体の CHECK 制約を出すので、第2ラウンドの実験で作って public スキーマに残したテーブル（`ef_main`、`r2app_member`）の CHECK 制約の3行が増えている。`ef_main` には `products` と同じ名前の `price_or_stock` があるので、この名前が2行になる。`products` の3行は第1ラウンドと同じ。差分を取ると、ほかの違いは冒頭の `DROP TABLE IF EXISTS products` で「存在しないので飛ばす」の NOTICE が出ないことだけだった（実行し直す前から `products` が残っていた）。

実行し直した Case 3（[s5_case3_check_20261204-060905.txt](results/tidb/s5_case3_check_20261204-060905.txt)）:

```text
DROP TABLE IF EXISTS products;
DROP TABLE
CREATE TABLE products (
  id    INT PRIMARY KEY,
  price NUMERIC(10,2) CONSTRAINT price_positive CHECK (price > 0),
  stock INT CHECK (stock >= 0),
  CONSTRAINT price_or_stock CHECK (price < 1000000 OR stock = 0)
);
CREATE TABLE
-- 制約が効くか
INSERT INTO products VALUES (1, -1, 0);
ERROR:  23514: new row for relation "products" violates check constraint "price_positive"
DETAIL:  Failing row contains (1, -1.00, 0).
INSERT INTO products VALUES (2, 10, -1);
ERROR:  23514: new row for relation "products" violates check constraint "products_stock_check"
DETAIL:  Failing row contains (2, 10.00, -1).
-- メタデータの見え方
\d products
                 Table "public.products"
 Column |     Type      | Collation | Nullable | Default 
--------+---------------+-----------+----------+---------
 id     | integer       |           | not null | 
 price  | numeric(10,2) |           |          | 
 stock  | integer       |           |          | 
Indexes:
    "products_pkey" PRIMARY KEY, btree (id)
Check constraints:
    "price_or_stock" CHECK (price < 1000000 OR stock = 0)
    "price_positive" CHECK (price > 0)
    "products_stock_check" CHECK (stock >= 0)

SELECT conname, contype, pg_get_constraintdef(oid)
FROM pg_constraint
WHERE conrelid = 'products'::regclass
ORDER BY conname;
       conname        | contype |         pg_get_constraintdef         
----------------------+---------+--------------------------------------
 price_or_stock       | c       | CHECK (price < 1000000 OR stock = 0)
 price_positive       | c       | CHECK (price > 0)
 products_id_not_null | n       | NOT NULL
 products_pkey        | p       | PRIMARY KEY (id)
 products_stock_check | c       | CHECK (stock >= 0)
(5 rows)

SELECT constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'products'
ORDER BY constraint_name;
   constraint_name    | constraint_type 
----------------------+-----------------
 price_or_stock       | CHECK
 price_positive       | CHECK
 products_pkey        | PRIMARY KEY
 products_stock_check | CHECK
(4 rows)

SELECT constraint_name, check_clause
FROM information_schema.check_constraints
WHERE constraint_schema = current_schema()
ORDER BY constraint_name;
    constraint_name     |         check_clause         
------------------------+------------------------------
 ef_main_price_check    | price > 0
 price_or_stock         | price < 1000000 OR stock = 0
 price_or_stock         | price < 1000000 OR stock = 0
 price_positive         | price > 0
 products_stock_check   | stock >= 0
 r2app_member_age_check | age >= 0
(6 rows)


# psql exit code: 0
```
