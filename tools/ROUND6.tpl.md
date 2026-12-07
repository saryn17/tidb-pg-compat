# 検証結果（第6ラウンド）: JVM を UTC にした実測

[English](ROUND6-RESULTS.md) | **日本語**

[FINDINGS.md](FINDINGS.ja.md) の No. 2、6、7、45、46 は、JVM か psql のセッションを Asia/Tokyo にして測ったもの。第6ラウンドでは、同じ確認を、JVM を UTC（`-Duser.timezone=UTC`）にして行い、psql ではセッションを UTC にして行った。JDBC のプログラムは第3・第4ラウンドのものを変えずに使った。形式は [ROUND4-RESULTS.md](ROUND4-RESULTS.ja.md) と同じで、ログの抜粋は `results/` のファイルから機械的に埋め込んだ。生成のときに、各回の出力が一致すること、期待値、ログの本数、ログの末尾の終了コードを機械で照合した。どれかが成り立たなければ生成が止まる。JDBC のログでは、期待値を接続方式のブロック（(i)〜(iv)）ごとに照合した。psql のログでは、決めた行があるか、無いか、何行あるかを見ていて、ログのどの部分にある行かは見ていない。

## 発見と構成

「差あり」は、その構成で TiDB の結果が PostgreSQL 17 と違ったことを指す。2列目には、それより前のラウンドのログをリンクした。No. 2 と No. 6 では、セッションを Asia/Tokyo にした psql のログも含む。「JVM もセッションも UTC」は、`SET TIME ZONE 'UTC'` にした psql と、下の JDBC の接続 (i) と (iv) で、どちらのデータベースでもセッションが UTC だった。「JVM は UTC、セッションは Asia/Tokyo」は JDBC の接続 (iii) で、接続のあとに `SET TIME ZONE 'Asia/Tokyo'` を送る。

| 発見 | JVM が Asia/Tokyo（第3・第4ラウンド） | JVM もセッションも UTC | JVM は UTC、セッションは Asia/Tokyo |
|---|---|---|---|
| No. 2（オフセットの無い入力が UTC として入る） | 差あり。[r2_probe_tz](results/tidb/r2_probe_tz_20261204-054619.txt)、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | 差なし。psql では、式と5行のエポック秒が両方で同じ。JDBC の (i) では、`setObject(LocalDateTime)`、`setTimestamp`、`setObject(OffsetDateTime)`、リテラルのエポック秒が両方で同じ | 差あり。`setObject(LocalDateTime)` とリテラルが、PostgreSQL では東京の 12:00（1796266800）、TiDB では UTC の 12:00（1796299200）で入った |
| No. 6（timestamptz を文字列にするとオフセットが付かない） | JDBC で JVM を Asia/Tokyo にした測定は無い。psql の Asia/Tokyo のセッション（第2ラウンド）では差あり。[r2_probe_tztext](results/tidb/r2_probe_tztext_20261204-060253.txt) | 差あり。psql で `::text`、`CAST(... AS varchar)`、`\|\|`、`concat()`、`format()` が、TiDB では `2026-12-03 12:00:00`、PostgreSQL では `2026-12-03 12:00:00+00` を返した | 差あり（第2ラウンドで測った）。`P1Jdbc` の 6 は、JVM を UTC にして `SET TIME ZONE 'Asia/Tokyo'` を送り、`t::text` が TiDB では `2026-12-03 12:00:00`、PostgreSQL では `2026-12-03 21:00:00+09` だった。[P1Jdbc](results/tidb/p1jdbc_20261204-053912.txt)。第6ラウンドでは測り直していない{{checkb:results/tidb/p1jdbc_2*.txt :: 6. :: the JVM runs in UTC :: =t::text: 2026-12-03 12:00:00}}{{checkb:results/pg17/p1jdbc_*.txt :: 6. :: the JVM runs in UTC :: =t::text: 2026-12-03 21:00:00+09}} |
| No. 7（pgJDBC のセッションが UTC で始まる） | 差あり。[TzJdbc](results/tidb/r2_tz_jdbc_20261204-054802.txt)、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | 差なし。(i) と (iv) で、接続直後の `SHOW TimeZone` が両方とも `UTC` | 差なし。`SET TIME ZONE` のあとの `SHOW TimeZone` が両方とも `Asia/Tokyo` |
| No. 45（timestamptz を timestamp にすると UTC の時刻になる） | 差あり。[r3_ts_psql](results/tidb/r3_ts_psql_20261204-104722.txt)、[r4_ts_psql](results/tidb/r4_ts_psql_20261204-190459.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | 差なし。psql では、`DEFAULT CURRENT_TIMESTAMP` と `now()::timestamp` の、UTC の現在時刻との差が両方とも0分。JDBC の (i) では、DEFAULT から `LocalDateTime.now()` を引いた差と、同じ列で DEFAULT の行から `setObject(LocalDateTime.now())` の行を引いた差が、両方とも0秒 | 差あり。DEFAULT から `LocalDateTime.now()` を引いた差は、PostgreSQL が32400秒、TiDB が0秒。DEFAULT の行から `setObject(LocalDateTime.now())` の行を引いた差も、PostgreSQL が32400秒、TiDB が0秒 |
| No. 46（timestamptz の列への `setString`） | 差あり。[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt)、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt) | (i) は差あり。PostgreSQL は `42804` で拒否し、TiDB は 1796299200 を保存した。`stringtype=unspecified` の (iv) は差なし。両方とも 1796299200 を保存した | 差あり。PostgreSQL は `42804` で拒否し、TiDB は 1796299200 を保存した |

URL に `options=-c%20TimeZone=Asia/Tokyo` を付けた接続 (ii) は、表に入れていない。JVM が UTC のとき、接続直後の `SHOW TimeZone` が PostgreSQL では `UTC`、TiDB では `Asia/Tokyo` になり、2つのデータベースで構成がそろわなかった（JVM が Asia/Tokyo だった第3ラウンドでは、両方とも `Asia/Tokyo`）。この違いが出る理由を、ソースから読んで [FINDINGS.md の No. 7](FINDINGS.ja.md#no-7) に書いた。(ii) では、`setString` 以外の timestamptz への書き込みのエポック秒は両方で同じだった。`setString` は PostgreSQL が `42804`、TiDB が 1796299200。`DEFAULT LOCALTIMESTAMP` から `LocalDateTime.now()` を引いた差は、PostgreSQL が0秒、TiDB が32400秒。ほかの2つの DEFAULT と、同じ列での比較は、両方で同じ値だった。

## 環境

- psql は PostgreSQL 17.12（ローカルの Docker）で1回、TiDB Cloud Starter（PostgreSQL 互換、us-east-1）で3回実行した（`r2_probe_tz.sql` と同じ回数）。JDBC は、どちらのプログラムも両方で3回ずつ実行した（第3・第4ラウンドと同じ回数）。TiDB のビルドは {{build:results/tidb/r6*.txt}}
- Java は `eclipse-temurin:21-jdk`（OpenJDK 21.0.13.1）と pgJDBC 42.7.15。JVM は `-Duser.timezone=UTC` で起動した。JDBC のログの先頭に JVM のタイムゾーンが出ている: {{expectl:results/*/r6_r*_tz_jdbc_utc_*.txt :: =JVM: user.timezone=UTC, default zone UTC}}
- プログラムは、保存されたエポック秒と、1796266800（東京の 12:00）との差を出し、差が0のときに「as meant」と書く。プログラムは JVM が Asia/Tokyo の前提で書いたもので、この基準は変えていない。このラウンドの結果は、2つのデータベースのエポック秒を比べて読む
- 現在時刻と比べる項目は、第4ラウンドと同じく、差を分に丸めて出した

## psql: UTC のセッション

SQL は [sql/r6_tz_utc.sql](sql/r6_tz_utc.sql)。1〜4 は `r2_probe_tz.sql`（No. 2）の 1〜4 と同じ文で、`SET TIME ZONE` の値を `'Asia/Tokyo'` から `'UTC'` に変えた。5 は `r2_probe_tztext.sql`（No. 6）の 1〜5 と同じ。6 は `r3_ts_psql.sql`（No. 45）と同じ表を使い、UTC の現在時刻（`now()` のエポック秒）との差を分で出す。

- TiDB: {{same:results/tidb/r6_tz_utc_*.txt :: 3}}
- PostgreSQL 17 の期待値（機械で確認）: {{expectl:results/pg17/r6_tz_utc_*.txt :: =UTC :: =2026-12-03 12:00:00+00 | 2026-12-03 03:00:00+00 | 2026-12-03 12:00:00+00 | 2026-12-03 00:00:00+00 :: =naive         | 2026-12-03 12:00:00+00 | 1796299200.000000 :: =offset+09     | 2026-12-03 03:00:00+00 | 1796266800.000000 :: =prepared      | 2026-12-03 12:00:00+00 | 1796299200.000000 :: =ts_column     | 2026-12-03 12:00:00+00 | 1796299200.000000 :: =via_timestamp | 2026-12-03 12:00:00+00 | 1796299200.000000 :: #2 =naive :: !=offset+09 :: #1 =2026-12-03 12:00:00+00 :: =2026-12-03 12:00:00+00 | 2026-12-03 12:00:00+00 :: =at 2026-12-03 12:00:00+00 | at 2026-12-03 12:00:00+00 | 2026-12-03 12:00:00+00 :: #1 =2026-12-03 12:00:00 :: #4 "2026-12-03T12:00:00+00:00" :: =t            | 2026-12-03 12:00:00+00 :: =0 |          0 |                  0 :: !ERROR}}
- TiDB の期待値（機械で確認）: {{expectl:results/tidb/r6_tz_utc_*.txt :: =UTC :: =2026-12-03 12:00:00+00 | 2026-12-03 03:00:00+00 | 2026-12-03 12:00:00+00 | 2026-12-03 00:00:00+00 :: =naive         | 2026-12-03 12:00:00+00 | 1796299200.000000 :: =offset+09     | 2026-12-03 03:00:00+00 | 1796266800.000000 :: =prepared      | 2026-12-03 12:00:00+00 | 1796299200.000000 :: =ts_column     | 2026-12-03 12:00:00+00 | 1796299200.000000 :: =via_timestamp | 2026-12-03 12:00:00+00 | 1796299200.000000 :: #2 =naive :: !=offset+09 :: #1 =2026-12-03 12:00:00+00 :: =2026-12-03 12:00:00 | 2026-12-03 12:00:00 :: =at 2026-12-03 12:00:00 | at 2026-12-03 12:00:00 | 2026-12-03 12:00:00 :: #1 =2026-12-03 12:00:00 :: #4 "2026-12-03T12:00:00+00:00" :: =t            | 2026-12-03 12:00:00+00 :: =0 |          0 |                  0 :: !ERROR}}

1 の式、3 のエポック秒、4 で見つかった行は、両方で同じだった。6 の3つの値（`DEFAULT CURRENT_TIMESTAMP`、`now()::timestamp`、`LOCALTIMESTAMP`）は、両方とも0分。5 では、列をそのまま返したもの、`to_char`、JSON の関数、往復は同じで、文字列への変換だけが違った。TiDB はオフセットの無い `2026-12-03 12:00:00` を返し、PostgreSQL は `2026-12-03 12:00:00+00` を返した。

TiDB の1回目（`results/tidb/r6_tz_utc_20261207-125510.txt`）:

```text
{{body:results/tidb/r6_tz_utc_20261207-125510.txt}}
```

PostgreSQL 17（`results/pg17/r6_tz_utc_20261207-125409.txt`）:

```text
{{body:results/pg17/r6_tz_utc_20261207-125409.txt}}
```

## JDBC: JVM を UTC にした R3TzJdbc

プログラムは [java/R3TzJdbc.java](java/R3TzJdbc.java)（第3ラウンド）。(i) そのまま接続、(ii) URL に `options=-c%20TimeZone=Asia/Tokyo` を付ける、(iii) 接続のあとに `SET TIME ZONE 'Asia/Tokyo'` を送る、の3つの接続で、「東京の 2026-12-03 12:00」を timestamptz の列に5通りで書き込む。(i) と (iii) では、timestamp の列の `DEFAULT CURRENT_TIMESTAMP` と `LocalDateTime.now()` も比べる。

- PostgreSQL 17: {{same:results/pg17/r6_r3_tz_jdbc_utc_*.txt :: 3}}
- TiDB: {{same:results/tidb/r6_r3_tz_jdbc_utc_*.txt :: 3}}
- PostgreSQL 17 の期待値（接続方式のブロックごとに機械で確認）:
  - {{expectb:results/pg17/r6_r3_tz_jdbc_utc_*.txt :: (i) :: =SHOW TimeZone right after connecting: UTC :: !SHOW TimeZone after SET TIME ZONE :: insert b setString("2026-12-03 12:00:00"): error 42804 :: =a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant) :: =e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min) :: =1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)}}
  - {{expectb:results/pg17/r6_r3_tz_jdbc_utc_*.txt :: (ii) :: =SHOW TimeZone right after connecting: UTC :: !SHOW TimeZone after SET TIME ZONE :: insert b setString("2026-12-03 12:00:00"): error 42804 :: =a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant) :: =e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)}}
  - {{expectb:results/pg17/r6_r3_tz_jdbc_utc_*.txt :: (iii) :: =SHOW TimeZone right after connecting: UTC :: =SHOW TimeZone after SET TIME ZONE: Asia/Tokyo :: insert b setString("2026-12-03 12:00:00"): error 42804 :: =a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant) :: =c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant) :: =e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant) :: =1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 32400 s}}
- TiDB の期待値（接続方式のブロックごとに機械で確認）:
  - {{expectb:results/tidb/r6_r3_tz_jdbc_utc_*.txt :: (i) :: =SHOW TimeZone right after connecting: UTC :: !SHOW TimeZone after SET TIME ZONE :: =a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant) :: =e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min) :: =1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock) :: !error}}
  - {{expectb:results/tidb/r6_r3_tz_jdbc_utc_*.txt :: (ii) :: =SHOW TimeZone right after connecting: Asia/Tokyo :: !SHOW TimeZone after SET TIME ZONE :: =a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant) :: =e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min) :: !error}}
  - {{expectb:results/tidb/r6_r3_tz_jdbc_utc_*.txt :: (iii) :: =SHOW TimeZone right after connecting: UTC :: =SHOW TimeZone after SET TIME ZONE: Asia/Tokyo :: =a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant) :: =e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min) :: =1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock) :: !error}}

TiDB の1回目（`results/tidb/r6_r3_tz_jdbc_utc_20261207-125626.txt`）:

```text
{{body:results/tidb/r6_r3_tz_jdbc_utc_20261207-125626.txt}}
```

PostgreSQL 17 の1回目（`results/pg17/r6_r3_tz_jdbc_utc_20261207-125419.txt`）:

```text
{{body:results/pg17/r6_r3_tz_jdbc_utc_20261207-125419.txt}}
```

## JDBC: JVM を UTC にした R4TzDefaults

プログラムは [java/R4TzDefaults.java](java/R4TzDefaults.java)（第4ラウンド）。(i)〜(iii) では、同じ5通りの書き込みのあと、`r4_ts` に3つの DEFAULT（`CURRENT_TIMESTAMP`、`LOCALTIMESTAMP`、`now() AT TIME ZONE 'Asia/Tokyo'`）で1行入れ、それぞれから `LocalDateTime.now()` を引いた差を出す。続けて、DEFAULT の行の `created_at` から、`setObject(LocalDateTime.now())` で入れた行の `created_at` を引いた差を出す。URL に `stringtype=unspecified` を付けた (iv) では、`setString` で書き込む。

- PostgreSQL 17: {{same:results/pg17/r6_r4_tz_jdbc_utc_*.txt :: 3}}
- TiDB: {{same:results/tidb/r6_r4_tz_jdbc_utc_*.txt :: 3}}
- PostgreSQL 17 の期待値（接続方式のブロックごとに機械で確認）:
  - {{expectb:results/pg17/r6_r4_tz_jdbc_utc_*.txt :: (i) :: =SHOW TimeZone right after connecting: UTC :: !SHOW TimeZone after SET TIME ZONE :: insert b setString("2026-12-03 12:00:00"): error 42804 :: =a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant) :: =e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min) :: =created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock) :: =c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock) :: =c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s :: =same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)}}
  - {{expectb:results/pg17/r6_r4_tz_jdbc_utc_*.txt :: (ii) :: =SHOW TimeZone right after connecting: UTC :: !SHOW TimeZone after SET TIME ZONE :: insert b setString("2026-12-03 12:00:00"): error 42804 :: =a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant) :: =e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min) :: =created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock) :: =c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock) :: =c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s :: =same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)}}
  - {{expectb:results/pg17/r6_r4_tz_jdbc_utc_*.txt :: (iii) :: =SHOW TimeZone right after connecting: UTC :: =SHOW TimeZone after SET TIME ZONE: Asia/Tokyo :: insert b setString("2026-12-03 12:00:00"): error 42804 :: =a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant) :: =c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant) :: =e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant) :: =created_at DEFAULT CURRENT_TIMESTAMP: 32400 s :: =c_local DEFAULT LOCALTIMESTAMP: 32400 s :: =c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s :: =same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 32400 s}}
  - {{expectb:results/pg17/r6_r4_tz_jdbc_utc_*.txt :: (iv) :: =SHOW TimeZone right after connecting: UTC :: !SHOW TimeZone after SET TIME ZONE :: =b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min) :: !error}}
- TiDB の期待値（接続方式のブロックごとに機械で確認）:
  - {{expectb:results/tidb/r6_r4_tz_jdbc_utc_*.txt :: (i) :: =SHOW TimeZone right after connecting: UTC :: !SHOW TimeZone after SET TIME ZONE :: =a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant) :: =e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min) :: =created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock) :: =c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock) :: =c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s :: =same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock) :: !error}}
  - {{expectb:results/tidb/r6_r4_tz_jdbc_utc_*.txt :: (ii) :: =SHOW TimeZone right after connecting: Asia/Tokyo :: !SHOW TimeZone after SET TIME ZONE :: =a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant) :: =e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min) :: =created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock) :: =c_local DEFAULT LOCALTIMESTAMP: 32400 s :: =c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s :: =same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock) :: !error}}
  - {{expectb:results/tidb/r6_r4_tz_jdbc_utc_*.txt :: (iii) :: =SHOW TimeZone right after connecting: UTC :: =SHOW TimeZone after SET TIME ZONE: Asia/Tokyo :: =a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min) :: =d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant) :: =e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min) :: =created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock) :: =c_local DEFAULT LOCALTIMESTAMP: 32400 s :: =c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s :: =same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock) :: !error}}
  - {{expectb:results/tidb/r6_r4_tz_jdbc_utc_*.txt :: (iv) :: =SHOW TimeZone right after connecting: UTC :: !SHOW TimeZone after SET TIME ZONE :: =b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min) :: !error}}

TiDB の1回目（`results/tidb/r6_r4_tz_jdbc_utc_20261207-125753.txt`）:

```text
{{body:results/tidb/r6_r4_tz_jdbc_utc_20261207-125753.txt}}
```

PostgreSQL 17 の1回目（`results/pg17/r6_r4_tz_jdbc_utc_20261207-125432.txt`）:

```text
{{body:results/pg17/r6_r4_tz_jdbc_utc_20261207-125432.txt}}
```
