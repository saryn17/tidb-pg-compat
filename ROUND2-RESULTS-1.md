# Results (round 2, page 1): round 1's cases on PostgreSQL 18.7, and all error fields

**English** | [日本語](ROUND2-RESULTS-1.ja.md)

This page has the output of round 1's cases on PostgreSQL 18.7 and the measured error fields (areas P0-1 and P0-2). The environment, the other pages, and how the log excerpts and checks are made are on the [round 2 contents page](ROUND2-RESULTS.md).

## P0-1: the round 1 cases on PostgreSQL 18.7

Round 1's Cases 1 to 8 and the extra checks were run on PostgreSQL 18.7. The output was compared with PostgreSQL 17.12's, leaving out the LOCATION lines (the source line numbers differ between versions). Only Case 3 differed.

| Case | PostgreSQL 17 log | PostgreSQL 18 log | PostgreSQL 17 vs 18 |
|---|---|---|---|
| `case1_smallint` | [case1_smallint_20261203-165931.txt](results/pg17/case1_smallint_20261203-165931.txt) | [case1_smallint_20261203-181404.txt](results/pg18/case1_smallint_20261203-181404.txt) | The same apart from LOCATION lines (checked by script) |
| `probe_smallint` | [probe_smallint_20261203-173036.txt](results/pg17/probe_smallint_20261203-173036.txt) | [probe_smallint_20261203-181406.txt](results/pg18/probe_smallint_20261203-181406.txt) | The same apart from LOCATION lines (checked by script) |
| `probe_smallint2` | [probe_smallint2_20261203-173052.txt](results/pg17/probe_smallint2_20261203-173052.txt) | [probe_smallint2_20261203-181407.txt](results/pg18/probe_smallint2_20261203-181407.txt) | The same apart from LOCATION lines (checked by script) |
| `case2_enum` | [case2_enum_20261203-165932.txt](results/pg17/case2_enum_20261203-165932.txt) | [case2_enum_20261203-181409.txt](results/pg18/case2_enum_20261203-181409.txt) | The same apart from LOCATION lines (checked by script) |
| `probe_droptype` | [probe_droptype_20261203-173239.txt](results/pg17/probe_droptype_20261203-173239.txt) | [probe_droptype_20261203-181411.txt](results/pg18/probe_droptype_20261203-181411.txt) | The same apart from LOCATION lines (checked by script) |
| `case4_serializable` | [case4_serializable_20261203-165934.txt](results/pg17/case4_serializable_20261203-165934.txt) | [case4_serializable_20261203-181415.txt](results/pg18/case4_serializable_20261203-181415.txt) | The same apart from LOCATION lines (checked by script) |
| `case8_isowarn` | [case8_isowarn_20261203-171248.txt](results/pg17/case8_isowarn_20261203-171248.txt) | [case8_isowarn_20261203-181552.txt](results/pg18/case8_isowarn_20261203-181552.txt) | The same apart from LOCATION lines and the JDK version, which the round 1 runner printed in the body (checked by script) |
| `case5_S` | [case5_S_run1_20261203-170029.txt](results/pg17/case5_S_run1_20261203-170029.txt) | [case5_S_run1_20261203-181417.txt](results/pg18/case5_S_run1_20261203-181417.txt) | The same apart from LOCATION lines (checked by script) |
| `case5_RR` | [case5_RR_run1_20261203-170032.txt](results/pg17/case5_RR_run1_20261203-170032.txt) | [case5_RR_run1_20261203-181420.txt](results/pg18/case5_RR_run1_20261203-181420.txt) | The same apart from LOCATION lines (checked by script) |
| `case6_RR` | [case6_RR_run1_20261203-170039.txt](results/pg17/case6_RR_run1_20261203-170039.txt) | [case6_RR_run1_20261203-181428.txt](results/pg18/case6_RR_run1_20261203-181428.txt) | The same apart from LOCATION lines (checked by script) |
| `case6_RC` | [case6_RC_run1_20261203-170046.txt](results/pg17/case6_RC_run1_20261203-170046.txt) | [case6_RC_run1_20261203-181436.txt](results/pg18/case6_RC_run1_20261203-181436.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-1_RR` | [case7-1_RR_run1_20261203-170054.txt](results/pg17/case7-1_RR_run1_20261203-170054.txt) | [case7-1_RR_run1_20261203-181444.txt](results/pg18/case7-1_RR_run1_20261203-181444.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-1_RC` | [case7-1_RC_run1_20261203-170101.txt](results/pg17/case7-1_RC_run1_20261203-170101.txt) | [case7-1_RC_run1_20261203-181452.txt](results/pg18/case7-1_RC_run1_20261203-181452.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-2_RR` | [case7-2_RR_run1_20261203-170109.txt](results/pg17/case7-2_RR_run1_20261203-170109.txt) | [case7-2_RR_run1_20261203-181501.txt](results/pg18/case7-2_RR_run1_20261203-181501.txt) | The same apart from LOCATION lines (checked by script) |
| `case7-2_RC` | [case7-2_RC_run1_20261203-170116.txt](results/pg17/case7-2_RC_run1_20261203-170116.txt) | [case7-2_RC_run1_20261203-181509.txt](results/pg18/case7-2_RC_run1_20261203-181509.txt) | The same apart from LOCATION lines (checked by script) |
| `case6-detail_RR` | [case6-detail_RR_run1_20261203-172344.txt](results/pg17/case6-detail_RR_run1_20261203-172344.txt) | [case6-detail_RR_run1_20261203-181517.txt](results/pg18/case6-detail_RR_run1_20261203-181517.txt) | The same apart from LOCATION lines (checked by script) |
| `case6-detail_RC` | [case6-detail_RC_run1_20261203-172406.txt](results/pg17/case6-detail_RC_run1_20261203-172406.txt) | [case6-detail_RC_run1_20261203-181525.txt](results/pg18/case6-detail_RC_run1_20261203-181525.txt) | The same apart from LOCATION lines (checked by script) |
| `mr-forupdate_RR` | [mr-forupdate_RR_run1_20261203-172427.txt](results/pg17/mr-forupdate_RR_run1_20261203-172427.txt) | [mr-forupdate_RR_run1_20261203-181533.txt](results/pg18/mr-forupdate_RR_run1_20261203-181533.txt) | The same apart from LOCATION lines (checked by script) |
| `mr-forupdate_RC` | [mr-forupdate_RC_run1_20261203-172449.txt](results/pg17/mr-forupdate_RC_run1_20261203-172449.txt) | [mr-forupdate_RC_run1_20261203-181541.txt](results/pg18/mr-forupdate_RC_run1_20261203-181541.txt) | The same apart from LOCATION lines (checked by script) |
| `mr-forupdate-nowrite_RR` | [mr-forupdate-nowrite_RR_run1_20261203-172834.txt](results/pg17/mr-forupdate-nowrite_RR_run1_20261203-172834.txt) | [mr-forupdate-nowrite_RR_run1_20261203-181549.txt](results/pg18/mr-forupdate-nowrite_RR_run1_20261203-181549.txt) | The same apart from LOCATION lines (checked by script) |
| `case3_check` | [case3_check_20261203-165933.txt](results/pg17/case3_check_20261203-165933.txt) | [case3_check_20261203-181413.txt](results/pg18/case3_check_20261203-181413.txt) | Different (below) |

In Case 3, PostgreSQL 18 records NOT NULL as a constraint. `pg_constraint` gets a row `products_id_not_null` (contype `n`, definition `NOT NULL id`), and the names of the NOT NULL rows in `information_schema` change from `2200_..._not_null` to the form `products_id_not_null`. TiDB has a row with the same name in `pg_constraint` (definition `NOT NULL`), but does not list NOT NULL rows in `information_schema`. TiDB's output for Case 3 is under Case 3 in [RESULTS.md](RESULTS.md).

PostgreSQL 18.7 ([case3_check_20261203-181413.txt](results/pg18/case3_check_20261203-181413.txt)):

```text
DROP TABLE IF EXISTS products;
NOTICE:  00000: table "products" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1519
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
SCHEMA NAME:  public
TABLE NAME:  products
CONSTRAINT NAME:  price_positive
LOCATION:  ExecConstraints, execMain.c:2092
INSERT INTO products VALUES (2, 10, -1);
ERROR:  23514: new row for relation "products" violates check constraint "products_stock_check"
DETAIL:  Failing row contains (2, 10.00, -1).
SCHEMA NAME:  public
TABLE NAME:  products
CONSTRAINT NAME:  products_stock_check
LOCATION:  ExecConstraints, execMain.c:2092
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
    "price_or_stock" CHECK (price < 1000000::numeric OR stock = 0)
    "price_positive" CHECK (price > 0::numeric)
    "products_stock_check" CHECK (stock >= 0)

SELECT conname, contype, pg_get_constraintdef(oid)
FROM pg_constraint
WHERE conrelid = 'products'::regclass
ORDER BY conname;
       conname        | contype |                 pg_get_constraintdef                  
----------------------+---------+-------------------------------------------------------
 price_or_stock       | c       | CHECK (((price < (1000000)::numeric) OR (stock = 0)))
 price_positive       | c       | CHECK ((price > (0)::numeric))
 products_id_not_null | n       | NOT NULL id
 products_pkey        | p       | PRIMARY KEY (id)
 products_stock_check | c       | CHECK ((stock >= 0))
(5 rows)

SELECT constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'products'
ORDER BY constraint_name;
   constraint_name    | constraint_type 
----------------------+-----------------
 price_or_stock       | CHECK
 price_positive       | CHECK
 products_id_not_null | CHECK
 products_pkey        | PRIMARY KEY
 products_stock_check | CHECK
(5 rows)

SELECT constraint_name, check_clause
FROM information_schema.check_constraints
WHERE constraint_schema = current_schema()
ORDER BY constraint_name;
     constraint_name     |                 check_clause                  
-------------------------+-----------------------------------------------
 price_or_stock          | ((price < (1000000)::numeric) OR (stock = 0))
 price_positive          | (price > (0)::numeric)
 products_id_not_null    | id IS NOT NULL
 products_stock_check    | (stock >= 0)
 t_smallint2_id_not_null | id IS NOT NULL
 tasks_id_not_null       | id IS NOT NULL
(6 rows)


# psql exit code: 0
```

---

## P0-2: all error fields

### `java/ErrFields.java`

For each SQLSTATE an app branches on, every item of pgJDBC's `getServerErrorMessage()` was printed.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 18:18:18 JST (2026-12-03T09:18:18Z) / PostgreSQL 18 2026-12-03 18:18:24 JST (2026-12-03T09:18:24Z) / TiDB 2026-12-03 18:18:30 JST (2026-12-03T09:18:30Z) |
| What was run | [java/ErrFields.java](java/ErrFields.java) |
| Reproduced on TiDB | 3 runs give the same output: `results/tidb/errfields_20261203-181908.txt`, `results/tidb/errfields_20261203-181947.txt`, `results/tidb/errfields_20261203-182028.txt` |
| PostgreSQL 18 | The only differences from PostgreSQL 17 are the source line numbers and function names (for a NOT NULL violation, `ExecConstraints` becomes `ReportNotNullViolationError`) and the process and transaction numbers in the deadlock DETAIL (not checked by script; compared by eye). Log: [errfields_20261203-181830.txt](results/pg18/errfields_20261203-181830.txt) |

PostgreSQL 17 ([errfields_20261203-181824.txt](results/pg17/errfields_20261203-181824.txt)):

```text
setup done

== 23505 primary key
  sql            : INSERT INTO ef_main (id, code, tag) VALUES (1, 'B', 't2')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23505
  getMessage()   : ERROR: duplicate key value violates unique constraint "ef_main_pkey"
                     Detail: Key (id)=(1) already exists.
  severity       : ERROR
  SQLState       : 23505
  message        : duplicate key value violates unique constraint "ef_main_pkey"
  detail         : Key (id)=(1) already exists.
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : (null)
  datatype       : (null)
  constraint     : ef_main_pkey
  file           : nbtinsert.c
  line           : 666
  routine        : _bt_check_unique
  internalQuery  : (null)
  internalPos    : 0

== 23505 named UNIQUE
  sql            : INSERT INTO ef_main (id, code, tag) VALUES (2, 'A', 't2')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23505
  getMessage()   : ERROR: duplicate key value violates unique constraint "ef_main_code_named"
                     Detail: Key (code)=(A) already exists.
  severity       : ERROR
  SQLState       : 23505
  message        : duplicate key value violates unique constraint "ef_main_code_named"
  detail         : Key (code)=(A) already exists.
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : (null)
  datatype       : (null)
  constraint     : ef_main_code_named
  file           : nbtinsert.c
  line           : 666
  routine        : _bt_check_unique
  internalQuery  : (null)
  internalPos    : 0

== 23505 unnamed UNIQUE
  sql            : INSERT INTO ef_main (id, code, tag) VALUES (3, 'C', 't1')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23505
  getMessage()   : ERROR: duplicate key value violates unique constraint "ef_main_tag_key"
                     Detail: Key (tag)=(t1) already exists.
  severity       : ERROR
  SQLState       : 23505
  message        : duplicate key value violates unique constraint "ef_main_tag_key"
  detail         : Key (tag)=(t1) already exists.
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : (null)
  datatype       : (null)
  constraint     : ef_main_tag_key
  file           : nbtinsert.c
  line           : 666
  routine        : _bt_check_unique
  internalQuery  : (null)
  internalPos    : 0

== 23503 child INSERT without parent
  sql            : INSERT INTO ef_child VALUES (2, 99)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23503
  getMessage()   : ERROR: insert or update on table "ef_child" violates foreign key constraint "ef_child_parent_id_fkey"
                     Detail: Key (parent_id)=(99) is not present in table "ef_parent".
  severity       : ERROR
  SQLState       : 23503
  message        : insert or update on table "ef_child" violates foreign key constraint "ef_child_parent_id_fkey"
  detail         : Key (parent_id)=(99) is not present in table "ef_parent".
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_child
  column         : (null)
  datatype       : (null)
  constraint     : ef_child_parent_id_fkey
  file           : ri_triggers.c
  line           : 2654
  routine        : ri_ReportViolation
  internalQuery  : (null)
  internalPos    : 0

== 23503 parent DELETE with a child
  sql            : DELETE FROM ef_parent WHERE id = 1
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23503
  getMessage()   : ERROR: update or delete on table "ef_parent" violates foreign key constraint "ef_child_parent_id_fkey" on table "ef_child"
                     Detail: Key (id)=(1) is still referenced from table "ef_child".
  severity       : ERROR
  SQLState       : 23503
  message        : update or delete on table "ef_parent" violates foreign key constraint "ef_child_parent_id_fkey" on table "ef_child"
  detail         : Key (id)=(1) is still referenced from table "ef_child".
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_child
  column         : (null)
  datatype       : (null)
  constraint     : ef_child_parent_id_fkey
  file           : ri_triggers.c
  line           : 2667
  routine        : ri_ReportViolation
  internalQuery  : (null)
  internalPos    : 0

== 23502 NOT NULL column set to NULL
  sql            : INSERT INTO ef_main (id, note) VALUES (4, NULL)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23502
  getMessage()   : ERROR: null value in column "note" of relation "ef_main" violates not-null constraint
                     Detail: Failing row contains (4, null, null, null, null, null, null, null).
  severity       : ERROR
  SQLState       : 23502
  message        : null value in column "note" of relation "ef_main" violates not-null constraint
  detail         : Failing row contains (4, null, null, null, null, null, null, null).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : note
  datatype       : (null)
  constraint     : (null)
  file           : execMain.c
  line           : 2038
  routine        : ExecConstraints
  internalQuery  : (null)
  internalPos    : 0

== 23502 NOT NULL foreign key column
  sql            : INSERT INTO ef_child VALUES (3, NULL)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23502
  getMessage()   : ERROR: null value in column "parent_id" of relation "ef_child" violates not-null constraint
                     Detail: Failing row contains (3, null).
  severity       : ERROR
  SQLState       : 23502
  message        : null value in column "parent_id" of relation "ef_child" violates not-null constraint
  detail         : Failing row contains (3, null).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_child
  column         : parent_id
  datatype       : (null)
  constraint     : (null)
  file           : execMain.c
  line           : 2038
  routine        : ExecConstraints
  internalQuery  : (null)
  internalPos    : 0

== 23514 named CHECK on INSERT
  sql            : INSERT INTO ef_main (id, price) VALUES (5, -1)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "ef_main_price_check"
                     Detail: Failing row contains (5, null, null, null, null, -1.00, null, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "ef_main_price_check"
  detail         : Failing row contains (5, null, null, null, null, -1.00, null, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : (null)
  datatype       : (null)
  constraint     : ef_main_price_check
  file           : execMain.c
  line           : 2090
  routine        : ExecConstraints
  internalQuery  : (null)
  internalPos    : 0

== 23514 unnamed CHECK on UPDATE
  sql            : UPDATE ef_main SET price = -1 WHERE id = 1
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "ef_main_price_check"
                     Detail: Failing row contains (1, A, t1, null, null, -1.00, 5, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "ef_main_price_check"
  detail         : Failing row contains (1, A, t1, null, null, -1.00, 5, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : (null)
  datatype       : (null)
  constraint     : ef_main_price_check
  file           : execMain.c
  line           : 2090
  routine        : ExecConstraints
  internalQuery  : (null)
  internalPos    : 0

== 23514 composite CHECK on INSERT
  sql            : INSERT INTO ef_main (id, price, stock) VALUES (6, 2000000, 1)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "price_or_stock"
                     Detail: Failing row contains (6, null, null, null, null, 2000000.00, 1, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "price_or_stock"
  detail         : Failing row contains (6, null, null, null, null, 2000000.00, 1, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : (null)
  datatype       : (null)
  constraint     : price_or_stock
  file           : execMain.c
  line           : 2090
  routine        : ExecConstraints
  internalQuery  : (null)
  internalPos    : 0

== 23514 composite CHECK on UPDATE
  sql            : UPDATE ef_main SET price = 2000000 WHERE id = 1
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "price_or_stock"
                     Detail: Failing row contains (1, A, t1, null, null, 2000000.00, 5, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "price_or_stock"
  detail         : Failing row contains (1, A, t1, null, null, 2000000.00, 5, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : public
  table          : ef_main
  column         : (null)
  datatype       : (null)
  constraint     : price_or_stock
  file           : execMain.c
  line           : 2090
  routine        : ExecConstraints
  internalQuery  : (null)
  internalPos    : 0

== CHECK with NULL (PostgreSQL passes it)
  sql            : INSERT INTO ef_main (id, price, stock) VALUES (7, NULL, NULL)
  NO ERROR

== composite CHECK with NULL stock (PostgreSQL passes it)
  sql            : INSERT INTO ef_main (id, price, stock) VALUES (8, 2000000, NULL)
  NO ERROR

== 22001 VARCHAR(3) too long
  sql            : INSERT INTO ef_main (id, name) VALUES (9, 'abcd')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 22001
  getMessage()   : ERROR: value too long for type character varying(3)
  severity       : ERROR
  SQLState       : 22001
  message        : value too long for type character varying(3)
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : varchar.c
  line           : 637
  routine        : varchar
  internalQuery  : (null)
  internalPos    : 0

== 22003 SMALLINT column out of range
  sql            : INSERT INTO ef_main (id, small) VALUES (10, 40000)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 22003
  getMessage()   : ERROR: smallint out of range
  severity       : ERROR
  SQLState       : 22003
  message        : smallint out of range
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : int.c
  line           : 382
  routine        : i4toi2
  internalQuery  : (null)
  internalPos    : 0

== 22003 NUMERIC(10,2) overflow
  sql            : INSERT INTO ef_main (id, price) VALUES (11, 123456789012)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 22003
  getMessage()   : ERROR: numeric field overflow
                     Detail: A field with precision 10, scale 2 must round to an absolute value less than 10^8.
  severity       : ERROR
  SQLState       : 22003
  message        : numeric field overflow
  detail         : A field with precision 10, scale 2 must round to an absolute value less than 10^8.
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : numeric.c
  line           : 8018
  routine        : apply_typmod
  internalQuery  : (null)
  internalPos    : 0

== rows in ef_main after the statements above
  row: 1, A, t1, 10.00, 5
  row: 7, null, null, null, null
  row: 8, null, null, 2000000.00, null

== 55P03 FOR UPDATE NOWAIT on a row locked by another session
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 55P03
  getMessage()   : ERROR: could not obtain lock on row in relation "ef_dl"
  severity       : ERROR
  SQLState       : 55P03
  message        : could not obtain lock on row in relation "ef_dl"
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : heapam.c
  line           : 5273
  routine        : heap_lock_tuple
  internalQuery  : (null)
  internalPos    : 0

== 55P03 lock_timeout = '1s' on a row locked by another session
  SET lock_timeout: ok
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 55P03
  getMessage()   : ERROR: canceling statement due to lock timeout
                     Where: while updating tuple (0,1) in relation "ef_dl"
  severity       : ERROR
  SQLState       : 55P03
  message        : canceling statement due to lock timeout
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : while updating tuple (0,1) in relation "ef_dl"
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : postgres.c
  line           : 3403
  routine        : ProcessInterrupts
  internalQuery  : (null)
  internalPos    : 0

== 40001 REPEATABLE READ, row changed and committed by another session after the snapshot
  error at UPDATE:
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 40001
  getMessage()   : ERROR: could not serialize access due to concurrent update
  severity       : ERROR
  SQLState       : 40001
  message        : could not serialize access due to concurrent update
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : nodeModifyTable.c
  line           : 2423
  routine        : ExecUpdate
  internalQuery  : (null)
  internalPos    : 0

== 40P01 deadlock (A: row 1 then row 2, B: row 2 then row 1)
  session A:
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 40P01
  getMessage()   : ERROR: deadlock detected
                     Detail: Process 405 waits for ShareLock on transaction 1019; blocked by process 406.
                   Process 406 waits for ShareLock on transaction 1018; blocked by process 405.
                     Hint: See server log for query details.
                     Where: while updating tuple (0,4) in relation "ef_dl"
  severity       : ERROR
  SQLState       : 40P01
  message        : deadlock detected
  detail         : Process 405 waits for ShareLock on transaction 1019; blocked by process 406.
                   Process 406 waits for ShareLock on transaction 1018; blocked by process 405.
  hint           : See server log for query details.
  position       : 0
  where          : while updating tuple (0,4) in relation "ef_dl"
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : deadlock.c
  line           : 1130
  routine        : DeadLockReport
  internalQuery  : (null)
  internalPos    : 0
  session B: no error

# exit code: 0
```

TiDB ([errfields_20261203-181908.txt](results/tidb/errfields_20261203-181908.txt)):

```text
setup done

== 23505 primary key
  sql            : INSERT INTO ef_main (id, code, tag) VALUES (1, 'B', 't2')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23505
  getMessage()   : ERROR: duplicate key value violates unique constraint "ef_main_pkey"
                     Detail: Key (id)=(1) already exists.
  severity       : ERROR
  SQLState       : 23505
  message        : duplicate key value violates unique constraint "ef_main_pkey"
  detail         : Key (id)=(1) already exists.
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23505 named UNIQUE
  sql            : INSERT INTO ef_main (id, code, tag) VALUES (2, 'A', 't2')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23505
  getMessage()   : ERROR: duplicate key value violates unique constraint "ef_main_code_named"
                     Detail: Key (code)=(A) already exists.
  severity       : ERROR
  SQLState       : 23505
  message        : duplicate key value violates unique constraint "ef_main_code_named"
  detail         : Key (code)=(A) already exists.
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23505 unnamed UNIQUE
  sql            : INSERT INTO ef_main (id, code, tag) VALUES (3, 'C', 't1')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23505
  getMessage()   : ERROR: duplicate key value violates unique constraint "ef_main_tag_key"
                     Detail: Key (tag)=(t1) already exists.
  severity       : ERROR
  SQLState       : 23505
  message        : duplicate key value violates unique constraint "ef_main_tag_key"
  detail         : Key (tag)=(t1) already exists.
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23503 child INSERT without parent
  sql            : INSERT INTO ef_child VALUES (2, 99)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23503
  getMessage()   : ERROR: insert or update on table "ef_child" violates foreign key constraint "ef_child_parent_id_fkey"
                     Detail: Key (parent_id)=(99) is not present in table "ef_parent".
  severity       : ERROR
  SQLState       : 23503
  message        : insert or update on table "ef_child" violates foreign key constraint "ef_child_parent_id_fkey"
  detail         : Key (parent_id)=(99) is not present in table "ef_parent".
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23503 parent DELETE with a child
  sql            : DELETE FROM ef_parent WHERE id = 1
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23503
  getMessage()   : ERROR: update or delete on table "ef_parent" violates foreign key constraint "ef_child_parent_id_fkey" on table "ef_child"
                     Detail: Key (id)=(1) is still referenced from table "ef_child".
  severity       : ERROR
  SQLState       : 23503
  message        : update or delete on table "ef_parent" violates foreign key constraint "ef_child_parent_id_fkey" on table "ef_child"
  detail         : Key (id)=(1) is still referenced from table "ef_child".
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23502 NOT NULL column set to NULL
  sql            : INSERT INTO ef_main (id, note) VALUES (4, NULL)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23502
  getMessage()   : ERROR: null value in column "note" of relation "ef_main" violates not-null constraint
                     Detail: Failing row contains (4, null, null, null, null, null, null, null).
  severity       : ERROR
  SQLState       : 23502
  message        : null value in column "note" of relation "ef_main" violates not-null constraint
  detail         : Failing row contains (4, null, null, null, null, null, null, null).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23502 NOT NULL foreign key column
  sql            : INSERT INTO ef_child VALUES (3, NULL)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23502
  getMessage()   : ERROR: null value in column "parent_id" of relation "ef_child" violates not-null constraint
                     Detail: Failing row contains (3, null).
  severity       : ERROR
  SQLState       : 23502
  message        : null value in column "parent_id" of relation "ef_child" violates not-null constraint
  detail         : Failing row contains (3, null).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23514 named CHECK on INSERT
  sql            : INSERT INTO ef_main (id, price) VALUES (5, -1)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "ef_main_price_check"
                     Detail: Failing row contains (5, null, null, null, null, -1.00, null, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "ef_main_price_check"
  detail         : Failing row contains (5, null, null, null, null, -1.00, null, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23514 unnamed CHECK on UPDATE
  sql            : UPDATE ef_main SET price = -1 WHERE id = 1
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "ef_main_price_check"
                     Detail: Failing row contains (1, A, t1, null, null, -1.00, 5, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "ef_main_price_check"
  detail         : Failing row contains (1, A, t1, null, null, -1.00, 5, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23514 composite CHECK on INSERT
  sql            : INSERT INTO ef_main (id, price, stock) VALUES (6, 2000000, 1)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "price_or_stock"
                     Detail: Failing row contains (6, null, null, null, null, 2000000.00, 1, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "price_or_stock"
  detail         : Failing row contains (6, null, null, null, null, 2000000.00, 1, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 23514 composite CHECK on UPDATE
  sql            : UPDATE ef_main SET price = 2000000 WHERE id = 1
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 23514
  getMessage()   : ERROR: new row for relation "ef_main" violates check constraint "price_or_stock"
                     Detail: Failing row contains (1, A, t1, null, null, 2000000.00, 5, ).
  severity       : ERROR
  SQLState       : 23514
  message        : new row for relation "ef_main" violates check constraint "price_or_stock"
  detail         : Failing row contains (1, A, t1, null, null, 2000000.00, 5, ).
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== CHECK with NULL (PostgreSQL passes it)
  sql            : INSERT INTO ef_main (id, price, stock) VALUES (7, NULL, NULL)
  NO ERROR

== composite CHECK with NULL stock (PostgreSQL passes it)
  sql            : INSERT INTO ef_main (id, price, stock) VALUES (8, 2000000, NULL)
  NO ERROR

== 22001 VARCHAR(3) too long
  sql            : INSERT INTO ef_main (id, name) VALUES (9, 'abcd')
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 22001
  getMessage()   : ERROR: value too long for type character varying(3)
  severity       : ERROR
  SQLState       : 22001
  message        : value too long for type character varying(3)
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 22003 SMALLINT column out of range
  sql            : INSERT INTO ef_main (id, small) VALUES (10, 40000)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 22003
  getMessage()   : ERROR: smallint out of range
  severity       : ERROR
  SQLState       : 22003
  message        : smallint out of range
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 22003 NUMERIC(10,2) overflow
  sql            : INSERT INTO ef_main (id, price) VALUES (11, 123456789012)
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 22003
  getMessage()   : ERROR: numeric field overflow
  severity       : ERROR
  SQLState       : 22003
  message        : numeric field overflow
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== rows in ef_main after the statements above
  row: 1, A, t1, 10.00, 5
  row: 7, null, null, null, null
  row: 8, null, null, 2000000.00, null

== 55P03 FOR UPDATE NOWAIT on a row locked by another session
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 55P03
  getMessage()   : ERROR: could not obtain lock on row in relation "ef_dl"
  severity       : ERROR
  SQLState       : 55P03
  message        : could not obtain lock on row in relation "ef_dl"
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 55P03 lock_timeout = '1s' on a row locked by another session
  SET lock_timeout: ok
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 55P03
  getMessage()   : ERROR: canceling statement due to lock timeout
  severity       : ERROR
  SQLState       : 55P03
  message        : canceling statement due to lock timeout
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 40001 REPEATABLE READ, row changed and committed by another session after the snapshot
  UPDATE: no error
  error at COMMIT:
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 40001
  getMessage()   : ERROR: could not serialize access due to concurrent update
  severity       : ERROR
  SQLState       : 40001
  message        : could not serialize access due to concurrent update
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

== 40P01 deadlock (A: row 1 then row 2, B: row 2 then row 1)
  session A: no error
  session B:
  exception      : org.postgresql.util.PSQLException
  getSQLState()  : 40P01
  getMessage()   : ERROR: deadlock detected
  severity       : ERROR
  SQLState       : 40P01
  message        : deadlock detected
  detail         : (null)
  hint           : (null)
  position       : 0
  where          : (null)
  schema         : (null)
  table          : (null)
  column         : (null)
  datatype       : (null)
  constraint     : (null)
  file           : (null)
  line           : 0
  routine        : (null)
  internalQuery  : (null)
  internalPos    : 0

# exit code: 0
```
