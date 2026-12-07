# Results (round 2, page 2): two-session experiments

**English** | [日本語](ROUND2-RESULTS-2.ja.md)

This page has the results of sending statements in turn from two sessions: what the app sees before COMMIT, and how locks and 40001 behave (areas P0-3 and 3.2). The environment, the other pages, and how the log excerpts and checks are made are on the [round 2 contents page](ROUND2-RESULTS.md).

## P0-3 and 3.2: two-session experiments

Experiments with two sessions (some with three). Each scenario was run in REPEATABLE READ and in READ COMMITTED. The steps are in `harness/scenarios.py`, and the log has the SQL sent at each step. In the tables, "PostgreSQL 17 vs TiDB" gives the check result where they match and a summary of the difference where they differ.

### What the app sees before COMMIT (P0-3)

Round 1 showed that TiDB's REPEATABLE READ returns 40001 at COMMIT. This looks at what values the app receives before that.

### `r2-c7-returning`

`RETURNING` was added to the UPDATEs of Case 7-2, and a SELECT was added inside B after B's UPDATE. The balance starts at 100, A subtracts 10 and B subtracts 20.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-c7-returning_RR_run1_20261203-182328.txt}} / TiDB {{runat:results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's UPDATE (step 6) waits for A, then gives `40001`. On TiDB, step 6 waits for A, then gives `UPDATE 1`, and `RETURNING` is 80 (100 from the snapshot minus 20, not the 90 that A committed). The SELECT at step 9 is also 80. `40001` at COMMIT. The final value is 90 on both |
| Reproduced on TiDB | {{same:results/tidb/r2-c7-returning_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-c7-returning_RR_run1_20261203-182328.json|results/pg18/r2-c7-returning_RR_run1_20261203-182834.json}} |

PostgreSQL 17 ([r2-c7-returning_RR_run1_20261203-182328.txt](results/pg17/r2-c7-returning_RR_run1_20261203-182328.txt)):

```text
{{steps:results/pg17/r2-c7-returning_RR_run1_20261203-182328.txt}}
```

TiDB ([r2-c7-returning_RR_run1_20261203-182844.txt](results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt)):

```text
{{steps:results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-c7-returning_RC_run1_20261203-182335.txt}} / TiDB {{runat:results/tidb/r2-c7-returning_RC_run1_20261203-182934.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-c7-returning_RC_run1_20261203-182335.json|results/tidb/r2-c7-returning_RC_run1_20261203-182934.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-c7-returning_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-c7-returning_RC_run1_20261203-182335.json|results/pg18/r2-c7-returning_RC_run1_20261203-182842.json}} |

TiDB ([r2-c7-returning_RC_run1_20261203-182934.txt](results/tidb/r2-c7-returning_RC_run1_20261203-182934.txt); PostgreSQL 17: [r2-c7-returning_RC_run1_20261203-182335.txt](results/pg17/r2-c7-returning_RC_run1_20261203-182335.txt)):

```text
{{steps:results/tidb/r2-c7-returning_RC_run1_20261203-182934.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt}}
```

### `r2-mr-returning`

`RETURNING` was added to B's UPDATE in round 1's minimal repro `mr-forupdate`, followed by a SELECT.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-mr-returning_RR_run1_20261203-182343.txt}} / TiDB {{runat:results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's `FOR UPDATE` (step 4) waits for A, then gives `40001`. On TiDB, step 4 waits for A, then returns `(1, 0)`, the SELECT at step 7 is also 0, the UPDATE at step 8 gives `UPDATE 1` with `RETURNING` 10, and step 9 is 10. `40001` at COMMIT. The final value is 1 on both |
| Reproduced on TiDB | {{same:results/tidb/r2-mr-returning_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-mr-returning_RR_run1_20261203-182343.json|results/pg18/r2-mr-returning_RR_run1_20261203-182851.json}} |

PostgreSQL 17 ([r2-mr-returning_RR_run1_20261203-182343.txt](results/pg17/r2-mr-returning_RR_run1_20261203-182343.txt)):

```text
{{steps:results/pg17/r2-mr-returning_RR_run1_20261203-182343.txt}}
```

TiDB ([r2-mr-returning_RR_run1_20261203-183025.txt](results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt)):

```text
{{steps:results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-mr-returning_RC_run1_20261203-182351.txt}} / TiDB {{runat:results/tidb/r2-mr-returning_RC_run1_20261203-183117.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-mr-returning_RC_run1_20261203-182351.json|results/tidb/r2-mr-returning_RC_run1_20261203-183117.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-mr-returning_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-mr-returning_RC_run1_20261203-182351.json|results/pg18/r2-mr-returning_RC_run1_20261203-182859.json}} |

TiDB ([r2-mr-returning_RC_run1_20261203-183117.txt](results/tidb/r2-mr-returning_RC_run1_20261203-183117.txt); PostgreSQL 17: [r2-mr-returning_RC_run1_20261203-182351.txt](results/pg17/r2-mr-returning_RC_run1_20261203-182351.txt)):

```text
{{steps:results/tidb/r2-mr-returning_RC_run1_20261203-183117.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt}}
```

### Control experiments (3.2)

The round 1 hypothesis (TiDB turns lock conflicts in REPEATABLE READ into 40001 at COMMIT) was tested by changing one condition at a time. Experiments with a third session C were added to the control experiments that review 2 proposed.

### `r2-cx-plain`

B reads with a plain SELECT instead of `FOR UPDATE`, then updates the same row.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-plain_RR_run1_20261203-182354.txt}} / TiDB {{runat:results/tidb/r2-cx-plain_RR_run1_20261203-183205.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, the UPDATE at step 8 gives `40001`. On TiDB, step 8 gives `UPDATE 1` (`RETURNING` is 10), and COMMIT gives `40001`. The final value is 1 on both |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-plain_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-plain_RR_run1_20261203-182354.json|results/pg18/r2-cx-plain_RR_run1_20261203-182902.json}} |

PostgreSQL 17 ([r2-cx-plain_RR_run1_20261203-182354.txt](results/pg17/r2-cx-plain_RR_run1_20261203-182354.txt)):

```text
{{steps:results/pg17/r2-cx-plain_RR_run1_20261203-182354.txt}}
```

TiDB ([r2-cx-plain_RR_run1_20261203-183205.txt](results/tidb/r2-cx-plain_RR_run1_20261203-183205.txt)):

```text
{{steps:results/tidb/r2-cx-plain_RR_run1_20261203-183205.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-plain_RC_run1_20261203-182357.txt}} / TiDB {{runat:results/tidb/r2-cx-plain_RC_run1_20261203-183243.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-plain_RC_run1_20261203-182357.json|results/tidb/r2-cx-plain_RC_run1_20261203-183243.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-plain_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-plain_RC_run1_20261203-182357.json|results/pg18/r2-cx-plain_RC_run1_20261203-182905.json}} |

TiDB ([r2-cx-plain_RC_run1_20261203-183243.txt](results/tidb/r2-cx-plain_RC_run1_20261203-183243.txt); PostgreSQL 17: [r2-cx-plain_RC_run1_20261203-182357.txt](results/pg17/r2-cx-plain_RC_run1_20261203-182357.txt)):

```text
{{steps:results/tidb/r2-cx-plain_RC_run1_20261203-183243.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-plain_RR_run1_20261203-183205.txt}}
```

### `r2-cx-plain-nowrite`

B reads with a plain SELECT and commits without writing anything.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-plain-nowrite_RR_run1_20261203-182400.txt}} / TiDB {{runat:results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-plain-nowrite_RR_run1_20261203-182400.json|results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-plain-nowrite_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-plain-nowrite_RR_run1_20261203-182400.json|results/pg18/r2-cx-plain-nowrite_RR_run1_20261203-182908.json}} |

TiDB ([r2-cx-plain-nowrite_RR_run1_20261203-183318.txt](results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt); PostgreSQL 17: [r2-cx-plain-nowrite_RR_run1_20261203-182400.txt](results/pg17/r2-cx-plain-nowrite_RR_run1_20261203-182400.txt)):

```text
{{steps:results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-plain-nowrite_RC_run1_20261203-182403.txt}} / TiDB {{runat:results/tidb/r2-cx-plain-nowrite_RC_run1_20261203-183351.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-plain-nowrite_RC_run1_20261203-182403.json|results/tidb/r2-cx-plain-nowrite_RC_run1_20261203-183351.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-plain-nowrite_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-plain-nowrite_RC_run1_20261203-182403.json|results/pg18/r2-cx-plain-nowrite_RC_run1_20261203-182911.json}} |

TiDB ([r2-cx-plain-nowrite_RC_run1_20261203-183351.txt](results/tidb/r2-cx-plain-nowrite_RC_run1_20261203-183351.txt); PostgreSQL 17: [r2-cx-plain-nowrite_RC_run1_20261203-182403.txt](results/pg17/r2-cx-plain-nowrite_RC_run1_20261203-182403.txt)):

```text
{{steps:results/tidb/r2-cx-plain-nowrite_RC_run1_20261203-183351.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt}}
```

### `r2-cx-rollback`

A does ROLLBACK instead of COMMIT.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-rollback_RR_run1_20261203-182411.txt}} / TiDB {{runat:results/tidb/r2-cx-rollback_RR_run1_20261203-183428.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-rollback_RR_run1_20261203-182411.json|results/tidb/r2-cx-rollback_RR_run1_20261203-183428.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-rollback_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-rollback_RR_run1_20261203-182411.json|results/pg18/r2-cx-rollback_RR_run1_20261203-182919.json}} |

TiDB ([r2-cx-rollback_RR_run1_20261203-183428.txt](results/tidb/r2-cx-rollback_RR_run1_20261203-183428.txt); PostgreSQL 17: [r2-cx-rollback_RR_run1_20261203-182411.txt](results/pg17/r2-cx-rollback_RR_run1_20261203-182411.txt)):

```text
{{steps:results/tidb/r2-cx-rollback_RR_run1_20261203-183428.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-rollback_RC_run1_20261203-182419.txt}} / TiDB {{runat:results/tidb/r2-cx-rollback_RC_run1_20261203-183519.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-rollback_RC_run1_20261203-182419.json|results/tidb/r2-cx-rollback_RC_run1_20261203-183519.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-rollback_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-rollback_RC_run1_20261203-182419.json|results/pg18/r2-cx-rollback_RC_run1_20261203-182928.json}} |

TiDB ([r2-cx-rollback_RC_run1_20261203-183519.txt](results/tidb/r2-cx-rollback_RC_run1_20261203-183519.txt); PostgreSQL 17: [r2-cx-rollback_RC_run1_20261203-182419.txt](results/pg17/r2-cx-rollback_RC_run1_20261203-182419.txt)):

```text
{{steps:results/tidb/r2-cx-rollback_RC_run1_20261203-183519.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-rollback_RR_run1_20261203-183428.txt}}
```

### `r2-cx-lockonly`

A only locks the row with `FOR UPDATE` and commits without changing it. B waits, then updates the same row.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-lockonly_RR_run1_20261203-182427.txt}} / TiDB {{runat:results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt}} |
| PostgreSQL 17 vs TiDB | On both, B's `FOR UPDATE` waits for A and then returns `(1, 0)`, and the UPDATE gives `UPDATE 1` (`RETURNING` 10). On PostgreSQL, COMMIT succeeds and the final value is 10. On TiDB, COMMIT gives `40001` and the final value is 0. A wrote nothing, so on PostgreSQL there is no conflict |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-lockonly_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-lockonly_RR_run1_20261203-182427.json|results/pg18/r2-cx-lockonly_RR_run1_20261203-182936.json}} |

PostgreSQL 17 ([r2-cx-lockonly_RR_run1_20261203-182427.txt](results/pg17/r2-cx-lockonly_RR_run1_20261203-182427.txt)):

```text
{{steps:results/pg17/r2-cx-lockonly_RR_run1_20261203-182427.txt}}
```

TiDB ([r2-cx-lockonly_RR_run1_20261203-183608.txt](results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt)):

```text
{{steps:results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-lockonly_RC_run1_20261203-182435.txt}} / TiDB {{runat:results/tidb/r2-cx-lockonly_RC_run1_20261203-183655.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-lockonly_RC_run1_20261203-182435.json|results/tidb/r2-cx-lockonly_RC_run1_20261203-183655.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-lockonly_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-lockonly_RC_run1_20261203-182435.json|results/pg18/r2-cx-lockonly_RC_run1_20261203-182944.json}} |

TiDB ([r2-cx-lockonly_RC_run1_20261203-183655.txt](results/tidb/r2-cx-lockonly_RC_run1_20261203-183655.txt); PostgreSQL 17: [r2-cx-lockonly_RC_run1_20261203-182435.txt](results/pg17/r2-cx-lockonly_RC_run1_20261203-182435.txt)):

```text
{{steps:results/tidb/r2-cx-lockonly_RC_run1_20261203-183655.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt}}
```

### `r2-cx-after-commit`

A changes the row and commits after B's BEGIN but before B's first statement. This checks that the snapshot is taken at the first statement, not at BEGIN.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-after-commit_RR_run1_20261203-182438.txt}} / TiDB {{runat:results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-after-commit_RR_run1_20261203-182438.json|results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-after-commit_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-after-commit_RR_run1_20261203-182438.json|results/pg18/r2-cx-after-commit_RR_run1_20261203-182947.json}} |

TiDB ([r2-cx-after-commit_RR_run1_20261203-183741.txt](results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.txt); PostgreSQL 17: [r2-cx-after-commit_RR_run1_20261203-182438.txt](results/pg17/r2-cx-after-commit_RR_run1_20261203-182438.txt)):

```text
{{steps:results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-after-commit_RC_run1_20261203-182441.txt}} / TiDB {{runat:results/tidb/r2-cx-after-commit_RC_run1_20261203-183819.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-after-commit_RC_run1_20261203-182441.json|results/tidb/r2-cx-after-commit_RC_run1_20261203-183819.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-after-commit_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-after-commit_RC_run1_20261203-182441.json|results/pg18/r2-cx-after-commit_RC_run1_20261203-182950.json}} |

TiDB ([r2-cx-after-commit_RC_run1_20261203-183819.txt](results/tidb/r2-cx-after-commit_RC_run1_20261203-183819.txt); PostgreSQL 17: [r2-cx-after-commit_RC_run1_20261203-182441.txt](results/pg17/r2-cx-after-commit_RC_run1_20261203-182441.txt)):

```text
{{steps:results/tidb/r2-cx-after-commit_RC_run1_20261203-183819.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.txt}}
```

### `r2-cx-after-commit-plain`

B's first statement in `r2-cx-after-commit`, changed to a plain SELECT.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-after-commit-plain_RR_run1_20261203-182445.txt}} / TiDB {{runat:results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-after-commit-plain_RR_run1_20261203-182445.json|results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-after-commit-plain_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-after-commit-plain_RR_run1_20261203-182445.json|results/pg18/r2-cx-after-commit-plain_RR_run1_20261203-182953.json}} |

TiDB ([r2-cx-after-commit-plain_RR_run1_20261203-183849.txt](results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.txt); PostgreSQL 17: [r2-cx-after-commit-plain_RR_run1_20261203-182445.txt](results/pg17/r2-cx-after-commit-plain_RR_run1_20261203-182445.txt)):

```text
{{steps:results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-after-commit-plain_RC_run1_20261203-182447.txt}} / TiDB {{runat:results/tidb/r2-cx-after-commit-plain_RC_run1_20261203-183919.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-after-commit-plain_RC_run1_20261203-182447.json|results/tidb/r2-cx-after-commit-plain_RC_run1_20261203-183919.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-after-commit-plain_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-after-commit-plain_RC_run1_20261203-182447.json|results/pg18/r2-cx-after-commit-plain_RC_run1_20261203-182956.json}} |

TiDB ([r2-cx-after-commit-plain_RC_run1_20261203-183919.txt](results/tidb/r2-cx-after-commit-plain_RC_run1_20261203-183919.txt); PostgreSQL 17: [r2-cx-after-commit-plain_RC_run1_20261203-182447.txt](results/pg17/r2-cx-after-commit-plain_RC_run1_20261203-182447.txt)):

```text
{{steps:results/tidb/r2-cx-after-commit-plain_RC_run1_20261203-183919.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.txt}}
```

### `r2-cx-c-lock`

A third session C's UPDATE checks whether B still holds the row lock after B's `FOR UPDATE` returns.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.txt}} / TiDB {{runat:results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's `FOR UPDATE` (step 4) gives `40001`, so C's UPDATE does not wait. On TiDB, step 4 returns `(1, 0)`, and C's UPDATE (step 7) waited until B's COMMIT. B's COMMIT gives `40001`. The final value is 101 on both |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-c-lock_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.json|results/pg18/r2-cx-c-lock_RR_run1_20261203-183005.json}} |

PostgreSQL 17 ([r2-cx-c-lock_RR_run1_20261203-182456.txt](results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.txt)):

```text
{{steps:results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.txt}}
```

TiDB ([r2-cx-c-lock_RR_run1_20261203-183958.txt](results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt)):

```text
{{steps:results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-c-lock_RC_run1_20261203-182509.txt}} / TiDB {{runat:results/tidb/r2-cx-c-lock_RC_run1_20261203-184100.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-c-lock_RC_run1_20261203-182509.json|results/tidb/r2-cx-c-lock_RC_run1_20261203-184100.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-c-lock_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-c-lock_RC_run1_20261203-182509.json|results/pg18/r2-cx-c-lock_RC_run1_20261203-183019.json}} |

TiDB ([r2-cx-c-lock_RC_run1_20261203-184100.txt](results/tidb/r2-cx-c-lock_RC_run1_20261203-184100.txt); PostgreSQL 17: [r2-cx-c-lock_RC_run1_20261203-182509.txt](results/pg17/r2-cx-c-lock_RC_run1_20261203-182509.txt)):

```text
{{steps:results/tidb/r2-cx-c-lock_RC_run1_20261203-184100.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt}}
```

### `r2-cx-lock-other`

A control experiment for the Case 6 hypothesis. B locks only bob, A changes alice and commits, and B updates bob and commits.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-lock-other_RR_run1_20261203-182512.txt}} / TiDB {{runat:results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-lock-other_RR_run1_20261203-182512.json|results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-lock-other_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-lock-other_RR_run1_20261203-182512.json|results/pg18/r2-cx-lock-other_RR_run1_20261203-183022.json}} |

TiDB ([r2-cx-lock-other_RR_run1_20261203-184151.txt](results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.txt); PostgreSQL 17: [r2-cx-lock-other_RR_run1_20261203-182512.txt](results/pg17/r2-cx-lock-other_RR_run1_20261203-182512.txt)):

```text
{{steps:results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-lock-other_RC_run1_20261203-182515.txt}} / TiDB {{runat:results/tidb/r2-cx-lock-other_RC_run1_20261203-184224.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-lock-other_RC_run1_20261203-182515.json|results/tidb/r2-cx-lock-other_RC_run1_20261203-184224.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-lock-other_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-lock-other_RC_run1_20261203-182515.json|results/pg18/r2-cx-lock-other_RC_run1_20261203-183025.json}} |

TiDB ([r2-cx-lock-other_RC_run1_20261203-184224.txt](results/tidb/r2-cx-lock-other_RC_run1_20261203-184224.txt); PostgreSQL 17: [r2-cx-lock-other_RC_run1_20261203-182515.txt](results/pg17/r2-cx-lock-other_RC_run1_20261203-182515.txt)):

```text
{{steps:results/tidb/r2-cx-lock-other_RC_run1_20261203-184224.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.txt}}
```

### `r2-cx-lock-changed`

A direct test of the Case 6 hypothesis. After A changes alice and commits, B reads alice with `FOR UPDATE` (no wait). B commits without writing anything.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-lock-changed_RR_run1_20261203-182518.txt}} / TiDB {{runat:results/tidb/r2-cx-lock-changed_RR_run1_20261203-184258.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, the `FOR UPDATE` at step 6 gives `40001`. On TiDB, step 6 returns alice's old value (`t`), and COMMIT gives `40001` |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-lock-changed_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-lock-changed_RR_run1_20261203-182518.json|results/pg18/r2-cx-lock-changed_RR_run1_20261203-183028.json}} |

PostgreSQL 17 ([r2-cx-lock-changed_RR_run1_20261203-182518.txt](results/pg17/r2-cx-lock-changed_RR_run1_20261203-182518.txt)):

```text
{{steps:results/pg17/r2-cx-lock-changed_RR_run1_20261203-182518.txt}}
```

TiDB ([r2-cx-lock-changed_RR_run1_20261203-184258.txt](results/tidb/r2-cx-lock-changed_RR_run1_20261203-184258.txt)):

```text
{{steps:results/tidb/r2-cx-lock-changed_RR_run1_20261203-184258.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-cx-lock-changed_RC_run1_20261203-182522.txt}} / TiDB {{runat:results/tidb/r2-cx-lock-changed_RC_run1_20261203-184331.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-cx-lock-changed_RC_run1_20261203-182522.json|results/tidb/r2-cx-lock-changed_RC_run1_20261203-184331.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-cx-lock-changed_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-cx-lock-changed_RC_run1_20261203-182522.json|results/pg18/r2-cx-lock-changed_RC_run1_20261203-183031.json}} |

TiDB ([r2-cx-lock-changed_RC_run1_20261203-184331.txt](results/tidb/r2-cx-lock-changed_RC_run1_20261203-184331.txt); PostgreSQL 17: [r2-cx-lock-changed_RC_run1_20261203-182522.txt](results/pg17/r2-cx-lock-changed_RC_run1_20261203-182522.txt)):

```text
{{steps:results/tidb/r2-cx-lock-changed_RC_run1_20261203-184331.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-cx-lock-changed_RR_run1_20261203-184258.txt}}
```

### Lock kinds, NOWAIT, SKIP LOCKED (3.2)

In `r2-lockwait-*`, B reads `WHERE v = 0` with a lock while A has changed the row and not yet committed (a form with a wait). In `r2-lockchanged-*`, A changes the row and commits after B has taken its snapshot, and then B reads with a lock (a form without a wait).

### `r2-lockwait-update`

B uses `FOR UPDATE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-update_RR_run1_20261203-182529.txt}} / TiDB {{runat:results/tidb/r2-lockwait-update_RR_run1_20261203-184410.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, step 4 waits for A, then gives `40001`. On TiDB, step 4 waits for A, then returns `(1, 0)`, the UPDATE at step 8 gives `UPDATE 1`, and COMMIT gives `40001` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-update_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-update_RR_run1_20261203-182529.json|results/pg18/r2-lockwait-update_RR_run1_20261203-183040.json}} |

PostgreSQL 17 ([r2-lockwait-update_RR_run1_20261203-182529.txt](results/pg17/r2-lockwait-update_RR_run1_20261203-182529.txt)):

```text
{{steps:results/pg17/r2-lockwait-update_RR_run1_20261203-182529.txt}}
```

TiDB ([r2-lockwait-update_RR_run1_20261203-184410.txt](results/tidb/r2-lockwait-update_RR_run1_20261203-184410.txt)):

```text
{{steps:results/tidb/r2-lockwait-update_RR_run1_20261203-184410.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-update_RC_run1_20261203-182538.txt}} / TiDB {{runat:results/tidb/r2-lockwait-update_RC_run1_20261203-184458.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockwait-update_RC_run1_20261203-182538.json|results/tidb/r2-lockwait-update_RC_run1_20261203-184458.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-update_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-update_RC_run1_20261203-182538.json|results/pg18/r2-lockwait-update_RC_run1_20261203-183048.json}} |

TiDB ([r2-lockwait-update_RC_run1_20261203-184458.txt](results/tidb/r2-lockwait-update_RC_run1_20261203-184458.txt); PostgreSQL 17: [r2-lockwait-update_RC_run1_20261203-182538.txt](results/pg17/r2-lockwait-update_RC_run1_20261203-182538.txt)):

```text
{{steps:results/tidb/r2-lockwait-update_RC_run1_20261203-184458.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockwait-update_RR_run1_20261203-184410.txt}}
```

### `r2-lockwait-nokey`

B uses `FOR NO KEY UPDATE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-nokey_RR_run1_20261203-182546.txt}} / TiDB {{runat:results/tidb/r2-lockwait-nokey_RR_run1_20261203-184545.txt}} |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockwait-update`. PostgreSQL gives `40001` at step 4. On TiDB, step 4 gives `(1, 0)`, and COMMIT gives `40001` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-nokey_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-nokey_RR_run1_20261203-182546.json|results/pg18/r2-lockwait-nokey_RR_run1_20261203-183056.json}} |

PostgreSQL 17 ([r2-lockwait-nokey_RR_run1_20261203-182546.txt](results/pg17/r2-lockwait-nokey_RR_run1_20261203-182546.txt)):

```text
{{steps:results/pg17/r2-lockwait-nokey_RR_run1_20261203-182546.txt}}
```

TiDB ([r2-lockwait-nokey_RR_run1_20261203-184545.txt](results/tidb/r2-lockwait-nokey_RR_run1_20261203-184545.txt)):

```text
{{steps:results/tidb/r2-lockwait-nokey_RR_run1_20261203-184545.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-nokey_RC_run1_20261203-182554.txt}} / TiDB {{runat:results/tidb/r2-lockwait-nokey_RC_run1_20261203-184633.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockwait-nokey_RC_run1_20261203-182554.json|results/tidb/r2-lockwait-nokey_RC_run1_20261203-184633.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-nokey_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-nokey_RC_run1_20261203-182554.json|results/pg18/r2-lockwait-nokey_RC_run1_20261203-183104.json}} |

TiDB ([r2-lockwait-nokey_RC_run1_20261203-184633.txt](results/tidb/r2-lockwait-nokey_RC_run1_20261203-184633.txt); PostgreSQL 17: [r2-lockwait-nokey_RC_run1_20261203-182554.txt](results/pg17/r2-lockwait-nokey_RC_run1_20261203-182554.txt)):

```text
{{steps:results/tidb/r2-lockwait-nokey_RC_run1_20261203-184633.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockwait-nokey_RR_run1_20261203-184545.txt}}
```

### `r2-lockwait-share`

B uses `FOR SHARE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-share_RR_run1_20261203-182602.txt}} / TiDB {{runat:results/tidb/r2-lockwait-share_RR_run1_20261203-184721.txt}} |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockwait-update`. PostgreSQL gives `40001` at step 4. On TiDB, step 4 gives `(1, 0)`, and COMMIT gives `40001` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-share_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-share_RR_run1_20261203-182602.json|results/pg18/r2-lockwait-share_RR_run1_20261203-183112.json}} |

PostgreSQL 17 ([r2-lockwait-share_RR_run1_20261203-182602.txt](results/pg17/r2-lockwait-share_RR_run1_20261203-182602.txt)):

```text
{{steps:results/pg17/r2-lockwait-share_RR_run1_20261203-182602.txt}}
```

TiDB ([r2-lockwait-share_RR_run1_20261203-184721.txt](results/tidb/r2-lockwait-share_RR_run1_20261203-184721.txt)):

```text
{{steps:results/tidb/r2-lockwait-share_RR_run1_20261203-184721.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-share_RC_run1_20261203-182610.txt}} / TiDB {{runat:results/tidb/r2-lockwait-share_RC_run1_20261203-184809.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockwait-share_RC_run1_20261203-182610.json|results/tidb/r2-lockwait-share_RC_run1_20261203-184809.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-share_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-share_RC_run1_20261203-182610.json|results/pg18/r2-lockwait-share_RC_run1_20261203-183120.json}} |

TiDB ([r2-lockwait-share_RC_run1_20261203-184809.txt](results/tidb/r2-lockwait-share_RC_run1_20261203-184809.txt); PostgreSQL 17: [r2-lockwait-share_RC_run1_20261203-182610.txt](results/pg17/r2-lockwait-share_RC_run1_20261203-182610.txt)):

```text
{{steps:results/tidb/r2-lockwait-share_RC_run1_20261203-184809.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockwait-share_RR_run1_20261203-184721.txt}}
```

### `r2-lockwait-keyshare`

B uses `FOR KEY SHARE`. On PostgreSQL, an UPDATE of a non-key column does not conflict with `FOR KEY SHARE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-keyshare_RR_run1_20261203-182613.txt}} / TiDB {{runat:results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, step 4 returns `(1, 0)` without waiting, and the UPDATE at step 8 gives `40001`. On TiDB, step 4 waits for A, then returns `(1, 0)`, step 8 gives `UPDATE 1`, and COMMIT gives `40001` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-keyshare_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-keyshare_RR_run1_20261203-182613.json|results/pg18/r2-lockwait-keyshare_RR_run1_20261203-183123.json}} |

PostgreSQL 17 ([r2-lockwait-keyshare_RR_run1_20261203-182613.txt](results/pg17/r2-lockwait-keyshare_RR_run1_20261203-182613.txt)):

```text
{{steps:results/pg17/r2-lockwait-keyshare_RR_run1_20261203-182613.txt}}
```

TiDB ([r2-lockwait-keyshare_RR_run1_20261203-184900.txt](results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt)):

```text
{{steps:results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-keyshare_RC_run1_20261203-182616.txt}} / TiDB {{runat:results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, step 4 returns `(1, 0)` without waiting. On TiDB, step 4 waits for A, and after A's COMMIT it evaluates the WHERE on the new value and returns 0 rows. The final value is 11 on both |
| Reproduced on TiDB | {{same:results/tidb/r2-lockwait-keyshare_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockwait-keyshare_RC_run1_20261203-182616.json|results/pg18/r2-lockwait-keyshare_RC_run1_20261203-183126.json}} |

PostgreSQL 17 ([r2-lockwait-keyshare_RC_run1_20261203-182616.txt](results/pg17/r2-lockwait-keyshare_RC_run1_20261203-182616.txt)):

```text
{{steps:results/pg17/r2-lockwait-keyshare_RC_run1_20261203-182616.txt}}
```

TiDB ([r2-lockwait-keyshare_RC_run1_20261203-184949.txt](results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt)):

```text
{{steps:results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt}}
```

### `r2-lockchanged-update`

B uses `FOR UPDATE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-update_RR_run1_20261203-182619.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-update_RR_run1_20261203-185031.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, step 4 gives `40001`. On TiDB, step 4 returns the old value `(1, 0)`, and COMMIT (step 6) gives `40001` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-update_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-update_RR_run1_20261203-182619.json|results/pg18/r2-lockchanged-update_RR_run1_20261203-183130.json}} |

PostgreSQL 17 ([r2-lockchanged-update_RR_run1_20261203-182619.txt](results/pg17/r2-lockchanged-update_RR_run1_20261203-182619.txt)):

```text
{{steps:results/pg17/r2-lockchanged-update_RR_run1_20261203-182619.txt}}
```

TiDB ([r2-lockchanged-update_RR_run1_20261203-185031.txt](results/tidb/r2-lockchanged-update_RR_run1_20261203-185031.txt)):

```text
{{steps:results/tidb/r2-lockchanged-update_RR_run1_20261203-185031.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-update_RC_run1_20261203-182622.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-update_RC_run1_20261203-185104.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockchanged-update_RC_run1_20261203-182622.json|results/tidb/r2-lockchanged-update_RC_run1_20261203-185104.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-update_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-update_RC_run1_20261203-182622.json|results/pg18/r2-lockchanged-update_RC_run1_20261203-183133.json}} |

TiDB ([r2-lockchanged-update_RC_run1_20261203-185104.txt](results/tidb/r2-lockchanged-update_RC_run1_20261203-185104.txt); PostgreSQL 17: [r2-lockchanged-update_RC_run1_20261203-182622.txt](results/pg17/r2-lockchanged-update_RC_run1_20261203-182622.txt)):

```text
{{steps:results/tidb/r2-lockchanged-update_RC_run1_20261203-185104.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockchanged-update_RR_run1_20261203-185031.txt}}
```

### `r2-lockchanged-nokey`

B uses `FOR NO KEY UPDATE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-nokey_RR_run1_20261203-182626.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt}} |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockchanged-update` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-nokey_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-nokey_RR_run1_20261203-182626.json|results/pg18/r2-lockchanged-nokey_RR_run1_20261203-183136.json}} |

PostgreSQL 17 ([r2-lockchanged-nokey_RR_run1_20261203-182626.txt](results/pg17/r2-lockchanged-nokey_RR_run1_20261203-182626.txt)):

```text
{{steps:results/pg17/r2-lockchanged-nokey_RR_run1_20261203-182626.txt}}
```

TiDB ([r2-lockchanged-nokey_RR_run1_20261203-185138.txt](results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt)):

```text
{{steps:results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-nokey_RC_run1_20261203-182629.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-nokey_RC_run1_20261203-185212.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockchanged-nokey_RC_run1_20261203-182629.json|results/tidb/r2-lockchanged-nokey_RC_run1_20261203-185212.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-nokey_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-nokey_RC_run1_20261203-182629.json|results/pg18/r2-lockchanged-nokey_RC_run1_20261203-183139.json}} |

TiDB ([r2-lockchanged-nokey_RC_run1_20261203-185212.txt](results/tidb/r2-lockchanged-nokey_RC_run1_20261203-185212.txt); PostgreSQL 17: [r2-lockchanged-nokey_RC_run1_20261203-182629.txt](results/pg17/r2-lockchanged-nokey_RC_run1_20261203-182629.txt)):

```text
{{steps:results/tidb/r2-lockchanged-nokey_RC_run1_20261203-185212.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt}}
```

### `r2-lockchanged-share`

B uses `FOR SHARE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-share_RR_run1_20261203-182632.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-share_RR_run1_20261203-185245.txt}} |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockchanged-update` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-share_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-share_RR_run1_20261203-182632.json|results/pg18/r2-lockchanged-share_RR_run1_20261203-183142.json}} |

PostgreSQL 17 ([r2-lockchanged-share_RR_run1_20261203-182632.txt](results/pg17/r2-lockchanged-share_RR_run1_20261203-182632.txt)):

```text
{{steps:results/pg17/r2-lockchanged-share_RR_run1_20261203-182632.txt}}
```

TiDB ([r2-lockchanged-share_RR_run1_20261203-185245.txt](results/tidb/r2-lockchanged-share_RR_run1_20261203-185245.txt)):

```text
{{steps:results/tidb/r2-lockchanged-share_RR_run1_20261203-185245.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-share_RC_run1_20261203-182635.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-share_RC_run1_20261203-185317.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockchanged-share_RC_run1_20261203-182635.json|results/tidb/r2-lockchanged-share_RC_run1_20261203-185317.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-share_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-share_RC_run1_20261203-182635.json|results/pg18/r2-lockchanged-share_RC_run1_20261203-183145.json}} |

TiDB ([r2-lockchanged-share_RC_run1_20261203-185317.txt](results/tidb/r2-lockchanged-share_RC_run1_20261203-185317.txt); PostgreSQL 17: [r2-lockchanged-share_RC_run1_20261203-182635.txt](results/pg17/r2-lockchanged-share_RC_run1_20261203-182635.txt)):

```text
{{steps:results/tidb/r2-lockchanged-share_RC_run1_20261203-185317.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockchanged-share_RR_run1_20261203-185245.txt}}
```

### `r2-lockchanged-keyshare`

B uses `FOR KEY SHARE`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-keyshare_RR_run1_20261203-182638.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt}} |
| PostgreSQL 17 vs TiDB | Step 4 returns `(1, 0)` on both. On PostgreSQL, COMMIT succeeds. On TiDB, COMMIT gives `40001` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-keyshare_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-keyshare_RR_run1_20261203-182638.json|results/pg18/r2-lockchanged-keyshare_RR_run1_20261203-183148.json}} |

PostgreSQL 17 ([r2-lockchanged-keyshare_RR_run1_20261203-182638.txt](results/pg17/r2-lockchanged-keyshare_RR_run1_20261203-182638.txt)):

```text
{{steps:results/pg17/r2-lockchanged-keyshare_RR_run1_20261203-182638.txt}}
```

TiDB ([r2-lockchanged-keyshare_RR_run1_20261203-185350.txt](results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt)):

```text
{{steps:results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-keyshare_RC_run1_20261203-182641.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-keyshare_RC_run1_20261203-185422.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockchanged-keyshare_RC_run1_20261203-182641.json|results/tidb/r2-lockchanged-keyshare_RC_run1_20261203-185422.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-keyshare_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-keyshare_RC_run1_20261203-182641.json|results/pg18/r2-lockchanged-keyshare_RC_run1_20261203-183151.json}} |

TiDB ([r2-lockchanged-keyshare_RC_run1_20261203-185422.txt](results/tidb/r2-lockchanged-keyshare_RC_run1_20261203-185422.txt); PostgreSQL 17: [r2-lockchanged-keyshare_RC_run1_20261203-182641.txt](results/pg17/r2-lockchanged-keyshare_RC_run1_20261203-182641.txt)):

```text
{{steps:results/tidb/r2-lockchanged-keyshare_RC_run1_20261203-185422.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt}}
```

### `r2-lockchanged-nowait`

B uses `FOR UPDATE NOWAIT`. A has already committed, so there is no lock wait.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-nowait_RR_run1_20261203-182644.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-nowait_RR_run1_20261203-185455.txt}} |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockchanged-update`. PostgreSQL gives `40001`, not `55P03` |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-nowait_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-nowait_RR_run1_20261203-182644.json|results/pg18/r2-lockchanged-nowait_RR_run1_20261203-183154.json}} |

PostgreSQL 17 ([r2-lockchanged-nowait_RR_run1_20261203-182644.txt](results/pg17/r2-lockchanged-nowait_RR_run1_20261203-182644.txt)):

```text
{{steps:results/pg17/r2-lockchanged-nowait_RR_run1_20261203-182644.txt}}
```

TiDB ([r2-lockchanged-nowait_RR_run1_20261203-185455.txt](results/tidb/r2-lockchanged-nowait_RR_run1_20261203-185455.txt)):

```text
{{steps:results/tidb/r2-lockchanged-nowait_RR_run1_20261203-185455.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-nowait_RC_run1_20261203-182647.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-nowait_RC_run1_20261203-185527.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockchanged-nowait_RC_run1_20261203-182647.json|results/tidb/r2-lockchanged-nowait_RC_run1_20261203-185527.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-nowait_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-nowait_RC_run1_20261203-182647.json|results/pg18/r2-lockchanged-nowait_RC_run1_20261203-183157.json}} |

TiDB ([r2-lockchanged-nowait_RC_run1_20261203-185527.txt](results/tidb/r2-lockchanged-nowait_RC_run1_20261203-185527.txt); PostgreSQL 17: [r2-lockchanged-nowait_RC_run1_20261203-182647.txt](results/pg17/r2-lockchanged-nowait_RC_run1_20261203-182647.txt)):

```text
{{steps:results/tidb/r2-lockchanged-nowait_RC_run1_20261203-185527.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockchanged-nowait_RR_run1_20261203-185455.txt}}
```

### `r2-lockchanged-skip`

B uses `FOR UPDATE SKIP LOCKED`.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-skip_RR_run1_20261203-182650.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-skip_RR_run1_20261203-185559.txt}} |
| PostgreSQL 17 vs TiDB | The same difference as `r2-lockchanged-update`. TiDB does not skip the changed row and returns it with the old value |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-skip_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-skip_RR_run1_20261203-182650.json|results/pg18/r2-lockchanged-skip_RR_run1_20261203-183201.json}} |

PostgreSQL 17 ([r2-lockchanged-skip_RR_run1_20261203-182650.txt](results/pg17/r2-lockchanged-skip_RR_run1_20261203-182650.txt)):

```text
{{steps:results/pg17/r2-lockchanged-skip_RR_run1_20261203-182650.txt}}
```

TiDB ([r2-lockchanged-skip_RR_run1_20261203-185559.txt](results/tidb/r2-lockchanged-skip_RR_run1_20261203-185559.txt)):

```text
{{steps:results/tidb/r2-lockchanged-skip_RR_run1_20261203-185559.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-skip_RC_run1_20261203-182653.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-skip_RC_run1_20261203-185631.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-lockchanged-skip_RC_run1_20261203-182653.json|results/tidb/r2-lockchanged-skip_RC_run1_20261203-185631.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-lockchanged-skip_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-lockchanged-skip_RC_run1_20261203-182653.json|results/pg18/r2-lockchanged-skip_RC_run1_20261203-183203.json}} |

TiDB ([r2-lockchanged-skip_RC_run1_20261203-185631.txt](results/tidb/r2-lockchanged-skip_RC_run1_20261203-185631.txt); PostgreSQL 17: [r2-lockchanged-skip_RC_run1_20261203-182653.txt](results/pg17/r2-lockchanged-skip_RC_run1_20261203-182653.txt)):

```text
{{steps:results/tidb/r2-lockchanged-skip_RC_run1_20261203-185631.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-lockchanged-skip_RR_run1_20261203-185559.txt}}
```

### Business patterns (3.2, ②)

Seeds of the scenarios in §4.3 of the brief, built from database responses only. What apps do with them is in [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.md).

### `r2-stock`

2 people take the 1 item in stock at the same time with `UPDATE ... WHERE qty > 0 RETURNING qty`. B's UPDATE waits for A (scenario 1).

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-stock_RR_run1_20261203-182701.txt}} / TiDB {{runat:results/tidb/r2-stock_RR_run1_20261203-185710.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's UPDATE waits for A, then gives `40001`. On TiDB, B's UPDATE waits for A, then gives `UPDATE 1`, `RETURNING` is 0, the SELECT after it is also 0, and COMMIT gives `40001`. The final stock is 0 on both |
| Reproduced on TiDB | {{same:results/tidb/r2-stock_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-stock_RR_run1_20261203-182701.json|results/pg18/r2-stock_RR_run1_20261203-183212.json}} |

PostgreSQL 17 ([r2-stock_RR_run1_20261203-182701.txt](results/pg17/r2-stock_RR_run1_20261203-182701.txt)):

```text
{{steps:results/pg17/r2-stock_RR_run1_20261203-182701.txt}}
```

TiDB ([r2-stock_RR_run1_20261203-185710.txt](results/tidb/r2-stock_RR_run1_20261203-185710.txt)):

```text
{{steps:results/tidb/r2-stock_RR_run1_20261203-185710.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-stock_RC_run1_20261203-182709.txt}} / TiDB {{runat:results/tidb/r2-stock_RC_run1_20261203-185758.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-stock_RC_run1_20261203-182709.json|results/tidb/r2-stock_RC_run1_20261203-185758.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-stock_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-stock_RC_run1_20261203-182709.json|results/pg18/r2-stock_RC_run1_20261203-183220.json}} |

TiDB ([r2-stock_RC_run1_20261203-185758.txt](results/tidb/r2-stock_RC_run1_20261203-185758.txt); PostgreSQL 17: [r2-stock_RC_run1_20261203-182709.txt](results/pg17/r2-stock_RC_run1_20261203-182709.txt)):

```text
{{steps:results/tidb/r2-stock_RC_run1_20261203-185758.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-stock_RR_run1_20261203-185710.txt}}
```

### `r2-stock-read`

Both read a stock of 1, then A decrements it and commits, and then B decrements it (no wait).

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-stock-read_RR_run1_20261203-182712.txt}} / TiDB {{runat:results/tidb/r2-stock-read_RR_run1_20261203-185843.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's UPDATE gives `40001`. On TiDB, B's UPDATE gives `UPDATE 1`, `RETURNING` is 0, and COMMIT gives `40001`. The final stock is 0 on both |
| Reproduced on TiDB | {{same:results/tidb/r2-stock-read_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-stock-read_RR_run1_20261203-182712.json|results/pg18/r2-stock-read_RR_run1_20261203-183223.json}} |

PostgreSQL 17 ([r2-stock-read_RR_run1_20261203-182712.txt](results/pg17/r2-stock-read_RR_run1_20261203-182712.txt)):

```text
{{steps:results/pg17/r2-stock-read_RR_run1_20261203-182712.txt}}
```

TiDB ([r2-stock-read_RR_run1_20261203-185843.txt](results/tidb/r2-stock-read_RR_run1_20261203-185843.txt)):

```text
{{steps:results/tidb/r2-stock-read_RR_run1_20261203-185843.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-stock-read_RC_run1_20261203-182715.txt}} / TiDB {{runat:results/tidb/r2-stock-read_RC_run1_20261203-185919.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-stock-read_RC_run1_20261203-182715.json|results/tidb/r2-stock-read_RC_run1_20261203-185919.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-stock-read_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-stock-read_RC_run1_20261203-182715.json|results/pg18/r2-stock-read_RC_run1_20261203-183226.json}} |

TiDB ([r2-stock-read_RC_run1_20261203-185919.txt](results/tidb/r2-stock-read_RC_run1_20261203-185919.txt); PostgreSQL 17: [r2-stock-read_RC_run1_20261203-182715.txt](results/pg17/r2-stock-read_RC_run1_20261203-182715.txt)):

```text
{{steps:results/tidb/r2-stock-read_RC_run1_20261203-185919.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-stock-read_RR_run1_20261203-185843.txt}}
```

### `r2-version`

Optimistic locking with a `version` column (the same pattern as JPA's `@Version`). Both read version 0, and A updates first and commits.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-version_RR_run1_20261203-182718.txt}} / TiDB {{runat:results/tidb/r2-version_RR_run1_20261203-185954.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's `UPDATE ... WHERE version = 0` gives `40001`. On TiDB it gives `UPDATE 1` (PostgreSQL's READ COMMITTED would give `UPDATE 0`), and COMMIT gives `40001`. The final value is A's update on both |
| Reproduced on TiDB | {{same:results/tidb/r2-version_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-version_RR_run1_20261203-182718.json|results/pg18/r2-version_RR_run1_20261203-183229.json}} |

PostgreSQL 17 ([r2-version_RR_run1_20261203-182718.txt](results/pg17/r2-version_RR_run1_20261203-182718.txt)):

```text
{{steps:results/pg17/r2-version_RR_run1_20261203-182718.txt}}
```

TiDB ([r2-version_RR_run1_20261203-185954.txt](results/tidb/r2-version_RR_run1_20261203-185954.txt)):

```text
{{steps:results/tidb/r2-version_RR_run1_20261203-185954.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-version_RC_run1_20261203-182721.txt}} / TiDB {{runat:results/tidb/r2-version_RC_run1_20261203-190029.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-version_RC_run1_20261203-182721.json|results/tidb/r2-version_RC_run1_20261203-190029.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-version_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-version_RC_run1_20261203-182721.json|results/pg18/r2-version_RC_run1_20261203-183232.json}} |

TiDB ([r2-version_RC_run1_20261203-190029.txt](results/tidb/r2-version_RC_run1_20261203-190029.txt); PostgreSQL 17: [r2-version_RC_run1_20261203-182721.txt](results/pg17/r2-version_RC_run1_20261203-182721.txt)):

```text
{{steps:results/tidb/r2-version_RC_run1_20261203-190029.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-version_RR_run1_20261203-185954.txt}}
```

### `r2-upsert-update`

2 people send `INSERT ... ON CONFLICT (k) DO UPDATE ... RETURNING v` for the same key. A inserts `'a'` (no conflict), and B updates to `v = r2_kv.v || '+b'` on conflict. B's snapshot does not contain A's row.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-upsert-update_RR_run1_20261203-182729.txt}} / TiDB {{runat:results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's statement waits for A, then gives `40001`. On TiDB, B's statement waits for A, then gives `INSERT 0 1`, `RETURNING` is `a+b` (the value updated from the `a` that A committed), and COMMIT gives `40001`. The final value is `a` on both |
| Reproduced on TiDB | {{same:results/tidb/r2-upsert-update_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-upsert-update_RR_run1_20261203-182729.json|results/pg18/r2-upsert-update_RR_run1_20261203-183240.json}} |

PostgreSQL 17 ([r2-upsert-update_RR_run1_20261203-182729.txt](results/pg17/r2-upsert-update_RR_run1_20261203-182729.txt)):

```text
{{steps:results/pg17/r2-upsert-update_RR_run1_20261203-182729.txt}}
```

TiDB ([r2-upsert-update_RR_run1_20261203-190109.txt](results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt)):

```text
{{steps:results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-upsert-update_RC_run1_20261203-182737.txt}} / TiDB {{runat:results/tidb/r2-upsert-update_RC_run1_20261203-190156.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-upsert-update_RC_run1_20261203-182737.json|results/tidb/r2-upsert-update_RC_run1_20261203-190156.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-upsert-update_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-upsert-update_RC_run1_20261203-182737.json|results/pg18/r2-upsert-update_RC_run1_20261203-183248.json}} |

TiDB ([r2-upsert-update_RC_run1_20261203-190156.txt](results/tidb/r2-upsert-update_RC_run1_20261203-190156.txt); PostgreSQL 17: [r2-upsert-update_RC_run1_20261203-182737.txt](results/pg17/r2-upsert-update_RC_run1_20261203-182737.txt)):

```text
{{steps:results/tidb/r2-upsert-update_RC_run1_20261203-190156.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt}}
```

### `r2-upsert-nothing`

2 people send `INSERT ... ON CONFLICT DO NOTHING` for the same key.

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-upsert-nothing_RR_run1_20261203-182745.txt}} / TiDB {{runat:results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-upsert-nothing_RR_run1_20261203-182745.json|results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-upsert-nothing_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-upsert-nothing_RR_run1_20261203-182745.json|results/pg18/r2-upsert-nothing_RR_run1_20261203-183256.json}} |

TiDB ([r2-upsert-nothing_RR_run1_20261203-190243.txt](results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.txt); PostgreSQL 17: [r2-upsert-nothing_RR_run1_20261203-182745.txt](results/pg17/r2-upsert-nothing_RR_run1_20261203-182745.txt)):

```text
{{steps:results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-upsert-nothing_RC_run1_20261203-182753.txt}} / TiDB {{runat:results/tidb/r2-upsert-nothing_RC_run1_20261203-190332.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-upsert-nothing_RC_run1_20261203-182753.json|results/tidb/r2-upsert-nothing_RC_run1_20261203-190332.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-upsert-nothing_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-upsert-nothing_RC_run1_20261203-182753.json|results/pg18/r2-upsert-nothing_RC_run1_20261203-183304.json}} |

TiDB ([r2-upsert-nothing_RC_run1_20261203-190332.txt](results/tidb/r2-upsert-nothing_RC_run1_20261203-190332.txt); PostgreSQL 17: [r2-upsert-nothing_RC_run1_20261203-182753.txt](results/pg17/r2-upsert-nothing_RC_run1_20261203-182753.txt)):

```text
{{steps:results/tidb/r2-upsert-nothing_RC_run1_20261203-190332.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.txt}}
```

### `r2-queue`

2 workers take the next job at the same time with `FOR UPDATE SKIP LOCKED` (scenario 3).

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-queue_RR_run1_20261203-182757.txt}} / TiDB {{runat:results/tidb/r2-queue_RR_run1_20261203-190415.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-queue_RR_run1_20261203-182757.json|results/tidb/r2-queue_RR_run1_20261203-190415.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-queue_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-queue_RR_run1_20261203-182757.json|results/pg18/r2-queue_RR_run1_20261203-183308.json}} |

TiDB ([r2-queue_RR_run1_20261203-190415.txt](results/tidb/r2-queue_RR_run1_20261203-190415.txt); PostgreSQL 17: [r2-queue_RR_run1_20261203-182757.txt](results/pg17/r2-queue_RR_run1_20261203-182757.txt)):

```text
{{steps:results/tidb/r2-queue_RR_run1_20261203-190415.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-queue_RC_run1_20261203-182800.txt}} / TiDB {{runat:results/tidb/r2-queue_RC_run1_20261203-190455.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-queue_RC_run1_20261203-182800.json|results/tidb/r2-queue_RC_run1_20261203-190455.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-queue_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-queue_RC_run1_20261203-182800.json|results/pg18/r2-queue_RC_run1_20261203-183311.json}} |

TiDB ([r2-queue_RC_run1_20261203-190455.txt](results/tidb/r2-queue_RC_run1_20261203-190455.txt); PostgreSQL 17: [r2-queue_RC_run1_20261203-182800.txt](results/pg17/r2-queue_RC_run1_20261203-182800.txt)):

```text
{{steps:results/tidb/r2-queue_RC_run1_20261203-190455.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-queue_RR_run1_20261203-190415.txt}}
```

### `r2-queue-stale`

After worker B has taken its snapshot, A finishes job 1 and commits, and then B takes the next job (scenario 3).

#### REPEATABLE READ

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-queue-stale_RR_run1_20261203-182803.txt}} / TiDB {{runat:results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt}} |
| PostgreSQL 17 vs TiDB | On PostgreSQL, B's `SKIP LOCKED` read gives `40001`. TiDB returns the finished job 1, and COMMIT gives `40001`. The audit pointed out that the premise of B reading a count before taking a job is somewhat contrived. In round 3 we changed it to a form that processes 2 jobs in a row in one transaction (`r3-queue-batch`) and ran it again. The same difference appeared ([ROUND3-RESULTS.md](ROUND3-RESULTS.md)) |
| Reproduced on TiDB | {{same:results/tidb/r2-queue-stale_RR_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-queue-stale_RR_run1_20261203-182803.json|results/pg18/r2-queue-stale_RR_run1_20261203-183314.json}} |

PostgreSQL 17 ([r2-queue-stale_RR_run1_20261203-182803.txt](results/pg17/r2-queue-stale_RR_run1_20261203-182803.txt)):

```text
{{steps:results/pg17/r2-queue-stale_RR_run1_20261203-182803.txt}}
```

TiDB ([r2-queue-stale_RR_run1_20261203-190530.txt](results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt)):

```text
{{steps:results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt}}
```

#### READ COMMITTED

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/r2-queue-stale_RC_run1_20261203-182806.txt}} / TiDB {{runat:results/tidb/r2-queue-stale_RC_run1_20261203-190603.txt}} |
| PostgreSQL 17 vs TiDB | {{eq:results/pg17/r2-queue-stale_RC_run1_20261203-182806.json|results/tidb/r2-queue-stale_RC_run1_20261203-190603.json}} |
| Reproduced on TiDB | {{same:results/tidb/r2-queue-stale_RC_run*.json :: 3}} |
| PostgreSQL 18 vs 17 | {{eq:results/pg17/r2-queue-stale_RC_run1_20261203-182806.json|results/pg18/r2-queue-stale_RC_run1_20261203-183317.json}} |

TiDB ([r2-queue-stale_RC_run1_20261203-190603.txt](results/tidb/r2-queue-stale_RC_run1_20261203-190603.txt); PostgreSQL 17: [r2-queue-stale_RC_run1_20261203-182806.txt](results/pg17/r2-queue-stale_RC_run1_20261203-182806.txt)):

```text
{{steps:results/tidb/r2-queue-stale_RC_run1_20261203-190603.txt}}
```

Setup (the TiDB RR run):

```text
{{prep:results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt}}
```
