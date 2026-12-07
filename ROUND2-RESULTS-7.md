# Results (round 2, page 7): rerunning round 1's Cases 1 to 7

**English** | [日本語](ROUND2-RESULTS-7.ja.md)

This page has the results of running round 1's Cases 1 to 7 again on TiDB, compared with round 1. The environment, the other pages, and how the log excerpts and checks are made are on the [round 2 contents page](ROUND2-RESULTS.md).

## Stage 5: rerunning round 1's Cases 1 to 7 on TiDB

At the end of round 2, round 1's Cases 1 to 7 were run on TiDB once each and compared with the first TiDB run of round 1. The build was `20261201-0dbe462`, the same as in round 1 (round 1's logs have no version line, so it was compared with the `version()` in [env_20261203-171516.txt](results/tidb/env_20261203-171516.txt), taken right before Case 1). The log file names start with `s5_` to keep them apart from round 1's logs.

| Case | First TiDB run of round 1 | Rerun | Comparison |
|---|---|---|---|
| `case1_smallint` | [case1_smallint_20261203-171556.txt](results/tidb/case1_smallint_20261203-171556.txt) | [s5_case1_smallint_20261204-060849.txt](results/tidb/s5_case1_smallint_20261204-060849.txt) | The same apart from LOCATION lines (checked by script) |
| `case2_enum` | [case2_enum_20261203-171601.txt](results/tidb/case2_enum_20261203-171601.txt) | [s5_case2_enum_20261204-060856.txt](results/tidb/s5_case2_enum_20261204-060856.txt) | The same apart from LOCATION lines (checked by script) |
| `case3_check` | [case3_check_20261203-171614.txt](results/tidb/case3_check_20261203-171614.txt) | [s5_case3_check_20261204-060905.txt](results/tidb/s5_case3_check_20261204-060905.txt) | Different (below) |
| `case4_serializable` | [case4_serializable_20261203-171619.txt](results/tidb/case4_serializable_20261203-171619.txt) | [s5_case4_serializable_20261204-060911.txt](results/tidb/s5_case4_serializable_20261204-060911.txt) | The same apart from LOCATION lines (checked by script) |
| `case5_S` | [case5_S_run1_20261203-171638.txt](results/tidb/case5_S_run1_20261203-171638.txt) | [s5_case5_S_run1_20261204-060920.txt](results/tidb/s5_case5_S_run1_20261204-060920.txt) | The same apart from LOCATION lines (checked by script) |
| `case5_RR` | [case5_RR_run1_20261203-171710.txt](results/tidb/case5_RR_run1_20261203-171710.txt) | [s5_case5_RR_run1_20261204-060930.txt](results/tidb/s5_case5_RR_run1_20261204-060930.txt) | The same apart from LOCATION lines (checked by script) |
| `case6_RR` | [case6_RR_run1_20261203-171741.txt](results/tidb/case6_RR_run1_20261203-171741.txt) | [s5_case6_RR_run1_20261204-060944.txt](results/tidb/s5_case6_RR_run1_20261204-060944.txt) | The same apart from LOCATION lines (checked by script) |
| `case6_RC` | [case6_RC_run1_20261203-171821.txt](results/tidb/case6_RC_run1_20261203-171821.txt) | [s5_case6_RC_run1_20261204-060958.txt](results/tidb/s5_case6_RC_run1_20261204-060958.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-1_RR` | [case7-1_RR_run1_20261203-171901.txt](results/tidb/case7-1_RR_run1_20261203-171901.txt) | [s5_case7-1_RR_run1_20261204-061013.txt](results/tidb/s5_case7-1_RR_run1_20261204-061013.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-1_RC` | [case7-1_RC_run1_20261203-171942.txt](results/tidb/case7-1_RC_run1_20261203-171942.txt) | [s5_case7-1_RC_run1_20261204-061027.txt](results/tidb/s5_case7-1_RC_run1_20261204-061027.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-2_RR` | [case7-2_RR_run1_20261203-172023.txt](results/tidb/case7-2_RR_run1_20261203-172023.txt) | [s5_case7-2_RR_run1_20261204-061041.txt](results/tidb/s5_case7-2_RR_run1_20261204-061041.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-2_RC` | [case7-2_RC_run1_20261203-172104.txt](results/tidb/case7-2_RC_run1_20261203-172104.txt) | [s5_case7-2_RC_run1_20261204-061055.txt](results/tidb/s5_case7-2_RC_run1_20261204-061055.txt) | The same apart from LOCATION lines (checked by script) |

In Case 3, the output of `information_schema.check_constraints` differed. This view lists the CHECK constraints of the whole schema, so it has 3 more rows: the CHECK constraints of tables that round 2 experiments created and left in the public schema (`ef_main`, `r2app_member`). `ef_main` has a `price_or_stock` with the same name as the one in `products`, so this name appears in 2 rows. The 3 rows of `products` are the same as in round 1. A diff shows that the only other difference is that the `DROP TABLE IF EXISTS products` at the start gives no NOTICE that it skips a missing table (`products` was already there before the rerun).

Case 3 rerun ([s5_case3_check_20261204-060905.txt](results/tidb/s5_case3_check_20261204-060905.txt)):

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
