# 検証結果（第2ラウンド）: PostgreSQL 17.12・18.7 と PostgreSQL 互換 TiDB Cloud Starter

[English](ROUND2-RESULTS.md) | **日本語**

第2ラウンドの指示書に沿って実行した実験の記録。形式は第1ラウンドの [RESULTS.md](RESULTS.ja.md) と同じで、ログの抜粋はすべて `results/` のファイルから機械的に埋め込んでいる。「3回一致」と「PostgreSQL 17 と一致」の判定も、生成のときに機械で照合した。ログの本数（TiDB は3本）と、ログの末尾の終了コード（失敗することを確かめる実験はその値、ほかは0）も照合する。どれかが成り立たなければ生成が止まるので、この文書に一致と書いてある箇所は照合を通っている。

差分の一覧と危険度は [FINDINGS.md](FINDINGS.ja.md)、アプリから見た影響は [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.ja.md)、公式ドキュメントとの照合は [FACTCHECK.md](FACTCHECK.md) の表F、計画は [PLAN.md](PLAN.md) にある。

第2ラウンド、第3ラウンド、第4ラウンドの成果物への監査（どれも 2026-12-04）を受けて、この文書の一部を直して生成し直した。直した箇所は末尾の「訂正の記録」にある。監査を受けて足した実測は [ROUND3-RESULTS.md](ROUND3-RESULTS.ja.md) と [ROUND4-RESULTS.md](ROUND4-RESULTS.ja.md) にあり、記事と報告に使う主な主張（No. 2、11、12、シナリオ1・3）の期待値（SQLSTATE、行、コマンドタグ、最終状態）も、そこで生成のときに機械で確かめている。

## 環境

| 項目 | PostgreSQL 17 | PostgreSQL 18 | TiDB |
|---|---|---|---|
| `SELECT version()` | `PostgreSQL 17.12 (Debian 17.12-1.pgdg13+1) ...` | `PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5) ...` | `PostgreSQL 17.0 (TiDB Cloud Starter with PostgreSQL compatibility. 20261201-0dbe462)` |
| `server_version_num` | 170012 | 180007 | 170000 |
| 置き場所 | Docker の `postgres:17.12`（ローカル） | Docker の `postgres:18.7`（`postgres@sha256:64c8b0d31e4ab6ea665e8426ea406a94bf52de3c05b3a4a8bf713704eefa9328`、ローカル） | TiDB Cloud Starter（PostgreSQL Compatible）、us-east-1。TLS は `sslmode=verify-full` |
| 回数 | 1回 | 1回 | 3回 |

- 各ログの先頭に、そのときの `server_version_num` と `version()` を記録した。TiDB のビルドは、第2ラウンドのすべてのログで `20261201-0dbe462` だった
- psql と pg_dump は `postgres:17.12` イメージのもの。2セッションの実験は psql を2つ（または3つ）立て、1文ずつ送った。5秒以内に返らない文は「WAITED」と記録して次の手順へ進み、結果は後で回収した
- Java は `eclipse-temurin:21-jdk`（OpenJDK 21.0.13.1）と pgJDBC 42.7.15。アプリは Spring Boot 4.2.0、Hibernate 7.4.15、Flyway 12.11.0
- TiDB のログでは、接続先のホスト名・ユーザー名・パスワードと IPv4 形式の文字列を `<redacted>` / `<ip>` に置き換えている。Spring のログの `Java <ip>` は、JDK のバージョン `21.0.13.1` に伏せ字が掛かったもの。監査を受けて伏せ字の規則を直したが、既存のログは書き換えていない

PostgreSQL 18.7 の環境（`results/pg18/env_20261203-181402.txt`）:

```text
{{body:results/pg18/env_20261203-181402.txt}}
```

## 一覧

| 区分 | 実験 | PostgreSQL 17 と TiDB の差分 | FINDINGS |
|---|---|---|---|
| P0-1 | 第1ラウンドの Case を PostgreSQL 18.7 で | PostgreSQL 18 は Case 3 のカタログの行だけ 17 と違う。ほかは 17 と同じ | No. 25、31 |
| P0-2 | エラーの全欄（23505、23503、23502、23514、22001、22003、55P03、40001、40P01） | テーブル制約の違反で SCHEMA、TABLE、COLUMN、CONSTRAINT の欄が空。LOCATION の欄が無い。一部の DETAIL が無い。40001 は COMMIT で出る。40P01 を受けるセッションが違う | No. 12、16、34、35、37 |
| P0-3 | COMMIT の前にアプリに見えるもの | REPEATABLE READ で、UPDATE と `FOR UPDATE` が古い値を返して成功し、COMMIT で 40001 | No. 11、12 |
| 3.2 | 対照実験、ロックの種類、業務の形 | REPEATABLE READ で、ロックを取る読み取りと UPDATE がスナップショットの値で成功し、ON CONFLICT DO UPDATE はコミット済みの行の値で成功し、どれも COMMIT で 40001。PostgreSQL では成功する組み合わせが TiDB で失敗するものがある。`FOR KEY SHARE` が非キー列の更新を待つ。READ COMMITTED は `FOR KEY SHARE` 以外は同じ | No. 10〜14 |
| 3.2 | 並列実験 | 自動コミットと READ COMMITTED は同じ。REPEATABLE READ は 40001 が COMMIT で出る。最終値は成功件数と一致。回数は PostgreSQL と比べる数字ではない（並列実験の節） | No. 12 |
| 5.1 | トランザクション中のエラー | 失敗状態、SAVEPOINT、JDBC の commit() は同じ。トランザクション外の COMMIT で WARNING が出ない | No. 38 |
| 5.2 | 受け付けても指定どおりに動かない DDL | DEFERRABLE UNIQUE が、文の終わりや COMMIT まで検査を遅らせない。EXCLUDE と OVERRIDING SYSTEM VALUE が構文エラー。遅延外部キーと文単位トリガーは PostgreSQL と同じ（公式の記載とは違う）。行レベルセキュリティは PostgreSQL と同じ結果 | No. 17、22、23、33、34、40 |
| ② | Spring Boot のアプリ | 設定なしでは Flyway が止まる。COMMIT 時の 40001 が DataSourceTransactionManager で再試行されない。pgJDBC の制約名が null | No. 15、16、21 |
| P1 | ENUM、型、数値、日時、識別子、セッション、メタデータ、JDBC、pg_dump、採番、アドバイザリーロック | オフセットの無い日時を UTC として読み、timestamptz の文字列化も UTC でオフセット無し。JDBC の接続のセッションが UTC。NUMERIC は有効桁が約29桁で、超えると丸めるか `22P02`。ENUM の比較と関数、`to_char` の日時の書式、`to_date`、CHAR の空白、照合順序 `C`、既定のタイムアウト、JDBC の `getPrimaryKeys` などが違う。アドバイザリーロック、LISTEN／NOTIFY（同じセッション）、採番（2セッション・少数回の範囲）、`lock_timeout`、pg_dump で取ったダンプの PostgreSQL への復元、`ddl-auto=validate` は同じ | No. 2〜9、18〜20、24、26〜30、35、41〜44 |
| 段階5 | 第1ラウンドの Case 1〜7 の再実行 | 第1ラウンドと同じ。Case 3 は、残したテーブルの CHECK 制約の分だけ `check_constraints` の行が増えた | なし |

---

## P0-1: 第1ラウンドの Case を PostgreSQL 18.7 で

第1ラウンドの Case 1〜8 と追加確認を、PostgreSQL 18.7 で実行した。PostgreSQL 17.12 の出力と、LOCATION の行（ソースの行番号がバージョンで違う）を除いて照合した。違ったのは Case 3 だけ。

| Case | PostgreSQL 17 のログ | PostgreSQL 18 のログ | PostgreSQL 17 と 18 |
|---|---|---|---|
| `case1_smallint` | [case1_smallint_20261203-165931.txt](results/pg17/case1_smallint_20261203-165931.txt) | [case1_smallint_20261203-181404.txt](results/pg18/case1_smallint_20261203-181404.txt) | {{eq:results/pg17/case1_smallint_20261203-165931.txt|results/pg18/case1_smallint_20261203-181404.txt}} |
| `probe_smallint` | [probe_smallint_20261203-173036.txt](results/pg17/probe_smallint_20261203-173036.txt) | [probe_smallint_20261203-181406.txt](results/pg18/probe_smallint_20261203-181406.txt) | {{eq:results/pg17/probe_smallint_20261203-173036.txt|results/pg18/probe_smallint_20261203-181406.txt}} |
| `probe_smallint2` | [probe_smallint2_20261203-173052.txt](results/pg17/probe_smallint2_20261203-173052.txt) | [probe_smallint2_20261203-181407.txt](results/pg18/probe_smallint2_20261203-181407.txt) | {{eq:results/pg17/probe_smallint2_20261203-173052.txt|results/pg18/probe_smallint2_20261203-181407.txt}} |
| `case2_enum` | [case2_enum_20261203-165932.txt](results/pg17/case2_enum_20261203-165932.txt) | [case2_enum_20261203-181409.txt](results/pg18/case2_enum_20261203-181409.txt) | {{eq:results/pg17/case2_enum_20261203-165932.txt|results/pg18/case2_enum_20261203-181409.txt}} |
| `probe_droptype` | [probe_droptype_20261203-173239.txt](results/pg17/probe_droptype_20261203-173239.txt) | [probe_droptype_20261203-181411.txt](results/pg18/probe_droptype_20261203-181411.txt) | {{eq:results/pg17/probe_droptype_20261203-173239.txt|results/pg18/probe_droptype_20261203-181411.txt}} |
| `case4_serializable` | [case4_serializable_20261203-165934.txt](results/pg17/case4_serializable_20261203-165934.txt) | [case4_serializable_20261203-181415.txt](results/pg18/case4_serializable_20261203-181415.txt) | {{eq:results/pg17/case4_serializable_20261203-165934.txt|results/pg18/case4_serializable_20261203-181415.txt}} |
| `case8_isowarn` | [case8_isowarn_20261203-171248.txt](results/pg17/case8_isowarn_20261203-171248.txt) | [case8_isowarn_20261203-181552.txt](results/pg18/case8_isowarn_20261203-181552.txt) | {{eqj:results/pg17/case8_isowarn_20261203-171248.txt|results/pg18/case8_isowarn_20261203-181552.txt}} |
| `case5_S` | [case5_S_run1_20261203-170029.txt](results/pg17/case5_S_run1_20261203-170029.txt) | [case5_S_run1_20261203-181417.txt](results/pg18/case5_S_run1_20261203-181417.txt) | {{eq:results/pg17/case5_S_run1_20261203-170029.json|results/pg18/case5_S_run1_20261203-181417.json}} |
| `case5_RR` | [case5_RR_run1_20261203-170032.txt](results/pg17/case5_RR_run1_20261203-170032.txt) | [case5_RR_run1_20261203-181420.txt](results/pg18/case5_RR_run1_20261203-181420.txt) | {{eq:results/pg17/case5_RR_run1_20261203-170032.json|results/pg18/case5_RR_run1_20261203-181420.json}} |
| `case6_RR` | [case6_RR_run1_20261203-170039.txt](results/pg17/case6_RR_run1_20261203-170039.txt) | [case6_RR_run1_20261203-181428.txt](results/pg18/case6_RR_run1_20261203-181428.txt) | {{eq:results/pg17/case6_RR_run1_20261203-170039.json|results/pg18/case6_RR_run1_20261203-181428.json}} |
| `case6_RC` | [case6_RC_run1_20261203-170046.txt](results/pg17/case6_RC_run1_20261203-170046.txt) | [case6_RC_run1_20261203-181436.txt](results/pg18/case6_RC_run1_20261203-181436.txt) | {{eq:results/pg17/case6_RC_run1_20261203-170046.json|results/pg18/case6_RC_run1_20261203-181436.json}} |
| `case7-1_RR` | [case7-1_RR_run1_20261203-170054.txt](results/pg17/case7-1_RR_run1_20261203-170054.txt) | [case7-1_RR_run1_20261203-181444.txt](results/pg18/case7-1_RR_run1_20261203-181444.txt) | {{eq:results/pg17/case7-1_RR_run1_20261203-170054.json|results/pg18/case7-1_RR_run1_20261203-181444.json}} |
| `case7-1_RC` | [case7-1_RC_run1_20261203-170101.txt](results/pg17/case7-1_RC_run1_20261203-170101.txt) | [case7-1_RC_run1_20261203-181452.txt](results/pg18/case7-1_RC_run1_20261203-181452.txt) | {{eq:results/pg17/case7-1_RC_run1_20261203-170101.json|results/pg18/case7-1_RC_run1_20261203-181452.json}} |
| `case7-2_RR` | [case7-2_RR_run1_20261203-170109.txt](results/pg17/case7-2_RR_run1_20261203-170109.txt) | [case7-2_RR_run1_20261203-181501.txt](results/pg18/case7-2_RR_run1_20261203-181501.txt) | {{eq:results/pg17/case7-2_RR_run1_20261203-170109.json|results/pg18/case7-2_RR_run1_20261203-181501.json}} |
| `case7-2_RC` | [case7-2_RC_run1_20261203-170116.txt](results/pg17/case7-2_RC_run1_20261203-170116.txt) | [case7-2_RC_run1_20261203-181509.txt](results/pg18/case7-2_RC_run1_20261203-181509.txt) | {{eq:results/pg17/case7-2_RC_run1_20261203-170116.json|results/pg18/case7-2_RC_run1_20261203-181509.json}} |
| `case6-detail_RR` | [case6-detail_RR_run1_20261203-172344.txt](results/pg17/case6-detail_RR_run1_20261203-172344.txt) | [case6-detail_RR_run1_20261203-181517.txt](results/pg18/case6-detail_RR_run1_20261203-181517.txt) | {{eq:results/pg17/case6-detail_RR_run1_20261203-172344.json|results/pg18/case6-detail_RR_run1_20261203-181517.json}} |
| `case6-detail_RC` | [case6-detail_RC_run1_20261203-172406.txt](results/pg17/case6-detail_RC_run1_20261203-172406.txt) | [case6-detail_RC_run1_20261203-181525.txt](results/pg18/case6-detail_RC_run1_20261203-181525.txt) | {{eq:results/pg17/case6-detail_RC_run1_20261203-172406.json|results/pg18/case6-detail_RC_run1_20261203-181525.json}} |
| `mr-forupdate_RR` | [mr-forupdate_RR_run1_20261203-172427.txt](results/pg17/mr-forupdate_RR_run1_20261203-172427.txt) | [mr-forupdate_RR_run1_20261203-181533.txt](results/pg18/mr-forupdate_RR_run1_20261203-181533.txt) | {{eq:results/pg17/mr-forupdate_RR_run1_20261203-172427.json|results/pg18/mr-forupdate_RR_run1_20261203-181533.json}} |
| `mr-forupdate_RC` | [mr-forupdate_RC_run1_20261203-172449.txt](results/pg17/mr-forupdate_RC_run1_20261203-172449.txt) | [mr-forupdate_RC_run1_20261203-181541.txt](results/pg18/mr-forupdate_RC_run1_20261203-181541.txt) | {{eq:results/pg17/mr-forupdate_RC_run1_20261203-172449.json|results/pg18/mr-forupdate_RC_run1_20261203-181541.json}} |
| `mr-forupdate-nowrite_RR` | [mr-forupdate-nowrite_RR_run1_20261203-172834.txt](results/pg17/mr-forupdate-nowrite_RR_run1_20261203-172834.txt) | [mr-forupdate-nowrite_RR_run1_20261203-181549.txt](results/pg18/mr-forupdate-nowrite_RR_run1_20261203-181549.txt) | {{eq:results/pg17/mr-forupdate-nowrite_RR_run1_20261203-172834.json|results/pg18/mr-forupdate-nowrite_RR_run1_20261203-181549.json}} |
| `case3_check` | [case3_check_20261203-165933.txt](results/pg17/case3_check_20261203-165933.txt) | [case3_check_20261203-181413.txt](results/pg18/case3_check_20261203-181413.txt) | 違う（下） |

Case 3 では、PostgreSQL 18 が NOT NULL を制約として記録する。`pg_constraint` に `products_id_not_null`（contype `n`、定義 `NOT NULL id`）の行が増え、`information_schema` の NOT NULL の行の名前が `2200_..._not_null` から `products_id_not_null` の形に変わる。TiDB は `pg_constraint` に同じ名前の行（定義は `NOT NULL`）を持つが、`information_schema` には NOT NULL の行を出さない。TiDB の Case 3 の出力は [RESULTS.md](RESULTS.ja.md) の Case 3 にある。

PostgreSQL 18.7（[case3_check_20261203-181413.txt](results/pg18/case3_check_20261203-181413.txt)）:

```text
{{body:results/pg18/case3_check_20261203-181413.txt}}
```

---

## P0-2: エラーの全欄

### `java/ErrFields.java`

アプリが分岐に使う SQLSTATE ごとに、pgJDBC の `getServerErrorMessage()` の全項目を出した。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/errfields_20261203-181824.txt}} / PostgreSQL 18 {{runat:results/pg18/errfields_20261203-181830.txt}} / TiDB {{runat:results/tidb/errfields_20261203-181908.txt}} |
| 実行したもの | [java/ErrFields.java](java/ErrFields.java) |
| TiDB の再現 | {{same:results/tidb/errfields_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 との違いは、ソースの行番号と関数名（NOT NULL の違反で `ExecConstraints` が `ReportNotNullViolationError` になる）、デッドロックの DETAIL のプロセス番号とトランザクション番号だけ（照合はしていない。目で見た）。ログは [errfields_20261203-181830.txt](results/pg18/errfields_20261203-181830.txt) |

PostgreSQL 17（[errfields_20261203-181824.txt](results/pg17/errfields_20261203-181824.txt)）:

```text
{{body:results/pg17/errfields_20261203-181824.txt}}
```

TiDB（[errfields_20261203-181908.txt](results/tidb/errfields_20261203-181908.txt)）:

```text
{{body:results/tidb/errfields_20261203-181908.txt}}
```

---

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

---

## 3.2: 並列実験（8セッション × 100回）

`java/Parallel.java` で、8つのセッションがそれぞれ100回、同じ行を更新した。回数は毎回変わるので、3回の一致は比べていない。比べたのは結果の種類（どの文でどのエラーが出たか）と、最終値の検算。表の「検算」は、最終値が成功件数から計算した値と合うか。

回数は、成功率や衝突率として PostgreSQL と比べる数字ではない。PostgreSQL はローカルの Docker、TiDB は us-east-1 にあり、1文の往復時間が桁違いなので、同じ時間に重なるトランザクションの数が違う。2セッションの実験のログで、待たなかった文の送信から完了までの中央値は、PostgreSQL 17 が 0.003 秒（763文）、TiDB が 0.236 秒（1982文）。

#### `counter`

自動コミットで `UPDATE r2_par SET n = n + 1 WHERE id = 1`（シナリオ13）。

{{par:results/pg17/r2_par_counter_20261203-215819.txt,results/pg18/r2_par_counter_20261203-215901.txt,results/tidb/r2_par_counter_20261203-220037.txt,results/tidb/r2_par_counter_20261203-224933.txt,results/tidb/r2_par_counter_20261203-230510.txt}}

#### `counter-rc`

READ COMMITTED のトランザクションで同じ UPDATE。

{{par:results/pg17/r2_par_counter-rc_20261203-215824.txt,results/pg18/r2_par_counter-rc_20261203-215907.txt,results/tidb/r2_par_counter-rc_20261203-220528.txt,results/tidb/r2_par_counter-rc_20261203-225231.txt,results/tidb/r2_par_counter-rc_20261203-230807.txt}}

#### `counter-rr`

REPEATABLE READ のトランザクションで、SELECT の後に同じ UPDATE。PostgreSQL は UPDATE で、TiDB は COMMIT で 40001。

{{par:results/pg17/r2_par_counter-rr_20261203-215829.txt,results/pg18/r2_par_counter-rr_20261203-215912.txt,results/tidb/r2_par_counter-rr_20261203-221008.txt,results/tidb/r2_par_counter-rr_20261203-225526.txt,results/tidb/r2_par_counter-rr_20261203-231102.txt}}

#### `lost-update`

READ COMMITTED で値を読み、アプリで1を足して書き戻す。両方とも更新が失われる（PostgreSQL でも起きることで、差分ではない）。

{{par:results/pg17/r2_par_lost-update_20261203-215835.txt,results/pg18/r2_par_lost-update_20261203-215917.txt,results/tidb/r2_par_lost-update_20261203-223429.txt,results/tidb/r2_par_lost-update_20261203-225828.txt,results/tidb/r2_par_lost-update_20261203-231403.txt}}

#### `stock`

自動コミットで `UPDATE r2_par SET n = n - 1 WHERE id = 1 AND n > 0`（在庫 400）。

{{par:results/pg17/r2_par_stock_20261203-215840.txt,results/pg18/r2_par_stock_20261203-215922.txt,results/tidb/r2_par_stock_20261203-224826.txt,results/tidb/r2_par_stock_20261203-225901.txt,results/tidb/r2_par_stock_20261203-231435.txt}}

#### `stock-rc`

READ COMMITTED のトランザクションで同じ UPDATE。

{{par:results/pg17/r2_par_stock-rc_20261203-215845.txt,results/pg18/r2_par_stock-rc_20261203-215928.txt,results/tidb/r2_par_stock-rc_20261203-223722.txt,results/tidb/r2_par_stock-rc_20261203-230108.txt,results/tidb/r2_par_stock-rc_20261203-231642.txt}}

#### `stock-rr`

REPEATABLE READ のトランザクションで同じ UPDATE（シナリオ1）。PostgreSQL は UPDATE で、TiDB は `UPDATE 1` の後の COMMIT で 40001。

{{par:results/pg17/r2_par_stock-rr_20261203-215850.txt,results/pg18/r2_par_stock-rr_20261203-215933.txt,results/tidb/r2_par_stock-rr_20261203-224016.txt,results/tidb/r2_par_stock-rr_20261203-230404.txt,results/tidb/r2_par_stock-rr_20261203-231937.txt}}

#### `upsert`

自動コミットで `INSERT ... ON CONFLICT (k) DO UPDATE SET n = r2_par_kv.n + 1`。キーは5つ。

{{par:results/pg17/r2_par_upsert_20261203-215855.txt,results/pg18/r2_par_upsert_20261203-215937.txt,results/tidb/r2_par_upsert_20261203-224900.txt,results/tidb/r2_par_upsert_20261203-230437.txt,results/tidb/r2_par_upsert_20261203-232010.txt}}

TiDB の `stock` の1回目は、途中で接続が切れた（2026-12-03 22:34〜22:35 JST。`08003` が 223 回、`08006` が 8 回、最後の検算の接続で `UnknownHostException`）。指示書の止まる条件（サービスが不安定）に当たるので、そこで止めて依頼者に報告し、再開の指示を受けてから取り直した。切れた回のログは [r2_par_stock_20261203-223512.txt](results/tidb/r2_par_stock_20261203-223512.txt) に残し、上の表には入れていない。

---

## 5.1: トランザクション中のエラー

### SQL（`sql/r2_txerror.sql`）

トランザクションの中で文がエラーになった後の扱い（失敗状態、COMMIT、SAVEPOINT、READ ONLY）。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_txerror_20261203-183445.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_txerror_20261203-183553.txt}} / TiDB {{runat:results/tidb/r2_txerror_20261203-214918.txt}} |
| 実行したもの | [sql/r2_txerror.sql](sql/r2_txerror.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_txerror_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_txerror_20261203-183445.txt|results/pg18/r2_txerror_20261203-183553.txt}}。ログは [r2_txerror_20261203-183553.txt](results/pg18/r2_txerror_20261203-183553.txt) |

PostgreSQL 17（[r2_txerror_20261203-183445.txt](results/pg17/r2_txerror_20261203-183445.txt)）:

```text
{{body:results/pg17/r2_txerror_20261203-183445.txt}}
```

TiDB（[r2_txerror_20261203-214918.txt](results/tidb/r2_txerror_20261203-214918.txt)）:

```text
{{body:results/tidb/r2_txerror_20261203-214918.txt}}
```

### JDBC（`java/TxError.java`）

pgJDBC で、トランザクションの中のエラーを catch して握りつぶし、そのまま `commit()` した場合。`autosave=always` の場合も実行した。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_txerror_jdbc_20261203-183544.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_txerror_jdbc_20261203-183551.txt}} / TiDB {{runat:results/tidb/r2_txerror_jdbc_20261203-215040.txt}} |
| 実行したもの | [java/TxError.java](java/TxError.java) |
| TiDB の再現 | {{same:results/tidb/r2_txerror_jdbc_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_txerror_jdbc_20261203-183544.txt|results/pg18/r2_txerror_jdbc_20261203-183551.txt}}。ログは [r2_txerror_jdbc_20261203-183551.txt](results/pg18/r2_txerror_jdbc_20261203-183551.txt) |

PostgreSQL 17（[r2_txerror_jdbc_20261203-183544.txt](results/pg17/r2_txerror_jdbc_20261203-183544.txt)）:

```text
{{body:results/pg17/r2_txerror_jdbc_20261203-183544.txt}}
```

TiDB（[r2_txerror_jdbc_20261203-215040.txt](results/tidb/r2_txerror_jdbc_20261203-215040.txt)）:

```text
{{body:results/tidb/r2_txerror_jdbc_20261203-215040.txt}}
```

---

## 5.2: 受け付けても指定どおりに動かない DDL

### 制約と DDL（`sql/r2_ddl.sql`）

構文を受け付けるかではなく、制約が違反を止めるかを確かめた。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_ddl_20261203-183541.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_ddl_20261203-183547.txt}} / TiDB {{runat:results/tidb/r2_ddl_20261203-215005.txt}} |
| 実行したもの | [sql/r2_ddl.sql](sql/r2_ddl.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_ddl_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_ddl_20261203-183541.txt|results/pg18/r2_ddl_20261203-183547.txt}}。ログは [r2_ddl_20261203-183547.txt](results/pg18/r2_ddl_20261203-183547.txt) |

PostgreSQL 17（[r2_ddl_20261203-183541.txt](results/pg17/r2_ddl_20261203-183541.txt)）:

```text
{{body:results/pg17/r2_ddl_20261203-183541.txt}}
```

TiDB（[r2_ddl_20261203-215005.txt](results/tidb/r2_ddl_20261203-215005.txt)）:

```text
{{body:results/tidb/r2_ddl_20261203-215005.txt}}
```

### 遅延外部キー（`sql/r2_probe_fk.sql`）

`DEFERRABLE INITIALLY DEFERRED` の外部キーを検査する時点。公式の互換性ページは「受け付けるが即時に検査する」と書く。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_probe_fk_20261203-215620.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_fk_20261203-215623.txt}} / TiDB {{runat:results/tidb/r2_probe_fk_20261203-215649.txt}} |
| 実行したもの | [sql/r2_probe_fk.sql](sql/r2_probe_fk.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_probe_fk_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_probe_fk_20261203-215620.txt|results/pg18/r2_probe_fk_20261203-215623.txt}}。ログは [r2_probe_fk_20261203-215623.txt](results/pg18/r2_probe_fk_20261203-215623.txt) |

PostgreSQL 17（[r2_probe_fk_20261203-215620.txt](results/pg17/r2_probe_fk_20261203-215620.txt)）:

```text
{{body:results/pg17/r2_probe_fk_20261203-215620.txt}}
```

TiDB（[r2_probe_fk_20261203-215649.txt](results/tidb/r2_probe_fk_20261203-215649.txt)）:

```text
{{body:results/tidb/r2_probe_fk_20261203-215649.txt}}
```

### 文単位トリガー（`sql/r2_probe_trigger.sql`）

`FOR EACH STATEMENT` のトリガーが文ごとに何回動くか。公式の互換性ページは「行単位の意味で実行する」と書く。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_probe_trigger_20261203-221204.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_trigger_20261203-221206.txt}} / TiDB {{runat:results/tidb/r2_probe_trigger_20261203-221411.txt}} |
| 実行したもの | [sql/r2_probe_trigger.sql](sql/r2_probe_trigger.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_probe_trigger_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_probe_trigger_20261203-221204.txt|results/pg18/r2_probe_trigger_20261203-221206.txt}}。ログは [r2_probe_trigger_20261203-221206.txt](results/pg18/r2_probe_trigger_20261203-221206.txt) |

PostgreSQL 17（[r2_probe_trigger_20261203-221204.txt](results/pg17/r2_probe_trigger_20261203-221204.txt)）:

```text
{{body:results/pg17/r2_probe_trigger_20261203-221204.txt}}
```

TiDB（[r2_probe_trigger_20261203-221411.txt](results/tidb/r2_probe_trigger_20261203-221411.txt)）:

```text
{{body:results/tidb/r2_probe_trigger_20261203-221411.txt}}
```

### 行レベルセキュリティと列単位の GRANT（`sql/r2_rls.sql`）

ロールを2つ（NOLOGIN）作り、`SET ROLE` で切り替えて、行レベルセキュリティでほかのロールの行が見えなくなるか、列単位の GRANT で権限の無い列へのアクセスが拒否されるかを確かめた。自分のインスタンスの中だけで行った。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_rls_20261203-220809.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_rls_20261203-220816.txt}} / TiDB {{runat:results/tidb/r2_rls_20261203-222859.txt}} |
| 実行したもの | [sql/r2_rls.sql](sql/r2_rls.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_rls_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_rls_20261203-220809.txt|results/pg18/r2_rls_20261203-220816.txt}}。ログは [r2_rls_20261203-220816.txt](results/pg18/r2_rls_20261203-220816.txt) |

PostgreSQL 17（[r2_rls_20261203-220809.txt](results/pg17/r2_rls_20261203-220809.txt)）:

```text
{{body:results/pg17/r2_rls_20261203-220809.txt}}
```

TiDB（[r2_rls_20261203-222859.txt](results/tidb/r2_rls_20261203-222859.txt)）:

```text
{{body:results/tidb/r2_rls_20261203-222859.txt}}
```

### 括弧なしの SQL 標準関数（`sql/r2_probe_sqlfuncs.sql`）

SQL 標準の、括弧なしで呼べる関数。Flyway 12.11.0 が起動時に `SELECT current_schema` を送ることから調べた。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_probe_sqlfuncs_20261203-221656.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_sqlfuncs_20261203-221659.txt}} / TiDB {{runat:results/tidb/r2_probe_sqlfuncs_20261203-221713.txt}} |
| 実行したもの | [sql/r2_probe_sqlfuncs.sql](sql/r2_probe_sqlfuncs.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_probe_sqlfuncs_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_probe_sqlfuncs_20261203-221656.txt|results/pg18/r2_probe_sqlfuncs_20261203-221659.txt}}。ログは [r2_probe_sqlfuncs_20261203-221659.txt](results/pg18/r2_probe_sqlfuncs_20261203-221659.txt) |

PostgreSQL 17（[r2_probe_sqlfuncs_20261203-221656.txt](results/pg17/r2_probe_sqlfuncs_20261203-221656.txt)）:

```text
{{body:results/pg17/r2_probe_sqlfuncs_20261203-221656.txt}}
```

TiDB（[r2_probe_sqlfuncs_20261203-221713.txt](results/tidb/r2_probe_sqlfuncs_20261203-221713.txt)）:

```text
{{body:results/tidb/r2_probe_sqlfuncs_20261203-221713.txt}}
```

---

## ②: Spring Boot のアプリ（`apps/spring-jpa`）

指示書 §4.2 のアプリ。シナリオ2（@Version）、5（制約名）、6（起動時のマイグレーション）、8（例外の握りつぶし）、COMMIT 時の 40001 の例外と再試行、ENUM の抽出を、1回の起動で順に実行する。結果の読み方は [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.ja.md)。

### 設定を足さずに起動

設定を足さない起動。TiDB では Flyway が `SELECT current_schema` の構文エラーで止まり、アプリが起動しない。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/spring_all_20261203-222702.txt}} / PostgreSQL 18 {{runat:results/pg18/spring_all_20261203-222719.txt}} / TiDB {{runat:results/tidb/spring_all_20261203-221515.txt}} |
| TiDB の再現 | {{ssame:results/tidb/spring_all_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{seq:results/pg17/spring_all_20261203-222702.txt|results/pg18/spring_all_20261203-222719.txt}}。ログは [spring_all_20261203-222719.txt](results/pg18/spring_all_20261203-222719.txt) |

PostgreSQL 17（[spring_all_20261203-222702.txt](results/pg17/spring_all_20261203-222702.txt)。時刻、起動時間、スタックトレースの行を除いて載せた）:

```text
{{sbody:results/pg17/spring_all_20261203-222702.txt}}
```

TiDB（[spring_all_20261203-221515.txt](results/tidb/spring_all_20261203-221515.txt)。同上）:

```text
{{sbody:results/tidb/spring_all_20261203-221515.txt}}
```

### `spring.flyway.default-schema=public` を足して起動

`spring.flyway.default-schema=public` を足した起動。TiDB でも起動し、すべてのシナリオを実行できた。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/spring_all_defaultschema_20261203-221930.txt}} / PostgreSQL 18 {{runat:results/pg18/spring_all_defaultschema_20261203-222735.txt}} / TiDB {{runat:results/tidb/spring_all_defaultschema_20261203-222146.txt}} |
| TiDB の再現 | {{ssame:results/tidb/spring_all_defaultschema_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{seq:results/pg17/spring_all_defaultschema_20261203-221930.txt|results/pg18/spring_all_defaultschema_20261203-222735.txt}}。ログは [spring_all_defaultschema_20261203-222735.txt](results/pg18/spring_all_defaultschema_20261203-222735.txt) |

PostgreSQL 17（[spring_all_defaultschema_20261203-221930.txt](results/pg17/spring_all_defaultschema_20261203-221930.txt)。時刻、起動時間、スタックトレースの行を除いて載せた）:

```text
{{sbody:results/pg17/spring_all_defaultschema_20261203-221930.txt}}
```

TiDB（[spring_all_defaultschema_20261203-222146.txt](results/tidb/spring_all_defaultschema_20261203-222146.txt)。同上）:

```text
{{sbody:results/tidb/spring_all_defaultschema_20261203-222146.txt}}
```

### `ddl-auto=validate` で起動（3.5）

Hibernate の `ddl-auto=validate` で、マイグレーションの後にエンティティとテーブルの定義を照合させた（3.5）。TiDB では `spring.flyway.default-schema=public` も足した。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/spring_migrate_validate_20261203-230023.txt}} / PostgreSQL 18 {{runat:results/pg18/spring_migrate_validate_20261203-230035.txt}} / TiDB {{runat:results/tidb/spring_migrate_validate_20261204-054041.txt}} |
| TiDB の再現 | {{ssame:results/tidb/spring_migrate_validate_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{seq:results/pg17/spring_migrate_validate_20261203-230023.txt|results/pg18/spring_migrate_validate_20261203-230035.txt}}。ログは [spring_migrate_validate_20261203-230035.txt](results/pg18/spring_migrate_validate_20261203-230035.txt) |

PostgreSQL 17（[spring_migrate_validate_20261203-230023.txt](results/pg17/spring_migrate_validate_20261203-230023.txt)。時刻、起動時間、スタックトレースの行を除いて載せた）:

```text
{{sbody:results/pg17/spring_migrate_validate_20261203-230023.txt}}
```

TiDB（[spring_migrate_validate_20261204-054041.txt](results/tidb/spring_migrate_validate_20261204-054041.txt)。同上）:

```text
{{sbody:results/tidb/spring_migrate_validate_20261204-054041.txt}}
```

---

## P1

指示書の P1（3.3〜3.5、5.3〜5.8）。1セッションの SQL は psql で、JDBC から見えるものは Java で、2セッションのものは上の実験と同じハーネスで実行した。TiDB は3回、PostgreSQL 17 と 18 は1回ずつ。P1 の結果を見て足した確認（`r2_probe_numlit`、`r2_probe_tz`、`r2_probe_tztext`、`TzJdbc`、`MetaJdbc`）も、この節に入れた。

### 3.3 ENUM（`sql/r2_p1_enum.sql`）

宣言順は low < medium < high、ラベルの文字列順は high < low < medium。TiDB では、比較演算子、ORDER BY、min／max、greatest／least が文字列の順で動いた。インデックスを作っても変わらない（`BETWEEN 'low' AND 'medium'` は、2つの順で結果が同じになる組み合わせなので差が出ない）。`enum_range`、`enum_first`、`enum_last` は `42883`。`ALTER TYPE ... ADD VALUE` の BEFORE／AFTER は受け付け、`pg_enum.enumsortorder` は宣言の順に 1 から振り直される。比較は文字列の順のまま。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_p1_enum_20261203-225149.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_enum_20261203-225208.txt}} / TiDB {{runat:results/tidb/r2_p1_enum_20261204-053724.txt}} |
| 実行したもの | [sql/r2_p1_enum.sql](sql/r2_p1_enum.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_p1_enum_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_p1_enum_20261203-225149.txt|results/pg18/r2_p1_enum_20261203-225208.txt}}。ログは [r2_p1_enum_20261203-225208.txt](results/pg18/r2_p1_enum_20261203-225208.txt) |

PostgreSQL 17（[r2_p1_enum_20261203-225149.txt](results/pg17/r2_p1_enum_20261203-225149.txt)）:

```text
{{body:results/pg17/r2_p1_enum_20261203-225149.txt}}
```

TiDB（[r2_p1_enum_20261204-053724.txt](results/tidb/r2_p1_enum_20261204-053724.txt)）:

```text
{{body:results/tidb/r2_p1_enum_20261204-053724.txt}}
```

### 3.4 型（`sql/r2_p1_types.sql`）

`pg_typeof(1::smallint)` が integer になる。SMALLINT の列そのものは smallint だが、`v::smallint` や `v + v` などの式は integer になり、範囲を超えてもエラーにならない（`v + v` が 65534、`32768::smallint` が 32768、`'40000'::smallint` が 40000）。`2147483648::smallint` は `integer out of range`。列への代入は第1ラウンドの Case 1 と同じで、範囲外は拒否された。

CHAR(3) は `character varying` になり、空白で埋めない。`'a'::char(3) = 'a  '` が f（PostgreSQL は t）、`octet_length('a'::char(3))` が 1（PostgreSQL は 3）、`'ab '` を入れると末尾の空白が残る。REAL は `double precision` になる。`r = 0.1` が t（PostgreSQL は f）、`0.1::real + 0.2::real` が 0.30000000000000004（PostgreSQL は 0.3）。`1e39::real` は `22P02 invalid input syntax for type NUMERIC`（指数表記のリテラルの扱い。下の `r2_probe_numlit`）。INTEGER と BIGINT のオーバーフローは同じ。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_p1_types_20261203-225151.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_types_20261203-225210.txt}} / TiDB {{runat:results/tidb/r2_p1_types_20261204-053736.txt}} |
| 実行したもの | [sql/r2_p1_types.sql](sql/r2_p1_types.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_p1_types_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_p1_types_20261203-225151.txt|results/pg18/r2_p1_types_20261203-225210.txt}}。ログは [r2_p1_types_20261203-225210.txt](results/pg18/r2_p1_types_20261203-225210.txt) |

PostgreSQL 17（[r2_p1_types_20261203-225151.txt](results/pg17/r2_p1_types_20261203-225151.txt)）:

```text
{{body:results/pg17/r2_p1_types_20261203-225151.txt}}
```

TiDB（[r2_p1_types_20261204-053736.txt](results/tidb/r2_p1_types_20261204-053736.txt)）:

```text
{{body:results/tidb/r2_p1_types_20261204-053736.txt}}
```

### 5.5 数値（`sql/r2_p1_numeric.sql`）

0 による割り算、整数の割り算と剰余、丸め、税込金額、按分は同じ。違ったのは3か所。`12345.6::numeric(5,2)` の `22003` に DETAIL が無い。`1e20::numeric * 1e20` が `22003 numeric field overflow: result of multiplication exceeds numeric capacity`（PostgreSQL は 41 桁の値を返す）。`'NaN'::numeric` が `22P02`。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_p1_numeric_20261203-225153.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_numeric_20261203-225212.txt}} / TiDB {{runat:results/tidb/r2_p1_numeric_20261204-053746.txt}} |
| 実行したもの | [sql/r2_p1_numeric.sql](sql/r2_p1_numeric.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_p1_numeric_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_p1_numeric_20261203-225153.txt|results/pg18/r2_p1_numeric_20261203-225212.txt}}。ログは [r2_p1_numeric_20261203-225212.txt](results/pg18/r2_p1_numeric_20261203-225212.txt) |

PostgreSQL 17（[r2_p1_numeric_20261203-225153.txt](results/pg17/r2_p1_numeric_20261203-225153.txt)）:

```text
{{body:results/pg17/r2_p1_numeric_20261203-225153.txt}}
```

TiDB（[r2_p1_numeric_20261204-053746.txt](results/tidb/r2_p1_numeric_20261204-053746.txt)）:

```text
{{body:results/tidb/r2_p1_numeric_20261204-053746.txt}}
```

### 5.5 数値の桁数と指数表記（`sql/r2_probe_numlit.sql`）

`r2_p1_types` と `r2_p1_numeric` の結果を見て足した確認。TiDB の NUMERIC は、整数部が `79228162514264337593543950335`（2 の 96 乗から 1 を引いた値）までで、それを超えると `22P02 invalid input syntax for type numeric` になる。`1e29` 以上の指数表記のリテラルも同じエラーになる。有効桁が29桁ほどを超える値は、エラーなしで丸めて保存する。NUMERIC(38,20) の列に `'123456789012345678.12345678901234567890'` を入れると `123456789012345678.12345678901` になり、小数第12位から後が消える。精度を指定しない NUMERIC の列でも同じで、小数40桁の値は28桁に丸められた。送った値の定数も同じように丸められるので、SQL の中で `=` で比べると t になる。`'Infinity'::numeric` も `22P02`。

公式の型のページは、96 ビットの係数を使うこと、有効桁が約28〜29桁で小数部は28桁までであること、宣言した精度やスケールが大きくてもこの上限が適用されることを書いている。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_probe_numlit_20261204-055836.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_numlit_20261204-055838.txt}} / TiDB {{runat:results/tidb/r2_probe_numlit_20261204-055854.txt}} |
| 実行したもの | [sql/r2_probe_numlit.sql](sql/r2_probe_numlit.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_probe_numlit_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_probe_numlit_20261204-055836.txt|results/pg18/r2_probe_numlit_20261204-055838.txt}}。ログは [r2_probe_numlit_20261204-055838.txt](results/pg18/r2_probe_numlit_20261204-055838.txt) |

PostgreSQL 17（[r2_probe_numlit_20261204-055836.txt](results/pg17/r2_probe_numlit_20261204-055836.txt)）:

```text
{{body:results/pg17/r2_probe_numlit_20261204-055836.txt}}
```

TiDB（[r2_probe_numlit_20261204-055854.txt](results/tidb/r2_probe_numlit_20261204-055854.txt)）:

```text
{{body:results/tidb/r2_probe_numlit_20261204-055854.txt}}
```

### 5.6 日時（`sql/r2_p1_datetime.sql`）

`now()` がトランザクションの中で一定なこと、`clock_timestamp()` と `statement_timestamp()` が進むこと、月末と閏年の計算、`age`、`to_char` の数値の書式、`infinity`、INTERVAL の計算は同じ。違ったもの:

- Asia/Tokyo のセッションで、オフセットの無い `'2026-12-03 12:00:00'::timestamptz` が `21:00:00+09` になる（PostgreSQL は `12:00:00+09`）。下の `r2_probe_tz` で詳しく見た
- `to_char` の日時の書式で、`HH12`、`Day`、`Mon`、`FM`、`IYYY`、`IW`、`ID`、`DDD`、`Q` が正しく置き換わらない。`'FMMonth FMDD'` は `F12onth FM03`（`Month` の中の `MM` が月の数字になる）、`'IYYY-IW-ID DDD Q'` は `IYYY-IW-ID 03D Q` になった。`'YYYY/MM/DD HH12:MI AM'` で 21:05 は `2026/12/03 HH12:05 AM`（PostgreSQL は `2026/12/03 09:05 PM`）。エラーは出ない
- `to_date(text, text)` と `to_timestamp(text, text)` が `42883`
- `'2026-12-03 24:00:00'::timestamp` が `22P02`（PostgreSQL は翌日の 0 時）。同じ文にある7桁の小数秒の丸めは、このエラーのため TiDB では確かめられていない
- `date_trunc('month', DATE ...)` の結果が timestamp（PostgreSQL は timestamptz）
- `SHOW TimeZone` の列名が `timezone`、既定の値が `UTC`（PostgreSQL のコンテナは `Etc/UTC`）

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_p1_datetime_20261203-225156.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_datetime_20261203-225216.txt}} / TiDB {{runat:results/tidb/r2_p1_datetime_20261204-053800.txt}} |
| 実行したもの | [sql/r2_p1_datetime.sql](sql/r2_p1_datetime.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_p1_datetime_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_p1_datetime_20261203-225156.txt|results/pg18/r2_p1_datetime_20261203-225216.txt}}。ログは [r2_p1_datetime_20261203-225216.txt](results/pg18/r2_p1_datetime_20261203-225216.txt) |

PostgreSQL 17（[r2_p1_datetime_20261203-225156.txt](results/pg17/r2_p1_datetime_20261203-225156.txt)）:

```text
{{body:results/pg17/r2_p1_datetime_20261203-225156.txt}}
```

TiDB（[r2_p1_datetime_20261204-053800.txt](results/tidb/r2_p1_datetime_20261204-053800.txt)）:

```text
{{body:results/tidb/r2_p1_datetime_20261204-053800.txt}}
```

### 5.6 オフセットの無い日時と timestamptz（`sql/r2_probe_tz.sql`）

`r2_p1_datetime` の結果を見て足した確認。セッションを Asia/Tokyo にして、東京の正午のつもりの `'2026-12-03 12:00:00'` を timestamptz の列に5つの経路で入れ、入った時刻を UTC のエポック秒で比べた。PostgreSQL は5つとも 1796266800（東京の 12:00）。TiDB はオフセット付き（`+09`）だけが 1796266800 で、リテラル、`::timestamp` を経たもの、timestamp の列からの代入、PREPARE の引数の4つは 1796299200（UTC の 12:00、東京の 21:00）になった。エラーは出ない。

同じセッションで `WHERE t = '2026-12-03 12:00:00'` と探すと、PostgreSQL は5行、TiDB はずれた4行を返し、正しく入った行を返さない。`WHERE t = '2026-12-03 12:00:00+09'` では TiDB は正しく入った1行だけを返す。America/New_York では `'2026-12-03 12:00:00'::timestamptz` が `07:00:00-05` になり（PostgreSQL は `12:00:00-05`）、ずれ幅はオフセットと同じ。`date` から timestamptz への変換は両方とも東京の 0 時。見た公式のページ（互換性、型、FAQ）には、オフセットの無い入力の解釈とセッションのタイムゾーンについての記載が無い。第3ラウンドの監査の後に取った Session Parameters のページ（https://docs.pingcap.com/tidbcloud/pg-session-parameters/ ）は "The session time zone affects display and interpretation of `TIMESTAMPTZ` values." と書き、`timezone` の既定値を `UTC` とする。この実測は、この記載とも合わない（FINDINGS.md の No. 2）。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_probe_tz_20261204-054605.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_tz_20261204-054651.txt}} / TiDB {{runat:results/tidb/r2_probe_tz_20261204-054619.txt}} |
| 実行したもの | [sql/r2_probe_tz.sql](sql/r2_probe_tz.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_probe_tz_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_probe_tz_20261204-054605.txt|results/pg18/r2_probe_tz_20261204-054651.txt}}。ログは [r2_probe_tz_20261204-054651.txt](results/pg18/r2_probe_tz_20261204-054651.txt) |

PostgreSQL 17（[r2_probe_tz_20261204-054605.txt](results/pg17/r2_probe_tz_20261204-054605.txt)）:

```text
{{body:results/pg17/r2_probe_tz_20261204-054605.txt}}
```

TiDB（[r2_probe_tz_20261204-054619.txt](results/tidb/r2_probe_tz_20261204-054619.txt)）:

```text
{{body:results/tidb/r2_probe_tz_20261204-054619.txt}}
```

### 5.6 timestamptz を文字列にする（`sql/r2_probe_tztext.sql`）

JDBC の確認（下の `P1Jdbc` の 6）で、Asia/Tokyo のセッションの `t::text` が TiDB では `2026-12-03 12:00:00` になったので足した確認。値は 2026-12-03 12:00 UTC（東京の 21:00）。`to_char`、`to_json`、`json_build_object`、`row_to_json`、`json_agg`、`jsonb_build_object` は、PostgreSQL と同じく東京の時刻を返した。`::text`、`CAST(t AS varchar)`、`||`、`concat()`、`format('%s')` は、TiDB では UTC の時刻をオフセット無しで返した（`2026-12-03 12:00:00`。PostgreSQL は `2026-12-03 21:00:00+09`）。America/New_York でも `::text` は `2026-12-03 12:00:00` のまま。`t::text::timestamptz = t` は両方とも t（TiDB は入力の側も UTC として読むので、往復すると元に戻る）。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_probe_tztext_20261204-060243.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_probe_tztext_20261204-060245.txt}} / TiDB {{runat:results/tidb/r2_probe_tztext_20261204-060253.txt}} |
| 実行したもの | [sql/r2_probe_tztext.sql](sql/r2_probe_tztext.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_probe_tztext_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_probe_tztext_20261204-060243.txt|results/pg18/r2_probe_tztext_20261204-060245.txt}}。ログは [r2_probe_tztext_20261204-060245.txt](results/pg18/r2_probe_tztext_20261204-060245.txt) |

PostgreSQL 17（[r2_probe_tztext_20261204-060243.txt](results/pg17/r2_probe_tztext_20261204-060243.txt)）:

```text
{{body:results/pg17/r2_probe_tztext_20261204-060243.txt}}
```

TiDB（[r2_probe_tztext_20261204-060253.txt](results/tidb/r2_probe_tztext_20261204-060253.txt)）:

```text
{{body:results/tidb/r2_probe_tztext_20261204-060253.txt}}
```

### 5.6 JVM が日本時間のときの JDBC（`java/TzJdbc.java`）

JVM の既定のタイムゾーンを Asia/Tokyo にして接続した。接続直後の `SHOW TimeZone` は、PostgreSQL が JVM と同じ `Asia/Tokyo`（サーバーの既定は `Etc/UTC`）、TiDB は `UTC`。東京の 12:00 のつもりの値を5つの方法で timestamptz の列に入れ、もう1行には `LOCALTIMESTAMP` を入れた。

PostgreSQL は `setString` を `42804` で拒否し、残りの4つは 1796266800。TiDB は `setTimestamp` と `setObject(OffsetDateTime)` が 1796266800、`setObject(LocalDateTime)`、`setString`、SQL 文に書いたリテラルの3つが 1796299200（9時間後）で、エラーは出ない。TiDB のセッションは UTC だった。この実験だけでは、3つのずれがセッションのタイムゾーンの違いによるのか、オフセットの無い入力の扱い（上の `r2_probe_tz`）によるのかを分けられない。第3ラウンドと第4ラウンドで、セッションを Asia/Tokyo にしても同じ3つが9時間ずれたので（[ROUND3-RESULTS.md](ROUND3-RESULTS.ja.md)、[ROUND4-RESULTS.md](ROUND4-RESULTS.ja.md)）、このずれはセッションのタイムゾーンを合わせても残る。`LOCALTIMESTAMP` の行は、両方とも `now()` との差が 0 時間。`t::text` は PostgreSQL が `2026-12-03 12:00:00+09`、TiDB は UTC の時刻をオフセット無しで返した。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_tz_jdbc_20261204-054749.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_tz_jdbc_20261204-054839.txt}} / TiDB {{runat:results/tidb/r2_tz_jdbc_20261204-054802.txt}} |
| 実行したもの | [java/TzJdbc.java](java/TzJdbc.java) |
| TiDB の再現 | {{same:results/tidb/r2_tz_jdbc_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_tz_jdbc_20261204-054749.txt|results/pg18/r2_tz_jdbc_20261204-054839.txt}}。ログは [r2_tz_jdbc_20261204-054839.txt](results/pg18/r2_tz_jdbc_20261204-054839.txt) |

PostgreSQL 17（[r2_tz_jdbc_20261204-054749.txt](results/pg17/r2_tz_jdbc_20261204-054749.txt)）:

```text
{{body:results/pg17/r2_tz_jdbc_20261204-054749.txt}}
```

TiDB（[r2_tz_jdbc_20261204-054802.txt](results/tidb/r2_tz_jdbc_20261204-054802.txt)）:

```text
{{body:results/tidb/r2_tz_jdbc_20261204-054802.txt}}
```

### 5.4 識別子、スキーマ、照合順序（`sql/r2_p1_ident.sql`）

識別子の大文字小文字、スキーマと `search_path`、文字列の末尾の空白の比較、LIKE／ILIKE、NULL の並び順は同じ。違ったもの:

- データベースの照合順序が `C`（PostgreSQL のコンテナは `en_US.utf8`）。そのため `ORDER BY` が文字コードの順になり、`'a' < 'B'` が f、`'B' < 'a'` が t になる。大文字が小文字より前に来る（`A`、`B`、`_x`、`a`、`b`、`z` の順）。UNIQUE の列を並べた順も同じ理由で変わる。`COLLATE "C"` を付けた並び順は両方で同じ。PostgreSQL でも、データベースを `C` で作れば TiDB と同じ順になる
- エラーに `LINE` と `^` の行が無い

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_p1_ident_20261203-225158.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_ident_20261203-225218.txt}} / TiDB {{runat:results/tidb/r2_p1_ident_20261204-053820.txt}} |
| 実行したもの | [sql/r2_p1_ident.sql](sql/r2_p1_ident.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_p1_ident_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_p1_ident_20261203-225158.txt|results/pg18/r2_p1_ident_20261203-225218.txt}}。ログは [r2_p1_ident_20261203-225218.txt](results/pg18/r2_p1_ident_20261203-225218.txt) |

PostgreSQL 17（[r2_p1_ident_20261203-225158.txt](results/pg17/r2_p1_ident_20261203-225158.txt)）:

```text
{{body:results/pg17/r2_p1_ident_20261203-225158.txt}}
```

TiDB（[r2_p1_ident_20261204-053820.txt](results/tidb/r2_p1_ident_20261204-053820.txt)）:

```text
{{body:results/tidb/r2_p1_ident_20261204-053820.txt}}
```

### 5.3・5.8 アドバイザリーロック、LISTEN／NOTIFY、READ ONLY、タイムアウト（`sql/r2_p1_session.sql`）

アドバイザリーロックの関数、同じセッションでの LISTEN／NOTIFY（通知を受け取る）、READ ONLY のトランザクションと `default_transaction_read_only`、`statement_timeout` を 1 秒にしたときの `57014`、`idle_in_transaction_session_timeout` を 1 秒にしたときに接続が切られること（`25P03`）は同じ。違ったもの:

- 持っていないアドバイザリーロックを外したときの WARNING が無い
- 既定の `statement_timeout` が `43200000ms`（12時間）、`idle_in_transaction_session_timeout` が `300000ms`（5分）。PostgreSQL の既定はどちらも 0（無制限）。既定のままなら、トランザクションを開いたまま5分何もしない接続は切られるはず（5分待つ実験はしていない）。見た公式のページ（互換性、型、FAQ）には、この既定値の記載が無い。第3ラウンドの監査の後に取った2つのページは既定値を書いていて、このインスタンスで観測した値と違う。Session Parameters のページ（https://docs.pingcap.com/tidbcloud/pg-session-parameters/ ）は `statement_timeout` の既定値を `60000ms`、Limits and Constraints のページ（https://docs.pingcap.com/tidbcloud/pg-limits-constraints/ ）は表の "Statement timeout" の行に "60 seconds by default"、"Idle transaction timeout" の行に "600 seconds (10 minutes) by default" と書く。インスタンスごとの設定で上書きされている可能性があり、どちらが本来の既定値かは確かめていない（FINDINGS.md の No. 30）
- 接続が切られたときの psql の表示が `SSL connection has been closed unexpectedly`（TLS で接続しているため）

LISTEN／NOTIFY は、別のセッションへの通知を確かめていない。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_p1_session_20261203-225513.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_session_20261203-225552.txt}} / TiDB {{runat:results/tidb/r2_p1_session_20261204-053840.txt}} |
| 実行したもの | [sql/r2_p1_session.sql](sql/r2_p1_session.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_p1_session_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_p1_session_20261203-225513.txt|results/pg18/r2_p1_session_20261203-225552.txt}}。ログは [r2_p1_session_20261203-225552.txt](results/pg18/r2_p1_session_20261203-225552.txt) |

PostgreSQL 17（[r2_p1_session_20261203-225513.txt](results/pg17/r2_p1_session_20261203-225513.txt)）:

```text
{{body:results/pg17/r2_p1_session_20261203-225513.txt}}
```

TiDB（[r2_p1_session_20261204-053840.txt](results/tidb/r2_p1_session_20261204-053840.txt)）:

```text
{{body:results/tidb/r2_p1_session_20261204-053840.txt}}
```

### 3.5 メタデータ（`sql/r2_p1_meta.sql`）

`information_schema.columns`、主キー・外部キー・UNIQUE の制約の行、`key_column_usage`、`referential_constraints`、`pg_attribute`、`pg_indexes`、`pg_get_serial_sequence` は、CHAR と REAL の列を除いて同じ。違ったもの:

- CHAR(3) と REAL の列が、`information_schema.columns` でも `format_type` でも `character varying` と `double precision` として出る（型の書き換えのとおり）
- `information_schema.table_constraints` に NOT NULL の行が無い（PostgreSQL は4行。第1ラウンドの Case 3 と同じ）
- `information_schema.sequences` の `start_value` と `increment` が数値の型で返る（PostgreSQL は文字列の型）

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_p1_meta_20261203-225716.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_meta_20261203-225718.txt}} / TiDB {{runat:results/tidb/r2_p1_meta_20261204-053852.txt}} |
| 実行したもの | [sql/r2_p1_meta.sql](sql/r2_p1_meta.sql)（psql の `-a` で、出力に各文が入っている） |
| TiDB の再現 | {{same:results/tidb/r2_p1_meta_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_p1_meta_20261203-225716.txt|results/pg18/r2_p1_meta_20261203-225718.txt}}。ログは [r2_p1_meta_20261203-225718.txt](results/pg18/r2_p1_meta_20261203-225718.txt) |

PostgreSQL 17（[r2_p1_meta_20261203-225716.txt](results/pg17/r2_p1_meta_20261203-225716.txt)）:

```text
{{body:results/pg17/r2_p1_meta_20261203-225716.txt}}
```

TiDB（[r2_p1_meta_20261204-053852.txt](results/tidb/r2_p1_meta_20261204-053852.txt)）:

```text
{{body:results/tidb/r2_p1_meta_20261204-053852.txt}}
```

### 3.3〜3.5、5.8 の JDBC（`java/P1Jdbc.java`）

pgJDBC から見たもの。部分ごとに、ドライバーが返した値か、エラーを出力した。PostgreSQL と同じだったのは、ENUM の値の `getObject`／`getString`、`setQueryTimeout(2)` で `57014` になり接続を使い続けられること、PreparedStatement を7回使った後に ALTER TABLE で列を足してさらに2回使った結果、`getTables` の行、`getColumns` の CHAR と REAL 以外の行。違ったもの:

- ENUM の列の `getColumnTypeName` が `text`（PostgreSQL は型の名前 `r2_j_prio`）。ENUM の引数に `setString` で渡すと両方とも `42883` になるが、TiDB のメッセージは型の名前に `public.` が付き、`Position` が無い
- `v::smallint` の結果が INTEGER（int4）。`40000::smallint` がエラーにならず、`getShort()` でドライバーが `22003` を出す
- CHAR(3) の列が VARCHAR、REAL の列が DOUBLE（`getObject` が Float ではなく Double を返す）
- Asia/Tokyo のセッションで `t::text` が `2026-12-03 12:00:00`（PostgreSQL は `2026-12-03 21:00:00+09`）。列をそのまま `getString` したものと `getObject(OffsetDateTime)` は同じ
- `getDatabaseMajorVersion.Minor` が `17.0`
- DatabaseMetaData の `getPrimaryKeys` が `42883 function information_schema._pg_expandarray(pg_catalog.int2[]) does not exist`。この部分はここで止まったので、後ろの呼び出しは下の `MetaJdbc` で1つずつ確かめた

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/p1jdbc_20261203-225902.txt}} / PostgreSQL 18 {{runat:results/pg18/p1jdbc_20261203-225908.txt}} / TiDB {{runat:results/tidb/p1jdbc_20261204-053912.txt}} |
| 実行したもの | [java/P1Jdbc.java](java/P1Jdbc.java) |
| TiDB の再現 | {{same:results/tidb/p1jdbc_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 との違いは `getDatabaseMajorVersion.Minor` が `18.7` になることだけ（差分を取って確かめた。生成のときの照合はしていない）。ログは [p1jdbc_20261203-225908.txt](results/pg18/p1jdbc_20261203-225908.txt) |

PostgreSQL 17（[p1jdbc_20261203-225902.txt](results/pg17/p1jdbc_20261203-225902.txt)）:

```text
{{body:results/pg17/p1jdbc_20261203-225902.txt}}
```

TiDB（[p1jdbc_20261204-053912.txt](results/tidb/p1jdbc_20261204-053912.txt)）:

```text
{{body:results/tidb/p1jdbc_20261204-053912.txt}}
```

### 3.5 JDBC の DatabaseMetaData を1つずつ（`java/MetaJdbc.java`）

`P1Jdbc` の 7 が `getPrimaryKeys` のエラーで止まったので、JDBC の DatabaseMetaData の呼び出しを1つずつ実行した。TiDB では `getPrimaryKeys`、`getIndexInfo`、`getBestRowIdentifier` が `42883`（`information_schema._pg_expandarray` が無い）。`getSchemas` の行数、`getTables`、`getColumns`、`getImportedKeys`、`getExportedKeys`、`getCrossReference`、`getVersionColumns`、`getTablePrivileges`、`getColumnPrivileges`、`getProcedures`、`getTypeInfo` は PostgreSQL と同じ。`getFunctions` で `pg_catalog.lower` を引くと、PostgreSQL は3行、TiDB は1行。どのツールがこの3つの呼び出しを使うかは確かめていない。Spring アプリの `ddl-auto=validate` は TiDB でも通った（上の②の節）。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_meta_jdbc_20261204-055402.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_meta_jdbc_20261204-055406.txt}} / TiDB {{runat:results/tidb/r2_meta_jdbc_20261204-055422.txt}} |
| 実行したもの | [java/MetaJdbc.java](java/MetaJdbc.java) |
| TiDB の再現 | {{same:results/tidb/r2_meta_jdbc_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/r2_meta_jdbc_20261204-055402.txt|results/pg18/r2_meta_jdbc_20261204-055406.txt}}。ログは [r2_meta_jdbc_20261204-055406.txt](results/pg18/r2_meta_jdbc_20261204-055406.txt) |

PostgreSQL 17（[r2_meta_jdbc_20261204-055402.txt](results/pg17/r2_meta_jdbc_20261204-055402.txt)）:

```text
{{body:results/pg17/r2_meta_jdbc_20261204-055402.txt}}
```

TiDB（[r2_meta_jdbc_20261204-055422.txt](results/tidb/r2_meta_jdbc_20261204-055422.txt)）:

```text
{{body:results/tidb/r2_meta_jdbc_20261204-055422.txt}}
```

### 3.5 pg_dump と PostgreSQL への復元（`harness/run_dump.py`）

pg_dump 17.12 で `public.r2_dump*` だけをスキーマとデータに分けて取り、PostgreSQL 17 の空のデータベースに psql で戻した。TiDB から取ったダンプは、エラーなしで戻った（テーブル2つ、シーケンス、VIEW、索引、制約、データ）。ダンプの中身の違いは、`SET default_table_access_method = heap;` が無いこと、CHECK と VIEW の式の括弧（`CHECK ((qty >= 0))` が `CHECK (qty >= 0)`、`WHERE (qty > 0)` が `WHERE qty > 0`）、`Dumped from database version` が `17.0` なこと。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/r2_p1_dump_20261203-225955.txt}} / PostgreSQL 18 {{runat:results/pg18/r2_p1_dump_20261203-230204.txt}} / TiDB {{runat:results/tidb/r2_p1_dump_20261204-053956.txt}} |
| 実行したもの | [harness/run_dump.py](harness/run_dump.py) |
| TiDB の再現 | {{same:results/tidb/r2_p1_dump_2*.txt :: 3}} |
| PostgreSQL 18 | pg_dump 17.12 は PostgreSQL 18 を `server version mismatch` で扱わないので、ダンプが取れない。ログは [r2_p1_dump_20261203-230204.txt](results/pg18/r2_p1_dump_20261203-230204.txt) |

PostgreSQL 17（[r2_p1_dump_20261203-225955.txt](results/pg17/r2_p1_dump_20261203-225955.txt)）:

```text
{{body:results/pg17/r2_p1_dump_20261203-225955.txt}}
```

TiDB（[r2_p1_dump_20261204-053956.txt](results/tidb/r2_p1_dump_20261204-053956.txt)）:

```text
{{body:results/tidb/r2_p1_dump_20261204-053956.txt}}
```

### `p1-adv-session`

セッション単位のアドバイザリーロック。A がロックを持つ間、B の `pg_try_advisory_lock` は f、`pg_advisory_lock` は A が外すまで待つ。トランザクションを開かないので、分離レベルは使っていない。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/p1-adv-session_RR_run1_20261203-225530.txt}} / TiDB {{runat:results/tidb/p1-adv-session_RR_run1_20261204-054841.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/p1-adv-session_RR_run1_20261203-225530.json|results/tidb/p1-adv-session_RR_run1_20261204-054841.json}} |
| TiDB の再現 | {{same:results/tidb/p1-adv-session_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/p1-adv-session_RR_run1_20261203-225530.json|results/pg18/p1-adv-session_RR_run1_20261203-225608.json}} |

TiDB（[p1-adv-session_RR_run1_20261204-054841.txt](results/tidb/p1-adv-session_RR_run1_20261204-054841.txt)。PostgreSQL 17 は [p1-adv-session_RR_run1_20261203-225530.txt](results/pg17/p1-adv-session_RR_run1_20261203-225530.txt)）:

```text
{{steps:results/tidb/p1-adv-session_RR_run1_20261204-054841.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/p1-adv-session_RC_run1_20261203-225521.txt}} / TiDB {{runat:results/tidb/p1-adv-session_RC_run1_20261204-054801.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/p1-adv-session_RC_run1_20261203-225521.json|results/tidb/p1-adv-session_RC_run1_20261204-054801.json}} |
| TiDB の再現 | {{same:results/tidb/p1-adv-session_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/p1-adv-session_RC_run1_20261203-225521.json|results/pg18/p1-adv-session_RC_run1_20261203-225600.json}} |

TiDB（[p1-adv-session_RC_run1_20261204-054801.txt](results/tidb/p1-adv-session_RC_run1_20261204-054801.txt)。PostgreSQL 17 は [p1-adv-session_RC_run1_20261203-225521.txt](results/pg17/p1-adv-session_RC_run1_20261203-225521.txt)）:

```text
{{steps:results/tidb/p1-adv-session_RC_run1_20261204-054801.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/p1-adv-session_RR_run1_20261204-054841.txt}}
```

### `p1-adv-xact`

トランザクション単位のアドバイザリーロック。A の COMMIT まで保たれ、B の `pg_advisory_xact_lock` は A の COMMIT まで待つ。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/p1-adv-xact_RR_run1_20261203-225546.txt}} / TiDB {{runat:results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/p1-adv-xact_RR_run1_20261203-225546.json|results/tidb/p1-adv-xact_RR_run1_20261204-055004.json}} |
| TiDB の再現 | {{same:results/tidb/p1-adv-xact_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/p1-adv-xact_RR_run1_20261203-225546.json|results/pg18/p1-adv-xact_RR_run1_20261203-225624.json}} |

TiDB（[p1-adv-xact_RR_run1_20261204-055004.txt](results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt)。PostgreSQL 17 は [p1-adv-xact_RR_run1_20261203-225546.txt](results/pg17/p1-adv-xact_RR_run1_20261203-225546.txt)）:

```text
{{steps:results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/p1-adv-xact_RC_run1_20261203-225538.txt}} / TiDB {{runat:results/tidb/p1-adv-xact_RC_run1_20261204-054922.txt}} |
| PostgreSQL 17 と TiDB | {{eq:results/pg17/p1-adv-xact_RC_run1_20261203-225538.json|results/tidb/p1-adv-xact_RC_run1_20261204-054922.json}} |
| TiDB の再現 | {{same:results/tidb/p1-adv-xact_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/p1-adv-xact_RC_run1_20261203-225538.json|results/pg18/p1-adv-xact_RC_run1_20261203-225616.json}} |

TiDB（[p1-adv-xact_RC_run1_20261204-054922.txt](results/tidb/p1-adv-xact_RC_run1_20261204-054922.txt)。PostgreSQL 17 は [p1-adv-xact_RC_run1_20261203-225538.txt](results/pg17/p1-adv-xact_RC_run1_20261203-225538.txt)）:

```text
{{steps:results/tidb/p1-adv-xact_RC_run1_20261204-054922.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/p1-adv-xact_RR_run1_20261204-055004.txt}}
```

### `p1-lock-timeout`

B が `lock_timeout = '1s'` にして、A が更新中の行を更新する。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/p1-lock-timeout_RR_run1_20261203-225437.txt}} / TiDB {{runat:results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt}} |
| PostgreSQL 17 と TiDB | 両方とも B の UPDATE（手順5）が約1秒で `55P03`。PostgreSQL のエラーにある `CONTEXT:  while updating tuple (0,1) in relation "r2_items"` の行が、TiDB には無い。最終値はどちらも 5 |
| TiDB の再現 | {{same:results/tidb/p1-lock-timeout_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/p1-lock-timeout_RR_run1_20261203-225437.json|results/pg18/p1-lock-timeout_RR_run1_20261203-225632.json}} |

PostgreSQL 17（[p1-lock-timeout_RR_run1_20261203-225437.txt](results/pg17/p1-lock-timeout_RR_run1_20261203-225437.txt)）:

```text
{{steps:results/pg17/p1-lock-timeout_RR_run1_20261203-225437.txt}}
```

TiDB（[p1-lock-timeout_RR_run1_20261204-055114.txt](results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt)）:

```text
{{steps:results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/p1-lock-timeout_RC_run1_20261203-225433.txt}} / TiDB {{runat:results/tidb/p1-lock-timeout_RC_run1_20261204-055042.txt}} |
| PostgreSQL 17 と TiDB | REPEATABLE READ と同じ。違いは `CONTEXT` の行だけ |
| TiDB の再現 | {{same:results/tidb/p1-lock-timeout_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/p1-lock-timeout_RC_run1_20261203-225433.json|results/pg18/p1-lock-timeout_RC_run1_20261203-225628.json}} |

PostgreSQL 17（[p1-lock-timeout_RC_run1_20261203-225433.txt](results/pg17/p1-lock-timeout_RC_run1_20261203-225433.txt)）:

```text
{{steps:results/pg17/p1-lock-timeout_RC_run1_20261203-225433.txt}}
```

TiDB（[p1-lock-timeout_RC_run1_20261204-055042.txt](results/tidb/p1-lock-timeout_RC_run1_20261204-055042.txt)）:

```text
{{steps:results/tidb/p1-lock-timeout_RC_run1_20261204-055042.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt}}
```

### `p1-seq`

2つのセッションが SERIAL、IDENTITY、普通のシーケンスから交互に番号を取る。A は1件をロールバックし、B の1件は NOT NULL の違反で失敗する。

#### REPEATABLE READ

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/p1-seq_RR_run1_20261203-225443.txt}} / TiDB {{runat:results/tidb/p1-seq_RR_run1_20261204-055230.txt}} |
| PostgreSQL 17 と TiDB | 2セッションで数回交互に取った範囲では、番号は両方とも同じ（SERIAL は 1〜4 の後、ロールバックした 5 と失敗した 6 が抜けて 7、8。IDENTITY は 1〜3、シーケンスは 1〜3）。違いは、NOT NULL の違反（手順10）のエラーに `SCHEMA NAME`、`TABLE NAME`、`COLUMN NAME` の欄が無いことだけ。分散 DB で問題になりやすい、複数のノードが番号の範囲をまとめて確保する状況は試していない |
| TiDB の再現 | {{same:results/tidb/p1-seq_RR_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/p1-seq_RR_run1_20261203-225443.json|results/pg18/p1-seq_RR_run1_20261203-225638.json}} |

PostgreSQL 17（[p1-seq_RR_run1_20261203-225443.txt](results/pg17/p1-seq_RR_run1_20261203-225443.txt)）:

```text
{{steps:results/pg17/p1-seq_RR_run1_20261203-225443.txt}}
```

TiDB（[p1-seq_RR_run1_20261204-055230.txt](results/tidb/p1-seq_RR_run1_20261204-055230.txt)）:

```text
{{steps:results/tidb/p1-seq_RR_run1_20261204-055230.txt}}
```

#### READ COMMITTED

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/p1-seq_RC_run1_20261203-225440.txt}} / TiDB {{runat:results/tidb/p1-seq_RC_run1_20261204-055148.txt}} |
| PostgreSQL 17 と TiDB | REPEATABLE READ と同じ |
| TiDB の再現 | {{same:results/tidb/p1-seq_RC_run*.json :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{eq:results/pg17/p1-seq_RC_run1_20261203-225440.json|results/pg18/p1-seq_RC_run1_20261203-225635.json}} |

PostgreSQL 17（[p1-seq_RC_run1_20261203-225440.txt](results/pg17/p1-seq_RC_run1_20261203-225440.txt)）:

```text
{{steps:results/pg17/p1-seq_RC_run1_20261203-225440.txt}}
```

TiDB（[p1-seq_RC_run1_20261204-055148.txt](results/tidb/p1-seq_RC_run1_20261204-055148.txt)）:

```text
{{steps:results/tidb/p1-seq_RC_run1_20261204-055148.txt}}
```

準備（TiDB の RR の回）:

```text
{{prep:results/tidb/p1-seq_RR_run1_20261204-055230.txt}}
```

---

## 段階5: 第1ラウンドの Case 1〜7 を TiDB で実行し直す

第2ラウンドの最後に、第1ラウンドの Case 1〜7 を TiDB で1回ずつ実行し直し、第1ラウンドの TiDB の1回目と照合した。ビルドは第1ラウンドと同じ `20261201-0dbe462`（第1ラウンドのログにはバージョンの行が無いので、Case 1 の直前に取った [env_20261203-171516.txt](results/tidb/env_20261203-171516.txt) の `version()` と比べた）。ログのファイル名の頭に `s5_` を付けて、第1ラウンドのログと分けた。

| Case | 第1ラウンドの TiDB の1回目 | 再実行 | 照合 |
|---|---|---|---|
| `case1_smallint` | [case1_smallint_20261203-171556.txt](results/tidb/case1_smallint_20261203-171556.txt) | [s5_case1_smallint_20261204-060849.txt](results/tidb/s5_case1_smallint_20261204-060849.txt) | {{eq:results/tidb/case1_smallint_20261203-171556.txt|results/tidb/s5_case1_smallint_20261204-060849.txt}} |
| `case2_enum` | [case2_enum_20261203-171601.txt](results/tidb/case2_enum_20261203-171601.txt) | [s5_case2_enum_20261204-060856.txt](results/tidb/s5_case2_enum_20261204-060856.txt) | {{eq:results/tidb/case2_enum_20261203-171601.txt|results/tidb/s5_case2_enum_20261204-060856.txt}} |
| `case3_check` | [case3_check_20261203-171614.txt](results/tidb/case3_check_20261203-171614.txt) | [s5_case3_check_20261204-060905.txt](results/tidb/s5_case3_check_20261204-060905.txt) | 違う（下） |
| `case4_serializable` | [case4_serializable_20261203-171619.txt](results/tidb/case4_serializable_20261203-171619.txt) | [s5_case4_serializable_20261204-060911.txt](results/tidb/s5_case4_serializable_20261204-060911.txt) | {{eq:results/tidb/case4_serializable_20261203-171619.txt|results/tidb/s5_case4_serializable_20261204-060911.txt}} |
| `case5_S` | [case5_S_run1_20261203-171638.txt](results/tidb/case5_S_run1_20261203-171638.txt) | [s5_case5_S_run1_20261204-060920.txt](results/tidb/s5_case5_S_run1_20261204-060920.txt) | {{eq:results/tidb/case5_S_run1_20261203-171638.json|results/tidb/s5_case5_S_run1_20261204-060920.json}} |
| `case5_RR` | [case5_RR_run1_20261203-171710.txt](results/tidb/case5_RR_run1_20261203-171710.txt) | [s5_case5_RR_run1_20261204-060930.txt](results/tidb/s5_case5_RR_run1_20261204-060930.txt) | {{eq:results/tidb/case5_RR_run1_20261203-171710.json|results/tidb/s5_case5_RR_run1_20261204-060930.json}} |
| `case6_RR` | [case6_RR_run1_20261203-171741.txt](results/tidb/case6_RR_run1_20261203-171741.txt) | [s5_case6_RR_run1_20261204-060944.txt](results/tidb/s5_case6_RR_run1_20261204-060944.txt) | {{eq:results/tidb/case6_RR_run1_20261203-171741.json|results/tidb/s5_case6_RR_run1_20261204-060944.json}} |
| `case6_RC` | [case6_RC_run1_20261203-171821.txt](results/tidb/case6_RC_run1_20261203-171821.txt) | [s5_case6_RC_run1_20261204-060958.txt](results/tidb/s5_case6_RC_run1_20261204-060958.txt) | {{eq:results/tidb/case6_RC_run1_20261203-171821.json|results/tidb/s5_case6_RC_run1_20261204-060958.json}} |
| `case7-1_RR` | [case7-1_RR_run1_20261203-171901.txt](results/tidb/case7-1_RR_run1_20261203-171901.txt) | [s5_case7-1_RR_run1_20261204-061013.txt](results/tidb/s5_case7-1_RR_run1_20261204-061013.txt) | {{eq:results/tidb/case7-1_RR_run1_20261203-171901.json|results/tidb/s5_case7-1_RR_run1_20261204-061013.json}} |
| `case7-1_RC` | [case7-1_RC_run1_20261203-171942.txt](results/tidb/case7-1_RC_run1_20261203-171942.txt) | [s5_case7-1_RC_run1_20261204-061027.txt](results/tidb/s5_case7-1_RC_run1_20261204-061027.txt) | {{eq:results/tidb/case7-1_RC_run1_20261203-171942.json|results/tidb/s5_case7-1_RC_run1_20261204-061027.json}} |
| `case7-2_RR` | [case7-2_RR_run1_20261203-172023.txt](results/tidb/case7-2_RR_run1_20261203-172023.txt) | [s5_case7-2_RR_run1_20261204-061041.txt](results/tidb/s5_case7-2_RR_run1_20261204-061041.txt) | {{eq:results/tidb/case7-2_RR_run1_20261203-172023.json|results/tidb/s5_case7-2_RR_run1_20261204-061041.json}} |
| `case7-2_RC` | [case7-2_RC_run1_20261203-172104.txt](results/tidb/case7-2_RC_run1_20261203-172104.txt) | [s5_case7-2_RC_run1_20261204-061055.txt](results/tidb/s5_case7-2_RC_run1_20261204-061055.txt) | {{eq:results/tidb/case7-2_RC_run1_20261203-172104.json|results/tidb/s5_case7-2_RC_run1_20261204-061055.json}} |

Case 3 は、`information_schema.check_constraints` の出力が違った。このビューはスキーマ全体の CHECK 制約を出すので、第2ラウンドの実験で作って public スキーマに残したテーブル（`ef_main`、`r2app_member`）の CHECK 制約の3行が増えている。`ef_main` には `products` と同じ名前の `price_or_stock` があるので、この名前が2行になる。`products` の3行は第1ラウンドと同じ。差分を取ると、ほかの違いは冒頭の `DROP TABLE IF EXISTS products` で「存在しないので飛ばす」の NOTICE が出ないことだけだった（実行し直す前から `products` が残っていた）。

実行し直した Case 3（[s5_case3_check_20261204-060905.txt](results/tidb/s5_case3_check_20261204-060905.txt)）:

```text
{{body:results/tidb/s5_case3_check_20261204-060905.txt}}
```

---

## 訂正の記録

2026-12-04、第2ラウンドの監査を受けて直した（指摘ごとの対応は [FINDINGS.md](FINDINGS.ja.md) の末尾）。

- 並列実験の回数は PostgreSQL と比べる数字ではないと、一覧と並列実験の節に足した（M-03）
- 採番の結論を「2セッション・少数回の範囲では同じ」に限定した（M-18）
- DEFERRABLE UNIQUE を「1行ごとに検査」と書いていたのを、「文の終わりや COMMIT まで検査を遅らせない」に直した。外からの観測では、内部で1行ごとに検査しているかは決められない（M-05）
- 環境の節に、Spring のログの `Java <ip>` は JDK のバージョンだと足した（M-10）
- `r2-queue-stale` に、第3ラウンドで手順を変えて実験し直したことを足した（M-17）
- 3回一致の説明の「NOTICE を除く」を「NOTICE 行を除く」にした（生成スクリプトの文言の修正。照合の中身は変えていない）

2026-12-04、第3ラウンドの成果物への監査を受けて、さらに次を直した。

- `r2_tz_jdbc` の「この3つのずれは、オフセットの無い入力の扱いが無くても、セッションのタイムゾーンの違いだけで起きる」を消した。第3ラウンドと第4ラウンドで、セッションを Asia/Tokyo にしてもずれたので、セッションのタイムゾーンの違いだけでは説明できない（F-03）

2026-12-04、第4ラウンドの成果物への監査を受けて、さらに次を直した。

- `r2_probe_tz` の「見た公式のページには、オフセットの無い入力の解釈とセッションのタイムゾーンについての記載が無い」に、Session Parameters のページの記載（タイムゾーンは TIMESTAMPTZ の値の表示と解釈に影響する。既定値は `UTC`）と、実測がその記載とも合わないことを足した。第3ラウンドの監査の後に FINDINGS.md の分類はこのページに合わせて直したが、この文書は直していなかった（G-02）
- `r2_p1_session` の「見た公式のページには、この既定値の記載が無い」に、Session Parameters と Limits and Constraints のページの既定値（60 秒、600 秒）と、観測した値と違うことを足した。理由は上と同じ（G-02）
- 生成のときに、ログの本数（TiDB は3本）と、ログの末尾の終了コードも照合するようにした（G-06、G-07）。この文書の照合の結果は変わらない
