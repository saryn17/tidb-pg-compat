# 差分一覧: PostgreSQL と PostgreSQL 互換 TiDB Cloud Starter

第1ラウンド（[RESULTS.md](RESULTS.md)）と第2ラウンド（[ROUND2-RESULTS.md](ROUND2-RESULTS.md)、[PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.md)）で見つけた、PostgreSQL と結果が違う点の一覧。最後に、3つのランキングと、やらなかった項目を付けた。

## 読み方

- 比べたのは PostgreSQL 17.12、PostgreSQL 18.7（どちらもローカルの Docker）と、TiDB Cloud Starter（PostgreSQL 互換、us-east-1、ビルド `20261201-0dbe462`、`server_version_num` 170000）
- 「差分」は PostgreSQL 17.12 と結果が違うもの。PostgreSQL 18.7 は、No. 31 を除くすべての行で 17.12 と同じ結果だった
- TiDB は3回流し、3回とも同じ結果だった（pg_dump の出力は、毎回変わる `\restrict` の鍵を除いて同じ）。並列実験は回数が毎回揺れるので、エラーの出る文の種類と、最終値が成功件数と合うかを比べた
- レイヤーは記事の骨組みの5つ。1 接続、2 構文、3 意味、4 メタデータ（カタログ、エラーの欄、ツール）、5 トランザクション
- 危険度は指示書の物差し。S はデータが黙って壊れる・消える・他人に見える、A はエラーにならず誤った結果で動く、B はエラーは出るが場所・種類・中身が違う、C は運用やツール、D は表示やメッセージ。影響の出る書き方をアプリがしたときの重さで付けた。PostgreSQL では成功する文がいつもエラーになるもの（構文や関数が無い）は、最初に動かしたときに気付くので C にした。値によってだけエラーになるものは B にした
- 公式記載は [FACTCHECK.md](FACTCHECK.md) の分類。個別記載あり（その挙動を名指しで書いている）、一般的な記載のみ（それを含む節の一般論だけがある）、記載なし。第1ラウンドと P0 の行は、互換性ページ、型のページ、トランザクションのページ、FAQ、拡張機能のページを見た。P1 で足した行（No. 2、3、6〜9、19、20、26〜30、41〜44）は、互換性ページ、型のページ、FAQ を見た
- 確度は、データベースの応答を実測したものを「実測」、アプリやライブラリの動きのうち動かしていない部分を含むものを「一部実測」と書いた
- 最小再現は TiDB のログ。実行した SQL と出力がそのまま入っている。2セッションのものは、どのセッションがどの順で送ったかと時刻も入っている
- 報告候補は、指示書の3種類（公式ドキュメントの誤り、未記載の差分、バグらしきもの）のどれに当たるか

## 差分の表

| No. | 差分 | レイヤー | 危険度 | 公式記載 | 確度 | 最小再現 | 報告候補 |
|---|---|---|---|---|---|---|---|
| 1 | SERIALIZABLE を指定しても Write Skew を防げない。当直表（Case 5）で、PostgreSQL は後の COMMIT が `40001` になり当直が1人残る。TiDB は REPEATABLE READ に格下げされ、両方コミットして当直0人。格下げの `WARNING 01000` は出るが、JDBC では Connection の警告に載るだけで例外にならない（No. 32） | 5 | S | 個別記載あり（SSI 非対応と格下げ。Write Skew が起きることは書いていない） | 実測 | [Case 5](results/tidb/case5_S_run1_20261203-171638.txt) | いいえ（記載あり） |
| 2 | オフセットの無い日時の文字列を timestamptz にすると、セッションの TimeZone に関係なく UTC の時刻として扱う。Asia/Tokyo のセッションで `'2026-12-03 12:00:00'` を入れると、PostgreSQL は東京の 12:00（エポック秒 1796266800）、TiDB は UTC の 12:00（東京の 21:00、1796299200）を保存する。エラーは出ない。リテラル、`::timestamp` を経たもの、timestamp の列からの代入、PREPARE の引数で同じ。オフセット付きの入力と `date` からの変換は正しい。同じセッションの `WHERE t = '2026-12-03 12:00:00'` は、ずれて入った行に一致し、正しく入った行に一致しない。pgJDBC（JVM を Asia/Tokyo）でも、`setObject(LocalDateTime)` と `setString` で入れた値が9時間ずれ、`setTimestamp` と `setObject(OffsetDateTime)` は正しかった。ただしこのときの TiDB のセッションは No. 7 のとおり UTC なので、JDBC のずれは No. 7 だけでも起きる（PostgreSQL は `setString` を `42804` で拒否） | 3 | S | 記載なし | 実測 | [r2_probe_tz](results/tidb/r2_probe_tz_20261204-054619.txt)、[TzJdbc](results/tidb/r2_tz_jdbc_20261204-054802.txt) | はい（バグらしきもの） |
| 3 | NUMERIC の有効桁が約29桁で、それを超える値をエラーなしで丸めて保存する。NUMERIC(38,20) の列に `123456789012345678.12345678901234567890` を入れると `123456789012345678.12345678901` になる。精度を指定しない NUMERIC の列でも、小数40桁の値が28桁になる。宣言した精度やスケールは上限を広げない。送った値の定数も同じように丸められるので、SQL の `=` で比べると一致する。整数部が上限を超える値はエラーになる（No. 19） | 3 | S | 個別記載あり（96 ビットの係数、小数部は28桁まで、宣言した精度にかかわらず適用、丸めの例） | 実測 | [r2_probe_numlit](results/tidb/r2_probe_numlit_20261204-055854.txt) | いいえ（記載あり） |
| 4 | ENUM の比較演算子、MIN／MAX、greatest／least が、宣言順ではなくラベルの文字列順。`p > 'low'` は PostgreSQL で medium と high、TiDB で medium だけ。`priority >= 'medium'` の抽出で high が漏れる（シナリオ4）。索引を張っても同じ。`ALTER TYPE ... ADD VALUE` の BEFORE／AFTER で `pg_enum.enumsortorder` は宣言の順に振り直されるが、比較は文字列の順のまま | 3 | A | 一般的な記載のみ（並び順の1文だけ。比較と MIN／MAX は書いていない） | 実測 | [Case 2](results/tidb/case2_enum_20261203-171601.txt)、[r2_p1_enum](results/tidb/r2_p1_enum_20261204-053724.txt) | はい（未記載の差分） |
| 5 | ENUM の ORDER BY がラベルの文字列順（high → low → medium）。PostgreSQL は宣言順（low → medium → high） | 3 | A | 個別記載あり | 実測 | [Case 2](results/tidb/case2_enum_20261203-171601.txt) | いいえ（記載あり） |
| 6 | timestamptz を `::text`、`CAST(... AS varchar)`、`\|\|`、`concat()`、`format()` で文字列にすると、セッションの TimeZone に関係なく UTC の時刻をオフセット無しで返す。Asia/Tokyo のセッションで、東京の 21:00 の値が `2026-12-03 12:00:00`（PostgreSQL は `2026-12-03 21:00:00+09`）。列をそのまま返すとき、`to_char`、`to_json`、`json_build_object`、`row_to_json`、`json_agg` は PostgreSQL と同じ | 3 | A | 記載なし | 実測 | [r2_probe_tztext](results/tidb/r2_probe_tztext_20261204-060253.txt)、[P1Jdbc の 6](results/tidb/p1jdbc_20261204-053912.txt) | はい（バグらしきもの。No. 2 と同じ報告にまとめられる） |
| 7 | pgJDBC で接続したセッションの TimeZone が、JVM のタイムゾーンではなく UTC になる。JVM を Asia/Tokyo にすると、接続直後の `SHOW TimeZone` は PostgreSQL が `Asia/Tokyo`、TiDB が `UTC`。セッションのタイムゾーンで計算するもの（日付の境目、`to_char`、`extract(hour ...)` など）は UTC で計算されることになる（この計算を JDBC からは試していない） | 1 | A | 記載なし | 一部実測 | [TzJdbc](results/tidb/r2_tz_jdbc_20261204-054802.txt) | はい（未記載の差分） |
| 8 | `to_char` の日時の書式のうち、`HH12`、`AM`、`Day`、`Mon`、`FM`、`IYYY`、`IW`、`ID`、`DDD`、`Q` を正しく扱わない。そのまま文字として出すか、一部だけ置き換える。`'FMMonth FMDD'` が `F12onth FM03`、`'YYYY/MM/DD HH12:MI AM'` で 21:05 が `2026/12/03 HH12:05 AM`（PostgreSQL は `2026/12/03 09:05 PM`）。エラーは出ない。`YYYY-MM-DD HH24:MI:SS.MS` と、数値の `to_char` は同じ | 3 | A | 記載なし | 実測 | [r2_p1_datetime の 4](results/tidb/r2_p1_datetime_20261204-053800.txt) | はい（バグらしきもの） |
| 9 | CHAR(n) を VARCHAR として扱い、空白で埋めない。`'a'::char(3) = 'a  '` が f（PostgreSQL は t）。`'ab '` を入れると末尾の空白が残る。`octet_length('a'::char(3))` が 1（PostgreSQL は 3）。`pg_typeof`、information_schema、JDBC でも VARCHAR として見える | 3 | A | 個別記載あり（空白で埋めないこと、空白で埋めた文字列との比較が違いうること） | 実測 | [r2_p1_types の 5](results/tidb/r2_p1_types_20261204-053736.txt) | いいえ（記載あり） |
| 10 | `FOR KEY SHARE` が、他のセッションの未コミットの非キー列の UPDATE を待つ。PostgreSQL は待たない。READ COMMITTED では、TiDB は待った後に WHERE を新しい値で判定して0行を返し、PostgreSQL は待たずにコミット済みの行を返す。REPEATABLE READ では、TiDB は待った後に古い行を返す（返す行は PostgreSQL と同じ） | 5 | A | 記載なし | 実測 | [READ COMMITTED](results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt)、[REPEATABLE READ](results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt) | はい（未記載の差分） |
| 11 | REPEATABLE READ で、スナップショットの後に他のセッションが変えてコミットした行を、ロックを取る読み取りで読むと、古い値を返して成功する。`40001` は COMMIT で出る。PostgreSQL はその読み取りの文で `40001`。`FOR UPDATE`、`FOR NO KEY UPDATE`、`FOR SHARE`、`NOWAIT`、`SKIP LOCKED` で同じ。古い値を返した `FOR UPDATE` も行ロックは持つ（第3のセッションの UPDATE が待った） | 5 | B | 一般的な記載のみ（明示的な行ロックで特定の不変条件を守れるという一般文） | 実測 | [mr-forupdate](results/tidb/mr-forupdate_RR_run1_20261203-172641.txt)、[FOR NO KEY UPDATE](results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt)、[SKIP LOCKED](results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt)、[第3のセッション](results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt) | はい（未記載の差分） |
| 12 | REPEATABLE READ で、同じ状況の UPDATE（条件付き、`version` 列の楽観ロック、`RETURNING` 付き）が、スナップショットの値で判定して `UPDATE 1` を返す。`RETURNING` もスナップショットの値から計算した値を返す。`INSERT ... ON CONFLICT DO UPDATE` は、スナップショットに無い行（他のセッションがコミットしたもの）と衝突させ、その行の値から更新して `INSERT 0 1` を返す。どれも `40001` は COMMIT で出る。PostgreSQL はその文で `40001`。最終データは同じで、Lost Update は起きない | 5 | B | 記載なし | 実測 | [Case 7-1](results/tidb/case7-1_RR_run1_20261203-171901.txt)、[RETURNING](results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt)、[version 列](results/tidb/r2-version_RR_run1_20261203-185954.txt)、[ON CONFLICT](results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt) | はい（未記載の差分） |
| 13 | REPEATABLE READ で、ロックを取る読み取りだけをして何も書かないトランザクションの COMMIT が `40001` になる。普通の SELECT だけなら COMMIT は成功する（PostgreSQL と同じ） | 5 | B | 記載なし | 実測 | [mr-forupdate-nowrite](results/tidb/mr-forupdate-nowrite_RR_run1_20261203-172902.txt)、[普通の SELECT](results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt) | はい（未記載の差分） |
| 14 | REPEATABLE READ で、PostgreSQL では成功する組み合わせが、TiDB では COMMIT で `40001` になる。相手が `FOR UPDATE` で読んだだけで書かずにコミットした行を、待った後に更新した場合。相手が非キー列を変えた行を `FOR KEY SHARE` で読んだ場合 | 5 | B | 記載なし | 実測 | [r2-cx-lockonly](results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt)、[r2-lockchanged-keyshare](results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt) | はい（未記載の差分） |
| 15 | No. 12 の COMMIT 時の `40001` が、Spring の DataSourceTransactionManager では `TransactionSystemException` になり、`ConcurrencyFailureException` で指定した `@Retryable` が再試行しない。JPA と JdbcTransactionManager は `CannotAcquireLockException` に変換し、再試行される（追加1） | 5 | B | 記載なし | 実測 | [Spring の retry](results/tidb/spring_all_defaultschema_20261203-222146.txt) | いいえ（Spring 側の変換の違い。元の差分は No. 12） |
| 16 | テーブル制約の違反（`23505`、`23503`、`23502`、`23514`）で、エラーの SCHEMA、TABLE、COLUMN、CONSTRAINT の欄が空。メッセージ本文には制約名が入る。pgJDBC の `getServerErrorMessage().getConstraint()` が `null` を返し、制約名で分岐するコードが汎用の文言に落ちる（シナリオ5）。Hibernate の `getConstraintName()` は名前を返す。ドメインの CHECK の違反では、SCHEMA、DATATYPE、CONSTRAINT の欄が入る | 4 | B | 記載なし | 実測 | [エラーの全欄](results/tidb/errfields_20261203-182028.txt) | はい（未記載の差分） |
| 17 | `UNIQUE DEFERRABLE` を受け付けるが、1行ごとに検査する。PostgreSQL は INITIALLY IMMEDIATE なら文の終わり、INITIALLY DEFERRED なら COMMIT で検査する。2行の値の入れ替えが TiDB では `23505` になる（追加2） | 3 | B | 記載なし（遅延の記載は外部キーだけ） | 実測 | [r2_ddl の 5](results/tidb/r2_ddl_20261203-215402.txt) | はい（未記載の差分） |
| 18 | SMALLINT の範囲外の値を、列を通らない式が返す。`SELECT 32768::smallint` は 32768、`32767::smallint + 1::smallint` は 32768、`'40000'::smallint` は 40000、`pg_typeof(32768::smallint)` は integer。JDBC の ResultSetMetaData でも `v::smallint` は int4。PostgreSQL はどれも `22003`（型は smallint）。列に入れると TiDB も `22003` になるので、エラーの出る場所が式から列への書き込みに移る | 3 | B | 個別記載あり（範囲は強制されない。明示的キャストは代入より緩い）。`pg_typeof` が integer になることは記載なし | 実測 | [列を通らない式](results/tidb/probe_smallint2_20261203-173056.txt)、[r2_p1_types の 1、2](results/tidb/r2_p1_types_20261204-053736.txt) | はい（バグらしきもの。`pg_typeof` の型） |
| 19 | NUMERIC の整数部が `79228162514264337593543950335`（2 の 96 乗から 1 を引いた値）を超える値と、`1e29` 以上の指数表記のリテラルが `22P02 invalid input syntax for type numeric`。メッセージは構文の誤りと言い、上限を超えたことを言わない。桁の多い積（`1e20::numeric * 1e20`）は `22003`。PostgreSQL はどれも値を返す。`'NaN'::numeric` と `'Infinity'::numeric` も `22P02` | 3 | B | 個別記載あり（整数の上限）。NaN、Infinity、エラーの種類は記載なし | 実測 | [r2_probe_numlit](results/tidb/r2_probe_numlit_20261204-055854.txt)、[r2_p1_numeric の 4](results/tidb/r2_p1_numeric_20261204-053746.txt) | はい（NaN と Infinity は未記載の差分。上限は記載あり） |
| 20 | `'2026-12-03 24:00:00'::timestamp` が `22P02`。PostgreSQL は翌日の 0 時として受け付ける | 3 | B | 記載なし | 実測 | [r2_p1_datetime の 5](results/tidb/r2_p1_datetime_20261204-053800.txt) | はい（未記載の差分） |
| 21 | 括弧なしの `current_schema` と `current_role` が `42601` の構文エラー。`current_schema()`、`CURRENT_USER`、`session_user`、`current_catalog` などは通る。Flyway 12.11.0 は起動時に `SELECT current_schema` を送るので、設定なしでは Spring Boot のアプリが起動しない（シナリオ6）。`spring.flyway.default-schema=public` で起動する | 2 | C | 記載なし | 実測 | [括弧なしの関数](results/tidb/r2_probe_sqlfuncs_20261203-221738.txt)、[Spring の起動](results/tidb/spring_all_20261203-221515.txt) | はい（バグらしきもの） |
| 22 | `EXCLUDE USING gist` が `42601` の構文エラー。テーブルが作られない（シナリオ15） | 2 | C | 記載なし | 実測 | [r2_ddl の 7](results/tidb/r2_ddl_20261203-215402.txt) | はい（未記載の差分） |
| 23 | `INSERT ... OVERRIDING SYSTEM VALUE` が `42601` の構文エラー。`GENERATED ALWAYS AS IDENTITY` の列そのものは作れ、値を指定した INSERT は PostgreSQL と同じく `428C9` | 2 | C | 記載なし | 実測 | [r2_ddl の 9](results/tidb/r2_ddl_20261203-215402.txt) | はい（未記載の差分） |
| 24 | 制約定義の文字列が正規化されない。`pg_get_constraintdef` と `\d` が `CHECK (price > 0)`、PostgreSQL は `CHECK ((price > (0)::numeric))`。`information_schema.check_constraints` の `check_clause` も同じ。pg_dump の CHECK と VIEW の式も括弧の少ない形で出る（PostgreSQL 17 には戻せた）。文字列で比べるスキーマ差分ツールが差分と判定しうる | 4 | C | 一般的な記載のみ（カタログは PostgreSQL と同一ではない） | 実測 | [Case 3](results/tidb/case3_check_20261203-171614.txt)、[pg_dump](results/tidb/r2_p1_dump_20261204-053956.txt) | いいえ（一般的な記載の範囲） |
| 25 | `information_schema.table_constraints` と `check_constraints` に NOT NULL の行が無い。PostgreSQL 17 は `2200_..._not_null`、18 は `products_id_not_null` の名前で出す | 4 | C | 一般的な記載のみ（同上） | 実測 | [Case 3](results/tidb/case3_check_20261203-171614.txt)、[r2_p1_meta の 2](results/tidb/r2_p1_meta_20261204-053852.txt) | いいえ（一般的な記載の範囲） |
| 26 | `enum_range`、`enum_first`、`enum_last` が `42883`（関数が無い） | 2 | C | 記載なし | 実測 | [r2_p1_enum の 4](results/tidb/r2_p1_enum_20261204-053724.txt) | はい（未記載の差分） |
| 27 | `to_date(text, text)` と `to_timestamp(text, text)` が `42883`（関数が無い） | 2 | C | 記載なし | 実測 | [r2_p1_datetime の 4](results/tidb/r2_p1_datetime_20261204-053800.txt) | はい（未記載の差分） |
| 28 | pgJDBC の `DatabaseMetaData` の `getPrimaryKeys`、`getIndexInfo`、`getBestRowIdentifier` が `42883`（`information_schema._pg_expandarray` が無い）。`getTables`、`getColumns`、`getImportedKeys`、`getExportedKeys`、`getCrossReference`、権限の2つ、`getTypeInfo` は PostgreSQL と同じ行を返す。どのツールがこの3つを呼ぶかは確かめていない。Hibernate の `ddl-auto=validate` は通った | 4 | C | 一般的な記載のみ（カタログは一部しか実装していない。ツールは使う前に確かめるべき） | 実測 | [MetaJdbc](results/tidb/r2_meta_jdbc_20261204-055422.txt) | はい（バグらしきもの） |
| 29 | データベースの照合順序が `C`。text の ORDER BY と大小比較が文字コードの順になる（`'a' < 'B'` が f、大文字が小文字より前）。比べた PostgreSQL のコンテナは `en_US.utf8`。PostgreSQL でもデータベースを `C` で作れば同じ順になるので、既定の設定の違いとして C にした | 3 | C | 記載なし | 実測 | [r2_p1_ident の 3、4](results/tidb/r2_p1_ident_20261204-053820.txt) | はい（未記載の差分） |
| 30 | 既定の `statement_timeout` が 12 時間（`43200000ms`）、`idle_in_transaction_session_timeout` が 5 分（`300000ms`）。PostgreSQL の既定はどちらも 0（無制限）。トランザクションを開いたまま5分止まる処理は、既定のままなら接続を切られるはず（5分待つ実験はしていない。1秒にしたときに `25P03` で切られることは PostgreSQL と同じ） | 1 | C | 記載なし | 一部実測 | [r2_p1_session の 4、5](results/tidb/r2_p1_session_20261204-053840.txt) | はい（未記載の差分） |
| 31 | `pg_constraint` に NOT NULL の行（contype `n`、`products_id_not_null`）がある。PostgreSQL 17 には無く、18 にはある。定義の文字列は 18 が `NOT NULL id`、TiDB が `NOT NULL` | 4 | D | 一般的な記載のみ（カタログは PostgreSQL と同一ではない） | 実測 | [Case 3](results/tidb/case3_check_20261203-171614.txt) | いいえ |
| 32 | SERIALIZABLE の指定は、BEGIN 時にも `SET SESSION CHARACTERISTICS` 時にも `WARNING 01000: SERIALIZABLE has been downgraded to REPEATABLE READ` を出し、`SHOW` は `repeatable read`。JDBC では `setTransactionIsolation` の後に Connection の警告に載り、`getTransactionIsolation()` は 4 を返す | 5 | D | 個別記載あり（格下げと警告）。文言と、SET 時にも出ることは記載なし | 実測 | [Case 4](results/tidb/case4_serializable_20261203-171619.txt)、[Case 8](results/tidb/case8_isowarn_20261203-172206.txt) | いいえ（記載あり） |
| 33 | 式の UNIQUE インデックス（`lower(email)`）の違反で、DETAIL が `Key ()=(foo) already exists.`。式の部分が空。PostgreSQL は `Key (lower(email))=(foo)` | 4 | D | 記載なし | 実測 | [r2_ddl の 2](results/tidb/r2_ddl_20261203-215402.txt) | はい（バグらしきもの） |
| 34 | その他のエラーの DETAIL と HINT の違い。`NULLS NOT DISTINCT` の DETAIL が `(NULL)`（PostgreSQL は `(null)`）。`WITH CHECK OPTION` の違反、NUMERIC の桁あふれ、デッドロックで DETAIL が無い（デッドロックは HINT も無い） | 4 | D | 記載なし | 実測 | [r2_ddl](results/tidb/r2_ddl_20261203-215402.txt)、[エラーの全欄](results/tidb/errfields_20261203-182028.txt) | いいえ |
| 35 | エラーに LOCATION（ソースのファイル、行、関数）の欄が無い。psql の `LINE` と `^` の行（エラーの位置）と、`CONTEXT` の行（ロック待ちのタイムアウトで PostgreSQL が出す `while updating tuple`）も無い | 4 | D | 記載なし | 実測 | [エラーの全欄](results/tidb/errfields_20261203-182028.txt)、[r2_p1_ident の 1](results/tidb/r2_p1_ident_20261204-053820.txt)、[p1-lock-timeout](results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt) | いいえ |
| 36 | SMALLINT 列への範囲外の格納で、文字列リテラルと COPY のメッセージが `smallint out of range`（PostgreSQL は `value "32768" is out of range for type smallint`）。bigint の 2147483648 では `integer out of range`（PostgreSQL は `smallint out of range`）。SQLSTATE はどれも `22003` で同じ | 4 | D | 記載なし | 実測 | [列に入る経路](results/tidb/probe_smallint_20261203-173042.txt) | いいえ |
| 37 | デッドロック（A が行1→行2、B が行2→行1）で `40P01` を受け取るセッションが違う。PostgreSQL は先に待ち始めた A、TiDB は後から循環を作った B。どちらも `40P01` で、もう一方は成功する | 5 | D | 記載なし | 実測 | [エラーの全欄](results/tidb/errfields_20261203-182028.txt) | いいえ |
| 38 | トランザクションの外で COMMIT や ROLLBACK を送っても、`WARNING 25P01: there is no transaction in progress` が出ない | 2 | D | 記載なし | 実測 | [r2_txerror](results/tidb/r2_txerror_20261203-215306.txt) | いいえ |
| 39 | 無い型への `DROP TYPE IF EXISTS` で NOTICE が出ない。`DROP TABLE IF EXISTS` は出る | 2 | D | 記載なし | 実測 | [DROP TYPE](results/tidb/probe_droptype_20261203-173242.txt) | いいえ |
| 40 | 応答タグの違い。`DROP DOMAIN` が `DROP TYPE`、ロールの `GRANT` が `GRANT`（PostgreSQL は `GRANT ROLE`） | 2 | D | 記載なし | 実測 | [r2_ddl の 11](results/tidb/r2_ddl_20261203-215402.txt)、[r2_rls](results/tidb/r2_rls_20261203-222956.txt) | いいえ |
| 41 | REAL を DOUBLE PRECISION として扱う。`r = 0.1` が t（PostgreSQL は f）、`0.1::real + 0.2::real` が `0.30000000000000004`（PostgreSQL は `0.3`）、`'1e39'::real` が `1e+39`（PostgreSQL は `22003`）。JDBC の `getObject` が Float ではなく Double を返す。精度と範囲が広がる方向の違い | 3 | D | 個別記載あり | 実測 | [r2_p1_types の 6](results/tidb/r2_p1_types_20261204-053736.txt)、[r2_probe_numlit の 2](results/tidb/r2_probe_numlit_20261204-055854.txt) | いいえ（記載あり） |
| 42 | `date_trunc('month', DATE ...)` が timestamp を返す（PostgreSQL は timestamptz）。`SHOW TimeZone` の列名が `timezone`、既定の値が `UTC`（比べた PostgreSQL のコンテナは `Etc/UTC`） | 3 | D | 記載なし | 実測 | [r2_p1_datetime の 2、3](results/tidb/r2_p1_datetime_20261204-053800.txt) | いいえ |
| 43 | 持っていないアドバイザリーロックを `pg_advisory_unlock` で外したとき、PostgreSQL は `WARNING 01000: you don't own a lock of type ExclusiveLock` を出す。TiDB は出さない（返す値はどちらも f） | 2 | D | 記載なし | 実測 | [r2_p1_session の 1](results/tidb/r2_p1_session_20261204-053840.txt) | いいえ |
| 44 | メタデータの小さな違い。ResultSetMetaData の ENUM の列の `getColumnTypeName` が `text`（PostgreSQL は型の名前）。`getDatabaseMinorVersion` が 0。`information_schema.sequences` の `start_value` と `increment` が数値の型（PostgreSQL は文字列の型）。`getFunctions` で `pg_catalog.lower` を引くと1行（PostgreSQL は3行）。pg_dump の出力に `SET default_table_access_method` が無い | 4 | D | 一般的な記載のみ（カタログは PostgreSQL と同一ではない） | 実測 | [P1Jdbc](results/tidb/p1jdbc_20261204-053912.txt)、[r2_p1_meta](results/tidb/r2_p1_meta_20261204-053852.txt)、[MetaJdbc](results/tidb/r2_meta_jdbc_20261204-055422.txt)、[pg_dump](results/tidb/r2_p1_dump_20261204-053956.txt) | いいえ |

## 公式ドキュメントと実測が食い違うもの

PostgreSQL との差分ではない。TiDB は PostgreSQL と同じ結果を返したが、公式ドキュメントは違う挙動を書いている。引用は [FACTCHECK.md](FACTCHECK.md) の表A、表D、表F。

| 項目 | 公式の記載 | 実測（PostgreSQL 17 と同じ） | 最小再現 |
|---|---|---|---|
| `DEFERRABLE INITIALLY DEFERRED` の外部キー | 互換性ページ: 受け付けるが、COMMIT ではなく即時に検査する | 親の無い子の INSERT は `INSERT 0 1` を返し、COMMIT で `23503`。子を先に入れて同じトランザクションで親を入れる形は COMMIT が通る。`SET CONSTRAINTS` も PostgreSQL と同じ | [r2_probe_fk](results/tidb/r2_probe_fk_20261203-215735.txt) |
| `FOR EACH STATEMENT` のトリガー | 互換性ページ: 受け付けるが、行単位の意味で実行する | 3行の INSERT ... SELECT、UPDATE、DELETE で、文単位トリガーは BEFORE と AFTER が各1回。0行の DELETE でも各1回 | [r2_probe_trigger](results/tidb/r2_probe_trigger_20261203-221444.txt) |
| SMALLINT の範囲 | 互換性ページと型のページ: PostgreSQL の SMALLINT の範囲は強制されない | 列への格納は、UPDATE、INSERT ... SELECT、文字列、COPY のどの経路でも `22003` で拒否される。範囲外が通るのは列を通らない式だけ（No. 18） | [列に入る経路](results/tidb/probe_smallint_20261203-173042.txt) |

## ランキング

### 記事映えトップ3

1. **No. 2 オフセットの無い日時が UTC として入る**。`SET TIME ZONE 'Asia/Tokyo'` と1行の INSERT で、保存される時刻が9時間ずれる。Java の `LocalDateTime` で入れた値も9時間ずれる（こちらは No. 7 のセッションのタイムゾーンも関わる）。エラーは出ない。公式ドキュメントに記載が無い
2. **No. 11、12 REPEATABLE READ のロック読み取りと UPDATE が古い値で成功する**。`FOR UPDATE` が、他のセッションがすでにコミットした更新を反映しない古い値を返す。UPDATE の `RETURNING` もその古い値から計算した結果を返し、COMMIT で初めて `40001` になる。PostgreSQL ではその読み取りや UPDATE の文で `40001` になる手順なので、同じ2セッションの手順を並べると違いがそのまま見える
3. **No. 4 ENUM の `>=` で high が漏れる**。`CREATE TYPE ... AS ENUM ('low', 'medium', 'high')` の列に3つの値を入れ、`WHERE p >= 'medium'` で探すと、PostgreSQL は medium と high の2行、TiDB は medium の1行を返す

### 実務危険度トップ5

1. **No. 2 オフセットの無い日時が UTC として入る（S）**。日本時間で動くアプリが `LocalDateTime` や日時のリテラルを使うと、保存される時刻が9時間ずれる（JDBC では No. 7 も関わる）。同じ形の文字列で検索すると、ずれて入った行が一致する
2. **No. 1 SERIALIZABLE で Write Skew が起きる（S）**。SERIALIZABLE に頼って不変条件（当直が1人以上など）を守っているアプリで、両方のトランザクションがコミットする。格下げは公式に書かれているが、JDBC では警告が例外にならない
3. **No. 4 ENUM の比較が文字列順（A）**。状態や優先度を ENUM で持ち、`>=` や `<` で抽出するアプリが、誤った行を返す
4. **No. 6 timestamptz を文字列にすると UTC でオフセット無し（A）**。SQL の中で文字列を組み立てるもの（`||` での連結、CSV の出力など）が、9時間ずれた時刻をオフセット無しで出す
5. **No. 8 `to_char` の日時の書式（A）**。帳票や画面の日付の書式に `Day`、`Mon`、`HH12`、`AM` を使うと、エラーにならずに崩れた文字列を返す

No. 3（NUMERIC の丸め、S）は、有効桁が29桁を超える値に限られ、公式に書かれているので入れなかった。

### PingCAP 報告候補

報告の単位にまとめ、優先する順に並べた。

1. **タイムゾーン（No. 2、6、7）**。バグらしきもの。オフセットの無い入力を UTC として読む、文字列にすると UTC でオフセットが無い、接続時の TimeZone が反映されない。公式記載なし
2. **`to_char` の日時の書式（No. 8）と、`to_date`・`to_timestamp` が無いこと（No. 27）**。前者はバグらしきもの、後者は未記載の差分
3. **REPEATABLE READ のロックと書き込みの挙動（No. 10〜14）**。未記載の差分。ロック読み取りと UPDATE がスナップショットの値で成功し COMMIT で `40001`、ON CONFLICT はコミット済みの行と衝突、書かないトランザクションの COMMIT 失敗、PostgreSQL で成功する組み合わせの失敗、`FOR KEY SHARE` の待ち
4. **ENUM（No. 4、26）**。未記載の差分。比較、MIN／MAX、greatest／least の順と、`enum_range` などの関数
5. **JDBC の DatabaseMetaData（No. 28）**。バグらしきもの。`information_schema._pg_expandarray` が無く、標準の API が3つ失敗する
6. **括弧なしの `current_schema`（No. 21）**。バグらしきもの。Flyway の既定の設定で Spring Boot が起動しない
7. **エラーの欄（No. 16、33）**。テーブル制約の違反で SCHEMA、TABLE、COLUMN、CONSTRAINT が空。式の UNIQUE の DETAIL が `Key ()`
8. **受け付けない構文と値、制約の検査時点（No. 17、19、20、22、23）**。DEFERRABLE UNIQUE の検査時点、NUMERIC の NaN と Infinity、`24:00:00`、EXCLUDE、OVERRIDING SYSTEM VALUE
9. **既定値（No. 29、30）**。照合順序が `C`、`statement_timeout` と `idle_in_transaction_session_timeout` の既定値。ドキュメントへの追記の依頼
10. **SMALLINT の式の型（No. 18）**。`pg_typeof(32768::smallint)` が integer
11. **公式ドキュメントの誤り（上の「食い違うもの」の3件）**。遅延外部キー、文単位トリガー、SMALLINT の範囲。実測は PostgreSQL と同じなので、ドキュメントの記述を直す依頼

セキュリティ上の問題らしきものは見つからなかった（行レベルセキュリティと列単位の GRANT は、ロールを2つ作って確かめた範囲で効いた）。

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
| JDBC で、セッションのタイムゾーンを使う計算（No. 7） | 接続直後の `SHOW TimeZone` だけを見た |
| RU の実測 | このインスタンスのコンソールに RU が出ない（依頼者が画面で確認） |
