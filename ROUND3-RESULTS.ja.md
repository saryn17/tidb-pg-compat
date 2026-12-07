# 検証結果（第3ラウンド）: 第2ラウンドの監査で足した実測

[English](ROUND3-RESULTS.md) | **日本語**

第2ラウンドの成果物への監査（統合監査指摘書、2026-12-04）を受けて足した実測の記録。指摘書の M-06、M-07（タイムゾーンの主張がどのアプリに当たるか）、M-17（ジョブキューのシナリオの書き直し）、M-30（期待値の機械確認）に当たる。形式は [ROUND2-RESULTS.md](ROUND2-RESULTS.ja.md) と同じで、ログの抜粋は `results/` のファイルから機械的に埋め込んだ。3回一致、PostgreSQL 17 との一致、期待値の確認は、生成のときに機械で照合した。どれかが成り立たなければ生成が止まる。期待値の確認は、決めた行があるか、無いか、何行あるかを見る。JDBC のログでは、接続方式（(i)〜(iii)）のブロックごとに照合した。ほかのログ（psql、2セッションの実験）では、どの条件の行かまでは見ていない。ログの本数（3本）と、ログの末尾の終了コード（0）も照合する。第4ラウンドの監査（2026-12-04）を受けて、JDBC の期待値をブロックごとの照合に変え、本数と終了コードの照合を足し、`DEFAULT CURRENT_TIMESTAMP` の差の書き方を「約9時間前（分単位に丸めた差が -32400 秒）」に直した。

監査の指摘ごとの対応は [AUDIT-LOG.md](AUDIT-LOG.ja.md) の「第2ラウンド監査への対応」にある。

## 環境

- PostgreSQL 17.12（ローカルの Docker）と TiDB Cloud Starter（PostgreSQL 互換、us-east-1）で、どちらも3回ずつ実行した。TiDB のビルドは `20261201-0dbe462`（12本のログのヘッダーで機械確認）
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

- PostgreSQL 17: 3回の出力が一致: `results/pg17/r3_tz_jdbc_20261204-104510.txt`、`results/pg17/r3_tz_jdbc_20261204-104520.txt`、`results/pg17/r3_tz_jdbc_20261204-104525.txt`
- TiDB: 3回の出力が一致: `results/tidb/r3_tz_jdbc_20261204-104618.txt`、`results/tidb/r3_tz_jdbc_20261204-104654.txt`、`results/tidb/r3_tz_jdbc_20261204-104715.txt`
- PostgreSQL 17 の期待値（接続方式のブロックごとに機械で確認）:
  - (i) のブロックに、`SHOW TimeZone right after connecting: Asia/Tokyo` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s` を含む行がある、`insert b setString("2026-12-03 12:00:00"): error 42804` を含む行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s` を含む行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s` を含む行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s` を含む行がある、`1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)` を含む行がある、`2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00` を含む行がある（ログ3本で確認）
  - (ii) のブロックに、`SHOW TimeZone right after connecting: Asia/Tokyo` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s` を含む行がある、`insert b setString("2026-12-03 12:00:00"): error 42804` を含む行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s` を含む行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s` を含む行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s` を含む行がある、`M-07` を含む行が無い（ログ3本で確認）
  - (iii) のブロックに、`SHOW TimeZone right after connecting: Asia/Tokyo` という行がある、`SHOW TimeZone after SET TIME ZONE: Asia/Tokyo` という行がある、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s` を含む行がある、`insert b setString("2026-12-03 12:00:00"): error 42804` を含む行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s` を含む行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s` を含む行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s` を含む行がある、`1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)` を含む行がある、`2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00` を含む行がある（ログ3本で確認）
- TiDB の期待値（接続方式のブロックごとに機械で確認）:
  - (i) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s` を含む行がある、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s` を含む行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s` を含む行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s` を含む行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s` を含む行がある、`1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: -32400 s` を含む行がある、`2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00` を含む行がある、`error` を含む行が無い（ログ3本で確認）
  - (ii) のブロックに、`SHOW TimeZone right after connecting: Asia/Tokyo` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s` を含む行がある、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s` を含む行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s` を含む行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s` を含む行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s` を含む行がある、`M-07` を含む行が無い、`error` を含む行が無い（ログ3本で確認）
  - (iii) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE: Asia/Tokyo` という行がある、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s` を含む行がある、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s` を含む行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s` を含む行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s` を含む行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s` を含む行がある、`1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: -32400 s` を含む行がある、`2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00` を含む行がある、`error` を含む行が無い（ログ3本で確認）

TiDB の1回目（`results/tidb/r3_tz_jdbc_20261204-104618.txt`）:

```text
JVM: user.timezone=Asia/Tokyo, default zone Asia/Tokyo
== (i) connect as is
  SHOW TimeZone right after connecting: UTC
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: -32400 s
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: UTC
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: -32400 s
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00

# exit code: 0
```

PostgreSQL 17 の1回目（`results/pg17/r3_tz_jdbc_20261204-104510.txt`）:

```text
JVM: user.timezone=Asia/Tokyo, default zone Asia/Tokyo
== (i) connect as is
  SHOW TimeZone right after connecting: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: Asia/Tokyo
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00

# exit code: 0
```

## M-07: psql の Asia/Tokyo のセッション

SQL は [sql/r3_ts_psql.sql](sql/r3_ts_psql.sql)。表の定義は Java の `r3_ts` と同じ。現在時刻そのものは実行のたびに変わるので、東京の現在時刻（`now()` のエポック秒に 32400 秒を足したもの）との差を分で出した。`extract(epoch FROM timestamp)` は、タイムゾーンなしの値を UTC の時刻として数える。

- PostgreSQL 17: 3回の出力（「存在しないので飛ばす」の NOTICE 行を除く）が一致: `results/pg17/r3_ts_psql_20261204-104527.txt`、`results/pg17/r3_ts_psql_20261204-104529.txt`、`results/pg17/r3_ts_psql_20261204-104531.txt`
- TiDB: 3回の出力（「存在しないので飛ばす」の NOTICE 行を除く）が一致: `results/tidb/r3_ts_psql_20261204-104722.txt`、`results/tidb/r3_ts_psql_20261204-104728.txt`、`results/tidb/r3_ts_psql_20261204-104734.txt`
- PostgreSQL 17 の期待値（機械で確認）: `0 |          0 |                  0 |                0` という行がある（ログ3本で確認）
- TiDB の期待値（機械で確認）: `-540 |       -540 |                  0 |                0` という行がある（ログ3本で確認）

TiDB の1回目（`results/tidb/r3_ts_psql_20261204-104722.txt`）:

```text
-- 第3ラウンド（監査 M-07 の 3）。タイムゾーンなしの timestamp 列の DEFAULT CURRENT_TIMESTAMP を、psql の Asia/Tokyo のセッションで入れる
-- 表の定義は java/R3TzJdbc.java の r3_ts と同じ
-- 現在時刻そのものは実行のたびに変わるので出さない。東京の壁時計との差を分で出す
-- 東京の壁時計は、now() の絶対時刻（エポック秒）に 32400 秒を足して作る。extract(epoch FROM timestamp) は、タイムゾーンなしの値を UTC の時刻として数える
DROP TABLE IF EXISTS r3_ts;
NOTICE:  00000: table "r3_ts" does not exist, skipping
DROP TABLE
CREATE TABLE r3_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ldt TIMESTAMP
);
CREATE TABLE
SHOW TimeZone;
 timezone 
----------
 UTC
(1 row)

SET TIME ZONE 'Asia/Tokyo';
SET
SHOW TimeZone;
  timezone  
------------
 Asia/Tokyo
(1 row)

INSERT INTO r3_ts (id) VALUES (1);
INSERT 0 1
SELECT
  round((extract(epoch FROM created_at) - (extract(epoch FROM now()) + 32400)) / 60)::int AS created_at_min,
  round((extract(epoch FROM now()::timestamp) - (extract(epoch FROM now()) + 32400)) / 60)::int AS now_ts_min,
  round((extract(epoch FROM LOCALTIMESTAMP) - (extract(epoch FROM now()) + 32400)) / 60)::int AS localtimestamp_min,
  round((extract(epoch FROM (now() AT TIME ZONE 'Asia/Tokyo')) - (extract(epoch FROM now()) + 32400)) / 60)::int AS at_time_zone_min
FROM r3_ts WHERE id = 1;
 created_at_min | now_ts_min | localtimestamp_min | at_time_zone_min 
----------------+------------+--------------------+------------------
           -540 |       -540 |                  0 |                0
(1 row)

DROP TABLE r3_ts;
DROP TABLE

# psql exit code: 0
```

PostgreSQL 17 の結果の行は、4つとも `0` だった（上の期待値の確認を参照）。

## M-17: ジョブキュー（1つのトランザクションで2件を続けて処理する）

第2ラウンドの `r2-queue-stale` は、ワーカー B がジョブを取る前に `count(*)` を読む手順で、不自然だという指摘を受けた。ここでは、ワーカー B が1つのトランザクションでジョブを2件続けて処理する形にした。B がジョブ1を取って処理している間に、ワーカー A が次の空きのジョブ2を取り、終えてコミットする。その後で B がジョブ1を終え、同じトランザクションで次のジョブを取りにいく。定義は [harness/scenarios.py](harness/scenarios.py) の `r3_queue_batch`。表は `r2-queue-stale` と同じ `r2_jobs`（ジョブ1〜3が `new`）。

- PostgreSQL 17、REPEATABLE READ: 3回の各手順の SQL・出力・待ちの有無が一致: `results/pg17/r3-queue-batch_RR_run1_20261204-104534.txt`、`results/pg17/r3-queue-batch_RR_run2_20261204-104537.txt`、`results/pg17/r3-queue-batch_RR_run3_20261204-104540.txt`
- TiDB、REPEATABLE READ: 3回の各手順の SQL・出力・待ちの有無が一致: `results/tidb/r3-queue-batch_RR_run1_20261204-104755.txt`、`results/tidb/r3-queue-batch_RR_run2_20261204-104805.txt`、`results/tidb/r3-queue-batch_RR_run3_20261204-104815.txt`
- PostgreSQL 17、READ COMMITTED: 3回の各手順の SQL・出力・待ちの有無が一致: `results/pg17/r3-queue-batch_RC_run1_20261204-104543.txt`、`results/pg17/r3-queue-batch_RC_run2_20261204-104546.txt`、`results/pg17/r3-queue-batch_RC_run3_20261204-104549.txt`
- TiDB、READ COMMITTED: 3回の各手順の SQL・出力・待ちの有無が一致: `results/tidb/r3-queue-batch_RC_run1_20261204-104825.txt`、`results/tidb/r3-queue-batch_RC_run2_20261204-104835.txt`、`results/tidb/r3-queue-batch_RC_run3_20261204-104845.txt`
- READ COMMITTED の PostgreSQL 17 と TiDB: LOCATION 行を除いて一致（機械で照合）
- PostgreSQL 17、REPEATABLE READ の期待値（機械で確認）: 手順8の出力に `40001` を含む行がある（ログ3本で確認）。手順10の出力に `1 | new` という行がある、`2 | done` という行がある、`3 | new` という行がある（ログ3本で確認）
- TiDB、REPEATABLE READ の期待値（機械で確認）: 手順8の出力に `ERROR` を含む行が無い、`2` という行がちょうど1行（ログ3本で確認）。手順9の出力に `40001` を含む行がある（ログ3本で確認）。手順10の出力に `1 | new` という行がある、`2 | done` という行がある、`3 | new` という行がある（ログ3本で確認）

TiDB、REPEATABLE READ の1回目（`results/tidb/r3-queue-batch_RR_run1_20261204-104755.txt`）:

```text
## r3-queue-batch / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   2.139s, done   2.332s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.332s, done   2.530s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
step  3 A  [sent   2.530s, done   2.721s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  4 A  [sent   2.721s, done   2.923s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
step  5 A  [sent   2.923s, done   3.121s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 2;
        | UPDATE 1
step  6 A  [sent   3.121s, done   3.317s]
        | COMMIT;
        | COMMIT
step  7 B  [sent   3.317s, done   3.513s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 1;
        | UPDATE 1
step  8 B  [sent   3.513s, done   3.708s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
step  9 B  [sent   3.708s, done   3.903s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 10 A  [sent   3.903s, done   4.099s]
        | SELECT id, status FROM r2_jobs ORDER BY id;
        |  id | status 
        | ----+--------
        |   1 | new
        |   2 | done
        |   3 | new
        | (3 rows)
        |
```

PostgreSQL 17、REPEATABLE READ の1回目（`results/pg17/r3-queue-batch_RR_run1_20261204-104534.txt`）:

```text
## r3-queue-batch / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since all sessions started

step  1 B  [sent   0.639s, done   0.642s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.642s, done   0.645s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   1
        | (1 row)
        | 
step  3 A  [sent   0.645s, done   0.648s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  4 A  [sent   0.648s, done   0.651s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        |  id 
        | ----
        |   2
        | (1 row)
        | 
step  5 A  [sent   0.651s, done   0.654s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 2;
        | UPDATE 1
step  6 A  [sent   0.654s, done   0.657s]
        | COMMIT;
        | COMMIT
step  7 B  [sent   0.657s, done   0.660s]
        | UPDATE r2_jobs SET status = 'done' WHERE id = 1;
        | UPDATE 1
step  8 B  [sent   0.660s, done   0.662s]
        | SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  9 B  [sent   0.662s, done   0.664s]
        | ROLLBACK;
        | ROLLBACK
step 10 A  [sent   0.665s, done   0.668s]
        | SELECT id, status FROM r2_jobs ORDER BY id;
        |  id | status 
        | ----+--------
        |   1 | new
        |   2 | done
        |   3 | new
        | (3 rows)
        |
```

TiDB の B は手順8で、A がすでに終えたジョブ2を受け取る。この実験の B はジョブ2を処理せずに COMMIT したが、アプリが受け取ったジョブを処理する作りなら、メール送信のようにデータベースの外に残る処理は A と B で2回実行される。B の COMMIT は `40001` で失敗するので、B が手順7で付けたジョブ1の `done` も取り消され、ジョブ1は `new` のまま残る。PostgreSQL でも B のジョブ1の `done` は取り消されるが、ジョブ2を処理する前に手順8で止まる。READ COMMITTED では、どちらも手順8でジョブ3を返した。

## 第2ラウンドの主な主張の期待値（M-30）

3回同じ結果になることは再現性を示すが、それが意図した結果であることは示さない（3回とも意図しないエラーでも一致する）。記事と報告に使う主張について、期待する SQLSTATE、行、コマンドタグ、最終状態を機械で確かめた。括弧内は確かめたログの本数で、PostgreSQL 17 の実験の一部は1回しか実行していない。

### No. 2: オフセットの無い入力（`r2_probe_tz`、Asia/Tokyo のセッション）

- PostgreSQL 17: `naive         | 2026-12-03 12:00:00+09 | 1796266800` を含む行がある、`offset+09     | 2026-12-03 12:00:00+09 | 1796266800` を含む行がある、`prepared      | 2026-12-03 12:00:00+09 | 1796266800` を含む行がある、`ts_column     | 2026-12-03 12:00:00+09 | 1796266800` を含む行がある、`via_timestamp | 2026-12-03 12:00:00+09 | 1796266800` を含む行がある（ログ1本で確認）
- TiDB: `naive         | 2026-12-03 21:00:00+09 | 1796299200` を含む行がある、`offset+09     | 2026-12-03 12:00:00+09 | 1796266800` を含む行がある、`prepared      | 2026-12-03 21:00:00+09 | 1796299200` を含む行がある、`ts_column     | 2026-12-03 21:00:00+09 | 1796299200` を含む行がある、`via_timestamp | 2026-12-03 21:00:00+09 | 1796299200` を含む行がある（ログ3本で確認）

### No. 11: REPEATABLE READ の `FOR UPDATE` が古い値を返す（`mr-forupdate`）

- PostgreSQL 17: 手順4の出力に `40001` を含む行がある（ログ3本で確認）。手順10の出力に `1 | 1` という行がある（ログ3本で確認）
- TiDB: 手順4の出力に `ERROR` を含む行が無い、`1 | 0` という行がある（ログ3本で確認）。手順8の出力に `UPDATE 1` という行がある（ログ3本で確認）。手順9の出力に `40001` を含む行がある（ログ3本で確認）。手順10の出力に `1 | 1` という行がある（ログ3本で確認）

### No. 12: REPEATABLE READ の UPDATE が成功を返し、COMMIT で `40001`

- 第1ラウンド Case 7-1、PostgreSQL 17: 手順6の出力に `40001` を含む行がある（ログ1本で確認）。手順9の出力に `90` という行がある（ログ1本で確認）
- 第1ラウンド Case 7-1、TiDB: 手順6の出力に `UPDATE 1` という行がある、`ERROR` を含む行が無い（ログ3本で確認）。手順8の出力に `40001` を含む行がある（ログ3本で確認）。手順9の出力に `90` という行がある（ログ3本で確認）
- `RETURNING`、PostgreSQL 17: 手順6の出力に `40001` を含む行がある（ログ1本で確認）
- `RETURNING`、TiDB: 手順6の出力に `80` という行がある、`UPDATE 1` という行がある（ログ3本で確認）。手順10の出力に `40001` を含む行がある（ログ3本で確認）。手順11の出力に `90` という行がある（ログ3本で確認）
- `version` 列、PostgreSQL 17: 手順7の出力に `40001` を含む行がある（ログ1本で確認）
- `version` 列、TiDB: 手順7の出力に `UPDATE 1` という行がある（ログ3本で確認）。手順8の出力に `40001` を含む行がある（ログ3本で確認）。手順9の出力に `5 |       1` という行がある（ログ3本で確認）
- `ON CONFLICT DO UPDATE`、PostgreSQL 17: 手順4の出力に `40001` を含む行がある（ログ1本で確認）
- `ON CONFLICT DO UPDATE`、TiDB: 手順4の出力に `a+b` という行がある、`INSERT 0 1` という行がある（ログ3本で確認）。手順7の出力に `40001` を含む行がある（ログ3本で確認）。手順8の出力に `1 | a` という行がある（ログ3本で確認）

### シナリオ1: 在庫の確保（`r2-stock`、REPEATABLE READ）

- PostgreSQL 17: 手順4の出力に `40001` を含む行がある（ログ1本で確認）。手順9の出力に `0` という行がちょうど1行（ログ1本で確認）
- TiDB: 手順4の出力に `UPDATE 1` という行がある、`0` という行がちょうど1行（ログ3本で確認）。手順8の出力に `40001` を含む行がある（ログ3本で確認）。手順9の出力に `0` という行がちょうど1行（ログ3本で確認）

### シナリオ3: ジョブキュー（`r2-queue-stale`、REPEATABLE READ）

- PostgreSQL 17: 手順4の出力に `40001` を含む行がある（ログ1本で確認）。手順6の出力に `1 | done` という行がある、`2 | new` という行がある、`3 | new` という行がある（ログ1本で確認）
- TiDB: 手順4の出力に `ERROR` を含む行が無い、`1` という行がちょうど1行（ログ3本で確認）。手順5の出力に `40001` を含む行がある（ログ3本で確認）。手順6の出力に `1 | done` という行がある、`2 | new` という行がある、`3 | new` という行がある（ログ3本で確認）

1つのトランザクションで2件を処理する形（M-17）の期待値は、上の M-17 の節にある。
