# 差分一覧: PostgreSQL と PostgreSQL 互換 TiDB Cloud Starter

[English](FINDINGS.md) | **日本語**

第1ラウンド（[RESULTS.md](RESULTS.ja.md)）、第2ラウンド（[ROUND2-RESULTS.md](ROUND2-RESULTS.ja.md)、[PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.ja.md)）、第2ラウンドの監査を受けて足した第3ラウンド（[ROUND3-RESULTS.md](ROUND3-RESULTS.ja.md)）、第3ラウンドの監査を受けて足した第4ラウンド（[ROUND4-RESULTS.md](ROUND4-RESULTS.ja.md)）で見つけた、PostgreSQL と結果が違う点の一覧。最後に、3つのランキング、やらなかった項目、第2ラウンドと第3ラウンドの監査への対応を付けた。

## 読み方

- 比べたのは PostgreSQL 17.12、PostgreSQL 18.7（どちらもローカルの Docker）と、TiDB Cloud Starter（PostgreSQL 互換、us-east-1、ビルド `20261201-0dbe462`、`server_version_num` 170000）
- 「差分」は PostgreSQL 17.12 と結果が違うもの。PostgreSQL 18.7 で流したログ119件を、17.12 の同じ名前のログと機械で比べた（[tools/sweep1718.py](tools/sweep1718.py)。LOCATION 行を除く）。違ったのは9件で、NOT NULL 制約のメタデータ（Case 3。No. 25 と No. 31）、バージョンの表示（5件）、エラーの LOCATION の欄の行番号と関数名とデッドロックのトランザクション番号、手元の pg_dump 17.12 が 18.7 を扱わないこと、第1ラウンドの Java の実行器が JDK のバージョンを出していたこと。NOT NULL 制約に関するメタデータの差を除き、検証した SQL の意味は 17.12 と同じだった
- TiDB は3回流し、3回とも同じ結果だった（pg_dump の出力は、毎回変わる `\restrict` の鍵を除いて同じ）。並列実験は回数が毎回揺れるので、エラーの出る文の種類と、最終値が成功件数と合うかを比べた
- レイヤーは記事の骨組みの5つ。1 接続、2 構文、3 意味、4 メタデータ（カタログ、エラーの欄、ツール）、5 トランザクション
- 番号は第2ラウンドで付けたものを、他の文書から参照しているので変えていない。第2ラウンドの監査で危険度を変えた No. 10（A から B）と No. 41（D から A）、第3ラウンドで足した No. 45（S）、第3ラウンドの監査で独立させた No. 46（C）は、表の中で危険度の順に並んでいない。危険度ごとの数は S が4、A が7、B が11、C が11、D が13
- 危険度は指示書の物差し。S はデータが黙って壊れる・消える・他人に見える、A はエラーにならず誤った結果で動く、B はエラーは出るが場所・種類・中身が違う、C は運用やツール、D は表示やメッセージ。影響の出る書き方をアプリがしたときの重さで付けた。PostgreSQL では成功する文がいつもエラーになるもの（構文や関数が無い）は、最初に動かしたときに気付くので C にした。値によってだけエラーになるものは B にした
- 公式記載は [FACTCHECK.md](FACTCHECK.md) の分類。個別記載あり（その挙動を名指しで書いている）、一般的な記載のみ（それを含む節の一般論だけがある）、記載なし。第1ラウンドと P0 の行は、互換性ページ、型のページ、トランザクションのページ、FAQ、拡張機能のページを見た。P1 で足した行（No. 2、3、6〜9、19、20、26〜30、41〜44）は、互換性ページ、型のページ、FAQ を見た。第3ラウンドで足した No. 45 は、2026-12-04 に取った互換性ページ、型のページ、トランザクションのページ、FAQ の本文を見た。第3ラウンドの監査の後、2026-12-04 に「PostgreSQL Session Parameters」と「PostgreSQL Limits and Constraints」のページを取り、全行をこの2ページとも照らし合わせた。分類が変わったのは No. 2、4、6、7、29、30、42。No. 42 はこの照らし合わせで見落としていて、第4ラウンドの監査の後に直した。記載が PostgreSQL と同じ挙動を書いていて実測と合わないものは、分類の後ろの括弧に「実測と食い違う」と書いた
- 確度は、データベースの応答を実測したものを「実測」、アプリやライブラリの動きのうち動かしていない部分を含むものを「一部実測」と書いた
- 最小再現は TiDB のログ。実行した SQL と出力がそのまま入っている。2セッションのものは、どのセッションがどの順で送ったかと時刻も入っている
- 報告候補は、指示書の3種類（公式ドキュメントの誤り、未記載の差分、バグらしきもの）のどれに当たるか

## 差分の表

| No. | 差分 | レイヤー | 危険度 | 公式記載 | 確度 | 最小再現 | 報告候補 |
|---|---|---|---|---|---|---|---|
| 1 | SERIALIZABLE を指定しても Write Skew を防げない。当直表（Case 5）で、PostgreSQL は後の COMMIT が `40001` になり当直が1人残る。TiDB は REPEATABLE READ に格下げされ、両方コミットして当直0人。格下げの `WARNING 01000` は出るが、JDBC では Connection の警告に載るだけで例外にならない（No. 32） | 5 | S | 個別記載あり（SSI 非対応と格下げ。Write Skew が起きることは書いていない） | 実測 | [Case 5](results/tidb/case5_S_run1_20261203-171638.txt) | いいえ（記載あり） |
| 2 | オフセットの無い日時の文字列を timestamptz にすると、セッションの TimeZone に関係なく UTC の時刻として扱う。psql で `SET TIME ZONE 'Asia/Tokyo'` の後に `'2026-12-03 12:00:00'` を入れると、PostgreSQL は東京の 12:00（エポック秒 1796266800）、TiDB は UTC の 12:00（東京の 21:00、1796299200）を保存する。エラーは出ない。リテラル、`::timestamp` を経たもの、timestamp の列からの代入、PREPARE の引数で同じ。オフセット付きの入力と `date` からの変換は正しい。同じセッションの `WHERE t = '2026-12-03 12:00:00'` は、ずれて入った行に一致し、正しく入った行に一致しない。移行で表に出る影響として、pgJDBC（JVM を Asia/Tokyo）で `setObject(LocalDateTime)`、`setString`、SQL 文中のリテラルで入れた値も9時間ずれた。URL の `options` か `SET TIME ZONE` でセッションを Asia/Tokyo にしても同じで、No. 7 が無くても起きる（第3ラウンド）。`setTimestamp` と `setObject(OffsetDateTime)` は正しい。`setString` は No. 46 | 3 | S | 個別記載あり（Session Parameters のページ: セッションのタイムゾーンは TIMESTAMPTZ の値の解釈に影響する。実測と食い違う） | 実測 | [r2_probe_tz](results/tidb/r2_probe_tz_20261204-054619.txt)（主証拠）、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | はい（バグらしきもの。Session Parameters のページの記載とも合わない） |
| 3 | NUMERIC の有効桁が約29桁で、それを超える値をエラーなしで丸めて保存する。NUMERIC(38,20) の列に `123456789012345678.12345678901234567890` を入れると `123456789012345678.12345678901` になる。精度を指定しない NUMERIC の列でも、小数40桁の値が28桁になる。宣言した精度やスケールは上限を広げない。送った値の定数も同じように丸められるので、SQL の `=` で比べると一致する。整数部が上限を超える値はエラーになる（No. 19） | 3 | S | 個別記載あり（96 ビットの係数、小数部は28桁まで、宣言した精度にかかわらず適用、丸めの例） | 実測 | [r2_probe_numlit](results/tidb/r2_probe_numlit_20261204-055854.txt) | いいえ（記載あり） |
| 4 | ENUM の比較演算子、MIN／MAX、greatest／least が、宣言順ではなくラベルの文字列順。`p > 'low'` は PostgreSQL で medium と high、TiDB で medium だけ。`priority >= 'medium'` の抽出で high が漏れる（シナリオ4）。索引を張っても同じ。`ALTER TYPE ... ADD VALUE` の BEFORE／AFTER で `pg_enum.enumsortorder` は宣言の順に振り直されるが、比較は文字列の順のまま | 3 | A | 個別記載あり（Limits and Constraints のページ: 比較と順序付けは宣言順ではなくラベルテキスト。MIN／MAX と greatest／least は名指ししていない。互換性ページは並び順の1文だけ） | 実測 | [Case 2](results/tidb/case2_enum_20261203-171601.txt)、[r2_p1_enum](results/tidb/r2_p1_enum_20261204-053724.txt) | はい（文書改善。互換性ページにも比較の順を書く） |
| 5 | ENUM の ORDER BY がラベルの文字列順（high → low → medium）。PostgreSQL は宣言順（low → medium → high） | 3 | A | 個別記載あり | 実測 | [Case 2](results/tidb/case2_enum_20261203-171601.txt) | いいえ（記載あり） |
| 6 | timestamptz を `::text`、`CAST(... AS varchar)`、`\|\|`、`concat()`、`format()` で文字列にすると、セッションの TimeZone に関係なく UTC の時刻をオフセット無しで返す。Asia/Tokyo のセッションで、東京の 21:00 の値が `2026-12-03 12:00:00`（PostgreSQL は `2026-12-03 21:00:00+09`）。列をそのまま返すとき、`to_char`、`to_json`、`json_build_object`、`row_to_json`、`json_agg` は PostgreSQL と同じ | 3 | A | 個別記載あり（Session Parameters のページ: セッションのタイムゾーンは TIMESTAMPTZ の値の表示に影響する。実測と食い違う） | 実測 | [r2_probe_tztext](results/tidb/r2_probe_tztext_20261204-060253.txt)、[P1Jdbc の 6](results/tidb/p1jdbc_20261204-053912.txt) | はい（バグらしきもの。No. 2、45 とは別に報告し、相互に参照する。Session Parameters のページの記載とも合わない） |
| 7 | pgJDBC で接続したセッションの TimeZone が、JVM のタイムゾーンではなく UTC になる。JVM を Asia/Tokyo にすると、接続直後の `SHOW TimeZone` は PostgreSQL が `Asia/Tokyo`、TiDB が `UTC`。URL に `options=-c%20TimeZone=Asia/Tokyo` を付けるか、接続後に `SET TIME ZONE 'Asia/Tokyo'` を送ると、TiDB のセッションも Asia/Tokyo になる（第3ラウンド）。ただしそうしても No. 2 と No. 45 のずれは残る。セッションのタイムゾーンで計算するものは UTC で計算されることになる。timestamp の列の `DEFAULT LOCALTIMESTAMP` は、そのまま接続すると UTC の壁時計（`LocalDateTime.now()` より約9時間前。分単位に丸めた差が -32400 秒）で入り、セッションを Asia/Tokyo にすると東京の壁時計で入った（第4ラウンド）。日付の境目、`to_char`、`extract(hour ...)` などは JDBC から試していない | 1 | A | 一般的な記載のみ（Session Parameters のページに `timezone` の既定値 `UTC`。接続時に送る TimeZone を使わないことは書いていない） | 一部実測 | [TzJdbc](results/tidb/r2_tz_jdbc_20261204-054802.txt)、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | はい（未記載の差分） |
| 8 | `to_char` の日時の書式のうち、`HH12`、`AM`、`Day`、`Mon`、`FM`、`IYYY`、`IW`、`ID`、`DDD`、`Q` を正しく扱わない。そのまま文字として出すか、一部だけ置き換える。`'FMMonth FMDD'` が `F12onth FM03`、`'YYYY/MM/DD HH12:MI AM'` で 21:05 が `2026/12/03 HH12:05 AM`（PostgreSQL は `2026/12/03 09:05 PM`）。エラーは出ない。`YYYY-MM-DD HH24:MI:SS.MS` と、数値の `to_char` は同じ | 3 | A | 記載なし | 実測 | [r2_p1_datetime の 4](results/tidb/r2_p1_datetime_20261204-053800.txt) | はい（バグらしきもの） |
| 9 | CHAR(n) を VARCHAR として扱い、空白で埋めない。`'a'::char(3) = 'a  '` が f（PostgreSQL は t）。`'ab '` を入れると末尾の空白が残る。`octet_length('a'::char(3))` が 1（PostgreSQL は 3）。`pg_typeof`、information_schema、JDBC でも VARCHAR として見える | 3 | A | 個別記載あり（空白で埋めないこと、空白で埋めた文字列との比較が違いうること） | 実測 | [r2_p1_types の 5](results/tidb/r2_p1_types_20261204-053736.txt) | いいえ（記載あり） |
| 10 | `FOR KEY SHARE` が、他のセッションの未コミットの非キー列の UPDATE を待つ。PostgreSQL は待たない。READ COMMITTED では、TiDB は待った後に WHERE を新しい値で判定して0行を返し、PostgreSQL は待たずにコミット済みの行を返す。REPEATABLE READ では、TiDB は待った後に古い行を返す（返す行は PostgreSQL と同じ）。待った後の結果は分離レベルとして筋が通り、PostgreSQL との違いは待つかどうかなので B にした。待ちが増えるので、ロック待ちのタイムアウトやデッドロックの起き方が変わりうる（試していない） | 5 | B | 記載なし | 実測 | [READ COMMITTED](results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt)、[REPEATABLE READ](results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt) | はい（未記載の差分） |
| 11 | REPEATABLE READ で、スナップショットの後に他のセッションが変えてコミットした行を、ロックを取る読み取りで読むと、古い値を返して成功する。`40001` は COMMIT で出る。PostgreSQL はその読み取りの文で `40001`。`FOR UPDATE`、`FOR NO KEY UPDATE`、`FOR SHARE`、`NOWAIT`、`SKIP LOCKED` で同じ。古い値を返した `FOR UPDATE` も行ロックは持つ（第3のセッションの UPDATE が待った） | 5 | B | 一般的な記載のみ（明示的な行ロックで特定の不変条件を守れるという一般文） | 実測 | [mr-forupdate](results/tidb/mr-forupdate_RR_run1_20261203-172641.txt)、[FOR NO KEY UPDATE](results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt)、[SKIP LOCKED](results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt)、[第3のセッション](results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt) | はい（未記載の差分） |
| 12 | REPEATABLE READ で、同じ状況の UPDATE（条件付き、`version` 列の楽観ロック、`RETURNING` 付き）が、スナップショットの値で判定して `UPDATE 1` を返す。`RETURNING` もスナップショットの値から計算した値を返す。`INSERT ... ON CONFLICT DO UPDATE` は、スナップショットに無い行（他のセッションがコミットしたもの）と衝突させ、その行の値から更新して `INSERT 0 1` を返す。どれも `40001` は COMMIT で出る。PostgreSQL はその文で `40001`。最終データは同じで、Lost Update は起きない | 5 | B | 記載なし | 実測 | [Case 7-1](results/tidb/case7-1_RR_run1_20261203-171901.txt)、[RETURNING](results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt)、[version 列](results/tidb/r2-version_RR_run1_20261203-185954.txt)、[ON CONFLICT](results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt) | はい（未記載の差分） |
| 13 | REPEATABLE READ で、ロックを取る読み取りだけをして何も書かないトランザクションの COMMIT が `40001` になる。普通の SELECT だけなら COMMIT は成功する（PostgreSQL と同じ） | 5 | B | 記載なし | 実測 | [mr-forupdate-nowrite](results/tidb/mr-forupdate-nowrite_RR_run1_20261203-172902.txt)、[普通の SELECT](results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt) | はい（未記載の差分） |
| 14 | REPEATABLE READ で、PostgreSQL では成功する組み合わせが、TiDB では COMMIT で `40001` になる。相手が `FOR UPDATE` で読んだだけで書かずにコミットした行を、待った後に更新した場合。相手が非キー列を変えた行を `FOR KEY SHARE` で読んだ場合 | 5 | B | 記載なし | 実測 | [r2-cx-lockonly](results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt)、[r2-lockchanged-keyshare](results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt) | はい（未記載の差分） |
| 15 | No. 12 の COMMIT 時の `40001` が、Spring の DataSourceTransactionManager では `TransactionSystemException` になり、`ConcurrencyFailureException` で指定した `@Retryable` が再試行しない。JPA と JdbcTransactionManager は `CannotAcquireLockException` に変換し、再試行される（追加1） | 5 | B | 記載なし | 実測 | [Spring の retry](results/tidb/spring_all_defaultschema_20261203-222146.txt) | いいえ（Spring 側の変換の違い。元の差分は No. 12） |
| 16 | テーブル制約の違反（`23505`、`23503`、`23502`、`23514`）で、エラーの SCHEMA、TABLE、COLUMN、CONSTRAINT の欄が空。メッセージ本文には制約名が入る。pgJDBC の `getServerErrorMessage().getConstraint()` が `null` を返し、制約名で分岐するコードが汎用の文言に落ちる（シナリオ5）。Hibernate の `getConstraintName()` は名前を返す。ドメインの CHECK の違反では、SCHEMA、DATATYPE、CONSTRAINT の欄が入る | 4 | B | 記載なし | 実測 | [エラーの全欄](results/tidb/errfields_20261203-182028.txt) | はい（未記載の差分） |
| 17 | `UNIQUE DEFERRABLE` を受け付けるが、文の終わりや COMMIT まで検査を遅らせない挙動を観測した。2行の値の入れ替えで、INITIALLY IMMEDIATE の1つの UPDATE は `23505`（PostgreSQL は文の終わりで検査して通す）。INITIALLY DEFERRED で2つの UPDATE に分けると、最初の UPDATE で `23505`（PostgreSQL は COMMIT で検査して通す）（追加2） | 3 | B | 記載なし（遅延の記載は外部キーだけ） | 実測 | [r2_ddl の 5](results/tidb/r2_ddl_20261203-215402.txt) | はい（未記載の差分） |
| 18 | SMALLINT の範囲外の値を、列を通らない式が返す。`SELECT 32768::smallint` は 32768、`32767::smallint + 1::smallint` は 32768、`'40000'::smallint` は 40000、`pg_typeof(32768::smallint)` は integer。JDBC の ResultSetMetaData でも `v::smallint` は int4。PostgreSQL はどれも `22003`（型は smallint）。列に入れると TiDB も `22003` になるので、エラーの出る場所が式から列への書き込みに移る | 3 | B | 個別記載あり（範囲は強制されない。明示的キャストは代入より緩い）。`pg_typeof` が integer になることは記載なし | 実測 | [列を通らない式](results/tidb/probe_smallint2_20261203-173056.txt)、[r2_p1_types の 1、2](results/tidb/r2_p1_types_20261204-053736.txt) | はい（バグらしきもの。`pg_typeof` の型） |
| 19 | NUMERIC の整数部が `79228162514264337593543950335`（2 の 96 乗から 1 を引いた値）を超える値と、`1e29` 以上の指数表記のリテラルが `22P02 invalid input syntax for type numeric`。メッセージは構文の誤りと言い、上限を超えたことを言わない。桁の多い積（`1e20::numeric * 1e20`）は `22003`。PostgreSQL はどれも値を返す。`'NaN'::numeric` と `'Infinity'::numeric` も `22P02` | 3 | B | 個別記載あり（整数の上限）。NaN、Infinity、エラーの種類は記載なし | 実測 | [r2_probe_numlit](results/tidb/r2_probe_numlit_20261204-055854.txt)、[r2_p1_numeric の 4](results/tidb/r2_p1_numeric_20261204-053746.txt) | はい（NaN と Infinity は未記載の差分。上限は記載あり） |
| 20 | `'2026-12-03 24:00:00'::timestamp` が `22P02`。PostgreSQL は翌日の 0 時として受け付ける | 3 | B | 記載なし | 実測 | [r2_p1_datetime の 5](results/tidb/r2_p1_datetime_20261204-053800.txt) | はい（未記載の差分） |
| 21 | 括弧なしの `current_schema` と `current_role` が `42601` の構文エラー。`current_schema()`、`CURRENT_USER`、`session_user`、`current_catalog` などは通る。Flyway 12.11.0 は起動時に `SELECT current_schema` を送るので、設定なしでは Spring Boot のアプリが起動しない（シナリオ6）。`spring.flyway.default-schema=public` で起動する | 2 | C | 記載なし | 実測 | [括弧なしの関数](results/tidb/r2_probe_sqlfuncs_20261203-221738.txt)、[Spring の起動](results/tidb/spring_all_20261203-221515.txt) | はい（バグらしきもの） |
| 22 | `EXCLUDE USING gist` が `42601` の構文エラー。テーブルが作られない（シナリオ15） | 2 | C | 一般的な記載のみ（GiST 非対応は記載あり。EXCLUDE 制約は名指しされていない） | 実測 | [r2_ddl の 7](results/tidb/r2_ddl_20261203-215402.txt) | いいえ（GiST 非対応の記載から読み取れる。出すなら EXCLUDE を名指しする文書改善の依頼） |
| 23 | `INSERT ... OVERRIDING SYSTEM VALUE` が `42601` の構文エラー。`GENERATED ALWAYS AS IDENTITY` の列そのものは作れ、値を指定した INSERT は PostgreSQL と同じく `428C9` | 2 | C | 記載なし | 実測 | [r2_ddl の 9](results/tidb/r2_ddl_20261203-215402.txt) | はい（未記載の差分） |
| 24 | 制約定義の文字列が正規化されない。`pg_get_constraintdef` と `\d` が `CHECK (price > 0)`、PostgreSQL は `CHECK ((price > (0)::numeric))`。`information_schema.check_constraints` の `check_clause` も同じ。pg_dump の CHECK と VIEW の式も括弧の少ない形で出る（PostgreSQL 17 には戻せた）。文字列で比べるスキーマ差分ツールが差分と判定しうる | 4 | C | 一般的な記載のみ（カタログは PostgreSQL と同一ではない） | 実測 | [Case 3](results/tidb/case3_check_20261203-171614.txt)、[pg_dump](results/tidb/r2_p1_dump_20261204-053956.txt) | いいえ（一般的な記載の範囲） |
| 25 | `information_schema.table_constraints` と `check_constraints` に NOT NULL の行が無い。PostgreSQL 17 は `2200_..._not_null`、18 は `products_id_not_null` の名前で出す | 4 | C | 一般的な記載のみ（同上） | 実測 | [Case 3](results/tidb/case3_check_20261203-171614.txt)、[r2_p1_meta の 2](results/tidb/r2_p1_meta_20261204-053852.txt) | いいえ（一般的な記載の範囲） |
| 26 | `enum_range`、`enum_first`、`enum_last` が `42883`（関数が無い） | 2 | C | 記載なし | 実測 | [r2_p1_enum の 4](results/tidb/r2_p1_enum_20261204-053724.txt) | はい（未記載の差分） |
| 27 | `to_date(text, text)` と `to_timestamp(text, text)` が `42883`（関数が無い） | 2 | C | 記載なし | 実測 | [r2_p1_datetime の 4](results/tidb/r2_p1_datetime_20261204-053800.txt) | はい（未記載の差分） |
| 28 | pgJDBC の `DatabaseMetaData` の `getPrimaryKeys`、`getIndexInfo`、`getBestRowIdentifier` が `42883`（`information_schema._pg_expandarray` が無い）。`getTables`、`getColumns`、`getImportedKeys`、`getExportedKeys`、`getCrossReference`、権限の2つ、`getTypeInfo` は PostgreSQL と同じ行を返す。どのツールがこの3つを呼ぶかは確かめていない。Hibernate の `ddl-auto=validate` は通った | 4 | C | 一般的な記載のみ（カタログは一部しか実装していない。ツールは使う前に確かめるべき） | 実測 | [MetaJdbc](results/tidb/r2_meta_jdbc_20261204-055422.txt) | はい（バグらしきもの） |
| 29 | データベースの照合順序が `C`。text の ORDER BY と大小比較が文字コードの順になる（`'a' < 'B'` が f、大文字が小文字より前）。比べた PostgreSQL のコンテナは `en_US.utf8`。PostgreSQL でもデータベースを `C` で作れば同じ順になるので、既定の設定の違いとして C にした | 3 | C | 個別記載あり（Limits and Constraints のページ: 明示的な照合順序の無いテキストはバイト単位の順序） | 実測 | [r2_p1_ident の 3、4](results/tidb/r2_p1_ident_20261204-053820.txt) | いいえ（記載あり） |
| 30 | 既定の `statement_timeout` が 12 時間（`43200000ms`）、`idle_in_transaction_session_timeout` が 5 分（`300000ms`）。PostgreSQL の既定はどちらも 0（無制限）。トランザクションを開いたまま5分止まる処理は、既定のままなら接続を切られるはず（5分待つ実験はしていない。1秒にしたときに `25P03` で切られることは PostgreSQL と同じ）。公式の既定値（`statement_timeout` 60秒、アイドルのトランザクション 600 秒）とも違う。インスタンスごとの設定で上書きされている可能性があり、どちらが本来の既定値かは確かめていない | 1 | C | 個別記載あり（Session Parameters と Limits and Constraints のページ。既定値が実測と違う） | 一部実測 | [r2_p1_session の 4、5](results/tidb/r2_p1_session_20261204-053840.txt) | はい（このインスタンスで観測した値と、記載の既定値が違う） |
| 31 | `pg_constraint` に NOT NULL の行（contype `n`、`products_id_not_null`）がある。PostgreSQL 17 には無く、18 にはある。定義の文字列は 18 が `NOT NULL id`、TiDB が `NOT NULL` | 4 | D | 一般的な記載のみ（カタログは PostgreSQL と同一ではない） | 実測 | [Case 3](results/tidb/case3_check_20261203-171614.txt) | いいえ |
| 32 | SERIALIZABLE の指定は、BEGIN 時にも `SET SESSION CHARACTERISTICS` 時にも `WARNING 01000: SERIALIZABLE has been downgraded to REPEATABLE READ` を出し、`SHOW` は `repeatable read`。JDBC では `setTransactionIsolation` の後に Connection の警告に載り、`getTransactionIsolation()` は 4 を返す | 5 | D | 個別記載あり（格下げと警告）。文言と、SET 時にも出ることは記載なし | 実測 | [Case 4](results/tidb/case4_serializable_20261203-171619.txt)、[Case 8](results/tidb/case8_isowarn_20261203-172206.txt) | いいえ（記載あり） |
| 33 | 式の UNIQUE インデックス（`lower(email)`）の違反で、DETAIL が `Key ()=(foo) already exists.`。式の部分が空。PostgreSQL は `Key (lower(email))=(foo)` | 4 | D | 記載なし | 実測 | [r2_ddl の 2](results/tidb/r2_ddl_20261203-215402.txt) | はい（バグらしきもの） |
| 34 | その他のエラーの DETAIL と HINT の違い。`NULLS NOT DISTINCT` の DETAIL が `(NULL)`（PostgreSQL は `(null)`）。`WITH CHECK OPTION` の違反、NUMERIC の桁あふれ、デッドロックで DETAIL が無い（デッドロックは HINT も無い） | 4 | D | 記載なし | 実測 | [r2_ddl](results/tidb/r2_ddl_20261203-215402.txt)、[エラーの全欄](results/tidb/errfields_20261203-182028.txt) | いいえ |
| 35 | エラーに LOCATION（ソースのファイル、行、関数）の欄が無い。psql の `LINE` と `^` の行（エラーの位置）と、`CONTEXT` の行（ロック待ちのタイムアウトで PostgreSQL が出す `while updating tuple`）も無い | 4 | D | 記載なし | 実測 | [エラーの全欄](results/tidb/errfields_20261203-182028.txt)、[r2_p1_ident の 1](results/tidb/r2_p1_ident_20261204-053820.txt)、[p1-lock-timeout](results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt) | いいえ |
| 36 | SMALLINT 列への範囲外の格納で、文字列リテラルと COPY のメッセージが `smallint out of range`（PostgreSQL は `value "32768" is out of range for type smallint`）。bigint の 2147483648 では `integer out of range`（PostgreSQL は `smallint out of range`）。SQLSTATE はどれも `22003` で同じ | 4 | D | 記載なし | 実測 | [列に入る経路](results/tidb/probe_smallint_20261203-173042.txt) | いいえ |
| 37 | デッドロック（A が行1→行2、B が行2→行1）で `40P01` を受け取るセッションが違う。PostgreSQL は先に待ち始めた A、TiDB は後から循環を作った B。どちらも `40P01` で、もう一方は成功する。どちらが失敗させられるかはアプリが当てにしてよい仕様ではないので、互換性の欠陥ではなく、実装による違いの観測として載せた | 5 | D | 記載なし | 実測 | [エラーの全欄](results/tidb/errfields_20261203-182028.txt) | いいえ |
| 38 | トランザクションの外で COMMIT や ROLLBACK を送っても、`WARNING 25P01: there is no transaction in progress` が出ない | 2 | D | 記載なし | 実測 | [r2_txerror](results/tidb/r2_txerror_20261203-215306.txt) | いいえ |
| 39 | 無い型への `DROP TYPE IF EXISTS` で NOTICE が出ない。`DROP TABLE IF EXISTS` は出る | 2 | D | 記載なし | 実測 | [DROP TYPE](results/tidb/probe_droptype_20261203-173242.txt) | いいえ |
| 40 | 応答タグの違い。`DROP DOMAIN` が `DROP TYPE`、ロールの `GRANT` が `GRANT`（PostgreSQL は `GRANT ROLE`） | 2 | D | 記載なし | 実測 | [r2_ddl の 11](results/tidb/r2_ddl_20261203-215402.txt)、[r2_rls](results/tidb/r2_rls_20261203-222956.txt) | いいえ |
| 41 | REAL を DOUBLE PRECISION として扱う。`r = 0.1` が t（PostgreSQL は f）、`0.1::real + 0.2::real` が `0.30000000000000004`（PostgreSQL は `0.3`）、`'1e39'::real` が `1e+39`（PostgreSQL は `22003`）。JDBC の `getObject` が Float ではなく Double を返す。等価比較の真偽と演算の結果が変わり、PostgreSQL ではあふれる値が通るので A にした。公式に記載があることと、実務の危険度は別に付けた（No. 9 も同じ） | 3 | A | 個別記載あり | 実測 | [r2_p1_types の 6](results/tidb/r2_p1_types_20261204-053736.txt)、[r2_probe_numlit の 2](results/tidb/r2_probe_numlit_20261204-055854.txt) | いいえ（記載あり） |
| 42 | `date_trunc('month', DATE ...)` が timestamp を返す（PostgreSQL は timestamptz）。`SHOW TimeZone` の列名が `timezone`、既定の値が `UTC`（比べた PostgreSQL のコンテナは `Etc/UTC`） | 3 | D | 個別記載あり（Session Parameters のページに `timezone` の既定値 `UTC`）。`date_trunc` の型と `SHOW` の列名は記載なし | 実測 | [r2_p1_datetime の 2、3](results/tidb/r2_p1_datetime_20261204-053800.txt) | いいえ |
| 43 | 持っていないアドバイザリーロックを `pg_advisory_unlock` で外したとき、PostgreSQL は `WARNING 01000: you don't own a lock of type ExclusiveLock` を出す。TiDB は出さない（返す値はどちらも f） | 2 | D | 記載なし | 実測 | [r2_p1_session の 1](results/tidb/r2_p1_session_20261204-053840.txt) | いいえ |
| 44 | メタデータの小さな違い。ResultSetMetaData の ENUM の列の `getColumnTypeName` が `text`（PostgreSQL は型の名前）。`getDatabaseMinorVersion` が 0。`information_schema.sequences` の `start_value` と `increment` が数値の型（PostgreSQL は文字列の型）。`getFunctions` で `pg_catalog.lower` を引くと1行（PostgreSQL は3行）。pg_dump の出力に `SET default_table_access_method` が無い | 4 | D | 一般的な記載のみ（カタログは PostgreSQL と同一ではない） | 実測 | [P1Jdbc](results/tidb/p1jdbc_20261204-053912.txt)、[r2_p1_meta](results/tidb/r2_p1_meta_20261204-053852.txt)、[MetaJdbc](results/tidb/r2_meta_jdbc_20261204-055422.txt)、[pg_dump](results/tidb/r2_p1_dump_20261204-053956.txt) | いいえ |
| 45 | timestamptz の値を timestamp（タイムゾーンなし）に変換すると、セッションの TimeZone ではなく UTC の壁時計になる。psql で `SET TIME ZONE 'Asia/Tokyo'` の後に、timestamp の列の `DEFAULT CURRENT_TIMESTAMP` で入った値と `now()::timestamp` が、東京の壁時計より 540 分前（PostgreSQL は差0分）。`LOCALTIMESTAMP` と `now() AT TIME ZONE 'Asia/Tokyo'` は東京の壁時計を返す。pgJDBC（JVM を Asia/Tokyo）では、接続したままでも、URL の `options` や `SET TIME ZONE` でセッションを Asia/Tokyo にしても、`DEFAULT CURRENT_TIMESTAMP` の値が `LocalDateTime.now()` より約9時間前（分単位に丸めた差が -32400 秒。第3・第4ラウンド）。同じ `created_at` 列に `setObject(LocalDateTime.now())` で入れた行と比べると、DEFAULT で入った行が約9時間前（同じく -32400 秒）で、同じ列に基準の違う時刻が混ざる（第4ラウンド。PostgreSQL は差0）。`DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` は、セッションが UTC でも Asia/Tokyo でも東京の壁時計で入った。エラーは出ない | 3 | S | 記載なし（Session Parameters のページの「表示と解釈に影響する」は、timestamp への変換を名指ししていない） | 実測 | [r3_ts_psql](results/tidb/r3_ts_psql_20261204-104722.txt)、[r4_ts_psql](results/tidb/r4_ts_psql_20261204-190459.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | はい（バグらしきもの） |
| 46 | pgJDBC の `setString` で timestamptz の列に日時の文字列を入れると、PostgreSQL は `42804`（列は timestamp with time zone、式は character varying）で拒否し、TiDB は受け付ける。TiDB では保存される時刻が9時間後にずれる（そのずれは No. 2 に数えた）。URL に `stringtype=unspecified` を付けると PostgreSQL も受け付け、セッションの TimeZone（pgJDBC が JVM から渡した Asia/Tokyo）で東京の 12:00 として保存する。TiDB は同じ指定で UTC の 12:00（+32400 秒）を保存した（第4ラウンド）。TiDB で `stringtype` を指定せずに `setString` を使って作ったアプリは、PostgreSQL に移すと `42804` で止まる。PostgreSQL では失敗する文が TiDB では通る違いなので C にした | 3 | C | 記載なし | 実測 | [R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt)、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt) | いいえ（報告01に書いた） |

## 公式ドキュメントと実測が食い違うもの

PostgreSQL との差分ではない。TiDB は PostgreSQL と同じ結果を返したが、公式ドキュメントは違う挙動を書いている。引用は [FACTCHECK.md](FACTCHECK.md) の表A、表D、表F。1つのビルド（`20261201-0dbe462`）で PostgreSQL と同じに動いたことは、今後もそう動く保証にはならない。報告では、意図した改善か、保証外の実装かを確かめる依頼として書く。

| 項目 | 公式の記載 | 実測（PostgreSQL 17 と同じ） | 最小再現 |
|---|---|---|---|
| `DEFERRABLE INITIALLY DEFERRED` の外部キー | 互換性ページ: 受け付けるが、COMMIT ではなく即時に検査する。移行ガイド（英語版と日本語版）: 遅延外部キー検証はサポートしていない。`DEFERRABLE` の外部キーは即時に検証される | 親の無い子の INSERT は `INSERT 0 1` を返し、COMMIT で `23503`。子を先に入れて同じトランザクションで親を入れる形は COMMIT が通る。`SET CONSTRAINTS` も PostgreSQL と同じ | [r2_probe_fk](results/tidb/r2_probe_fk_20261203-215735.txt) |
| `FOR EACH STATEMENT` のトリガー | 互換性ページ: 受け付けるが、行単位の意味で実行する。Limits and Constraints のページ: 受け付けるが、現在は行ごとの動作で実行する | 3行の INSERT ... SELECT、UPDATE、DELETE で、文単位トリガーは BEFORE と AFTER が各1回。0行の DELETE でも各1回 | [r2_probe_trigger](results/tidb/r2_probe_trigger_20261203-221444.txt) |
| SMALLINT の範囲 | 互換性ページと型のページ: PostgreSQL の SMALLINT の範囲は強制されない | 列への格納は、UPDATE、INSERT ... SELECT、文字列、COPY のどの経路でも `22003` で拒否される。範囲外が通るのは列を通らない式だけ（No. 18） | [列に入る経路](results/tidb/probe_smallint_20261203-173042.txt) |

## ランキング

### 記事映えトップ3

1. **No. 2 オフセットの無い日時が UTC として入る**。psql で `SET TIME ZONE 'Asia/Tokyo'` と1行の INSERT をすると、保存される時刻が9時間ずれる。エラーは出ない。Session Parameters のページは、セッションのタイムゾーンが TIMESTAMPTZ の値の解釈に影響すると書いていて、その記載とも合わない。Java の `LocalDateTime` で入れた値も、セッションを Asia/Tokyo にしたうえで9時間ずれる。同じ節で、timestamp の列の `DEFAULT CURRENT_TIMESTAMP` が9時間前の時刻で入ること（No. 45）も見せられる
2. **No. 11、12 REPEATABLE READ のロック読み取りと UPDATE が古い値で成功する**。`FOR UPDATE` が、他のセッションがすでにコミットした更新を反映しない古い値を返す。UPDATE の `RETURNING` もその古い値から計算した結果を返し、COMMIT で初めて `40001` になる。PostgreSQL ではその読み取りや UPDATE の文で `40001` になる手順なので、同じ2セッションの手順を並べると違いがそのまま見える
3. **No. 4 ENUM の `>=` で high が漏れる**。`CREATE TYPE ... AS ENUM ('low', 'medium', 'high')` の列に3つの値を入れ、`WHERE p >= 'medium'` で探すと、PostgreSQL は medium と high の2行、TiDB は medium の1行を返す。比較がラベルの文字列順になることは Limits and Constraints のページに書かれている（互換性ページは並び順だけ）

### 実務危険度トップ5

1. **No. 2 オフセットの無い日時が UTC として入る（S）**。日本時間で動くアプリが `LocalDateTime` や日時のリテラルを使うと、保存される時刻が9時間ずれる。セッションのタイムゾーンを Asia/Tokyo にしても直らない。同じ形の文字列で検索すると、ずれて入った行が一致する
2. **No. 45 timestamp の列の `DEFAULT CURRENT_TIMESTAMP` が UTC の壁時計（S）**。作成日時を `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP` で持つアプリで、セッションが Asia/Tokyo でも9時間前の時刻が入る。同じ列にアプリが `LocalDateTime` で入れた行と比べると、DEFAULT の行が9時間前になる（第4ラウンド）。DEFAULT を `now() AT TIME ZONE 'Asia/Tokyo'` にすると、TiDB でも東京の時刻で入った
3. **No. 1 SERIALIZABLE で Write Skew が起きる（S）**。SERIALIZABLE に頼って不変条件（当直が1人以上など）を守っているアプリで、両方のトランザクションがコミットする。格下げは公式に書かれているが、JDBC では警告が例外にならない
4. **No. 4 ENUM の比較が文字列順（A）**。状態や優先度を ENUM で持ち、`>=` や `<` で抽出するアプリが、誤った行を返す。Limits and Constraints のページには書かれているが、互換性ページは並び順しか書いていない
5. **No. 6 timestamptz を文字列にすると UTC でオフセット無し（A）**。SQL の中で文字列を組み立てるもの（`||` での連結、CSV の出力など）が、9時間ずれた時刻をオフセット無しで出す

No. 3（NUMERIC の丸め、S）は、有効桁が29桁を超える値に限られ、公式に書かれているので入れなかった。第2ラウンドで5位だった No. 8（`to_char` の日時の書式、A）は、No. 45 を入れたので6位になった。

### PingCAP 報告候補

第2ラウンドの監査の表（M-22）に揃え、監査の後に見つけた No. 45 を P0 に足した。報告ごとに別々に出し、関係するものは相互に参照する。同じ原因とは書かない（原因は確かめていない）。下書きは [reports/](reports/) に日本語版と英語版を置いた（提出していない）。

| 優先度 | 報告テーマ | No. | 種類 | 下書き |
|---|---|---|---|---|
| P0 | オフセットの無い入力を、セッションの TimeZone を無視して timestamptz にする | 2、46 | バグ候補 | [ja](reports/ja/01-tz-naive-input.md)、[en](reports/en/01-tz-naive-input.md) |
| P0 | timestamptz を文字列にすると UTC でオフセットが無い | 6 | バグ候補 | [ja](reports/ja/02-tz-to-text.md)、[en](reports/en/02-tz-to-text.md) |
| P0 | timestamptz を timestamp にすると UTC の壁時計になる（監査の後に追加） | 45 | バグ候補 | [ja](reports/ja/03-tz-to-timestamp.md)、[en](reports/en/03-tz-to-timestamp.md) |
| P1 | JDBC の接続時に TimeZone が反映されない | 7 | バグ候補 | [ja](reports/ja/04-jdbc-session-timezone.md)、[en](reports/en/04-jdbc-session-timezone.md) |
| P1 | REPEATABLE READ で、ロック読み取りと UPDATE が古い値で成功し、COMMIT で `40001` | 10〜14 | 互換性差 | [ja](reports/ja/05-rr-locking-reads.md)、[en](reports/en/05-rr-locking-reads.md) |
| P1 | JDBC の `DatabaseMetaData` の3つの API が失敗する | 28 | バグ候補 | [ja](reports/ja/06-jdbc-metadata.md)、[en](reports/en/06-jdbc-metadata.md) |
| P1 | `to_char` の日時の書式と、`to_date`・`to_timestamp` が無いこと | 8、27 | バグ候補・未記載の差分 | [ja](reports/ja/07-to-char.md)、[en](reports/en/07-to-char.md) |
| P1 | 括弧なしの `current_schema` と Flyway の起動 | 21 | 互換性差 | [ja](reports/ja/08-current-schema.md)、[en](reports/en/08-current-schema.md) |
| P1 | DEFERRABLE UNIQUE の検査時点 | 17 | 互換性差 | [ja](reports/ja/09-deferrable-unique.md)、[en](reports/en/09-deferrable-unique.md) |
| P2 | テーブル制約の違反でエラーの構造化フィールドが空 | 16、33 | 互換性差 | [ja](reports/ja/10-error-fields.md)、[en](reports/en/10-error-fields.md) |
| P2 | ENUM の関数が無いことと、互換性ページの記載（比較の順は Limits and Constraints のページに記載あり） | 4、26 | 文書改善・未記載の差分 | [ja](reports/ja/11-enum.md)、[en](reports/en/11-enum.md) |
| P2 | 公式ドキュメントの誤り（SMALLINT、遅延外部キー、文単位トリガー）。遅延外部キーは移行ガイドも対象 | 上の「食い違うもの」の3件 | 文書修正の依頼と仕様の確認 | [ja](reports/ja/12-docs-errors.md)、[en](reports/en/12-docs-errors.md) |

第2ラウンドの一覧にあった No. 18（SMALLINT の式の型）、19、20、23（受け付けない値と構文）、29、30（既定値）は、監査の表に入っていないので報告の単位から外した。No. 29 はその後、Limits and Constraints のページに記載があると分かった。No. 30 は記載の既定値と観測した値が違うが、インスタンスの設定による可能性があるので、報告の単位には入れていない。No. 22（EXCLUDE）は、GiST 非対応が公式に書かれているので外した。

セキュリティ上の問題らしきものは見つからなかった（行レベルセキュリティと列単位の GRANT は、ロールを2つ作って確かめた範囲で PostgreSQL 17 と同じ結果だった。違いは `GRANT` の応答タグだけで、No. 40 に入れた）。

## やらなかった項目

| 項目 | 理由 |
|---|---|
| P2 の 5.9（長時間・大量のトランザクション） | 依頼者の決定どおり、P0 と②を先にして残りを時間で区切った。P1 で新しい差分（タイムゾーン、NUMERIC）が出たので、その確認を優先した。このインスタンスのコンソールには RU が出ないため、大量更新の消費を確かめる手段も無い |
| P2 の 5.10（JSONB、MERGE、bytea） | 同上。JSONB は `jsonb_build_object` に timestamptz を入れた結果だけを見た（No. 6 の確認の一部） |
| Spring Boot 以外のアプリ（Rails、Prisma など） | アプリは Spring Boot、JPA、Flyway の1つに絞った。他のフレームワークやドライバーでの動きは確かめていない |
| PostgreSQL 18 からの pg_dump | 手元の pg_dump 17.12 は PostgreSQL 18 を `server version mismatch` で扱わない。比べたいのは TiDB から取ったダンプが PostgreSQL に戻るかなので、TiDB と PostgreSQL 17 で確かめた |
| スケールゼロからの復帰、接続の切断と再接続 | 計画に入れていなかった。並列実験の途中で接続が切れたことは1回あった（ROUND2-RESULTS.md の並列実験の節） |
| LISTEN／NOTIFY の別セッション間の通知 | 同じセッションで受け取れることだけを見た |
| `idle_in_transaction_session_timeout` の既定値（5分）を実際に待つこと | 1秒にしたときの動きが PostgreSQL と同じことを確かめ、既定値は `SHOW` で読んだ |
| `pg_cancel_backend` と `pg_terminate_backend` | キャンセルは pgJDBC の `setQueryTimeout`（キャンセル要求を送る）で確かめた |
| `COLLATE` で照合順序を指定した並び替え（`"C"` 以外） | `COLLATE "C"` だけを見た |
| JDBC で、セッションのタイムゾーンを使う計算（No. 7） | 見たのは、接続直後と `SET TIME ZONE` の後の `SHOW TimeZone`、timestamptz と timestamp の列への書き込みと読み戻し（第3ラウンド）、timestamp の列の3つの DEFAULT（第4ラウンド）まで。日付の境目、`to_char`、`extract(hour ...)` などの計算は JDBC から試していない |
| timestamp の列の DEFAULT を、UTC と Asia/Tokyo 以外のセッションで入れること | 第4ラウンドは監査の仕様どおり、この2つのセッションで流した。`DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` がほかのセッションでも東京の時刻になるかは確かめていない |
| RU の実測 | このインスタンスのコンソールに RU が出ない（依頼者が画面で確認） |
| 採番で、複数のノードが番号の範囲をまとめて確保する状況 | 2セッションで数回交互に入れた範囲だけを見た（`p1-seq`）。その範囲では PostgreSQL と同じ番号の振り方だった。分散 DB で問題になりやすい、接続先のノードが分かれて範囲ごとに確保する状況は作っていない |
| PostgreSQL 18 での第3・第4ラウンドの実験 | 第3・第4ラウンドは監査の仕様どおり PostgreSQL 17 と TiDB で流した |

## 第2ラウンド監査への対応

第2ラウンドの成果物への統合監査指摘書（2026-12-04）の M-01〜M-30 について、何をしたかを1行ずつ書いた。指摘は事実を確かめてから取り込んだ。

| ID | 対応 |
|---|---|
| M-01 | 直した。PostgreSQL 17.12 と 18.7 の同じ名前のログ119件を機械で比べ、違った9件の中身を「読み方」に書いた。SQL の意味の違いは NOT NULL 制約のメタデータ（No. 25、31）だけ |
| M-02 | 直した。監査用の一式（リポジトリの外）の INDEX.txt に、非公開のログは改行コードが CRLF で、末尾の空行も1行多いことを書いた |
| M-03 | 直した。PRACTICAL-SCENARIOS.md のシナリオ1・13と ROUND2-RESULTS.md の並列実験に、件数は成功率や衝突率として比べる数字ではないと注記した。2セッションの実験のログで、待たなかった文の送信から完了までの中央値は PostgreSQL 17 が 0.003 秒（763文）、TiDB が 0.236 秒（1982文） |
| M-04 | 直した。No. 2、6、7 を別々の報告にし、相互に参照させた。同じ原因とは書いていない |
| M-05 | 直した。No. 17、PRACTICAL-SCENARIOS.md の追加2、FACTCHECK.md の表F の同じ行を「文の終わりや COMMIT まで検査を遅らせない挙動を観測した」に直した |
| M-06 | 追加で流した（ROUND3-RESULTS.md）。セッションを Asia/Tokyo にしても、`setObject(LocalDateTime)`、`setString`、リテラルが9時間ずれた。No. 2 は JDBC の普通の使い方にも当たる。S ランクの発見として、作業を続ける前に依頼者に知らせた |
| M-07 | 追加で流した（同）。timestamp の列の `DEFAULT CURRENT_TIMESTAMP` と `now()::timestamp` が UTC の壁時計になった。No. 45（S）として足した。`LocalDateTime` の往復はずれない |
| M-08 | 直した。ハーネスがログのヘッダーにリポジトリからの相対パスを書くようにし、既存の12本のヘッダーを直した（ヘッダー以外の行は変えていない） |
| M-09 | 公開はまだしていない。公開するときはリポジトリだけにし、監査用の一式の `inputs/` と `private/` は出さない |
| M-10 | 直した。IPv4 の伏せ字が、`version "` と `Temurin-` の直後、`Java` と `build` に空白を挟んだ直後、`+` の直前の数字に掛からないようにした。既存のログの `<ip>` は書き換えず、ROUND2-RESULTS.md に JDK のバージョンだと注記した |
| M-11 | 依頼者の決定どおり、生成・照合のスクリプトを [tools/](tools/) に入れ、パスを相対にした。公式ページの写しは入れていない（監査用の一式にだけある） |
| M-12 | 直した。No. 41（REAL）を D から A にした |
| M-13 | 直した。No. 22 の公式記載を「一般的な記載のみ」にし、報告の単位から外した。FACTCHECK.md の表F にも GiST 非対応の原文を足した |
| M-14 | 直した。No. 10 を A から B にし、理由を書いた |
| M-15 | 直した。No. 37 に、互換性の欠陥ではなく実装による違いの観測だと書き添えた |
| M-16 | 直した。シナリオ1の位置づけを「TiDB への移行で、既存の設計上の問題が表に出やすくなる」にし、Transactional Outbox、冪等性キー、補償トランザクションを、実測していない一般的な設計の推奨として足した |
| M-17 | 書き直して流し直した。1つの REPEATABLE READ のトランザクションで2件を続けて処理する形（`r3-queue-batch`）を PostgreSQL 17 と TiDB で3回ずつ流し、第2ラウンドと同じ違いが出た。READ COMMITTED では違いが無い。シナリオ3を REPEATABLE READ に限った話として書き直した |
| M-18 | 直した。ROUND2-RESULTS.md の採番の結論を「2セッション・少数回の範囲では同じ」に限定し、範囲をまとめて確保する状況を「やらなかった項目」に足した |
| M-19 | 直した。シナリオ5の回避策を、SQLSTATE と Hibernate の `getConstraintName()` を先に書く形にし、メッセージ本文から制約名を取る形は、サーバーの言語設定に左右されることと、実測していないことを書いた |
| M-20 | 直した。追加1に、使ったのは Spring Framework 7.1.0 の `org.springframework.resilience.annotation.Retryable` で、Spring Retry ライブラリではないと書いた。第2ラウンド指示書の「Spring Retry など」もそこで訂正扱いにした |
| M-21 | 直した。No. 2 の主証拠を psql の `r2_probe_tz` にし、JDBC の結果は移行で表に出る影響として添えた |
| M-22 | 直した。「PingCAP 報告候補」を監査の表に置き換え、監査の後に見つけた No. 45 を P0 に足した |
| M-23 | 直した。公式ドキュメントの誤りの報告に移行ガイド（英語版と日本語版）を含め、意図した改善か保証外の実装かを確かめる依頼として書いた。FACTCHECK.md に移行ガイドの原文を足した |
| M-24 | 作った。[reports/](reports/) に、報告単位ごとの下書き12件を日本語と英語で置いた。`tools/run_reports.sh` が `tools/reports/` のテンプレートとログから生成する。出力の抜粋はログから写し、本文のうちログの中身についての記述は生成のときにログと照合して、合わなければ生成を止める。公式ドキュメントの引用と、ドライバーの jar を `javap` で読んだ内容は、この照合の対象外。提出はしていない。第4ラウンドの監査を受けて補足する。照合は、決めた行がログにあるか、無いか、何行あるかを見る。その行がどの接続方式や条件の出力かは見ていない。例外は報告01、03、04 の第4ラウンドの JDBC のログについての主張で、H-01 の後は接続方式のブロックごとに照合する |
| M-25 | 直した。`harness/run_dump.py` が、ダンプ、復元、確認の各段階の終了コードと ERROR の行を見て、失敗なら1で終わる。`harness/selftest.py` で、PostgreSQL 18 に対する pg_dump の失敗で1になることを確かめた |
| M-26 | 直した。`harness/run_single.py` が psql の終了コードを返す。`harness/selftest.py` で、つながらない接続先で0以外になることを確かめた |
| M-27 | 直した。`harness/run_two.py` の準備確認が、`ready` の行と `(1 row)` が返ったことを確かめる |
| M-28 | 直した。CA 証明書のパスを環境変数 `PGCOMPAT_CA_BUNDLE` で指定できるようにし、ファイルが無ければ、そう書いたエラーで止まる |
| M-29 | 第3ラウンドの `java/R3TzJdbc.java` は差を秒で出し、0 のときだけ「as meant」と書く。第2ラウンドの `TzJdbc.java` とそのログは残した。そのログは保存されたエポック秒も出していて、「as meant」の行のエポック秒はどれも期待値の 1796266800 と同じ |
| M-30 | 入れた。`tools/gen_r2.py` に期待値の確認を足し、No. 2、11、12、シナリオ1・3と第3ラウンドの結果について、SQLSTATE、行、コマンドタグ、最終状態を生成のときに確かめる（ROUND3-RESULTS.md）。期待値をわざと変えた12通りで、生成が止まることを確かめた |

## 第3ラウンド監査への対応

第3ラウンドの成果物への統合監査指摘書（2026-12-04）の F-01〜F-11 について、何をしたかを1行ずつ書いた。指摘は事実を確かめてから取り込んだ。追加の実測は [ROUND4-RESULTS.md](ROUND4-RESULTS.ja.md) にある。

| ID | 対応 |
|---|---|
| F-01 | 追加で流した。`java/R3TzJdbc.java` が DEFAULT を `created_at` 列、`LocalDateTime` を `ldt` 列で試していたことをコードで確かめた。新しい `java/R4TzDefaults.java` で、同じ `created_at` 列に `setObject(LocalDateTime.now())` で入れた行と DEFAULT で入った行を比べ、TiDB では (i)〜(iii) のどれでも DEFAULT の行が約9時間前（分単位に丸めた差が -32400 秒）、PostgreSQL 17 は差0だった。No. 45 と報告03 を実測に合わせて書き直した |
| F-02 | 追加で流した。TiDB で、`DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` は JDBC の3通りと psql の2通りのどれでも東京の壁時計で入った。`DEFAULT LOCALTIMESTAMP` は、pgJDBC でそのまま接続すると UTC の壁時計で入り、セッションを Asia/Tokyo にしたときだけ東京の壁時計で入った。監査の予想と同じ結果だった。PRACTICAL-SCENARIOS.md の追加3の回避策を、正しく入った形とその条件だけにし、「セッションの TimeZone を設定しても回避策にならない」は、オフセットの無い入力と `DEFAULT CURRENT_TIMESTAMP` についての文だと分かるように書き直した |
| F-03 | 直した。ROUND2-RESULTS.md の 5.6 から「セッションのタイムゾーンの違いだけで起きる」を消し、第3・第4ラウンドへの参照と、末尾の訂正の記録を足した |
| F-04 | 直した。新しいプログラムは出力に監査の番号を出さない。報告01、03、04 は新しいログ（`r4_tz_jdbc`）を写す |
| F-05 | 2つのページは、PostgreSQL 互換版の `llms.txt`（https://docs.pingcap.com/tidbcloud/starter-postgresql/llms.txt）の一覧から見つけた。https://docs.pingcap.com/tidbcloud/pg-session-parameters/ と https://docs.pingcap.com/tidbcloud/pg-limits-constraints/ 。2026-12-04 18:59 JST に英語版と日本語版を `.md` で取得し、4つとも HTTP 200。写しは監査用の一式の `docs/` に入れた。(a)(b)(c) の3つとも原文にあった。(a) は報告01、02 に「TiDB 自身のドキュメントの説明とも合わない」根拠として足し、報告03 にはこの文が timestamp への変換を名指ししていないことを書いた。(b) は No. 30 を「個別記載あり（既定値が実測と違う）」にし、インスタンスごとの設定の可能性を書いた。(c) は報告12 と、この文書の「公式ドキュメントと実測が食い違うもの」に足した。指摘に無かったものとして、全行と報告の下書き12件をこの2ページと照らし合わせ、No. 4（比較の順）と No. 29（照合順序）が「個別記載あり」、No. 7（既定値 UTC）が「一般的な記載のみ」、No. 2 と 6 が「個別記載あり（実測と食い違う）」に変わった。報告11 は、比較の順が記載されていることを前提に書き直した。照らし合わせの途中で、報告09 の「互換性のページが `DEFERRABLE` に触れるのは外部キーだけ」が不正確だと分かった。同じページの「サポートされない機能」に「`DEFERRABLE` トランザクション」がある。検査の遅延を書いているのは外部キーだけ、という書き方に直し、トランザクションの指定の記載だと書き添えた（No. 17 の分類は変わらない）。FACTCHECK.md の表F にも原文を足した |
| F-06 | 1回流した。`tidb_version()` は `42883`（関数が無い）。報告の下書きの「試していない」を、この結果に置き換えた |
| F-07 | No. 46（C）として独立させた。`stringtype=unspecified` では、PostgreSQL は `setString` を受け付けて東京の 12:00 で保存し、TiDB は9時間後の時刻で保存した。報告01 にも足した |
| F-08 | 依頼者の決定を待っている。下書きの書式は変えていない |
| F-09 | 直した。`harness/run_dump.py` が、準備と後片付けの出力の ERROR の行も見る。`harness/selftest.py` に、本物の準備に失敗する文を1つ足すと終了コード1になる確認を足した（2026-12-04 に流して 0 failed）。`tools/mutate_harness.py` で、この検査を外すと同じ入力が0で終わることを確かめた。保存済みのダンプのログ5本は、準備と後片付けに ERROR の行が無い |
| F-10 | やっていない（任意の指摘）。実際の時刻は実行のたびに変わり、3回一致と期待値の照合から外れる。報告03 は差を「540 分（9時間）」と書き、JDBC の出力の秒の差も写している |
| F-11 | 対応不要（監査の判断どおり） |

このほか、依頼者の決定で git の履歴を書き換えた。第2ラウンドの監査 M-08 でヘッダーを直す前の12本のログは、ヘッダーにホームフォルダのパスが入っていた。そのログを含む過去のコミットの中身を、直した後のヘッダーに置き換えた。ヘッダーだけを直したコミットは空になったので除き、書き換えた時点で44あったコミットが43になった。すべてのコミットのハッシュが変わった。書き換えの後の最新コミットの中身は、書き換え前と同じ。

## 第4ラウンド監査への対応

最終ラウンド指示書（2026-12-04）の G-01〜G-11 について、何をしたかを1行ずつ書いた。外部レビューの指摘（F4-01〜F4-06、F4-08）は、コード、ログ、公式ページの写しで確かめてから取り込んだ。指示書の「やらないこと」にある F4-07（`stringtype=unspecified` と Asia/Tokyo の対照実験）、F-10、G-08 のほかのラウンドへの広げ、新しい検証はしていない。F-08（報告の宛先）は依頼者の決定を待っていて、下書きの書式は変えていない。

| ID | 対応 |
|---|---|
| G-01 | 直した。PRACTICAL-SCENARIOS.md のシナリオ4の本文を、比較と並べ替えがラベルの文字列の順になることは Limits and Constraints のページに書かれていて、最大値・最小値は名指しされていない、という書き方にした |
| G-02 | 直した。RESULTS.md の一覧の ENUM の行を「個別記載あり（比較）。MIN/MAX は名指ししていない」にした。ROUND2-RESULTS.md の `r2_probe_tz` に Session Parameters のページの記載（TIMESTAMPTZ の表示と解釈、既定値 `UTC`）を、`r2_p1_session` に2つのページの既定値（`60000ms`、60 秒、600 秒）を足した。どれも各文書の訂正の記録に書いた。No. 2、4、6、7、29、30 を手がかりに全文書を機械で検索すると、指示書の3か所のほかに、RESULTS.md の Case 2 の公式記載と、FACTCHECK.md の表A の ENUM の行と表D の2行目が古いままだった。そのあと2つのページを FINDINGS.md の全行と照らし合わせ直すと、No. 42 の既定値 `UTC` が「記載なし」のままだった。第3ラウンドの監査で「全行を照らし合わせた」と書いたときの見落とし。どれも直した |
| G-03 | 直した。追加2の回避策から「UNIQUE を外してアプリで確かめる」を除いた。UNIQUE を残したまま、同じトランザクションで衝突しない一時的な値を経由して入れ替える手順、負の数を使うときの CHECK 制約と既存データの確認、並行して操作する処理があるときの直列化を書き、実測していないと書いた。UNIQUE を外す方法が回避策にならない理由も書いた。確度は「実測（制約の挙動）。回避策は実測していない」にした |
| G-04 | 直した。「読み方」に、READ COMMITTED では同じスナップショットを読み続ける保証が無くなり、既存のシステムに無条件には当てはめられないことを足した。シナリオ1、3、13、15 の回避策に、READ COMMITTED で足りる場合に限るという条件を書き（シナリオ3と13は、何を確かめるかも書いた）、「読み方」を参照させた。PRACTICAL-SCENARIOS.md で READ COMMITTED を回避策として書いていたのは、この4か所だけだった |
| G-05 | 直した。`java/R4TzDefaults.java` は現在時刻との差を分単位に丸めて出す（`roundedMinute`）。FINDINGS.md の No. 7、No. 45、F-01、PRACTICAL-SCENARIOS.md の追加3、報告03 を「約9時間（分単位に丸めた差が -32400 秒）」にした。指示書に無かったものとして、報告04、ROUND3-RESULTS.md、ROUND4-RESULTS.md の同じ書き方も直した。固定のエポック秒どうしを比べる No. 2 の「32400 秒」は変えていない |
| G-06 | 入れた。`tools/logcheck.py` が、生成のときに読むテキストのログの最後の行が終了コードの行で、その値が期待どおりかを見る。期待値は既定で0。わざと失敗させる実験だけを、理由と一緒に名前で書いた（`r2_p1_session` は2、`spring_all_2*` は1）。2セッションの実験の JSON は、`status` が `ok` か、第1ラウンドのもの（`status` が無い62本）では完了しなかった手順が無いかを見る。`results/` のテキストのログ658本のうち、終了コードの行が無い `javap` の出力3本を除く655本と、JSON 415本に同じ検査を当てると、通らないのは途中で接続が切れた `r2_par_stock` の1回目（終了コード1）だけだった。このログは ROUND2-RESULTS.md で中断した回として説明していて、生成の対象から名前で外してある |
| G-07 | 入れた。`same`、`ssame`、`nsame`、`nssame` に回数を書くようにし（`GLOB :: 3`）、ログの本数が違えば生成が止まる。テンプレートの160か所（RESULTS 21、ROUND2 89、ROUND3 8、ROUND4 4、報告38）に3を書き、どれも3本で生成が通った |
| G-08 | 入れた。新しい `expectb` が、JDBC のログの接続方式のブロックを1つ切り出して、その中だけで期待値を見る。ROUND3-RESULTS.md で6ブロック（TiDB と PostgreSQL 17 の (i)〜(iii)）、ROUND4-RESULTS.md で8ブロック（同じく (i)〜(iv)）に使った。ほかの照合は、決めた行があるか、無いか、何行あるかを見るだけで、どの条件の行かは見ていない。このことを ROUND3-RESULTS.md と ROUND4-RESULTS.md の冒頭、`tools/gen_r2.py` の説明、この文書の M-24 の行に書いた |
| G-09 | 入れた。`tools/selftest_gen.py` が、ROUND4 と ROUND3 の TiDB の JDBC のログ3本の写しを、1本の数字を1つ変える、3本とも終了コードを1にする、1本を消す、(i) と (ii) の結果を入れ替える、の4通りで壊し、どれも狙った検査で生成が止まることを確かめる。2026-12-05 に流して、2つのページの4通りずつ、計8通りすべてが狙った検査で止まり、壊す前の写しから作ったページはリポジトリのページとバイト単位で同じだった（0 failed）。比べるために、監査の対象だったコミット「Apply the round 3 audit to FINDINGS and PRACTICAL-SCENARIOS」（2026-12-04。2026-12-05 に履歴を書き換える前の ID は 8b7141e）の生成スクリプトとテンプレートに同じ4通りを当てると、2つのページとも、止まったのは数字を変えたものだけで、残りの3通りは終了コード0で生成が通った（同日）。第1ラウンドの生成スクリプトにも、終了コードを1にする、1本を消す、JSON の手順を未完了にする、の3通りを手で当て、どれも止まった（この3通りは自己テストのファイルには入れていない） |
| G-10 | 公開するのはリポジトリだけにする。監査用の一式の `inputs/`、`private/`、`docs/` は入れない。`.gitignore` に `.env`、`*.env`、`.work/` が入っていることを確かめ、追跡されていなかったエディタの設定（`.vscode/`）を足した。全コミットに出てくるパスを並べ、`.env`、`.work/`、`.vscode/`、`inputs/`、`private/`、`docs/`、jar や class のファイルが一度も入っていないことを確かめた。このコミットの前の時点で、追跡しているファイルは1215本 |
| G-11 | 検査した。範囲は、このコミットの前の時点の全履歴（ref は main だけ、コミット54、異なる blob 1343）、コミットのメッセージ、作者とコミッターの名前とメールアドレス、ref の名前。手元の `.env` の値（ホスト、ユーザー、パスワード。ホストとユーザーは長い部分も別に）との完全一致は、大文字小文字を区別せずに0件。TiDB Cloud と AWS のホスト名は0件。資格情報入りの URL は0件。ローカルのパスと、この PC のユーザー名は0件。GitHub のアカウント名は、FACTCHECK.md の表C（PR と Issue の作者の欄）とコミットの作者名にだけある。本文のメールアドレスは0件で、コミットのメールアドレスはすべて GitHub の noreply のアドレス。秘密鍵とアクセストークンの形は0件。URL のホストは16種類で、公開のサイトとローカルの Docker のコンテナ名だけ。パスワードらしい代入は5種類で、SQL のテスト用の列の値、環境変数の参照、変数名だけ。IPv4 の形をしたものは JDK のバージョン `21.0.13.1` だけ。検査のスクリプト（リポジトリの外）が見落とさないことは、偽の値と `.env` の値をメモリの中でだけ足して、すべての種類で見つかることで確かめた。値はどこにも書いていない |

### 第4ラウンドの監査の後の指摘（H-01〜H-03）

| ID | 対応 |
|---|---|
| H-01 | 直した。指摘の反例（TiDB の第4ラウンドの JDBC のログ3本で、`DEFAULT LOCALTIMESTAMP` の行だけを (i) と (ii) で入れ替え、`SHOW TimeZone` の行は残す）を手元でも流し、ROUND4-RESULTS.md の生成は止まり、報告01、03、04 は日本語版と英語版の6本とも通ることを確かめた。`tools/gen_r2.py` に、書き出さずに `expectb` と同じ照合をする `checkb` を足した。報告01、03、04 の第4ラウンドの JDBC のログについての照合7か所（日本語版と英語版で同じ）を、主張ごとに接続方式のブロックを指定する `checkb` 25か所に置き換えた。同じ反例で、報告03 と 04 は止まる。報告01 は通る。報告01 は入れ替えた値について何も書いていないため。生成される報告の中身は変わらない（24本ともバイト単位で同じ） |
| H-02 | 直した。`tools/selftest_gen.py` に、`c_local DEFAULT LOCALTIMESTAMP` の行だけを (i) と (ii) で入れ替える場合（value）を足し、対象に報告01、03、04 の日本語版と英語版を入れた。第4ラウンドのログでは ROUND4-RESULTS.md と報告6本、第3ラウンドのログでは ROUND3-RESULTS.md を見る。第3ラウンドのログは (i) と (ii) の値の行が同じなので、value は当てない。報告01 には value を当てない（入れ替えた値について主張していない）。2026-12-05 に流して、壊す前のページ8本はリポジトリとバイト単位で同じで、壊した37通りはすべて狙った検査で止まった（0 failed）。報告のテンプレートと `gen_r2.py` を H-01 の前に戻した写しで流すと、12通りが FAIL になった。そのうち10通り（入れ替え6、value 4）は、報告の生成が終了コード0で通った |
| H-03 | 公開するときに依頼者がすること。2026-12-05 の時点で、リポジトリの ref は `refs/heads/main` だけで、タグ、stash、`refs/original/` は無い。push 先（remote）は設定されていない。履歴を書き換える前の控えは、リポジトリの外の git の bundle ファイルで、リポジトリの ref ではない。公開するときは `git push origin main` だけを使い、`--all` と `--mirror` は使わない。書き換える前の履歴をこのリポジトリの外で push したことがあるかは、依頼者が確かめる。G-11 の検査のスクリプトは、監査用の一式に入れた（値は入っていない。動かすには `.env` が要る） |
