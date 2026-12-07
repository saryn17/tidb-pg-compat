# Results (round 5): comparison with Aurora DSQL

**English** | [日本語](ROUND5-RESULTS.ja.md)

This page has the results of running the steps behind findings No. 11 and No. 12 in [FINDINGS.md](FINDINGS.md) on Amazon Aurora DSQL, set next to the PostgreSQL 17 and TiDB logs of rounds 1 and 2. No. 11: in REPEATABLE READ, `SELECT ... FOR UPDATE` returns an old value and `40001` comes at COMMIT. No. 12: an UPDATE in REPEATABLE READ reports success, and `40001` comes at COMMIT. The Aurora DSQL documentation says that `SELECT ... FOR UPDATE` takes no lock and that conflicts are found at commit time ([Concurrency control in Aurora DSQL](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/working-with-concurrency-control.html)). It does not say which value `FOR UPDATE` returns for a row that another transaction changed and committed after the snapshot.

Only the four existing scenarios were run on DSQL, without changes. PostgreSQL 17 and TiDB were not run again. Their logs are linked, and the claims about them are checked by script on those logs. The DSQL results are not added to the numbered findings.

The format is the same as [ROUND3-RESULTS.md](ROUND3-RESULTS.md). The log excerpts were embedded by script from the files in `results/`. The 3-run match, the expected values, whether a step waited, the number of logs and the exit code at the end of each log were checked by script at generation. If any of them does not hold, generation stops.

## Environment

- Aurora DSQL: a single-Region cluster in us-east-1. The connection uses the `admin` role and an IAM auth token that the AWS CLI made on this machine (valid for 15 minutes). Server: {{server:results/dsql/*.txt}}
- psql is the same `postgres:17.12` image as for the other targets, with `sslmode=verify-full`
- Each scenario was run 3 times on DSQL in REPEATABLE READ. The wait threshold is 5 seconds, as in rounds 1 and 2: a step with no reply within 5 seconds is recorded as waiting
- PostgreSQL 17 is 17.12 in local Docker. TiDB is TiDB Cloud Starter (PostgreSQL compatible, us-east-1). Their logs are from rounds 1 and 2. PostgreSQL 17 ran the three round 2 scenarios once each

## When the snapshot is taken

The DSQL documentation says: "For explicit transactions, Aurora DSQL takes a snapshot when it processes `BEGIN` or `START TRANSACTION`. This differs from PostgreSQL, where a `REPEATABLE READ` transaction takes its snapshot when the first statement that requires one runs." In all four scenarios, B's `BEGIN` is step 2 and B's first statement is step 4. A's COMMIT is step 5, 5, 7 and 6, in the order of the scenarios below. Both points come before A's COMMIT, so in all three databases A's change is committed after B's snapshot.

## Precheck (once)

`sql/r5_dsql_precheck.sql`, run at {{runat:results/dsql/r5_dsql_precheck_20261205-161635.txt}} ([r5_dsql_precheck_20261205-161635.txt](results/dsql/r5_dsql_precheck_20261205-161635.txt)):

```text
{{body:results/dsql/r5_dsql_precheck_20261205-161635.txt}}
```

- Checked by script: {{expectl:results/dsql/r5_dsql_precheck_*.txt :: =PostgreSQL 16 :: =repeatable read :: #1 =BEGIN :: 0A000: Unsupported isolation level: READ COMMITTED}}
- `BEGIN ISOLATION LEVEL REPEATABLE READ` was accepted. `BEGIN ISOLATION LEVEL READ COMMITTED` gave `0A000`. For `BEGIN`, the [supported SQL page](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/working-with-postgresql-compatibility-supported-sql-features.html) lists `ISOLATION LEVEL REPEATABLE READ` only
- The `rc_ok` row comes from a SELECT that ran on its own after the failed BEGIN, not inside a READ COMMITTED transaction. The COMMIT after it printed `25P01: there is no transaction in progress`

## Summary

| Scenario (finding) | Database | Did B's `FOR UPDATE` or UPDATE wait? | What B got | B's UPDATE | Statement that gave `40001` | Final value |
|---|---|---|---|---|---|---|
| `mr-forupdate` (No. 11) | PostgreSQL 17 | Waited for A's COMMIT | Nothing. The `FOR UPDATE` itself failed | Not run (`25P02`, the transaction had failed) | B's `FOR UPDATE` (step 4) | `v = 1` |
| | TiDB | Waited for A's COMMIT | `(1, 0)`, the value before A's change | `UPDATE 1` | B's COMMIT (step 9) | `v = 1` |
| | Aurora DSQL | Did not wait | `(1, 0)`, the value before A's change | `UPDATE 1` | B's COMMIT (step 9) | `v = 1` |
| `r2-cx-c-lock` (No. 11) | PostgreSQL 17 | Waited for A's COMMIT. C's UPDATE (step 7) did not wait | Nothing. The `FOR UPDATE` itself failed | None in this scenario | B's `FOR UPDATE` (step 4) | `v = 101` |
| | TiDB | Waited for A's COMMIT. C's UPDATE (step 7) waited for B's COMMIT | `(1, 0)` | None in this scenario | B's COMMIT (step 9) | `v = 101` |
| | Aurora DSQL | Did not wait. C's UPDATE (step 7) did not wait | `(1, 0)` | None in this scenario | B's COMMIT (step 9) | `v = 101` |
| `r2-c7-returning` (No. 12) | PostgreSQL 17 | B's UPDATE waited for A's COMMIT | Nothing. The UPDATE failed | `40001` | B's UPDATE (step 6) | `balance = 90` |
| | TiDB | B's UPDATE waited for A's COMMIT | `RETURNING` 80, and 80 from B's SELECT (step 9) | `UPDATE 1` | B's COMMIT (step 10) | `balance = 90` |
| | Aurora DSQL | Did not wait | `RETURNING` 80, and 80 from B's SELECT (step 9) | `UPDATE 1` | B's COMMIT (step 10) | `balance = 90` |
| `r2-version` (No. 12) | PostgreSQL 17 | Did not wait (A had already committed) | Nothing. The UPDATE failed | `40001` | B's UPDATE (step 7) | `qty = 5, version = 1` |
| | TiDB | Did not wait | The row still matched `version = 0` | `UPDATE 1` | B's COMMIT (step 8) | `qty = 5, version = 1` |
| | Aurora DSQL | Did not wait | The row still matched `version = 0` | `UPDATE 1` | B's COMMIT (step 8) | `qty = 5, version = 1` |

## TiDB and DSQL: what was the same and what differed

The same in all four scenarios:

- B's `FOR UPDATE`, B's `UPDATE ... RETURNING` and B's `UPDATE ... WHERE version = 0` worked on the value from before A's commit, and reported success
- `40001` came at B's COMMIT, not at the statement that read or wrote the row
- The final values were the same as on PostgreSQL 17

Different:

- Waiting. On TiDB, B's `FOR UPDATE` (`mr-forupdate`, `r2-cx-c-lock`) and B's UPDATE (`r2-c7-returning`) waited until A's COMMIT, and C's UPDATE in `r2-cx-c-lock` waited until B's COMMIT. On DSQL, no step waited
- The text of the `40001` error. TiDB printed `could not serialize access due to concurrent update`, the same text as PostgreSQL. DSQL printed `change conflicts with another transaction (OC000)`

## The DSQL documentation and the measurements

- [Concurrency control in Aurora DSQL](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/working-with-concurrency-control.html) says of `SELECT ... FOR UPDATE`: "Declares that Aurora DSQL adjudicates the selected rows as if the transaction writes to them. If another transaction runs `UPDATE`, `DELETE`, `SELECT ... FOR UPDATE`, or `SELECT ... FOR KEY SHARE` on the same row and commits first, the transaction that ran `SELECT ... FOR UPDATE` fails with an `OC000` response." In `r2-cx-c-lock`, B wrote nothing after its `FOR UPDATE`, and its COMMIT failed with `OC000`
- The page does not say which value `FOR UPDATE` returns. On DSQL it returned the value from before A's commit (`mr-forupdate`, `r2-cx-c-lock`)
- The page shows the error as `ERROR: change conflicts with another transaction (OC000) (SQLSTATE 40001)`. psql, which runs with `VERBOSITY=verbose` here, printed `ERROR:  40001: change conflicts with another transaction (OC000)`. The SQLSTATE and the message are the same
- No sentence on the pages cited here disagreed with the measurements

## Scenarios

### `mr-forupdate` (No. 11)

A changes the row and does not commit yet. B runs `SELECT ... WHERE v = 0 FOR UPDATE`, which only the old version of the row matches. A commits. B reads the table, updates the row and commits.

- Run at (DSQL): {{runat:results/dsql/mr-forupdate_RR_run1_20261205-161706.txt}}
- Reproduced on DSQL: {{same:results/dsql/mr-forupdate_RR_run*.json :: 3}}
- DSQL, checked by script: {{waited:results/dsql/mr-forupdate_RR_run*.json :: 4 :: no}}; {{expect:results/dsql/mr-forupdate_RR_run*.json :: 4 :: !ERROR :: =1 | 0}}; {{expect:results/dsql/mr-forupdate_RR_run*.json :: 8 :: =UPDATE 1}}; {{expect:results/dsql/mr-forupdate_RR_run*.json :: 9 :: 40001 :: OC000}}; {{expect:results/dsql/mr-forupdate_RR_run*.json :: 10 :: =1 | 1}}
- PostgreSQL 17, checked by script ([run 1](results/pg17/mr-forupdate_RR_run1_20261203-172427.txt)): {{waited:results/pg17/mr-forupdate_RR_run*.json :: 4 :: yes}}; {{expect:results/pg17/mr-forupdate_RR_run*.json :: 4 :: 40001}}; {{expect:results/pg17/mr-forupdate_RR_run*.json :: 8 :: 25P02}}; {{expect:results/pg17/mr-forupdate_RR_run*.json :: 10 :: =1 | 1}}
- TiDB, checked by script ([run 1](results/tidb/mr-forupdate_RR_run1_20261203-172641.txt)): {{waited:results/tidb/mr-forupdate_RR_run*.json :: 4 :: yes}}; {{expect:results/tidb/mr-forupdate_RR_run*.json :: 4 :: !ERROR :: =1 | 0}}; {{expect:results/tidb/mr-forupdate_RR_run*.json :: 8 :: =UPDATE 1}}; {{expect:results/tidb/mr-forupdate_RR_run*.json :: 9 :: 40001}}; {{expect:results/tidb/mr-forupdate_RR_run*.json :: 10 :: =1 | 1}}. These round 1 logs have no TiDB build in their header

DSQL ([mr-forupdate_RR_run1_20261205-161706.txt](results/dsql/mr-forupdate_RR_run1_20261205-161706.txt)):

```text
{{steps:results/dsql/mr-forupdate_RR_run1_20261205-161706.txt}}
```

Setup (DSQL, run 1):

```text
{{prep:results/dsql/mr-forupdate_RR_run1_20261205-161706.txt}}
```

### `r2-cx-c-lock` (No. 11)

As `mr-forupdate`, but B locks the row by its key (`WHERE id = 1 FOR UPDATE`). After B's `FOR UPDATE` returns, a third session C updates the same row without a transaction block.

- Run at (DSQL): {{runat:results/dsql/r2-cx-c-lock_RR_run1_20261205-161759.txt}}
- Reproduced on DSQL: {{same:results/dsql/r2-cx-c-lock_RR_run*.json :: 3}}
- DSQL, checked by script: {{waited:results/dsql/r2-cx-c-lock_RR_run*.json :: 4 :: no}}; {{waited:results/dsql/r2-cx-c-lock_RR_run*.json :: 7 :: no}}; {{expect:results/dsql/r2-cx-c-lock_RR_run*.json :: 4 :: !ERROR :: =1 | 0}}; {{expect:results/dsql/r2-cx-c-lock_RR_run*.json :: 7 :: =UPDATE 1}}; {{expect:results/dsql/r2-cx-c-lock_RR_run*.json :: 9 :: 40001 :: OC000}}; {{expect:results/dsql/r2-cx-c-lock_RR_run*.json :: 11 :: =1 | 101}}
- PostgreSQL 17, checked by script ([run 1](results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.txt)): {{waited:results/pg17/r2-cx-c-lock_RR_run*.json :: 4 :: yes}}; {{waited:results/pg17/r2-cx-c-lock_RR_run*.json :: 7 :: no}}; {{expect:results/pg17/r2-cx-c-lock_RR_run*.json :: 4 :: 40001}}; {{expect:results/pg17/r2-cx-c-lock_RR_run*.json :: 11 :: =1 | 101}}
- TiDB, checked by script ([run 1](results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt)): {{waited:results/tidb/r2-cx-c-lock_RR_run*.json :: 4 :: yes}}; {{waited:results/tidb/r2-cx-c-lock_RR_run*.json :: 7 :: yes}}; {{expect:results/tidb/r2-cx-c-lock_RR_run*.json :: 4 :: !ERROR :: =1 | 0}}; {{expect:results/tidb/r2-cx-c-lock_RR_run*.json :: 9 :: 40001}}; {{expect:results/tidb/r2-cx-c-lock_RR_run*.json :: 11 :: =1 | 101}}. TiDB build: {{build:results/tidb/r2-cx-c-lock_RR_run*.txt}}

DSQL ([r2-cx-c-lock_RR_run1_20261205-161759.txt](results/dsql/r2-cx-c-lock_RR_run1_20261205-161759.txt)):

```text
{{steps:results/dsql/r2-cx-c-lock_RR_run1_20261205-161759.txt}}
```

### `r2-c7-returning` (No. 12)

A and B read the balance (100). A subtracts 10 and has not committed. B subtracts 20 with `RETURNING`. A commits. B reads the balance again and commits.

- Run at (DSQL): {{runat:results/dsql/r2-c7-returning_RR_run1_20261205-161837.txt}}
- Reproduced on DSQL: {{same:results/dsql/r2-c7-returning_RR_run*.json :: 3}}
- DSQL, checked by script: {{waited:results/dsql/r2-c7-returning_RR_run*.json :: 6 :: no}}; {{expect:results/dsql/r2-c7-returning_RR_run*.json :: 6 :: =80 :: =UPDATE 1}}; {{expect:results/dsql/r2-c7-returning_RR_run*.json :: 9 :: =80}}; {{expect:results/dsql/r2-c7-returning_RR_run*.json :: 10 :: 40001 :: OC000}}; {{expect:results/dsql/r2-c7-returning_RR_run*.json :: 11 :: =90}}
- PostgreSQL 17, checked by script ([run 1](results/pg17/r2-c7-returning_RR_run1_20261203-182328.txt)): {{waited:results/pg17/r2-c7-returning_RR_run*.json :: 6 :: yes}}; {{expect:results/pg17/r2-c7-returning_RR_run*.json :: 6 :: 40001}}; {{expect:results/pg17/r2-c7-returning_RR_run*.json :: 11 :: =90}}
- TiDB, checked by script ([run 1](results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt)): {{waited:results/tidb/r2-c7-returning_RR_run*.json :: 6 :: yes}}; {{expect:results/tidb/r2-c7-returning_RR_run*.json :: 6 :: =80 :: =UPDATE 1}}; {{expect:results/tidb/r2-c7-returning_RR_run*.json :: 9 :: =80}}; {{expect:results/tidb/r2-c7-returning_RR_run*.json :: 10 :: 40001}}; {{expect:results/tidb/r2-c7-returning_RR_run*.json :: 11 :: =90}}. TiDB build: {{build:results/tidb/r2-c7-returning_RR_run*.txt}}

DSQL ([r2-c7-returning_RR_run1_20261205-161837.txt](results/dsql/r2-c7-returning_RR_run1_20261205-161837.txt)):

```text
{{steps:results/dsql/r2-c7-returning_RR_run1_20261205-161837.txt}}
```

### `r2-version` (No. 12)

Optimistic locking with a `version` column, as JPA's `@Version` does. A and B read version 0. A updates with `WHERE version = 0` and commits. Then B updates with `WHERE version = 0` and commits.

- Run at (DSQL): {{runat:results/dsql/r2-version_RR_run1_20261205-161907.txt}}
- Reproduced on DSQL: {{same:results/dsql/r2-version_RR_run*.json :: 3}}
- DSQL, checked by script: {{waited:results/dsql/r2-version_RR_run*.json :: 7 :: no}}; {{expect:results/dsql/r2-version_RR_run*.json :: 7 :: =UPDATE 1}}; {{expect:results/dsql/r2-version_RR_run*.json :: 8 :: 40001 :: OC000}}; {{expect:results/dsql/r2-version_RR_run*.json :: 9 :: =5 |       1}}
- PostgreSQL 17, checked by script ([run 1](results/pg17/r2-version_RR_run1_20261203-182718.txt)): {{waited:results/pg17/r2-version_RR_run*.json :: 7 :: no}}; {{expect:results/pg17/r2-version_RR_run*.json :: 7 :: 40001}}; {{expect:results/pg17/r2-version_RR_run*.json :: 9 :: =5 |       1}}
- TiDB, checked by script ([run 1](results/tidb/r2-version_RR_run1_20261203-185954.txt)): {{waited:results/tidb/r2-version_RR_run*.json :: 7 :: no}}; {{expect:results/tidb/r2-version_RR_run*.json :: 7 :: =UPDATE 1}}; {{expect:results/tidb/r2-version_RR_run*.json :: 8 :: 40001}}; {{expect:results/tidb/r2-version_RR_run*.json :: 9 :: =5 |       1}}. TiDB build: {{build:results/tidb/r2-version_RR_run*.txt}}

DSQL ([r2-version_RR_run1_20261205-161907.txt](results/dsql/r2-version_RR_run1_20261205-161907.txt)):

```text
{{steps:results/dsql/r2-version_RR_run1_20261205-161907.txt}}
```

## Cleanup

`sql/r5_dsql_cleanup.sql`, run at {{runat:results/dsql/r5_dsql_cleanup_20261205-161941.txt}} ([r5_dsql_cleanup_20261205-161941.txt](results/dsql/r5_dsql_cleanup_20261205-161941.txt)):

```text
{{body:results/dsql/r5_dsql_cleanup_20261205-161941.txt}}
```

- Checked by script: {{expectl:results/dsql/r5_dsql_cleanup_*.txt :: #3 =DROP TABLE :: =(0 rows) :: !ERROR}}

## Commands

```text
python -I -X utf8 harness/run_single.py dsql sql/r5_dsql_precheck.sql
python -I -X utf8 harness/run_two.py dsql mr-forupdate RR --runs 3
python -I -X utf8 harness/run_two.py dsql r2-cx-c-lock RR --runs 3
python -I -X utf8 harness/run_two.py dsql r2-c7-returning RR --runs 3
python -I -X utf8 harness/run_two.py dsql r2-version RR --runs 3
python -I -X utf8 harness/run_single.py dsql sql/r5_dsql_cleanup.sql
```

`harness/common.py` reads `DSQLPG_HOST`, `DSQLPG_REGION` and `DSQLPG_AWS_PROFILE` from `.env` and makes the token with `aws dsql generate-db-connect-admin-auth-token`. In the logs, the token, the host, the cluster id and the access key id in the token are replaced with `<redacted>`. To check the cost, `EXPLAIN ANALYZE VERBOSE` was run once after `mr-forupdate`. It ran on a `SELECT` of `t_lock`, and on a `FOR UPDATE` and an `UPDATE` of `t_lock` inside a transaction that was rolled back. Its output (the DPU estimate of each statement) is not saved.
