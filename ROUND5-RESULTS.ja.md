# 検証結果（第5ラウンド）: Aurora DSQL との比較

[English](ROUND5-RESULTS.md) | **日本語**

このページは、[FINDINGS.md](FINDINGS.ja.md) の No. 11 と No. 12 の手順を Amazon Aurora DSQL で測った結果。第1・第2ラウンドの PostgreSQL 17 と TiDB のログと並べた。No. 11 は REPEATABLE READ の `SELECT ... FOR UPDATE` が古い値を返し、COMMIT で `40001` になるもの。No. 12 は REPEATABLE READ の UPDATE が成功を返し、COMMIT で `40001` になるもの。Aurora DSQL のドキュメントには、`SELECT ... FOR UPDATE` はロックを取らず、競合はコミットのときに判定すると書いてある（[Concurrency control in Aurora DSQL](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/working-with-concurrency-control.html)）。スナップショットの後にほかのトランザクションが変更してコミットした行に対して、`FOR UPDATE` がどの値を返すかは書いていない。

DSQL で実行したのは既存の4つのシナリオだけで、手順は変えていない。PostgreSQL 17 と TiDB は実行し直していない。それらのログにはリンクを張り、そのログに対して主張を機械で照合した。DSQL の結果は番号付きの発見には加えていない。

形式は [ROUND3-RESULTS.md](ROUND3-RESULTS.ja.md) と同じで、ログの抜粋は `results/` のファイルから機械的に埋め込んだ。3回一致、期待値、手順が待ったかどうか、ログの本数、ログの末尾の終了コードは、生成のときに機械で照合した。どれかが成り立たなければ生成が止まる。

## 環境

- Aurora DSQL: us-east-1 の単一リージョンのクラスタ。`admin` ロールで、手元の AWS CLI が作った IAM の認証トークン（有効期間15分）を使って接続した。サーバー: `160016 | PostgreSQL 16`（14本のログのヘッダーで機械確認）
- psql はほかの接続先と同じ `postgres:17.12` のイメージで、`sslmode=verify-full` を使った
- DSQL では各シナリオを REPEATABLE READ で3回ずつ実行した。待ちの判定の閾値は第1・第2ラウンドと同じ5秒で、5秒以内に応答が無い手順を「待った」と記録する
- PostgreSQL 17 はローカルの Docker の 17.12、TiDB は TiDB Cloud Starter（PostgreSQL 互換、us-east-1）。どちらも第1・第2ラウンドのログで、第2ラウンドの3つのシナリオは PostgreSQL 17 では1回ずつ実行した

## スナップショットを取る時点

DSQL のドキュメントには次のようにある。"For explicit transactions, Aurora DSQL takes a snapshot when it processes `BEGIN` or `START TRANSACTION`. This differs from PostgreSQL, where a `REPEATABLE READ` transaction takes its snapshot when the first statement that requires one runs."（明示的なトランザクションでは、DSQL は `BEGIN` の時点でスナップショットを取る。PostgreSQL の REPEATABLE READ は、スナップショットが要る最初の文の時点で取る。）4つのシナリオのどれでも、B の `BEGIN` は手順2、B の最初の文は手順4にある。A の COMMIT は下のシナリオの順に手順5、5、7、6にある。どちらの時点も A の COMMIT より前なので、3つのデータベースのどれでも、A の変更は B のスナップショットの後にコミットされる。

## 事前の確認（1回）

`sql/r5_dsql_precheck.sql`。実行日時は 2026-12-05 16:16:33 JST (2026-12-05T07:16:33Z)（[r5_dsql_precheck_20261205-161635.txt](results/dsql/r5_dsql_precheck_20261205-161635.txt)）:

```text
-- Round 5, before the scenarios: does Aurora DSQL accept the BEGIN that the scenarios use?
-- If a BEGIN fails, the next SELECT runs on its own (autocommit) and still returns its row,
-- so judge each level by the BEGIN line, not by the row.
SELECT version();
    version    
---------------
 PostgreSQL 16
(1 row)

SHOW transaction_isolation;
 transaction_isolation 
-----------------------
 repeatable read
(1 row)

BEGIN ISOLATION LEVEL REPEATABLE READ;
BEGIN
SELECT 1 AS rr_ok;
 rr_ok 
-------
     1
(1 row)

COMMIT;
COMMIT
BEGIN ISOLATION LEVEL READ COMMITTED;
ERROR:  0A000: Unsupported isolation level: READ COMMITTED
SELECT 1 AS rc_ok;
 rc_ok 
-------
     1
(1 row)

COMMIT;
WARNING:  25P01: there is no transaction in progress
COMMIT

# psql exit code: 0
```

- 機械で照合: `PostgreSQL 16` という行がある、`repeatable read` という行がある、`BEGIN` という行がちょうど1行、`0A000: Unsupported isolation level: READ COMMITTED` を含む行がある（ログ1本で確認）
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

- 実行日時（DSQL）: 2026-12-05 16:16:56 JST (2026-12-05T07:16:56Z)
- DSQL での再現: 3回の各手順の SQL・出力・待ちの有無が一致: `results/dsql/mr-forupdate_RR_run1_20261205-161706.txt`、`results/dsql/mr-forupdate_RR_run2_20261205-161715.txt`、`results/dsql/mr-forupdate_RR_run3_20261205-161725.txt`
- DSQL、機械で照合: 手順4は待たなかった（ログ3本で確認）。手順4の出力に `ERROR` を含む行が無い、`1 | 0` という行がある（ログ3本で確認）。手順8の出力に `UPDATE 1` という行がある（ログ3本で確認）。手順9の出力に `40001` を含む行がある、`OC000` を含む行がある（ログ3本で確認）。手順10の出力に `1 | 1` という行がある（ログ3本で確認）
- PostgreSQL 17、機械で照合（[1回目](results/pg17/mr-forupdate_RR_run1_20261203-172427.txt)）: 手順4は待った（ログ3本で確認）。手順4の出力に `40001` を含む行がある（ログ3本で確認）。手順8の出力に `25P02` を含む行がある（ログ3本で確認）。手順10の出力に `1 | 1` という行がある（ログ3本で確認）
- TiDB、機械で照合（[1回目](results/tidb/mr-forupdate_RR_run1_20261203-172641.txt)）: 手順4は待った（ログ3本で確認）。手順4の出力に `ERROR` を含む行が無い、`1 | 0` という行がある（ログ3本で確認）。手順8の出力に `UPDATE 1` という行がある（ログ3本で確認）。手順9の出力に `40001` を含む行がある（ログ3本で確認）。手順10の出力に `1 | 1` という行がある（ログ3本で確認）。第1ラウンドのこのログのヘッダーには、TiDB のビルドが無い

DSQL（[mr-forupdate_RR_run1_20261205-161706.txt](results/dsql/mr-forupdate_RR_run1_20261205-161706.txt)）:

```text
## mr-forupdate / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.144s, done   2.344s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.344s, done   2.637s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.637s, done   2.856s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   2.856s, done   3.148s]
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   3.148s, done   3.355s]
        | COMMIT;
        | COMMIT
step  6 B  (record) nothing was waiting (the earlier step had already finished)
step  7 B  [sent   3.355s, done   3.554s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   3.554s, done   3.757s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1;
        | UPDATE 1
step  9 B  [sent   3.757s, done   3.976s]
        | COMMIT;
        | ERROR:  40001: change conflicts with another transaction (OC000)
step 10 A  [sent   3.976s, done   4.179s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

準備（DSQL、1回目）:

```text
DROP TABLE IF EXISTS t_lock;
NOTICE:  00000: table "t_lock" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1364
DROP TABLE
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
CREATE TABLE
INSERT INTO t_lock VALUES (1, 0);
INSERT 0 1

# psql exit code: 0
```

### `r2-cx-c-lock`（No. 11）

`mr-forupdate` と同じ流れで、B はキーで行をロックする（`WHERE id = 1 FOR UPDATE`）。B の `FOR UPDATE` が返った後、3つ目のセッション C がトランザクションを始めずに同じ行を更新する。

- 実行日時（DSQL）: 2026-12-05 16:17:49 JST (2026-12-05T07:17:49Z)
- DSQL での再現: 3回の各手順の SQL・出力・待ちの有無が一致: `results/dsql/r2-cx-c-lock_RR_run1_20261205-161759.txt`、`results/dsql/r2-cx-c-lock_RR_run2_20261205-161810.txt`、`results/dsql/r2-cx-c-lock_RR_run3_20261205-161820.txt`
- DSQL、機械で照合: 手順4は待たなかった（ログ3本で確認）。手順7は待たなかった（ログ3本で確認）。手順4の出力に `ERROR` を含む行が無い、`1 | 0` という行がある（ログ3本で確認）。手順7の出力に `UPDATE 1` という行がある（ログ3本で確認）。手順9の出力に `40001` を含む行がある、`OC000` を含む行がある（ログ3本で確認）。手順11の出力に `1 | 101` という行がある（ログ3本で確認）
- PostgreSQL 17、機械で照合（[1回目](results/pg17/r2-cx-c-lock_RR_run1_20261203-182456.txt)）: 手順4は待った（ログ1本で確認）。手順7は待たなかった（ログ1本で確認）。手順4の出力に `40001` を含む行がある（ログ1本で確認）。手順11の出力に `1 | 101` という行がある（ログ1本で確認）
- TiDB、機械で照合（[1回目](results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt)）: 手順4は待った（ログ3本で確認）。手順7は待った（ログ3本で確認）。手順4の出力に `ERROR` を含む行が無い、`1 | 0` という行がある（ログ3本で確認）。手順9の出力に `40001` を含む行がある（ログ3本で確認）。手順11の出力に `1 | 101` という行がある（ログ3本で確認）。TiDB のビルドは `20261201-0dbe462`（3本のログのヘッダーで機械確認）

DSQL（[r2-cx-c-lock_RR_run1_20261205-161759.txt](results/dsql/r2-cx-c-lock_RR_run1_20261205-161759.txt)）:

```text
## r2-cx-c-lock / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.585s, done   2.787s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.787s, done   2.984s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.984s, done   3.271s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.271s, done   3.566s]
        | SELECT id, v FROM t_lock WHERE id = 1 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   3.566s, done   3.791s]
        | COMMIT;
        | COMMIT
step  6 B  (record) nothing was waiting (the earlier step had already finished)
step  7 C  [sent   3.791s, done   4.005s]
        | UPDATE t_lock SET v = v + 100 WHERE id = 1;
        | UPDATE 1
step  8 B  [sent   4.005s, done   4.201s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  9 B  [sent   4.201s, done   4.400s]
        | COMMIT;
        | ERROR:  40001: change conflicts with another transaction (OC000)
step 10 C  (record) nothing was waiting (the earlier step had already finished)
step 11 A  [sent   4.400s, done   4.605s]
        | SELECT id, v FROM t_lock;
        |  id |  v  
        | ----+-----
        |   1 | 101
        | (1 row)
        |
```

### `r2-c7-returning`（No. 12）

A と B が残高（100）を読む。A は10を引き、まだコミットしない。B は `RETURNING` を付けて20を引く。A がコミットする。B は残高を読み直してコミットする。

- 実行日時（DSQL）: 2026-12-05 16:18:27 JST (2026-12-05T07:18:27Z)
- DSQL での再現: 3回の各手順の SQL・出力・待ちの有無が一致: `results/dsql/r2-c7-returning_RR_run1_20261205-161837.txt`、`results/dsql/r2-c7-returning_RR_run2_20261205-161847.txt`、`results/dsql/r2-c7-returning_RR_run3_20261205-161856.txt`
- DSQL、機械で照合: 手順6は待たなかった（ログ3本で確認）。手順6の出力に `80` という行がある、`UPDATE 1` という行がある（ログ3本で確認）。手順9の出力に `80` という行がある（ログ3本で確認）。手順10の出力に `40001` を含む行がある、`OC000` を含む行がある（ログ3本で確認）。手順11の出力に `90` という行がある（ログ3本で確認）
- PostgreSQL 17、機械で照合（[1回目](results/pg17/r2-c7-returning_RR_run1_20261203-182328.txt)）: 手順6は待った（ログ1本で確認）。手順6の出力に `40001` を含む行がある（ログ1本で確認）。手順11の出力に `90` という行がある（ログ1本で確認）
- TiDB、機械で照合（[1回目](results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt)）: 手順6は待った（ログ3本で確認）。手順6の出力に `80` という行がある、`UPDATE 1` という行がある（ログ3本で確認）。手順9の出力に `80` という行がある（ログ3本で確認）。手順10の出力に `40001` を含む行がある（ログ3本で確認）。手順11の出力に `90` という行がある（ログ3本で確認）。TiDB のビルドは `20261201-0dbe462`（3本のログのヘッダーで機械確認）

DSQL（[r2-c7-returning_RR_run1_20261205-161837.txt](results/dsql/r2-c7-returning_RR_run1_20261205-161837.txt)）:

```text
## r2-c7-returning / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.124s, done   2.321s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.321s, done   2.527s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.527s, done   2.729s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   2.729s, done   2.963s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   2.963s, done   3.168s]
        | UPDATE accounts SET balance = balance - 10 WHERE id = 1 RETURNING balance;
        |  balance 
        | ---------
        |       90
        | (1 row)
        | 
        | UPDATE 1
step  6 B  [sent   3.168s, done   3.377s]
        | UPDATE accounts SET balance = balance - 20 WHERE id = 1 RETURNING balance;
        |  balance 
        | ---------
        |       80
        | (1 row)
        | 
        | UPDATE 1
step  7 A  [sent   3.378s, done   3.628s]
        | COMMIT;
        | COMMIT
step  8 B  (record) nothing was waiting (the earlier step had already finished)
step  9 B  [sent   3.628s, done   3.832s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       80
        | (1 row)
        | 
step 10 B  [sent   3.832s, done   4.039s]
        | COMMIT;
        | ERROR:  40001: change conflicts with another transaction (OC000)
step 11 A  [sent   4.039s, done   4.240s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       90
        | (1 row)
        |
```

### `r2-version`（No. 12）

JPA の `@Version` と同じ、`version` 列を使う楽観ロック。A と B が version 0 を読む。A が `WHERE version = 0` で更新してコミットする。その後、B が `WHERE version = 0` で更新してコミットする。

- 実行日時（DSQL）: 2026-12-05 16:18:57 JST (2026-12-05T07:18:57Z)
- DSQL での再現: 3回の各手順の SQL・出力・待ちの有無が一致: `results/dsql/r2-version_RR_run1_20261205-161907.txt`、`results/dsql/r2-version_RR_run2_20261205-161917.txt`、`results/dsql/r2-version_RR_run3_20261205-161926.txt`
- DSQL、機械で照合: 手順7は待たなかった（ログ3本で確認）。手順7の出力に `UPDATE 1` という行がある（ログ3本で確認）。手順8の出力に `40001` を含む行がある、`OC000` を含む行がある（ログ3本で確認）。手順9の出力に `5 |       1` という行がある（ログ3本で確認）
- PostgreSQL 17、機械で照合（[1回目](results/pg17/r2-version_RR_run1_20261203-182718.txt)）: 手順7は待たなかった（ログ1本で確認）。手順7の出力に `40001` を含む行がある（ログ1本で確認）。手順9の出力に `5 |       1` という行がある（ログ1本で確認）
- TiDB、機械で照合（[1回目](results/tidb/r2-version_RR_run1_20261203-185954.txt)）: 手順7は待たなかった（ログ3本で確認）。手順7の出力に `UPDATE 1` という行がある（ログ3本で確認）。手順8の出力に `40001` を含む行がある（ログ3本で確認）。手順9の出力に `5 |       1` という行がある（ログ3本で確認）。TiDB のビルドは `20261201-0dbe462`（3本のログのヘッダーで機械確認）

DSQL（[r2-version_RR_run1_20261205-161907.txt](results/dsql/r2-version_RR_run1_20261205-161907.txt)）:

```text
## r2-version / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 A  [sent   2.066s, done   2.258s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.258s, done   2.548s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.548s, done   2.792s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    1 |       0
        | (1 row)
        | 
step  4 B  [sent   2.792s, done   3.079s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    1 |       0
        | (1 row)
        | 
step  5 A  [sent   3.079s, done   3.276s]
        | UPDATE r2_items SET qty = 5, version = version + 1 WHERE id = 1 AND version = 0;
        | UPDATE 1
step  6 A  [sent   3.276s, done   3.483s]
        | COMMIT;
        | COMMIT
step  7 B  [sent   3.484s, done   3.681s]
        | UPDATE r2_items SET qty = 7, version = version + 1 WHERE id = 1 AND version = 0;
        | UPDATE 1
step  8 B  [sent   3.681s, done   3.887s]
        | COMMIT;
        | ERROR:  40001: change conflicts with another transaction (OC000)
step  9 A  [sent   3.887s, done   4.081s]
        | SELECT qty, version FROM r2_items WHERE id = 1;
        |  qty | version 
        | -----+---------
        |    5 |       1
        | (1 row)
        |
```

## 後片付け

`sql/r5_dsql_cleanup.sql`。実行日時は 2026-12-05 16:19:38 JST (2026-12-05T07:19:38Z)（[r5_dsql_cleanup_20261205-161941.txt](results/dsql/r5_dsql_cleanup_20261205-161941.txt)）:

```text
-- Round 5, after the scenarios: drop the tables that the scenarios made on Aurora DSQL, then list what is left.
DROP TABLE IF EXISTS t_lock;
DROP TABLE
DROP TABLE IF EXISTS accounts;
DROP TABLE
DROP TABLE IF EXISTS r2_items;
DROP TABLE
SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY 1;
 table_name 
------------
(0 rows)


# psql exit code: 0
```

- 機械で照合: `DROP TABLE` という行がちょうど3行、`(0 rows)` という行がある、`ERROR` を含む行が無い（ログ1本で確認）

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
