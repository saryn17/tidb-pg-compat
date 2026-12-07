# 差分一覧: PostgreSQL と PostgreSQL 互換 TiDB Cloud Starter

[English](FINDINGS.md) | **日本語**

第1ラウンドから第4ラウンドまでに見つけた、PostgreSQL と結果が違う点の一覧。結果のページは、第1ラウンドが [RESULTS.md](RESULTS.ja.md)、第2ラウンドが [ROUND2-RESULTS.md](ROUND2-RESULTS.ja.md)（目次。結果は7ページに分けてある）と [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.ja.md)、第3ラウンドが [ROUND3-RESULTS.md](ROUND3-RESULTS.ja.md)、第4ラウンドが [ROUND4-RESULTS.md](ROUND4-RESULTS.ja.md)。No. 11 と No. 12 の手順を Aurora DSQL でも実行した結果は [ROUND5-RESULTS.md](ROUND5-RESULTS.ja.md)、No. 2、6、7、45、46 を JVM を UTC にして測った結果は [ROUND6-RESULTS.md](ROUND6-RESULTS.ja.md) にある。一覧のあとに、タイムゾーンのまとめ、各差分の詳細、公式ドキュメントと実測が食い違うもの、実務で特に注意する5件、やらなかった項目を載せた。

検証の方法は [README.md](README.ja.md#検証の方法) にある。

## 読み方

- 比べたのは PostgreSQL 17.12、PostgreSQL 18.7（どちらもローカルの Docker）と、TiDB Cloud Starter（PostgreSQL 互換、us-east-1、ビルド `20261201-0dbe462`、`server_version_num` 170000）
- 「差分」は PostgreSQL 17.12 と結果が違うものを指す。PostgreSQL 18.7 で実行したログ119件を、17.12 の同じ名前のログとスクリプトで比べた（[tools/sweep1718.py](tools/sweep1718.py)。LOCATION 行は比べていない）。違いが出たのは9件で、内訳は NOT NULL 制約のメタデータ（Case 3。No. 25 と No. 31）、バージョンの表示（5件）、エラーの LOCATION の欄の行番号と関数名、およびデッドロックのトランザクション番号、手元の pg_dump 17.12 が 18.7 に対応していないこと、第1ラウンドの Java の実行用プログラムが JDK のバージョンを出力していたこと。NOT NULL 制約のメタデータを除けば、試した SQL の結果の意味は 17.12 と同じだった
- TiDB では各実験を3回実行し、3回とも同じ結果だった（pg_dump の出力は、毎回変わる `\restrict` の鍵を除いて同じ）。例外として、第1ラウンドの環境の確認、第2ラウンドで行った第1ラウンドの Case 1〜7 の再実行、第4ラウンドの `tidb_version()` は1回だけ実行した（それぞれの結果のページに書いた）。並列実験は成功や失敗の件数が毎回変わるので、エラーの出る文の種類と、最終値が成功件数と合うかを比べた
- レイヤーは次の5つで、1 接続、2 構文、3 意味、4 メタデータ（カタログ、エラーの欄、ツール）、5 トランザクション
- 番号は発見ごとに決まった番号で、ほかの文書から参照している。一覧は危険度の順（S、A、B、C、D）に並べ、同じ危険度の中は番号の順にした。詳細は番号の順に並べた。危険度ごとの数は S が4、A が7、B が11、C が11、D が13
- 危険度は、アプリが影響の出る書き方をしたときの重さで付けた。段階は次の5つ
  - S: データが知らないうちにおかしくなる、消える、ほかの人に見える
  - A: エラーにならずに誤った結果で動く
  - B: エラーは出るが、出る場所や種類や中身が違う
  - C: 運用やツールに関わる。PostgreSQL では成功する文が TiDB ではどの値でもエラーになるもの（構文や関数が無い）は、最初に動かしたときに気付くので C にした。値によってだけエラーになるものは B にした
  - D: 表示やメッセージの違い
- 危険度は、データベースに残る状態と、アプリが受け取る結果で付けた。外部のシステムへの副作用（メール、決済 API など）は危険度に含めていない
- 「公式記載」は TiDB の公式ドキュメントに何が書かれているかの分類で、個別記載あり（その挙動を具体的に書いている）、一般的な記載のみ（その挙動を含む節に一般的な説明だけがある）、記載なしの3つに分けた。各発見に、分類の根拠にした節へのリンクを付けた（引用は載せていない）。ドキュメントが PostgreSQL と同じ挙動を書いているのに実測と合わないものは、分類の後ろの括弧に「実測と食い違う」と書いた
- 照らし合わせたページは、[互換性ページ](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/)、[型のページ](https://docs.pingcap.com/tidbcloud/pg-data-types/)、[トランザクションのページ](https://docs.pingcap.com/tidbcloud/pg-transactions-copy/)、[FAQ](https://docs.pingcap.com/tidbcloud/pg-faq/)、[拡張機能のページ](https://docs.pingcap.com/tidbcloud/pg-extensions-overview/)、「[PostgreSQL Session Parameters](https://docs.pingcap.com/tidbcloud/pg-session-parameters/)」、「[PostgreSQL Limits and Constraints](https://docs.pingcap.com/tidbcloud/pg-limits-constraints/)」。No. 2、3、6〜9、19、20、26〜30、41〜44 は、互換性ページ、型のページ、FAQ と照らし合わせた。No. 45 は、2026-12-04 に取得した互換性ページ、型のページ、トランザクションのページ、FAQ の本文と照らし合わせた。No. 1〜44 のうちほかの行は、互換性ページ、型のページ、トランザクションのページ、FAQ、拡張機能のページと照らし合わせた。全行を、2026-12-04 に取得した Session Parameters と Limits and Constraints のページとも照らし合わせた
- 「確度」は、データベースの応答を実測したものを「実測」、アプリやライブラリの動きのうち動かしていない部分を含むものを「一部実測」とした
- 「最小再現」は TiDB のログへのリンクで、実行した SQL と出力がそのまま入っている。2セッションの実験のログには、どのセッションがどの順で文を送ったかと、その時刻も入っている

## 一覧

| No. | 要約 | 危険度 | 公式記載 | 詳細 |
|---|---|---|---|---|
| 1 | SERIALIZABLE を指定しても Write Skew を防げない | S | 個別記載あり | [詳細](#no-1) |
| 2 | オフセットの無い timestamptz の入力が UTC として扱われる | S | 個別記載あり（実測と食い違う） | [詳細](#no-2) |
| 3 | NUMERIC が約29桁を超える値をエラーにせず丸める | S | 個別記載あり | [詳細](#no-3) |
| 45 | timestamptz を timestamp にすると UTC の日時になる | S | 記載なし | [詳細](#no-45) |
| 4 | ENUM の比較演算子と MIN／MAX がラベルの文字列の順になる | A | 個別記載あり | [詳細](#no-4) |
| 5 | ENUM の ORDER BY がラベルの文字列の順になる | A | 個別記載あり | [詳細](#no-5) |
| 6 | timestamptz を文字列にすると UTC の時刻でオフセットが付かない | A | 個別記載あり（実測と食い違う） | [詳細](#no-6) |
| 7 | 接続時の TimeZone パラメータを使わず、pgJDBC のセッションが UTC で始まる | A | 一般的な記載のみ | [詳細](#no-7) |
| 8 | `to_char` の日時の書式の一部を正しく扱わない | A | 記載なし | [詳細](#no-8) |
| 9 | CHAR(n) を VARCHAR として扱い、空白で埋めない | A | 個別記載あり | [詳細](#no-9) |
| 41 | REAL を DOUBLE PRECISION として扱う | A | 個別記載あり | [詳細](#no-41) |
| 10 | `FOR KEY SHARE` がコミット前の非キー列の UPDATE を待つ | B | 記載なし | [詳細](#no-10) |
| 11 | REPEATABLE READ のロックを取る読み取りが古い値で成功する | B | 一般的な記載のみ | [詳細](#no-11) |
| 12 | REPEATABLE READ の UPDATE がスナップショットの値で成功する | B | 記載なし | [詳細](#no-12) |
| 13 | ロックを取る読み取りだけのトランザクションの COMMIT が失敗する | B | 記載なし | [詳細](#no-13) |
| 14 | PostgreSQL では通る2つの組み合わせが COMMIT で失敗する | B | 記載なし | [詳細](#no-14) |
| 15 | Spring の一部の設定で COMMIT 時の `40001` が再試行されない | B | 記載なし | [詳細](#no-15) |
| 16 | テーブル制約の違反で、エラーの制約名などの欄が空になる | B | 記載なし | [詳細](#no-16) |
| 17 | `UNIQUE DEFERRABLE` を受け付けるが、検査を遅らせない | B | 記載なし | [詳細](#no-17) |
| 18 | 列に入れない式では SMALLINT の範囲外の値が通る | B | 個別記載あり | [詳細](#no-18) |
| 19 | NUMERIC の上限超えと NaN、Infinity が `22P02` になる | B | 個別記載あり | [詳細](#no-19) |
| 20 | 時刻が 24:00:00 の timestamp が `22P02` になる | B | 記載なし | [詳細](#no-20) |
| 21 | 括弧なしの `current_schema` と `current_role` が構文エラーになる | C | 記載なし | [詳細](#no-21) |
| 22 | `EXCLUDE USING gist` が構文エラーになる | C | 一般的な記載のみ | [詳細](#no-22) |
| 23 | OVERRIDING SYSTEM VALUE が構文エラーになる | C | 記載なし | [詳細](#no-23) |
| 24 | 制約定義の文字列が正規化されない | C | 一般的な記載のみ | [詳細](#no-24) |
| 25 | information_schema に NOT NULL 制約の行が無い | C | 一般的な記載のみ | [詳細](#no-25) |
| 26 | `enum_range` などの ENUM の関数が無い | C | 記載なし | [詳細](#no-26) |
| 27 | 書式を取る `to_date` と `to_timestamp` が無い | C | 記載なし | [詳細](#no-27) |
| 28 | `DatabaseMetaData` の3つの API が失敗する | C | 一般的な記載のみ | [詳細](#no-28) |
| 29 | 照合順序が `C` で、text が文字コードの順に並ぶ | C | 個別記載あり | [詳細](#no-29) |
| 30 | `statement_timeout` などの既定値が違う | C | 個別記載あり | [詳細](#no-30) |
| 46 | `setString` で timestamptz の列に書き込める | C | 記載なし | [詳細](#no-46) |
| 31 | `pg_constraint` に NOT NULL の行がある | D | 一般的な記載のみ | [詳細](#no-31) |
| 32 | SERIALIZABLE が警告付きで REPEATABLE READ に下がる | D | 個別記載あり | [詳細](#no-32) |
| 33 | 式の UNIQUE インデックスの違反で、DETAIL の式が空になる | D | 記載なし | [詳細](#no-33) |
| 34 | その他のエラーの DETAIL と HINT の違い | D | 記載なし | [詳細](#no-34) |
| 35 | エラーに LOCATION の欄、LINE と CONTEXT の行が無い | D | 記載なし | [詳細](#no-35) |
| 36 | SMALLINT の列の範囲外のエラーのメッセージが違う | D | 記載なし | [詳細](#no-36) |
| 37 | デッドロックで `40P01` を受け取るセッションが違う | D | 記載なし | [詳細](#no-37) |
| 38 | トランザクションの外の COMMIT や ROLLBACK で警告が出ない | D | 記載なし | [詳細](#no-38) |
| 39 | `DROP TYPE IF EXISTS` で NOTICE が出ない | D | 記載なし | [詳細](#no-39) |
| 40 | `DROP DOMAIN` とロールの `GRANT` の応答タグが違う | D | 記載なし | [詳細](#no-40) |
| 42 | date_trunc の型、`SHOW TimeZone` の列名と既定値が違う | D | 個別記載あり | [詳細](#no-42) |
| 43 | 持っていないアドバイザリーロックを外しても警告が出ない | D | 記載なし | [詳細](#no-43) |
| 44 | メタデータの細かな違い | D | 一般的な記載のみ | [詳細](#no-44) |

セキュリティ上の問題らしきものは見つからなかった（行レベルセキュリティと列単位の GRANT は、ロールを2つ作って確かめた範囲で PostgreSQL 17 と同じ結果だった。違いは `GRANT` の応答タグだけで、No. 40 に入れた）。

## タイムゾーンのまとめ

Asia/Tokyo のセッションで測った日時の変換と操作。JDBC の行は、JVM を Asia/Tokyo にし、接続のあとに `SET TIME ZONE 'Asia/Tokyo'` を送った接続で測った（No. 7 の行を除く）。ログは TiDB と PostgreSQL 17 のそれぞれ1回目。

| 変換・操作 | Asia/Tokyo のセッションでの TiDB の結果 | PostgreSQL との差の有無 | 関係する No. | ログ |
|---|---|---|---|---|
| オフセットの無い文字列を timestamptz にする（`'2026-12-03 12:00:00'::timestamptz`） | `2026-12-03 21:00:00+09`（UTC の 12:00） | あり。PostgreSQL は `2026-12-03 12:00:00+09` | 2 | [TiDB](results/tidb/r2_probe_tz_20261204-054619.txt)、[PostgreSQL 17](results/pg17/r2_probe_tz_20261204-054605.txt) |
| オフセットの無い文字列を timestamptz の列に入れる（リテラル、PREPARE の引数） | UTC の 12:00 で入る（エポック秒 1796299200） | あり。PostgreSQL は東京の 12:00（1796266800） | 2 | [TiDB](results/tidb/r2_probe_tz_20261204-054619.txt)、[PostgreSQL 17](results/pg17/r2_probe_tz_20261204-054605.txt) |
| timestamp を timestamptz にする（`::timestamp::timestamptz`、timestamp の列からの代入） | UTC の 12:00 になる | あり。PostgreSQL は東京の 12:00 | 2 | [TiDB](results/tidb/r2_probe_tz_20261204-054619.txt)、[PostgreSQL 17](results/pg17/r2_probe_tz_20261204-054605.txt) |
| オフセットの無い文字列で探す（`WHERE t = '2026-12-03 12:00:00'`） | UTC の 12:00 で入った4行を返し、東京の 12:00 で入った行を返さない | あり。PostgreSQL は5行を返す | 2 | [TiDB](results/tidb/r2_probe_tz_20261204-054619.txt)、[PostgreSQL 17](results/pg17/r2_probe_tz_20261204-054605.txt) |
| オフセット付きの文字列を timestamptz にする（`'2026-12-03 12:00:00+09'`） | 東京の 12:00 | なし | なし | [TiDB](results/tidb/r2_probe_tz_20261204-054619.txt)、[PostgreSQL 17](results/pg17/r2_probe_tz_20261204-054605.txt) |
| date を timestamptz にする（`'2026-12-03'::date::timestamptz`） | `2026-12-03 00:00:00+09` | なし | なし | [TiDB](results/tidb/r2_probe_tz_20261204-054619.txt)、[PostgreSQL 17](results/pg17/r2_probe_tz_20261204-054605.txt) |
| timestamptz の列をそのまま読む（psql の表示） | `2026-12-03 21:00:00+09`（値は UTC の 12:00） | なし | なし | [TiDB](results/tidb/r2_probe_tztext_20261204-060253.txt)、[PostgreSQL 17](results/pg17/r2_probe_tztext_20261204-060243.txt) |
| timestamptz を文字列にする（`::text`、`CAST(t AS varchar)`、`\|\|`、`concat()`、`format('%s')`） | `2026-12-03 12:00:00`（UTC の時刻で、オフセットが付かない） | あり。PostgreSQL は `2026-12-03 21:00:00+09` | 6 | [TiDB](results/tidb/r2_probe_tztext_20261204-060253.txt)、[PostgreSQL 17](results/pg17/r2_probe_tztext_20261204-060243.txt) |
| timestamptz を `to_char` で文字列にする | `2026-12-03 21:00:00` | なし | なし | [TiDB](results/tidb/r2_probe_tztext_20261204-060253.txt)、[PostgreSQL 17](results/pg17/r2_probe_tztext_20261204-060243.txt) |
| timestamptz を JSON にする（`to_json`、`json_build_object`、`row_to_json`、`json_agg`、`jsonb_build_object`） | `2026-12-03T21:00:00+09:00` | なし | なし | [TiDB](results/tidb/r2_probe_tztext_20261204-060253.txt)、[PostgreSQL 17](results/pg17/r2_probe_tztext_20261204-060243.txt) |
| 文字列にした値を timestamptz に戻して比べる（`t::text::timestamptz = t`） | `t` | なし | 6 | [TiDB](results/tidb/r2_probe_tztext_20261204-060253.txt)、[PostgreSQL 17](results/pg17/r2_probe_tztext_20261204-060243.txt) |
| `now()` を timestamp にする（`now()::timestamp`） | 東京の現在時刻より9時間前（UTC の時刻） | あり。PostgreSQL は東京の現在時刻 | 45 | [TiDB](results/tidb/r3_ts_psql_20261204-104722.txt)、[PostgreSQL 17](results/pg17/r3_ts_psql_20261204-104527.txt) |
| timestamp の列の `DEFAULT CURRENT_TIMESTAMP` | 東京の現在時刻より9時間前（UTC の時刻） | あり。PostgreSQL は東京の現在時刻 | 45 | [TiDB](results/tidb/r3_ts_psql_20261204-104722.txt)、[PostgreSQL 17](results/pg17/r3_ts_psql_20261204-104527.txt)。[TiDB](results/tidb/r4_ts_psql_20261204-190459.txt)、[PostgreSQL 17](results/pg17/r4_ts_psql_20261204-190245.txt) |
| `LOCALTIMESTAMP`、timestamp の列の `DEFAULT LOCALTIMESTAMP` | 東京の現在時刻 | なし | なし | [TiDB](results/tidb/r3_ts_psql_20261204-104722.txt)、[PostgreSQL 17](results/pg17/r3_ts_psql_20261204-104527.txt)。[TiDB](results/tidb/r4_ts_psql_20261204-190459.txt)、[PostgreSQL 17](results/pg17/r4_ts_psql_20261204-190245.txt) |
| `now() AT TIME ZONE 'Asia/Tokyo'`、それを DEFAULT にした timestamp の列 | 東京の現在時刻 | なし | なし | [TiDB](results/tidb/r3_ts_psql_20261204-104722.txt)、[PostgreSQL 17](results/pg17/r3_ts_psql_20261204-104527.txt)。[TiDB](results/tidb/r4_ts_psql_20261204-190459.txt)、[PostgreSQL 17](results/pg17/r4_ts_psql_20261204-190245.txt) |
| JDBC で timestamptz の列に `setObject(LocalDateTime)` で入れる。SQL 文中のオフセットの無いリテラルも同じ | UTC の 12:00 で入る（+32400 秒） | あり。PostgreSQL は東京の 12:00 | 2 | [TiDB](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[PostgreSQL 17](results/pg17/r3_tz_jdbc_20261204-104510.txt) |
| JDBC で timestamptz の列に `setString` で入れる | 受け付けて、UTC の 12:00 で入る（+32400 秒） | あり。PostgreSQL は `42804` で拒否する | 46 | [TiDB](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[PostgreSQL 17](results/pg17/r3_tz_jdbc_20261204-104510.txt) |
| JDBC で timestamptz の列に `setTimestamp`、`setObject(OffsetDateTime)` で入れる | 東京の 12:00 で入る | なし | なし | [TiDB](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[PostgreSQL 17](results/pg17/r3_tz_jdbc_20261204-104510.txt) |
| JDBC で timestamp の列に `setObject(LocalDateTime)` で入れて読み戻す | `2026-12-03T12:00` のまま | なし | なし | [TiDB](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[PostgreSQL 17](results/pg17/r3_tz_jdbc_20261204-104510.txt) |
| pgJDBC でそのまま接続する（JVM は Asia/Tokyo） | セッションの TimeZone が `UTC` | あり。PostgreSQL は `Asia/Tokyo` | 7 | [TiDB](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[PostgreSQL 17](results/pg17/r3_tz_jdbc_20261204-104510.txt) |

差が出た日時の値は、どれも東京の時刻ではなく UTC の時刻だった（東京の時刻との差は9時間）。オフセットを書いた入力、timestamptz の表示、`to_char`、JSON、`LOCALTIMESTAMP`、`AT TIME ZONE` では差が出なかった。

## 各差分の詳細

<a id="no-1"></a>
### No. 1 SERIALIZABLE を指定しても Write Skew を防げない

SERIALIZABLE を指定しても Write Skew を防げない。当直表の例（Case 5）では、PostgreSQL は後の COMMIT が `40001` になり、当直が1人残る。TiDB は REPEATABLE READ に下げて実行し、両方のトランザクションがコミットして当直が0人になる。下げたことを知らせる `WARNING 01000` は出るが、JDBC では Connection の警告に入るだけで、例外にはならない（No. 32）。

- 危険度: S
- レイヤー: 5（トランザクション）
- 公式記載: 個別記載あり（SSI に対応していないことと、REPEATABLE READ に下げること。Write Skew が起きることは書いていない）。根拠: [互換性ページの Transaction isolation](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#transaction-isolation)
- 確度: 実測
- 最小再現: [Case 5](results/tidb/case5_S_run1_20261203-171638.txt)

<a id="no-2"></a>
### No. 2 オフセットの無い timestamptz の入力が UTC として扱われる

オフセットの無い日時の文字列を timestamptz に変換すると、セッションの TimeZone に関係なく UTC の時刻として扱う。psql で `SET TIME ZONE 'Asia/Tokyo'` を実行してから `'2026-12-03 12:00:00'` を入れると、PostgreSQL は東京の 12:00（エポック秒 1796266800）を保存し、TiDB は UTC の 12:00（東京の 21:00、1796299200）を保存する。エラーは出ない。リテラル、`::timestamp` を経由した値、timestamp の列からの代入、PREPARE の引数のどれでも同じだった。オフセット付きの入力と `date` からの変換は正しく保存される。同じセッションで `WHERE t = '2026-12-03 12:00:00'` と検索すると、ずれて入った行に一致し、正しく入った行には一致しない。

移行したアプリへの影響として、pgJDBC（JVM のタイムゾーンは Asia/Tokyo）で `setObject(LocalDateTime)`、`setString`、SQL 文中のリテラルを使って入れた値も9時間ずれた。URL の `options` か `SET TIME ZONE` でセッションを Asia/Tokyo にしても同じで、No. 7 の問題が無くても起きる（第3ラウンド）。`setTimestamp` と `setObject(OffsetDateTime)` では正しく保存される。`setString` については No. 46 を参照。

- 危険度: S
- レイヤー: 3（意味）
- 公式記載: 個別記載あり（Session Parameters のページ: セッションのタイムゾーンは TIMESTAMPTZ の値の解釈に影響する。実測と食い違う）。根拠: [Session Parameters のページの Time zone](https://docs.pingcap.com/tidbcloud/pg-session-parameters/#time-zone)
- 確度: 実測
- 最小再現: [r2_probe_tz](results/tidb/r2_probe_tz_20261204-054619.txt)（主証拠）、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt)
- 影響を受ける構成: 差が出たのは、セッションを Asia/Tokyo にした psql、JVM を Asia/Tokyo にした pgJDBC（第3・第4ラウンド）、JVM を UTC にして接続後に `SET TIME ZONE 'Asia/Tokyo'` を送った pgJDBC。JVM とセッションがどちらも UTC のとき（`SET TIME ZONE 'UTC'` を送った psql と、JVM を UTC にした pgJDBC でそのまま接続した場合と、URL に `stringtype=unspecified` を付けて `setString` で入れた場合）は差が出なかった。[ROUND6-RESULTS.md](ROUND6-RESULTS.ja.md)

<a id="no-3"></a>
### No. 3 NUMERIC が約29桁を超える値をエラーにせず丸める

NUMERIC の有効桁は約29桁で、それを超える値をエラーにせず丸めて保存する。NUMERIC(38,20) の列に `123456789012345678.12345678901234567890` を入れると `123456789012345678.12345678901` になる。精度を指定しない NUMERIC の列でも、小数部が40桁の値が28桁になる。精度やスケールを大きく宣言しても、この上限は変わらない。比べる側の定数も同じように丸められるので、SQL の `=` で比べると一致する。整数部が上限を超える値はエラーになる（No. 19）。

- 危険度: S
- レイヤー: 3（意味）
- 公式記載: 個別記載あり（係数は96ビット、小数部は28桁まで、宣言した精度にかかわらず適用されること、丸めの例）。根拠: [型のページの Numeric types](https://docs.pingcap.com/tidbcloud/pg-data-types/#numeric-types)
- 確度: 実測
- 最小再現: [r2_probe_numlit](results/tidb/r2_probe_numlit_20261204-055854.txt)

<a id="no-4"></a>
### No. 4 ENUM の比較演算子と MIN／MAX がラベルの文字列の順になる

ENUM の比較演算子、MIN／MAX、greatest／least が、宣言の順ではなくラベルの文字列の順で比べる。`p > 'low'` は、PostgreSQL では medium と high、TiDB では medium だけを返す。`priority >= 'medium'` で抽出すると high が漏れる（シナリオ4）。索引を作っても同じ。`ALTER TYPE ... ADD VALUE` に BEFORE／AFTER を付けると、`pg_enum.enumsortorder` は宣言の順に振り直されるが、比較は文字列の順のまま。

- 危険度: A
- レイヤー: 3（意味）
- 公式記載: 個別記載あり（Limits and Constraints のページ: 比較と並べ替えには、宣言の順ではなくラベルの文字列を使う。MIN／MAX と greatest／least は挙げていない。互換性ページは並び順についての1文だけ）。根拠: [Limits and Constraints のページの Custom type constraints](https://docs.pingcap.com/tidbcloud/pg-limits-constraints/#custom-type-constraints)、[互換性ページの DDL and schema behavior](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#ddl-and-schema-behavior)
- 確度: 実測
- 最小再現: [Case 2](results/tidb/case2_enum_20261203-171601.txt)、[r2_p1_enum](results/tidb/r2_p1_enum_20261204-053724.txt)

<a id="no-5"></a>
### No. 5 ENUM の ORDER BY がラベルの文字列の順になる

ENUM の ORDER BY がラベルの文字列の順（high → low → medium）になる。PostgreSQL は宣言の順（low → medium → high）。

- 危険度: A
- レイヤー: 3（意味）
- 公式記載: 個別記載あり。根拠: [互換性ページの DDL and schema behavior](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#ddl-and-schema-behavior)、[Limits and Constraints のページの Custom type constraints](https://docs.pingcap.com/tidbcloud/pg-limits-constraints/#custom-type-constraints)
- 確度: 実測
- 最小再現: [Case 2](results/tidb/case2_enum_20261203-171601.txt)

<a id="no-6"></a>
### No. 6 timestamptz を文字列にすると UTC の時刻でオフセットが付かない

timestamptz を `::text`、`CAST(... AS varchar)`、`||`、`concat()`、`format()` で文字列にすると、セッションの TimeZone に関係なく、UTC の時刻をオフセット無しで返す。Asia/Tokyo のセッションで東京の 21:00 の値を文字列にすると `2026-12-03 12:00:00` になる（PostgreSQL は `2026-12-03 21:00:00+09`）。列の値をそのまま返すときと、`to_char`、`to_json`、`json_build_object`、`row_to_json`、`json_agg` の結果は PostgreSQL と同じ。

- 危険度: A
- レイヤー: 3（意味）
- 公式記載: 個別記載あり（Session Parameters のページ: セッションのタイムゾーンは TIMESTAMPTZ の値の表示に影響する。実測と食い違う）。根拠: [Session Parameters のページの Time zone](https://docs.pingcap.com/tidbcloud/pg-session-parameters/#time-zone)
- 確度: 実測
- 最小再現: [r2_probe_tztext](results/tidb/r2_probe_tztext_20261204-060253.txt)、[P1Jdbc の 6](results/tidb/p1jdbc_20261204-053912.txt)
- 影響を受ける構成: 測った3つの構成のどれでも差が出た。セッションを Asia/Tokyo にした psql（第2ラウンド）、JVM を UTC にして `SET TIME ZONE 'Asia/Tokyo'` を送った pgJDBC（第2ラウンドの `P1Jdbc` の 6）、`SET TIME ZONE 'UTC'` を送った psql の3つ。UTC のセッションでは、TiDB が `2026-12-03 12:00:00`、PostgreSQL が `2026-12-03 12:00:00+00` を返し、オフセットの有無が違った。JVM を Asia/Tokyo にした pgJDBC では測っていない。[ROUND6-RESULTS.md](ROUND6-RESULTS.ja.md)

<a id="no-7"></a>
### No. 7 接続時の TimeZone パラメータを使わず、pgJDBC のセッションが UTC で始まる

pgJDBC で接続したセッションの TimeZone が、JVM のタイムゾーンではなく UTC になる。JVM を Asia/Tokyo にして接続した直後の `SHOW TimeZone` は、PostgreSQL が `Asia/Tokyo`、TiDB が `UTC` を返す。

そのまま接続した場合、セッションのタイムゾーンを使う計算は UTC で行われることになる。timestamp の列の `DEFAULT LOCALTIMESTAMP` は、そのまま接続すると UTC の時刻（`LocalDateTime.now()` より約9時間前。分単位に丸めた差が -32400 秒）で入り、セッションを Asia/Tokyo にすると東京の時刻で入った（第4ラウンド）。日付の境目、`to_char`、`extract(hour ...)` などの計算は JDBC から試していない。

JVM が Asia/Tokyo のとき、URL に `options=-c%20TimeZone=Asia/Tokyo` を付けた接続 (ii) では、接続直後の `SHOW TimeZone` が両方とも `Asia/Tokyo` だった（第3ラウンド）。JVM が UTC のときは、PostgreSQL 17 が `UTC`、TiDB が `Asia/Tokyo` だった（第6ラウンド）。接続後に `SET TIME ZONE 'Asia/Tokyo'` を送る接続 (iii) では、JVM がどちらのときも両方とも `Asia/Tokyo` になった（第3・第6ラウンド）。

PostgreSQL では `options` で JVM のタイムゾーンと違う TimeZone を指定しても、セッションは JVM のタイムゾーンになる（第6ラウンドの (ii)）。JVM がどちらのときも2つのデータベースで同じ TimeZone になった接続は、接続後に `SET TIME ZONE` を送る (iii) だけだった。ただし、セッションを Asia/Tokyo にしても No. 2 と No. 45 のずれは残る。

次の説明はソースから読んだもので、測ったのは上の結果だけ。pgJDBC 42.7.15 は起動パケットに JVM のタイムゾーンを `TimeZone` として必ず入れ、URL の `options` は別のパラメータとして送る（[`ConnectionFactoryImpl.getParametersForStartup`](https://github.com/pgjdbc/pgjdbc/blob/REL42.7.15/pgjdbc/src/main/java/org/postgresql/core/v3/ConnectionFactoryImpl.java#L465-L502)）。PostgreSQL 17.12 は起動パケットの `options` をほかのパラメータと分けて持ち（[`ProcessStartupPacket`](https://github.com/postgres/postgres/blob/REL_17_12/src/backend/tcop/backend_startup.c#L742-L786)）、`options` の `-c` を先に、ほかのパラメータを後に設定する（[`process_startup_options`](https://github.com/postgres/postgres/blob/REL_17_12/src/backend/utils/init/postinit.c#L1262-L1318)）。どちらも同じ優先度（`PGC_S_CLIENT`）で設定され、後から設定した値が残るので、セッションは JVM のタイムゾーンになる。TiDB のソースは読んでいない。上の結果からは、TiDB は起動パケットの `TimeZone` を使わず、`options` の `-c` は使っていると読める。

- 危険度: A
- レイヤー: 1（接続）
- 公式記載: 一般的な記載のみ（Session Parameters のページに `timezone` の既定値 `UTC`。接続時に送る TimeZone を使わないことは書いていない）。根拠: [Session Parameters のページの Common PostgreSQL-compatible parameters](https://docs.pingcap.com/tidbcloud/pg-session-parameters/#common-postgresql-compatible-parameters)
- 確度: 一部実測
- 最小再現: [TzJdbc](results/tidb/r2_tz_jdbc_20261204-054802.txt)、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt)
- 影響を受ける構成: JVM を Asia/Tokyo にしたときに差が出た。JVM を UTC にすると、そのまま接続した直後の `SHOW TimeZone` は両方とも `UTC`、`SET TIME ZONE 'Asia/Tokyo'` のあとは両方とも `Asia/Tokyo` で、差が出なかった。URL に `options` を付けた接続 (ii) では、JVM が UTC のときに差が出た。[ROUND6-RESULTS.md](ROUND6-RESULTS.ja.md)

<a id="no-8"></a>
### No. 8 `to_char` の日時の書式の一部を正しく扱わない

`to_char` の日時の書式のうち、`HH12`、`AM`、`Day`、`Mon`、`FM`、`IYYY`、`IW`、`ID`、`DDD`、`Q` を正しく扱わない。書式の文字をそのまま出すか、一部だけを置き換える。`'FMMonth FMDD'` は `F12onth FM03` になり、`'YYYY/MM/DD HH12:MI AM'` で 21:05 を出力すると `2026/12/03 HH12:05 AM` になる（PostgreSQL は `2026/12/03 09:05 PM`）。エラーは出ない。`YYYY-MM-DD HH24:MI:SS.MS` の書式と、数値の `to_char` は PostgreSQL と同じ。

- 危険度: A
- レイヤー: 3（意味）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [r2_p1_datetime の 4](results/tidb/r2_p1_datetime_20261204-053800.txt)

<a id="no-9"></a>
### No. 9 CHAR(n) を VARCHAR として扱い、空白で埋めない

CHAR(n) を VARCHAR として扱い、空白で埋めない。`'a'::char(3) = 'a  '` が f（PostgreSQL は t）。`'ab '` を入れると末尾の空白が残る。`octet_length('a'::char(3))` が 1（PostgreSQL は 3）。`pg_typeof`、information_schema、JDBC でも VARCHAR として見える。

- 危険度: A
- レイヤー: 3（意味）
- 公式記載: 個別記載あり（空白で埋めないこと、空白で埋めた文字列との比較の結果が違う場合があること）。根拠: [互換性ページの Data types](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#data-types)
- 確度: 実測
- 最小再現: [r2_p1_types の 5](results/tidb/r2_p1_types_20261204-053736.txt)

<a id="no-10"></a>
### No. 10 `FOR KEY SHARE` がコミット前の非キー列の UPDATE を待つ

`FOR KEY SHARE` が、ほかのセッションがまだコミットしていない非キー列の UPDATE を待つ。PostgreSQL は待たない。READ COMMITTED では、TiDB は待ったあとに WHERE を新しい値で判定して0行を返し、PostgreSQL は待たずにコミット済みの行を返す。REPEATABLE READ では、TiDB は待ったあとに古い行を返す（返す行は PostgreSQL と同じ）。

待ったあとの結果はそれぞれの分離レベルの動きとして矛盾がなく、PostgreSQL との違いは待つかどうかなので B にした。待つ場面が増えるので、ロック待ちのタイムアウトやデッドロックの起き方が変わる可能性がある（試していない）。

- 危険度: B
- レイヤー: 5（トランザクション）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [READ COMMITTED](results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt)、[REPEATABLE READ](results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt)

<a id="no-11"></a>
### No. 11 REPEATABLE READ のロックを取る読み取りが古い値で成功する

REPEATABLE READ で、スナップショットを取ったあとにほかのセッションが変更してコミットした行を、ロックを取る読み取りで読むと、古い値を返して成功する。`40001` は COMMIT のときに出る。PostgreSQL はその読み取りの文で `40001` を返す。`FOR UPDATE`、`FOR NO KEY UPDATE`、`FOR SHARE`、`NOWAIT`、`SKIP LOCKED` のどれでも同じだった。古い値を返した `FOR UPDATE` も行ロックは取っている（3つ目のセッションの UPDATE が待った）。

Aurora DSQL でも、`FOR UPDATE` はほかのセッションが変更する前の値を返し、`40001` は COMMIT で出た。TiDB はほかのセッションの COMMIT まで待ってから古い値を返し、DSQL は待たなかった（[ROUND5-RESULTS.md](ROUND5-RESULTS.ja.md)。DSQL で試したのは `FOR UPDATE` だけ）。

- 危険度: B
  - 古い値を読んでから COMMIT で失敗するまでの間に外部への副作用がある処理では、A 相当として扱う。PostgreSQL の REPEATABLE READ では、ロックを取る読み取りの文の時点で `40001` になるので、副作用がその文より後にあれば、実行される前に止まる
- レイヤー: 5（トランザクション）
- 公式記載: 一般的な記載のみ（明示的な行ロックを使えば特定の不変条件を守れる、という一般的な説明）。根拠: [互換性ページの Transaction isolation](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#transaction-isolation)
- 確度: 実測
- 最小再現: [mr-forupdate](results/tidb/mr-forupdate_RR_run1_20261203-172641.txt)、[FOR NO KEY UPDATE](results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt)、[SKIP LOCKED](results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt)、[3つ目のセッション](results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt)

<a id="no-12"></a>
### No. 12 REPEATABLE READ の UPDATE がスナップショットの値で成功する

REPEATABLE READ で、No. 11 と同じ状況の UPDATE（条件付き、`version` 列を使う楽観ロック、`RETURNING` 付き）が、スナップショットの値で条件を判定して `UPDATE 1` を返す。`RETURNING` もスナップショットの値から計算した値を返す。`INSERT ... ON CONFLICT DO UPDATE` は、スナップショットに無い行（ほかのセッションがコミットしたもの）との衝突として扱い、その行の値から更新して `INSERT 0 1` を返す。どの場合も `40001` は COMMIT のときに出る。PostgreSQL はその文で `40001` を返す。最終的なデータは同じで、Lost Update は起きない。

Aurora DSQL でも、UPDATE はスナップショットの値で条件を判定して `UPDATE 1` を返し、`40001` は COMMIT で出た。ほかのセッションがまだコミットしていない場合（最小再現の RETURNING）、TiDB の UPDATE はその COMMIT まで待ち、DSQL は待たなかった。コミットを終えていた場合（`version` 列）は、どちらも待たなかった（[ROUND5-RESULTS.md](ROUND5-RESULTS.ja.md)。DSQL で試したのはこの2つだけ）。

- 危険度: B
  - 古い値を読んでから COMMIT で失敗するまでの間に外部への副作用がある処理では、A 相当として扱う。PostgreSQL の REPEATABLE READ では、UPDATE（`INSERT ... ON CONFLICT DO UPDATE` を含む）の文の時点で `40001` になるので、副作用がその文より後にあれば、実行される前に止まる
- レイヤー: 5（トランザクション）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [Case 7-1](results/tidb/case7-1_RR_run1_20261203-171901.txt)、[RETURNING](results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt)、[version 列](results/tidb/r2-version_RR_run1_20261203-185954.txt)、[ON CONFLICT](results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt)

<a id="no-13"></a>
### No. 13 ロックを取る読み取りだけのトランザクションの COMMIT が失敗する

REPEATABLE READ で、ロックを取る読み取りだけをして何も書かないトランザクションの COMMIT が `40001` になる。普通の SELECT だけなら COMMIT は成功する（PostgreSQL と同じ）。

- 危険度: B
- レイヤー: 5（トランザクション）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [mr-forupdate-nowrite](results/tidb/mr-forupdate-nowrite_RR_run1_20261203-172902.txt)、[普通の SELECT](results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt)

<a id="no-14"></a>
### No. 14 PostgreSQL では通る2つの組み合わせが COMMIT で失敗する

REPEATABLE READ で、PostgreSQL では成功する次の2つの組み合わせが、TiDB では COMMIT で `40001` になる。1つは、相手が `FOR UPDATE` で読んだだけで何も書かずにコミットした行を、待ったあとに更新した場合。もう1つは、相手が非キー列を変更した行を `FOR KEY SHARE` で読んだ場合。

- 危険度: B
- レイヤー: 5（トランザクション）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [r2-cx-lockonly](results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt)、[r2-lockchanged-keyshare](results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt)

<a id="no-15"></a>
### No. 15 Spring の一部の設定で COMMIT 時の `40001` が再試行されない

No. 12 の COMMIT のときの `40001` は、Spring の DataSourceTransactionManager では `TransactionSystemException` になり、`ConcurrencyFailureException` を対象にした `@Retryable` が再試行しない。JPA と JdbcTransactionManager は `CannotAcquireLockException` に変換するので、再試行される（追加1）。

- 危険度: B
- レイヤー: 5（トランザクション）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [Spring の retry](results/tidb/spring_all_defaultschema_20261203-222146.txt)

<a id="no-16"></a>
### No. 16 テーブル制約の違反で、エラーの制約名などの欄が空になる

テーブル制約の違反（`23505`、`23503`、`23502`、`23514`）で、エラーの SCHEMA、TABLE、COLUMN、CONSTRAINT の欄が空になる。メッセージ本文には制約名が入る。pgJDBC の `getServerErrorMessage().getConstraint()` が `null` を返すので、制約名で分岐するコードは汎用のメッセージを出す分岐に進む（シナリオ5）。Hibernate の `getConstraintName()` は制約名を返す。ドメインの CHECK の違反では、SCHEMA、DATATYPE、CONSTRAINT の欄に値が入る。

- 危険度: B
- レイヤー: 4（メタデータ）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [エラーの全欄](results/tidb/errfields_20261203-182028.txt)

<a id="no-17"></a>
### No. 17 `UNIQUE DEFERRABLE` を受け付けるが、検査を遅らせない

`UNIQUE DEFERRABLE` を受け付けるが、文の終わりや COMMIT まで検査を遅らせない挙動を観測した。2行の値を入れ替えると、INITIALLY IMMEDIATE では1つの UPDATE が `23505` になる（PostgreSQL は文の終わりに検査して通す）。INITIALLY DEFERRED で2つの UPDATE に分けると、最初の UPDATE で `23505` になる（PostgreSQL は COMMIT のときに検査して通す）（追加2）。

- 危険度: B
- レイヤー: 3（意味）
- 公式記載: 記載なし（検査を遅らせることの記載は外部キーだけ）。根拠: [互換性ページの DDL and schema behavior](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#ddl-and-schema-behavior)
- 確度: 実測
- 最小再現: [r2_ddl の 5](results/tidb/r2_ddl_20261203-215402.txt)

<a id="no-18"></a>
### No. 18 列に入れない式では SMALLINT の範囲外の値が通る

列に入れない式では、SMALLINT の範囲外の値がそのまま返る。`SELECT 32768::smallint` は 32768、`32767::smallint + 1::smallint` は 32768、`'40000'::smallint` は 40000、`pg_typeof(32768::smallint)` は integer を返す。JDBC の ResultSetMetaData でも `v::smallint` は int4 になる。PostgreSQL はどれも `22003` を返す（型は smallint）。列に入れると TiDB も `22003` になるので、エラーの出る場所が、式から列への書き込みに移る。

- 危険度: B
- レイヤー: 3（意味）
- 公式記載: 個別記載あり（範囲は強制されない、明示的なキャストは代入より緩い）。`pg_typeof` が integer になることは記載なし。根拠: [互換性ページの Data types](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#data-types)、[型のページの Supported data types](https://docs.pingcap.com/tidbcloud/pg-data-types/#supported-data-types)、[型のページの Type casts](https://docs.pingcap.com/tidbcloud/pg-data-types/#type-casts)
- 確度: 実測
- 最小再現: [列に入れない式](results/tidb/probe_smallint2_20261203-173056.txt)、[r2_p1_types の 1、2](results/tidb/r2_p1_types_20261204-053736.txt)

<a id="no-19"></a>
### No. 19 NUMERIC の上限超えと NaN、Infinity が `22P02` になる

整数部が `79228162514264337593543950335`（2 の 96 乗から 1 を引いた値）を超える NUMERIC の値と、`1e29` 以上の指数表記のリテラルが `22P02 invalid input syntax for type numeric` になる。メッセージは構文の誤りとしていて、上限を超えたことは書いていない。桁の多い積（`1e20::numeric * 1e20`）は `22003` になる。PostgreSQL はどれも値を返す。`'NaN'::numeric` と `'Infinity'::numeric` も `22P02` になる。

- 危険度: B
- レイヤー: 3（意味）
- 公式記載: 個別記載あり（整数の上限）。NaN、Infinity、エラーの種類は記載なし。根拠: [型のページの Numeric types](https://docs.pingcap.com/tidbcloud/pg-data-types/#numeric-types)
- 確度: 実測
- 最小再現: [r2_probe_numlit](results/tidb/r2_probe_numlit_20261204-055854.txt)、[r2_p1_numeric の 4](results/tidb/r2_p1_numeric_20261204-053746.txt)

<a id="no-20"></a>
### No. 20 時刻が 24:00:00 の timestamp が `22P02` になる

`'2026-12-03 24:00:00'::timestamp` が `22P02` になる。PostgreSQL は翌日の 0 時として受け付ける。

- 危険度: B
- レイヤー: 3（意味）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [r2_p1_datetime の 5](results/tidb/r2_p1_datetime_20261204-053800.txt)

<a id="no-21"></a>
### No. 21 括弧なしの `current_schema` と `current_role` が構文エラーになる

括弧なしの `current_schema` と `current_role` が `42601` の構文エラーになる。`current_schema()`、`CURRENT_USER`、`session_user`、`current_catalog` などは通る。Flyway 12.11.0 は起動時に `SELECT current_schema` を送るので、設定を足さないと Spring Boot のアプリが起動しない（シナリオ6）。`spring.flyway.default-schema=public` を設定すると起動する。

- 危険度: C
- レイヤー: 2（構文）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [括弧なしの関数](results/tidb/r2_probe_sqlfuncs_20261203-221738.txt)、[Spring の起動](results/tidb/spring_all_20261203-221515.txt)

<a id="no-22"></a>
### No. 22 `EXCLUDE USING gist` が構文エラーになる

`EXCLUDE USING gist` が `42601` の構文エラーになり、テーブルが作られない（シナリオ15）。

- 危険度: C
- レイヤー: 2（構文）
- 公式記載: 一般的な記載のみ（GiST に対応していないことは書かれている。EXCLUDE 制約は挙げられていない）。根拠: [互換性ページの Indexes](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#indexes)
- 確度: 実測
- 最小再現: [r2_ddl の 7](results/tidb/r2_ddl_20261203-215402.txt)

<a id="no-23"></a>
### No. 23 OVERRIDING SYSTEM VALUE が構文エラーになる

`INSERT ... OVERRIDING SYSTEM VALUE` が `42601` の構文エラーになる。`GENERATED ALWAYS AS IDENTITY` の列は作れて、値を指定した INSERT は PostgreSQL と同じく `428C9` になる。

- 危険度: C
- レイヤー: 2（構文）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [r2_ddl の 9](results/tidb/r2_ddl_20261203-215402.txt)

<a id="no-24"></a>
### No. 24 制約定義の文字列が正規化されない

制約定義の文字列が正規化されない。`pg_get_constraintdef` と `\d` は `CHECK (price > 0)` を返し、PostgreSQL は `CHECK ((price > (0)::numeric))` を返す。`information_schema.check_constraints` の `check_clause` も同じ。pg_dump が出力する CHECK と VIEW の式も括弧の少ない形になる（そのダンプは PostgreSQL 17 に復元できた）。定義を文字列で比べるスキーマ差分ツールは、差分があると判定する可能性がある。

- 危険度: C
- レイヤー: 4（メタデータ）
- 公式記載: 一般的な記載のみ（カタログは PostgreSQL と同一ではない）。根拠: [互換性ページの System catalogs and tooling](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#system-catalogs-and-tooling)
- 確度: 実測
- 最小再現: [Case 3](results/tidb/case3_check_20261203-171614.txt)、[pg_dump](results/tidb/r2_p1_dump_20261204-053956.txt)

<a id="no-25"></a>
### No. 25 information_schema に NOT NULL 制約の行が無い

`information_schema.table_constraints` と `check_constraints` に NOT NULL の行が無い。PostgreSQL 17 は `2200_..._not_null`、18 は `products_id_not_null` の名前で出す。

- 危険度: C
- レイヤー: 4（メタデータ）
- 公式記載: 一般的な記載のみ（カタログは PostgreSQL と同一ではない）。根拠: [互換性ページの System catalogs and tooling](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#system-catalogs-and-tooling)
- 確度: 実測
- 最小再現: [Case 3](results/tidb/case3_check_20261203-171614.txt)、[r2_p1_meta の 2](results/tidb/r2_p1_meta_20261204-053852.txt)

<a id="no-26"></a>
### No. 26 `enum_range` などの ENUM の関数が無い

`enum_range`、`enum_first`、`enum_last` が `42883`（関数が無い）。

- 危険度: C
- レイヤー: 2（構文）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [r2_p1_enum の 4](results/tidb/r2_p1_enum_20261204-053724.txt)

<a id="no-27"></a>
### No. 27 書式を取る `to_date` と `to_timestamp` が無い

`to_date(text, text)` と `to_timestamp(text, text)` が `42883`（関数が無い）。

- 危険度: C
- レイヤー: 2（構文）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [r2_p1_datetime の 4](results/tidb/r2_p1_datetime_20261204-053800.txt)

<a id="no-28"></a>
### No. 28 `DatabaseMetaData` の3つの API が失敗する

pgJDBC の `DatabaseMetaData` の `getPrimaryKeys`、`getIndexInfo`、`getBestRowIdentifier` が `42883` になる（`information_schema._pg_expandarray` が無いため）。`getTables`、`getColumns`、`getImportedKeys`、`getExportedKeys`、`getCrossReference`、権限の2つ、`getTypeInfo` は PostgreSQL と同じ行を返す。どのツールがこの3つを呼ぶかは確かめていない。Hibernate の `ddl-auto=validate` は通った。

- 危険度: C
- レイヤー: 4（メタデータ）
- 公式記載: 一般的な記載のみ（カタログは一部しか実装されていない、ツールは使う前に確かめるべき、という記載）。根拠: [互換性ページの System catalogs and tooling](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#system-catalogs-and-tooling)
- 確度: 実測
- 最小再現: [MetaJdbc](results/tidb/r2_meta_jdbc_20261204-055422.txt)

<a id="no-29"></a>
### No. 29 照合順序が `C` で、text が文字コードの順に並ぶ

データベースの照合順序が `C` で、text の ORDER BY と大小比較が文字コードの順になる（`'a' < 'B'` が f になり、大文字が小文字より前に並ぶ）。比べた PostgreSQL のコンテナは `en_US.utf8`。PostgreSQL でもデータベースを `C` で作れば同じ順になるので、既定の設定の違いとして危険度を C にした。

- 危険度: C
- レイヤー: 3（意味）
- 公式記載: 個別記載あり（Limits and Constraints のページ: 照合順序を明示しないテキストはバイト単位の順になる）。根拠: [Limits and Constraints のページの Collation constraints](https://docs.pingcap.com/tidbcloud/pg-limits-constraints/#collation-constraints)
- 確度: 実測
- 最小再現: [r2_p1_ident の 3、4](results/tidb/r2_p1_ident_20261204-053820.txt)

<a id="no-30"></a>
### No. 30 `statement_timeout` などの既定値が違う

既定の `statement_timeout` が 12 時間（`43200000ms`）、`idle_in_transaction_session_timeout` が 5 分（`300000ms`）になっている。PostgreSQL の既定はどちらも 0（無制限）。トランザクションを開いたまま5分止まる処理は、既定のままなら接続を切られるはず（5分待つ実験はしていない。1秒に設定したときに `25P03` で切られることは PostgreSQL と同じだった）。

公式ドキュメントの既定値（`statement_timeout` は60秒、アイドル状態のトランザクションは 600 秒）とも違う。インスタンスごとの設定で上書きされている可能性があり、どちらが本来の既定値かは確かめていない。

- 危険度: C
- レイヤー: 1（接続）
- 公式記載: 個別記載あり（Session Parameters と Limits and Constraints のページ。既定値が実測と違う）。根拠: [Session Parameters のページの Common PostgreSQL-compatible parameters](https://docs.pingcap.com/tidbcloud/pg-session-parameters/#common-postgresql-compatible-parameters)、[Session Parameters のページの Statement timeout](https://docs.pingcap.com/tidbcloud/pg-session-parameters/#statement-timeout)、[Limits and Constraints のページの Engine limits](https://docs.pingcap.com/tidbcloud/pg-limits-constraints/#engine-limits)
- 確度: 一部実測
- 最小再現: [r2_p1_session の 4、5](results/tidb/r2_p1_session_20261204-053840.txt)

<a id="no-31"></a>
### No. 31 `pg_constraint` に NOT NULL の行がある

`pg_constraint` に NOT NULL の行（contype `n`、`products_id_not_null`）がある。PostgreSQL 17 には無く、18 にはある。定義の文字列は 18 が `NOT NULL id`、TiDB が `NOT NULL`。

- 危険度: D
- レイヤー: 4（メタデータ）
- 公式記載: 一般的な記載のみ（カタログは PostgreSQL と同一ではない）。根拠: [互換性ページの System catalogs and tooling](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#system-catalogs-and-tooling)
- 確度: 実測
- 最小再現: [Case 3](results/tidb/case3_check_20261203-171614.txt)

<a id="no-32"></a>
### No. 32 SERIALIZABLE が警告付きで REPEATABLE READ に下がる

SERIALIZABLE を指定すると、BEGIN でも `SET SESSION CHARACTERISTICS` でも `WARNING 01000: SERIALIZABLE has been downgraded to REPEATABLE READ` を出し、`SHOW` は `repeatable read` を返す。JDBC では `setTransactionIsolation` のあとに Connection の警告にこの警告が入り、`getTransactionIsolation()` は 4 を返す。

- 危険度: D
- レイヤー: 5（トランザクション）
- 公式記載: 個別記載あり（REPEATABLE READ に下げることと警告）。警告の文言と、SET のときにも出ることは記載なし。根拠: [互換性ページの Transaction isolation](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#transaction-isolation)
- 確度: 実測
- 最小再現: [Case 4](results/tidb/case4_serializable_20261203-171619.txt)、[Case 8](results/tidb/case8_isowarn_20261203-172206.txt)

<a id="no-33"></a>
### No. 33 式の UNIQUE インデックスの違反で、DETAIL の式が空になる

式の UNIQUE インデックス（`lower(email)`）の違反で、DETAIL が `Key ()=(foo) already exists.` になり、式の部分が空になる。PostgreSQL は `Key (lower(email))=(foo)`。

- 危険度: D
- レイヤー: 4（メタデータ）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [r2_ddl の 2](results/tidb/r2_ddl_20261203-215402.txt)

<a id="no-34"></a>
### No. 34 その他のエラーの DETAIL と HINT の違い

その他のエラーの DETAIL と HINT の違い。`NULLS NOT DISTINCT` の DETAIL が `(NULL)`（PostgreSQL は `(null)`）。`WITH CHECK OPTION` の違反、NUMERIC の桁あふれ、デッドロックで DETAIL が無い（デッドロックは HINT も無い）。

- 危険度: D
- レイヤー: 4（メタデータ）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [r2_ddl](results/tidb/r2_ddl_20261203-215402.txt)、[エラーの全欄](results/tidb/errfields_20261203-182028.txt)

<a id="no-35"></a>
### No. 35 エラーに LOCATION の欄、LINE と CONTEXT の行が無い

エラーに LOCATION（ソースのファイル、行、関数）の欄が無い。psql の `LINE` と `^` の行（エラーの位置）と、`CONTEXT` の行（ロック待ちのタイムアウトで PostgreSQL が出す `while updating tuple`）も無い。

- 危険度: D
- レイヤー: 4（メタデータ）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [エラーの全欄](results/tidb/errfields_20261203-182028.txt)、[r2_p1_ident の 1](results/tidb/r2_p1_ident_20261204-053820.txt)、[p1-lock-timeout](results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt)

<a id="no-36"></a>
### No. 36 SMALLINT の列の範囲外のエラーのメッセージが違う

SMALLINT の列に範囲外の値を入れたときのメッセージが違う。文字列リテラルと COPY では `smallint out of range` になる（PostgreSQL は `value "32768" is out of range for type smallint`）。bigint の 2147483648 では `integer out of range` になる（PostgreSQL は `smallint out of range`）。SQLSTATE はどれも `22003` で同じ。

- 危険度: D
- レイヤー: 4（メタデータ）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [列に入る経路](results/tidb/probe_smallint_20261203-173042.txt)

<a id="no-37"></a>
### No. 37 デッドロックで `40P01` を受け取るセッションが違う

デッドロック（A が行1→行2、B が行2→行1）で、`40P01` を受け取るセッションが違う。PostgreSQL では先に待ち始めた A が、TiDB ではあとから循環を作った B が受け取る。どちらのデータベースでも、片方が `40P01` になり、もう片方は成功する。どちらを失敗させるかはアプリが当てにしてよい仕様ではないので、互換性の欠陥ではなく、実装による違いの観測として載せた。

- 危険度: D
- レイヤー: 5（トランザクション）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [エラーの全欄](results/tidb/errfields_20261203-182028.txt)

<a id="no-38"></a>
### No. 38 トランザクションの外の COMMIT や ROLLBACK で警告が出ない

トランザクションの外で COMMIT や ROLLBACK を送っても、`WARNING 25P01: there is no transaction in progress` が出ない。

- 危険度: D
- レイヤー: 2（構文）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [r2_txerror](results/tidb/r2_txerror_20261203-215306.txt)

<a id="no-39"></a>
### No. 39 `DROP TYPE IF EXISTS` で NOTICE が出ない

存在しない型に `DROP TYPE IF EXISTS` を実行しても NOTICE が出ない。`DROP TABLE IF EXISTS` では出る。

- 危険度: D
- レイヤー: 2（構文）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [DROP TYPE](results/tidb/probe_droptype_20261203-173242.txt)

<a id="no-40"></a>
### No. 40 `DROP DOMAIN` とロールの `GRANT` の応答タグが違う

応答タグが違う。`DROP DOMAIN` の応答が `DROP TYPE`、ロールの `GRANT` の応答が `GRANT` になる（PostgreSQL は `GRANT ROLE`）。

- 危険度: D
- レイヤー: 2（構文）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [r2_ddl の 11](results/tidb/r2_ddl_20261203-215402.txt)、[r2_rls](results/tidb/r2_rls_20261203-222956.txt)

<a id="no-41"></a>
### No. 41 REAL を DOUBLE PRECISION として扱う

REAL を DOUBLE PRECISION として扱う。`r = 0.1` が t（PostgreSQL は f）、`0.1::real + 0.2::real` が `0.30000000000000004`（PostgreSQL は `0.3`）、`'1e39'::real` が `1e+39`（PostgreSQL は `22003`）。JDBC の `getObject` が Float ではなく Double を返す。

等価比較の真偽と演算の結果が変わり、PostgreSQL では範囲外になる値が通るので A にした。危険度は、公式に記載があるかどうかとは別に、実務への影響で付けた（No. 9 も同じ）。

- 危険度: A
- レイヤー: 3（意味）
- 公式記載: 個別記載あり。根拠: [互換性ページの Data types](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#data-types)
- 確度: 実測
- 最小再現: [r2_p1_types の 6](results/tidb/r2_p1_types_20261204-053736.txt)、[r2_probe_numlit の 2](results/tidb/r2_probe_numlit_20261204-055854.txt)

<a id="no-42"></a>
### No. 42 date_trunc の型、`SHOW TimeZone` の列名と既定値が違う

`date_trunc('month', DATE ...)` が timestamp を返す（PostgreSQL は timestamptz）。`SHOW TimeZone` の列名が `timezone`、既定の値が `UTC`（比べた PostgreSQL のコンテナは `Etc/UTC`）。

- 危険度: D
- レイヤー: 3（意味）
- 公式記載: 個別記載あり（Session Parameters のページに `timezone` の既定値 `UTC`）。`date_trunc` の型と `SHOW` の列名は記載なし。根拠: [Session Parameters のページの Common PostgreSQL-compatible parameters](https://docs.pingcap.com/tidbcloud/pg-session-parameters/#common-postgresql-compatible-parameters)
- 確度: 実測
- 最小再現: [r2_p1_datetime の 2、3](results/tidb/r2_p1_datetime_20261204-053800.txt)

<a id="no-43"></a>
### No. 43 持っていないアドバイザリーロックを外しても警告が出ない

持っていないアドバイザリーロックを `pg_advisory_unlock` で外そうとしたとき、PostgreSQL は `WARNING 01000: you don't own a lock of type ExclusiveLock` を出す。TiDB は出さない（返す値はどちらも f）。

- 危険度: D
- レイヤー: 2（構文）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [r2_p1_session の 1](results/tidb/r2_p1_session_20261204-053840.txt)

<a id="no-44"></a>
### No. 44 メタデータの細かな違い

メタデータの細かな違い。ResultSetMetaData の ENUM の列の `getColumnTypeName` が `text` を返す（PostgreSQL は型の名前）。`getDatabaseMinorVersion` が 0 を返す。`information_schema.sequences` の `start_value` と `increment` が数値の型になっている（PostgreSQL は文字列の型）。`getFunctions` で `pg_catalog.lower` を検索すると1行を返す（PostgreSQL は3行）。pg_dump の出力に `SET default_table_access_method` が無い。

- 危険度: D
- レイヤー: 4（メタデータ）
- 公式記載: 一般的な記載のみ（カタログは PostgreSQL と同一ではない）。根拠: [互換性ページの System catalogs and tooling](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#system-catalogs-and-tooling)
- 確度: 実測
- 最小再現: [P1Jdbc](results/tidb/p1jdbc_20261204-053912.txt)、[r2_p1_meta](results/tidb/r2_p1_meta_20261204-053852.txt)、[MetaJdbc](results/tidb/r2_meta_jdbc_20261204-055422.txt)、[pg_dump](results/tidb/r2_p1_dump_20261204-053956.txt)

<a id="no-45"></a>
### No. 45 timestamptz を timestamp にすると UTC の日時になる

timestamptz の値を timestamp（タイムゾーンなし）に変換すると、セッションの TimeZone ではなく UTC での日時になる。psql で `SET TIME ZONE 'Asia/Tokyo'` を実行したあと、timestamp の列に `DEFAULT CURRENT_TIMESTAMP` で入った値と `now()::timestamp` は、東京の時刻より 540 分前になる（PostgreSQL は差が0分）。`LOCALTIMESTAMP` と `now() AT TIME ZONE 'Asia/Tokyo'` は東京の時刻を返す。

pgJDBC（JVM のタイムゾーンは Asia/Tokyo）では、そのまま接続しても、URL の `options` や `SET TIME ZONE` でセッションを Asia/Tokyo にしても、`DEFAULT CURRENT_TIMESTAMP` の値が `LocalDateTime.now()` より約9時間前になる（分単位に丸めた差が -32400 秒。第3・第4ラウンド）。同じ `created_at` 列に `setObject(LocalDateTime.now())` で入れた行と比べると、DEFAULT で入った行が約9時間前（同じく -32400 秒）になり、同じ列に基準の違う時刻が混ざる（第4ラウンド。PostgreSQL は差が0）。`DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` では、セッションが UTC でも Asia/Tokyo でも東京の時刻で入った。エラーは出ない。

- 危険度: S
- レイヤー: 3（意味）
- 公式記載: 記載なし（Session Parameters のページの「表示と解釈に影響する」は、timestamp への変換を挙げていない）。根拠: [Session Parameters のページの Time zone](https://docs.pingcap.com/tidbcloud/pg-session-parameters/#time-zone)
- 確度: 実測
- 最小再現: [r3_ts_psql](results/tidb/r3_ts_psql_20261204-104722.txt)、[r4_ts_psql](results/tidb/r4_ts_psql_20261204-190459.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt)
- 影響を受ける構成: 差が出たのは、セッションを Asia/Tokyo にした psql、JVM を Asia/Tokyo にした pgJDBC（第3・第4ラウンド）、JVM を UTC にして接続後に `SET TIME ZONE 'Asia/Tokyo'` を送った pgJDBC。最後の構成では、`DEFAULT CURRENT_TIMESTAMP` から `LocalDateTime.now()` を引いた差が、PostgreSQL では 32400 秒、TiDB では 0 秒だった。JVM とセッションがどちらも UTC のとき（`SET TIME ZONE 'UTC'` を送った psql と、JVM を UTC にした pgJDBC でそのまま接続した場合）は、psql では両方とも0分、pgJDBC では両方とも0秒で、差が出なかった。[ROUND6-RESULTS.md](ROUND6-RESULTS.ja.md)

<a id="no-46"></a>
### No. 46 `setString` で timestamptz の列に書き込める

pgJDBC の `setString` で timestamptz の列に日時の文字列を入れると、PostgreSQL は `42804`（列は timestamp with time zone、式は character varying）で拒否し、TiDB は受け付ける。TiDB では保存される時刻が9時間後にずれる（このずれは No. 2 に含めた）。

URL に `stringtype=unspecified` を付けると PostgreSQL も受け付け、セッションの TimeZone（pgJDBC が JVM から渡した Asia/Tokyo）で東京の 12:00 として保存する。TiDB は同じ指定でも UTC の 12:00（+32400 秒）を保存した（第4ラウンド）。

TiDB で `stringtype` を指定せずに `setString` を使って作ったアプリは、PostgreSQL に移すと `42804` で止まる。PostgreSQL では失敗する文が TiDB では通る違いなので C にした。

- 危険度: C
- レイヤー: 3（意味）
- 公式記載: 記載なし
- 確度: 実測
- 最小再現: [R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt)、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt)
- 影響を受ける構成: `stringtype` を指定しない接続では、測ったどの構成でも、PostgreSQL は `42804` で拒否し、TiDB は受け付けた。URL に `stringtype=unspecified` を付けた接続では、JVM が Asia/Tokyo のとき（第4ラウンド）は保存される時刻が違い、JVM もセッションも UTC のときは両方とも 1796299200（UTC の 12:00）を保存して、差が出なかった。[ROUND6-RESULTS.md](ROUND6-RESULTS.ja.md)

## 公式ドキュメントと実測が食い違うもの

ここに挙げるのは PostgreSQL との差分ではない。TiDB は PostgreSQL と同じ結果を返したが、公式ドキュメントには違う挙動が書かれている。表の各行から、公式ドキュメントの該当する節にリンクした（引用は載せていない）。1つのビルド（`20261201-0dbe462`）で PostgreSQL と同じように動いたからといって、今後もそう動くとは限らない。

| 項目 | 公式の記載 | 実測（PostgreSQL 17 と同じ） | 最小再現 |
|---|---|---|---|
| `DEFERRABLE INITIALLY DEFERRED` の外部キー | 互換性ページ: 受け付けるが、COMMIT ではなく即時に検査する。移行ガイド（英語版と日本語版）: 遅延外部キー検証はサポートしていない。`DEFERRABLE` の外部キーは即時に検証される。根拠: [互換性ページの DDL and schema behavior](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#ddl-and-schema-behavior)、[移行ガイドの Check deferred foreign-key constraints](https://docs.pingcap.com/tidbcloud/import-with-psql/#check-deferred-foreign-key-constraints) | 親の無い子の INSERT は `INSERT 0 1` を返し、COMMIT で `23503` になる。子を先に入れ、同じトランザクションで親を入れると COMMIT が通る。`SET CONSTRAINTS` も PostgreSQL と同じ | [r2_probe_fk](results/tidb/r2_probe_fk_20261203-215735.txt) |
| `FOR EACH STATEMENT` のトリガー | 互換性ページ: 受け付けるが、行単位の意味で実行する。Limits and Constraints のページ: 受け付けるが、現在は行ごとの動作で実行する。根拠: [互換性ページの Triggers](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#triggers)、[Limits and Constraints のページの Trigger constraints](https://docs.pingcap.com/tidbcloud/pg-limits-constraints/#trigger-constraints) | 3行に対する INSERT ... SELECT、UPDATE、DELETE で、文単位トリガーは BEFORE と AFTER がそれぞれ1回ずつ動いた。0行の DELETE でもそれぞれ1回動いた | [r2_probe_trigger](results/tidb/r2_probe_trigger_20261203-221444.txt) |
| SMALLINT の範囲 | 互換性ページと型のページ: PostgreSQL の SMALLINT の範囲は強制されない。根拠: [互換性ページの Data types](https://docs.pingcap.com/tidbcloud/postgresql-compatibility/#data-types)、[型のページの Supported data types](https://docs.pingcap.com/tidbcloud/pg-data-types/#supported-data-types) | 列に入れる値は、UPDATE、INSERT ... SELECT、文字列、COPY のどの経路でも `22003` で拒否される。範囲外の値が通るのは、列に入れない式だけ（No. 18） | [列に入る経路](results/tidb/probe_smallint_20261203-173042.txt) |

## 実務で特に注意する5件

1. **[No. 2](#no-2) オフセットの無い日時が UTC として入る（S）**。日本時間で動くアプリが `LocalDateTime` や日時のリテラルを使うと、保存される時刻が9時間ずれる。セッションのタイムゾーンを Asia/Tokyo にしても直らない。同じ形の文字列で検索すると、ずれて入った行が一致する
2. **[No. 45](#no-45) timestamp の列の `DEFAULT CURRENT_TIMESTAMP` に UTC の時刻が入る（S）**。作成日時を `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP` で持つアプリで、セッションが Asia/Tokyo でも9時間前の時刻が入る。同じ列にアプリが `LocalDateTime` で入れた行と比べると、DEFAULT の行が9時間前になる（第4ラウンド）。DEFAULT を `now() AT TIME ZONE 'Asia/Tokyo'` にすると、TiDB でも東京の時刻で入った
3. **[No. 1](#no-1) SERIALIZABLE で Write Skew が起きる（S）**。SERIALIZABLE に頼って不変条件（当直が1人以上など）を守っているアプリで、両方のトランザクションがコミットする。REPEATABLE READ に下がることは公式ドキュメントに書かれているが、JDBC では警告が例外にならない
4. **[No. 4](#no-4) ENUM の比較が文字列の順になる（A）**。状態や優先度を ENUM で持ち、`>=` や `<` で抽出するアプリで、誤った行が返る。Limits and Constraints のページには書かれているが、互換性ページには並び順のことしか書かれていない
5. **[No. 6](#no-6) timestamptz を文字列にすると UTC の時刻がオフセット無しで返る（A）**。SQL の中で文字列を組み立てる処理（`||` での連結、CSV の出力など）が、9時間ずれた時刻をオフセット無しで出力する

No. 3（NUMERIC の丸め、S）は、有効桁が29桁を超える値に限られ、公式ドキュメントにも書かれているので入れなかった。

## やらなかった項目

| 項目 | 理由 |
|---|---|
| 長時間・大量のトランザクション | 試していない。このインスタンスのコンソールには RU が表示されないため、大量更新でどれだけ消費するかも確かめられない |
| JSONB、MERGE、bytea | 試していない。JSONB は `jsonb_build_object` に timestamptz を入れた結果だけを見た（No. 6 の確認の一部） |
| Spring Boot 以外のアプリ（Rails、Prisma など） | アプリは Spring Boot、JPA、Flyway の組み合わせ1つに絞った。ほかのフレームワークやドライバーでの動きは確かめていない |
| PostgreSQL 18 からの pg_dump | 手元の pg_dump 17.12 は、PostgreSQL 18 に対しては `server version mismatch` で止まる。確かめたかったのは TiDB から取ったダンプを PostgreSQL に復元できるかなので、TiDB と PostgreSQL 17 で確かめた |
| スケールゼロからの復帰、接続の切断と再接続 | 試していない。並列実験の途中で接続が切れたことは1回あった（[ROUND2-RESULTS-3.md](ROUND2-RESULTS-3.ja.md) の並列実験の節） |
| LISTEN／NOTIFY の別セッション間の通知 | 同じセッションで通知を受け取れることだけを確かめた |
| `idle_in_transaction_session_timeout` の既定値（5分）を実際に待つこと | 1秒に設定したときの動きが PostgreSQL と同じことを確かめ、既定値は `SHOW` で読んだ |
| `pg_cancel_backend` と `pg_terminate_backend` | キャンセルは pgJDBC の `setQueryTimeout`（キャンセル要求を送る）で確かめた |
| `COLLATE` で照合順序を指定した並び替え（`"C"` 以外） | `COLLATE "C"` だけを試した |
| JDBC で、セッションのタイムゾーンを使う計算（No. 7） | 確かめたのは、接続直後と `SET TIME ZONE` のあとの `SHOW TimeZone`、timestamptz と timestamp の列への書き込みと読み戻し（第3ラウンド）、timestamp の列の3つの DEFAULT（第4ラウンド）まで。日付の境目、`to_char`、`extract(hour ...)` などの計算は JDBC から試していない |
| timestamp の列の DEFAULT を、UTC と Asia/Tokyo 以外のセッションで入れること | 第4ラウンドは、この2つのセッションで実行した。`DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` がほかのセッションでも東京の時刻になるかは確かめていない |
| RU の実測 | このインスタンスのコンソールには RU が表示されない（画面で確かめた） |
| 採番で、複数のノードが番号の範囲をまとめて確保する状況 | 2つのセッションから数回ずつ交互に入れた範囲だけを確かめた（`p1-seq`）。その範囲では、番号の振り方は PostgreSQL と同じだった。分散データベースで問題になりやすい、接続先のノードが分かれ、ノードごとに番号の範囲を確保する状況は作っていない |
| PostgreSQL 18 での第3・第4ラウンドの実験 | 第3・第4ラウンドは PostgreSQL 17 と TiDB で実行した |
