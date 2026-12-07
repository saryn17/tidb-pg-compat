# 検証結果（第2ラウンド・1）: 第1ラウンドの Case を PostgreSQL 18.7 で、エラーの全欄

[English](ROUND2-RESULTS-1.md) | **日本語**

このページは、第1ラウンドの Case を PostgreSQL 18.7 で実行した出力と、エラーの全欄を測った結果（区分 P0-1、P0-2）。環境、ほかのページ、ログの抜粋と照合の作り方は、[第2ラウンドの目次](ROUND2-RESULTS.ja.md)にある。

## P0-1: 第1ラウンドの Case を PostgreSQL 18.7 で

第1ラウンドの Case 1〜8 と追加確認を、PostgreSQL 18.7 で実行した。PostgreSQL 17.12 の出力と、LOCATION の行（ソースの行番号がバージョンで違う）を除いて照合した。違ったのは Case 3 だけ。

| Case | PostgreSQL 17 のログ | PostgreSQL 18 のログ | PostgreSQL 17 と 18 |
|---|---|---|---|
| `case1_smallint` | [case1_smallint_20261203-165931.txt](results/pg17/case1_smallint_20261203-165931.txt) | [case1_smallint_20261203-181404.txt](results/pg18/case1_smallint_20261203-181404.txt) | {{eq:results/pg17/case1_smallint_20261203-165931.txt|results/pg18/case1_smallint_20261203-181404.txt}} |
| `probe_smallint` | [probe_smallint_20261203-173036.txt](results/pg17/probe_smallint_20261203-173036.txt) | [probe_smallint_20261203-181406.txt](results/pg18/probe_smallint_20261203-181406.txt) | {{eq:results/pg17/probe_smallint_20261203-173036.txt|results/pg18/probe_smallint_20261203-181406.txt}} |
| `probe_smallint2` | [probe_smallint2_20261203-173052.txt](results/pg17/probe_smallint2_20261203-173052.txt) | [probe_smallint2_20261203-181407.txt](results/pg18/probe_smallint2_20261203-181407.txt) | {{eq:results/pg17/probe_smallint2_20261203-173052.txt|results/pg18/probe_smallint2_20261203-181407.txt}} |
| `case2_enum` | [case2_enum_20261203-165932.txt](results/pg17/case2_enum_20261203-165932.txt) | [case2_enum_20261203-181409.txt](results/pg18/case2_enum_20261203-181409.txt) | {{eq:results/pg17/case2_enum_20261203-165932.txt|results/pg18/case2_enum_20261203-181409.txt}} |
| `probe_droptype` | [probe_droptype_20261203-173239.txt](results/pg17/probe_droptype_20261203-173239.txt) | [probe_droptype_20261203-181411.txt](results/pg18/probe_droptype_20261203-181411.txt) | {{eq:results/pg17/probe_droptype_20261203-173239.txt|results/pg18/probe_droptype_20261203-181411.txt}} |
| `case4_serializable` | [case4_serializable_20261203-165934.txt](results/pg17/case4_serializable_20261203-165934.txt) | [case4_serializable_20261203-181415.txt](results/pg18/case4_serializable_20261203-181415.txt) | {{eq:results/pg17/case4_serializable_20261203-165934.txt|results/pg18/case4_serializable_20261203-181415.txt}} |
| `case8_isowarn` | [case8_isowarn_20261203-171248.txt](results/pg17/case8_isowarn_20261203-171248.txt) | [case8_isowarn_20261203-181552.txt](results/pg18/case8_isowarn_20261203-181552.txt) | {{eqj:results/pg17/case8_isowarn_20261203-171248.txt|results/pg18/case8_isowarn_20261203-181552.txt}} |
| `case5_S` | [case5_S_run1_20261203-170029.txt](results/pg17/case5_S_run1_20261203-170029.txt) | [case5_S_run1_20261203-181417.txt](results/pg18/case5_S_run1_20261203-181417.txt) | {{eq:results/pg17/case5_S_run1_20261203-170029.json|results/pg18/case5_S_run1_20261203-181417.json}} |
| `case5_RR` | [case5_RR_run1_20261203-170032.txt](results/pg17/case5_RR_run1_20261203-170032.txt) | [case5_RR_run1_20261203-181420.txt](results/pg18/case5_RR_run1_20261203-181420.txt) | {{eq:results/pg17/case5_RR_run1_20261203-170032.json|results/pg18/case5_RR_run1_20261203-181420.json}} |
| `case6_RR` | [case6_RR_run1_20261203-170039.txt](results/pg17/case6_RR_run1_20261203-170039.txt) | [case6_RR_run1_20261203-181428.txt](results/pg18/case6_RR_run1_20261203-181428.txt) | {{eq:results/pg17/case6_RR_run1_20261203-170039.json|results/pg18/case6_RR_run1_20261203-181428.json}} |
| `case6_RC` | [case6_RC_run1_20261203-170046.txt](results/pg17/case6_RC_run1_20261203-170046.txt) | [case6_RC_run1_20261203-181436.txt](results/pg18/case6_RC_run1_20261203-181436.txt) | {{eq:results/pg17/case6_RC_run1_20261203-170046.json|results/pg18/case6_RC_run1_20261203-181436.json}} |
| `case7-1_RR` | [case7-1_RR_run1_20261203-170054.txt](results/pg17/case7-1_RR_run1_20261203-170054.txt) | [case7-1_RR_run1_20261203-181444.txt](results/pg18/case7-1_RR_run1_20261203-181444.txt) | {{eq:results/pg17/case7-1_RR_run1_20261203-170054.json|results/pg18/case7-1_RR_run1_20261203-181444.json}} |
| `case7-1_RC` | [case7-1_RC_run1_20261203-170101.txt](results/pg17/case7-1_RC_run1_20261203-170101.txt) | [case7-1_RC_run1_20261203-181452.txt](results/pg18/case7-1_RC_run1_20261203-181452.txt) | {{eq:results/pg17/case7-1_RC_run1_20261203-170101.json|results/pg18/case7-1_RC_run1_20261203-181452.json}} |
| `case7-2_RR` | [case7-2_RR_run1_20261203-170109.txt](results/pg17/case7-2_RR_run1_20261203-170109.txt) | [case7-2_RR_run1_20261203-181501.txt](results/pg18/case7-2_RR_run1_20261203-181501.txt) | {{eq:results/pg17/case7-2_RR_run1_20261203-170109.json|results/pg18/case7-2_RR_run1_20261203-181501.json}} |
| `case7-2_RC` | [case7-2_RC_run1_20261203-170116.txt](results/pg17/case7-2_RC_run1_20261203-170116.txt) | [case7-2_RC_run1_20261203-181509.txt](results/pg18/case7-2_RC_run1_20261203-181509.txt) | {{eq:results/pg17/case7-2_RC_run1_20261203-170116.json|results/pg18/case7-2_RC_run1_20261203-181509.json}} |
| `case6-detail_RR` | [case6-detail_RR_run1_20261203-172344.txt](results/pg17/case6-detail_RR_run1_20261203-172344.txt) | [case6-detail_RR_run1_20261203-181517.txt](results/pg18/case6-detail_RR_run1_20261203-181517.txt) | {{eq:results/pg17/case6-detail_RR_run1_20261203-172344.json|results/pg18/case6-detail_RR_run1_20261203-181517.json}} |
| `case6-detail_RC` | [case6-detail_RC_run1_20261203-172406.txt](results/pg17/case6-detail_RC_run1_20261203-172406.txt) | [case6-detail_RC_run1_20261203-181525.txt](results/pg18/case6-detail_RC_run1_20261203-181525.txt) | {{eq:results/pg17/case6-detail_RC_run1_20261203-172406.json|results/pg18/case6-detail_RC_run1_20261203-181525.json}} |
| `mr-forupdate_RR` | [mr-forupdate_RR_run1_20261203-172427.txt](results/pg17/mr-forupdate_RR_run1_20261203-172427.txt) | [mr-forupdate_RR_run1_20261203-181533.txt](results/pg18/mr-forupdate_RR_run1_20261203-181533.txt) | {{eq:results/pg17/mr-forupdate_RR_run1_20261203-172427.json|results/pg18/mr-forupdate_RR_run1_20261203-181533.json}} |
| `mr-forupdate_RC` | [mr-forupdate_RC_run1_20261203-172449.txt](results/pg17/mr-forupdate_RC_run1_20261203-172449.txt) | [mr-forupdate_RC_run1_20261203-181541.txt](results/pg18/mr-forupdate_RC_run1_20261203-181541.txt) | {{eq:results/pg17/mr-forupdate_RC_run1_20261203-172449.json|results/pg18/mr-forupdate_RC_run1_20261203-181541.json}} |
| `mr-forupdate-nowrite_RR` | [mr-forupdate-nowrite_RR_run1_20261203-172834.txt](results/pg17/mr-forupdate-nowrite_RR_run1_20261203-172834.txt) | [mr-forupdate-nowrite_RR_run1_20261203-181549.txt](results/pg18/mr-forupdate-nowrite_RR_run1_20261203-181549.txt) | {{eq:results/pg17/mr-forupdate-nowrite_RR_run1_20261203-172834.json|results/pg18/mr-forupdate-nowrite_RR_run1_20261203-181549.json}} |
| `case3_check` | [case3_check_20261203-165933.txt](results/pg17/case3_check_20261203-165933.txt) | [case3_check_20261203-181413.txt](results/pg18/case3_check_20261203-181413.txt) | 違う（下） |

Case 3 では、PostgreSQL 18 が NOT NULL を制約として記録する。`pg_constraint` に `products_id_not_null`（contype `n`、定義 `NOT NULL id`）の行が増え、`information_schema` の NOT NULL の行の名前が `2200_..._not_null` から `products_id_not_null` の形に変わる。TiDB は `pg_constraint` に同じ名前の行（定義は `NOT NULL`）を持つが、`information_schema` には NOT NULL の行を出さない。TiDB の Case 3 の出力は [RESULTS.md](RESULTS.ja.md) の Case 3 にある。

PostgreSQL 18.7（[case3_check_20261203-181413.txt](results/pg18/case3_check_20261203-181413.txt)）:

```text
{{body:results/pg18/case3_check_20261203-181413.txt}}
```

---

## P0-2: エラーの全欄

### `java/ErrFields.java`

アプリが分岐に使う SQLSTATE ごとに、pgJDBC の `getServerErrorMessage()` の全項目を出した。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/errfields_20261203-181824.txt}} / PostgreSQL 18 {{runat:results/pg18/errfields_20261203-181830.txt}} / TiDB {{runat:results/tidb/errfields_20261203-181908.txt}} |
| 実行したもの | [java/ErrFields.java](java/ErrFields.java) |
| TiDB の再現 | {{same:results/tidb/errfields_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 との違いは、ソースの行番号と関数名（NOT NULL の違反で `ExecConstraints` が `ReportNotNullViolationError` になる）、デッドロックの DETAIL のプロセス番号とトランザクション番号だけ（照合はしていない。目で見た）。ログは [errfields_20261203-181830.txt](results/pg18/errfields_20261203-181830.txt) |

PostgreSQL 17（[errfields_20261203-181824.txt](results/pg17/errfields_20261203-181824.txt)）:

```text
{{body:results/pg17/errfields_20261203-181824.txt}}
```

TiDB（[errfields_20261203-181908.txt](results/tidb/errfields_20261203-181908.txt)）:

```text
{{body:results/tidb/errfields_20261203-181908.txt}}
```
