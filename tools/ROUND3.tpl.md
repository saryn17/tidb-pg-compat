# 検証結果（第3ラウンド）: 第2ラウンドの監査で足した実測

[English](ROUND3-RESULTS.md) | **日本語**

第2ラウンドの成果物への監査（統合監査指摘書、2026-12-04）を受けて足した実測の記録。指摘書の M-06、M-07（タイムゾーンの主張がどのアプリに当たるか）、M-17（ジョブキューのシナリオの書き直し）、M-30（期待値の機械確認）に当たる。形式は [ROUND2-RESULTS.md](ROUND2-RESULTS.ja.md) と同じで、ログの抜粋は `results/` のファイルから機械的に埋め込んだ。3回一致、PostgreSQL 17 との一致、期待値の確認は、生成のときに機械で照合した。どれかが成り立たなければ生成が止まる。期待値の確認は、決めた行があるか、無いか、何行あるかを見る。JDBC のログでは、接続方式（(i)〜(iii)）のブロックごとに照合した。ほかのログ（psql、2セッションの実験）では、どの条件の行かまでは見ていない。ログの本数（3本）と、ログの末尾の終了コード（0）も照合する。第4ラウンドの監査（2026-12-04）を受けて、JDBC の期待値をブロックごとの照合に変え、本数と終了コードの照合を足し、`DEFAULT CURRENT_TIMESTAMP` の差の書き方を「約9時間前（分単位に丸めた差が -32400 秒）」に直した。

監査の指摘ごとの対応は [AUDIT-LOG.md](AUDIT-LOG.ja.md) の「第2ラウンド監査への対応」にある。

## 環境

- PostgreSQL 17.12（ローカルの Docker）と TiDB Cloud Starter（PostgreSQL 互換、us-east-1）で、どちらも3回ずつ実行した。TiDB のビルドは {{build:results/tidb/r3*.txt}}
- Java は `eclipse-temurin:21-jdk`（OpenJDK 21.0.13.1）と pgJDBC 42.7.15。JVM は `-Duser.timezone=Asia/Tokyo` で起動した
- 現在時刻を比べる項目は、実行のたびに値が変わらないよう、差を分に丸めて出した（Java は秒で表示し、60秒単位に丸めた）

## まとめ

| 実験 | PostgreSQL 17 | TiDB |
|---|---|---|
| M-06 JDBC で timestamptz の列に「東京の 2026-12-03 12:00」を入れる。接続は (i) そのまま、(ii) URL に `options=-c%20TimeZone=Asia/Tokyo`、(iii) 接続後に `SET TIME ZONE 'Asia/Tokyo'` | 3通りとも、`setString` が `42804` で拒否され、残りの4通りは正しい時刻 | (i) のセッションは UTC、(ii) と (iii) は Asia/Tokyo。3通りとも、`setObject(LocalDateTime)`、`setString`、SQL 文中のリテラルが +32400 秒（9時間後）。`setTimestamp` と `setObject(OffsetDateTime)` は正しい時刻 |
| M-07 timestamp（タイムゾーンなし）の列の `DEFAULT CURRENT_TIMESTAMP` | (i) と (iii) で、JVM の `LocalDateTime.now()` と同じ時刻 | (i) と (iii) で、`LocalDateTime.now()` より約9時間前（分単位に丸めた差が -32400 秒。UTC の時刻） |
| M-07 `LocalDateTime` を timestamp の列に入れて読み戻す | `2026-12-03T12:00` のまま | 同じ |
| M-07 psql で `SET TIME ZONE 'Asia/Tokyo'` の後に東京の現在時刻と比べる | `DEFAULT CURRENT_TIMESTAMP`、`now()::timestamp`、`LOCALTIMESTAMP`、`now() AT TIME ZONE 'Asia/Tokyo'` がどれも差0分 | `DEFAULT CURRENT_TIMESTAMP` と `now()::timestamp` が -540 分。`LOCALTIMESTAMP` と `now() AT TIME ZONE 'Asia/Tokyo'` は差0分 |
| M-17 ジョブキュー。1つのトランザクションで2件を続けて処理する（REPEATABLE READ） | B の2件目の取り出しが `40001` | B の2件目の取り出しが、A が終えたジョブ2を返す。B の COMMIT で `40001` |
| M-17 同じ手順（READ COMMITTED） | B はジョブ3を取り、COMMIT が通る | 同じ |

分かったこと:

- No. 2（オフセットの無い入力を UTC として読む）は、JDBC の普通の使い方にも当たる。セッションのタイムゾーンを Asia/Tokyo にしても（(ii) と (iii)）、`LocalDateTime` とリテラルは9時間ずれたままだった。セッションの TimeZone を設定する方法は、この入力の回避策にならない。第2ラウンドの FINDINGS.md は「JDBC のずれは No. 7（JDBC のセッションが UTC）だけでも起きる」と書き、No. 2 と切り分けていなかった。セッションを Asia/Tokyo にしてもずれたので、JDBC のずれは No. 7 が無くても No. 2 で起きる
- `DEFAULT CURRENT_TIMESTAMP` の timestamp の列は、セッションが Asia/Tokyo でも UTC の時刻で入る。psql でも同じで、`now()::timestamp` も UTC の時刻を返した。`LOCALTIMESTAMP` と `now() AT TIME ZONE 'Asia/Tokyo'` は東京の時刻を返した
- `LocalDateTime` を timestamp の列に入れて読み戻した値は、どちらもずれなかった
- (ii) の `options` の指定は、TiDB でもセッションの TimeZone に反映された（`SHOW TimeZone` が Asia/Tokyo）
- ジョブキューは、1つの REPEATABLE READ のトランザクションで2件を続けて処理する形でも、第2ラウンドの `r2-queue-stale` と同じ違いが出た

## M-06、M-07: JDBC

プログラムは [java/R3TzJdbc.java](java/R3TzJdbc.java)。3通りの接続のそれぞれで、timestamptz の列に5通りで入れ、保存されたエポック秒と 1796266800（東京の 12:00）との差を秒で出す。(i) と (iii) では、続けて timestamp の列を試す。

- PostgreSQL 17: {{same:results/pg17/r3_tz_jdbc_*.txt :: 3}}
- TiDB: {{same:results/tidb/r3_tz_jdbc_*.txt :: 3}}
- PostgreSQL 17 の期待値（接続方式のブロックごとに機械で確認）:
  - {{expectb:results/pg17/r3_tz_jdbc_*.txt :: (i) :: =SHOW TimeZone right after connecting: Asia/Tokyo :: !SHOW TimeZone after SET TIME ZONE :: a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s :: insert b setString("2026-12-03 12:00:00"): error 42804 :: c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s :: d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s :: e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s :: 1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock) :: 2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00}}
  - {{expectb:results/pg17/r3_tz_jdbc_*.txt :: (ii) :: =SHOW TimeZone right after connecting: Asia/Tokyo :: !SHOW TimeZone after SET TIME ZONE :: a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s :: insert b setString("2026-12-03 12:00:00"): error 42804 :: c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s :: d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s :: e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s :: !M-07}}
  - {{expectb:results/pg17/r3_tz_jdbc_*.txt :: (iii) :: =SHOW TimeZone right after connecting: Asia/Tokyo :: =SHOW TimeZone after SET TIME ZONE: Asia/Tokyo :: a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s :: insert b setString("2026-12-03 12:00:00"): error 42804 :: c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s :: d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s :: e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s :: 1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock) :: 2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00}}
- TiDB の期待値（接続方式のブロックごとに機械で確認）:
  - {{expectb:results/tidb/r3_tz_jdbc_*.txt :: (i) :: =SHOW TimeZone right after connecting: UTC :: !SHOW TimeZone after SET TIME ZONE :: a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s :: b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s :: c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s :: d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s :: e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s :: 1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: -32400 s :: 2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00 :: !error}}
  - {{expectb:results/tidb/r3_tz_jdbc_*.txt :: (ii) :: =SHOW TimeZone right after connecting: Asia/Tokyo :: !SHOW TimeZone after SET TIME ZONE :: a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s :: b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s :: c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s :: d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s :: e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s :: !M-07 :: !error}}
  - {{expectb:results/tidb/r3_tz_jdbc_*.txt :: (iii) :: =SHOW TimeZone right after connecting: UTC :: =SHOW TimeZone after SET TIME ZONE: Asia/Tokyo :: a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s :: b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s :: c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s :: d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s :: e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s :: 1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: -32400 s :: 2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00 :: !error}}

TiDB の1回目（`results/tidb/r3_tz_jdbc_20261204-104618.txt`）:

```text
{{body:results/tidb/r3_tz_jdbc_20261204-104618.txt}}
```

PostgreSQL 17 の1回目（`results/pg17/r3_tz_jdbc_20261204-104510.txt`）:

```text
{{body:results/pg17/r3_tz_jdbc_20261204-104510.txt}}
```

## M-07: psql の Asia/Tokyo のセッション

SQL は [sql/r3_ts_psql.sql](sql/r3_ts_psql.sql)。表の定義は Java の `r3_ts` と同じ。現在時刻そのものは実行のたびに変わるので、東京の現在時刻（`now()` のエポック秒に 32400 秒を足したもの）との差を分で出した。`extract(epoch FROM timestamp)` は、タイムゾーンなしの値を UTC の時刻として数える。

- PostgreSQL 17: {{same:results/pg17/r3_ts_psql_*.txt :: 3}}
- TiDB: {{same:results/tidb/r3_ts_psql_*.txt :: 3}}
- PostgreSQL 17 の期待値（機械で確認）: {{expectl:results/pg17/r3_ts_psql_*.txt :: =0 |          0 |                  0 |                0}}
- TiDB の期待値（機械で確認）: {{expectl:results/tidb/r3_ts_psql_*.txt :: =-540 |       -540 |                  0 |                0}}

TiDB の1回目（`results/tidb/r3_ts_psql_20261204-104722.txt`）:

```text
{{body:results/tidb/r3_ts_psql_20261204-104722.txt}}
```

PostgreSQL 17 の結果の行は、4つとも `0` だった（上の期待値の確認を参照）。

## M-17: ジョブキュー（1つのトランザクションで2件を続けて処理する）

第2ラウンドの `r2-queue-stale` は、ワーカー B がジョブを取る前に `count(*)` を読む手順で、不自然だという指摘を受けた。ここでは、ワーカー B が1つのトランザクションでジョブを2件続けて処理する形にした。B がジョブ1を取って処理している間に、ワーカー A が次の空きのジョブ2を取り、終えてコミットする。その後で B がジョブ1を終え、同じトランザクションで次のジョブを取りにいく。定義は [harness/scenarios.py](harness/scenarios.py) の `r3_queue_batch`。表は `r2-queue-stale` と同じ `r2_jobs`（ジョブ1〜3が `new`）。

- PostgreSQL 17、REPEATABLE READ: {{same:results/pg17/r3-queue-batch_RR_run*.json :: 3}}
- TiDB、REPEATABLE READ: {{same:results/tidb/r3-queue-batch_RR_run*.json :: 3}}
- PostgreSQL 17、READ COMMITTED: {{same:results/pg17/r3-queue-batch_RC_run*.json :: 3}}
- TiDB、READ COMMITTED: {{same:results/tidb/r3-queue-batch_RC_run*.json :: 3}}
- READ COMMITTED の PostgreSQL 17 と TiDB: {{eq:results/pg17/r3-queue-batch_RC_run1_20261204-104543.json|results/tidb/r3-queue-batch_RC_run1_20261204-104825.json}}
- PostgreSQL 17、REPEATABLE READ の期待値（機械で確認）: {{expect:results/pg17/r3-queue-batch_RR_run*.json :: 8 :: 40001}}。{{expect:results/pg17/r3-queue-batch_RR_run*.json :: 10 :: =1 | new :: =2 | done :: =3 | new}}
- TiDB、REPEATABLE READ の期待値（機械で確認）: {{expect:results/tidb/r3-queue-batch_RR_run*.json :: 8 :: !ERROR :: #1 =2}}。{{expect:results/tidb/r3-queue-batch_RR_run*.json :: 9 :: 40001}}。{{expect:results/tidb/r3-queue-batch_RR_run*.json :: 10 :: =1 | new :: =2 | done :: =3 | new}}

TiDB、REPEATABLE READ の1回目（`results/tidb/r3-queue-batch_RR_run1_20261204-104755.txt`）:

```text
{{steps:results/tidb/r3-queue-batch_RR_run1_20261204-104755.txt}}
```

PostgreSQL 17、REPEATABLE READ の1回目（`results/pg17/r3-queue-batch_RR_run1_20261204-104534.txt`）:

```text
{{steps:results/pg17/r3-queue-batch_RR_run1_20261204-104534.txt}}
```

TiDB の B は手順8で、A がすでに終えたジョブ2を受け取る。この実験の B はジョブ2を処理せずに COMMIT したが、アプリが受け取ったジョブを処理する作りなら、メール送信のようにデータベースの外に残る処理は A と B で2回実行される。B の COMMIT は `40001` で失敗するので、B が手順7で付けたジョブ1の `done` も取り消され、ジョブ1は `new` のまま残る。PostgreSQL でも B のジョブ1の `done` は取り消されるが、ジョブ2を処理する前に手順8で止まる。READ COMMITTED では、どちらも手順8でジョブ3を返した。

## 第2ラウンドの主な主張の期待値（M-30）

3回同じ結果になることは再現性を示すが、それが意図した結果であることは示さない（3回とも意図しないエラーでも一致する）。記事と報告に使う主張について、期待する SQLSTATE、行、コマンドタグ、最終状態を機械で確かめた。括弧内は確かめたログの本数で、PostgreSQL 17 の実験の一部は1回しか実行していない。

### No. 2: オフセットの無い入力（`r2_probe_tz`、Asia/Tokyo のセッション）

- PostgreSQL 17: {{expectl:results/pg17/r2_probe_tz_*.txt :: naive         | 2026-12-03 12:00:00+09 | 1796266800 :: offset+09     | 2026-12-03 12:00:00+09 | 1796266800 :: prepared      | 2026-12-03 12:00:00+09 | 1796266800 :: ts_column     | 2026-12-03 12:00:00+09 | 1796266800 :: via_timestamp | 2026-12-03 12:00:00+09 | 1796266800}}
- TiDB: {{expectl:results/tidb/r2_probe_tz_*.txt :: naive         | 2026-12-03 21:00:00+09 | 1796299200 :: offset+09     | 2026-12-03 12:00:00+09 | 1796266800 :: prepared      | 2026-12-03 21:00:00+09 | 1796299200 :: ts_column     | 2026-12-03 21:00:00+09 | 1796299200 :: via_timestamp | 2026-12-03 21:00:00+09 | 1796299200}}

### No. 11: REPEATABLE READ の `FOR UPDATE` が古い値を返す（`mr-forupdate`）

- PostgreSQL 17: {{expect:results/pg17/mr-forupdate_RR_run*.json :: 4 :: 40001}}。{{expect:results/pg17/mr-forupdate_RR_run*.json :: 10 :: =1 | 1}}
- TiDB: {{expect:results/tidb/mr-forupdate_RR_run*.json :: 4 :: !ERROR :: =1 | 0}}。{{expect:results/tidb/mr-forupdate_RR_run*.json :: 8 :: =UPDATE 1}}。{{expect:results/tidb/mr-forupdate_RR_run*.json :: 9 :: 40001}}。{{expect:results/tidb/mr-forupdate_RR_run*.json :: 10 :: =1 | 1}}

### No. 12: REPEATABLE READ の UPDATE が成功を返し、COMMIT で `40001`

- 第1ラウンド Case 7-1、PostgreSQL 17: {{expect:results/pg17/case7-1_RR_run*.json :: 6 :: 40001}}。{{expect:results/pg17/case7-1_RR_run*.json :: 9 :: =90}}
- 第1ラウンド Case 7-1、TiDB: {{expect:results/tidb/case7-1_RR_run*.json :: 6 :: =UPDATE 1 :: !ERROR}}。{{expect:results/tidb/case7-1_RR_run*.json :: 8 :: 40001}}。{{expect:results/tidb/case7-1_RR_run*.json :: 9 :: =90}}
- `RETURNING`、PostgreSQL 17: {{expect:results/pg17/r2-c7-returning_RR_run*.json :: 6 :: 40001}}
- `RETURNING`、TiDB: {{expect:results/tidb/r2-c7-returning_RR_run*.json :: 6 :: =80 :: =UPDATE 1}}。{{expect:results/tidb/r2-c7-returning_RR_run*.json :: 10 :: 40001}}。{{expect:results/tidb/r2-c7-returning_RR_run*.json :: 11 :: =90}}
- `version` 列、PostgreSQL 17: {{expect:results/pg17/r2-version_RR_run*.json :: 7 :: 40001}}
- `version` 列、TiDB: {{expect:results/tidb/r2-version_RR_run*.json :: 7 :: =UPDATE 1}}。{{expect:results/tidb/r2-version_RR_run*.json :: 8 :: 40001}}。{{expect:results/tidb/r2-version_RR_run*.json :: 9 :: =5 |       1}}
- `ON CONFLICT DO UPDATE`、PostgreSQL 17: {{expect:results/pg17/r2-upsert-update_RR_run*.json :: 4 :: 40001}}
- `ON CONFLICT DO UPDATE`、TiDB: {{expect:results/tidb/r2-upsert-update_RR_run*.json :: 4 :: =a+b :: =INSERT 0 1}}。{{expect:results/tidb/r2-upsert-update_RR_run*.json :: 7 :: 40001}}。{{expect:results/tidb/r2-upsert-update_RR_run*.json :: 8 :: =1 | a}}

### シナリオ1: 在庫の確保（`r2-stock`、REPEATABLE READ）

- PostgreSQL 17: {{expect:results/pg17/r2-stock_RR_run*.json :: 4 :: 40001}}。{{expect:results/pg17/r2-stock_RR_run*.json :: 9 :: #1 =0}}
- TiDB: {{expect:results/tidb/r2-stock_RR_run*.json :: 4 :: =UPDATE 1 :: #1 =0}}。{{expect:results/tidb/r2-stock_RR_run*.json :: 8 :: 40001}}。{{expect:results/tidb/r2-stock_RR_run*.json :: 9 :: #1 =0}}

### シナリオ3: ジョブキュー（`r2-queue-stale`、REPEATABLE READ）

- PostgreSQL 17: {{expect:results/pg17/r2-queue-stale_RR_run*.json :: 4 :: 40001}}。{{expect:results/pg17/r2-queue-stale_RR_run*.json :: 6 :: =1 | done :: =2 | new :: =3 | new}}
- TiDB: {{expect:results/tidb/r2-queue-stale_RR_run*.json :: 4 :: !ERROR :: #1 =1}}。{{expect:results/tidb/r2-queue-stale_RR_run*.json :: 5 :: 40001}}。{{expect:results/tidb/r2-queue-stale_RR_run*.json :: 6 :: =1 | done :: =2 | new :: =3 | new}}

1つのトランザクションで2件を処理する形（M-17）の期待値は、上の M-17 の節にある。
