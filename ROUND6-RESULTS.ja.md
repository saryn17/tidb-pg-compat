# 検証結果（第6ラウンド）: JVM を UTC にした実測

[English](ROUND6-RESULTS.md) | **日本語**

[FINDINGS.md](FINDINGS.ja.md) の No. 2、6、7、45、46 は、JVM か psql のセッションを Asia/Tokyo にして測ったもの。第6ラウンドでは、同じ確認を、JVM を UTC（`-Duser.timezone=UTC`）にして行い、psql ではセッションを UTC にして行った。JDBC のプログラムは第3・第4ラウンドのものを変えずに使った。形式は [ROUND4-RESULTS.md](ROUND4-RESULTS.ja.md) と同じで、ログの抜粋は `results/` のファイルから機械的に埋め込んだ。生成のときに、各回の出力が一致すること、期待値、ログの本数、ログの末尾の終了コードを機械で照合した。どれかが成り立たなければ生成が止まる。JDBC のログでは、期待値を接続方式のブロック（(i)〜(iv)）ごとに照合した。psql のログでは、決めた行があるか、無いか、何行あるかを見ていて、ログのどの部分にある行かは見ていない。

## 発見と構成

「差あり」は、その構成で TiDB の結果が PostgreSQL 17 と違ったことを指す。2列目には、それより前のラウンドのログをリンクした。No. 2 と No. 6 では、セッションを Asia/Tokyo にした psql のログも含む。「JVM もセッションも UTC」は、`SET TIME ZONE 'UTC'` にした psql と、下の JDBC の接続 (i) と (iv) で、どちらのデータベースでもセッションが UTC だった。「JVM は UTC、セッションは Asia/Tokyo」は JDBC の接続 (iii) で、接続のあとに `SET TIME ZONE 'Asia/Tokyo'` を送る。

| 発見 | JVM が Asia/Tokyo（第3・第4ラウンド） | JVM もセッションも UTC | JVM は UTC、セッションは Asia/Tokyo |
|---|---|---|---|
| No. 2（オフセットの無い入力が UTC として入る） | 差あり。[r2_probe_tz](results/tidb/r2_probe_tz_20261204-054619.txt)、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | 差なし。psql では、式と5行のエポック秒が両方で同じ。JDBC の (i) では、`setObject(LocalDateTime)`、`setTimestamp`、`setObject(OffsetDateTime)`、リテラルのエポック秒が両方で同じ | 差あり。`setObject(LocalDateTime)` とリテラルが、PostgreSQL では東京の 12:00（1796266800）、TiDB では UTC の 12:00（1796299200）で入った |
| No. 6（timestamptz を文字列にするとオフセットが付かない） | JDBC で JVM を Asia/Tokyo にした測定は無い。psql の Asia/Tokyo のセッション（第2ラウンド）では差あり。[r2_probe_tztext](results/tidb/r2_probe_tztext_20261204-060253.txt) | 差あり。psql で `::text`、`CAST(... AS varchar)`、`\|\|`、`concat()`、`format()` が、TiDB では `2026-12-03 12:00:00`、PostgreSQL では `2026-12-03 12:00:00+00` を返した | 差あり（第2ラウンドで測った）。`P1Jdbc` の 6 は、JVM を UTC にして `SET TIME ZONE 'Asia/Tokyo'` を送り、`t::text` が TiDB では `2026-12-03 12:00:00`、PostgreSQL では `2026-12-03 21:00:00+09` だった。[P1Jdbc](results/tidb/p1jdbc_20261204-053912.txt)。第6ラウンドでは測り直していない |
| No. 7（pgJDBC のセッションが UTC で始まる） | 差あり。[TzJdbc](results/tidb/r2_tz_jdbc_20261204-054802.txt)、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | 差なし。(i) と (iv) で、接続直後の `SHOW TimeZone` が両方とも `UTC` | 差なし。`SET TIME ZONE` のあとの `SHOW TimeZone` が両方とも `Asia/Tokyo` |
| No. 45（timestamptz を timestamp にすると UTC の時刻になる） | 差あり。[r3_ts_psql](results/tidb/r3_ts_psql_20261204-104722.txt)、[r4_ts_psql](results/tidb/r4_ts_psql_20261204-190459.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | 差なし。psql では、`DEFAULT CURRENT_TIMESTAMP` と `now()::timestamp` の、UTC の現在時刻との差が両方とも0分。JDBC の (i) では、DEFAULT から `LocalDateTime.now()` を引いた差と、同じ列で DEFAULT の行から `setObject(LocalDateTime.now())` の行を引いた差が、両方とも0秒 | 差あり。DEFAULT から `LocalDateTime.now()` を引いた差は、PostgreSQL が32400秒、TiDB が0秒。DEFAULT の行から `setObject(LocalDateTime.now())` の行を引いた差も、PostgreSQL が32400秒、TiDB が0秒 |
| No. 46（timestamptz の列への `setString`） | 差あり。[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt)、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt) | (i) は差あり。PostgreSQL は `42804` で拒否し、TiDB は 1796299200 を保存した。`stringtype=unspecified` の (iv) は差なし。両方とも 1796299200 を保存した | 差あり。PostgreSQL は `42804` で拒否し、TiDB は 1796299200 を保存した |

URL に `options=-c%20TimeZone=Asia/Tokyo` を付けた接続 (ii) は、表に入れていない。JVM が UTC のとき、接続直後の `SHOW TimeZone` が PostgreSQL では `UTC`、TiDB では `Asia/Tokyo` になり、2つのデータベースで構成がそろわなかった（JVM が Asia/Tokyo だった第3ラウンドでは、両方とも `Asia/Tokyo`）。この違いが出る理由を、ソースから読んで [FINDINGS.md の No. 7](FINDINGS.ja.md#no-7) に書いた。(ii) では、`setString` 以外の timestamptz への書き込みのエポック秒は両方で同じだった。`setString` は PostgreSQL が `42804`、TiDB が 1796299200。`DEFAULT LOCALTIMESTAMP` から `LocalDateTime.now()` を引いた差は、PostgreSQL が0秒、TiDB が32400秒。ほかの2つの DEFAULT と、同じ列での比較は、両方で同じ値だった。

## 環境

- psql は PostgreSQL 17.12（ローカルの Docker）で1回、TiDB Cloud Starter（PostgreSQL 互換、us-east-1）で3回実行した（`r2_probe_tz.sql` と同じ回数）。JDBC は、どちらのプログラムも両方で3回ずつ実行した（第3・第4ラウンドと同じ回数）。TiDB のビルドは `20261201-0dbe462`（9本のログのヘッダーで機械確認）
- Java は `eclipse-temurin:21-jdk`（OpenJDK 21.0.13.1）と pgJDBC 42.7.15。JVM は `-Duser.timezone=UTC` で起動した。JDBC のログの先頭に JVM のタイムゾーンが出ている: `JVM: user.timezone=UTC, default zone UTC` という行がある（ログ12本で確認）
- プログラムは、保存されたエポック秒と、1796266800（東京の 12:00）との差を出し、差が0のときに「as meant」と書く。プログラムは JVM が Asia/Tokyo の前提で書いたもので、この基準は変えていない。このラウンドの結果は、2つのデータベースのエポック秒を比べて読む
- 現在時刻と比べる項目は、第4ラウンドと同じく、差を分に丸めて出した

## psql: UTC のセッション

SQL は [sql/r6_tz_utc.sql](sql/r6_tz_utc.sql)。1〜4 は `r2_probe_tz.sql`（No. 2）の 1〜4 と同じ文で、`SET TIME ZONE` の値を `'Asia/Tokyo'` から `'UTC'` に変えた。5 は `r2_probe_tztext.sql`（No. 6）の 1〜5 と同じ。6 は `r3_ts_psql.sql`（No. 45）と同じ表を使い、UTC の現在時刻（`now()` のエポック秒）との差を分で出す。

- TiDB: 3回の出力（「存在しないので飛ばす」の NOTICE 行を除く）が一致: `results/tidb/r6_tz_utc_20261207-125510.txt`、`results/tidb/r6_tz_utc_20261207-125527.txt`、`results/tidb/r6_tz_utc_20261207-125543.txt`
- PostgreSQL 17 の期待値（機械で確認）: `UTC` という行がある、`2026-12-03 12:00:00+00 | 2026-12-03 03:00:00+00 | 2026-12-03 12:00:00+00 | 2026-12-03 00:00:00+00` という行がある、`naive         | 2026-12-03 12:00:00+00 | 1796299200.000000` という行がある、`offset+09     | 2026-12-03 03:00:00+00 | 1796266800.000000` という行がある、`prepared      | 2026-12-03 12:00:00+00 | 1796299200.000000` という行がある、`ts_column     | 2026-12-03 12:00:00+00 | 1796299200.000000` という行がある、`via_timestamp | 2026-12-03 12:00:00+00 | 1796299200.000000` という行がある、`naive` という行がちょうど2行、`offset+09` という行が無い、`2026-12-03 12:00:00+00` という行がちょうど1行、`2026-12-03 12:00:00+00 | 2026-12-03 12:00:00+00` という行がある、`at 2026-12-03 12:00:00+00 | at 2026-12-03 12:00:00+00 | 2026-12-03 12:00:00+00` という行がある、`2026-12-03 12:00:00` という行がちょうど1行、`"2026-12-03T12:00:00+00:00"` を含む行がちょうど4行、`t            | 2026-12-03 12:00:00+00` という行がある、`0 |          0 |                  0` という行がある、`ERROR` を含む行が無い（ログ1本で確認）
- TiDB の期待値（機械で確認）: `UTC` という行がある、`2026-12-03 12:00:00+00 | 2026-12-03 03:00:00+00 | 2026-12-03 12:00:00+00 | 2026-12-03 00:00:00+00` という行がある、`naive         | 2026-12-03 12:00:00+00 | 1796299200.000000` という行がある、`offset+09     | 2026-12-03 03:00:00+00 | 1796266800.000000` という行がある、`prepared      | 2026-12-03 12:00:00+00 | 1796299200.000000` という行がある、`ts_column     | 2026-12-03 12:00:00+00 | 1796299200.000000` という行がある、`via_timestamp | 2026-12-03 12:00:00+00 | 1796299200.000000` という行がある、`naive` という行がちょうど2行、`offset+09` という行が無い、`2026-12-03 12:00:00+00` という行がちょうど1行、`2026-12-03 12:00:00 | 2026-12-03 12:00:00` という行がある、`at 2026-12-03 12:00:00 | at 2026-12-03 12:00:00 | 2026-12-03 12:00:00` という行がある、`2026-12-03 12:00:00` という行がちょうど1行、`"2026-12-03T12:00:00+00:00"` を含む行がちょうど4行、`t            | 2026-12-03 12:00:00+00` という行がある、`0 |          0 |                  0` という行がある、`ERROR` を含む行が無い（ログ3本で確認）

1 の式、3 のエポック秒、4 で見つかった行は、両方で同じだった。6 の3つの値（`DEFAULT CURRENT_TIMESTAMP`、`now()::timestamp`、`LOCALTIMESTAMP`）は、両方とも0分。5 では、列をそのまま返したもの、`to_char`、JSON の関数、往復は同じで、文字列への変換だけが違った。TiDB はオフセットの無い `2026-12-03 12:00:00` を返し、PostgreSQL は `2026-12-03 12:00:00+00` を返した。

TiDB の1回目（`results/tidb/r6_tz_utc_20261207-125510.txt`）:

```text
-- 第6ラウンド。セッションの TimeZone を UTC にして、r2_probe_tz.sql（No. 2）、r2_probe_tztext.sql（No. 6）、r3_ts_psql.sql（No. 45）と同じ確認をする
-- 1〜4 は r2_probe_tz.sql の 1〜4 と同じ文（SET TIME ZONE の値だけが違う）。5 は r2_probe_tztext.sql の 1〜5 と同じ文。6 は r3_ts_psql.sql と同じ表の定義
-- エポック秒: UTC の 12:00 は 1796299200、東京の 12:00 は 1796266800
DROP TABLE IF EXISTS r6_tz;
NOTICE:  00000: table "r6_tz" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r6_tzt;
NOTICE:  00000: table "r6_tzt" does not exist, skipping
DROP TABLE
DROP TABLE IF EXISTS r6_ts;
NOTICE:  00000: table "r6_ts" does not exist, skipping
DROP TABLE
CREATE TABLE r6_tz (k TEXT PRIMARY KEY, t TIMESTAMPTZ, ts TIMESTAMP);
CREATE TABLE
SET TIME ZONE 'UTC';
SET
SHOW TimeZone;
 timezone 
----------
 UTC
(1 row)

-- 1. 式
SELECT '2026-12-03 12:00:00'::timestamptz AS naive_literal,
       '2026-12-03 12:00:00+09'::timestamptz AS with_offset,
       '2026-12-03 12:00:00'::timestamp::timestamptz AS via_timestamp,
       '2026-12-03'::date::timestamptz AS via_date;
     naive_literal      |      with_offset       |     via_timestamp      |        via_date        
------------------------+------------------------+------------------------+------------------------
 2026-12-03 12:00:00+00 | 2026-12-03 03:00:00+00 | 2026-12-03 12:00:00+00 | 2026-12-03 00:00:00+00
(1 row)

-- 2. 列へ入れる
INSERT INTO r6_tz (k, t) VALUES ('naive', '2026-12-03 12:00:00');
INSERT 0 1
INSERT INTO r6_tz (k, t) VALUES ('offset+09', '2026-12-03 12:00:00+09');
INSERT 0 1
INSERT INTO r6_tz (k, t) VALUES ('via_timestamp', '2026-12-03 12:00:00'::timestamp);
INSERT 0 1
INSERT INTO r6_tz (k, t, ts) VALUES ('ts_column', NULL, '2026-12-03 12:00:00');
INSERT 0 1
UPDATE r6_tz SET t = ts WHERE k = 'ts_column';
UPDATE 1
PREPARE r6_tz_ins(text, timestamptz) AS INSERT INTO r6_tz (k, t) VALUES ($1, $2);
PREPARE
EXECUTE r6_tz_ins('prepared', '2026-12-03 12:00:00');
INSERT 0 1
DEALLOCATE r6_tz_ins;
DEALLOCATE
-- 3. 入った時刻（UTC のエポック秒）
SELECT k, t, extract(epoch FROM t) AS epoch_utc FROM r6_tz ORDER BY k;
       k       |           t            |     epoch_utc     
---------------+------------------------+-------------------
 naive         | 2026-12-03 12:00:00+00 | 1796299200.000000
 offset+09     | 2026-12-03 03:00:00+00 | 1796266800.000000
 prepared      | 2026-12-03 12:00:00+00 | 1796299200.000000
 ts_column     | 2026-12-03 12:00:00+00 | 1796299200.000000
 via_timestamp | 2026-12-03 12:00:00+00 | 1796299200.000000
(5 rows)

-- 4. 条件で探す（UTC の 12:00 として入れた行が見つかるか）
SELECT k FROM r6_tz WHERE t = '2026-12-03 12:00:00' ORDER BY k;
       k       
---------------
 naive
 prepared
 ts_column
 via_timestamp
(4 rows)

SELECT k FROM r6_tz WHERE t = '2026-12-03 12:00:00+00' ORDER BY k;
       k       
---------------
 naive
 prepared
 ts_column
 via_timestamp
(4 rows)

-- 5. timestamptz を文字列にする。値は 2026-12-03 12:00 UTC
CREATE TABLE r6_tzt (id INT PRIMARY KEY, t TIMESTAMPTZ);
CREATE TABLE
INSERT INTO r6_tzt VALUES (1, '2026-12-03 12:00:00+00');
INSERT 0 1
SELECT t FROM r6_tzt;
           t            
------------------------
 2026-12-03 12:00:00+00
(1 row)

SELECT t::text AS cast_text, CAST(t AS varchar) AS cast_varchar FROM r6_tzt;
      cast_text      |    cast_varchar     
---------------------+---------------------
 2026-12-03 12:00:00 | 2026-12-03 12:00:00
(1 row)

SELECT 'at ' || t AS concat_op, concat('at ', t) AS concat_fn, format('%s', t) AS format_fn FROM r6_tzt;
       concat_op        |       concat_fn        |      format_fn      
------------------------+------------------------+---------------------
 at 2026-12-03 12:00:00 | at 2026-12-03 12:00:00 | 2026-12-03 12:00:00
(1 row)

SELECT to_char(t, 'YYYY-MM-DD HH24:MI:SS') AS to_char_t FROM r6_tzt;
      to_char_t      
---------------------
 2026-12-03 12:00:00
(1 row)

SELECT to_json(t) AS to_json_t, json_build_object('t', t) AS json_obj FROM r6_tzt;
          to_json_t          |              json_obj               
-----------------------------+-------------------------------------
 "2026-12-03T12:00:00+00:00" | {"t" : "2026-12-03T12:00:00+00:00"}
(1 row)

SELECT row_to_json(r) AS row_json FROM r6_tzt AS r;
                 row_json                 
------------------------------------------
 {"id":1,"t":"2026-12-03T12:00:00+00:00"}
(1 row)

SELECT json_agg(t) AS json_agg_t FROM r6_tzt;
          json_agg_t           
-------------------------------
 ["2026-12-03T12:00:00+00:00"]
(1 row)

SELECT jsonb_build_object('t', t) AS jsonb_obj FROM r6_tzt;
             jsonb_obj              
------------------------------------
 {"t": "2026-12-03T12:00:00+00:00"}
(1 row)

SELECT t::text::timestamptz = t AS roundtrip_eq, t::text::timestamptz AS roundtrip FROM r6_tzt;
 roundtrip_eq |       roundtrip        
--------------+------------------------
 t            | 2026-12-03 12:00:00+00
(1 row)

-- 6. タイムゾーンなしの timestamp 列の DEFAULT CURRENT_TIMESTAMP と、now()::timestamp
-- 現在時刻そのものは実行のたびに変わるので出さない。UTC の壁時計（now() のエポック秒）との差を分で出す
-- extract(epoch FROM timestamp) は、タイムゾーンなしの値を UTC の時刻として数える
CREATE TABLE r6_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ldt TIMESTAMP
);
CREATE TABLE
INSERT INTO r6_ts (id) VALUES (1);
INSERT 0 1
SELECT
  round((extract(epoch FROM created_at) - extract(epoch FROM now())) / 60)::int AS created_at_min,
  round((extract(epoch FROM now()::timestamp) - extract(epoch FROM now())) / 60)::int AS now_ts_min,
  round((extract(epoch FROM LOCALTIMESTAMP) - extract(epoch FROM now())) / 60)::int AS localtimestamp_min
FROM r6_ts WHERE id = 1;
 created_at_min | now_ts_min | localtimestamp_min 
----------------+------------+--------------------
              0 |          0 |                  0
(1 row)

DROP TABLE r6_ts;
DROP TABLE
DROP TABLE r6_tzt;
DROP TABLE
DROP TABLE r6_tz;
DROP TABLE

# psql exit code: 0
```

PostgreSQL 17（`results/pg17/r6_tz_utc_20261207-125409.txt`）:

```text
-- 第6ラウンド。セッションの TimeZone を UTC にして、r2_probe_tz.sql（No. 2）、r2_probe_tztext.sql（No. 6）、r3_ts_psql.sql（No. 45）と同じ確認をする
-- 1〜4 は r2_probe_tz.sql の 1〜4 と同じ文（SET TIME ZONE の値だけが違う）。5 は r2_probe_tztext.sql の 1〜5 と同じ文。6 は r3_ts_psql.sql と同じ表の定義
-- エポック秒: UTC の 12:00 は 1796299200、東京の 12:00 は 1796266800
DROP TABLE IF EXISTS r6_tz;
NOTICE:  00000: table "r6_tz" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r6_tzt;
NOTICE:  00000: table "r6_tzt" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TABLE IF EXISTS r6_ts;
NOTICE:  00000: table "r6_ts" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE r6_tz (k TEXT PRIMARY KEY, t TIMESTAMPTZ, ts TIMESTAMP);
CREATE TABLE
SET TIME ZONE 'UTC';
SET
SHOW TimeZone;
 TimeZone 
----------
 UTC
(1 row)

-- 1. 式
SELECT '2026-12-03 12:00:00'::timestamptz AS naive_literal,
       '2026-12-03 12:00:00+09'::timestamptz AS with_offset,
       '2026-12-03 12:00:00'::timestamp::timestamptz AS via_timestamp,
       '2026-12-03'::date::timestamptz AS via_date;
     naive_literal      |      with_offset       |     via_timestamp      |        via_date        
------------------------+------------------------+------------------------+------------------------
 2026-12-03 12:00:00+00 | 2026-12-03 03:00:00+00 | 2026-12-03 12:00:00+00 | 2026-12-03 00:00:00+00
(1 row)

-- 2. 列へ入れる
INSERT INTO r6_tz (k, t) VALUES ('naive', '2026-12-03 12:00:00');
INSERT 0 1
INSERT INTO r6_tz (k, t) VALUES ('offset+09', '2026-12-03 12:00:00+09');
INSERT 0 1
INSERT INTO r6_tz (k, t) VALUES ('via_timestamp', '2026-12-03 12:00:00'::timestamp);
INSERT 0 1
INSERT INTO r6_tz (k, t, ts) VALUES ('ts_column', NULL, '2026-12-03 12:00:00');
INSERT 0 1
UPDATE r6_tz SET t = ts WHERE k = 'ts_column';
UPDATE 1
PREPARE r6_tz_ins(text, timestamptz) AS INSERT INTO r6_tz (k, t) VALUES ($1, $2);
PREPARE
EXECUTE r6_tz_ins('prepared', '2026-12-03 12:00:00');
INSERT 0 1
DEALLOCATE r6_tz_ins;
DEALLOCATE
-- 3. 入った時刻（UTC のエポック秒）
SELECT k, t, extract(epoch FROM t) AS epoch_utc FROM r6_tz ORDER BY k;
       k       |           t            |     epoch_utc     
---------------+------------------------+-------------------
 naive         | 2026-12-03 12:00:00+00 | 1796299200.000000
 offset+09     | 2026-12-03 03:00:00+00 | 1796266800.000000
 prepared      | 2026-12-03 12:00:00+00 | 1796299200.000000
 ts_column     | 2026-12-03 12:00:00+00 | 1796299200.000000
 via_timestamp | 2026-12-03 12:00:00+00 | 1796299200.000000
(5 rows)

-- 4. 条件で探す（UTC の 12:00 として入れた行が見つかるか）
SELECT k FROM r6_tz WHERE t = '2026-12-03 12:00:00' ORDER BY k;
       k       
---------------
 naive
 prepared
 ts_column
 via_timestamp
(4 rows)

SELECT k FROM r6_tz WHERE t = '2026-12-03 12:00:00+00' ORDER BY k;
       k       
---------------
 naive
 prepared
 ts_column
 via_timestamp
(4 rows)

-- 5. timestamptz を文字列にする。値は 2026-12-03 12:00 UTC
CREATE TABLE r6_tzt (id INT PRIMARY KEY, t TIMESTAMPTZ);
CREATE TABLE
INSERT INTO r6_tzt VALUES (1, '2026-12-03 12:00:00+00');
INSERT 0 1
SELECT t FROM r6_tzt;
           t            
------------------------
 2026-12-03 12:00:00+00
(1 row)

SELECT t::text AS cast_text, CAST(t AS varchar) AS cast_varchar FROM r6_tzt;
       cast_text        |      cast_varchar      
------------------------+------------------------
 2026-12-03 12:00:00+00 | 2026-12-03 12:00:00+00
(1 row)

SELECT 'at ' || t AS concat_op, concat('at ', t) AS concat_fn, format('%s', t) AS format_fn FROM r6_tzt;
         concat_op         |         concat_fn         |       format_fn        
---------------------------+---------------------------+------------------------
 at 2026-12-03 12:00:00+00 | at 2026-12-03 12:00:00+00 | 2026-12-03 12:00:00+00
(1 row)

SELECT to_char(t, 'YYYY-MM-DD HH24:MI:SS') AS to_char_t FROM r6_tzt;
      to_char_t      
---------------------
 2026-12-03 12:00:00
(1 row)

SELECT to_json(t) AS to_json_t, json_build_object('t', t) AS json_obj FROM r6_tzt;
          to_json_t          |              json_obj               
-----------------------------+-------------------------------------
 "2026-12-03T12:00:00+00:00" | {"t" : "2026-12-03T12:00:00+00:00"}
(1 row)

SELECT row_to_json(r) AS row_json FROM r6_tzt AS r;
                 row_json                 
------------------------------------------
 {"id":1,"t":"2026-12-03T12:00:00+00:00"}
(1 row)

SELECT json_agg(t) AS json_agg_t FROM r6_tzt;
          json_agg_t           
-------------------------------
 ["2026-12-03T12:00:00+00:00"]
(1 row)

SELECT jsonb_build_object('t', t) AS jsonb_obj FROM r6_tzt;
             jsonb_obj              
------------------------------------
 {"t": "2026-12-03T12:00:00+00:00"}
(1 row)

SELECT t::text::timestamptz = t AS roundtrip_eq, t::text::timestamptz AS roundtrip FROM r6_tzt;
 roundtrip_eq |       roundtrip        
--------------+------------------------
 t            | 2026-12-03 12:00:00+00
(1 row)

-- 6. タイムゾーンなしの timestamp 列の DEFAULT CURRENT_TIMESTAMP と、now()::timestamp
-- 現在時刻そのものは実行のたびに変わるので出さない。UTC の壁時計（now() のエポック秒）との差を分で出す
-- extract(epoch FROM timestamp) は、タイムゾーンなしの値を UTC の時刻として数える
CREATE TABLE r6_ts (
  id INT PRIMARY KEY,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ldt TIMESTAMP
);
CREATE TABLE
INSERT INTO r6_ts (id) VALUES (1);
INSERT 0 1
SELECT
  round((extract(epoch FROM created_at) - extract(epoch FROM now())) / 60)::int AS created_at_min,
  round((extract(epoch FROM now()::timestamp) - extract(epoch FROM now())) / 60)::int AS now_ts_min,
  round((extract(epoch FROM LOCALTIMESTAMP) - extract(epoch FROM now())) / 60)::int AS localtimestamp_min
FROM r6_ts WHERE id = 1;
 created_at_min | now_ts_min | localtimestamp_min 
----------------+------------+--------------------
              0 |          0 |                  0
(1 row)

DROP TABLE r6_ts;
DROP TABLE
DROP TABLE r6_tzt;
DROP TABLE
DROP TABLE r6_tz;
DROP TABLE

# psql exit code: 0
```

## JDBC: JVM を UTC にした R3TzJdbc

プログラムは [java/R3TzJdbc.java](java/R3TzJdbc.java)（第3ラウンド）。(i) そのまま接続、(ii) URL に `options=-c%20TimeZone=Asia/Tokyo` を付ける、(iii) 接続のあとに `SET TIME ZONE 'Asia/Tokyo'` を送る、の3つの接続で、「東京の 2026-12-03 12:00」を timestamptz の列に5通りで書き込む。(i) と (iii) では、timestamp の列の `DEFAULT CURRENT_TIMESTAMP` と `LocalDateTime.now()` も比べる。

- PostgreSQL 17: 3回の出力が一致: `results/pg17/r6_r3_tz_jdbc_utc_20261207-125419.txt`、`results/pg17/r6_r3_tz_jdbc_utc_20261207-125423.txt`、`results/pg17/r6_r3_tz_jdbc_utc_20261207-125428.txt`
- TiDB: 3回の出力が一致: `results/tidb/r6_r3_tz_jdbc_utc_20261207-125626.txt`、`results/tidb/r6_r3_tz_jdbc_utc_20261207-125652.txt`、`results/tidb/r6_r3_tz_jdbc_utc_20261207-125721.txt`
- PostgreSQL 17 の期待値（接続方式のブロックごとに機械で確認）:
  - (i) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`insert b setString("2026-12-03 12:00:00"): error 42804` を含む行がある、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)` という行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)` という行がある（ログ3本で確認）
  - (ii) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`insert b setString("2026-12-03 12:00:00"): error 42804` を含む行がある、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)` という行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある（ログ3本で確認）
  - (iii) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE: Asia/Tokyo` という行がある、`insert b setString("2026-12-03 12:00:00"): error 42804` を含む行がある、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)` という行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)` という行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)` という行がある、`1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 32400 s` という行がある（ログ3本で確認）
- TiDB の期待値（接続方式のブロックごとに機械で確認）:
  - (i) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)` という行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)` という行がある、`error` を含む行が無い（ログ3本で確認）
  - (ii) のブロックに、`SHOW TimeZone right after connecting: Asia/Tokyo` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)` という行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`error` を含む行が無い（ログ3本で確認）
  - (iii) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE: Asia/Tokyo` という行がある、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)` という行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)` という行がある、`error` を含む行が無い（ログ3本で確認）

TiDB の1回目（`results/tidb/r6_r3_tz_jdbc_utc_20261207-125626.txt`）:

```text
JVM: user.timezone=UTC, default zone UTC
== (i) connect as is
  SHOW TimeZone right after connecting: UTC
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: UTC
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00

# exit code: 0
```

PostgreSQL 17 の1回目（`results/pg17/r6_r3_tz_jdbc_utc_20261207-125419.txt`）:

```text
JVM: user.timezone=UTC, default zone UTC
== (i) connect as is
  SHOW TimeZone right after connecting: UTC
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 0 s (the same wall clock)
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: UTC
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: UTC
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
  M-07 timestamp (without time zone) column
    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: 32400 s
    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) 2026-12-03T12:00, ldt::text 2026-12-03 12:00:00

# exit code: 0
```

## JDBC: JVM を UTC にした R4TzDefaults

プログラムは [java/R4TzDefaults.java](java/R4TzDefaults.java)（第4ラウンド）。(i)〜(iii) では、同じ5通りの書き込みのあと、`r4_ts` に3つの DEFAULT（`CURRENT_TIMESTAMP`、`LOCALTIMESTAMP`、`now() AT TIME ZONE 'Asia/Tokyo'`）で1行入れ、それぞれから `LocalDateTime.now()` を引いた差を出す。続けて、DEFAULT の行の `created_at` から、`setObject(LocalDateTime.now())` で入れた行の `created_at` を引いた差を出す。URL に `stringtype=unspecified` を付けた (iv) では、`setString` で書き込む。

- PostgreSQL 17: 3回の出力が一致: `results/pg17/r6_r4_tz_jdbc_utc_20261207-125432.txt`、`results/pg17/r6_r4_tz_jdbc_utc_20261207-125436.txt`、`results/pg17/r6_r4_tz_jdbc_utc_20261207-125441.txt`
- TiDB: 3回の出力が一致: `results/tidb/r6_r4_tz_jdbc_utc_20261207-125753.txt`、`results/tidb/r6_r4_tz_jdbc_utc_20261207-125827.txt`、`results/tidb/r6_r4_tz_jdbc_utc_20261207-125901.txt`
- PostgreSQL 17 の期待値（接続方式のブロックごとに機械で確認）:
  - (i) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`insert b setString("2026-12-03 12:00:00"): error 42804` を含む行がある、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)` という行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)` という行がある、`c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)` という行がある、`c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s` という行がある、`same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)` という行がある（ログ3本で確認）
  - (ii) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`insert b setString("2026-12-03 12:00:00"): error 42804` を含む行がある、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)` という行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)` という行がある、`c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)` という行がある、`c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s` という行がある、`same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)` という行がある（ログ3本で確認）
  - (iii) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE: Asia/Tokyo` という行がある、`insert b setString("2026-12-03 12:00:00"): error 42804` を含む行がある、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)` という行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)` という行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)` という行がある、`created_at DEFAULT CURRENT_TIMESTAMP: 32400 s` という行がある、`c_local DEFAULT LOCALTIMESTAMP: 32400 s` という行がある、`c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s` という行がある、`same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 32400 s` という行がある（ログ3本で確認）
  - (iv) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`error` を含む行が無い（ログ3本で確認）
- TiDB の期待値（接続方式のブロックごとに機械で確認）:
  - (i) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)` という行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)` という行がある、`c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)` という行がある、`c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s` という行がある、`same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)` という行がある、`error` を含む行が無い（ログ3本で確認）
  - (ii) のブロックに、`SHOW TimeZone right after connecting: Asia/Tokyo` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)` という行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)` という行がある、`c_local DEFAULT LOCALTIMESTAMP: 32400 s` という行がある、`c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s` という行がある、`same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)` という行がある、`error` を含む行が無い（ログ3本で確認）
  - (iii) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE: Asia/Tokyo` という行がある、`a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)` という行がある、`e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)` という行がある、`c_local DEFAULT LOCALTIMESTAMP: 32400 s` という行がある、`c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s` という行がある、`same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)` という行がある、`error` を含む行が無い（ログ3本で確認）
  - (iv) のブロックに、`SHOW TimeZone right after connecting: UTC` という行がある、`SHOW TimeZone after SET TIME ZONE` を含む行が無い、`b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)` という行がある、`error` を含む行が無い（ログ3本で確認）

TiDB の1回目（`results/tidb/r6_r4_tz_jdbc_utc_20261207-125753.txt`）:

```text
JVM: user.timezone=UTC, default zone UTC
== (i) connect as is
  SHOW TimeZone right after connecting: UTC
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 32400 s
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: UTC
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 32400 s
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (iv) URL with stringtype=unspecified
  SHOW TimeZone right after connecting: UTC
  timestamptz column, the insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)

# exit code: 0
```

PostgreSQL 17 の1回目（`results/pg17/r6_r4_tz_jdbc_utc_20261207-125432.txt`）:

```text
JVM: user.timezone=UTC, default zone UTC
== (i) connect as is
  SHOW TimeZone right after connecting: UTC
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (ii) URL with options=-c%20TimeZone=Asia/Tokyo
  SHOW TimeZone right after connecting: UTC
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796299200, difference 32400 s (+9 h 0 min)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796299200, difference 32400 s (+9 h 0 min)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 0 s (the same wall clock)
    c_local DEFAULT LOCALTIMESTAMP: 0 s (the same wall clock)
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 0 s (the same wall clock)
== (iii) connect as is, then SET TIME ZONE 'Asia/Tokyo'
  SHOW TimeZone right after connecting: UTC
  SHOW TimeZone after SET TIME ZONE: Asia/Tokyo
  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    insert b setString("2026-12-03 12:00:00"): error 42804 ERROR: column "t" is of type timestamp with time zone but expression is of type character varying
    a setObject(LocalDateTime 2026-12-03T12:00): epoch 1796266800, difference 0 s (as meant)
    c setTimestamp(Timestamp.valueOf("2026-12-03 12:00:00")): epoch 1796299200, difference 32400 s (+9 h 0 min)
    d setObject(OffsetDateTime 2026-12-03T12:00+09:00): epoch 1796266800, difference 0 s (as meant)
    e literal '2026-12-03 12:00:00' in the SQL text: epoch 1796266800, difference 0 s (as meant)
  timestamp (without time zone) columns, row 1 takes every default. Each value minus the JVM's LocalDateTime.now(), rounded to the minute:
    created_at DEFAULT CURRENT_TIMESTAMP: 32400 s
    c_local DEFAULT LOCALTIMESTAMP: 32400 s
    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): 32400 s
  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())), rounded to the minute: 32400 s
== (iv) URL with stringtype=unspecified
  SHOW TimeZone right after connecting: UTC
  timestamptz column, the insert means 2026-12-03 12:00 in Tokyo (epoch 1796266800)
    b setString("2026-12-03 12:00:00"): epoch 1796299200, difference 32400 s (+9 h 0 min)

# exit code: 0
```
