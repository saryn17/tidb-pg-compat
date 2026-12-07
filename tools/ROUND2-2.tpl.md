# 検証結果（第2ラウンド・2）: 2セッションの実験

[English](ROUND2-RESULTS-2.md) | **日本語**

このページは、2つのセッションから文を交互に送り、COMMIT の前にアプリに見えるものと、ロックと 40001 の出かたを測った結果（区分 P0-3、3.2）。環境、ほかのページ、ログの抜粋と照合の作り方は、[第2ラウンドの目次](ROUND2-RESULTS.ja.md)にある。

## P0-3 と 3.2: 2セッションの実験

2セッション（一部は3セッション）の実験。各シナリオを REPEATABLE READ と READ COMMITTED で実行した。手順は `harness/scenarios.py` にあり、ログの各手順に送った SQL が入っている。表の「PostgreSQL 17 と TiDB」は、一致したものは照合の結果、違うものは違いの要約。

### COMMIT の前にアプリに見えるもの（P0-3）

第1ラウンドで、TiDB の REPEATABLE READ は COMMIT で 40001 を返すことが分かった。その前に、アプリがどんな値を受け取っているかを見る。

### `r2-c7-returning`

Case 7-2 の UPDATE に `RETURNING` を付け、B の UPDATE の後に B の中で SELECT を足した。残高は 100 から始まり、A が 10、B が 20 を引く。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-c7-returning_RR_run1_20261203-182328.txt}} / TiDB {{runat:results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt}} |
| PostgreSQL 17 と TiDB | PostgreSQL は B の UPDATE（手順6）が A を待った後 `40001`。TiDB は手順6が A を待った後 `UPDATE 1` で、`RETURNING` は 80（スナップショットの 100 から 20 を引いた値。A がコミットした 90 ではない）。手順9の SELECT も 80。COMMIT で `40001`。最終値はどちらも 90 |
| TiDB の再現 | {{same:results/tidb/r2-c7-returning_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-c7-returning_RR_run1_20261203-182328.json|results/pg18/r2-c7-returning_RR_run1_20261203-182834.json}} |

PostgreSQL 17（[r2-c7-returning_RR_run1_20261203-182328.txt](results/pg17/r2-c7-returning_RR_run1_20261203-182328.txt)）:

```text
{{steps:results/pg17/r2-c7-returning_RR_run1_20261203-182328.txt}}
```

TiDB（[r2-c7-returning_RR_run1_20261203-182844.txt](results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt)）:

```text
{{steps:results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-c7-returning_RC_run1_20261203-182335.txt}} / TiDB {{runat:results/tidb/r2-c7-returning_RC_run1_20261203-182934.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-c7-returning_RC_run1_20261203-182335.json|results/tidb/r2-c7-returning_RC_run1_20261203-182934.json}} |
| TiDB の再現 | {{same:results/tidb/r2-c7-returning_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-c7-returning_RC_run1_20261203-182335.json|results/pg18/r2-c7-returning_RC_run1_20261203-182842.json}} |

TiDB（[r2-c7-returning_RC_run1_20261203-182934.txt](results/tidb/r2-c7-returning_RC_run1_20261203-182934.txt)。PostgreSQL 17 は [r2-c7-returning_RC_run1_20261203-182335.txt](results/pg17/r2-c7-returning_RC_run1_20261203-182335.txt)）:

```text
{{steps:results/tidb/r2-c7-returning_RC_run1_20261203-182934.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt}}
```

### `r2-mr-returning`

第1ラウンドの最小再現 `mr-forupdate` の、B の UPDATE に `RETURNING` を付け、その後に SELECT を足した。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-mr-returning_RR_run1_20261203-182343.txt}} / TiDB {{runat:results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt}} |
| PostgreSQL 17 と TiDB | PostgreSQL は B の `FOR UPDATE`（手順4）が A を待った後 `40001`。TiDB は手順4が A を待った後 `(1, 0)` を返し、手順7の SELECT も 0、手順8の UPDATE は `UPDATE 1` で `RETURNING` は 10、手順9は 10。COMMIT で `40001`。最終値はどちらも 1 |
| TiDB の再現 | {{same:results/tidb/r2-mr-returning_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-mr-returning_RR_run1_20261203-182343.json|results/pg18/r2-mr-returning_RR_run1_20261203-182851.json}} |

PostgreSQL 17（[r2-mr-returning_RR_run1_20261203-182343.txt](results/pg17/r2-mr-returning_RR_run1_20261203-182343.txt)）:

```text
{{steps:results/pg17/r2-mr-returning_RR_run1_20261203-182343.txt}}
```

TiDB（[r2-mr-returning_RR_run1_20261203-183025.txt](results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt)）:

```text
{{steps:results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-mr-returning_RC_run1_20261203-182351.txt}} / TiDB {{runat:results/tidb/r2-mr-returning_RC_run1_20261203-183117.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-mr-returning_RC_run1_20261203-182351.json|results/tidb/r2-mr-returning_RC_run1_20261203-183117.json}} |
| TiDB の再現 | {{same:results/tidb/r2-mr-returning_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-mr-returning_RC_run1_20261203-182351.json|results/pg18/r2-mr-returning_RC_run1_20261203-182859.json}} |

TiDB（[r2-mr-returning_RC_run1_20261203-183117.txt](results/tidb/r2-mr-returning_RC_run1_20261203-183117.txt)。PostgreSQL 17 は [r2-mr-returning_RC_run1_20261203-182351.txt](results/pg17/r2-mr-returning_RC_run1_20261203-182351.txt)）:

```text
{{steps:results/tidb/r2-mr-returning_RC_run1_20261203-183117.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt}}
```

### 対照実験（3.2）

第1ラウンドで立てた仮説（TiDB は REPEATABLE READ のロック衝突を COMMIT で 40001 にする）を、条件を1つずつ変えて確かめた。レビュー2が提案した対照実験に、第3のセッション C を使うものを足した。

### `r2-cx-plain`

B が `FOR UPDATE` ではなく普通の SELECT で読み、その後で同じ行を更新する。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-plain_RR_run1_20261203-182354.txt}} / TiDB {{runat:results/tidb/r2-cx-plain_RR_run1_20261203-183205.txt}} |
| PostgreSQL 17 と TiDB | PostgreSQL は手順8の UPDATE で `40001`。TiDB は手順8が `UPDATE 1`（`RETURNING` は 10）、COMMIT で `40001`。最終値はどちらも 1 |
| TiDB の再現 | {{same:results/tidb/r2-cx-plain_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-plain_RR_run1_20261203-182354.json|results/pg18/r2-cx-plain_RR_run1_20261203-182902.json}} |

PostgreSQL 17（[r2-cx-plain_RR_run1_20261203-182354.txt](results/pg17/r2-cx-plain_RR_run1_20261203-182354.txt)）:

```text
{{steps:results/pg17/r2-cx-plain_RR_run1_20261203-182354.txt}}
```

TiDB（[r2-cx-plain_RR_run1_20261203-183205.txt](results/tidb/r2-cx-plain_RR_run1_20261203-183205.txt)）:

```text
{{steps:results/tidb/r2-cx-plain_RR_run1_20261203-183205.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-plain_RC_run1_20261203-182357.txt}} / TiDB {{runat:results/tidb/r2-cx-plain_RC_run1_20261203-183243.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-cx-plain_RC_run1_20261203-182357.json|results/tidb/r2-cx-plain_RC_run1_20261203-183243.json}} |
| TiDB の再現 | {{same:results/tidb/r2-cx-plain_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-plain_RC_run1_20261203-182357.json|results/pg18/r2-cx-plain_RC_run1_20261203-182905.json}} |

TiDB（[r2-cx-plain_RC_run1_20261203-183243.txt](results/tidb/r2-cx-plain_RC_run1_20261203-183243.txt)。PostgreSQL 17 は [r2-cx-plain_RC_run1_20261203-182357.txt](results/pg17/r2-cx-plain_RC_run1_20261203-182357.txt)）:

```text
{{steps:results/tidb/r2-cx-plain_RC_run1_20261203-183243.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-cx-plain_RR_run1_20261203-183205.txt}}
```

### `r2-cx-plain-nowrite`

B が普通の SELECT で読み、何も書かずに COMMIT する。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-plain-nowrite_RR_run1_20261203-182400.txt}} / TiDB {{runat:results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-cx-plain-nowrite_RR_run1_20261203-182400.json|results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.json}} |
| TiDB の再現 | {{same:results/tidb/r2-cx-plain-nowrite_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-plain-nowrite_RR_run1_20261203-182400.json|results/pg18/r2-cx-plain-nowrite_RR_run1_20261203-182908.json}} |

TiDB（[r2-cx-plain-nowrite_RR_run1_20261203-183318.txt](results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt)。PostgreSQL 17 は [r2-cx-plain-nowrite_RR_run1_20261203-182400.txt](results/pg17/r2-cx-plain-nowrite_RR_run1_20261203-182400.txt)）:

```text
{{steps:results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-plain-nowrite_RC_run1_20261203-182403.txt}} / TiDB {{runat:results/tidb/r2-cx-plain-nowrite_RC_run1_20261203-183351.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-cx-plain-nowrite_RC_run1_20261203-182403.json|results/tidb/r2-cx-plain-nowrite_RC_run1_20261203-183351.json}} |
| TiDB の再現 | {{same:results/tidb/r2-cx-plain-nowrite_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-plain-nowrite_RC_run1_20261203-182403.json|results/pg18/r2-cx-plain-nowrite_RC_run1_20261203-182911.json}} |

TiDB（[r2-cx-plain-nowrite_RC_run1_20261203-183351.txt](results/tidb/r2-cx-plain-nowrite_RC_run1_20261203-183351.txt)。PostgreSQL 17 は [r2-cx-plain-nowrite_RC_run1_20261203-182403.txt](results/pg17/r2-cx-plain-nowrite_RC_run1_20261203-182403.txt)）:

```text
{{steps:results/tidb/r2-cx-plain-nowrite_RC_run1_20261203-183351.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt}}
```

### `r2-cx-rollback`

A が COMMIT ではなく ROLLBACK する。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-rollback_RR_run1_20261203-182411.txt}} / TiDB {{runat:results/tidb/r2-cx-rollback_RR_run1_20261203-183428.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-cx-rollback_RR_run1_20261203-182411.json|results/tidb/r2-cx-rollback_RR_run1_20261203-183428.json}} |
| TiDB の再現 | {{same:results/tidb/r2-cx-rollback_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-rollback_RR_run1_20261203-182411.json|results/pg18/r2-cx-rollback_RR_run1_20261203-182919.json}} |

TiDB（[r2-cx-rollback_RR_run1_20261203-183428.txt](results/tidb/r2-cx-rollback_RR_run1_20261203-183428.txt)。PostgreSQL 17 は [r2-cx-rollback_RR_run1_20261203-182411.txt](results/pg17/r2-cx-rollback_RR_run1_20261203-182411.txt)）:

```text
{{steps:results/tidb/r2-cx-rollback_RR_run1_20261203-183428.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-rollback_RC_run1_20261203-182419.txt}} / TiDB {{runat:results/tidb/r2-cx-rollback_RC_run1_20261203-183519.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-cx-rollback_RC_run1_20261203-182419.json|results/tidb/r2-cx-rollback_RC_run1_20261203-183519.json}} |
| TiDB の再現 | {{same:results/tidb/r2-cx-rollback_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-rollback_RC_run1_20261203-182419.json|results/pg18/r2-cx-rollback_RC_run1_20261203-182928.json}} |

TiDB（[r2-cx-rollback_RC_run1_20261203-183519.txt](results/tidb/r2-cx-rollback_RC_run1_20261203-183519.txt)。PostgreSQL 17 は [r2-cx-rollback_RC_run1_20261203-182419.txt](results/pg17/r2-cx-rollback_RC_run1_20261203-182419.txt)）:

```text
{{steps:results/tidb/r2-cx-rollback_RC_run1_20261203-183519.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-cx-rollback_RR_run1_20261203-183428.txt}}
```

### `r2-cx-lockonly`

A は `FOR UPDATE` で行をロックするだけで、変えずに COMMIT する。B は待った後に同じ行を更新する。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-lockonly_RR_run1_20261203-182427.txt}} / TiDB {{runat:results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt}} |
| PostgreSQL 17 と TiDB | 両方とも B の `FOR UPDATE` は A を待った後 `(1, 0)`、UPDATE は `UPDATE 1`（`RETURNING` 10）。PostgreSQL は COMMIT が成功し最終値 10。TiDB は COMMIT で `40001` になり最終値 0。A は何も書いていないので、PostgreSQL では衝突にならない |
| TiDB の再現 | {{same:results/tidb/r2-cx-lockonly_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-lockonly_RR_run1_20261203-182427.json|results/pg18/r2-cx-lockonly_RR_run1_20261203-182936.json}} |

PostgreSQL 17（[r2-cx-lockonly_RR_run1_20261203-182427.txt](results/pg17/r2-cx-lockonly_RR_run1_20261203-182427.txt)）:

```text
{{steps:results/pg17/r2-cx-lockonly_RR_run1_20261203-182427.txt}}
```

TiDB（[r2-cx-lockonly_RR_run1_20261203-183608.txt](results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt)）:

```text
{{steps:results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-lockonly_RC_run1_20261203-182435.txt}} / TiDB {{runat:results/tidb/r2-cx-lockonly_RC_run1_20261203-183655.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-cx-lockonly_RC_run1_20261203-182435.json|results/tidb/r2-cx-lockonly_RC_run1_20261203-183655.json}} |
| TiDB の再現 | {{same:results/tidb/r2-cx-lockonly_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-lockonly_RC_run1_20261203-182435.json|results/pg18/r2-cx-lockonly_RC_run1_20261203-182944.json}} |

TiDB（[r2-cx-lockonly_RC_run1_20261203-183655.txt](results/tidb/r2-cx-lockonly_RC_run1_20261203-183655.txt)。PostgreSQL 17 は [r2-cx-lockonly_RC_run1_20261203-182435.txt](results/pg17/r2-cx-lockonly_RC_run1_20261203-182435.txt)）:

```text
{{steps:results/tidb/r2-cx-lockonly_RC_run1_20261203-183655.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt}}
```

### `r2-cx-after-commit`

A が、B の BEGIN の後、B の最初の文より前に行を変えてコミットする。スナップショットが BEGIN ではなく最初の文で取られることの確認。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-after-commit_RR_run1_20261203-182438.txt}} / TiDB {{runat:results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-cx-after-commit_RR_run1_20261203-182438.json|results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.json}} |
| TiDB の再現 | {{same:results/tidb/r2-cx-after-commit_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-after-commit_RR_run1_20261203-182438.json|results/pg18/r2-cx-after-commit_RR_run1_20261203-182947.json}} |

TiDB（[r2-cx-after-commit_RR_run1_20261203-183741.txt](results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.txt)。PostgreSQL 17 は [r2-cx-after-commit_RR_run1_20261203-182438.txt](results/pg17/r2-cx-after-commit_RR_run1_20261203-182438.txt)）:

```text
{{steps:results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-after-commit_RC_run1_20261203-182441.txt}} / TiDB {{runat:results/tidb/r2-cx-after-commit_RC_run1_20261203-183819.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-cx-after-commit_RC_run1_20261203-182441.json|results/tidb/r2-cx-after-commit_RC_run1_20261203-183819.json}} |
| TiDB の再現 | {{same:results/tidb/r2-cx-after-commit_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-after-commit_RC_run1_20261203-182441.json|results/pg18/r2-cx-after-commit_RC_run1_20261203-182950.json}} |

TiDB（[r2-cx-after-commit_RC_run1_20261203-183819.txt](results/tidb/r2-cx-after-commit_RC_run1_20261203-183819.txt)。PostgreSQL 17 は [r2-cx-after-commit_RC_run1_20261203-182441.txt](results/pg17/r2-cx-after-commit_RC_run1_20261203-182441.txt)）:

```text
{{steps:results/tidb/r2-cx-after-commit_RC_run1_20261203-183819.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-cx-after-commit_RR_run1_20261203-183741.txt}}
```

### `r2-cx-after-commit-plain`

`r2-cx-after-commit` の B の最初の文を、普通の SELECT にした。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-after-commit-plain_RR_run1_20261203-182445.txt}} / TiDB {{runat:results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-cx-after-commit-plain_RR_run1_20261203-182445.json|results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.json}} |
| TiDB の再現 | {{same:results/tidb/r2-cx-after-commit-plain_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-after-commit-plain_RR_run1_20261203-182445.json|results/pg18/r2-cx-after-commit-plain_RR_run1_20261203-182953.json}} |

TiDB（[r2-cx-after-commit-plain_RR_run1_20261203-183849.txt](results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.txt)。PostgreSQL 17 は [r2-cx-after-commit-plain_RR_run1_20261203-182445.txt](results/pg17/r2-cx-after-commit-plain_RR_run1_20261203-182445.txt)）:

```text
{{steps:results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-after-commit-plain_RC_run1_20261203-182447.txt}} / TiDB {{runat:results/tidb/r2-cx-after-commit-plain_RC_run1_20261203-183919.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-cx-after-commit-plain_RC_run1_20261203-182447.json|results/tidb/r2-cx-after-commit-plain_RC_run1_20261203-183919.json}} |
| TiDB の再現 | {{same:results/tidb/r2-cx-after-commit-plain_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-after-commit-plain_RC_run1_20261203-182447.json|results/pg18/r2-cx-after-commit-plain_RC_run1_20261203-182956.json}} |

TiDB（[r2-cx-after-commit-plain_RC_run1_20261203-183919.txt](results/tidb/r2-cx-after-commit-plain_RC_run1_20261203-183919.txt)。PostgreSQL 17 は [r2-cx-after-commit-plain_RC_run1_20261203-182447.txt](results/pg17/r2-cx-after-commit-plain_RC_run1_20261203-182447.txt)）:

```text
{{steps:results/tidb/r2-cx-after-commit-plain_RC_run1_20261203-183919.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-cx-after-commit-plain_RR_run1_20261203-183849.txt}}
```

### `r2-cx-c-lock`

B の `FOR UPDATE` が返った後も B が行ロックを持っているかを、第3のセッション C の UPDATE で確かめる。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.txt}} / TiDB {{runat:results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt}} |
| PostgreSQL 17 と TiDB | PostgreSQL は B の `FOR UPDATE`（手順4）が `40001` なので、C の UPDATE は待たない。TiDB は手順4が `(1, 0)` を返し、C の UPDATE（手順7）は B の COMMIT まで待った。B の COMMIT は `40001`。最終値はどちらも 101 |
| TiDB の再現 | {{same:results/tidb/r2-cx-c-lock_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.json|results/pg18/r2-cx-c-lock_RR_run1_20261203-183005.json}} |

PostgreSQL 17（[r2-cx-c-lock_RR_run1_20261203-182456.txt](results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.txt)）:

```text
{{steps:results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.txt}}
```

TiDB（[r2-cx-c-lock_RR_run1_20261203-183958.txt](results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt)）:

```text
{{steps:results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-c-lock_RC_run1_20261203-182509.txt}} / TiDB {{runat:results/tidb/r2-cx-c-lock_RC_run1_20261203-184100.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-cx-c-lock_RC_run1_20261203-182509.json|results/tidb/r2-cx-c-lock_RC_run1_20261203-184100.json}} |
| TiDB の再現 | {{same:results/tidb/r2-cx-c-lock_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-c-lock_RC_run1_20261203-182509.json|results/pg18/r2-cx-c-lock_RC_run1_20261203-183019.json}} |

TiDB（[r2-cx-c-lock_RC_run1_20261203-184100.txt](results/tidb/r2-cx-c-lock_RC_run1_20261203-184100.txt)。PostgreSQL 17 は [r2-cx-c-lock_RC_run1_20261203-182509.txt](results/pg17/r2-cx-c-lock_RC_run1_20261203-182509.txt)）:

```text
{{steps:results/tidb/r2-cx-c-lock_RC_run1_20261203-184100.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt}}
```

### `r2-cx-lock-other`

Case 6 の仮説の対照実験。B は bob だけをロックし、A は alice を変えてコミットし、B は bob を更新してコミットする。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-lock-other_RR_run1_20261203-182512.txt}} / TiDB {{runat:results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-cx-lock-other_RR_run1_20261203-182512.json|results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.json}} |
| TiDB の再現 | {{same:results/tidb/r2-cx-lock-other_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-lock-other_RR_run1_20261203-182512.json|results/pg18/r2-cx-lock-other_RR_run1_20261203-183022.json}} |

TiDB（[r2-cx-lock-other_RR_run1_20261203-184151.txt](results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.txt)。PostgreSQL 17 は [r2-cx-lock-other_RR_run1_20261203-182512.txt](results/pg17/r2-cx-lock-other_RR_run1_20261203-182512.txt)）:

```text
{{steps:results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-lock-other_RC_run1_20261203-182515.txt}} / TiDB {{runat:results/tidb/r2-cx-lock-other_RC_run1_20261203-184224.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-cx-lock-other_RC_run1_20261203-182515.json|results/tidb/r2-cx-lock-other_RC_run1_20261203-184224.json}} |
| TiDB の再現 | {{same:results/tidb/r2-cx-lock-other_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-lock-other_RC_run1_20261203-182515.json|results/pg18/r2-cx-lock-other_RC_run1_20261203-183025.json}} |

TiDB（[r2-cx-lock-other_RC_run1_20261203-184224.txt](results/tidb/r2-cx-lock-other_RC_run1_20261203-184224.txt)。PostgreSQL 17 は [r2-cx-lock-other_RC_run1_20261203-182515.txt](results/pg17/r2-cx-lock-other_RC_run1_20261203-182515.txt)）:

```text
{{steps:results/tidb/r2-cx-lock-other_RC_run1_20261203-184224.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-cx-lock-other_RR_run1_20261203-184151.txt}}
```

### `r2-cx-lock-changed`

Case 6 の仮説を直接確かめる形。A が alice を変えてコミットした後で、B が alice を `FOR UPDATE` で読む（待たない）。B は何も書かずに COMMIT する。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-lock-changed_RR_run1_20261203-182518.txt}} / TiDB {{runat:results/tidb/r2-cx-lock-changed_RR_run1_20261203-184258.txt}} |
| PostgreSQL 17 と TiDB | PostgreSQL は手順6の `FOR UPDATE` で `40001`。TiDB は手順6が alice の古い値（`t`）を返し、COMMIT で `40001` |
| TiDB の再現 | {{same:results/tidb/r2-cx-lock-changed_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-lock-changed_RR_run1_20261203-182518.json|results/pg18/r2-cx-lock-changed_RR_run1_20261203-183028.json}} |

PostgreSQL 17（[r2-cx-lock-changed_RR_run1_20261203-182518.txt](results/pg17/r2-cx-lock-changed_RR_run1_20261203-182518.txt)）:

```text
{{steps:results/pg17/r2-cx-lock-changed_RR_run1_20261203-182518.txt}}
```

TiDB（[r2-cx-lock-changed_RR_run1_20261203-184258.txt](results/tidb/r2-cx-lock-changed_RR_run1_20261203-184258.txt)）:

```text
{{steps:results/tidb/r2-cx-lock-changed_RR_run1_20261203-184258.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-cx-lock-changed_RC_run1_20261203-182522.txt}} / TiDB {{runat:results/tidb/r2-cx-lock-changed_RC_run1_20261203-184331.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-cx-lock-changed_RC_run1_20261203-182522.json|results/tidb/r2-cx-lock-changed_RC_run1_20261203-184331.json}} |
| TiDB の再現 | {{same:results/tidb/r2-cx-lock-changed_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-cx-lock-changed_RC_run1_20261203-182522.json|results/pg18/r2-cx-lock-changed_RC_run1_20261203-183031.json}} |

TiDB（[r2-cx-lock-changed_RC_run1_20261203-184331.txt](results/tidb/r2-cx-lock-changed_RC_run1_20261203-184331.txt)。PostgreSQL 17 は [r2-cx-lock-changed_RC_run1_20261203-182522.txt](results/pg17/r2-cx-lock-changed_RC_run1_20261203-182522.txt)）:

```text
{{steps:results/tidb/r2-cx-lock-changed_RC_run1_20261203-184331.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-cx-lock-changed_RR_run1_20261203-184258.txt}}
```

### ロックの種類、NOWAIT、SKIP LOCKED（3.2）

`r2-lockwait-*` は、A が行を変えてまだコミットしていない間に、B が `WHERE v = 0` をロック付きで読む（待ちが起きる形）。`r2-lockchanged-*` は、B がスナップショットを取った後に A が行を変えてコミットし、その後で B がロック付きで読む（待ちの無い形）。

### `r2-lockwait-update`

B は `FOR UPDATE`。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-update_RR_run1_20261203-182529.txt}} / TiDB {{runat:results/tidb/r2-lockwait-update_RR_run1_20261203-184410.txt}} |
| PostgreSQL 17 と TiDB | PostgreSQL は手順4が A を待った後 `40001`。TiDB は手順4が A を待った後 `(1, 0)` を返し、手順8の UPDATE は `UPDATE 1`、COMMIT で `40001` |
| TiDB の再現 | {{same:results/tidb/r2-lockwait-update_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockwait-update_RR_run1_20261203-182529.json|results/pg18/r2-lockwait-update_RR_run1_20261203-183040.json}} |

PostgreSQL 17（[r2-lockwait-update_RR_run1_20261203-182529.txt](results/pg17/r2-lockwait-update_RR_run1_20261203-182529.txt)）:

```text
{{steps:results/pg17/r2-lockwait-update_RR_run1_20261203-182529.txt}}
```

TiDB（[r2-lockwait-update_RR_run1_20261203-184410.txt](results/tidb/r2-lockwait-update_RR_run1_20261203-184410.txt)）:

```text
{{steps:results/tidb/r2-lockwait-update_RR_run1_20261203-184410.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-update_RC_run1_20261203-182538.txt}} / TiDB {{runat:results/tidb/r2-lockwait-update_RC_run1_20261203-184458.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-lockwait-update_RC_run1_20261203-182538.json|results/tidb/r2-lockwait-update_RC_run1_20261203-184458.json}} |
| TiDB の再現 | {{same:results/tidb/r2-lockwait-update_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockwait-update_RC_run1_20261203-182538.json|results/pg18/r2-lockwait-update_RC_run1_20261203-183048.json}} |

TiDB（[r2-lockwait-update_RC_run1_20261203-184458.txt](results/tidb/r2-lockwait-update_RC_run1_20261203-184458.txt)。PostgreSQL 17 は [r2-lockwait-update_RC_run1_20261203-182538.txt](results/pg17/r2-lockwait-update_RC_run1_20261203-182538.txt)）:

```text
{{steps:results/tidb/r2-lockwait-update_RC_run1_20261203-184458.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-lockwait-update_RR_run1_20261203-184410.txt}}
```

### `r2-lockwait-nokey`

B は `FOR NO KEY UPDATE`。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-nokey_RR_run1_20261203-182546.txt}} / TiDB {{runat:results/tidb/r2-lockwait-nokey_RR_run1_20261203-184545.txt}} |
| PostgreSQL 17 と TiDB | `r2-lockwait-update` と同じ違い。PostgreSQL は手順4で `40001`、TiDB は手順4が `(1, 0)`、COMMIT で `40001` |
| TiDB の再現 | {{same:results/tidb/r2-lockwait-nokey_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockwait-nokey_RR_run1_20261203-182546.json|results/pg18/r2-lockwait-nokey_RR_run1_20261203-183056.json}} |

PostgreSQL 17（[r2-lockwait-nokey_RR_run1_20261203-182546.txt](results/pg17/r2-lockwait-nokey_RR_run1_20261203-182546.txt)）:

```text
{{steps:results/pg17/r2-lockwait-nokey_RR_run1_20261203-182546.txt}}
```

TiDB（[r2-lockwait-nokey_RR_run1_20261203-184545.txt](results/tidb/r2-lockwait-nokey_RR_run1_20261203-184545.txt)）:

```text
{{steps:results/tidb/r2-lockwait-nokey_RR_run1_20261203-184545.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-nokey_RC_run1_20261203-182554.txt}} / TiDB {{runat:results/tidb/r2-lockwait-nokey_RC_run1_20261203-184633.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-lockwait-nokey_RC_run1_20261203-182554.json|results/tidb/r2-lockwait-nokey_RC_run1_20261203-184633.json}} |
| TiDB の再現 | {{same:results/tidb/r2-lockwait-nokey_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockwait-nokey_RC_run1_20261203-182554.json|results/pg18/r2-lockwait-nokey_RC_run1_20261203-183104.json}} |

TiDB（[r2-lockwait-nokey_RC_run1_20261203-184633.txt](results/tidb/r2-lockwait-nokey_RC_run1_20261203-184633.txt)。PostgreSQL 17 は [r2-lockwait-nokey_RC_run1_20261203-182554.txt](results/pg17/r2-lockwait-nokey_RC_run1_20261203-182554.txt)）:

```text
{{steps:results/tidb/r2-lockwait-nokey_RC_run1_20261203-184633.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-lockwait-nokey_RR_run1_20261203-184545.txt}}
```

### `r2-lockwait-share`

B は `FOR SHARE`。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-share_RR_run1_20261203-182602.txt}} / TiDB {{runat:results/tidb/r2-lockwait-share_RR_run1_20261203-184721.txt}} |
| PostgreSQL 17 と TiDB | `r2-lockwait-update` と同じ違い。PostgreSQL は手順4で `40001`、TiDB は手順4が `(1, 0)`、COMMIT で `40001` |
| TiDB の再現 | {{same:results/tidb/r2-lockwait-share_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockwait-share_RR_run1_20261203-182602.json|results/pg18/r2-lockwait-share_RR_run1_20261203-183112.json}} |

PostgreSQL 17（[r2-lockwait-share_RR_run1_20261203-182602.txt](results/pg17/r2-lockwait-share_RR_run1_20261203-182602.txt)）:

```text
{{steps:results/pg17/r2-lockwait-share_RR_run1_20261203-182602.txt}}
```

TiDB（[r2-lockwait-share_RR_run1_20261203-184721.txt](results/tidb/r2-lockwait-share_RR_run1_20261203-184721.txt)）:

```text
{{steps:results/tidb/r2-lockwait-share_RR_run1_20261203-184721.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-share_RC_run1_20261203-182610.txt}} / TiDB {{runat:results/tidb/r2-lockwait-share_RC_run1_20261203-184809.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-lockwait-share_RC_run1_20261203-182610.json|results/tidb/r2-lockwait-share_RC_run1_20261203-184809.json}} |
| TiDB の再現 | {{same:results/tidb/r2-lockwait-share_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockwait-share_RC_run1_20261203-182610.json|results/pg18/r2-lockwait-share_RC_run1_20261203-183120.json}} |

TiDB（[r2-lockwait-share_RC_run1_20261203-184809.txt](results/tidb/r2-lockwait-share_RC_run1_20261203-184809.txt)。PostgreSQL 17 は [r2-lockwait-share_RC_run1_20261203-182610.txt](results/pg17/r2-lockwait-share_RC_run1_20261203-182610.txt)）:

```text
{{steps:results/tidb/r2-lockwait-share_RC_run1_20261203-184809.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-lockwait-share_RR_run1_20261203-184721.txt}}
```

### `r2-lockwait-keyshare`

B は `FOR KEY SHARE`。PostgreSQL では、非キー列の UPDATE と `FOR KEY SHARE` は衝突しない。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-keyshare_RR_run1_20261203-182613.txt}} / TiDB {{runat:results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt}} |
| PostgreSQL 17 と TiDB | PostgreSQL は手順4が待たずに `(1, 0)` を返し、手順8の UPDATE で `40001`。TiDB は手順4が A を待った後 `(1, 0)` を返し、手順8は `UPDATE 1`、COMMIT で `40001` |
| TiDB の再現 | {{same:results/tidb/r2-lockwait-keyshare_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockwait-keyshare_RR_run1_20261203-182613.json|results/pg18/r2-lockwait-keyshare_RR_run1_20261203-183123.json}} |

PostgreSQL 17（[r2-lockwait-keyshare_RR_run1_20261203-182613.txt](results/pg17/r2-lockwait-keyshare_RR_run1_20261203-182613.txt)）:

```text
{{steps:results/pg17/r2-lockwait-keyshare_RR_run1_20261203-182613.txt}}
```

TiDB（[r2-lockwait-keyshare_RR_run1_20261203-184900.txt](results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt)）:

```text
{{steps:results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockwait-keyshare_RC_run1_20261203-182616.txt}} / TiDB {{runat:results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt}} |
| PostgreSQL 17 と TiDB | PostgreSQL は手順4が待たずに `(1, 0)` を返す。TiDB は手順4が A を待ち、A の COMMIT の後に新しい値で WHERE を判定して0行を返す。最終値はどちらも 11 |
| TiDB の再現 | {{same:results/tidb/r2-lockwait-keyshare_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockwait-keyshare_RC_run1_20261203-182616.json|results/pg18/r2-lockwait-keyshare_RC_run1_20261203-183126.json}} |

PostgreSQL 17（[r2-lockwait-keyshare_RC_run1_20261203-182616.txt](results/pg17/r2-lockwait-keyshare_RC_run1_20261203-182616.txt)）:

```text
{{steps:results/pg17/r2-lockwait-keyshare_RC_run1_20261203-182616.txt}}
```

TiDB（[r2-lockwait-keyshare_RC_run1_20261203-184949.txt](results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt)）:

```text
{{steps:results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt}}
```

### `r2-lockchanged-update`

B は `FOR UPDATE`。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-update_RR_run1_20261203-182619.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-update_RR_run1_20261203-185031.txt}} |
| PostgreSQL 17 と TiDB | PostgreSQL は手順4で `40001`。TiDB は手順4が古い値 `(1, 0)` を返し、COMMIT（手順6）で `40001` |
| TiDB の再現 | {{same:results/tidb/r2-lockchanged-update_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockchanged-update_RR_run1_20261203-182619.json|results/pg18/r2-lockchanged-update_RR_run1_20261203-183130.json}} |

PostgreSQL 17（[r2-lockchanged-update_RR_run1_20261203-182619.txt](results/pg17/r2-lockchanged-update_RR_run1_20261203-182619.txt)）:

```text
{{steps:results/pg17/r2-lockchanged-update_RR_run1_20261203-182619.txt}}
```

TiDB（[r2-lockchanged-update_RR_run1_20261203-185031.txt](results/tidb/r2-lockchanged-update_RR_run1_20261203-185031.txt)）:

```text
{{steps:results/tidb/r2-lockchanged-update_RR_run1_20261203-185031.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-update_RC_run1_20261203-182622.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-update_RC_run1_20261203-185104.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-lockchanged-update_RC_run1_20261203-182622.json|results/tidb/r2-lockchanged-update_RC_run1_20261203-185104.json}} |
| TiDB の再現 | {{same:results/tidb/r2-lockchanged-update_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockchanged-update_RC_run1_20261203-182622.json|results/pg18/r2-lockchanged-update_RC_run1_20261203-183133.json}} |

TiDB（[r2-lockchanged-update_RC_run1_20261203-185104.txt](results/tidb/r2-lockchanged-update_RC_run1_20261203-185104.txt)。PostgreSQL 17 は [r2-lockchanged-update_RC_run1_20261203-182622.txt](results/pg17/r2-lockchanged-update_RC_run1_20261203-182622.txt)）:

```text
{{steps:results/tidb/r2-lockchanged-update_RC_run1_20261203-185104.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-lockchanged-update_RR_run1_20261203-185031.txt}}
```

### `r2-lockchanged-nokey`

B は `FOR NO KEY UPDATE`。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-nokey_RR_run1_20261203-182626.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt}} |
| PostgreSQL 17 と TiDB | `r2-lockchanged-update` と同じ違い |
| TiDB の再現 | {{same:results/tidb/r2-lockchanged-nokey_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockchanged-nokey_RR_run1_20261203-182626.json|results/pg18/r2-lockchanged-nokey_RR_run1_20261203-183136.json}} |

PostgreSQL 17（[r2-lockchanged-nokey_RR_run1_20261203-182626.txt](results/pg17/r2-lockchanged-nokey_RR_run1_20261203-182626.txt)）:

```text
{{steps:results/pg17/r2-lockchanged-nokey_RR_run1_20261203-182626.txt}}
```

TiDB（[r2-lockchanged-nokey_RR_run1_20261203-185138.txt](results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt)）:

```text
{{steps:results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-nokey_RC_run1_20261203-182629.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-nokey_RC_run1_20261203-185212.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-lockchanged-nokey_RC_run1_20261203-182629.json|results/tidb/r2-lockchanged-nokey_RC_run1_20261203-185212.json}} |
| TiDB の再現 | {{same:results/tidb/r2-lockchanged-nokey_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockchanged-nokey_RC_run1_20261203-182629.json|results/pg18/r2-lockchanged-nokey_RC_run1_20261203-183139.json}} |

TiDB（[r2-lockchanged-nokey_RC_run1_20261203-185212.txt](results/tidb/r2-lockchanged-nokey_RC_run1_20261203-185212.txt)。PostgreSQL 17 は [r2-lockchanged-nokey_RC_run1_20261203-182629.txt](results/pg17/r2-lockchanged-nokey_RC_run1_20261203-182629.txt)）:

```text
{{steps:results/tidb/r2-lockchanged-nokey_RC_run1_20261203-185212.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt}}
```

### `r2-lockchanged-share`

B は `FOR SHARE`。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-share_RR_run1_20261203-182632.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-share_RR_run1_20261203-185245.txt}} |
| PostgreSQL 17 と TiDB | `r2-lockchanged-update` と同じ違い |
| TiDB の再現 | {{same:results/tidb/r2-lockchanged-share_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockchanged-share_RR_run1_20261203-182632.json|results/pg18/r2-lockchanged-share_RR_run1_20261203-183142.json}} |

PostgreSQL 17（[r2-lockchanged-share_RR_run1_20261203-182632.txt](results/pg17/r2-lockchanged-share_RR_run1_20261203-182632.txt)）:

```text
{{steps:results/pg17/r2-lockchanged-share_RR_run1_20261203-182632.txt}}
```

TiDB（[r2-lockchanged-share_RR_run1_20261203-185245.txt](results/tidb/r2-lockchanged-share_RR_run1_20261203-185245.txt)）:

```text
{{steps:results/tidb/r2-lockchanged-share_RR_run1_20261203-185245.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-share_RC_run1_20261203-182635.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-share_RC_run1_20261203-185317.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-lockchanged-share_RC_run1_20261203-182635.json|results/tidb/r2-lockchanged-share_RC_run1_20261203-185317.json}} |
| TiDB の再現 | {{same:results/tidb/r2-lockchanged-share_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockchanged-share_RC_run1_20261203-182635.json|results/pg18/r2-lockchanged-share_RC_run1_20261203-183145.json}} |

TiDB（[r2-lockchanged-share_RC_run1_20261203-185317.txt](results/tidb/r2-lockchanged-share_RC_run1_20261203-185317.txt)。PostgreSQL 17 は [r2-lockchanged-share_RC_run1_20261203-182635.txt](results/pg17/r2-lockchanged-share_RC_run1_20261203-182635.txt)）:

```text
{{steps:results/tidb/r2-lockchanged-share_RC_run1_20261203-185317.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-lockchanged-share_RR_run1_20261203-185245.txt}}
```

### `r2-lockchanged-keyshare`

B は `FOR KEY SHARE`。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-keyshare_RR_run1_20261203-182638.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt}} |
| PostgreSQL 17 と TiDB | 両方とも手順4は `(1, 0)` を返す。PostgreSQL は COMMIT が成功する。TiDB は COMMIT で `40001` |
| TiDB の再現 | {{same:results/tidb/r2-lockchanged-keyshare_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockchanged-keyshare_RR_run1_20261203-182638.json|results/pg18/r2-lockchanged-keyshare_RR_run1_20261203-183148.json}} |

PostgreSQL 17（[r2-lockchanged-keyshare_RR_run1_20261203-182638.txt](results/pg17/r2-lockchanged-keyshare_RR_run1_20261203-182638.txt)）:

```text
{{steps:results/pg17/r2-lockchanged-keyshare_RR_run1_20261203-182638.txt}}
```

TiDB（[r2-lockchanged-keyshare_RR_run1_20261203-185350.txt](results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt)）:

```text
{{steps:results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-keyshare_RC_run1_20261203-182641.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-keyshare_RC_run1_20261203-185422.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-lockchanged-keyshare_RC_run1_20261203-182641.json|results/tidb/r2-lockchanged-keyshare_RC_run1_20261203-185422.json}} |
| TiDB の再現 | {{same:results/tidb/r2-lockchanged-keyshare_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockchanged-keyshare_RC_run1_20261203-182641.json|results/pg18/r2-lockchanged-keyshare_RC_run1_20261203-183151.json}} |

TiDB（[r2-lockchanged-keyshare_RC_run1_20261203-185422.txt](results/tidb/r2-lockchanged-keyshare_RC_run1_20261203-185422.txt)。PostgreSQL 17 は [r2-lockchanged-keyshare_RC_run1_20261203-182641.txt](results/pg17/r2-lockchanged-keyshare_RC_run1_20261203-182641.txt)）:

```text
{{steps:results/tidb/r2-lockchanged-keyshare_RC_run1_20261203-185422.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt}}
```

### `r2-lockchanged-nowait`

B は `FOR UPDATE NOWAIT`。A はコミット済みなので、ロックの待ちは起きない。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-nowait_RR_run1_20261203-182644.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-nowait_RR_run1_20261203-185455.txt}} |
| PostgreSQL 17 と TiDB | `r2-lockchanged-update` と同じ違い。PostgreSQL は `55P03` ではなく `40001` |
| TiDB の再現 | {{same:results/tidb/r2-lockchanged-nowait_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockchanged-nowait_RR_run1_20261203-182644.json|results/pg18/r2-lockchanged-nowait_RR_run1_20261203-183154.json}} |

PostgreSQL 17（[r2-lockchanged-nowait_RR_run1_20261203-182644.txt](results/pg17/r2-lockchanged-nowait_RR_run1_20261203-182644.txt)）:

```text
{{steps:results/pg17/r2-lockchanged-nowait_RR_run1_20261203-182644.txt}}
```

TiDB（[r2-lockchanged-nowait_RR_run1_20261203-185455.txt](results/tidb/r2-lockchanged-nowait_RR_run1_20261203-185455.txt)）:

```text
{{steps:results/tidb/r2-lockchanged-nowait_RR_run1_20261203-185455.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-nowait_RC_run1_20261203-182647.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-nowait_RC_run1_20261203-185527.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-lockchanged-nowait_RC_run1_20261203-182647.json|results/tidb/r2-lockchanged-nowait_RC_run1_20261203-185527.json}} |
| TiDB の再現 | {{same:results/tidb/r2-lockchanged-nowait_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockchanged-nowait_RC_run1_20261203-182647.json|results/pg18/r2-lockchanged-nowait_RC_run1_20261203-183157.json}} |

TiDB（[r2-lockchanged-nowait_RC_run1_20261203-185527.txt](results/tidb/r2-lockchanged-nowait_RC_run1_20261203-185527.txt)。PostgreSQL 17 は [r2-lockchanged-nowait_RC_run1_20261203-182647.txt](results/pg17/r2-lockchanged-nowait_RC_run1_20261203-182647.txt)）:

```text
{{steps:results/tidb/r2-lockchanged-nowait_RC_run1_20261203-185527.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-lockchanged-nowait_RR_run1_20261203-185455.txt}}
```

### `r2-lockchanged-skip`

B は `FOR UPDATE SKIP LOCKED`。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-skip_RR_run1_20261203-182650.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-skip_RR_run1_20261203-185559.txt}} |
| PostgreSQL 17 と TiDB | `r2-lockchanged-update` と同じ違い。TiDB は変わった行を飛ばさず、古い値で返す |
| TiDB の再現 | {{same:results/tidb/r2-lockchanged-skip_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockchanged-skip_RR_run1_20261203-182650.json|results/pg18/r2-lockchanged-skip_RR_run1_20261203-183201.json}} |

PostgreSQL 17（[r2-lockchanged-skip_RR_run1_20261203-182650.txt](results/pg17/r2-lockchanged-skip_RR_run1_20261203-182650.txt)）:

```text
{{steps:results/pg17/r2-lockchanged-skip_RR_run1_20261203-182650.txt}}
```

TiDB（[r2-lockchanged-skip_RR_run1_20261203-185559.txt](results/tidb/r2-lockchanged-skip_RR_run1_20261203-185559.txt)）:

```text
{{steps:results/tidb/r2-lockchanged-skip_RR_run1_20261203-185559.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-lockchanged-skip_RC_run1_20261203-182653.txt}} / TiDB {{runat:results/tidb/r2-lockchanged-skip_RC_run1_20261203-185631.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-lockchanged-skip_RC_run1_20261203-182653.json|results/tidb/r2-lockchanged-skip_RC_run1_20261203-185631.json}} |
| TiDB の再現 | {{same:results/tidb/r2-lockchanged-skip_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-lockchanged-skip_RC_run1_20261203-182653.json|results/pg18/r2-lockchanged-skip_RC_run1_20261203-183203.json}} |

TiDB（[r2-lockchanged-skip_RC_run1_20261203-185631.txt](results/tidb/r2-lockchanged-skip_RC_run1_20261203-185631.txt)。PostgreSQL 17 は [r2-lockchanged-skip_RC_run1_20261203-182653.txt](results/pg17/r2-lockchanged-skip_RC_run1_20261203-182653.txt)）:

```text
{{steps:results/tidb/r2-lockchanged-skip_RC_run1_20261203-185631.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-lockchanged-skip_RR_run1_20261203-185559.txt}}
```

### 業務の形（3.2、②）

指示書 §4.3 のシナリオの種を、データベースの応答だけで組んだもの。アプリの動きは [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.ja.md) に書いた。

### `r2-stock`

在庫1個を2人が同時に `UPDATE ... WHERE qty > 0 RETURNING qty` で取る。B の UPDATE は A を待つ（シナリオ1）。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-stock_RR_run1_20261203-182701.txt}} / TiDB {{runat:results/tidb/r2-stock_RR_run1_20261203-185710.txt}} |
| PostgreSQL 17 と TiDB | PostgreSQL は B の UPDATE が A を待った後 `40001`。TiDB は B の UPDATE が A を待った後 `UPDATE 1`、`RETURNING` は 0、その後の SELECT も 0、COMMIT で `40001`。最終の在庫はどちらも 0 |
| TiDB の再現 | {{same:results/tidb/r2-stock_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-stock_RR_run1_20261203-182701.json|results/pg18/r2-stock_RR_run1_20261203-183212.json}} |

PostgreSQL 17（[r2-stock_RR_run1_20261203-182701.txt](results/pg17/r2-stock_RR_run1_20261203-182701.txt)）:

```text
{{steps:results/pg17/r2-stock_RR_run1_20261203-182701.txt}}
```

TiDB（[r2-stock_RR_run1_20261203-185710.txt](results/tidb/r2-stock_RR_run1_20261203-185710.txt)）:

```text
{{steps:results/tidb/r2-stock_RR_run1_20261203-185710.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-stock_RC_run1_20261203-182709.txt}} / TiDB {{runat:results/tidb/r2-stock_RC_run1_20261203-185758.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-stock_RC_run1_20261203-182709.json|results/tidb/r2-stock_RC_run1_20261203-185758.json}} |
| TiDB の再現 | {{same:results/tidb/r2-stock_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-stock_RC_run1_20261203-182709.json|results/pg18/r2-stock_RC_run1_20261203-183220.json}} |

TiDB（[r2-stock_RC_run1_20261203-185758.txt](results/tidb/r2-stock_RC_run1_20261203-185758.txt)。PostgreSQL 17 は [r2-stock_RC_run1_20261203-182709.txt](results/pg17/r2-stock_RC_run1_20261203-182709.txt)）:

```text
{{steps:results/tidb/r2-stock_RC_run1_20261203-185758.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-stock_RR_run1_20261203-185710.txt}}
```

### `r2-stock-read`

両方が在庫 1 を読んだ後、A が減らしてコミットし、その後で B が減らす（待ちは無い）。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-stock-read_RR_run1_20261203-182712.txt}} / TiDB {{runat:results/tidb/r2-stock-read_RR_run1_20261203-185843.txt}} |
| PostgreSQL 17 と TiDB | PostgreSQL は B の UPDATE で `40001`。TiDB は B の UPDATE が `UPDATE 1`、`RETURNING` は 0、COMMIT で `40001`。最終の在庫はどちらも 0 |
| TiDB の再現 | {{same:results/tidb/r2-stock-read_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-stock-read_RR_run1_20261203-182712.json|results/pg18/r2-stock-read_RR_run1_20261203-183223.json}} |

PostgreSQL 17（[r2-stock-read_RR_run1_20261203-182712.txt](results/pg17/r2-stock-read_RR_run1_20261203-182712.txt)）:

```text
{{steps:results/pg17/r2-stock-read_RR_run1_20261203-182712.txt}}
```

TiDB（[r2-stock-read_RR_run1_20261203-185843.txt](results/tidb/r2-stock-read_RR_run1_20261203-185843.txt)）:

```text
{{steps:results/tidb/r2-stock-read_RR_run1_20261203-185843.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-stock-read_RC_run1_20261203-182715.txt}} / TiDB {{runat:results/tidb/r2-stock-read_RC_run1_20261203-185919.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-stock-read_RC_run1_20261203-182715.json|results/tidb/r2-stock-read_RC_run1_20261203-185919.json}} |
| TiDB の再現 | {{same:results/tidb/r2-stock-read_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-stock-read_RC_run1_20261203-182715.json|results/pg18/r2-stock-read_RC_run1_20261203-183226.json}} |

TiDB（[r2-stock-read_RC_run1_20261203-185919.txt](results/tidb/r2-stock-read_RC_run1_20261203-185919.txt)。PostgreSQL 17 は [r2-stock-read_RC_run1_20261203-182715.txt](results/pg17/r2-stock-read_RC_run1_20261203-182715.txt)）:

```text
{{steps:results/tidb/r2-stock-read_RC_run1_20261203-185919.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-stock-read_RR_run1_20261203-185843.txt}}
```

### `r2-version`

`version` 列の楽観ロック（JPA の `@Version` と同じ形）。両方が version 0 を読み、A が先に更新してコミットする。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-version_RR_run1_20261203-182718.txt}} / TiDB {{runat:results/tidb/r2-version_RR_run1_20261203-185954.txt}} |
| PostgreSQL 17 と TiDB | PostgreSQL は B の `UPDATE ... WHERE version = 0` で `40001`。TiDB は `UPDATE 1`（PostgreSQL の READ COMMITTED なら `UPDATE 0`）、COMMIT で `40001`。最終値はどちらも A の更新 |
| TiDB の再現 | {{same:results/tidb/r2-version_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-version_RR_run1_20261203-182718.json|results/pg18/r2-version_RR_run1_20261203-183229.json}} |

PostgreSQL 17（[r2-version_RR_run1_20261203-182718.txt](results/pg17/r2-version_RR_run1_20261203-182718.txt)）:

```text
{{steps:results/pg17/r2-version_RR_run1_20261203-182718.txt}}
```

TiDB（[r2-version_RR_run1_20261203-185954.txt](results/tidb/r2-version_RR_run1_20261203-185954.txt)）:

```text
{{steps:results/tidb/r2-version_RR_run1_20261203-185954.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-version_RC_run1_20261203-182721.txt}} / TiDB {{runat:results/tidb/r2-version_RC_run1_20261203-190029.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-version_RC_run1_20261203-182721.json|results/tidb/r2-version_RC_run1_20261203-190029.json}} |
| TiDB の再現 | {{same:results/tidb/r2-version_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-version_RC_run1_20261203-182721.json|results/pg18/r2-version_RC_run1_20261203-183232.json}} |

TiDB（[r2-version_RC_run1_20261203-190029.txt](results/tidb/r2-version_RC_run1_20261203-190029.txt)。PostgreSQL 17 は [r2-version_RC_run1_20261203-182721.txt](results/pg17/r2-version_RC_run1_20261203-182721.txt)）:

```text
{{steps:results/tidb/r2-version_RC_run1_20261203-190029.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-version_RR_run1_20261203-185954.txt}}
```

### `r2-upsert-update`

同じキーに2人が `INSERT ... ON CONFLICT (k) DO UPDATE ... RETURNING v` を送る。A は `'a'` を入れ（衝突なし）、B は衝突したら `v = r2_kv.v || '+b'` に更新する。B のスナップショットには、A の行は入っていない。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-upsert-update_RR_run1_20261203-182729.txt}} / TiDB {{runat:results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt}} |
| PostgreSQL 17 と TiDB | PostgreSQL は B の文が A を待った後 `40001`。TiDB は B の文が A を待った後 `INSERT 0 1`、`RETURNING` は `a+b`（A がコミットした `a` から更新した値）、COMMIT で `40001`。最終値はどちらも `a` |
| TiDB の再現 | {{same:results/tidb/r2-upsert-update_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-upsert-update_RR_run1_20261203-182729.json|results/pg18/r2-upsert-update_RR_run1_20261203-183240.json}} |

PostgreSQL 17（[r2-upsert-update_RR_run1_20261203-182729.txt](results/pg17/r2-upsert-update_RR_run1_20261203-182729.txt)）:

```text
{{steps:results/pg17/r2-upsert-update_RR_run1_20261203-182729.txt}}
```

TiDB（[r2-upsert-update_RR_run1_20261203-190109.txt](results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt)）:

```text
{{steps:results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-upsert-update_RC_run1_20261203-182737.txt}} / TiDB {{runat:results/tidb/r2-upsert-update_RC_run1_20261203-190156.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-upsert-update_RC_run1_20261203-182737.json|results/tidb/r2-upsert-update_RC_run1_20261203-190156.json}} |
| TiDB の再現 | {{same:results/tidb/r2-upsert-update_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-upsert-update_RC_run1_20261203-182737.json|results/pg18/r2-upsert-update_RC_run1_20261203-183248.json}} |

TiDB（[r2-upsert-update_RC_run1_20261203-190156.txt](results/tidb/r2-upsert-update_RC_run1_20261203-190156.txt)。PostgreSQL 17 は [r2-upsert-update_RC_run1_20261203-182737.txt](results/pg17/r2-upsert-update_RC_run1_20261203-182737.txt)）:

```text
{{steps:results/tidb/r2-upsert-update_RC_run1_20261203-190156.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt}}
```

### `r2-upsert-nothing`

同じキーに2人が `INSERT ... ON CONFLICT DO NOTHING` を送る。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-upsert-nothing_RR_run1_20261203-182745.txt}} / TiDB {{runat:results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-upsert-nothing_RR_run1_20261203-182745.json|results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.json}} |
| TiDB の再現 | {{same:results/tidb/r2-upsert-nothing_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-upsert-nothing_RR_run1_20261203-182745.json|results/pg18/r2-upsert-nothing_RR_run1_20261203-183256.json}} |

TiDB（[r2-upsert-nothing_RR_run1_20261203-190243.txt](results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.txt)。PostgreSQL 17 は [r2-upsert-nothing_RR_run1_20261203-182745.txt](results/pg17/r2-upsert-nothing_RR_run1_20261203-182745.txt)）:

```text
{{steps:results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-upsert-nothing_RC_run1_20261203-182753.txt}} / TiDB {{runat:results/tidb/r2-upsert-nothing_RC_run1_20261203-190332.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-upsert-nothing_RC_run1_20261203-182753.json|results/tidb/r2-upsert-nothing_RC_run1_20261203-190332.json}} |
| TiDB の再現 | {{same:results/tidb/r2-upsert-nothing_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-upsert-nothing_RC_run1_20261203-182753.json|results/pg18/r2-upsert-nothing_RC_run1_20261203-183304.json}} |

TiDB（[r2-upsert-nothing_RC_run1_20261203-190332.txt](results/tidb/r2-upsert-nothing_RC_run1_20261203-190332.txt)。PostgreSQL 17 は [r2-upsert-nothing_RC_run1_20261203-182753.txt](results/pg17/r2-upsert-nothing_RC_run1_20261203-182753.txt)）:

```text
{{steps:results/tidb/r2-upsert-nothing_RC_run1_20261203-190332.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-upsert-nothing_RR_run1_20261203-190243.txt}}
```

### `r2-queue`

2つのワーカーが `FOR UPDATE SKIP LOCKED` で同時に次のジョブを取る（シナリオ3）。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-queue_RR_run1_20261203-182757.txt}} / TiDB {{runat:results/tidb/r2-queue_RR_run1_20261203-190415.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-queue_RR_run1_20261203-182757.json|results/tidb/r2-queue_RR_run1_20261203-190415.json}} |
| TiDB の再現 | {{same:results/tidb/r2-queue_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-queue_RR_run1_20261203-182757.json|results/pg18/r2-queue_RR_run1_20261203-183308.json}} |

TiDB（[r2-queue_RR_run1_20261203-190415.txt](results/tidb/r2-queue_RR_run1_20261203-190415.txt)。PostgreSQL 17 は [r2-queue_RR_run1_20261203-182757.txt](results/pg17/r2-queue_RR_run1_20261203-182757.txt)）:

```text
{{steps:results/tidb/r2-queue_RR_run1_20261203-190415.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-queue_RC_run1_20261203-182800.txt}} / TiDB {{runat:results/tidb/r2-queue_RC_run1_20261203-190455.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-queue_RC_run1_20261203-182800.json|results/tidb/r2-queue_RC_run1_20261203-190455.json}} |
| TiDB の再現 | {{same:results/tidb/r2-queue_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-queue_RC_run1_20261203-182800.json|results/pg18/r2-queue_RC_run1_20261203-183311.json}} |

TiDB（[r2-queue_RC_run1_20261203-190455.txt](results/tidb/r2-queue_RC_run1_20261203-190455.txt)。PostgreSQL 17 は [r2-queue_RC_run1_20261203-182800.txt](results/pg17/r2-queue_RC_run1_20261203-182800.txt)）:

```text
{{steps:results/tidb/r2-queue_RC_run1_20261203-190455.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-queue_RR_run1_20261203-190415.txt}}
```

### `r2-queue-stale`

ワーカー B がスナップショットを取った後、A がジョブ1を終えてコミットし、その後で B が次のジョブを取る（シナリオ3）。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-queue-stale_RR_run1_20261203-182803.txt}} / TiDB {{runat:results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt}} |
| PostgreSQL 17 と TiDB | PostgreSQL は B の `SKIP LOCKED` の読み取りで `40001`。TiDB は終わったジョブ1を返し、COMMIT で `40001`。監査で、B がジョブを取る前に件数を読む前提がやや不自然だと指摘を受け、第3ラウンドで、1つのトランザクションで2件を続けて処理する形（`r3-queue-batch`）に変えて実験し直した。同じ違いが出た（[ROUND3-RESULTS.md](ROUND3-RESULTS.ja.md)） |
| TiDB の再現 | {{same:results/tidb/r2-queue-stale_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-queue-stale_RR_run1_20261203-182803.json|results/pg18/r2-queue-stale_RR_run1_20261203-183314.json}} |

PostgreSQL 17（[r2-queue-stale_RR_run1_20261203-182803.txt](results/pg17/r2-queue-stale_RR_run1_20261203-182803.txt)）:

```text
{{steps:results/pg17/r2-queue-stale_RR_run1_20261203-182803.txt}}
```

TiDB（[r2-queue-stale_RR_run1_20261203-190530.txt](results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt)）:

```text
{{steps:results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2-queue-stale_RC_run1_20261203-182806.txt}} / TiDB {{runat:results/tidb/r2-queue-stale_RC_run1_20261203-190603.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/r2-queue-stale_RC_run1_20261203-182806.json|results/tidb/r2-queue-stale_RC_run1_20261203-190603.json}} |
| TiDB の再現 | {{same:results/tidb/r2-queue-stale_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2-queue-stale_RC_run1_20261203-182806.json|results/pg18/r2-queue-stale_RC_run1_20261203-183317.json}} |

TiDB（[r2-queue-stale_RC_run1_20261203-190603.txt](results/tidb/r2-queue-stale_RC_run1_20261203-190603.txt)。PostgreSQL 17 は [r2-queue-stale_RC_run1_20261203-182806.txt](results/pg17/r2-queue-stale_RC_run1_20261203-182806.txt)）:

```text
{{steps:results/tidb/r2-queue-stale_RC_run1_20261203-190603.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt}}
```
