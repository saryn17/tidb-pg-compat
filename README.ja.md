# PostgreSQL と PostgreSQL 互換 TiDB Cloud Starter の比較

[English](README.md) | **日本語**

同じ SQL と Java のコードを PostgreSQL と PostgreSQL 互換の TiDB Cloud Starter で動かし、結果が違うところを記録しました。どの発見にも元になったログへのリンクがあります。

どの文書にも英語版があります。ファイル名から `.ja` を除いたものが英語版です。`results/` のログは psql と Java の出力そのままです。

## 試したもの

| 項目 | 内容 |
|---|---|
| TiDB | TiDB Cloud Starter（PostgreSQL 互換、パブリックプレビュー）、AWS us-east-1、ビルド `20261201-0dbe462` |
| PostgreSQL | 17.12 と 18.7（Docker） |
| Aurora DSQL | 第5ラウンドで比べるためだけに使いました。AWS us-east-1 の単一リージョンのクラスタ（`version()` は PostgreSQL 16 と返します） |
| クライアント | psql 17.12、pgJDBC 42.7.15（JDK 21）、Spring Boot 4.2.0 |
| 日付 | 2026-12-03〜2026-12-07 |

## まず読むもの

| ファイル | 中身 |
|---|---|
| [FINDINGS.ja.md](FINDINGS.ja.md) | 見つけた差分の一覧。危険度、公式ドキュメントの記載、ログへのリンク付き |
| [PRACTICAL-SCENARIOS.ja.md](PRACTICAL-SCENARIOS.ja.md) | アプリから見て何が変わるか。シナリオごと |
| [RESULTS.ja.md](RESULTS.ja.md)、[ROUND2](ROUND2-RESULTS.ja.md)、[ROUND3](ROUND3-RESULTS.ja.md)、[ROUND4](ROUND4-RESULTS.ja.md) | PostgreSQL と TiDB の出力を並べたもの。第2ラウンドは目次のページと7ページ、ほかはラウンドごとに1ページ |
| [ROUND5](ROUND5-RESULTS.ja.md) | 発見 No. 11 と No. 12 の手順を Aurora DSQL でも実行し、PostgreSQL 17 と TiDB と並べたもの |
| [ROUND6](ROUND6-RESULTS.ja.md) | 発見 No. 2、6、7、45、46 を、JVM を UTC にして（psql ではセッションを UTC にして）測り直したもの |

## 主な発見

アプリへの影響が大きい5つです。[FINDINGS.ja.md](FINDINGS.ja.md) の「実務で特に注意する5件」から取りました。

1. オフセットの無い日時を `timestamptz` にすると、セッションの TimeZone に関係なく UTC として保存されます。Asia/Tokyo のセッションで `'2026-12-03 12:00:00'` を入れると、東京の 21:00 になります。エラーは出ません（No. 2）
2. `timestamptz` を `timestamp` に変換すると、UTC の日時になります。`DEFAULT CURRENT_TIMESTAMP` の `timestamp` の列には、Asia/Tokyo のセッションでも東京より9時間前の時刻が入ります（No. 45）
3. `SERIALIZABLE` が `REPEATABLE READ` として動くので、Write Skew で両方のトランザクションがコミットします。REPEATABLE READ に下がることは公式ドキュメントに書かれています。JDBC では、下がったことを知らせる警告は例外になりません（No. 1）
4. ENUM を宣言の順ではなくラベルの文字列の順で比べます。`WHERE p >= 'medium'` で `high` が漏れます（No. 4）
5. `timestamptz` を文字列にすると（`::text`、`||`、`concat()`）、UTC の時刻がオフセット無しで返ります（No. 6）

JVM とセッションがどちらも UTC の構成では No. 2、7、45 の差は出ず、No. 6 のオフセットの差と、`stringtype=unspecified` を付けない接続での No. 46 の差は残りました（[ROUND6-RESULTS.ja.md](ROUND6-RESULTS.ja.md)）。

FINDINGS.ja.md には46件の差分があります。危険度ごとの件数は、S が4、A が7、B が11、C が11、D が13 です。危険度はこの検証で決めた分類で、定義は FINDINGS.ja.md の「読み方」にあります。件数は見つけた差の数で、互換率ではありません。

## 検証の方法

- TiDB の実験は、原則として3回ずつ実行しました（1回だけ実行したものは、それぞれの結果のページに書いてあります）。PostgreSQL は実験によって1回か3回です。差分は PostgreSQL 17.12 の結果と比べたものです。PostgreSQL 18.7 との比べ方は [FINDINGS.ja.md](FINDINGS.ja.md) の「読み方」にあります。
- 結果のページ（RESULTS と ROUND2〜ROUND6）は、テンプレートと `results/` のログからスクリプトで作ります。ログの抜粋は手で写していません。作るときに、「3回一致」「PostgreSQL 17 と一致」などの判定、ログの本数、ログの末尾の終了コードを照合し、合わなければ止まります。第3〜第6ラウンドのページでは、主張の元になる行（SQLSTATE、行、コマンドタグなど）もログと照合します。
- 終了コードの期待値は0です。例外は失敗することを確かめる実験で、`r2_p1_session` は2（サーバーがセッションを切る）、TiDB での `spring_all` は1（アプリが起動しない）です。2セッションの実験のログ（JSON）は、状態が `ok` かを確かめます。状態の欄が無い第1ラウンドのログでは、完了しなかった手順と、終了した psql のセッションが無いことを確かめます。
- 行の照合は、指定した行がログにあるか、無いか、何行あるかを見ます。第3、第4、第6ラウンドの JDBC のログでは、接続のしかたごとのブロックを切り出し、その中で照合します。ほかの照合では、その行がどの条件の出力かまでは見ていません。公式ドキュメントの引用と、ドライバーの jar を `javap` で読んだ内容は照合していません。
- 公式ドキュメントの記載をどう分類したかと、どのページと照らし合わせたかは、FINDINGS.ja.md の「読み方」にあります。

## フォルダ

| フォルダ | 中身 |
|---|---|
| `results/` | 生のログ。`pg17/`、`pg18/`、`tidb/`、`dsql/`（第5ラウンド）に分かれています。ホスト名、ユーザー名、パスワードか認証トークン、IPv4 の形の文字列は `<redacted>` と `<ip>` に置き換えています。`tools/` には、ドライバーの jar を `javap` で読んだ出力があります |
| `sql/` | psql で実行する SQL |
| `java/` | 1ファイルの JDBC のプログラム |
| `apps/spring-jpa/` | Spring Boot + JPA + Flyway のアプリ |
| `harness/` | psql、複数セッションの手順、Java、Spring、pg_dump を実行するスクリプト |
| `tools/` | ログから結果のページを作り、照合するスクリプト |

<details>
<summary>自分で実行する</summary>

Docker、Python 3、PostgreSQL 互換の TiDB Cloud Starter のクラスタが要ります。コマンドはリポジトリの直下で実行します。

1. PostgreSQL を立てます。

   ```sh
   docker network create pgcompat
   docker run -d --name pgcompat-pg17 --network pgcompat -e POSTGRES_HOST_AUTH_METHOD=trust postgres:17.12
   docker run -d --name pgcompat-pg18 --network pgcompat -e POSTGRES_HOST_AUTH_METHOD=trust postgres:18.7
   ```

2. TiDB の接続情報を、リポジトリの直下の `.env` に書きます。このファイルは git に入りません。

   ```sh
   TIDBPG_HOST=<host>
   TIDBPG_USER=<user>
   TIDBPG_PASSWORD=<password>
   # 省略可: TIDBPG_PORT（既定 5432）、TIDBPG_DATABASE（既定 postgres）
   # 省略可: PGCOMPAT_CA_BUNDLE（CA 証明書のファイル。既定は harness/common.py に並べたもののうち最初に見つかったもの）
   # 第5ラウンドだけ: DSQLPG_HOST、DSQLPG_REGION、DSQLPG_AWS_PROFILE（dsql:DbConnectAdmin を許した AWS CLI のプロファイル）
   ```

3. SQL を実行します。ログは `results/<対象>/` に保存されます。

   ```sh
   python -I harness/run_single.py pg17 sql/r2_probe_tz.sql
   python -I harness/run_single.py tidb sql/r2_probe_tz.sql
   ```

   ほかのスクリプトの使い方は `harness/` の各ファイルの先頭にあります。

ログから結果のページを作り直すには、次のコマンドを実行します。データベースは要りません。

```sh
python -I -X utf8 tools/gen_results.py . tools/RESULTS.en.tpl.md RESULTS.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND2.en.tpl.md ROUND2-RESULTS.md
for i in 1 2 3 4 5 6 7; do python -I -X utf8 tools/gen_r2.py . tools/ROUND2-$i.en.tpl.md ROUND2-RESULTS-$i.md; done
python -I -X utf8 tools/gen_r2.py . tools/ROUND3.en.tpl.md ROUND3-RESULTS.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND4.en.tpl.md ROUND4-RESULTS.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND5.en.tpl.md ROUND5-RESULTS.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND6.en.tpl.md ROUND6-RESULTS.md
python -I -X utf8 tools/gen_results.py . tools/RESULTS.tpl.md RESULTS.ja.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND2.tpl.md ROUND2-RESULTS.ja.md
for i in 1 2 3 4 5 6 7; do python -I -X utf8 tools/gen_r2.py . tools/ROUND2-$i.tpl.md ROUND2-RESULTS-$i.ja.md; done
python -I -X utf8 tools/gen_r2.py . tools/ROUND3.tpl.md ROUND3-RESULTS.ja.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND4.tpl.md ROUND4-RESULTS.ja.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND5.tpl.md ROUND5-RESULTS.ja.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND6.tpl.md ROUND6-RESULTS.ja.md
python -I -X utf8 tools/selftest_gen.py
```

作り直したページはリポジトリにあるものと同じになります。自己テストはバイト単位で比べるので、Windows では `git clone -c core.autocrlf=false` でクローンしてください。

</details>

## 注意

- 個人で行った検証です。PingCAP とは関係がなく、PingCAP の確認も受けていません。
- 結果はパブリックプレビューの1つのビルドで得たものです。後のビルドでは挙動が変わっているかもしれません。

## ライセンス

- コード（`harness/`、`tools/`、`java/`、`apps/`、`sql/`）は MIT ライセンスです。[LICENSE](LICENSE) にあります。
- 文書（`*.md` のファイル。`tools/` にあるページのテンプレートも含みます）とログ（`results/`）は CC BY 4.0 です。[LICENSE-docs](LICENSE-docs) にあります。
- `results/tools/` にある第三者の JAR（pgJDBC、Flyway、Spring Boot）の javap 出力は、CC BY 4.0 の対象外です。それぞれのライブラリのライセンスに従います。pgJDBC は BSD 2-Clause License、Flyway と Spring Boot は Apache License 2.0 です。ファイルの一覧は [LICENSE-docs](LICENSE-docs) にあります。
- 文書の中で引用した第三者の文章（AWS や PingCAP のドキュメントなど）は CC BY 4.0 の対象外で、それぞれの著作権者に帰属します。
