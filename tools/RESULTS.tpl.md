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
{{body:results/tidb/txnmode_20261203-171523.txt}}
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
| 実行日時 | PostgreSQL {{runat:results/pg17/case1_smallint_20261203-165931.txt}} / TiDB {{runat:results/tidb/case1_smallint_20261203-171556.txt}} |
| バージョン | 環境の節のとおり |
| 差分の有無 | なし |
| 公式記載 | 個別記載あり。互換性ページの「データ型」の表の `SMALLINT` / `INT2` の行: "Accepted and stored internally as a 32-bit integer. The PostgreSQL `SMALLINT` range (-32768 to 32767) is not enforced." 型のページも "stored internally as `INTEGER`. The PostgreSQL `SMALLINT` range is not enforced." と書く |
| メモ | 指示書の予想（TiDB ではどちらも INSERT が通る）と違い、TiDB も `22003` で拒否した。公式の記載と実測が合わない。式では範囲外が通る（下の追加確認） |
| 再現 | {{same:results/tidb/case1_smallint_*.txt :: 3}} |

実行した SQL（`sql/case1_smallint.sql`）:

```sql
{{sql:sql/case1_smallint.sql}}
```

PostgreSQL:

```text
{{body:results/pg17/case1_smallint_20261203-165931.txt}}
```

TiDB:

```text
{{body:results/tidb/case1_smallint_20261203-171556.txt}}
```

### 追加確認: 列に入る経路と、列を通らない式

指示書に無い確認。公式の「範囲は強制されない」がどこに当てはまるかを見るため、範囲外の値が列に届く経路を変えて試した。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL {{runat:results/pg17/probe_smallint_20261203-173036.txt}} / TiDB {{runat:results/tidb/probe_smallint_20261203-173042.txt}} |
| 差分の有無 | あり |
| 公式記載 | 個別記載あり。「範囲は強制されない」に加え、型のページの「Type casts」の節に "Explicit casts are more permissive than assignment and implicit casts. For example, explicit casts can perform some conversions that an `INSERT` or `UPDATE` assignment rejects." がある。代入が拒否して明示的キャストが通す変換がある、という一般的な書き方で、SMALLINT の範囲がその例に当たるとは書いていない。`pg_typeof` が integer を返すことは記載なし |
| メモ | 列へ入る経路（UPDATE の演算、INT 型と BIGINT 型の式、INSERT ... SELECT、文字列リテラル、COPY）は TiDB でもすべて `22003`。エラー文は一部違う（文字列リテラルと COPY は PostgreSQL が `value "32768" is out of range for type smallint`、TiDB は `smallint out of range`。BIGINT の 2147483648 は TiDB が `integer out of range`）。列を通らない `32768::smallint`、`CAST(-32769 AS smallint)`、`32767::smallint + 1::smallint` は TiDB では範囲外の値を返す |
| 再現 | {{same:results/tidb/probe_smallint_*.txt :: 3}} |

実行した SQL（`sql/probe_smallint.sql`）:

```sql
{{sql:sql/probe_smallint.sql}}
```

PostgreSQL:

```text
{{body:results/pg17/probe_smallint_20261203-173036.txt}}
```

TiDB:

```text
{{body:results/tidb/probe_smallint_20261203-173042.txt}}
```

続けて、式で作った範囲外の値の型と、それを列に入れたときを見た（同じ表 `t_smallint2` を使う）。

PostgreSQL:

```text
{{body:results/pg17/probe_smallint2_20261203-173052.txt}}
```

TiDB:

```text
{{body:results/tidb/probe_smallint2_20261203-173056.txt}}
```

TiDB の再現: {{same:results/tidb/probe_smallint2_*.txt :: 3}}

---

## Case 2: ENUM の並び順と比較

| 項目 | 内容 |
|---|---|
| ケース番号 | Case 2 |
| 実行日時 | PostgreSQL {{runat:results/pg17/case2_enum_20261203-165932.txt}} / TiDB {{runat:results/tidb/case2_enum_20261203-171601.txt}} |
| バージョン | 環境の節のとおり |
| 差分の有無 | あり |
| 公式記載 | ORDER BY は個別記載あり。「DDL とスキーマの動作」: "Enum types are supported, but enum values sort by label text rather than declaration order." 互換性ページの enum の記載はこの1文だけ。比較演算子は個別記載あり。Limits and Constraints のページ（https://docs.pingcap.com/tidbcloud/pg-limits-constraints/ 、2026-12-04 に取得）: "For enum types, comparison and ordering use label text rather than declaration order." MIN/MAX は挙げていない（結果は比較の順と合う）。`DROP TYPE IF EXISTS` の NOTICE は記載なし |
| メモ | 比較演算子と MIN/MAX も文字列順で動く。`p > 'low'` は id 3 だけ、MIN は high、MAX は medium。もう1点、TiDB は無い型への `DROP TYPE IF EXISTS priority` で NOTICE を出さない（下の追加確認） |
| 再現 | {{same:results/tidb/case2_enum_*.txt :: 3}} |

実行した SQL（`sql/case2_enum.sql`）:

```sql
{{sql:sql/case2_enum.sql}}
```

PostgreSQL:

```text
{{body:results/pg17/case2_enum_20261203-165932.txt}}
```

TiDB:

```text
{{body:results/tidb/case2_enum_20261203-171601.txt}}
```

### 追加確認: 無い型への `DROP TYPE IF EXISTS`

Case 2 の2回目以降は型が既にあるので、無い名前で別に3回実行した。

PostgreSQL:

```text
{{body:results/pg17/probe_droptype_20261203-173239.txt}}
```

TiDB:

```text
{{body:results/tidb/probe_droptype_20261203-173242.txt}}
```

TiDB の再現: {{same:results/tidb/probe_droptype_*.txt :: 3}}

---

## Case 3: CHECK 制約とメタデータ

| 項目 | 内容 |
|---|---|
| ケース番号 | Case 3 |
| 実行日時 | PostgreSQL {{runat:results/pg17/case3_check_20261203-165933.txt}} / TiDB {{runat:results/tidb/case3_check_20261203-171614.txt}} |
| バージョン | 環境の節のとおり |
| 差分の有無 | あり（制約の効き方と自動命名は同じ。メタデータとエラーの詳細欄が違う） |
| 公式記載 | 制約定義の文字列と NOT NULL の見え方は一般的な記載のみ。「System catalogs and tooling」の節に "The catalog surface is not identical to PostgreSQL." がある。エラーの詳細欄は記載なし。CHECK 制約、`pg_get_constraintdef`、`table_constraints`、`check_constraints`、`\d` を挙げた記載は無い。`pg_constraint` は外部キーの孤立制約でクエリが失敗しうるという文脈でだけ出る |
| メモ | (1) エラーに `SCHEMA NAME`、`TABLE NAME`、`CONSTRAINT NAME`、`LOCATION` の欄が付かない。(2) `pg_get_constraintdef`、`\d`、`check_clause` のどれにも `::numeric` のキャストが付かない。`pg_get_constraintdef` と `check_clause` では、PostgreSQL が付ける外側の括弧も付かない。(3) `pg_constraint` に NOT NULL の行（contype `n`、名前 `products_id_not_null`）がある。PostgreSQL 17 には無い。PostgreSQL 18 のリリースノートには NOT NULL 制約を `pg_constraint` に記録する変更がある。(4) `table_constraints` と `check_constraints` に NOT NULL の行が無い。PostgreSQL 17 は `2200_16404_1_not_null` を CHECK として出し、`check_constraints` には別表 tasks の `2200_16399_1_not_null` も出る。`'products'::regclass` と `pg_get_constraintdef` は TiDB でも通ったので、`pg_class` との JOIN への書き換えはしていない。(5) 確かめた範囲: INSERT は2件で、違反させたのは `price_positive`（id 1）と無名の `stock >= 0`（id 2）だけ。複合制約 `price_or_stock`、UPDATE での違反、NULL の扱いは試していない。`check_constraints` の問い合わせは products に絞らずスキーマ全体を見ているので、PostgreSQL の出力には別表 tasks の行が混ざる。TiDB は NOT NULL をここに出さないので、products の3行だけになった |
| 再現 | {{same:results/tidb/case3_check_*.txt :: 3}} |

実行した SQL（`sql/case3_check.sql`）:

```sql
{{sql:sql/case3_check.sql}}
```

PostgreSQL:

```text
{{body:results/pg17/case3_check_20261203-165933.txt}}
```

TiDB:

```text
{{body:results/tidb/case3_check_20261203-171614.txt}}
```

---

## Case 4: SERIALIZABLE が REPEATABLE READ に下がる

| 項目 | 内容 |
|---|---|
| ケース番号 | Case 4 |
| 実行日時 | PostgreSQL {{runat:results/pg17/case4_serializable_20261203-165934.txt}} / TiDB {{runat:results/tidb/case4_serializable_20261203-171619.txt}} |
| バージョン | 環境の節のとおり |
| 差分の有無 | あり |
| 公式記載 | 個別記載あり（REPEATABLE READ に下がることと警告）: "If you request `SERIALIZABLE` over the PostgreSQL wire protocol, the transaction is downgraded to `REPEATABLE READ` and a warning is returned." トランザクションのページも REPEATABLE READ に下がることを書く（警告には触れない）。警告の文言、出る文、`SET SESSION CHARACTERISTICS` での扱いは記載なし |
| メモ | 警告は `BEGIN ISOLATION LEVEL SERIALIZABLE` と `SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL SERIALIZABLE` の両方で出る。SET の後の `BEGIN` では出ない。`default_transaction_isolation` も `repeatable read` になる |
| 再現 | {{same:results/tidb/case4_serializable_*.txt :: 3}} |

実行した SQL（`sql/case4_serializable.sql`）:

```sql
{{sql:sql/case4_serializable.sql}}
```

PostgreSQL:

```text
{{body:results/pg17/case4_serializable_20261203-165934.txt}}
```

TiDB:

```text
{{body:results/tidb/case4_serializable_20261203-171619.txt}}
```

---

## Case 5: Write Skew

準備（各回の前に実行。下は TiDB の1回目の出力）:

```text
{{prep:results/tidb/case5_S_run1_20261203-171638.txt}}
```

### 5-a / 5-c: SERIALIZABLE

| 項目 | 内容 |
|---|---|
| ケース番号 | 5-a（PostgreSQL）、5-c（TiDB） |
| 実行日時 | PostgreSQL {{runat:results/pg17/case5_S_run1_20261203-170029.txt}} / TiDB {{runat:results/tidb/case5_S_run1_20261203-171638.txt}} |
| 差分の有無 | あり |
| 公式記載 | 個別記載あり。SSI は提供されず、SERIALIZABLE は REPEATABLE READ に下げられると書かれている。Write Skew の語と、それが起きることの明記は無い |
| メモ | TiDB は各 BEGIN で警告を出し、両方コミットされて当直が0人になった。PostgreSQL は B の COMMIT が `40001` |
| 再現 | {{same:results/tidb/case5_S_run*.json :: 3}} |

PostgreSQL:

```text
{{steps:results/pg17/case5_S_run1_20261203-170029.txt}}
```

TiDB:

```text
{{steps:results/tidb/case5_S_run1_20261203-171638.txt}}
```

### 5-b / 5-d: REPEATABLE READ

| 項目 | 内容 |
|---|---|
| ケース番号 | 5-b（PostgreSQL）、5-d（TiDB） |
| 実行日時 | PostgreSQL {{runat:results/pg17/case5_RR_run1_20261203-170032.txt}} / TiDB {{runat:results/tidb/case5_RR_run1_20261203-171710.txt}} |
| 差分の有無 | なし（両方コミット、当直0人） |
| 公式記載 | 対象外 |
| メモ | なし |
| 再現 | {{same:results/tidb/case5_RR_run*.json :: 3}} |

PostgreSQL:

```text
{{steps:results/pg17/case5_RR_run1_20261203-170032.txt}}
```

TiDB:

```text
{{steps:results/tidb/case5_RR_run1_20261203-171710.txt}}
```

---

## Case 6: `SELECT ... FOR UPDATE`

準備は Case 5 と同じ。

### 6-a / 6-c: REPEATABLE READ

| 項目 | 内容 |
|---|---|
| ケース番号 | 6-a（PostgreSQL）、6-c（TiDB） |
| 実行日時 | PostgreSQL {{runat:results/pg17/case6_RR_run1_20261203-170039.txt}} / TiDB {{runat:results/tidb/case6_RR_run1_20261203-171741.txt}} |
| 差分の有無 | あり |
| 公式記載 | 一般的な記載のみ。互換性ページの「Transaction isolation」の節に "Explicit row locking or database constraints can protect specific invariants, but they do not provide PostgreSQL Serializable Snapshot Isolation (SSI) semantics." がある。`FOR UPDATE` の語、ロック待ちの後に何を返すか、どこで `40001` になるかは、互換性ページ、トランザクションのページ、FAQ、拡張機能ページ、クイックスタートのどこにも書かれていない |
| メモ | PostgreSQL の `40001` とも、指示書が MySQL 互換版をもとに予想した「最新データを読んで bob だけ返す」とも違った。TiDB の手順4は A の COMMIT まで待たされた後、エラーなしで alice と bob の2行を返した。alice は A が on_call を false にしてコミットした行。最小再現の節で詳しく見た |
| 再現 | {{same:results/tidb/case6_RR_run*.json :: 3}} |

PostgreSQL:

```text
{{steps:results/pg17/case6_RR_run1_20261203-170039.txt}}
```

TiDB:

```text
{{steps:results/tidb/case6_RR_run1_20261203-171741.txt}}
```

### 6-b / 6-d: READ COMMITTED

| 項目 | 内容 |
|---|---|
| ケース番号 | 6-b（PostgreSQL）、6-d（TiDB） |
| 実行日時 | PostgreSQL {{runat:results/pg17/case6_RC_run1_20261203-170046.txt}} / TiDB {{runat:results/tidb/case6_RC_run1_20261203-171821.txt}} |
| 差分の有無 | なし（手順4は待たされた後、bob の1行） |
| 公式記載 | 対象外 |
| メモ | なし |
| 再現 | {{same:results/tidb/case6_RC_run*.json :: 3}} |

PostgreSQL:

```text
{{steps:results/pg17/case6_RC_run1_20261203-170046.txt}}
```

TiDB:

```text
{{steps:results/tidb/case6_RC_run1_20261203-171821.txt}}
```

---

## Case 7: 同じ行の同時更新

準備（各回の前に実行。下は TiDB の1回目の出力）:

```text
{{prep:results/tidb/case7-1_RR_run1_20261203-171901.txt}}
```

手順8は、手順6の結果を記録した後、手順6にエラーが無ければ `COMMIT;`、あれば `ROLLBACK;` を送る。

### 7-a / 7-c: REPEATABLE READ

| 項目 | 内容 |
|---|---|
| ケース番号 | 7-a（PostgreSQL）、7-c（TiDB） |
| 実行日時 | 7-1: PostgreSQL {{runat:results/pg17/case7-1_RR_run1_20261203-170054.txt}} / TiDB {{runat:results/tidb/case7-1_RR_run1_20261203-171901.txt}}。7-2: PostgreSQL {{runat:results/pg17/case7-2_RR_run1_20261203-170109.txt}} / TiDB {{runat:results/tidb/case7-2_RR_run1_20261203-172023.txt}} |
| 差分の有無 | あり（最終値は同じ 90。エラーの出る文が違う） |
| 公式記載 | 記載なし。`40001`、競合、再試行、同時更新の挙動は、互換性ページにもトランザクションのページにも書かれていない |
| メモ | SQLSTATE は両方 `40001`、文言も同じ `could not serialize access due to concurrent update`。PostgreSQL は手順6の UPDATE で返し、TiDB は手順6を `UPDATE 1` で通して手順8の COMMIT で返す。B の更新は COMMIT の失敗で反映されず、Lost Update は起きなかった |
| 再現 | 7-1: {{same:results/tidb/case7-1_RR_run*.json :: 3}}。7-2: {{same:results/tidb/case7-2_RR_run*.json :: 3}} |

7-1 PostgreSQL:

```text
{{steps:results/pg17/case7-1_RR_run1_20261203-170054.txt}}
```

7-1 TiDB:

```text
{{steps:results/tidb/case7-1_RR_run1_20261203-171901.txt}}
```

7-2 PostgreSQL:

```text
{{steps:results/pg17/case7-2_RR_run1_20261203-170109.txt}}
```

7-2 TiDB:

```text
{{steps:results/tidb/case7-2_RR_run1_20261203-172023.txt}}
```

### 7-b / 7-d: READ COMMITTED

| 項目 | 内容 |
|---|---|
| ケース番号 | 7-b（PostgreSQL）、7-d（TiDB） |
| 実行日時 | 7-1: PostgreSQL {{runat:results/pg17/case7-1_RC_run1_20261203-170101.txt}} / TiDB {{runat:results/tidb/case7-1_RC_run1_20261203-171942.txt}}。7-2: PostgreSQL {{runat:results/pg17/case7-2_RC_run1_20261203-170116.txt}} / TiDB {{runat:results/tidb/case7-2_RC_run1_20261203-172104.txt}} |
| 差分の有無 | なし（7-1 は 80、7-2 は 70） |
| 公式記載 | 対象外 |
| メモ | なし |
| 再現 | 7-1: {{same:results/tidb/case7-1_RC_run*.json :: 3}}。7-2: {{same:results/tidb/case7-2_RC_run*.json :: 3}} |

7-1 PostgreSQL:

```text
{{steps:results/pg17/case7-1_RC_run1_20261203-170101.txt}}
```

7-1 TiDB:

```text
{{steps:results/tidb/case7-1_RC_run1_20261203-171942.txt}}
```

7-2 PostgreSQL:

```text
{{steps:results/pg17/case7-2_RC_run1_20261203-170116.txt}}
```

7-2 TiDB:

```text
{{steps:results/tidb/case7-2_RC_run1_20261203-172104.txt}}
```

---

## Case 8: JDBC で SERIALIZABLE を指定したときの警告

| 項目 | 内容 |
|---|---|
| ケース番号 | Case 8 |
| 実行日時 | PostgreSQL {{runat:results/pg17/case8_isowarn_20261203-171248.txt}} / TiDB {{runat:results/tidb/case8_isowarn_20261203-172206.txt}} |
| ドライバ | pgJDBC 42.7.15（`java/lib/postgresql-42.7.15.jar`）、OpenJDK 21.0.13.1 |
| 差分の有無 | あり |
| 公式記載 | 個別記載あり（警告が返る）。JDBC、`SQLWarning` の記載は無い |
| メモ | 警告は `setTransactionIsolation` の直後に Connection に載る。Statement には載らない。`SHOW transaction_isolation` と `getTransactionIsolation()` はどちらも REPEATABLE READ を返し、ドライバの値は SERIALIZABLE のまま残らない。アプリが `getWarnings()` か `getTransactionIsolation()` を見れば分離レベルが下がったことに気づける |
| 再現 | {{same:results/tidb/case8_isowarn_*.txt :: 3}} |

実行したコード: `java/IsoWarn.java`（指示書のまま）

```java
{{sql:java/IsoWarn.java}}
```

PostgreSQL:

```text
{{body:results/pg17/case8_isowarn_20261203-171248.txt}}
```

TiDB:

```text
{{body:results/tidb/case8_isowarn_20261203-172206.txt}}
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

TiDB の再現: {{same:results/tidb/mr-forupdate_RR_run*.json :: 3}}

PostgreSQL の再現: {{same:results/pg17/mr-forupdate_RR_run*.json :: 3}}

PostgreSQL（REPEATABLE READ）:

```text
{{steps:results/pg17/mr-forupdate_RR_run1_20261203-172427.txt}}
```

TiDB（REPEATABLE READ）:

```text
{{steps:results/tidb/mr-forupdate_RR_run1_20261203-172641.txt}}
```

PostgreSQL（READ COMMITTED）:

```text
{{steps:results/pg17/mr-forupdate_RC_run1_20261203-172449.txt}}
```

TiDB（READ COMMITTED）:

```text
{{steps:results/tidb/mr-forupdate_RC_run1_20261203-172722.txt}}
```

TiDB（READ COMMITTED）の再現: {{same:results/tidb/mr-forupdate_RC_run*.json :: 3}}

### B が何も書かずに COMMIT した場合（`mr-forupdate-nowrite`）

手順1〜6は上と同じで、B は手順4の後すぐ COMMIT する。TiDB では、書き込みが無くても COMMIT が `40001` になった。

PostgreSQL:

```text
{{steps:results/pg17/mr-forupdate-nowrite_RR_run1_20261203-172834.txt}}
```

TiDB:

```text
{{steps:results/tidb/mr-forupdate-nowrite_RR_run1_20261203-172902.txt}}
```

TiDB の再現: {{same:results/tidb/mr-forupdate-nowrite_RR_run*.json :: 3}}

### Case 6 の形で、B が、A の更新していない行だけを更新した場合（`case6-detail`）

Case 6 の手順に、on_call の表示、ロックなしの再読込、bob を外す UPDATE、COMMIT を足した。TiDB の B は手順4と手順8で alice、bob とも on_call = t と読み、手順9の bob の UPDATE も通るが、手順10の COMMIT が `40001` になる。最終状態は alice f、bob t で、当直は1人残った。

B が更新したのは、A が更新していない bob の行だけだった。ただし B の手順4の FOR UPDATE は alice と bob の両方を返しているので、bob も B のロックの対象に入っている。COMMIT が何との競合で失敗したのかは、エラー文からは分からない。「B がロックした alice の行が A の更新と競合した」は仮説で、確かめていない。第2ラウンドの対照実験で切り分ける。

PostgreSQL（REPEATABLE READ）:

```text
{{steps:results/pg17/case6-detail_RR_run1_20261203-172344.txt}}
```

TiDB（REPEATABLE READ）:

```text
{{steps:results/tidb/case6-detail_RR_run1_20261203-172518.txt}}
```

TiDB の再現: {{same:results/tidb/case6-detail_RR_run*.json :: 3}}

READ COMMITTED は両方とも、手順4が待った後 bob だけを返し、手順8では alice が f になっているのも見えた。このシナリオの手順9は、B が読んだ結果を見ずに bob を外す無条件の UPDATE なので、B の COMMIT が通って両方 false（当直0人）になった。この0人はシナリオの書き方による結果で、両 DB で同じ。読んだ人数で判断するアプリなら、手順4の結果（1人）を見て bob を外さない。第2ラウンドでは、読んだ結果で分岐する形に作り直す。

PostgreSQL（READ COMMITTED）:

```text
{{steps:results/pg17/case6-detail_RC_run1_20261203-172406.txt}}
```

TiDB（READ COMMITTED）:

```text
{{steps:results/tidb/case6-detail_RC_run1_20261203-172600.txt}}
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
