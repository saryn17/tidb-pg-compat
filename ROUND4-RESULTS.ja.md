# 検証結果（第4ラウンド）: 第3ラウンドの監査で足した実測

[English](ROUND4-RESULTS.md) | **日本語**

第3ラウンドの成果物への監査（第3ラウンド統合監査指摘書、2026-12-04）を受けて足した実測の記録。指摘書の F-01（DEFAULT で入った時刻とアプリが入れた時刻を同じ列で比べる）、F-02（回避策の `LOCALTIMESTAMP` と `now() AT TIME ZONE 'Asia/Tokyo'` を列の DEFAULT に置いた形）、F-04（出力に監査の番号を出さない）、F-06（`tidb_version()`）、F-07（pgJDBC の `stringtype=unspecified`）に当たる。形式は [ROUND3-RESULTS.md](ROUND3-RESULTS.ja.md) と同じで、ログの抜粋は `results/` のファイルから機械的に埋め込んだ。3回一致と期待値の確認は、生成のときに機械で照合した。どれかが成り立たなければ生成が止まる。期待値の確認は、決めた行があるか、無いか、何行あるかを見る。JDBC のログでは、接続方式（(i)〜(iv)）のブロックごとに照合した。psql のログでは、どの条件の行かまでは見ていない。ログの本数（3本）と、ログの末尾の終了コード（0）も照合する。

監査の指摘ごとの対応は [AUDIT-LOG.md](AUDIT-LOG.ja.md) の「第3ラウンド監査への対応」にある。第4ラウンドの監査（2026-12-04）を受けて、JDBC の期待値をブロックごとの照合に変え、本数と終了コードの照合を足し、現在時刻との差の書き方を「約9時間前（分単位に丸めた差が -32400 秒）」に直した（「第4ラウンド監査への対応」）。

## 環境

- PostgreSQL 17.12（ローカルの Docker）と TiDB Cloud Starter（PostgreSQL 互換、us-east-1）で、どちらも3回ずつ実行した（`tidb_version()` は TiDB で1回）。TiDB のビルドは `20261201-0dbe462`（7本のログのヘッダーで機械確認）
- Java は `eclipse-temurin:21-jdk`（OpenJDK 21.0.13.1）と pgJDBC 42.7.15。JVM は `-Duser.timezone=Asia/Tokyo` で起動した
- 現在時刻を比べる項目は、実行のたびに値が変わらないよう、差を分に丸めて出した（Java は秒で表示し、60秒単位に丸めた）
- PostgreSQL 17.12 のコンテナのサーバーの既定の TimeZone は `Etc/UTC`、TiDB は `UTC`

## まとめ

表の定義は Java と psql で同じ。

```sql
CREATE TABLE r4_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  c_local    TIMESTAMP NOT NULL DEFAULT LOCALTIMESTAMP,
  c_at_tz    TIMESTAMP NOT NULL DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')
);
```

JDBC の接続は第3ラウンドと同じ3通り（(i) そのまま、(ii) URL に `options=-c%20TimeZone=Asia/Tokyo`、(iii) 接続後に `SET TIME ZONE 'Asia/Tokyo'`）と、(iv) URL に `stringtype=unspecified`。

| 実験 | PostgreSQL 17 | TiDB |
|---|---|---|
| JDBC。3つの DEFAULT で入った値と、JVM の `LocalDateTime.now()` の差 | (i)〜(iii) のどれも、3つとも差0 | `DEFAULT CURRENT_TIMESTAMP` は (i)〜(iii) のどれも約9時間前（分単位に丸めた差が -32400 秒）。`DEFAULT LOCALTIMESTAMP` は (i) が約9時間前（同じく -32400 秒）、(ii) と (iii) が差0。`DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` は (i)〜(iii) のどれも差0 |
| JDBC。同じ `created_at` 列で、DEFAULT で入った行から、`setObject(LocalDateTime.now())` で入れた行を引いた差 | (i)〜(iii) のどれも差0 | (i)〜(iii) のどれも、DEFAULT の行が約9時間前（分単位に丸めた差が -32400 秒） |
| JDBC。(iv) `stringtype=unspecified` で、timestamptz の列に `setString("2026-12-03 12:00:00")` | 1796266800（差0）。セッションは Asia/Tokyo | 1796299200（+32400 秒）。セッションは UTC |
| JDBC。timestamptz の列に5通りで入れる（第3ラウンドと同じ手順） | 第3ラウンドと同じ | 第3ラウンドと同じ |
| psql。何も設定しないセッションで DEFAULT を入れ、東京の現在時刻と比べる | `created_at` と `c_local` が -540 分、`c_at_tz` が 0 分 | 同じ |
| psql。`SET TIME ZONE 'Asia/Tokyo'` の後に DEFAULT を入れ、東京の現在時刻と比べる | 3つとも 0 分 | `created_at` が -540 分、`c_local` と `c_at_tz` が 0 分 |
| `SELECT tidb_version();` | 試していない | `42883`（関数が無い） |

分かったこと:

- No. 45 の「アプリが入れた時刻と DEFAULT で入った時刻が同じ列で9時間ずれる」を、同じ `created_at` 列で実測した。TiDB では、DEFAULT の行がアプリの行より約9時間前（分単位に丸めた差が -32400 秒）に入った。セッションを Asia/Tokyo にした (ii) と (iii) でも同じ。PostgreSQL は差0
- `DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` は、TiDB でもセッションが UTC でも Asia/Tokyo でも東京の時刻で入った（JDBC の3通りと psql の2通り）
- `DEFAULT LOCALTIMESTAMP` が東京の時刻で入ったのは、TiDB ではセッションが Asia/Tokyo のとき（(ii)、(iii)、psql の `SET TIME ZONE` の後）だけだった。pgJDBC でそのまま接続した (i) では、セッションが UTC なので UTC の時刻（約9時間前。分単位に丸めた差が -32400 秒）で入った。PostgreSQL では pgJDBC が JVM のタイムゾーンをセッションに渡すので、(i) でも東京の時刻で入る
- セッションが UTC の psql では、3つの DEFAULT の結果は TiDB と PostgreSQL で同じだった。違いが出たのは、PostgreSQL のセッションが UTC 以外になる使い方のとき。TiDB の `DEFAULT CURRENT_TIMESTAMP` はセッションが UTC でも Asia/Tokyo でも UTC の時刻で入り、`DEFAULT LOCALTIMESTAMP` は pgJDBC でそのまま接続したセッション（UTC になる。No. 7）で UTC の時刻で入った
- `stringtype=unspecified` では、PostgreSQL は `setString` を受け付けて東京の 12:00 で保存した。TiDB は UTC の 12:00（+32400 秒）で保存した。TiDB の (iv) のセッションは UTC だった。セッションを Asia/Tokyo にした (ii) と (iii) でも、`stringtype` を指定しない `setString` は +32400 秒だった
- PostgreSQL 互換の TiDB に `tidb_version()` は無い（`42883`）。`version()` はビルドを返す

## JDBC: timestamp の列の DEFAULT と、同じ列のアプリの時刻

プログラムは [java/R4TzDefaults.java](java/R4TzDefaults.java)。(i)〜(iii) のそれぞれで、timestamptz の列に5通りで入れたあと（第3ラウンドと同じ）、`r4_ts` の1行目を3つの DEFAULT で入れ、それぞれと `LocalDateTime.now()` の差を出す。2行目は `created_at` に `setObject(LocalDateTime.now())` を入れ、1行目の `created_at` との差を出す。(iv) では timestamptz の列に `setString` で入れる。出力には監査の番号を出さない。

- PostgreSQL 17: 3回の出力が一致: `results/pg17/r4_tz_jdbc_20261204-190231.txt`、`results/pg17/r4_tz_jdbc_20261204-190236.txt`、`results/pg17/r4_tz_jdbc_20261204-190241.txt`
- TiDB: 3回の出力が一致: `results/tidb/r4_tz_jdbc_20261204-190354.txt`、`results/tidb/r4_tz_jdbc_20261204-190422.txt`、`results/tidb/r4_tz_jdbc_20261204-190450.txt`
- PostgreSQL 17 の期待値（接続方式のブロックごとに機械で確認）:
  - (i) のブロックに、`SHOW TimeZone right after connecting: Asia/Tokyo` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s` を含む行がある、`insert b setString("2026-12-03 12:00:00"): error 42804` を含む行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s` を含む行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s` を含む行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s` を含む行がある、`created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)` という行がある、`c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)` という行がある、`c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)` という行がある、`same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)` という行がある（ログ3本で確認）
  - (ii) のブロックに、`SHOW TimeZone right after connecting: Asia/Tokyo` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s` を含む行がある、`insert b setString("2026-12-03 12:00:00"): error 42804` を含む行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s` を含む行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s` を含む行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s` を含む行がある、`created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)` という行がある、`c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)` という行がある、`c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)` という行がある、`same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)` という行がある（ログ3本で確認）
  - (iii) のブロックに、`SHOW TimeZone right after connecting: Asia/Tokyo` という行がある、`SHOW TimeZone after SET TIME ZONE: Asia/Tokyo` という行がある、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s` を含む行がある、`insert b setString("2026-12-03 12:00:00"): error 42804` を含む行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s` を含む行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s` を含む行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s` を含む行がある、`created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)` という行がある、`c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)` という行がある、`c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)` という行がある、`same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)` という行がある（ログ3本で確認）
  - (iv) のブロックに、`SHOW TimeZone right after connecting: Asia/Tokyo` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`b setString("2026-12-03 12:00:00"): epoch 1796266800, difference 0 s (as meant)` という行がある、`error` を含む行が無い（ログ3本で確認）
- TiDB の期待値（接続方式のブロックごとに機械で確認）:
  - (i) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s` を含む行がある、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s` を含む行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s` を含む行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s` を含む行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s` を含む行がある、`created_at DEFAULT CURRENT_TIMESTAMP: -32400 s` という行がある、`c_local DEFAULT LOCALTIMESTAMP: -32400 s` という行がある、`c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)` という行がある、`same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: -32400 s` という行がある、`error` を含む行が無い（ログ3本で確認）
  - (ii) のブロックに、`SHOW TimeZone right after connecting: Asia/Tokyo` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s` を含む行がある、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s` を含む行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s` を含む行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s` を含む行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s` を含む行がある、`created_at DEFAULT CURRENT_TIMESTAMP: -32400 s` という行がある、`c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)` という行がある、`c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)` という行がある、`same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: -32400 s` という行がある、`error` を含む行が無い（ログ3本で確認）
  - (iii) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE: Asia/Tokyo` という行がある、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s` を含む行がある、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s` を含む行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s` を含む行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s` を含む行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s` を含む行がある、`created_at DEFAULT CURRENT_TIMESTAMP: -32400 s` という行がある、`c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)` という行がある、`c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)` という行がある、`same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: -32400 s` という行がある、`error` を含む行が無い（ログ3本で確認）
  - (iv) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`error` を含む行が無い（ログ3本で確認）

timestamptz の列への5通りの入力は、第3ラウンド（[ROUND3-RESULTS.md](ROUND3-RESULTS.ja.md) の M-06）と同じ結果だった。TiDB は、上の期待値のとおり (i)〜(iii) のどのブロックでも a、b、e が +32400 秒、c、d が差0で、(iv) の b も +32400 秒。エポック秒は第3ラウンドで確かめた値と同じ。PostgreSQL 17 は、(i)〜(iii) で `setString` が `42804`、ほかの4通りが差0で、これも第3ラウンドと同じ。(iv) では `setString` が差0で入った。

TiDB の1回目（`results/tidb/r4_tz_jdbc_20261204-190354.txt`）:

```text
JVM: user.timezone=Asia/Tokyo, default zone Asia/Tokyo
== (i) connect as is
  SHOW TimeZone right after connecting: UTC
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: -32400 s
    c_local DEFAULT LOCALTIMESTAMP: -32400 s
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: -32400 s
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: -32400 s
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: -32400 s
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: UTC
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: -32400 s
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: -32400 s
== (iv) URL with stringtype=unspecified
  SHOW TimeZone right after connecting: UTC
  timestamptz column, the insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)

# exit code: 0
```

PostgreSQL 17 の1回目（`results/pg17/r4_tz_jdbc_20261204-190231.txt`）:

```text
JVM: user.timezone=Asia/Tokyo, default zone Asia/Tokyo
== (i) connect as is
  SHOW TimeZone right after connecting: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: Asia/Tokyo
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796266800, difference 0 s (as meant)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 0 s (the same wall clock)
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (iv) URL with stringtype=unspecified
  SHOW TimeZone right after connecting: Asia/Tokyo
  timestamptz column, the insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    b setString("2026-12-03 12:00:00"): epoch 1796266800, difference 0 s (as meant)

# exit code: 0
```

## psql: 何も設定しないセッションと Asia/Tokyo のセッション

SQL は [sql/r4_ts_psql.sql](sql/r4_ts_psql.sql)。表の定義は Java の `r4_ts` と同じ。1行目は接続したままのセッション、2行目は `SET TIME ZONE 'Asia/Tokyo'` の後に入れた。東京の現在時刻（`now()` のエポック秒に 32400 秒を足したもの）との差を分で出す。`extract(epoch FROM timestamp)` は、タイムゾーンなしの値を UTC の時刻として数える。

- PostgreSQL 17: 3回の出力（「存在しないので飛ばす」の NOTICE 行を除く）が一致: `results/pg17/r4_ts_psql_20261204-190245.txt`、`results/pg17/r4_ts_psql_20261204-190248.txt`、`results/pg17/r4_ts_psql_20261204-190253.txt`
- TiDB: 3回の出力（「存在しないので飛ばす」の NOTICE 行を除く）が一致: `results/tidb/r4_ts_psql_20261204-190459.txt`、`results/tidb/r4_ts_psql_20261204-190508.txt`、`results/tidb/r4_ts_psql_20261204-190517.txt`
- PostgreSQL 17 の期待値（機械で確認）: `Etc/UTC` という行がある、`1 |           -540 |        -540 |           0` という行がある、`2 |              0 |           0 |           0` という行がある、`ERROR` を含む行が無い（ログ3本で確認）
- TiDB の期待値（機械で確認）: `UTC` という行がある、`1 |           -540 |        -540 |           0` という行がある、`2 |           -540 |           0 |           0` という行がある、`ERROR` を含む行が無い（ログ3本で確認）

TiDB の1回目（`results/tidb/r4_ts_psql_20261204-190459.txt`）:

```text
-- 第4ラウンド。timestamp（タイムゾーンなし）の列の3つの DEFAULT を、psql の2つのセッション設定で入れる
-- 表の定義は java/R4TzDefaults.java の r4_ts と同じ
-- 1行目は何も設定しないセッション（TimeZone はサーバーの既定のまま）、2行目は SET TIME ZONE 'Asia/Tokyo' の後に入れる
-- 現在時刻そのものは実行のたびに変わるので出さない。東京の壁時計との差を分で出す
-- 東京の壁時計は、now() の絶対時刻（エポック秒）に 32400 秒を足して作る。extract(epoch FROM timestamp) は、タイムゾーンなしの値を UTC の時刻として数える
DROP TABLE IF EXISTS r4_ts;
NOTICE:  00000: table "r4_ts" does not exist, skipping
DROP TABLE
CREATE TABLE r4_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  c_local    TIMESTAMP NOT NULL DEFAULT LOCALTIMESTAMP,
  c_at_tz    TIMESTAMP NOT NULL DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')
);
CREATE TABLE
SHOW TimeZone;
 timezone 
----------
 UTC
(1 row)

INSERT INTO r4_ts (id) VALUES (1);
INSERT 0 1
SET TIME ZONE 'Asia/Tokyo';
SET
SHOW TimeZone;
  timezone  
------------
 Asia/Tokyo
(1 row)

INSERT INTO r4_ts (id) VALUES (2);
INSERT 0 1
SELECT
  id,
  round((extract(epoch FROM created_at) - (extract(epoch FROM now()) + 32400)) / 60)::int AS created_at_min,
  round((extract(epoch FROM c_local) - (extract(epoch FROM now()) + 32400)) / 60)::int AS c_local_min,
  round((extract(epoch FROM c_at_tz) - (extract(epoch FROM now()) + 32400)) / 60)::int AS c_at_tz_min
FROM r4_ts ORDER BY id;
 id | created_at_min | c_local_min | c_at_tz_min 
----+----------------+-------------+-------------
  1 |           -540 |        -540 |           0
  2 |           -540 |           0 |           0
(2 rows)

DROP TABLE r4_ts;
DROP TABLE

# psql exit code: 0
```

PostgreSQL 17 の1回目（`results/pg17/r4_ts_psql_20261204-190245.txt`）:

```text
-- 第4ラウンド。timestamp（タイムゾーンなし）の列の3つの DEFAULT を、psql の2つのセッション設定で入れる
-- 表の定義は java/R4TzDefaults.java の r4_ts と同じ
-- 1行目は何も設定しないセッション（TimeZone はサーバーの既定のまま）、2行目は SET TIME ZONE 'Asia/Tokyo' の後に入れる
-- 現在時刻そのものは実行のたびに変わるので出さない。東京の壁時計との差を分で出す
-- 東京の壁時計は、now() の絶対時刻（エポック秒）に 32400 秒を足して作る。extract(epoch FROM timestamp) は、タイムゾーンなしの値を UTC の時刻として数える
DROP TABLE IF EXISTS r4_ts;
NOTICE:  00000: table "r4_ts" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r4_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  c_local    TIMESTAMP NOT NULL DEFAULT LOCALTIMESTAMP,
  c_at_tz    TIMESTAMP NOT NULL DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')
);
CREATE TABLE
SHOW TimeZone;
 TimeZone 
----------
 Etc/UTC
(1 row)

INSERT INTO r4_ts (id) VALUES (1);
INSERT 0 1
SET TIME ZONE 'Asia/Tokyo';
SET
SHOW TimeZone;
  TimeZone  
------------
 Asia/Tokyo
(1 row)

INSERT INTO r4_ts (id) VALUES (2);
INSERT 0 1
SELECT
  id,
  round((extract(epoch FROM created_at) - (extract(epoch FROM now()) + 32400)) / 60)::int AS created_at_min,
  round((extract(epoch FROM c_local) - (extract(epoch FROM now()) + 32400)) / 60)::int AS c_local_min,
  round((extract(epoch FROM c_at_tz) - (extract(epoch FROM now()) + 32400)) / 60)::int AS c_at_tz_min
FROM r4_ts ORDER BY id;
 id | created_at_min | c_local_min | c_at_tz_min 
----+----------------+-------------+-------------
  1 |           -540 |        -540 |           0
  2 |              0 |           0 |           0
(2 rows)

DROP TABLE r4_ts;
DROP TABLE

# psql exit code: 0
```

## tidb_version()

SQL は [sql/r4_tidb_version.sql](sql/r4_tidb_version.sql)。TiDB で1回だけ実行した。

- TiDB の期待値（機械で確認）: `TiDB Cloud Starter with PostgreSQL compatibility. 20261201-0dbe462)` を含む行がちょうど1行、`ERROR:  42883: function tidb_version() does not exist` を含む行がある（ログ1本で確認）

```text
-- 第4ラウンド。報告の下書きに書くバージョンの確認。version() と、MySQL 互換版にある tidb_version() を呼ぶ
SELECT version();
                                       version                                        
--------------------------------------------------------------------------------------
 PostgreSQL 17.0 (TiDB Cloud Starter with PostgreSQL compatibility. 20261201-0dbe462)
(1 row)

SELECT tidb_version();
ERROR:  42883: function tidb_version() does not exist
HINT:  No function matches the given name and argument types. You might need to add explicit type casts.

# psql exit code: 0
```
