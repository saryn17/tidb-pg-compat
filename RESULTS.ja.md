# 検証結果: PostgreSQL 17.12 と PostgreSQL 互換 TiDB Cloud Starter

[English](RESULTS.md) | **日本語**

同じ SQL を psql で両方のデータベースに対して実行し、出力を並べた記録。ログの抜粋はすべて `results/` のファイルから機械的に埋め込んでいる。手順番号は指示書の表の番号（指示書に無い追加シナリオは `harness/scenarios.py` の番号）。

第2ラウンドの開始時（2026-12-03）に、外部レビューの指摘をログと公式ドキュメントで確かめ、本文を直した。第4ラウンドの監査の後（2026-12-04）にも、ENUM の公式記載を直した。直した箇所は末尾の「訂正の記録」にある。ログは変えていない。

## 環境

| 項目 | PostgreSQL | TiDB |
|---|---|---|
| `SELECT version()` | `PostgreSQL 17.12 (Debian 17.12-1.pgdg13+1) on x86_64-pc-linux-gnu, compiled by gcc (Debian 14.2.0-19) 14.2.0, 64-bit` | `PostgreSQL 17.0 (TiDB Cloud Starter with PostgreSQL compatibility. 20261201-0dbe462)` |
| `SHOW server_version` | `17.12 (Debian 17.12-1.pgdg13+1)` | `17.0` |
| `SHOW default_transaction_isolation` | `read committed` | `read committed` |
| 置き場所 | Docker の `postgres:17.12`（ローカル） | TiDB Cloud Starter（PostgreSQL Compatible）、us-east-1。TLS は `sslmode=verify-full` |
| 実行日時 | 2026-12-03 16:59〜17:32 JST | 2026-12-03 17:15〜17:32 JST |
| 回数 | Case 1〜8 と単発の追加確認は1回、2セッションの追加シナリオは3回 | すべて3回（環境の確認を除く） |

- psql は両方とも `postgres:17.12` イメージのもの（`postgres@sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`）。`-X -v VERBOSITY=verbose -v ON_ERROR_STOP=0` で実行した
- 2セッションのケースは psql を2つ立て、1文ずつ送った。5秒以内に返らない文は「WAITED」と記録して次の手順へ進み、結果は後で回収した
- Case 8 は `eclipse-temurin:21-jdk`（`eclipse-temurin@sha256:c861c938f5ca89b5f2c22ac53d1dc270a1b029bace4fbccb6aa7966d569656d0`、OpenJDK 21.0.13.1）と pgJDBC 42.7.15
- TiDB のログでは、接続先のホスト名・ユーザー名・パスワードと IPv4 形式の文字列を `<redacted>` / `<ip>` に置き換えている。Case 8 の TiDB のログで JDK のバージョンが `<ip>` になっているのはこの置き換えによる（イメージのダイジェストは PostgreSQL 側と同じ）
- 両方とも接続でき、CREATE TABLE、INSERT、SELECT、UPDATE は各ケースの中で通った

TiDB で楽観的／悲観的トランザクションモードの設定を探した結果:

```text
SHOW tidb_txn_mode; SELECT name, setting FROM pg_settings WHERE name ILIKE '%txn%' OR name ILIKE '%pessim%' OR name ILIKE '%lock%';
ERROR:  42704: unrecognized configuration parameter "tidb_txn_mode"
     name     | setting 
--------------+---------
 lock_timeout | 0
(1 row)


# psql exit code: 0
```

## 一覧

| ケース | レイヤー | PostgreSQL | TiDB | 差分 | 公式記載 |
|---|---|---|---|---|---|
| 1 SMALLINT の範囲外を列に入れる | 3 | 32768、-32769 とも `22003 smallint out of range`。型表示は smallint | 同じ | なし | 個別記載あり。ただし記載は「範囲は強制されない」で、実測と合わない |
| 1 追加 SMALLINT の範囲外を式で作る | 3 | `32768::smallint` などは `22003` | 32768 を返す。`pg_typeof` は integer | あり | 個別記載あり（範囲は強制されない。明示的キャストは代入より緩い）。`pg_typeof` が integer を返すことは記載なし |
| 2 ENUM の ORDER BY | 3 | low → medium → high | high → low → medium | あり | 個別記載あり |
| 2 ENUM の比較演算子、MIN/MAX | 3 | `p > 'low'` は id 1, 3。MIN low、MAX high | id 3 だけ。MIN high、MAX medium | あり | 個別記載あり（Limits and Constraints のページ: 比較と順序付けは宣言順ではなくラベルの文字列。MIN/MAX は挙げていない。互換性ページは並び順の1文だけ） |
| 2 追加 無い型への `DROP TYPE IF EXISTS` | 2 | NOTICE が出る | NOTICE が出ない | あり | 記載なし |
| 3 CHECK 制約の効き方と自動命名 | 4 | 2件とも `23514`。無名制約は `products_stock_check` | 同じ | なし | 対象外 |
| 3 エラーの詳細欄 | 4 | `SCHEMA NAME`、`TABLE NAME`、`CONSTRAINT NAME` が付く | 付かない | あり | 記載なし |
| 3 制約定義の文字列 | 4 | `CHECK ((price > (0)::numeric))` | `CHECK (price > 0)` | あり | 一般的な記載のみ（カタログは同一ではない） |
| 3 `pg_constraint` の NOT NULL | 4 | 行が無い | contype `n` の行がある | あり | 一般的な記載のみ（同上） |
| 3 `information_schema` の NOT NULL | 4 | `table_constraints` と `check_constraints` に `2200_..._not_null` が出る | 出ない | あり | 一般的な記載のみ（同上） |
| 4 SERIALIZABLE の指定 | 5 | `serializable` | BEGIN 時と SET 時に `WARNING:  01000`、`repeatable read` | あり | 個別記載あり（REPEATABLE READ に下がることと警告）。文言と、SET 時にも出ることは記載なし |
| 5 Write Skew（SERIALIZABLE） | 5 | B の COMMIT で `40001`。当直1人 | 両方コミット。当直0人 | あり | 個別記載あり（SSI 非対応、REPEATABLE READ に下がること）。Write Skew が起きることの明記は無い |
| 5 Write Skew（REPEATABLE READ） | 5 | 両方コミット。当直0人 | 同じ | なし | 対象外 |
| 6 FOR UPDATE（REPEATABLE READ） | 5 | 手順4で `40001` | 手順4は待った後エラーなしで alice、bob を返す | あり | 一般的な記載のみ（明示的な行ロックで特定の不変条件は守れるが SSI ではない）。戻り値とエラーの位置は記載なし |
| 6 FOR UPDATE（READ COMMITTED） | 5 | 手順4は待った後 bob だけ返す | 同じ | なし | 対象外 |
| 7 同一行の同時更新（REPEATABLE READ） | 5 | 手順6で `40001`。最終値 90 | 手順6は `UPDATE 1`、手順8の COMMIT で `40001`。最終値 90 | あり（エラーの出る文） | 記載なし |
| 7 同一行の同時更新（READ COMMITTED） | 5 | 7-1 は 80、7-2 は 70 | 同じ | なし | 対象外 |
| 8 JDBC で SERIALIZABLE を指定 | 5 | 警告なし。`serializable`、`getTransactionIsolation()` は 8 | `setTransactionIsolation` の後に Connection の警告 `[01000]`。`repeatable read`、4 | あり | 個別記載あり（警告が返る）。JDBC のどこに載るかは記載なし |

「公式記載」は PostgreSQL 互換ページ（英語版 https://docs.pingcap.com/tidbcloud/postgresql-compatibility/ 、日本語版 https://docs.pingcap.com/ja/tidbcloud/postgresql-compatibility/ ）、FAQ、拡張機能ページ、クイックスタートを読んだ結果。詳細と引用は `FACTCHECK.md` の表D。SMALLINT、ENUM、FOR UPDATE、40001、CHECK、NOT NULL の記載の有無は 2026-12-03 に英語版の互換性ページを取り直して確かめた（日本語版は SMALLINT の行だけ取り直した）。第2ラウンドの開始時（同日）に、型のページ（https://docs.pingcap.com/tidbcloud/pg-data-types/ ）とトランザクションのページ（https://docs.pingcap.com/tidbcloud/pg-transactions-copy/ ）も読み、分類を次の4つに分け直した。第4ラウンドの監査の後（2026-12-04）に、ENUM の比較演算子と MIN/MAX の行を、Limits and Constraints のページ（https://docs.pingcap.com/tidbcloud/pg-limits-constraints/ ）の記載に合わせて直した。

- 個別記載あり: その挙動そのものが書かれている
- 一般的な記載のみ: 挙動そのものは書かれていないが、それを含む節の記載がある
- 記載なし: 関係する記載が無い
- 対象外: PostgreSQL と差分が無い。ただし Case 1 の列の行は、記載と実測が食い違うので分類した

互換性ページの冒頭には "However, the implementation is not identical to PostgreSQL." という全体への注意書きがある。すべての行に当てはまるので、分類には数えていない。

---

## Case 1: SMALLINT の範囲外の値

| 項目 | 内容 |
|---|---|
| ケース番号 | Case 1 |
| 実行日時 | PostgreSQL 2026-12-03 16:59:30 JST (2026-12-03T07:59:30Z) / TiDB 2026-12-03 17:15:52 JST (2026-12-03T08:15:52Z) |
| バージョン | 環境の節のとおり |
| 差分の有無 | なし |
| 公式記載 | 個別記載あり。互換性ページの「データ型」の表の `SMALLINT` / `INT2` の行: "Accepted and stored internally as a 32-bit integer. The PostgreSQL `SMALLINT` range (-32768 to 32767) is not enforced." 型のページも "stored internally as `INTEGER`. The PostgreSQL `SMALLINT` range is not enforced." と書く |
| メモ | 指示書の予想（TiDB ではどちらも INSERT が通る）と違い、TiDB も `22003` で拒否した。公式の記載と実測が合わない。式では範囲外が通る（下の追加確認） |
| 再現 | 3回の出力（「存在しないので飛ばす」の NOTICE を除く）が一致: `results/tidb/case1_smallint_20261203-171556.txt`、`results/tidb/case1_smallint_20261203-173112.txt`、`results/tidb/case1_smallint_20261203-173151.txt` |

実行した SQL（`sql/case1_smallint.sql`）:

```sql
DROP TABLE IF EXISTS t_smallint;
CREATE TABLE t_smallint (v SMALLINT);
INSERT INTO t_smallint VALUES (32767);
INSERT INTO t_smallint VALUES (32768);
INSERT INTO t_smallint VALUES (-32769);
SELECT v FROM t_smallint ORDER BY v;
SELECT v, pg_typeof(v) FROM t_smallint;
SELECT column_name, data_type
FROM information_schema.columns
WHERE table_name = 't_smallint';
```

PostgreSQL:

```text
DROP TABLE IF EXISTS t_smallint;
NOTICE:  00000: table "t_smallint" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE t_smallint (v SMALLINT);
CREATE TABLE
INSERT INTO t_smallint VALUES (32767);
INSERT 0 1
INSERT INTO t_smallint VALUES (32768);
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
INSERT INTO t_smallint VALUES (-32769);
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
SELECT v FROM t_smallint ORDER BY v;
   v   
-------
 32767
(1 row)

SELECT v, pg_typeof(v) FROM t_smallint;
   v   | pg_typeof 
-------+-----------
 32767 | smallint
(1 row)

SELECT column_name, data_type
FROM information_schema.columns
WHERE table_name = 't_smallint';
 column_name | data_type 
-------------+-----------
 v           | smallint
(1 row)


# psql exit code: 0
```

TiDB:

```text
DROP TABLE IF EXISTS t_smallint;
NOTICE:  00000: table "t_smallint" does not exist, skipping
DROP TABLE
CREATE TABLE t_smallint (v SMALLINT);
CREATE TABLE
INSERT INTO t_smallint VALUES (32767);
INSERT 0 1
INSERT INTO t_smallint VALUES (32768);
ERROR:  22003: smallint out of range
INSERT INTO t_smallint VALUES (-32769);
ERROR:  22003: smallint out of range
SELECT v FROM t_smallint ORDER BY v;
   v   
-------
 32767
(1 row)

SELECT v, pg_typeof(v) FROM t_smallint;
   v   | pg_typeof 
-------+-----------
 32767 | smallint
(1 row)

SELECT column_name, data_type
FROM information_schema.columns
WHERE table_name = 't_smallint';
 column_name | data_type 
-------------+-----------
 v           | smallint
(1 row)


# psql exit code: 0
```

### 追加確認: 列に入る経路と、列を通らない式

指示書に無い確認。公式の「範囲は強制されない」がどこに当てはまるかを見るため、範囲外の値が列に届く経路を変えて試した。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 2026-12-03 17:30:35 JST (2026-12-03T08:30:35Z) / TiDB 2026-12-03 17:30:36 JST (2026-12-03T08:30:36Z) |
| 差分の有無 | あり |
| 公式記載 | 個別記載あり。「範囲は強制されない」に加え、型のページの「Type casts」の節に "Explicit casts are more permissive than assignment and implicit casts. For example, explicit casts can perform some conversions that an `INSERT` or `UPDATE` assignment rejects." がある。代入が拒否して明示的キャストが通す変換がある、という一般的な書き方で、SMALLINT の範囲がその例に当たるとは書いていない。`pg_typeof` が integer を返すことは記載なし |
| メモ | 列へ入る経路（UPDATE の演算、INT 型と BIGINT 型の式、INSERT ... SELECT、文字列リテラル、COPY）は TiDB でもすべて `22003`。エラー文は一部違う（文字列リテラルと COPY は PostgreSQL が `value "32768" is out of range for type smallint`、TiDB は `smallint out of range`。BIGINT の 2147483648 は TiDB が `integer out of range`）。列を通らない `32768::smallint`、`CAST(-32769 AS smallint)`、`32767::smallint + 1::smallint` は TiDB では範囲外の値を返す |
| 再現 | 3回の出力（「存在しないので飛ばす」の NOTICE を除く）が一致: `results/tidb/probe_smallint_20261203-173042.txt`、`results/tidb/probe_smallint_20261203-173136.txt`、`results/tidb/probe_smallint_20261203-173215.txt` |

実行した SQL（`sql/probe_smallint.sql`）:

```sql
-- Not in the brief. Case 1 follow-up: the TiDB docs say the SMALLINT range is not enforced,
-- but case1 rejected 32768 and -32769. Try other paths a value can reach the column by.
DROP TABLE IF EXISTS t_smallint2;
CREATE TABLE t_smallint2 (id INT PRIMARY KEY, v SMALLINT);
INSERT INTO t_smallint2 VALUES (1, 32767);
-- arithmetic on the stored value
UPDATE t_smallint2 SET v = v + 1 WHERE id = 1;
-- an INT-typed expression
INSERT INTO t_smallint2 VALUES (2, 32768::int);
-- INSERT ... SELECT
INSERT INTO t_smallint2 SELECT 3, 40000;
-- a text literal
INSERT INTO t_smallint2 VALUES (4, '32768');
-- a BIGINT-typed expression
INSERT INTO t_smallint2 VALUES (5, 2147483648::bigint);
-- COPY
COPY t_smallint2 (id, v) FROM STDIN;
6	32768
\.
-- casts and arithmetic without a table
SELECT 32768::smallint;
SELECT CAST(-32769 AS smallint);
SELECT 32767::smallint + 1::smallint;
SELECT id, v, pg_typeof(v) FROM t_smallint2 ORDER BY id;
```

PostgreSQL:

```text
-- Not in the brief. Case 1 follow-up: the TiDB docs say the SMALLINT range is not enforced,
-- but case1 rejected 32768 and -32769. Try other paths a value can reach the column by.
DROP TABLE IF EXISTS t_smallint2;
NOTICE:  00000: table "t_smallint2" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE t_smallint2 (id INT PRIMARY KEY, v SMALLINT);
CREATE TABLE
INSERT INTO t_smallint2 VALUES (1, 32767);
INSERT 0 1
-- arithmetic on the stored value
UPDATE t_smallint2 SET v = v + 1 WHERE id = 1;
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
-- an INT-typed expression
INSERT INTO t_smallint2 VALUES (2, 32768::int);
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
-- INSERT ... SELECT
INSERT INTO t_smallint2 SELECT 3, 40000;
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
-- a text literal
INSERT INTO t_smallint2 VALUES (4, '32768');
ERROR:  22003: value "32768" is out of range for type smallint
LINE 1: INSERT INTO t_smallint2 VALUES (4, '32768');
                                           ^
LOCATION:  pg_strtoint16_safe, numutils.c:348
-- a BIGINT-typed expression
INSERT INTO t_smallint2 VALUES (5, 2147483648::bigint);
ERROR:  22003: smallint out of range
LOCATION:  int82, int8.c:1305
-- COPY
COPY t_smallint2 (id, v) FROM STDIN;
ERROR:  22003: value "32768" is out of range for type smallint
CONTEXT:  COPY t_smallint2, line 1, column v: "32768"
LOCATION:  pg_strtoint16_safe, numutils.c:348
-- casts and arithmetic without a table
SELECT 32768::smallint;
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
SELECT CAST(-32769 AS smallint);
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
SELECT 32767::smallint + 1::smallint;
ERROR:  22003: smallint out of range
LOCATION:  int2pl, int.c:942
SELECT id, v, pg_typeof(v) FROM t_smallint2 ORDER BY id;
 id |   v   | pg_typeof 
----+-------+-----------
  1 | 32767 | smallint
(1 row)


# psql exit code: 0
```

TiDB:

```text
-- Not in the brief. Case 1 follow-up: the TiDB docs say the SMALLINT range is not enforced,
-- but case1 rejected 32768 and -32769. Try other paths a value can reach the column by.
DROP TABLE IF EXISTS t_smallint2;
NOTICE:  00000: table "t_smallint2" does not exist, skipping
DROP TABLE
CREATE TABLE t_smallint2 (id INT PRIMARY KEY, v SMALLINT);
CREATE TABLE
INSERT INTO t_smallint2 VALUES (1, 32767);
INSERT 0 1
-- arithmetic on the stored value
UPDATE t_smallint2 SET v = v + 1 WHERE id = 1;
ERROR:  22003: smallint out of range
-- an INT-typed expression
INSERT INTO t_smallint2 VALUES (2, 32768::int);
ERROR:  22003: smallint out of range
-- INSERT ... SELECT
INSERT INTO t_smallint2 SELECT 3, 40000;
ERROR:  22003: smallint out of range
-- a text literal
INSERT INTO t_smallint2 VALUES (4, '32768');
ERROR:  22003: smallint out of range
-- a BIGINT-typed expression
INSERT INTO t_smallint2 VALUES (5, 2147483648::bigint);
ERROR:  22003: integer out of range
-- COPY
COPY t_smallint2 (id, v) FROM STDIN;
ERROR:  22003: smallint out of range
-- casts and arithmetic without a table
SELECT 32768::smallint;
 int2  
-------
 32768
(1 row)

SELECT CAST(-32769 AS smallint);
  int2  
--------
 -32769
(1 row)

SELECT 32767::smallint + 1::smallint;
 ?column? 
----------
    32768
(1 row)

SELECT id, v, pg_typeof(v) FROM t_smallint2 ORDER BY id;
 id |   v   | pg_typeof 
----+-------+-----------
  1 | 32767 | smallint
(1 row)


# psql exit code: 0
```

続けて、式で作った範囲外の値の型と、それを列に入れたときを見た（同じ表 `t_smallint2` を使う）。

PostgreSQL:

```text
SELECT pg_typeof(32768::smallint), pg_typeof(32767::smallint + 1::smallint);
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
INSERT INTO t_smallint2 VALUES (7, 32768::smallint);
ERROR:  22003: smallint out of range
LOCATION:  i4toi2, int.c:382
INSERT INTO t_smallint2 SELECT 8, 32767::smallint + 1::smallint;
ERROR:  22003: smallint out of range
LOCATION:  int2pl, int.c:942
SELECT id, v, pg_typeof(v) FROM t_smallint2 ORDER BY id;
 id |   v   | pg_typeof 
----+-------+-----------
  1 | 32767 | smallint
(1 row)


# psql exit code: 0
```

TiDB:

```text
SELECT pg_typeof(32768::smallint), pg_typeof(32767::smallint + 1::smallint);
 pg_typeof | pg_typeof 
-----------+-----------
 integer   | integer
(1 row)

INSERT INTO t_smallint2 VALUES (7, 32768::smallint);
ERROR:  22003: smallint out of range
INSERT INTO t_smallint2 SELECT 8, 32767::smallint + 1::smallint;
ERROR:  22003: smallint out of range
SELECT id, v, pg_typeof(v) FROM t_smallint2 ORDER BY id;
 id |   v   | pg_typeof 
----+-------+-----------
  1 | 32767 | smallint
(1 row)


# psql exit code: 0
```

TiDB の再現: 3回の出力が一致: `results/tidb/probe_smallint2_20261203-173056.txt`、`results/tidb/probe_smallint2_20261203-173140.txt`、`results/tidb/probe_smallint2_20261203-173218.txt`

---

## Case 2: ENUM の並び順と比較

| 項目 | 内容 |
|---|---|
| ケース番号 | Case 2 |
| 実行日時 | PostgreSQL 2026-12-03 16:59:31 JST (2026-12-03T07:59:31Z) / TiDB 2026-12-03 17:15:56 JST (2026-12-03T08:15:56Z) |
| バージョン | 環境の節のとおり |
| 差分の有無 | あり |
| 公式記載 | ORDER BY は個別記載あり。「DDL とスキーマの動作」: "Enum types are supported, but enum values sort by label text rather than declaration order." 互換性ページの enum の記載はこの1文だけ。比較演算子は個別記載あり。Limits and Constraints のページ（https://docs.pingcap.com/tidbcloud/pg-limits-constraints/ 、2026-12-04 に取得）: "For enum types, comparison and ordering use label text rather than declaration order." MIN/MAX は挙げていない（結果は比較の順と合う）。`DROP TYPE IF EXISTS` の NOTICE は記載なし |
| メモ | 比較演算子と MIN/MAX も文字列順で動く。`p > 'low'` は id 3 だけ、MIN は high、MAX は medium。もう1点、TiDB は無い型への `DROP TYPE IF EXISTS priority` で NOTICE を出さない（下の追加確認） |
| 再現 | 3回の出力（「存在しないので飛ばす」の NOTICE を除く）が一致: `results/tidb/case2_enum_20261203-171601.txt`、`results/tidb/case2_enum_20261203-173117.txt`、`results/tidb/case2_enum_20261203-173156.txt` |

実行した SQL（`sql/case2_enum.sql`）:

```sql
DROP TABLE IF EXISTS tasks;
DROP TYPE IF EXISTS priority;
CREATE TYPE priority AS ENUM ('low', 'medium', 'high');
CREATE TABLE tasks (id INT PRIMARY KEY, p priority);
INSERT INTO tasks VALUES (1, 'high'), (2, 'low'), (3, 'medium');

SELECT * FROM tasks ORDER BY p;
SELECT * FROM tasks WHERE p > 'low' ORDER BY id;
SELECT MIN(p), MAX(p) FROM tasks;
```

PostgreSQL:

```text
DROP TABLE IF EXISTS tasks;
NOTICE:  00000: table "tasks" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
DROP TYPE IF EXISTS priority;
NOTICE:  00000: type "priority" does not exist, skipping
LOCATION:  does_not_exist_skipping, dropcmds.c:521
DROP TYPE
CREATE TYPE priority AS ENUM ('low', 'medium', 'high');
CREATE TYPE
CREATE TABLE tasks (id INT PRIMARY KEY, p priority);
CREATE TABLE
INSERT INTO tasks VALUES (1, 'high'), (2, 'low'), (3, 'medium');
INSERT 0 3
SELECT * FROM tasks ORDER BY p;
 id |   p    
----+--------
  2 | low
  3 | medium
  1 | high
(3 rows)

SELECT * FROM tasks WHERE p > 'low' ORDER BY id;
 id |   p    
----+--------
  1 | high
  3 | medium
(2 rows)

SELECT MIN(p), MAX(p) FROM tasks;
 min | max  
-----+------
 low | high
(1 row)


# psql exit code: 0
```

TiDB:

```text
DROP TABLE IF EXISTS tasks;
NOTICE:  00000: table "tasks" does not exist, skipping
DROP TABLE
DROP TYPE IF EXISTS priority;
DROP TYPE
CREATE TYPE priority AS ENUM ('low', 'medium', 'high');
CREATE TYPE
CREATE TABLE tasks (id INT PRIMARY KEY, p priority);
CREATE TABLE
INSERT INTO tasks VALUES (1, 'high'), (2, 'low'), (3, 'medium');
INSERT 0 3
SELECT * FROM tasks ORDER BY p;
 id |   p    
----+--------
  1 | high
  2 | low
  3 | medium
(3 rows)

SELECT * FROM tasks WHERE p > 'low' ORDER BY id;
 id |   p    
----+--------
  3 | medium
(1 row)

SELECT MIN(p), MAX(p) FROM tasks;
 min  |  max   
------+--------
 high | medium
(1 row)


# psql exit code: 0
```

### 追加確認: 無い型への `DROP TYPE IF EXISTS`

Case 2 の2回目以降は型が既にあるので、無い名前で別に3回実行した。

PostgreSQL:

```text
DROP TYPE IF EXISTS pgcompat_no_such_type;
NOTICE:  00000: type "pgcompat_no_such_type" does not exist, skipping
LOCATION:  does_not_exist_skipping, dropcmds.c:521
DROP TYPE
DROP TABLE IF EXISTS pgcompat_no_such_table;
NOTICE:  00000: table "pgcompat_no_such_table" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE

# psql exit code: 0
```

TiDB:

```text
DROP TYPE IF EXISTS pgcompat_no_such_type;
DROP TYPE
DROP TABLE IF EXISTS pgcompat_no_such_table;
NOTICE:  00000: table "pgcompat_no_such_table" does not exist, skipping
DROP TABLE

# psql exit code: 0
```

TiDB の再現: 3回の出力（「存在しないので飛ばす」の NOTICE を除く）が一致: `results/tidb/probe_droptype_20261203-173242.txt`、`results/tidb/probe_droptype_20261203-173245.txt`、`results/tidb/probe_droptype_20261203-173248.txt`

---

## Case 3: CHECK 制約とメタデータ

| 項目 | 内容 |
|---|---|
| ケース番号 | Case 3 |
| 実行日時 | PostgreSQL 2026-12-03 16:59:32 JST (2026-12-03T07:59:32Z) / TiDB 2026-12-03 17:16:07 JST (2026-12-03T08:16:07Z) |
| バージョン | 環境の節のとおり |
| 差分の有無 | あり（制約の効き方と自動命名は同じ。メタデータとエラーの詳細欄が違う） |
| 公式記載 | 制約定義の文字列と NOT NULL の見え方は一般的な記載のみ。「System catalogs and tooling」の節に "The catalog surface is not identical to PostgreSQL." がある。エラーの詳細欄は記載なし。CHECK 制約、`pg_get_constraintdef`、`table_constraints`、`check_constraints`、`\d` を挙げた記載は無い。`pg_constraint` は外部キーの孤立制約でクエリが失敗しうるという文脈でだけ出る |
| メモ | (1) エラーに `SCHEMA NAME`、`TABLE NAME`、`CONSTRAINT NAME`、`LOCATION` の欄が付かない。(2) `pg_get_constraintdef`、`\d`、`check_clause` のどれにも `::numeric` のキャストが付かない。`pg_get_constraintdef` と `check_clause` では、PostgreSQL が付ける外側の括弧も付かない。(3) `pg_constraint` に NOT NULL の行（contype `n`、名前 `products_id_not_null`）がある。PostgreSQL 17 には無い。PostgreSQL 18 のリリースノートには NOT NULL 制約を `pg_constraint` に記録する変更がある。(4) `table_constraints` と `check_constraints` に NOT NULL の行が無い。PostgreSQL 17 は `2200_16404_1_not_null` を CHECK として出し、`check_constraints` には別表 tasks の `2200_16399_1_not_null` も出る。`'products'::regclass` と `pg_get_constraintdef` は TiDB でも通ったので、`pg_class` との JOIN への書き換えはしていない。(5) 確かめた範囲: INSERT は2件で、違反させたのは `price_positive`（id 1）と無名の `stock >= 0`（id 2）だけ。複合制約 `price_or_stock`、UPDATE での違反、NULL の扱いは試していない。`check_constraints` の問い合わせは products に絞らずスキーマ全体を見ているので、PostgreSQL の出力には別表 tasks の行が混ざる。TiDB は NOT NULL をここに出さないので、products の3行だけになった |
| 再現 | 3回の出力（「存在しないので飛ばす」の NOTICE を除く）が一致: `results/tidb/case3_check_20261203-171614.txt`、`results/tidb/case3_check_20261203-173125.txt`、`results/tidb/case3_check_20261203-173204.txt` |

実行した SQL（`sql/case3_check.sql`）:

```sql
DROP TABLE IF EXISTS products;
CREATE TABLE products (
  id    INT PRIMARY KEY,
  price NUMERIC(10,2) CONSTRAINT price_positive CHECK (price > 0),
  stock INT CHECK (stock >= 0),
  CONSTRAINT price_or_stock CHECK (price < 1000000 OR stock = 0)
);

-- 制約が効くか
INSERT INTO products VALUES (1, -1, 0);
INSERT INTO products VALUES (2, 10, -1);

-- メタデータの見え方
\d products

SELECT conname, contype, pg_get_constraintdef(oid)
FROM pg_constraint
WHERE conrelid = 'products'::regclass
ORDER BY conname;

SELECT constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'products'
ORDER BY constraint_name;

SELECT constraint_name, check_clause
FROM information_schema.check_constraints
WHERE constraint_schema = current_schema()
ORDER BY constraint_name;
```

PostgreSQL:

```text
DROP TABLE IF EXISTS products;
NOTICE:  00000: table "products" does not exist, skipping
LOCATION:  DropErrorMsgNonExistent, tablecmds.c:1450
DROP TABLE
CREATE TABLE products (
  id    INT PRIMARY KEY,
  price NUMERIC(10,2) CONSTRAINT price_positive CHECK (price > 0),
  stock INT CHECK (stock >= 0),
  CONSTRAINT price_or_stock CHECK (price < 1000000 OR stock = 0)
);
CREATE TABLE
-- 制約が効くか
INSERT INTO products VALUES (1, -1, 0);
ERROR:  23514: new row for relation "products" violates check constraint "price_positive"
DETAIL:  Failing row contains (1, -1.00, 0).
SCHEMA NAME:  public
TABLE NAME:  products
CONSTRAINT NAME:  price_positive
LOCATION:  ExecConstraints, execMain.c:2090
INSERT INTO products VALUES (2, 10, -1);
ERROR:  23514: new row for relation "products" violates check constraint "products_stock_check"
DETAIL:  Failing row contains (2, 10.00, -1).
SCHEMA NAME:  public
TABLE NAME:  products
CONSTRAINT NAME:  products_stock_check
LOCATION:  ExecConstraints, execMain.c:2090
-- メタデータの見え方
\d products
                 Table "public.products"
 Column |     Type      | Collation | Nullable | Default 
--------+---------------+-----------+----------+---------
 id     | integer       |           | not null | 
 price  | numeric(10,2) |           |          | 
 stock  | integer       |           |          | 
Indexes:
    "products_pkey" PRIMARY KEY, btree (id)
Check constraints:
    "price_or_stock" CHECK (price < 1000000::numeric OR stock = 0)
    "price_positive" CHECK (price > 0::numeric)
    "products_stock_check" CHECK (stock >= 0)

SELECT conname, contype, pg_get_constraintdef(oid)
FROM pg_constraint
WHERE conrelid = 'products'::regclass
ORDER BY conname;
       conname        | contype |                 pg_get_constraintdef                  
----------------------+---------+-------------------------------------------------------
 price_or_stock       | c       | CHECK (((price < (1000000)::numeric) OR (stock = 0)))
 price_positive       | c       | CHECK ((price > (0)::numeric))
 products_pkey        | p       | PRIMARY KEY (id)
 products_stock_check | c       | CHECK ((stock >= 0))
(4 rows)

SELECT constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'products'
ORDER BY constraint_name;
    constraint_name    | constraint_type 
-----------------------+-----------------
 2200_16404_1_not_null | CHECK
 price_or_stock        | CHECK
 price_positive        | CHECK
 products_pkey         | PRIMARY KEY
 products_stock_check  | CHECK
(5 rows)

SELECT constraint_name, check_clause
FROM information_schema.check_constraints
WHERE constraint_schema = current_schema()
ORDER BY constraint_name;
    constraint_name    |                 check_clause                  
-----------------------+-----------------------------------------------
 2200_16399_1_not_null | id IS NOT NULL
 2200_16404_1_not_null | id IS NOT NULL
 price_or_stock        | ((price < (1000000)::numeric) OR (stock = 0))
 price_positive        | (price > (0)::numeric)
 products_stock_check  | (stock >= 0)
(5 rows)


# psql exit code: 0
```

TiDB:

```text
DROP TABLE IF EXISTS products;
NOTICE:  00000: table "products" does not exist, skipping
DROP TABLE
CREATE TABLE products (
  id    INT PRIMARY KEY,
  price NUMERIC(10,2) CONSTRAINT price_positive CHECK (price > 0),
  stock INT CHECK (stock >= 0),
  CONSTRAINT price_or_stock CHECK (price < 1000000 OR stock = 0)
);
CREATE TABLE
-- 制約が効くか
INSERT INTO products VALUES (1, -1, 0);
ERROR:  23514: new row for relation "products" violates check constraint "price_positive"
DETAIL:  Failing row contains (1, -1.00, 0).
INSERT INTO products VALUES (2, 10, -1);
ERROR:  23514: new row for relation "products" violates check constraint "products_stock_check"
DETAIL:  Failing row contains (2, 10.00, -1).
-- メタデータの見え方
\d products
                 Table "public.products"
 Column |     Type      | Collation | Nullable | Default 
--------+---------------+-----------+----------+---------
 id     | integer       |           | not null | 
 price  | numeric(10,2) |           |          | 
 stock  | integer       |           |          | 
Indexes:
    "products_pkey" PRIMARY KEY, btree (id)
Check constraints:
    "price_or_stock" CHECK (price < 1000000 OR stock = 0)
    "price_positive" CHECK (price > 0)
    "products_stock_check" CHECK (stock >= 0)

SELECT conname, contype, pg_get_constraintdef(oid)
FROM pg_constraint
WHERE conrelid = 'products'::regclass
ORDER BY conname;
       conname        | contype |         pg_get_constraintdef         
----------------------+---------+--------------------------------------
 price_or_stock       | c       | CHECK (price < 1000000 OR stock = 0)
 price_positive       | c       | CHECK (price > 0)
 products_id_not_null | n       | NOT NULL
 products_pkey        | p       | PRIMARY KEY (id)
 products_stock_check | c       | CHECK (stock >= 0)
(5 rows)

SELECT constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'products'
ORDER BY constraint_name;
   constraint_name    | constraint_type 
----------------------+-----------------
 price_or_stock       | CHECK
 price_positive       | CHECK
 products_pkey        | PRIMARY KEY
 products_stock_check | CHECK
(4 rows)

SELECT constraint_name, check_clause
FROM information_schema.check_constraints
WHERE constraint_schema = current_schema()
ORDER BY constraint_name;
   constraint_name    |         check_clause         
----------------------+------------------------------
 price_or_stock       | price < 1000000 OR stock = 0
 price_positive       | price > 0
 products_stock_check | stock >= 0
(3 rows)


# psql exit code: 0
```

---

## Case 4: SERIALIZABLE が REPEATABLE READ に下がる

| 項目 | 内容 |
|---|---|
| ケース番号 | Case 4 |
| 実行日時 | PostgreSQL 2026-12-03 16:59:33 JST (2026-12-03T07:59:33Z) / TiDB 2026-12-03 17:16:15 JST (2026-12-03T08:16:15Z) |
| バージョン | 環境の節のとおり |
| 差分の有無 | あり |
| 公式記載 | 個別記載あり（REPEATABLE READ に下がることと警告）: "If you request `SERIALIZABLE` over the PostgreSQL wire protocol, the transaction is downgraded to `REPEATABLE READ` and a warning is returned." トランザクションのページも REPEATABLE READ に下がることを書く（警告には触れない）。警告の文言、出る文、`SET SESSION CHARACTERISTICS` での扱いは記載なし |
| メモ | 警告は `BEGIN ISOLATION LEVEL SERIALIZABLE` と `SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL SERIALIZABLE` の両方で出る。SET の後の `BEGIN` では出ない。`default_transaction_isolation` も `repeatable read` になる |
| 再現 | 3回の出力が一致: `results/tidb/case4_serializable_20261203-171619.txt`、`results/tidb/case4_serializable_20261203-173130.txt`、`results/tidb/case4_serializable_20261203-173208.txt` |

実行した SQL（`sql/case4_serializable.sql`）:

```sql
BEGIN ISOLATION LEVEL SERIALIZABLE;
SHOW transaction_isolation;
COMMIT;

SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL SERIALIZABLE;
SHOW default_transaction_isolation;
BEGIN;
SHOW transaction_isolation;
COMMIT;
```

PostgreSQL:

```text
BEGIN ISOLATION LEVEL SERIALIZABLE;
BEGIN
SHOW transaction_isolation;
 transaction_isolation 
-----------------------
 serializable
(1 row)

COMMIT;
COMMIT
SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL SERIALIZABLE;
SET
SHOW default_transaction_isolation;
 default_transaction_isolation 
-------------------------------
 serializable
(1 row)

BEGIN;
BEGIN
SHOW transaction_isolation;
 transaction_isolation 
-----------------------
 serializable
(1 row)

COMMIT;
COMMIT

# psql exit code: 0
```

TiDB:

```text
BEGIN ISOLATION LEVEL SERIALIZABLE;
WARNING:  01000: SERIALIZABLE has been downgraded to REPEATABLE READ
BEGIN
SHOW transaction_isolation;
 transaction_isolation 
-----------------------
 repeatable read
(1 row)

COMMIT;
COMMIT
SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL SERIALIZABLE;
WARNING:  01000: SERIALIZABLE has been downgraded to REPEATABLE READ
SET
SHOW default_transaction_isolation;
 default_transaction_isolation 
-------------------------------
 repeatable read
(1 row)

BEGIN;
BEGIN
SHOW transaction_isolation;
 transaction_isolation 
-----------------------
 repeatable read
(1 row)

COMMIT;
COMMIT

# psql exit code: 0
```

---

## Case 5: Write Skew

準備（各回の前に実行。下は TiDB の1回目の出力）:

```text
DROP TABLE IF EXISTS doctors;
NOTICE:  00000: table "doctors" does not exist, skipping
DROP TABLE
CREATE TABLE doctors (name TEXT PRIMARY KEY, on_call BOOLEAN NOT NULL);
CREATE TABLE
INSERT INTO doctors VALUES ('alice', true), ('bob', true);
INSERT 0 2

# psql exit code: 0
```

### 5-a / 5-c: SERIALIZABLE

| 項目 | 内容 |
|---|---|
| ケース番号 | 5-a（PostgreSQL）、5-c（TiDB） |
| 実行日時 | PostgreSQL 2026-12-03 17:00:29 JST (2026-12-03T08:00:29Z) / TiDB 2026-12-03 17:16:38 JST (2026-12-03T08:16:38Z) |
| 差分の有無 | あり |
| 公式記載 | 個別記載あり。SSI は提供されず、SERIALIZABLE は REPEATABLE READ に下げられると書かれている。Write Skew の語と、それが起きることの明記は無い |
| メモ | TiDB は各 BEGIN で警告を出し、両方コミットされて当直が0人になった。PostgreSQL は B の COMMIT が `40001` |
| 再現 | 3回の各手順の SQL・出力・待ちの有無が一致: `results/tidb/case5_S_run1_20261203-171638.txt`、`results/tidb/case5_S_run2_20261203-171647.txt`、`results/tidb/case5_S_run3_20261203-171655.txt` |

PostgreSQL:

```text
## case5 / SERIALIZABLE  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.660s, done   0.662s]
        | BEGIN ISOLATION LEVEL SERIALIZABLE;
        | BEGIN
step  2 B  [sent   0.662s, done   0.664s]
        | BEGIN ISOLATION LEVEL SERIALIZABLE;
        | BEGIN
step  3 A  [sent   0.664s, done   0.667s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  4 B  [sent   0.667s, done   0.670s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  5 A  [sent   0.670s, done   0.672s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 B  [sent   0.672s, done   0.675s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step  7 A  [sent   0.675s, done   0.678s]
        | COMMIT;
        | COMMIT
step  8 B  [sent   0.678s, done   0.680s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to read/write dependencies among transactions
        | DETAIL:  Reason code: Canceled on identification as a pivot, during commit attempt.
        | HINT:  The transaction might succeed if retried.
        | LOCATION:  PreCommit_CheckForSerializationFailure, predicate.c:4713
step  9 A  [sent   0.680s, done   0.682s]
        | SELECT * FROM doctors;
        |  name  | on_call 
        | -------+---------
        |  bob   | t
        |  alice | f
        | (2 rows)
        |
```

TiDB:

```text
## case5 / SERIALIZABLE  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   3.032s, done   3.345s]
        | BEGIN ISOLATION LEVEL SERIALIZABLE;
        | WARNING:  01000: SERIALIZABLE has been downgraded to REPEATABLE READ
        | BEGIN
step  2 B  [sent   3.345s, done   3.570s]
        | BEGIN ISOLATION LEVEL SERIALIZABLE;
        | WARNING:  01000: SERIALIZABLE has been downgraded to REPEATABLE READ
        | BEGIN
step  3 A  [sent   3.570s, done   3.828s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  4 B  [sent   3.828s, done   4.145s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  5 A  [sent   4.145s, done   4.463s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 B  [sent   4.463s, done   4.690s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step  7 A  [sent   4.690s, done   4.945s]
        | COMMIT;
        | COMMIT
step  8 B  [sent   4.945s, done   5.266s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   5.266s, done   5.576s]
        | SELECT * FROM doctors;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | f
        | (2 rows)
        |
```

### 5-b / 5-d: REPEATABLE READ

| 項目 | 内容 |
|---|---|
| ケース番号 | 5-b（PostgreSQL）、5-d（TiDB） |
| 実行日時 | PostgreSQL 2026-12-03 17:00:31 JST (2026-12-03T08:00:31Z) / TiDB 2026-12-03 17:17:10 JST (2026-12-03T08:17:10Z) |
| 差分の有無 | なし（両方コミット、当直0人） |
| 公式記載 | 対象外 |
| メモ | なし |
| 再現 | 3回の各手順の SQL・出力・待ちの有無が一致: `results/tidb/case5_RR_run1_20261203-171710.txt`、`results/tidb/case5_RR_run2_20261203-171719.txt`、`results/tidb/case5_RR_run3_20261203-171728.txt` |

PostgreSQL:

```text
## case5 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.686s, done   0.694s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.695s, done   0.700s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.700s, done   0.704s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  4 B  [sent   0.705s, done   0.709s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  5 A  [sent   0.709s, done   0.717s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 B  [sent   0.717s, done   0.722s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step  7 A  [sent   0.722s, done   0.729s]
        | COMMIT;
        | COMMIT
step  8 B  [sent   0.729s, done   0.734s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   0.734s, done   0.737s]
        | SELECT * FROM doctors;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | f
        | (2 rows)
        |
```

TiDB:

```text
## case5 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   2.610s, done   2.933s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.933s, done   3.157s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.157s, done   3.414s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  4 B  [sent   3.414s, done   3.735s]
        | SELECT count(*) FROM doctors WHERE on_call;
        |  count 
        | -------
        |      2
        | (1 row)
        | 
step  5 A  [sent   3.735s, done   3.952s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 B  [sent   3.952s, done   4.173s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step  7 A  [sent   4.173s, done   4.537s]
        | COMMIT;
        | COMMIT
step  8 B  [sent   4.537s, done   4.845s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   4.845s, done   5.115s]
        | SELECT * FROM doctors;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | f
        | (2 rows)
        |
```

---

## Case 6: `SELECT ... FOR UPDATE`

準備は Case 5 と同じ。

### 6-a / 6-c: REPEATABLE READ

| 項目 | 内容 |
|---|---|
| ケース番号 | 6-a（PostgreSQL）、6-c（TiDB） |
| 実行日時 | PostgreSQL 2026-12-03 17:00:39 JST (2026-12-03T08:00:39Z) / TiDB 2026-12-03 17:17:41 JST (2026-12-03T08:17:41Z) |
| 差分の有無 | あり |
| 公式記載 | 一般的な記載のみ。互換性ページの「Transaction isolation」の節に "Explicit row locking or database constraints can protect specific invariants, but they do not provide PostgreSQL Serializable Snapshot Isolation (SSI) semantics." がある。`FOR UPDATE` の語、ロック待ちの後に何を返すか、どこで `40001` になるかは、互換性ページ、トランザクションのページ、FAQ、拡張機能ページ、クイックスタートのどこにも書かれていない |
| メモ | PostgreSQL の `40001` とも、指示書が MySQL 互換版をもとに予想した「最新データを読んで bob だけ返す」とも違った。TiDB の手順4は A の COMMIT まで待たされた後、エラーなしで alice と bob の2行を返した。alice は A が on_call を false にしてコミットした行。最小再現の節で詳しく見た |
| 再現 | 3回の各手順の SQL・出力・待ちの有無が一致: `results/tidb/case6_RR_run1_20261203-171741.txt`、`results/tidb/case6_RR_run2_20261203-171754.txt`、`results/tidb/case6_RR_run3_20261203-171808.txt` |

PostgreSQL:

```text
## case6 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.724s, done   0.727s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.727s, done   0.729s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.729s, done   0.733s]
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        |  name  
        | -------
        |  alice
        |  bob
        | (2 rows)
        | 
step  4 B  [sent   0.733s, done   5.748s]  WAITED (no reply within threshold)
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 A  [sent   5.740s, done   5.744s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   5.744s, done   5.748s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   5.749s, done   5.751s]
        | ROLLBACK;
        | ROLLBACK
```

TiDB:

```text
## case6 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   2.424s, done   2.743s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.743s, done   2.945s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.945s, done   3.260s]
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        |  name  
        | -------
        |  alice
        |  bob
        | (2 rows)
        | 
step  4 B  [sent   3.260s, done   8.828s]  WAITED (no reply within threshold)
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        |  name  
        | -------
        |  alice
        |  bob
        | (2 rows)
        | 
step  5 A  [sent   8.266s, done   8.512s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   8.512s, done   8.828s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   8.828s, done   9.143s]
        | ROLLBACK;
        | ROLLBACK
```

### 6-b / 6-d: READ COMMITTED

| 項目 | 内容 |
|---|---|
| ケース番号 | 6-b（PostgreSQL）、6-d（TiDB） |
| 実行日時 | PostgreSQL 2026-12-03 17:00:46 JST (2026-12-03T08:00:46Z) / TiDB 2026-12-03 17:18:21 JST (2026-12-03T08:18:21Z) |
| 差分の有無 | なし（手順4は待たされた後、bob の1行） |
| 公式記載 | 対象外 |
| メモ | なし |
| 再現 | 3回の各手順の SQL・出力・待ちの有無が一致: `results/tidb/case6_RC_run1_20261203-171821.txt`、`results/tidb/case6_RC_run2_20261203-171834.txt`、`results/tidb/case6_RC_run3_20261203-171847.txt` |

PostgreSQL:

```text
## case6 / READ COMMITTED  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.566s, done   0.568s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   0.568s, done   0.570s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   0.570s, done   0.572s]
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        |  name  
        | -------
        |  alice
        |  bob
        | (2 rows)
        | 
step  4 B  [sent   0.572s, done   5.581s]  WAITED (no reply within threshold)
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        |  name 
        | ------
        |  bob
        | (1 row)
        | 
step  5 A  [sent   5.573s, done   5.578s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   5.578s, done   5.581s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   5.581s, done   5.584s]
        | ROLLBACK;
        | ROLLBACK
```

TiDB:

```text
## case6 / READ COMMITTED  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   2.310s, done   2.575s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.575s, done   2.798s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   2.798s, done   3.004s]
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        |  name  
        | -------
        |  alice
        |  bob
        | (2 rows)
        | 
step  4 B  [sent   3.004s, done   8.502s]  WAITED (no reply within threshold)
        | SELECT name FROM doctors WHERE on_call FOR UPDATE;
        |  name 
        | ------
        |  bob
        | (1 row)
        | 
step  5 A  [sent   8.011s, done   8.253s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   8.253s, done   8.502s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   8.502s, done   8.814s]
        | ROLLBACK;
        | ROLLBACK
```

---

## Case 7: 同じ行の同時更新

準備（各回の前に実行。下は TiDB の1回目の出力）:

```text
DROP TABLE IF EXISTS accounts;
NOTICE:  00000: table "accounts" does not exist, skipping
DROP TABLE
CREATE TABLE accounts (id INT PRIMARY KEY, balance INT NOT NULL);
CREATE TABLE
INSERT INTO accounts VALUES (1, 100);
INSERT 0 1

# psql exit code: 0
```

手順8は、手順6の結果を記録した後、手順6にエラーが無ければ `COMMIT;`、あれば `ROLLBACK;` を送る。

### 7-a / 7-c: REPEATABLE READ

| 項目 | 内容 |
|---|---|
| ケース番号 | 7-a（PostgreSQL）、7-c（TiDB） |
| 実行日時 | 7-1: PostgreSQL 2026-12-03 17:00:53 JST (2026-12-03T08:00:53Z) / TiDB 2026-12-03 17:19:01 JST (2026-12-03T08:19:01Z)。7-2: PostgreSQL 2026-12-03 17:01:08 JST (2026-12-03T08:01:08Z) / TiDB 2026-12-03 17:20:23 JST (2026-12-03T08:20:23Z) |
| 差分の有無 | あり（最終値は同じ 90。エラーの出る文が違う） |
| 公式記載 | 記載なし。`40001`、競合、再試行、同時更新の挙動は、互換性ページにもトランザクションのページにも書かれていない |
| メモ | SQLSTATE は両方 `40001`、文言も同じ `could not serialize access due to concurrent update`。PostgreSQL は手順6の UPDATE で返し、TiDB は手順6を `UPDATE 1` で通して手順8の COMMIT で返す。B の更新は COMMIT の失敗で反映されず、Lost Update は起きなかった |
| 再現 | 7-1: 3回の各手順の SQL・出力・待ちの有無が一致: `results/tidb/case7-1_RR_run1_20261203-171901.txt`、`results/tidb/case7-1_RR_run2_20261203-171914.txt`、`results/tidb/case7-1_RR_run3_20261203-171928.txt`。7-2: 3回の各手順の SQL・出力・待ちの有無が一致: `results/tidb/case7-2_RR_run1_20261203-172023.txt`、`results/tidb/case7-2_RR_run2_20261203-172036.txt`、`results/tidb/case7-2_RR_run3_20261203-172050.txt` |

7-1 PostgreSQL:

```text
## case7-1 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.634s, done   0.636s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.636s, done   0.637s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.637s, done   0.640s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   0.640s, done   0.643s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   0.643s, done   0.645s]
        | UPDATE accounts SET balance = 90 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   0.645s, done   5.657s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = 80 WHERE id = 1;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecUpdate, nodeModifyTable.c:2423
step  7 A  [sent   5.647s, done   5.657s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   5.657s, done   5.662s]
        | ROLLBACK;
        | ROLLBACK
step  9 A  [sent   5.663s, done   5.665s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       90
        | (1 row)
        |
```

7-1 TiDB:

```text
## case7-1 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   2.510s, done   2.818s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.818s, done   3.138s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.138s, done   3.470s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   3.470s, done   3.686s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   3.686s, done   3.940s]
        | UPDATE accounts SET balance = 90 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   3.940s, done   9.224s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = 80 WHERE id = 1;
        | UPDATE 1
step  7 A  [sent   8.944s, done   9.223s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   9.224s, done   9.547s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  9 A  [sent   9.547s, done   9.868s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       90
        | (1 row)
        |
```

7-2 PostgreSQL:

```text
## case7-2 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.637s, done   0.639s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.639s, done   0.641s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.642s, done   0.645s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   0.645s, done   0.654s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   0.654s, done   0.657s]
        | UPDATE accounts SET balance = balance - 10 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   0.657s, done   5.673s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = balance - 20 WHERE id = 1;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecUpdate, nodeModifyTable.c:2423
step  7 A  [sent   5.658s, done   5.673s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   5.673s, done   5.676s]
        | ROLLBACK;
        | ROLLBACK
step  9 A  [sent   5.676s, done   5.679s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       90
        | (1 row)
        |
```

7-2 TiDB:

```text
## case7-2 / REPEATABLE READ  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   2.605s, done   2.947s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.947s, done   3.171s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.171s, done   3.424s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   3.424s, done   3.685s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   3.685s, done   4.065s]
        | UPDATE accounts SET balance = balance - 10 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   4.065s, done   9.297s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = balance - 20 WHERE id = 1;
        | UPDATE 1
step  7 A  [sent   9.066s, done   9.289s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   9.297s, done   9.509s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  9 A  [sent   9.509s, done   9.726s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       90
        | (1 row)
        |
```

### 7-b / 7-d: READ COMMITTED

| 項目 | 内容 |
|---|---|
| ケース番号 | 7-b（PostgreSQL）、7-d（TiDB） |
| 実行日時 | 7-1: PostgreSQL 2026-12-03 17:01:01 JST (2026-12-03T08:01:01Z) / TiDB 2026-12-03 17:19:42 JST (2026-12-03T08:19:42Z)。7-2: PostgreSQL 2026-12-03 17:01:16 JST (2026-12-03T08:01:16Z) / TiDB 2026-12-03 17:21:04 JST (2026-12-03T08:21:04Z) |
| 差分の有無 | なし（7-1 は 80、7-2 は 70） |
| 公式記載 | 対象外 |
| メモ | なし |
| 再現 | 7-1: 3回の各手順の SQL・出力・待ちの有無が一致: `results/tidb/case7-1_RC_run1_20261203-171942.txt`、`results/tidb/case7-1_RC_run2_20261203-171956.txt`、`results/tidb/case7-1_RC_run3_20261203-172009.txt`。7-2: 3回の各手順の SQL・出力・待ちの有無が一致: `results/tidb/case7-2_RC_run1_20261203-172104.txt`、`results/tidb/case7-2_RC_run2_20261203-172117.txt`、`results/tidb/case7-2_RC_run3_20261203-172130.txt` |

7-1 PostgreSQL:

```text
## case7-1 / READ COMMITTED  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.621s, done   0.623s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   0.623s, done   0.626s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   0.626s, done   0.629s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   0.629s, done   0.632s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   0.632s, done   0.635s]
        | UPDATE accounts SET balance = 90 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   0.635s, done   5.651s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = 80 WHERE id = 1;
        | UPDATE 1
step  7 A  [sent   5.644s, done   5.650s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   5.651s, done   5.655s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   5.655s, done   5.658s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       80
        | (1 row)
        |
```

7-1 TiDB:

```text
## case7-1 / READ COMMITTED  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   2.366s, done   2.636s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.636s, done   2.946s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   2.946s, done   3.155s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   3.155s, done   3.370s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   3.370s, done   3.580s]
        | UPDATE accounts SET balance = 90 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   3.580s, done   8.882s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = 80 WHERE id = 1;
        | UPDATE 1
step  7 A  [sent   8.583s, done   8.883s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   8.883s, done   9.192s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   9.192s, done   9.518s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       80
        | (1 row)
        |
```

7-2 PostgreSQL:

```text
## case7-2 / READ COMMITTED  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   0.558s, done   0.561s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   0.561s, done   0.564s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   0.564s, done   0.567s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   0.567s, done   0.570s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   0.570s, done   0.573s]
        | UPDATE accounts SET balance = balance - 10 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   0.573s, done   5.585s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = balance - 20 WHERE id = 1;
        | UPDATE 1
step  7 A  [sent   5.579s, done   5.585s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   5.585s, done   5.588s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   5.588s, done   5.591s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       70
        | (1 row)
        |
```

7-2 TiDB:

```text
## case7-2 / READ COMMITTED  (wait threshold 5.0s)
## step numbers follow the brief's table; times are seconds since both sessions started

step  1 A  [sent   2.310s, done   2.652s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.652s, done   2.918s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   2.918s, done   3.139s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  4 B  [sent   3.140s, done   3.453s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |      100
        | (1 row)
        | 
step  5 A  [sent   3.453s, done   3.775s]
        | UPDATE accounts SET balance = balance - 10 WHERE id = 1;
        | UPDATE 1
step  6 B  [sent   3.775s, done   9.044s]  WAITED (no reply within threshold)
        | UPDATE accounts SET balance = balance - 20 WHERE id = 1;
        | UPDATE 1
step  7 A  [sent   8.790s, done   9.043s]
        | COMMIT;
        | COMMIT
step  8 B  (record) result of step 6 is shown there
step  8 B  [sent   9.044s, done   9.264s]
        | COMMIT;
        | COMMIT
step  9 A  [sent   9.264s, done   9.531s]
        | SELECT balance FROM accounts WHERE id = 1;
        |  balance 
        | ---------
        |       70
        | (1 row)
        |
```

---

## Case 8: JDBC で SERIALIZABLE を指定したときの警告

| 項目 | 内容 |
|---|---|
| ケース番号 | Case 8 |
| 実行日時 | PostgreSQL 2026-12-03 17:12:48 JST (2026-12-03T08:12:48Z) / TiDB 2026-12-03 17:22:06 JST (2026-12-03T08:22:06Z) |
| ドライバ | pgJDBC 42.7.15（`java/lib/postgresql-42.7.15.jar`）、OpenJDK 21.0.13.1 |
| 差分の有無 | あり |
| 公式記載 | 個別記載あり（警告が返る）。JDBC、`SQLWarning` の記載は無い |
| メモ | 警告は `setTransactionIsolation` の直後に Connection に載る。Statement には載らない。`SHOW transaction_isolation` と `getTransactionIsolation()` はどちらも REPEATABLE READ を返し、ドライバの値は SERIALIZABLE のまま残らない。アプリが `getWarnings()` か `getTransactionIsolation()` を見れば分離レベルが下がったことに気づける |
| 再現 | 3回の出力が一致: `results/tidb/case8_isowarn_20261203-172206.txt`、`results/tidb/case8_isowarn_20261203-173146.txt`、`results/tidb/case8_isowarn_20261203-173223.txt` |

実行したコード: `java/IsoWarn.java`（指示書のまま）

```java
import java.sql.*;

public class IsoWarn {
    public static void main(String[] args) throws Exception {
        String url  = System.getenv("JDBC_URL");
        String user = System.getenv("DB_USER");
        String pass = System.getenv("DB_PASS");
        try (Connection c = DriverManager.getConnection(url, user, pass)) {
            c.setAutoCommit(false);
            c.setTransactionIsolation(Connection.TRANSACTION_SERIALIZABLE);
            printWarnings("connection(after setTransactionIsolation)", c.getWarnings());
            c.clearWarnings();

            try (Statement s = c.createStatement()) {
                s.execute("SELECT 1");
                printWarnings("statement(SELECT 1)", s.getWarnings());
                try (ResultSet rs = s.executeQuery("SHOW transaction_isolation")) {
                    rs.next();
                    System.out.println("SHOW transaction_isolation = " + rs.getString(1));
                }
            }
            printWarnings("connection(after first statement)", c.getWarnings());
            System.out.println("getTransactionIsolation() = " + c.getTransactionIsolation()
                    + " (8=SERIALIZABLE, 4=REPEATABLE_READ, 2=READ_COMMITTED)");
            c.commit();
        }
    }

    static void printWarnings(String where, SQLWarning w) {
        if (w == null) {
            System.out.println(where + ": no warnings");
            return;
        }
        for (; w != null; w = w.getNextWarning()) {
            System.out.println(where + ": [" + w.getSQLState() + "] " + w.getMessage());
        }
    }
}
```

PostgreSQL:

```text
openjdk version "21.0.13.1" 2026-11-17 LTS
OpenJDK Runtime Environment Temurin-21.0.13.1+2 (build 21.0.13.1+2-LTS)
OpenJDK 64-Bit Server VM Temurin-21.0.13.1+2 (build 21.0.13.1+2-LTS, mixed mode, sharing)
connection(after setTransactionIsolation): no warnings
statement(SELECT 1): no warnings
SHOW transaction_isolation = serializable
connection(after first statement): no warnings
getTransactionIsolation() = 8 (8=SERIALIZABLE, 4=REPEATABLE_READ, 2=READ_COMMITTED)

# exit code: 0
```

TiDB:

```text
openjdk version "<ip>" 2026-11-17 LTS
OpenJDK Runtime Environment Temurin-<ip>+2 (build <ip>+2-LTS)
OpenJDK 64-Bit Server VM Temurin-<ip>+2 (build <ip>+2-LTS, mixed mode, sharing)
connection(after setTransactionIsolation): [01000] SERIALIZABLE has been downgraded to REPEATABLE READ
statement(SELECT 1): no warnings
SHOW transaction_isolation = repeatable read
connection(after first statement): no warnings
getTransactionIsolation() = 4 (8=SERIALIZABLE, 4=REPEATABLE_READ, 2=READ_COMMITTED)

# exit code: 0
```

---

## 最小再現: REPEATABLE READ の FOR UPDATE が古い値を返し、COMMIT で 40001 になる

Case 6-c を縮めたもの。シナリオは `harness/scenarios.py` の `mr-forupdate`、`mr-forupdate-nowrite`、`case6-detail`。どれも PostgreSQL と TiDB で3回ずつ実行した。

### 再現に必要な最小の SQL

準備:

```sql
DROP TABLE IF EXISTS t_lock;
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
INSERT INTO t_lock VALUES (1, 0);
```

| 手順 | セッションA | セッションB |
|---|---|---|
| 1 | `BEGIN ISOLATION LEVEL REPEATABLE READ;` | |
| 2 | | `BEGIN ISOLATION LEVEL REPEATABLE READ;` |
| 3 | `UPDATE t_lock SET v = 1 WHERE id = 1;` | |
| 4 | | `SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;`（待たされる） |
| 5 | `COMMIT;` | |
| 6 | | （手順4の結果を記録） |
| 7 | | `SELECT id, v FROM t_lock;` |
| 8 | | `UPDATE t_lock SET v = v + 10 WHERE id = 1;` |
| 9 | | 手順8にエラーが無ければ `COMMIT;`、あれば `ROLLBACK;` |
| 10 | `SELECT id, v FROM t_lock;` | |

### 結果

| | PostgreSQL | TiDB |
|---|---|---|
| 手順4 | A の COMMIT まで待ち、`40001` | A の COMMIT まで待ち、エラーなしで `(1, 0)` を返す。この時点の最新のコミット済みの値は `v = 1` で、条件 `v = 0` に合わない |
| 手順7 | `25P02`（トランザクションが中断済み） | `(1, 0)` |
| 手順8 | `25P02` | `UPDATE 1` |
| 手順9 | ROLLBACK | COMMIT が `40001: could not serialize access due to concurrent update` |
| 手順10 | `(1, 1)` | `(1, 1)` |

READ COMMITTED では両方とも、手順4が待った後0行を返し、B の COMMIT が通って最終値は 11 になった。

TiDB の再現: 3回の各手順の SQL・出力・待ちの有無が一致: `results/tidb/mr-forupdate_RR_run1_20261203-172641.txt`、`results/tidb/mr-forupdate_RR_run2_20261203-172655.txt`、`results/tidb/mr-forupdate_RR_run3_20261203-172708.txt`

PostgreSQL の再現: 3回の各手順の SQL・出力・待ちの有無が一致: `results/pg17/mr-forupdate_RR_run1_20261203-172427.txt`、`results/pg17/mr-forupdate_RR_run2_20261203-172434.txt`、`results/pg17/mr-forupdate_RR_run3_20261203-172442.txt`

PostgreSQL（REPEATABLE READ）:

```text
## mr-forupdate / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   0.606s, done   0.608s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.608s, done   0.611s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.611s, done   0.614s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.614s, done   5.630s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 A  [sent   5.624s, done   5.630s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   5.630s, done   5.634s]
        | SELECT id, v FROM t_lock;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  8 B  [sent   5.634s, done   5.636s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  9 B  [sent   5.636s, done   5.638s]
        | ROLLBACK;
        | ROLLBACK
step 10 A  [sent   5.638s, done   5.642s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB（REPEATABLE READ）:

```text
## mr-forupdate / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   2.426s, done   2.657s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.657s, done   2.966s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   2.966s, done   3.177s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.177s, done   8.441s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   8.181s, done   8.441s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.441s, done   8.727s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  8 B  [sent   8.727s, done   9.056s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1;
        | UPDATE 1
step  9 B  [sent   9.056s, done   9.376s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 10 A  [sent   9.376s, done   9.696s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

PostgreSQL（READ COMMITTED）:

```text
## mr-forupdate / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   0.723s, done   0.725s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   0.725s, done   0.728s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   0.728s, done   0.731s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.731s, done   5.746s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 A  [sent   5.739s, done   5.746s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   5.746s, done   5.748s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  8 B  [sent   5.748s, done   5.751s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1;
        | UPDATE 1
step  9 B  [sent   5.751s, done   5.753s]
        | COMMIT;
        | COMMIT
step 10 A  [sent   5.753s, done   5.755s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        |
```

TiDB（READ COMMITTED）:

```text
## mr-forupdate / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   2.215s, done   2.475s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.475s, done   2.797s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   2.797s, done   3.121s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.121s, done   8.387s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        | (0 rows)
        | 
step  5 A  [sent   8.132s, done   8.387s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.387s, done   8.615s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        | 
step  8 B  [sent   8.615s, done   8.875s]
        | UPDATE t_lock SET v = v + 10 WHERE id = 1;
        | UPDATE 1
step  9 B  [sent   8.875s, done   9.197s]
        | COMMIT;
        | COMMIT
step 10 A  [sent   9.197s, done   9.411s]
        | SELECT id, v FROM t_lock;
        |  id | v  
        | ----+----
        |   1 | 11
        | (1 row)
        |
```

TiDB（READ COMMITTED）の再現: 3回の各手順の SQL・出力・待ちの有無が一致: `results/tidb/mr-forupdate_RC_run1_20261203-172722.txt`、`results/tidb/mr-forupdate_RC_run2_20261203-172736.txt`、`results/tidb/mr-forupdate_RC_run3_20261203-172749.txt`

### B が何も書かずに COMMIT した場合（`mr-forupdate-nowrite`）

手順1〜6は上と同じで、B は手順4の後すぐ COMMIT する。TiDB では、書き込みが無くても COMMIT が `40001` になった。

PostgreSQL:

```text
## mr-forupdate-nowrite / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   0.727s, done   0.729s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.729s, done   0.731s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.731s, done   0.735s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   0.735s, done   5.754s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 A  [sent   5.747s, done   5.754s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   5.755s, done   5.757s]
        | ROLLBACK;
        | ROLLBACK
step  8 A  [sent   5.757s, done   5.761s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB:

```text
## mr-forupdate-nowrite / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   2.677s, done   2.936s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.936s, done   3.265s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.265s, done   3.582s]
        | UPDATE t_lock SET v = 1 WHERE id = 1;
        | UPDATE 1
step  4 B  [sent   3.582s, done   8.868s]  WAITED (no reply within threshold)
        | SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;
        |  id | v 
        | ----+---
        |   1 | 0
        | (1 row)
        | 
step  5 A  [sent   8.596s, done   8.868s]
        | COMMIT;
        | COMMIT
step  6 B  (record) result of step 4 is shown there
step  7 B  [sent   8.868s, done   9.190s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step  8 A  [sent   9.190s, done   9.436s]
        | SELECT id, v FROM t_lock;
        |  id | v 
        | ----+---
        |   1 | 1
        | (1 row)
        |
```

TiDB の再現: 3回の各手順の SQL・出力・待ちの有無が一致: `results/tidb/mr-forupdate-nowrite_RR_run1_20261203-172902.txt`、`results/tidb/mr-forupdate-nowrite_RR_run2_20261203-172915.txt`、`results/tidb/mr-forupdate-nowrite_RR_run3_20261203-172928.txt`

### Case 6 の形で、B が、A の更新していない行だけを更新した場合（`case6-detail`）

Case 6 の手順に、on_call の表示、ロックなしの再読込、bob を外す UPDATE、COMMIT を足した。TiDB の B は手順4と手順8で alice、bob とも on_call = t と読み、手順9の bob の UPDATE も通るが、手順10の COMMIT が `40001` になる。最終状態は alice f、bob t で、当直は1人残った。

B が更新したのは、A が更新していない bob の行だけだった。ただし B の手順4の FOR UPDATE は alice と bob の両方を返しているので、bob も B のロックの対象に入っている。COMMIT が何との競合で失敗したのかは、エラー文からは分からない。「B がロックした alice の行が A の更新と競合した」は仮説で、確かめていない。第2ラウンドの対照実験で切り分ける。

PostgreSQL（REPEATABLE READ）:

```text
## case6-detail / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   0.546s, done   0.549s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   0.549s, done   0.551s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   0.551s, done   0.554s]
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  4 B  [sent   0.554s, done   5.570s]  WAITED (no reply within threshold)
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        | ERROR:  40001: could not serialize access due to concurrent update
        | LOCATION:  ExecLockRows, nodeLockRows.c:226
step  5 A  [sent   5.560s, done   5.565s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   5.565s, done   5.570s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   5.570s, done   5.573s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step  9 B  [sent   5.573s, done   5.576s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | ERROR:  25P02: current transaction is aborted, commands ignored until end of transaction block
        | LOCATION:  exec_simple_query, postgres.c:1141
step 10 B  [sent   5.576s, done   5.579s]
        | ROLLBACK;
        | ROLLBACK
step 11 A  [sent   5.579s, done   5.581s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | t
        | (2 rows)
        |
```

TiDB（REPEATABLE READ）:

```text
## case6-detail / REPEATABLE READ  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   2.488s, done   2.816s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  2 B  [sent   2.816s, done   3.116s]
        | BEGIN ISOLATION LEVEL REPEATABLE READ;
        | BEGIN
step  3 A  [sent   3.116s, done   3.456s]
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  4 B  [sent   3.456s, done   9.054s]  WAITED (no reply within threshold)
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  5 A  [sent   8.468s, done   8.734s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   8.734s, done   9.054s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   9.054s, done   9.312s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  9 B  [sent   9.312s, done   9.519s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step 10 B  [sent   9.519s, done   9.847s]
        | COMMIT;
        | ERROR:  40001: could not serialize access due to concurrent update
step 11 A  [sent   9.847s, done  10.059s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | t
        | (2 rows)
        |
```

TiDB の再現: 3回の各手順の SQL・出力・待ちの有無が一致: `results/tidb/case6-detail_RR_run1_20261203-172518.txt`、`results/tidb/case6-detail_RR_run2_20261203-172532.txt`、`results/tidb/case6-detail_RR_run3_20261203-172546.txt`

READ COMMITTED は両方とも、手順4が待った後 bob だけを返し、手順8では alice が f になっているのも見えた。このシナリオの手順9は、B が読んだ結果を見ずに bob を外す無条件の UPDATE なので、B の COMMIT が通って両方 false（当直0人）になった。この0人はシナリオの書き方による結果で、両 DB で同じ。読んだ人数で判断するアプリなら、手順4の結果（1人）を見て bob を外さない。第2ラウンドでは、読んだ結果で分岐する形に作り直す。

PostgreSQL（READ COMMITTED）:

```text
## case6-detail / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   0.595s, done   0.597s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   0.597s, done   0.600s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   0.600s, done   0.603s]
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  4 B  [sent   0.603s, done   5.613s]  WAITED (no reply within threshold)
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        |  name | on_call 
        | ------+---------
        |  bob  | t
        | (1 row)
        | 
step  5 A  [sent   5.605s, done   5.609s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   5.609s, done   5.613s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   5.613s, done   5.616s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | t
        | (2 rows)
        | 
step  9 B  [sent   5.616s, done   5.618s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step 10 B  [sent   5.618s, done   5.622s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   5.622s, done   5.625s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | f
        | (2 rows)
        |
```

TiDB（READ COMMITTED）:

```text
## case6-detail / READ COMMITTED  (wait threshold 5.0s)
## not in the brief; step numbers are harness/scenarios.py's own; times are seconds since both sessions started

step  1 A  [sent   2.316s, done   2.532s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  2 B  [sent   2.532s, done   2.756s]
        | BEGIN ISOLATION LEVEL READ COMMITTED;
        | BEGIN
step  3 A  [sent   2.756s, done   2.977s]
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        |  name  | on_call 
        | -------+---------
        |  alice | t
        |  bob   | t
        | (2 rows)
        | 
step  4 B  [sent   2.977s, done   8.436s]  WAITED (no reply within threshold)
        | SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;
        |  name | on_call 
        | ------+---------
        |  bob  | t
        | (1 row)
        | 
step  5 A  [sent   7.982s, done   8.212s]
        | UPDATE doctors SET on_call = false WHERE name = 'alice';
        | UPDATE 1
step  6 A  [sent   8.213s, done   8.436s]
        | COMMIT;
        | COMMIT
step  7 B  (record) result of step 4 is shown there
step  8 B  [sent   8.436s, done   8.746s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | t
        | (2 rows)
        | 
step  9 B  [sent   8.746s, done   9.075s]
        | UPDATE doctors SET on_call = false WHERE name = 'bob';
        | UPDATE 1
step 10 B  [sent   9.075s, done   9.394s]
        | COMMIT;
        | COMMIT
step 11 A  [sent   9.394s, done   9.719s]
        | SELECT name, on_call FROM doctors ORDER BY name;
        |  name  | on_call 
        | -------+---------
        |  alice | f
        |  bob   | f
        | (2 rows)
        |
```

### 公式ドキュメントを確認した範囲

- PostgreSQL 互換ページ（英語版・日本語版）の全節、FAQ、拡張機能ページ、クイックスタートを読み、`FOR UPDATE`、lock、40001、serialization、conflict、optimistic、pessimistic、`tidb_txn_mode` で探した（`FACTCHECK.md` 表D）
- 互換性ページは 2026-12-03 に取り直した。`FOR UPDATE`、`40001`、serialization failure は出てこない。行ロックについては、SERIALIZABLE の節に「明示的な行ロックやデータベース制約で特定の不変条件は守れるが、SSI のセマンティクスは提供しない」という趣旨の文があるだけ
- トランザクションのページ（https://docs.pingcap.com/tidbcloud/pg-transactions-copy/ ）は第2ラウンドの開始時（同日）に読んだ。分離レベル、失敗状態（ROLLBACK が要る）、SAVEPOINT、READ ONLY、シーケンス、COPY を書くが、`FOR UPDATE`、`40001`、競合、再試行、デッドロック、ロック待ちのタイムアウトは書いていない
- PostgreSQL 互換版で `SHOW tidb_txn_mode` は `42704` で通らない（環境の節）
- 参考として、MySQL 互換版 TiDB の悲観的トランザクションのページは "For `SELECT FOR UPDATE` statements, a pessimistic lock is applied on the latest version of the committed data, instead of on the modified rows." と書く（https://docs.pingcap.com/tidb/stable/pessimistic-transaction/ ）。PostgreSQL 互換版に同じ記述は無い。今回の手順4が返した値は、ロック待ちが終わった時点の最新のコミット済みの値ではなかった。ロックがどの時点のデータに掛かっているかは確かめていない

---

## 訂正の記録

第2ラウンドの開始時（2026-12-03）に、外部レビュー2本の指摘をログと公式ドキュメントで1件ずつ確かめて直した。ログ（`results/`）は変えていない。

| 箇所 | 直す前 | 直した後 | 根拠 |
|---|---|---|---|
| 最小再現の `case6-detail` の見出し | 「B がロックしていない別の行だけを書いた場合」 | 「B が、A の更新していない行だけを更新した場合」 | B の手順4の FOR UPDATE は alice と bob の両方を返している。bob も B のロックの対象 |
| 同じ節の本文 | COMMIT は alice の行の衝突で失敗していると読める | 仮説として書き、確かめていないと明記した | 競合の判定そのものは観測していない |
| 同じ節の READ COMMITTED | 両方 false になった、とだけ書いた | 手順9が読んだ結果を見ない無条件の UPDATE であることと、0人はシナリオの書き方によることを書いた | `harness/scenarios.py` の `case6_detail` の手順9 |
| Case 3 のメモ | 確かめた範囲を書いていなかった | (5) を足した | `sql/case3_check.sql` の INSERT は2件。`price_or_stock` は違反させていない。`check_constraints` の問い合わせはスキーマ全体を見る |
| 「公式記載」の列と各ケースの欄 | あり／一部／なし | 個別記載あり／一般的な記載のみ／記載なし／対象外 | 一般的な注意書きと、挙動を直接書いた記載を分けるため |
| Case 1 追加確認の公式記載 | 「範囲は強制されない」の1文のみ | 型のページの明示的キャストの文を足し、個別記載ありに直した | 型のページの「Type casts」の節 |
| Case 6・7 の公式記載 | 互換性ページ、FAQ、拡張機能ページ、クイックスタートを見た判定 | トランザクションのページも読んだうえでの判定にした。Case 6 RR は一般的な記載のみに直した | トランザクションのページ、互換性ページの「Transaction isolation」の節 |

ハーネスについての指摘（準備 SQL のエラーで止まらない、psql の終了を完了として扱う、回収のタイムアウト後も次へ進む）は、コード上はその通りだった。第1ラウンドの2セッションのログ 62 件（PostgreSQL 23、TiDB 39）を調べ、準備 SQL の ERROR、`<psql exited>`、NOT COMPLETED が1件も無いことを確かめた。このため上の結果は変わらない。ハーネスは第2ラウンドの実験の前に直す。

第4ラウンドの成果物への監査（2026-12-04）を受けて、次を直した。ログは変えていない。

| 箇所 | 直す前 | 直した後 | 根拠 |
|---|---|---|---|
| 一覧の「2 ENUM の比較演算子、MIN/MAX」の公式記載 | 一般的な記載のみ（並び順の1文。比較と MIN/MAX は書かれていない） | 個別記載あり（比較）。MIN/MAX は挙げていない | 第3ラウンドの監査の後に取った Limits and Constraints のページの "For enum types, comparison and ordering use label text rather than declaration order."。この文書の分類を、そのページに合わせて直していなかった |
| Case 2 の公式記載 | 比較演算子と MIN/MAX は一般的な記載のみ | 比較演算子は個別記載あり。引用とページの URL を足した | 同上 |
| 「公式記載」の説明 | 読んだページの一覧だけ | ENUM の行を Limits and Constraints のページに合わせて直したことを足した | 同上 |
