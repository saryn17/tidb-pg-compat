# Results (round 2, page 6): identifiers, sessions, metadata, JDBC, pg_dump, two-session checks

**English** | [日本語](ROUND2-RESULTS-6.ja.md)

This page has the results of identifiers, session settings, metadata, JDBC's DatabaseMetaData, pg_dump, and the two-session checks of advisory locks, `lock_timeout` and sequences. The environment, the other pages, and how the log excerpts and checks are made are on the [round 2 contents page](ROUND2-RESULTS.md).

## Identifiers, sessions, metadata, JDBC, pg_dump, two-session checks

How these checks were run, and how many times, is at the start of [ROUND2-RESULTS-5.md](ROUND2-RESULTS-5.md).

### Identifiers, schemas, collation (`sql/r2_p1_ident.sql`)

The case of identifiers, schemas and `search_path`, comparison of strings with trailing spaces, LIKE/ILIKE, and the position of NULLs in ordering are the same. What differed:

- The database collation is `C` (the PostgreSQL container: `en_US.utf8`). So `ORDER BY` follows code order, `'a' < 'B'` is f and `'B' < 'a'` is t. Uppercase letters come before lowercase (in the order `A`, `B`, `_x`, `a`, `b`, `z`). For the same reason, the order of a sorted UNIQUE column changes. The order with `COLLATE "C"` is the same on both. On PostgreSQL too, a database created with `C` gives the same order as TiDB
- Errors have no `LINE` and `^` lines

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_p1_ident_20261203-225158.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_ident_20261203-225218.txt}} / TiDB {{runat:results/tidb/r2_p1_ident_20261204-053820.txt}} |
| What was run | [sql/r2_p1_ident.sql](sql/r2_p1_ident.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_p1_ident_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_p1_ident_20261203-225158.txt|results/pg18/r2_p1_ident_20261203-225218.txt}}. Log: [r2_p1_ident_20261203-225218.txt](results/pg18/r2_p1_ident_20261203-225218.txt) |

PostgreSQL 17 ([r2_p1_ident_20261203-225158.txt](results/pg17/r2_p1_ident_20261203-225158.txt)):

```text
{{body:results/pg17/r2_p1_ident_20261203-225158.txt}}
```

TiDB ([r2_p1_ident_20261204-053820.txt](results/tidb/r2_p1_ident_20261204-053820.txt)):

```text
{{body:results/tidb/r2_p1_ident_20261204-053820.txt}}
```

### Advisory locks, LISTEN/NOTIFY, READ ONLY, timeouts (`sql/r2_p1_session.sql`)

The advisory lock functions, LISTEN/NOTIFY in the same session (the notification arrives), READ ONLY transactions and `default_transaction_read_only`, `57014` with `statement_timeout` at 1 second, and the connection being closed (`25P03`) with `idle_in_transaction_session_timeout` at 1 second are the same. What differed:

- No WARNING when releasing an advisory lock that is not held
- The default `statement_timeout` is `43200000ms` (12 hours) and the default `idle_in_transaction_session_timeout` is `300000ms` (5 minutes). PostgreSQL's default for both is 0 (no limit). With the defaults, a connection that keeps a transaction open and does nothing for 5 minutes should be closed (no experiment waited 5 minutes). The compatibility page, the data types page and the FAQ do not give these defaults. The 2 pages below, fetched on 2026-12-04, give defaults, and they differ from the values observed on this instance. The Session Parameters page (https://docs.pingcap.com/tidbcloud/pg-session-parameters/ ) gives `60000ms` as the default of `statement_timeout`. The Limits and Constraints page (https://docs.pingcap.com/tidbcloud/pg-limits-constraints/ ) says "60 seconds by default" in the "Statement timeout" row of its table and "600 seconds (10 minutes) by default" in the "Idle transaction timeout" row. Settings per instance may override them, and which value is the real default has not been checked (No. 30 in FINDINGS.md)
- When the connection is closed, psql shows `SSL connection has been closed unexpectedly` (because the connection uses TLS)

LISTEN/NOTIFY was not checked for notifications to another session.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_p1_session_20261203-225513.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_session_20261203-225552.txt}} / TiDB {{runat:results/tidb/r2_p1_session_20261204-053840.txt}} |
| What was run | [sql/r2_p1_session.sql](sql/r2_p1_session.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_p1_session_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_p1_session_20261203-225513.txt|results/pg18/r2_p1_session_20261203-225552.txt}}. Log: [r2_p1_session_20261203-225552.txt](results/pg18/r2_p1_session_20261203-225552.txt) |

PostgreSQL 17 ([r2_p1_session_20261203-225513.txt](results/pg17/r2_p1_session_20261203-225513.txt)):

```text
{{body:results/pg17/r2_p1_session_20261203-225513.txt}}
```

TiDB ([r2_p1_session_20261204-053840.txt](results/tidb/r2_p1_session_20261204-053840.txt)):

```text
{{body:results/tidb/r2_p1_session_20261204-053840.txt}}
```

### Metadata (`sql/r2_p1_meta.sql`)

`information_schema.columns`, the rows of primary key, foreign key and UNIQUE constraints, `key_column_usage`, `referential_constraints`, `pg_attribute`, `pg_indexes` and `pg_get_serial_sequence` are the same apart from the CHAR and REAL columns. What differed:

- CHAR(3) and REAL columns appear as `character varying` and `double precision` in both `information_schema.columns` and `format_type` (as the type rewriting implies)
- `information_schema.table_constraints` has no NOT NULL rows (PostgreSQL has 4, the same as round 1's Case 3)
- `start_value` and `increment` in `information_schema.sequences` come back as a numeric type (PostgreSQL: a string type)

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_p1_meta_20261203-225716.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_meta_20261203-225718.txt}} / TiDB {{runat:results/tidb/r2_p1_meta_20261204-053852.txt}} |
| What was run | [sql/r2_p1_meta.sql](sql/r2_p1_meta.sql) (with psql's `-a`, so each statement is in the output) |
| Reproduced on TiDB | {{same:results/tidb/r2_p1_meta_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_p1_meta_20261203-225716.txt|results/pg18/r2_p1_meta_20261203-225718.txt}}. Log: [r2_p1_meta_20261203-225718.txt](results/pg18/r2_p1_meta_20261203-225718.txt) |

PostgreSQL 17 ([r2_p1_meta_20261203-225716.txt](results/pg17/r2_p1_meta_20261203-225716.txt)):

```text
{{body:results/pg17/r2_p1_meta_20261203-225716.txt}}
```

TiDB ([r2_p1_meta_20261204-053852.txt](results/tidb/r2_p1_meta_20261204-053852.txt)):

```text
{{body:results/tidb/r2_p1_meta_20261204-053852.txt}}
```

### ENUM, types, timeouts, prepared statements, date-times and metadata seen from JDBC (`java/P1Jdbc.java`)

What pgJDBC sees. Each part prints what the driver returned or the error it raised. The same as PostgreSQL: `getObject`/`getString` of ENUM values, `setQueryTimeout(2)` giving `57014` with the connection still usable, the results of using a PreparedStatement 7 times, adding a column with ALTER TABLE and using it 2 more times, the rows of `getTables`, and the rows of `getColumns` other than CHAR and REAL. What differed:

- `getColumnTypeName` of an ENUM column is `text` (PostgreSQL: the type name `r2_j_prio`). Passing an ENUM argument with `setString` gives `42883` on both, but TiDB's message has `public.` before the type name and no `Position`
- The result of `v::smallint` is INTEGER (int4). `40000::smallint` gives no error, and the driver raises `22003` in `getShort()`
- A CHAR(3) column is VARCHAR and a REAL column is DOUBLE (`getObject` returns a Double, not a Float)
- In an Asia/Tokyo session, `t::text` is `2026-12-03 12:00:00` (PostgreSQL: `2026-12-03 21:00:00+09`). `getString` on the column itself and `getObject(OffsetDateTime)` are the same
- `getDatabaseMajorVersion.Minor` is `17.0`
- DatabaseMetaData's `getPrimaryKeys` gives `42883 function information_schema._pg_expandarray(pg_catalog.int2[]) does not exist`. This part stopped here, so the later calls were checked one at a time in `MetaJdbc` below

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1jdbc_20261203-225902.txt}} / PostgreSQL 18 {{runat:results/pg18/p1jdbc_20261203-225908.txt}} / TiDB {{runat:results/tidb/p1jdbc_20261204-053912.txt}} |
| What was run | [java/P1Jdbc.java](java/P1Jdbc.java) |
| Reproduced on TiDB | {{same:results/tidb/p1jdbc_2*.txt :: 3}} |
| PostgreSQL 18 | The only difference from PostgreSQL 17 is that `getDatabaseMajorVersion.Minor` is `18.7` (checked with a diff; not checked by script at generation). Log: [p1jdbc_20261203-225908.txt](results/pg18/p1jdbc_20261203-225908.txt) |

PostgreSQL 17 ([p1jdbc_20261203-225902.txt](results/pg17/p1jdbc_20261203-225902.txt)):

```text
{{body:results/pg17/p1jdbc_20261203-225902.txt}}
```

TiDB ([p1jdbc_20261204-053912.txt](results/tidb/p1jdbc_20261204-053912.txt)):

```text
{{body:results/tidb/p1jdbc_20261204-053912.txt}}
```

### JDBC DatabaseMetaData one call at a time (`java/MetaJdbc.java`)

Item 7 of `P1Jdbc` stopped at the `getPrimaryKeys` error, so the JDBC DatabaseMetaData calls were run one at a time. On TiDB, `getPrimaryKeys`, `getIndexInfo` and `getBestRowIdentifier` give `42883` (there is no `information_schema._pg_expandarray`). The row count of `getSchemas`, `getTables`, `getColumns`, `getImportedKeys`, `getExportedKeys`, `getCrossReference`, `getVersionColumns`, `getTablePrivileges`, `getColumnPrivileges`, `getProcedures` and `getTypeInfo` are the same as on PostgreSQL. Looking up `pg_catalog.lower` with `getFunctions` gives 3 rows on PostgreSQL and 1 row on TiDB. Which tools use these 3 calls has not been checked. The Spring app's `ddl-auto=validate` passed on TiDB too (the `ddl-auto=validate` section of [ROUND2-RESULTS-4.md](ROUND2-RESULTS-4.md)).

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_meta_jdbc_20261204-055402.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_meta_jdbc_20261204-055406.txt}} / TiDB {{runat:results/tidb/r2_meta_jdbc_20261204-055422.txt}} |
| What was run | [java/MetaJdbc.java](java/MetaJdbc.java) |
| Reproduced on TiDB | {{same:results/tidb/r2_meta_jdbc_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2_meta_jdbc_20261204-055402.txt|results/pg18/r2_meta_jdbc_20261204-055406.txt}}. Log: [r2_meta_jdbc_20261204-055406.txt](results/pg18/r2_meta_jdbc_20261204-055406.txt) |

PostgreSQL 17 ([r2_meta_jdbc_20261204-055402.txt](results/pg17/r2_meta_jdbc_20261204-055402.txt)):

```text
{{body:results/pg17/r2_meta_jdbc_20261204-055402.txt}}
```

TiDB ([r2_meta_jdbc_20261204-055422.txt](results/tidb/r2_meta_jdbc_20261204-055422.txt)):

```text
{{body:results/tidb/r2_meta_jdbc_20261204-055422.txt}}
```

### pg_dump and restoring into PostgreSQL (`harness/run_dump.py`)

With pg_dump 17.12, only `public.r2_dump*` was dumped, schema and data separately, and restored with psql into an empty PostgreSQL 17 database. The dump taken from TiDB restored without errors (2 tables, a sequence, a VIEW, indexes, constraints, data). The differences in the dump contents: there is no `SET default_table_access_method = heap;`, the parentheses in CHECK and VIEW expressions differ (`CHECK ((qty >= 0))` becomes `CHECK (qty >= 0)`, `WHERE (qty > 0)` becomes `WHERE qty > 0`), and `Dumped from database version` is `17.0`.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2_p1_dump_20261203-225955.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_dump_20261203-230204.txt}} / TiDB {{runat:results/tidb/r2_p1_dump_20261204-053956.txt}} |
| What was run | [harness/run_dump.py](harness/run_dump.py) |
| Reproduced on TiDB | {{same:results/tidb/r2_p1_dump_2*.txt :: 3}} |
| PostgreSQL 18 | pg_dump 17.12 refuses PostgreSQL 18 with `server version mismatch`, so no dump could be taken. Log: [r2_p1_dump_20261203-230204.txt](results/pg18/r2_p1_dump_20261203-230204.txt) |

PostgreSQL 17 ([r2_p1_dump_20261203-225955.txt](results/pg17/r2_p1_dump_20261203-225955.txt)):

```text
{{body:results/pg17/r2_p1_dump_20261203-225955.txt}}
```

TiDB ([r2_p1_dump_20261204-053956.txt](results/tidb/r2_p1_dump_20261204-053956.txt)):

```text
{{body:results/tidb/r2_p1_dump_20261204-053956.txt}}
```

### `p1-adv-session`

Session-level advisory locks. While A holds the lock, B's `pg_try_advisory_lock` is f, and `pg_advisory_lock` waits until A releases it. No transaction is opened, so the isolation level is not used.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-adv-session_RR_run1_20261203-225530.txt}} / TiDB {{runat:results/tidb/p1-adv-session_RR_run1_20261204-054841.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/p1-adv-session_RR_run1_20261203-225530.json|results/tidb/p1-adv-session_RR_run1_20261204-054841.json}} |
| Reproduced on TiDB | {{same:results/tidb/p1-adv-session_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-adv-session_RR_run1_20261203-225530.json|results/pg18/p1-adv-session_RR_run1_20261203-225608.json}} |

TiDB ([p1-adv-session_RR_run1_20261204-054841.txt](results/tidb/p1-adv-session_RR_run1_20261204-054841.txt); PostgreSQL 17: [p1-adv-session_RR_run1_20261203-225530.txt](results/pg17/p1-adv-session_RR_run1_20261203-225530.txt)):

```text
{{steps:results/tidb/p1-adv-session_RR_run1_20261204-054841.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-adv-session_RC_run1_20261203-225521.txt}} / TiDB {{runat:results/tidb/p1-adv-session_RC_run1_20261204-054801.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/p1-adv-session_RC_run1_20261203-225521.json|results/tidb/p1-adv-session_RC_run1_20261204-054801.json}} |
| Reproduced on TiDB | {{same:results/tidb/p1-adv-session_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-adv-session_RC_run1_20261203-225521.json|results/pg18/p1-adv-session_RC_run1_20261203-225600.json}} |

TiDB ([p1-adv-session_RC_run1_20261204-054801.txt](results/tidb/p1-adv-session_RC_run1_20261204-054801.txt); PostgreSQL 17: [p1-adv-session_RC_run1_20261203-225521.txt](results/pg17/p1-adv-session_RC_run1_20261203-225521.txt)):

```text
{{steps:results/tidb/p1-adv-session_RC_run1_20261204-054801.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/p1-adv-session_RR_run1_20261204-054841.txt}}
```

### `p1-adv-xact`

Transaction-level advisory locks. The lock is held until A's COMMIT, and B's `pg_advisory_xact_lock` waits until A's COMMIT.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-adv-xact_RR_run1_20261203-225546.txt}} / TiDB {{runat:results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/p1-adv-xact_RR_run1_20261203-225546.json|results/tidb/p1-adv-xact_RR_run1_20261204-055004.json}} |
| Reproduced on TiDB | {{same:results/tidb/p1-adv-xact_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-adv-xact_RR_run1_20261203-225546.json|results/pg18/p1-adv-xact_RR_run1_20261203-225624.json}} |

TiDB ([p1-adv-xact_RR_run1_20261204-055004.txt](results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt); PostgreSQL 17: [p1-adv-xact_RR_run1_20261203-225546.txt](results/pg17/p1-adv-xact_RR_run1_20261203-225546.txt)):

```text
{{steps:results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-adv-xact_RC_run1_20261203-225538.txt}} / TiDB {{runat:results/tidb/p1-adv-xact_RC_run1_20261204-054922.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/p1-adv-xact_RC_run1_20261203-225538.json|results/tidb/p1-adv-xact_RC_run1_20261204-054922.json}} |
| Reproduced on TiDB | {{same:results/tidb/p1-adv-xact_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-adv-xact_RC_run1_20261203-225538.json|results/pg18/p1-adv-xact_RC_run1_20261203-225616.json}} |

TiDB ([p1-adv-xact_RC_run1_20261204-054922.txt](results/tidb/p1-adv-xact_RC_run1_20261204-054922.txt); PostgreSQL 17: [p1-adv-xact_RC_run1_20261203-225538.txt](results/pg17/p1-adv-xact_RC_run1_20261203-225538.txt)):

```text
{{steps:results/tidb/p1-adv-xact_RC_run1_20261204-054922.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt}}
```

### `p1-lock-timeout`

B sets `lock_timeout = '1s'` and updates the row that A is updating.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-lock-timeout_RR_run1_20261203-225437.txt}} / TiDB {{runat:results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt}} |
| PostgreSQL 17 vs TiDB | On both, B's UPDATE (step 5) gives `55P03` after about 1 second. The `CONTEXT:  while updating tuple (0,1) in relation "r2_items"` line in PostgreSQL's error is not there on TiDB. The final value is 5 on both |
| Reproduced on TiDB | {{same:results/tidb/p1-lock-timeout_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-lock-timeout_RR_run1_20261203-225437.json|results/pg18/p1-lock-timeout_RR_run1_20261203-225632.json}} |

PostgreSQL 17 ([p1-lock-timeout_RR_run1_20261203-225437.txt](results/pg17/p1-lock-timeout_RR_run1_20261203-225437.txt)):

```text
{{steps:results/pg17/p1-lock-timeout_RR_run1_20261203-225437.txt}}
```

TiDB ([p1-lock-timeout_RR_run1_20261204-055114.txt](results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt)):

```text
{{steps:results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-lock-timeout_RC_run1_20261203-225433.txt}} / TiDB {{runat:results/tidb/p1-lock-timeout_RC_run1_20261204-055042.txt}} |
| PostgreSQL 17 vs TiDB | The same as REPEATABLE READ. The only difference is the `CONTEXT` line |
| Reproduced on TiDB | {{same:results/tidb/p1-lock-timeout_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-lock-timeout_RC_run1_20261203-225433.json|results/pg18/p1-lock-timeout_RC_run1_20261203-225628.json}} |

PostgreSQL 17 ([p1-lock-timeout_RC_run1_20261203-225433.txt](results/pg17/p1-lock-timeout_RC_run1_20261203-225433.txt)):

```text
{{steps:results/pg17/p1-lock-timeout_RC_run1_20261203-225433.txt}}
```

TiDB ([p1-lock-timeout_RC_run1_20261204-055042.txt](results/tidb/p1-lock-timeout_RC_run1_20261204-055042.txt)):

```text
{{steps:results/tidb/p1-lock-timeout_RC_run1_20261204-055042.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt}}
```

### `p1-seq`

2 sessions take numbers alternately from SERIAL, IDENTITY and a plain sequence. A rolls back 1 row, and 1 row of B fails with a NOT NULL violation.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-seq_RR_run1_20261203-225443.txt}} / TiDB {{runat:results/tidb/p1-seq_RR_run1_20261204-055230.txt}} |
| PostgreSQL 17 vs TiDB | Within a few alternating rounds with 2 sessions, the numbers are the same on both (SERIAL gives 1 to 4, then skips the rolled-back 5 and the failed 6 and gives 7 and 8; IDENTITY gives 1 to 3, and the sequence 1 to 3). The only difference is that the error of the NOT NULL violation (step 10) has no `SCHEMA NAME`, `TABLE NAME` or `COLUMN NAME` fields. The case where several nodes reserve ranges of numbers in bulk, which tends to cause problems in a distributed DB, was not tried |
| Reproduced on TiDB | {{same:results/tidb/p1-seq_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-seq_RR_run1_20261203-225443.json|results/pg18/p1-seq_RR_run1_20261203-225638.json}} |

PostgreSQL 17 ([p1-seq_RR_run1_20261203-225443.txt](results/pg17/p1-seq_RR_run1_20261203-225443.txt)):

```text
{{steps:results/pg17/p1-seq_RR_run1_20261203-225443.txt}}
```

TiDB ([p1-seq_RR_run1_20261204-055230.txt](results/tidb/p1-seq_RR_run1_20261204-055230.txt)):

```text
{{steps:results/tidb/p1-seq_RR_run1_20261204-055230.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/p1-seq_RC_run1_20261203-225440.txt}} / TiDB {{runat:results/tidb/p1-seq_RC_run1_20261204-055148.txt}} |
| PostgreSQL 17 vs TiDB | The same as REPEATABLE READ |
| Reproduced on TiDB | {{same:results/tidb/p1-seq_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/p1-seq_RC_run1_20261203-225440.json|results/pg18/p1-seq_RC_run1_20261203-225635.json}} |

PostgreSQL 17 ([p1-seq_RC_run1_20261203-225440.txt](results/pg17/p1-seq_RC_run1_20261203-225440.txt)):

```text
{{steps:results/pg17/p1-seq_RC_run1_20261203-225440.txt}}
```

TiDB ([p1-seq_RC_run1_20261204-055148.txt](results/tidb/p1-seq_RC_run1_20261204-055148.txt)):

```text
{{steps:results/tidb/p1-seq_RC_run1_20261204-055148.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/p1-seq_RR_run1_20261204-055230.txt}}
```
