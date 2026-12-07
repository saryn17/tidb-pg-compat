# 検証結果（第2ラウンド）: PostgreSQL 17.12・18.7 と PostgreSQL 互換 TiDB Cloud Starter

[English](ROUND2-RESULTS.md) | **日本語**

第2ラウンドの指示書に沿って実行した実験の記録。形式は第1ラウンドの [RESULTS.md](RESULTS.ja.md) と同じで、ログの抜粋はすべて `results/` のファイルから機械的に埋め込んでいる。「3回一致」と「PostgreSQL 17 と一致」の判定も、生成のときに機械で照合した。ログの本数（TiDB は3本）と、ログの末尾の終了コード（失敗することを確かめる実験はその値、ほかは0）も照合する。どれかが成り立たなければ生成が止まるので、この文書に一致と書いてある箇所は照合を通っている。

差分の一覧と危険度は [FINDINGS.md](FINDINGS.ja.md)、アプリから見た影響は [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.ja.md)、公式ドキュメントとの照合は FINDINGS の各発見の「公式記載」にある。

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
SELECT version(); SHOW server_version; SHOW default_transaction_isolation;
                                                      version                                                       
--------------------------------------------------------------------------------------------------------------------
 PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5) on x86_64-pc-linux-gnu, compiled by gcc (Debian 14.2.0-19) 14.2.0, 64-bit
(1 row)

        server_version         
-------------------------------
 18.7 (Debian 18.7-1.pgdg13+5)
(1 row)

 default_transaction_isolation 
-------------------------------
 read committed
(1 row)


# psql exit code: 0
```

## 一覧

| 区分 | 実験 | PostgreSQL 17 と TiDB の差分 | FINDINGS | ページ |
|---|---|---|---|---|
| P0-1 | 第1ラウンドの Case を PostgreSQL 18.7 で | PostgreSQL 18 は Case 3 のカタログの行だけ 17 と違う。ほかは 17 と同じ | No. 25、31 | [1](ROUND2-RESULTS-1.ja.md) |
| P0-2 | エラーの全欄（23505、23503、23502、23514、22001、22003、55P03、40001、40P01） | テーブル制約の違反で SCHEMA、TABLE、COLUMN、CONSTRAINT の欄が空。LOCATION の欄が無い。一部の DETAIL が無い。40001 は COMMIT で出る。40P01 を受けるセッションが違う | No. 12、16、34、35、37 | [1](ROUND2-RESULTS-1.ja.md) |
| P0-3 | COMMIT の前にアプリに見えるもの | REPEATABLE READ で、UPDATE と `FOR UPDATE` が古い値を返して成功し、COMMIT で 40001 | No. 11、12 | [2](ROUND2-RESULTS-2.ja.md) |
| 3.2 | 対照実験、ロックの種類、業務の形 | REPEATABLE READ で、ロックを取る読み取りと UPDATE がスナップショットの値で成功し、ON CONFLICT DO UPDATE はコミット済みの行の値で成功し、どれも COMMIT で 40001。PostgreSQL では成功する組み合わせが TiDB で失敗するものがある。`FOR KEY SHARE` が非キー列の更新を待つ。READ COMMITTED は `FOR KEY SHARE` 以外は同じ | No. 10〜14 | [2](ROUND2-RESULTS-2.ja.md) |
| 3.2 | 並列実験 | 自動コミットと READ COMMITTED は同じ。REPEATABLE READ は 40001 が COMMIT で出る。最終値は成功件数と一致。回数は PostgreSQL と比べる数字ではない（[ROUND2-RESULTS-3.md](ROUND2-RESULTS-3.ja.md) の並列実験の節） | No. 12 | [3](ROUND2-RESULTS-3.ja.md) |
| 5.1 | トランザクション中のエラー | 失敗状態、SAVEPOINT、JDBC の commit() は同じ。トランザクション外の COMMIT で WARNING が出ない | No. 38 | [3](ROUND2-RESULTS-3.ja.md) |
| 5.2 | 受け付けても指定どおりに動かない DDL | DEFERRABLE UNIQUE が、文の終わりや COMMIT まで検査を遅らせない。EXCLUDE と OVERRIDING SYSTEM VALUE が構文エラー。遅延外部キーと文単位トリガーは PostgreSQL と同じ（公式の記載とは違う）。行レベルセキュリティは PostgreSQL と同じ結果 | No. 17、22、23、33、34、40 | [3](ROUND2-RESULTS-3.ja.md) |
| ② | Spring Boot のアプリ | 設定なしでは Flyway が止まる。COMMIT 時の 40001 が DataSourceTransactionManager で再試行されない。pgJDBC の制約名が null | No. 15、16、21 | [4](ROUND2-RESULTS-4.ja.md) |
| P1 | ENUM、型、数値、日時、識別子、セッション、メタデータ、JDBC、pg_dump、採番、アドバイザリーロック | オフセットの無い日時を UTC として読み、timestamptz の文字列化も UTC でオフセット無し。JDBC の接続のセッションが UTC。NUMERIC は有効桁が約29桁で、超えると丸めるか `22P02`。ENUM の比較と関数、`to_char` の日時の書式、`to_date`、CHAR の空白、照合順序 `C`、既定のタイムアウト、JDBC の `getPrimaryKeys` などが違う。アドバイザリーロック、LISTEN／NOTIFY（同じセッション）、採番（2セッション・少数回の範囲）、`lock_timeout`、pg_dump で取ったダンプの PostgreSQL への復元、`ddl-auto=validate` は同じ | No. 2〜9、18〜20、24、26〜30、35、41〜44 | [5](ROUND2-RESULTS-5.ja.md)、[6](ROUND2-RESULTS-6.ja.md) |
| 段階5 | 第1ラウンドの Case 1〜7 の再実行 | 第1ラウンドと同じ。Case 3 は、残したテーブルの CHECK 制約の分だけ `check_constraints` の行が増えた | なし | [7](ROUND2-RESULTS-7.ja.md) |

---

## 訂正の記録

2026-12-04、第2ラウンドの監査を受けて直した（指摘ごとの対応は [AUDIT-LOG.md](AUDIT-LOG.ja.md) の「第2ラウンド監査への対応」）。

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
