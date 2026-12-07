# 検証結果（第5ラウンド）: Aurora DSQL との比較

[English](ROUND5-RESULTS.md) | **日本語**

このページは、[FINDINGS.md](FINDINGS.ja.md) の No. 11 と No. 12 の手順を Amazon Aurora DSQL で測った結果。第1・第2ラウンドの PostgreSQL 17 と TiDB のログと並べた。No. 11 は REPEATABLE READ の `SELECT ... FOR UPDATE` が古い値を返し、COMMIT で `40001` になるもの。No. 12 は REPEATABLE READ の UPDATE が成功を返し、COMMIT で `40001` になるもの。Aurora DSQL のドキュメントには、`SELECT ... FOR UPDATE` はロックを取らず、競合はコミットのときに判定すると書いてある（[Concurrency control in Aurora DSQL](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/working-with-concurrency-control.html)）。スナップショットの後にほかのトランザクションが変更してコミットした行に対して、`FOR UPDATE` がどの値を返すかは書いていない。

DSQL で実行したのは既存の4つのシナリオだけで、手順は変えていない。PostgreSQL 17 と TiDB は実行し直していない。それらのログにはリンクを張り、そのログに対して主張を機械で照合した。DSQL の結果は番号付きの発見には加えていない。

形式は [ROUND3-RESULTS.md](ROUND3-RESULTS.ja.md) と同じで、ログの抜粋は `results/` のファイルから機械的に埋め込んだ。3回一致、期待値、手順が待ったかどうか、ログの本数、ログの末尾の終了コードは、生成のときに機械で照合した。どれかが成り立たなければ生成が止まる。

## 環境

- Aurora DSQL: us-east-1 の単一リージョンのクラスタ。`admin` ロールで、手元の AWS CLI が作った IAM の認証トークン（有効期間15分）を使って接続した。サーバー: {{server:results/dsql/*.txt}}
- psql はほかの接続先と同じ `postgres:17.12` のイメージで、`sslmode=verify-full` を使った
- DSQL では各シナリオを REPEATABLE READ で3回ずつ実行した。待ちの判定の閾値は第1・第2ラウンドと同じ5秒で、5秒以内に応答が無い手順を「待った」と記録する
- PostgreSQL 17 はローカルの Docker の 17.12、TiDB は TiDB Cloud Starter（PostgreSQL 互換、us-east-1）。どちらも第1・第2ラウンドのログで、第2ラウンドの3つのシナリオは PostgreSQL 17 では1回ずつ実行した

## スナップショットを取る時点

DSQL のドキュメントには次のようにある。"For explicit transactions, Aurora DSQL takes a snapshot when it processes `BEGIN` or `START TRANSACTION`. This differs from PostgreSQL, where a `REPEATABLE READ` transaction takes its snapshot when the first statement that requires one runs."（明示的なトランザクションでは、DSQL は `BEGIN` の時点でスナップショットを取る。PostgreSQL の REPEATABLE READ は、スナップショットが要る最初の文の時点で取る。）4つのシナリオのどれでも、B の `BEGIN` は手順2、B の最初の文は手順4にある。A の COMMIT は下のシナリオの順に手順5、5、7、6にある。どちらの時点も A の COMMIT より前なので、3つのデータベースのどれでも、A の変更は B のスナップショットの後にコミットされる。

## 事前の確認（1回）

`sql/r5_dsql_precheck.sql`。実行日時は {{runat:results/dsql/r5_dsql_precheck_20261205-161635.txt}}（[r5_dsql_precheck_20261205-161635.txt](results/dsql/r5_dsql_precheck_20261205-161635.txt)）:

```text
{{body:results/dsql/r5_dsql_precheck_20261205-161635.txt}}
```

- 機械で照合: {{expectl:results/dsql/r5_dsql_precheck_*.txt :: =PostgreSQL 16 :: =repeatable read :: #1 =BEGIN :: 0A000: Unsupported isolation level: READ COMMITTED}}
- `BEGIN ISOLATION LEVEL REPEATABLE READ` は受け付けられた。`BEGIN ISOLATION LEVEL READ COMMITTED` は `0A000` になった。[対応する SQL のページ](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/working-with-postgresql-compatibility-supported-sql-features.html)も、`BEGIN` には `ISOLATION LEVEL REPEATABLE READ` だけを載せている
- `rc_ok` の行は失敗した BEGIN の後に SELECT が単独で実行されて返したもので、READ COMMITTED のトランザクションの中で返したものではない。その後の COMMIT は `25P01: there is no transaction in progress` を出した

## まとめ

| シナリオ（発見） | データベース | B の `FOR UPDATE` か UPDATE は待ったか | B が受け取ったもの | B の UPDATE | `40001` が出た文 | 最終の値 |
|---|---|---|---|---|---|---|
| `mr-forupdate`（No. 11） | PostgreSQL 17 | A の COMMIT まで待った | 無し。`FOR UPDATE` 自体が失敗した | 実行されない（`25P02`、トランザクションが失敗している） | B の `FOR UPDATE`（手順4） | `v = 1` |
| | TiDB | A の COMMIT まで待った | `(1, 0)`。A が変える前の値 | `UPDATE 1` | B の COMMIT（手順9） | `v = 1` |
| | Aurora DSQL | 待たなかった | `(1, 0)`。A が変える前の値 | `UPDATE 1` | B の COMMIT（手順9） | `v = 1` |
| `r2-cx-c-lock`（No. 11） | PostgreSQL 17 | A の COMMIT まで待った。C の UPDATE（手順7）は待たなかった | 無し。`FOR UPDATE` 自体が失敗した | このシナリオには無い | B の `FOR UPDATE`（手順4） | `v = 101` |
| | TiDB | A の COMMIT まで待った。C の UPDATE（手順7）は B の COMMIT まで待った | `(1, 0)` | このシナリオには無い | B の COMMIT（手順9） | `v = 101` |
| | Aurora DSQL | 待たなかった。C の UPDATE（手順7）も待たなかった | `(1, 0)` | このシナリオには無い | B の COMMIT（手順9） | `v = 101` |
| `r2-c7-returning`（No. 12） | PostgreSQL 17 | B の UPDATE が A の COMMIT まで待った | 無し。UPDATE が失敗した | `40001` | B の UPDATE（手順6） | `balance = 90` |
| | TiDB | B の UPDATE が A の COMMIT まで待った | `RETURNING` の 80 と、B の SELECT（手順9）の 80 | `UPDATE 1` | B の COMMIT（手順10） | `balance = 90` |
| | Aurora DSQL | 待たなかった | `RETURNING` の 80 と、B の SELECT（手順9）の 80 | `UPDATE 1` | B の COMMIT（手順10） | `balance = 90` |
| `r2-version`（No. 12） | PostgreSQL 17 | 待たなかった（A はコミットを終えていた） | 無し。UPDATE が失敗した | `40001` | B の UPDATE（手順7） | `qty = 5, version = 1` |
| | TiDB | 待たなかった | 行が `version = 0` に当てはまった | `UPDATE 1` | B の COMMIT（手順8） | `qty = 5, version = 1` |
| | Aurora DSQL | 待たなかった | 行が `version = 0` に当てはまった | `UPDATE 1` | B の COMMIT（手順8） | `qty = 5, version = 1` |

## TiDB と DSQL で同じだった点と違った点

4つのシナリオすべてで同じだった点は次のとおり。

- B の `FOR UPDATE`、`UPDATE ... RETURNING`、`UPDATE ... WHERE version = 0` は、A がコミットする前の値に対して動き、成功を返した
- `40001` は、行を読んだ文や書いた文ではなく、B の COMMIT で出た
- 最終の値は PostgreSQL 17 と同じだった

違った点は次のとおり。

- 待つかどうか。TiDB では、B の `FOR UPDATE`（`mr-forupdate`、`r2-cx-c-lock`）と B の UPDATE（`r2-c7-returning`）が A の COMMIT まで待ち、`r2-cx-c-lock` の C の UPDATE が B の COMMIT まで待った。DSQL では待った手順は無かった
- `40001` のエラーの文面。TiDB は PostgreSQL と同じ `could not serialize access due to concurrent update` を出した。DSQL は `change conflicts with another transaction (OC000)` を出した

## DSQL のドキュメントと実測

- [Concurrency control in Aurora DSQL](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/working-with-concurrency-control.html) は、`SELECT ... FOR UPDATE` について次のように書いている。"Declares that Aurora DSQL adjudicates the selected rows as if the transaction writes to them. If another transaction runs `UPDATE`, `DELETE`, `SELECT ... FOR UPDATE`, or `SELECT ... FOR KEY SHARE` on the same row and commits first, the transaction that ran `SELECT ... FOR UPDATE` fails with an `OC000` response."（選んだ行は、そのトランザクションが書き込んだものとして判定する。ほかのトランザクションが同じ行に UPDATE などを実行して先にコミットすると、`FOR UPDATE` を実行したトランザクションは `OC000` で失敗する。）`r2-cx-c-lock` の B は、`FOR UPDATE` の後に何も書き込んでいないが、COMMIT は `OC000` で失敗した
- このページは `FOR UPDATE` がどの値を返すかを書いていない。DSQL では、A がコミットする前の値を返した（`mr-forupdate`、`r2-cx-c-lock`）
- このページはエラーを `ERROR: change conflicts with another transaction (OC000) (SQLSTATE 40001)` と示している。ここでは psql を `VERBOSITY=verbose` で動かしており、`ERROR:  40001: change conflicts with another transaction (OC000)` と出た。SQLSTATE と文面は同じ
- ここで引いたページに、実測と食い違う記述は無かった

## シナリオ

### `mr-forupdate`（No. 11）

A が行を変えて、まだコミットしない。B は、A が変える前の行にだけ当てはまる `SELECT ... WHERE v = 0 FOR UPDATE` を実行する。A がコミットする。B はテーブルを読み、行を更新してコミットする。

- 実行日時（DSQL）: {{runat:results/dsql/mr-forupdate_RR_run1_20261205-161706.txt}}
- DSQL での再現: {{same:results/dsql/mr-forupdate_RR_run*.json :: 3}}
- DSQL、機械で照合: {{waited:results/dsql/mr-forupdate_RR_run*.json :: 4 :: no}}。{{expect:results/dsql/mr-forupdate_RR_run*.json :: 4 :: !ERROR :: =1 | 0}}。{{expect:results/dsql/mr-forupdate_RR_run*.json :: 8 :: =UPDATE 1}}。{{expect:results/dsql/mr-forupdate_RR_run*.json :: 9 :: 40001 :: OC000}}。{{expect:results/dsql/mr-forupdate_RR_run*.json :: 10 :: =1 | 1}}
- PostgreSQL 17、機械で照合（[1回目](results/pg17/mr-forupdate_RR_run1_20261203-172427.txt)）: {{waited:results/pg17/mr-forupdate_RR_run*.json :: 4 :: yes}}。{{expect:results/pg17/mr-forupdate_RR_run*.json :: 4 :: 40001}}。{{expect:results/pg17/mr-forupdate_RR_run*.json :: 8 :: 25P02}}。{{expect:results/pg17/mr-forupdate_RR_run*.json :: 10 :: =1 | 1}}
- TiDB、機械で照合（[1回目](results/tidb/mr-forupdate_RR_run1_20261203-172641.txt)）: {{waited:results/tidb/mr-forupdate_RR_run*.json :: 4 :: yes}}。{{expect:results/tidb/mr-forupdate_RR_run*.json :: 4 :: !ERROR :: =1 | 0}}。{{expect:results/tidb/mr-forupdate_RR_run*.json :: 8 :: =UPDATE 1}}。{{expect:results/tidb/mr-forupdate_RR_run*.json :: 9 :: 40001}}。{{expect:results/tidb/mr-forupdate_RR_run*.json :: 10 :: =1 | 1}}。第1ラウンドのこのログのヘッダーには、TiDB のビルドが無い

DSQL（[mr-forupdate_RR_run1_20261205-161706.txt](results/dsql/mr-forupdate_RR_run1_20261205-161706.txt)）:

```text
{{steps:results/dsql/mr-forupdate_RR_run1_20261205-161706.txt}}
```

準備（DSQL、1回目）:

```text
{{prep:results/dsql/mr-forupdate_RR_run1_20261205-161706.txt}}
```

### `r2-cx-c-lock`（No. 11）

`mr-forupdate` と同じ流れで、B はキーで行をロックする（`WHERE id = 1 FOR UPDATE`）。B の `FOR UPDATE` が返った後、3つ目のセッション C がトランザクションを始めずに同じ行を更新する。

- 実行日時（DSQL）: {{runat:results/dsql/r2-cx-c-lock_RR_run1_20261205-161759.txt}}
- DSQL での再現: {{same:results/dsql/r2-cx-c-lock_RR_run*.json :: 3}}
- DSQL、機械で照合: {{waited:results/dsql/r2-cx-c-lock_RR_run*.json :: 4 :: no}}。{{waited:results/dsql/r2-cx-c-lock_RR_run*.json :: 7 :: no}}。{{expect:results/dsql/r2-cx-c-lock_RR_run*.json :: 4 :: !ERROR :: =1 | 0}}。{{expect:results/dsql/r2-cx-c-lock_RR_run*.json :: 7 :: =UPDATE 1}}。{{expect:results/dsql/r2-cx-c-lock_RR_run*.json :: 9 :: 40001 :: OC000}}。{{expect:results/dsql/r2-cx-c-lock_RR_run*.json :: 11 :: =1 | 101}}
- PostgreSQL 17、機械で照合（[1回目](results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.txt)）: {{waited:results/pg17/r2-cx-c-lock_RR_run*.json :: 4 :: yes}}。{{waited:results/pg17/r2-cx-c-lock_RR_run*.json :: 7 :: no}}。{{expect:results/pg17/r2-cx-c-lock_RR_run*.json :: 4 :: 40001}}。{{expect:results/pg17/r2-cx-c-lock_RR_run*.json :: 11 :: =1 | 101}}
- TiDB、機械で照合（[1回目](results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt)）: {{waited:results/tidb/r2-cx-c-lock_RR_run*.json :: 4 :: yes}}。{{waited:results/tidb/r2-cx-c-lock_RR_run*.json :: 7 :: yes}}。{{expect:results/tidb/r2-cx-c-lock_RR_run*.json :: 4 :: !ERROR :: =1 | 0}}。{{expect:results/tidb/r2-cx-c-lock_RR_run*.json :: 9 :: 40001}}。{{expect:results/tidb/r2-cx-c-lock_RR_run*.json :: 11 :: =1 | 101}}。TiDB のビルドは {{build:results/tidb/r2-cx-c-lock_RR_run*.txt}}

DSQL（[r2-cx-c-lock_RR_run1_20261205-161759.txt](results/dsql/r2-cx-c-lock_RR_run1_20261205-161759.txt)）:

```text
{{steps:results/dsql/r2-cx-c-lock_RR_run1_20261205-161759.txt}}
```

### `r2-c7-returning`（No. 12）

A と B が残高（100）を読む。A は10を引き、まだコミットしない。B は `RETURNING` を付けて20を引く。A がコミットする。B は残高を読み直してコミットする。

- 実行日時（DSQL）: {{runat:results/dsql/r2-c7-returning_RR_run1_20261205-161837.txt}}
- DSQL での再現: {{same:results/dsql/r2-c7-returning_RR_run*.json :: 3}}
- DSQL、機械で照合: {{waited:results/dsql/r2-c7-returning_RR_run*.json :: 6 :: no}}。{{expect:results/dsql/r2-c7-returning_RR_run*.json :: 6 :: =80 :: =UPDATE 1}}。{{expect:results/dsql/r2-c7-returning_RR_run*.json :: 9 :: =80}}。{{expect:results/dsql/r2-c7-returning_RR_run*.json :: 10 :: 40001 :: OC000}}。{{expect:results/dsql/r2-c7-returning_RR_run*.json :: 11 :: =90}}
- PostgreSQL 17、機械で照合（[1回目](results/pg17/r2-c7-returning_RR_run1_20261203-182328.txt)）: {{waited:results/pg17/r2-c7-returning_RR_run*.json :: 6 :: yes}}。{{expect:results/pg17/r2-c7-returning_RR_run*.json :: 6 :: 40001}}。{{expect:results/pg17/r2-c7-returning_RR_run*.json :: 11 :: =90}}
- TiDB、機械で照合（[1回目](results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt)）: {{waited:results/tidb/r2-c7-returning_RR_run*.json :: 6 :: yes}}。{{expect:results/tidb/r2-c7-returning_RR_run*.json :: 6 :: =80 :: =UPDATE 1}}。{{expect:results/tidb/r2-c7-returning_RR_run*.json :: 9 :: =80}}。{{expect:results/tidb/r2-c7-returning_RR_run*.json :: 10 :: 40001}}。{{expect:results/tidb/r2-c7-returning_RR_run*.json :: 11 :: =90}}。TiDB のビルドは {{build:results/tidb/r2-c7-returning_RR_run*.txt}}

DSQL（[r2-c7-returning_RR_run1_20261205-161837.txt](results/dsql/r2-c7-returning_RR_run1_20261205-161837.txt)）:

```text
{{steps:results/dsql/r2-c7-returning_RR_run1_20261205-161837.txt}}
```

### `r2-version`（No. 12）

JPA の `@Version` と同じ、`version` 列を使う楽観ロック。A と B が version 0 を読む。A が `WHERE version = 0` で更新してコミットする。その後、B が `WHERE version = 0` で更新してコミットする。

- 実行日時（DSQL）: {{runat:results/dsql/r2-version_RR_run1_20261205-161907.txt}}
- DSQL での再現: {{same:results/dsql/r2-version_RR_run*.json :: 3}}
- DSQL、機械で照合: {{waited:results/dsql/r2-version_RR_run*.json :: 7 :: no}}。{{expect:results/dsql/r2-version_RR_run*.json :: 7 :: =UPDATE 1}}。{{expect:results/dsql/r2-version_RR_run*.json :: 8 :: 40001 :: OC000}}。{{expect:results/dsql/r2-version_RR_run*.json :: 9 :: =5 |       1}}
- PostgreSQL 17、機械で照合（[1回目](results/pg17/r2-version_RR_run1_20261203-182718.txt)）: {{waited:results/pg17/r2-version_RR_run*.json :: 7 :: no}}。{{expect:results/pg17/r2-version_RR_run*.json :: 7 :: 40001}}。{{expect:results/pg17/r2-version_RR_run*.json :: 9 :: =5 |       1}}
- TiDB、機械で照合（[1回目](results/tidb/r2-version_RR_run1_20261203-185954.txt)）: {{waited:results/tidb/r2-version_RR_run*.json :: 7 :: no}}。{{expect:results/tidb/r2-version_RR_run*.json :: 7 :: =UPDATE 1}}。{{expect:results/tidb/r2-version_RR_run*.json :: 8 :: 40001}}。{{expect:results/tidb/r2-version_RR_run*.json :: 9 :: =5 |       1}}。TiDB のビルドは {{build:results/tidb/r2-version_RR_run*.txt}}

DSQL（[r2-version_RR_run1_20261205-161907.txt](results/dsql/r2-version_RR_run1_20261205-161907.txt)）:

```text
{{steps:results/dsql/r2-version_RR_run1_20261205-161907.txt}}
```

## 後片付け

`sql/r5_dsql_cleanup.sql`。実行日時は {{runat:results/dsql/r5_dsql_cleanup_20261205-161941.txt}}（[r5_dsql_cleanup_20261205-161941.txt](results/dsql/r5_dsql_cleanup_20261205-161941.txt)）:

```text
{{body:results/dsql/r5_dsql_cleanup_20261205-161941.txt}}
```

- 機械で照合: {{expectl:results/dsql/r5_dsql_cleanup_*.txt :: #3 =DROP TABLE :: =(0 rows) :: !ERROR}}

## 実行したコマンド

```text
python -I -X utf8 harness/run_single.py dsql sql/r5_dsql_precheck.sql
python -I -X utf8 harness/run_two.py dsql mr-forupdate RR --runs 3
python -I -X utf8 harness/run_two.py dsql r2-cx-c-lock RR --runs 3
python -I -X utf8 harness/run_two.py dsql r2-c7-returning RR --runs 3
python -I -X utf8 harness/run_two.py dsql r2-version RR --runs 3
python -I -X utf8 harness/run_single.py dsql sql/r5_dsql_cleanup.sql
```

`harness/common.py` は `.env` から `DSQLPG_HOST`、`DSQLPG_REGION`、`DSQLPG_AWS_PROFILE` を読み、`aws dsql generate-db-connect-admin-auth-token` でトークンを作る。ログではトークン、ホスト、クラスタの ID、トークンに含まれるアクセスキー ID を `<redacted>` に置き換えた。費用を確かめるため、`mr-forupdate` の後に `EXPLAIN ANALYZE VERBOSE` を1回実行した。対象は `t_lock` の `SELECT` と、ロールバックしたトランザクションの中の `FOR UPDATE` と `UPDATE`。その出力（文ごとの DPU の見積もり）は保存していない。
