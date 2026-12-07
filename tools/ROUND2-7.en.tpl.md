# Results (round 2, page 7): rerunning round 1's Cases 1 to 7

**English** | [日本語](ROUND2-RESULTS-7.ja.md)

This page has the results of running round 1's Cases 1 to 7 again on TiDB, compared with round 1. The environment, the other pages, and how the log excerpts and checks are made are on the [round 2 contents page](ROUND2-RESULTS.md).

## Stage 5: rerunning round 1's Cases 1 to 7 on TiDB

At the end of round 2, round 1's Cases 1 to 7 were run on TiDB once each and compared with the first TiDB run of round 1. The build was `20261201-0dbe462`, the same as in round 1 (round 1's logs have no version line, so it was compared with the `version()` in [env_20261203-171516.txt](results/tidb/env_20261203-171516.txt), taken right before Case 1). The log file names start with `s5_` to keep them apart from round 1's logs.

| Case | First TiDB run of round 1 | Rerun | Comparison |
|---|---|---|---|
| `case1_smallint` | [case1_smallint_20261203-171556.txt](results/tidb/case1_smallint_20261203-171556.txt) | [s5_case1_smallint_20261204-060849.txt](results/tidb/s5_case1_smallint_20261204-060849.txt) | {{eq:results/tidb/case1_smallint_20261203-171556.txt|results/tidb/s5_case1_smallint_20261204-060849.txt}} |
| `case2_enum` | [case2_enum_20261203-171601.txt](results/tidb/case2_enum_20261203-171601.txt) | [s5_case2_enum_20261204-060856.txt](results/tidb/s5_case2_enum_20261204-060856.txt) | {{eq:results/tidb/case2_enum_20261203-171601.txt|results/tidb/s5_case2_enum_20261204-060856.txt}} |
| `case3_check` | [case3_check_20261203-171614.txt](results/tidb/case3_check_20261203-171614.txt) | [s5_case3_check_20261204-060905.txt](results/tidb/s5_case3_check_20261204-060905.txt) | Different (below) |
| `case4_serializable` | [case4_serializable_20261203-171619.txt](results/tidb/case4_serializable_20261203-171619.txt) | [s5_case4_serializable_20261204-060911.txt](results/tidb/s5_case4_serializable_20261204-060911.txt) | {{eq:results/tidb/case4_serializable_20261203-171619.txt|results/tidb/s5_case4_serializable_20261204-060911.txt}} |
| `case5_S` | [case5_S_run1_20261203-171638.txt](results/tidb/case5_S_run1_20261203-171638.txt) | [s5_case5_S_run1_20261204-060920.txt](results/tidb/s5_case5_S_run1_20261204-060920.txt) | {{eq:results/tidb/case5_S_run1_20261203-171638.json|results/tidb/s5_case5_S_run1_20261204-060920.json}} |
| `case5_RR` | [case5_RR_run1_20261203-171710.txt](results/tidb/case5_RR_run1_20261203-171710.txt) | [s5_case5_RR_run1_20261204-060930.txt](results/tidb/s5_case5_RR_run1_20261204-060930.txt) | {{eq:results/tidb/case5_RR_run1_20261203-171710.json|results/tidb/s5_case5_RR_run1_20261204-060930.json}} |
| `case6_RR` | [case6_RR_run1_20261203-171741.txt](results/tidb/case6_RR_run1_20261203-171741.txt) | [s5_case6_RR_run1_20261204-060944.txt](results/tidb/s5_case6_RR_run1_20261204-060944.txt) | {{eq:results/tidb/case6_RR_run1_20261203-171741.json|results/tidb/s5_case6_RR_run1_20261204-060944.json}} |
| `case6_RC` | [case6_RC_run1_20261203-171821.txt](results/tidb/case6_RC_run1_20261203-171821.txt) | [s5_case6_RC_run1_20261204-060958.txt](results/tidb/s5_case6_RC_run1_20261204-060958.txt) | {{eq:results/tidb/case6_RC_run1_20261203-171821.json|results/tidb/s5_case6_RC_run1_20261204-060958.json}} |
| `case7-1_RR` | [case7-1_RR_run1_20261203-171901.txt](results/tidb/case7-1_RR_run1_20261203-171901.txt) | [s5_case7-1_RR_run1_20261204-061013.txt](results/tidb/s5_case7-1_RR_run1_20261204-061013.txt) | {{eq:results/tidb/case7-1_RR_run1_20261203-171901.json|results/tidb/s5_case7-1_RR_run1_20261204-061013.json}} |
| `case7-1_RC` | [case7-1_RC_run1_20261203-171942.txt](results/tidb/case7-1_RC_run1_20261203-171942.txt) | [s5_case7-1_RC_run1_20261204-061027.txt](results/tidb/s5_case7-1_RC_run1_20261204-061027.txt) | {{eq:results/tidb/case7-1_RC_run1_20261203-171942.json|results/tidb/s5_case7-1_RC_run1_20261204-061027.json}} |
| `case7-2_RR` | [case7-2_RR_run1_20261203-172023.txt](results/tidb/case7-2_RR_run1_20261203-172023.txt) | [s5_case7-2_RR_run1_20261204-061041.txt](results/tidb/s5_case7-2_RR_run1_20261204-061041.txt) | {{eq:results/tidb/case7-2_RR_run1_20261203-172023.json|results/tidb/s5_case7-2_RR_run1_20261204-061041.json}} |
| `case7-2_RC` | [case7-2_RC_run1_20261203-172104.txt](results/tidb/case7-2_RC_run1_20261203-172104.txt) | [s5_case7-2_RC_run1_20261204-061055.txt](results/tidb/s5_case7-2_RC_run1_20261204-061055.txt) | {{eq:results/tidb/case7-2_RC_run1_20261203-172104.json|results/tidb/s5_case7-2_RC_run1_20261204-061055.json}} |

In Case 3, the output of `information_schema.check_constraints` differed. This view lists the CHECK constraints of the whole schema, so it has 3 more rows: the CHECK constraints of tables that round 2 experiments created and left in the public schema (`ef_main`, `r2app_member`). `ef_main` has a `price_or_stock` with the same name as the one in `products`, so this name appears in 2 rows. The 3 rows of `products` are the same as in round 1. A diff shows that the only other difference is that the `DROP TABLE IF EXISTS products` at the start gives no NOTICE that it skips a missing table (`products` was already there before the rerun).

Case 3 rerun ([s5_case3_check_20261204-060905.txt](results/tidb/s5_case3_check_20261204-060905.txt)):

```text
{{body:results/tidb/s5_case3_check_20261204-060905.txt}}
```
