# Results (round 2, page 3): parallel experiments, errors in a transaction, and DDL that is accepted but has no effect

**English** | [日本語](ROUND2-RESULTS-3.ja.md)

This page has the results of the parallel experiments with 8 sessions, errors in a transaction, and DDL that is accepted but has no effect (areas 3.2, 5.1 and 5.2). The environment, the other pages, and how the log excerpts and checks are made are on the [round 2 contents page](ROUND2-RESULTS.md).

## 3.2: parallel experiments (8 sessions, 100 times each)

With `java/Parallel.java`, 8 sessions each updated the same row 100 times. The counts vary from run to run, so the 3 runs were not compared for a match. What was compared is the kinds of results (which statement gave which error) and a check of the final value. "Check" in the tables says whether the final value matches the value computed from the number of successes.

The counts are not numbers to compare with PostgreSQL as success or conflict rates. PostgreSQL runs in local Docker and TiDB is in us-east-1, so the round-trip time of one statement differs by orders of magnitude, and so does the number of transactions that overlap in the same time. In the logs of the two-session experiments, the median time from sending a statement that did not wait to its completion is 0.003 s for PostgreSQL 17 (763 statements) and 0.236 s for TiDB (1982 statements).

#### `counter`

`UPDATE r2_par SET n = n + 1 WHERE id = 1` in autocommit (scenario 13).

{{par:results/pg17/r2_par_counter_20261203-215819.txt,results/pg18/r2_par_counter_20261203-215901.txt,results/tidb/r2_par_counter_20261203-220037.txt,results/tidb/r2_par_counter_20261203-224933.txt,results/tidb/r2_par_counter_20261203-230510.txt}}

#### `counter-rc`

The same UPDATE in a READ COMMITTED transaction.

{{par:results/pg17/r2_par_counter-rc_20261203-215824.txt,results/pg18/r2_par_counter-rc_20261203-215907.txt,results/tidb/r2_par_counter-rc_20261203-220528.txt,results/tidb/r2_par_counter-rc_20261203-225231.txt,results/tidb/r2_par_counter-rc_20261203-230807.txt}}

#### `counter-rr`

The same UPDATE after a SELECT in a REPEATABLE READ transaction. PostgreSQL gives 40001 at the UPDATE, and TiDB at COMMIT.

{{par:results/pg17/r2_par_counter-rr_20261203-215829.txt,results/pg18/r2_par_counter-rr_20261203-215912.txt,results/tidb/r2_par_counter-rr_20261203-221008.txt,results/tidb/r2_par_counter-rr_20261203-225526.txt,results/tidb/r2_par_counter-rr_20261203-231102.txt}}

#### `lost-update`

Read the value in READ COMMITTED, add 1 in the app and write it back. Updates are lost on both (this also happens on PostgreSQL, so it is not a difference).

{{par:results/pg17/r2_par_lost-update_20261203-215835.txt,results/pg18/r2_par_lost-update_20261203-215917.txt,results/tidb/r2_par_lost-update_20261203-223429.txt,results/tidb/r2_par_lost-update_20261203-225828.txt,results/tidb/r2_par_lost-update_20261203-231403.txt}}

#### `stock`

`UPDATE r2_par SET n = n - 1 WHERE id = 1 AND n > 0` in autocommit (stock of 400).

{{par:results/pg17/r2_par_stock_20261203-215840.txt,results/pg18/r2_par_stock_20261203-215922.txt,results/tidb/r2_par_stock_20261203-224826.txt,results/tidb/r2_par_stock_20261203-225901.txt,results/tidb/r2_par_stock_20261203-231435.txt}}

#### `stock-rc`

The same UPDATE in a READ COMMITTED transaction.

{{par:results/pg17/r2_par_stock-rc_20261203-215845.txt,results/pg18/r2_par_stock-rc_20261203-215928.txt,results/tidb/r2_par_stock-rc_20261203-223722.txt,results/tidb/r2_par_stock-rc_20261203-230108.txt,results/tidb/r2_par_stock-rc_20261203-231642.txt}}

#### `stock-rr`

The same UPDATE in a REPEATABLE READ transaction (scenario 1). PostgreSQL gives 40001 at the UPDATE, and TiDB at the COMMIT after `UPDATE 1`.

{{par:results/pg17/r2_par_stock-rr_20261203-215850.txt,results/pg18/r2_par_stock-rr_20261203-215933.txt,results/tidb/r2_par_stock-rr_20261203-224016.txt,results/tidb/r2_par_stock-rr_20261203-230404.txt,results/tidb/r2_par_stock-rr_20261203-231937.txt}}

#### `upsert`

`INSERT ... ON CONFLICT (k) DO UPDATE SET n = r2_par_kv.n + 1` in autocommit, with 5 keys.

{{par:results/pg17/r2_par_upsert_20261203-215855.txt,results/pg18/r2_par_upsert_20261203-215937.txt,results/tidb/r2_par_upsert_20261203-224900.txt,results/tidb/r2_par_upsert_20261203-230437.txt,results/tidb/r2_par_upsert_20261203-232010.txt}}

In the first TiDB run of `stock`, the connection dropped partway (2026-12-03 22:34 to 22:35 JST: `08003` 223 times, `08006` 8 times, and `UnknownHostException` on the connection for the final check). This met a stop condition set in advance (the service is unstable), so we stopped there, flagged it, and ran it again after being told to resume. The log of the dropped run is kept in [r2_par_stock_20261203-223512.txt](results/tidb/r2_par_stock_20261203-223512.txt) and is not in the table above.

---

## 5.1: errors in a transaction

### SQL (`sql/r2_txerror.sql`)

What happens after a statement fails inside a transaction (the failed state, COMMIT, SAVEPOINT, READ ONLY).

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_txerror_20261203-183445.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_txerror_20261203-183553.txt}} / TiDB {{runat:results/tidb/r2_txerror_20261203-214918.txt}} |
| What was run | [sql/r2_txerror.sql](sql/r2_txerror.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_txerror_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_txerror_20261203-183445.txt|results/pg18/r2_txerror_20261203-183553.txt}}. Log: [r2_txerror_20261203-183553.txt](results/pg18/r2_txerror_20261203-183553.txt) |

PostgreSQL 17 ([r2_txerror_20261203-183445.txt](results/pg17/r2_txerror_20261203-183445.txt)):

```text
{{body:results/pg17/r2_txerror_20261203-183445.txt}}
```

TiDB ([r2_txerror_20261203-214918.txt](results/tidb/r2_txerror_20261203-214918.txt)):

```text
{{body:results/tidb/r2_txerror_20261203-214918.txt}}
```

### JDBC (`java/TxError.java`)

With pgJDBC, an error inside a transaction is caught and swallowed, and `commit()` is called anyway. This was also run with `autosave=always`.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_txerror_jdbc_20261203-183544.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_txerror_jdbc_20261203-183551.txt}} / TiDB {{runat:results/tidb/r2_txerror_jdbc_20261203-215040.txt}} |
| What was run | [java/TxError.java](java/TxError.java) |
| Reproduced on TiDB | {{same:results/tidb/r2_txerror_jdbc_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_txerror_jdbc_20261203-183544.txt|results/pg18/r2_txerror_jdbc_20261203-183551.txt}}. Log: [r2_txerror_jdbc_20261203-183551.txt](results/pg18/r2_txerror_jdbc_20261203-183551.txt) |

PostgreSQL 17 ([r2_txerror_jdbc_20261203-183544.txt](results/pg17/r2_txerror_jdbc_20261203-183544.txt)):

```text
{{body:results/pg17/r2_txerror_jdbc_20261203-183544.txt}}
```

TiDB ([r2_txerror_jdbc_20261203-215040.txt](results/tidb/r2_txerror_jdbc_20261203-215040.txt)):

```text
{{body:results/tidb/r2_txerror_jdbc_20261203-215040.txt}}
```

---

## 5.2: DDL that is accepted but has no effect

### Constraints and DDL (`sql/r2_ddl.sql`)

This checks whether a constraint stops a violation, not whether the syntax is accepted.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_ddl_20261203-183541.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_ddl_20261203-183547.txt}} / TiDB {{runat:results/tidb/r2_ddl_20261203-215005.txt}} |
| What was run | [sql/r2_ddl.sql](sql/r2_ddl.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_ddl_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_ddl_20261203-183541.txt|results/pg18/r2_ddl_20261203-183547.txt}}. Log: [r2_ddl_20261203-183547.txt](results/pg18/r2_ddl_20261203-183547.txt) |

PostgreSQL 17 ([r2_ddl_20261203-183541.txt](results/pg17/r2_ddl_20261203-183541.txt)):

```text
{{body:results/pg17/r2_ddl_20261203-183541.txt}}
```

TiDB ([r2_ddl_20261203-215005.txt](results/tidb/r2_ddl_20261203-215005.txt)):

```text
{{body:results/tidb/r2_ddl_20261203-215005.txt}}
```

### Deferred foreign keys (`sql/r2_probe_fk.sql`)

When a `DEFERRABLE INITIALLY DEFERRED` foreign key is checked. The official compatibility page says it is accepted but checked immediately.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_probe_fk_20261203-215620.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_fk_20261203-215623.txt}} / TiDB {{runat:results/tidb/r2_probe_fk_20261203-215649.txt}} |
| What was run | [sql/r2_probe_fk.sql](sql/r2_probe_fk.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_probe_fk_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_probe_fk_20261203-215620.txt|results/pg18/r2_probe_fk_20261203-215623.txt}}. Log: [r2_probe_fk_20261203-215623.txt](results/pg18/r2_probe_fk_20261203-215623.txt) |

PostgreSQL 17 ([r2_probe_fk_20261203-215620.txt](results/pg17/r2_probe_fk_20261203-215620.txt)):

```text
{{body:results/pg17/r2_probe_fk_20261203-215620.txt}}
```

TiDB ([r2_probe_fk_20261203-215649.txt](results/tidb/r2_probe_fk_20261203-215649.txt)):

```text
{{body:results/tidb/r2_probe_fk_20261203-215649.txt}}
```

### Statement-level triggers (`sql/r2_probe_trigger.sql`)

How many times a `FOR EACH STATEMENT` trigger fires per statement. The official compatibility page says it runs with row-level semantics.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_probe_trigger_20261203-221204.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_trigger_20261203-221206.txt}} / TiDB {{runat:results/tidb/r2_probe_trigger_20261203-221411.txt}} |
| What was run | [sql/r2_probe_trigger.sql](sql/r2_probe_trigger.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_probe_trigger_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_probe_trigger_20261203-221204.txt|results/pg18/r2_probe_trigger_20261203-221206.txt}}. Log: [r2_probe_trigger_20261203-221206.txt](results/pg18/r2_probe_trigger_20261203-221206.txt) |

PostgreSQL 17 ([r2_probe_trigger_20261203-221204.txt](results/pg17/r2_probe_trigger_20261203-221204.txt)):

```text
{{body:results/pg17/r2_probe_trigger_20261203-221204.txt}}
```

TiDB ([r2_probe_trigger_20261203-221411.txt](results/tidb/r2_probe_trigger_20261203-221411.txt)):

```text
{{body:results/tidb/r2_probe_trigger_20261203-221411.txt}}
```

### Row-level security and column-level GRANT (`sql/r2_rls.sql`)

We created 2 roles (NOLOGIN) and switched between them with `SET ROLE` to check whether row-level security hides the other role's rows and whether column-level GRANT denies access to columns without the privilege. This was done only inside our own instance.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_rls_20261203-220809.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_rls_20261203-220816.txt}} / TiDB {{runat:results/tidb/r2_rls_20261203-222859.txt}} |
| What was run | [sql/r2_rls.sql](sql/r2_rls.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_rls_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_rls_20261203-220809.txt|results/pg18/r2_rls_20261203-220816.txt}}. Log: [r2_rls_20261203-220816.txt](results/pg18/r2_rls_20261203-220816.txt) |

PostgreSQL 17 ([r2_rls_20261203-220809.txt](results/pg17/r2_rls_20261203-220809.txt)):

```text
{{body:results/pg17/r2_rls_20261203-220809.txt}}
```

TiDB ([r2_rls_20261203-222859.txt](results/tidb/r2_rls_20261203-222859.txt)):

```text
{{body:results/tidb/r2_rls_20261203-222859.txt}}
```

### SQL-standard functions without parentheses (`sql/r2_probe_sqlfuncs.sql`)

SQL-standard functions that can be called without parentheses. We looked at them because Flyway 12.11.0 sends `SELECT current_schema` at startup.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_probe_sqlfuncs_20261203-221656.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_sqlfuncs_20261203-221659.txt}} / TiDB {{runat:results/tidb/r2_probe_sqlfuncs_20261203-221713.txt}} |
| What was run | [sql/r2_probe_sqlfuncs.sql](sql/r2_probe_sqlfuncs.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_probe_sqlfuncs_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_probe_sqlfuncs_20261203-221656.txt|results/pg18/r2_probe_sqlfuncs_20261203-221659.txt}}. Log: [r2_probe_sqlfuncs_20261203-221659.txt](results/pg18/r2_probe_sqlfuncs_20261203-221659.txt) |

PostgreSQL 17 ([r2_probe_sqlfuncs_20261203-221656.txt](results/pg17/r2_probe_sqlfuncs_20261203-221656.txt)):

```text
{{body:results/pg17/r2_probe_sqlfuncs_20261203-221656.txt}}
```

TiDB ([r2_probe_sqlfuncs_20261203-221713.txt](results/tidb/r2_probe_sqlfuncs_20261203-221713.txt)):

```text
{{body:results/tidb/r2_probe_sqlfuncs_20261203-221713.txt}}
```
