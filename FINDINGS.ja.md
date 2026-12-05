# 差分一覧: PostgreSQL と PostgreSQL 互換 TiDB Cloud Starter

[English](FINDINGS.md) | **日本語**

第1ラウンドから第4ラウンドまでに見つけた、PostgreSQL と結果が違う点の一覧。結果のページは、第1ラウンドが [RESULTS.md](RESULTS.ja.md)、第2ラウンドが [ROUND2-RESULTS.md](ROUND2-RESULTS.ja.md) と [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.ja.md)、第2ラウンドの監査を受けて足した第3ラウンドが [ROUND3-RESULTS.md](ROUND3-RESULTS.ja.md)、第3ラウンドの監査を受けて足した第4ラウンドが [ROUND4-RESULTS.md](ROUND4-RESULTS.ja.md)。一覧のあとに、3つのランキング、やらなかった項目、第2〜第4ラウンドの監査への対応を載せた。

## 読み方

- 比べたのは PostgreSQL 17.12、PostgreSQL 18.7（どちらもローカルの Docker）と、TiDB Cloud Starter（PostgreSQL 互換、us-east-1、ビルド `20261201-0dbe462`、`server_version_num` 170000）
- 「差分」は PostgreSQL 17.12 と結果が違うものを指す。PostgreSQL 18.7 で実行したログ119件を、17.12 の同じ名前のログとスクリプトで比べた（[tools/sweep1718.py](tools/sweep1718.py)。LOCATION 行は比べていない）。違いが出たのは9件で、内訳は NOT NULL 制約のメタデータ（Case 3。No. 25 と No. 31）、バージョンの表示（5件）、エラーの LOCATION の欄の行番号と関数名、およびデッドロックのトランザクション番号、手元の pg_dump 17.12 が 18.7 に対応していないこと、第1ラウンドの Java の実行用プログラムが JDK のバージョンを出力していたこと。NOT NULL 制約のメタデータを除けば、試した SQL の結果の意味は 17.12 と同じだった
- TiDB では各実験を3回実行し、3回とも同じ結果だった（pg_dump の出力は、毎回変わる `\restrict` の鍵を除いて同じ）。例外として、第1ラウンドの環境の確認、第2ラウンドの段階5の再実行、第4ラウンドの `tidb_version()` は1回だけ実行した（それぞれの結果のページに書いた）。並列実験は成功や失敗の件数が毎回変わるので、エラーの出る文の種類と、最終値が成功件数と合うかを比べた
- レイヤーは記事の構成に合わせた5つで、1 接続、2 構文、3 意味、4 メタデータ（カタログ、エラーの欄、ツール）、5 トランザクション
- 番号は第2ラウンドで付けたもので、ほかの文書から参照しているので変えていない。そのため、第2ラウンドの監査で危険度を変えた No. 10（A から B）と No. 41（D から A）、第3ラウンドで足した No. 45（S）、第3ラウンドの監査で別の項目にした No. 46（C）は、表の中で危険度の順に並んでいない。危険度ごとの数は S が4、A が7、B が11、C が11、D が13
- 危険度は指示書の基準で付けた。S はデータが知らないうちにおかしくなる、消える、ほかの人に見えるもの、A はエラーにならずに誤った結果で動くもの、B はエラーは出るが、出る場所や種類や中身が違うもの、C は運用やツールに関わるもの、D は表示やメッセージの違い。アプリが影響の出る書き方をしたときの重さで付けた。PostgreSQL では成功する文が TiDB ではどの値でもエラーになるもの（構文や関数が無い）は、最初に動かしたときに気付くので C にした。値によってだけエラーになるものは B にした
- 「公式記載」の列は [FACTCHECK.md](FACTCHECK.md) の分類で、個別記載あり（その挙動を具体的に書いている）、一般的な記載のみ（その挙動を含む節に一般的な説明だけがある）、記載なしの3つに分けた。第1ラウンドと P0 の行は互換性ページ、型のページ、トランザクションのページ、FAQ、拡張機能のページと照らし合わせた。P1 で足した行（No. 2、3、6〜9、19、20、26〜30、41〜44）は、互換性ページ、型のページ、FAQ と照らし合わせた。第3ラウンドで足した No. 45 は 2026-12-04 に取得した互換性ページ、型のページ、トランザクションのページ、FAQ の本文と照らし合わせた。第3ラウンドの監査のあと、2026-12-04 に「PostgreSQL Session Parameters」と「PostgreSQL Limits and Constraints」のページを取得し、全行をこの2ページとも照らし合わせた。これで分類が変わったのは No. 2、4、6、7、29、30、42。No. 42 はこのときに見落とし、第4ラウンドの監査のあとに直した。ドキュメントが PostgreSQL と同じ挙動を書いているのに実測と合わないものは、分類の後ろの括弧に「実測と食い違う」と書いた
- 「確度」の列は、データベースの応答を実測したものを「実測」、アプリやライブラリの動きのうち動かしていない部分を含むものを「一部実測」とした
- 「最小再現」の列は TiDB のログへのリンクで、実行した SQL と出力がそのまま入っている。2セッションの実験のログには、どのセッションがどの順で文を送ったかと、その時刻も入っている
- 「報告候補」の列は指示書の3種類（公式ドキュメントの誤り、未記載の差分、バグらしきもの）のどれに当たるかを示す

## 差分の表

| No. | 差分 | レイヤー | 危険度 | 公式記載 | 確度 | 最小再現 | 報告候補 |
|---|---|---|---|---|---|---|---|
| 1 | SERIALIZABLE を指定しても Write Skew を防げない。当直表の例（Case 5）では、PostgreSQL は後の COMMIT が `40001` になり、当直が1人残る。TiDB は REPEATABLE READ に下げて実行し、両方のトランザクションがコミットして当直が0人になる。下げたことを知らせる `WARNING 01000` は出るが、JDBC では Connection の警告に入るだけで、例外にはならない（No. 32） | 5 | S | 個別記載あり（SSI に対応していないことと、REPEATABLE READ に下げること。Write Skew が起きることは書いていない） | 実測 | [Case 5](results/tidb/case5_S_run1_20261203-171638.txt) | いいえ（記載あり） |
| 2 | オフセットの無い日時の文字列を timestamptz に変換すると、セッションの TimeZone に関係なく UTC の時刻として扱う。psql で `SET TIME ZONE 'Asia/Tokyo'` を実行してから `'2026-12-03 12:00:00'` を入れると、PostgreSQL は東京の 12:00（エポック秒 1796266800）を保存し、TiDB は UTC の 12:00（東京の 21:00、1796299200）を保存する。エラーは出ない。リテラル、`::timestamp` を経由した値、timestamp の列からの代入、PREPARE の引数のどれでも同じだった。オフセット付きの入力と `date` からの変換は正しく保存される。同じセッションで `WHERE t = '2026-12-03 12:00:00'` と検索すると、ずれて入った行に一致し、正しく入った行には一致しない。移行したアプリへの影響として、pgJDBC（JVM のタイムゾーンは Asia/Tokyo）で `setObject(LocalDateTime)`、`setString`、SQL 文中のリテラルを使って入れた値も9時間ずれた。URL の `options` か `SET TIME ZONE` でセッションを Asia/Tokyo にしても同じで、No. 7 の問題が無くても起きる（第3ラウンド）。`setTimestamp` と `setObject(OffsetDateTime)` では正しく保存される。`setString` については No. 46 を参照 | 3 | S | 個別記載あり（Session Parameters のページ: セッションのタイムゾーンは TIMESTAMPTZ の値の解釈に影響する。実測と食い違う） | 実測 | [r2_probe_tz](results/tidb/r2_probe_tz_20261204-054619.txt)（主証拠）、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | はい（バグらしきもの。Session Parameters のページの記載とも合わない） |
| 3 | NUMERIC の有効桁は約29桁で、それを超える値をエラーにせず丸めて保存する。NUMERIC(38,20) の列に `123456789012345678.12345678901234567890` を入れると `123456789012345678.12345678901` になる。精度を指定しない NUMERIC の列でも、小数部が40桁の値が28桁になる。精度やスケールを大きく宣言しても、この上限は変わらない。比べる側の定数も同じように丸められるので、SQL の `=` で比べると一致する。整数部が上限を超える値はエラーになる（No. 19） | 3 | S | 個別記載あり（係数は96ビット、小数部は28桁まで、宣言した精度にかかわらず適用されること、丸めの例） | 実測 | [r2_probe_numlit](results/tidb/r2_probe_numlit_20261204-055854.txt) | いいえ（記載あり） |
| 4 | ENUM の比較演算子、MIN／MAX、greatest／least が、宣言の順ではなくラベルの文字列の順で比べる。`p > 'low'` は、PostgreSQL では medium と high、TiDB では medium だけを返す。`priority >= 'medium'` で抽出すると high が漏れる（シナリオ4）。索引を作っても同じ。`ALTER TYPE ... ADD VALUE` に BEFORE／AFTER を付けると、`pg_enum.enumsortorder` は宣言の順に振り直されるが、比較は文字列の順のまま | 3 | A | 個別記載あり（Limits and Constraints のページ: 比較と並べ替えには、宣言の順ではなくラベルの文字列を使う。MIN／MAX と greatest／least は挙げていない。互換性ページは並び順についての1文だけ） | 実測 | [Case 2](results/tidb/case2_enum_20261203-171601.txt)、[r2_p1_enum](results/tidb/r2_p1_enum_20261204-053724.txt) | はい（文書改善。互換性ページにも比較の順を書くよう依頼する） |
| 5 | ENUM の ORDER BY がラベルの文字列の順（high → low → medium）になる。PostgreSQL は宣言の順（low → medium → high） | 3 | A | 個別記載あり | 実測 | [Case 2](results/tidb/case2_enum_20261203-171601.txt) | いいえ（記載あり） |
| 6 | timestamptz を `::text`、`CAST(... AS varchar)`、`\|\|`、`concat()`、`format()` で文字列にすると、セッションの TimeZone に関係なく、UTC の時刻をオフセット無しで返す。Asia/Tokyo のセッションで東京の 21:00 の値を文字列にすると `2026-12-03 12:00:00` になる（PostgreSQL は `2026-12-03 21:00:00+09`）。列の値をそのまま返すときと、`to_char`、`to_json`、`json_build_object`、`row_to_json`、`json_agg` の結果は PostgreSQL と同じ | 3 | A | 個別記載あり（Session Parameters のページ: セッションのタイムゾーンは TIMESTAMPTZ の値の表示に影響する。実測と食い違う） | 実測 | [r2_probe_tztext](results/tidb/r2_probe_tztext_20261204-060253.txt)、[P1Jdbc の 6](results/tidb/p1jdbc_20261204-053912.txt) | はい（バグらしきもの。No. 2、45 とは別に報告し、相互に参照する。Session Parameters のページの記載とも合わない） |
| 7 | pgJDBC で接続したセッションの TimeZone が、JVM のタイムゾーンではなく UTC になる。JVM を Asia/Tokyo にして接続した直後の `SHOW TimeZone` は、PostgreSQL が `Asia/Tokyo`、TiDB が `UTC` を返す。URL に `options=-c%20TimeZone=Asia/Tokyo` を付けるか、接続後に `SET TIME ZONE 'Asia/Tokyo'` を送ると、TiDB のセッションも Asia/Tokyo になる（第3ラウンド）。ただし、そうしても No. 2 と No. 45 のずれは残る。そのまま接続した場合、セッションのタイムゾーンを使う計算は UTC で行われることになる。timestamp の列の `DEFAULT LOCALTIMESTAMP` は、そのまま接続すると UTC の時刻（`LocalDateTime.now()` より約9時間前。分単位に丸めた差が -32400 秒）で入り、セッションを Asia/Tokyo にすると東京の時刻で入った（第4ラウンド）。日付の境目、`to_char`、`extract(hour ...)` などの計算は JDBC から試していない | 1 | A | 一般的な記載のみ（Session Parameters のページに `timezone` の既定値 `UTC`。接続時に送る TimeZone を使わないことは書いていない） | 一部実測 | [TzJdbc](results/tidb/r2_tz_jdbc_20261204-054802.txt)、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | はい（未記載の差分） |
| 8 | `to_char` の日時の書式のうち、`HH12`、`AM`、`Day`、`Mon`、`FM`、`IYYY`、`IW`、`ID`、`DDD`、`Q` を正しく扱わない。書式の文字をそのまま出すか、一部だけを置き換える。`'FMMonth FMDD'` は `F12onth FM03` になり、`'YYYY/MM/DD HH12:MI AM'` で 21:05 を出力すると `2026/12/03 HH12:05 AM` になる（PostgreSQL は `2026/12/03 09:05 PM`）。エラーは出ない。`YYYY-MM-DD HH24:MI:SS.MS` の書式と、数値の `to_char` は PostgreSQL と同じ | 3 | A | 記載なし | 実測 | [r2_p1_datetime の 4](results/tidb/r2_p1_datetime_20261204-053800.txt) | はい（バグらしきもの） |
| 9 | CHAR(n) を VARCHAR として扱い、空白で埋めない。`'a'::char(3) = 'a  '` が f（PostgreSQL は t）。`'ab '` を入れると末尾の空白が残る。`octet_length('a'::char(3))` が 1（PostgreSQL は 3）。`pg_typeof`、information_schema、JDBC でも VARCHAR として見える | 3 | A | 個別記載あり（空白で埋めないこと、空白で埋めた文字列との比較の結果が違う場合があること） | 実測 | [r2_p1_types の 5](results/tidb/r2_p1_types_20261204-053736.txt) | いいえ（記載あり） |
| 10 | `FOR KEY SHARE` が、ほかのセッションがまだコミットしていない非キー列の UPDATE を待つ。PostgreSQL は待たない。READ COMMITTED では、TiDB は待ったあとに WHERE を新しい値で判定して0行を返し、PostgreSQL は待たずにコミット済みの行を返す。REPEATABLE READ では、TiDB は待ったあとに古い行を返す（返す行は PostgreSQL と同じ）。待ったあとの結果はそれぞれの分離レベルの動きとして矛盾がなく、PostgreSQL との違いは待つかどうかなので B にした。待つ場面が増えるので、ロック待ちのタイムアウトやデッドロックの起き方が変わる可能性がある（試していない） | 5 | B | 記載なし | 実測 | [READ COMMITTED](results/tidb/r2-lockwait-keyshare_RC_run1_20261203-184949.txt)、[REPEATABLE READ](results/tidb/r2-lockwait-keyshare_RR_run1_20261203-184900.txt) | はい（未記載の差分） |
| 11 | REPEATABLE READ で、スナップショットを取ったあとにほかのセッションが変更してコミットした行を、ロックを取る読み取りで読むと、古い値を返して成功する。`40001` は COMMIT のときに出る。PostgreSQL はその読み取りの文で `40001` を返す。`FOR UPDATE`、`FOR NO KEY UPDATE`、`FOR SHARE`、`NOWAIT`、`SKIP LOCKED` のどれでも同じだった。古い値を返した `FOR UPDATE` も行ロックは取っている（3つ目のセッションの UPDATE が待った） | 5 | B | 一般的な記載のみ（明示的な行ロックを使えば特定の不変条件を守れる、という一般的な説明） | 実測 | [mr-forupdate](results/tidb/mr-forupdate_RR_run1_20261203-172641.txt)、[FOR NO KEY UPDATE](results/tidb/r2-lockchanged-nokey_RR_run1_20261203-185138.txt)、[SKIP LOCKED](results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt)、[3つ目のセッション](results/tidb/r2-cx-c-lock_RR_run1_20261203-183958.txt) | はい（未記載の差分） |
| 12 | REPEATABLE READ で、No. 11 と同じ状況の UPDATE（条件付き、`version` 列を使う楽観ロック、`RETURNING` 付き）が、スナップショットの値で条件を判定して `UPDATE 1` を返す。`RETURNING` もスナップショットの値から計算した値を返す。`INSERT ... ON CONFLICT DO UPDATE` は、スナップショットに無い行（ほかのセッションがコミットしたもの）との衝突として扱い、その行の値から更新して `INSERT 0 1` を返す。どの場合も `40001` は COMMIT のときに出る。PostgreSQL はその文で `40001` を返す。最終的なデータは同じで、Lost Update は起きない | 5 | B | 記載なし | 実測 | [Case 7-1](results/tidb/case7-1_RR_run1_20261203-171901.txt)、[RETURNING](results/tidb/r2-c7-returning_RR_run1_20261203-182844.txt)、[version 列](results/tidb/r2-version_RR_run1_20261203-185954.txt)、[ON CONFLICT](results/tidb/r2-upsert-update_RR_run1_20261203-190109.txt) | はい（未記載の差分） |
| 13 | REPEATABLE READ で、ロックを取る読み取りだけをして何も書かないトランザクションの COMMIT が `40001` になる。普通の SELECT だけなら COMMIT は成功する（PostgreSQL と同じ） | 5 | B | 記載なし | 実測 | [mr-forupdate-nowrite](results/tidb/mr-forupdate-nowrite_RR_run1_20261203-172902.txt)、[普通の SELECT](results/tidb/r2-cx-plain-nowrite_RR_run1_20261203-183318.txt) | はい（未記載の差分） |
| 14 | REPEATABLE READ で、PostgreSQL では成功する次の2つの組み合わせが、TiDB では COMMIT で `40001` になる。1つは、相手が `FOR UPDATE` で読んだだけで何も書かずにコミットした行を、待ったあとに更新した場合。もう1つは、相手が非キー列を変更した行を `FOR KEY SHARE` で読んだ場合 | 5 | B | 記載なし | 実測 | [r2-cx-lockonly](results/tidb/r2-cx-lockonly_RR_run1_20261203-183608.txt)、[r2-lockchanged-keyshare](results/tidb/r2-lockchanged-keyshare_RR_run1_20261203-185350.txt) | はい（未記載の差分） |
| 15 | No. 12 の COMMIT のときの `40001` は、Spring の DataSourceTransactionManager では `TransactionSystemException` になり、`ConcurrencyFailureException` を対象にした `@Retryable` が再試行しない。JPA と JdbcTransactionManager は `CannotAcquireLockException` に変換するので、再試行される（追加1） | 5 | B | 記載なし | 実測 | [Spring の retry](results/tidb/spring_all_defaultschema_20261203-222146.txt) | いいえ（Spring 側の変換の違い。元の差分は No. 12） |
| 16 | テーブル制約の違反（`23505`、`23503`、`23502`、`23514`）で、エラーの SCHEMA、TABLE、COLUMN、CONSTRAINT の欄が空になる。メッセージ本文には制約名が入る。pgJDBC の `getServerErrorMessage().getConstraint()` が `null` を返すので、制約名で分岐するコードは汎用のメッセージを出す分岐に進む（シナリオ5）。Hibernate の `getConstraintName()` は制約名を返す。ドメインの CHECK の違反では、SCHEMA、DATATYPE、CONSTRAINT の欄に値が入る | 4 | B | 記載なし | 実測 | [エラーの全欄](results/tidb/errfields_20261203-182028.txt) | はい（未記載の差分） |
| 17 | `UNIQUE DEFERRABLE` を受け付けるが、文の終わりや COMMIT まで検査を遅らせない挙動を観測した。2行の値を入れ替えると、INITIALLY IMMEDIATE では1つの UPDATE が `23505` になる（PostgreSQL は文の終わりに検査して通す）。INITIALLY DEFERRED で2つの UPDATE に分けると、最初の UPDATE で `23505` になる（PostgreSQL は COMMIT のときに検査して通す）（追加2） | 3 | B | 記載なし（検査を遅らせることの記載は外部キーだけ） | 実測 | [r2_ddl の 5](results/tidb/r2_ddl_20261203-215402.txt) | はい（未記載の差分） |
| 18 | 列に入れない式では、SMALLINT の範囲外の値がそのまま返る。`SELECT 32768::smallint` は 32768、`32767::smallint + 1::smallint` は 32768、`'40000'::smallint` は 40000、`pg_typeof(32768::smallint)` は integer を返す。JDBC の ResultSetMetaData でも `v::smallint` は int4 になる。PostgreSQL はどれも `22003` を返す（型は smallint）。列に入れると TiDB も `22003` になるので、エラーの出る場所が、式から列への書き込みに移る | 3 | B | 個別記載あり（範囲は強制されない、明示的なキャストは代入より緩い）。`pg_typeof` が integer になることは記載なし | 実測 | [列に入れない式](results/tidb/probe_smallint2_20261203-173056.txt)、[r2_p1_types の 1、2](results/tidb/r2_p1_types_20261204-053736.txt) | はい（バグらしきもの。`pg_typeof` の型） |
| 19 | 整数部が `79228162514264337593543950335`（2 の 96 乗から 1 を引いた値）を超える NUMERIC の値と、`1e29` 以上の指数表記のリテラルが `22P02 invalid input syntax for type numeric` になる。メッセージは構文の誤りとしていて、上限を超えたことは書いていない。桁の多い積（`1e20::numeric * 1e20`）は `22003` になる。PostgreSQL はどれも値を返す。`'NaN'::numeric` と `'Infinity'::numeric` も `22P02` になる | 3 | B | 個別記載あり（整数の上限）。NaN、Infinity、エラーの種類は記載なし | 実測 | [r2_probe_numlit](results/tidb/r2_probe_numlit_20261204-055854.txt)、[r2_p1_numeric の 4](results/tidb/r2_p1_numeric_20261204-053746.txt) | はい（NaN と Infinity は未記載の差分。上限は記載あり） |
| 20 | `'2026-12-03 24:00:00'::timestamp` が `22P02` になる。PostgreSQL は翌日の 0 時として受け付ける | 3 | B | 記載なし | 実測 | [r2_p1_datetime の 5](results/tidb/r2_p1_datetime_20261204-053800.txt) | はい（未記載の差分） |
| 21 | 括弧なしの `current_schema` と `current_role` が `42601` の構文エラーになる。`current_schema()`、`CURRENT_USER`、`session_user`、`current_catalog` などは通る。Flyway 12.11.0 は起動時に `SELECT current_schema` を送るので、設定を足さないと Spring Boot のアプリが起動しない（シナリオ6）。`spring.flyway.default-schema=public` を設定すると起動する | 2 | C | 記載なし | 実測 | [括弧なしの関数](results/tidb/r2_probe_sqlfuncs_20261203-221738.txt)、[Spring の起動](results/tidb/spring_all_20261203-221515.txt) | はい（バグらしきもの） |
| 22 | `EXCLUDE USING gist` が `42601` の構文エラーになり、テーブルが作られない（シナリオ15） | 2 | C | 一般的な記載のみ（GiST に対応していないことは書かれている。EXCLUDE 制約は挙げられていない） | 実測 | [r2_ddl の 7](results/tidb/r2_ddl_20261203-215402.txt) | いいえ（GiST に対応していないという記載から読み取れる。報告するなら、EXCLUDE を明記するよう文書改善を依頼する） |
| 23 | `INSERT ... OVERRIDING SYSTEM VALUE` が `42601` の構文エラーになる。`GENERATED ALWAYS AS IDENTITY` の列は作れて、値を指定した INSERT は PostgreSQL と同じく `428C9` になる | 2 | C | 記載なし | 実測 | [r2_ddl の 9](results/tidb/r2_ddl_20261203-215402.txt) | はい（未記載の差分） |
| 24 | 制約定義の文字列が正規化されない。`pg_get_constraintdef` と `\d` は `CHECK (price > 0)` を返し、PostgreSQL は `CHECK ((price > (0)::numeric))` を返す。`information_schema.check_constraints` の `check_clause` も同じ。pg_dump が出力する CHECK と VIEW の式も括弧の少ない形になる（そのダンプは PostgreSQL 17 に復元できた）。定義を文字列で比べるスキーマ差分ツールは、差分があると判定する可能性がある | 4 | C | 一般的な記載のみ（カタログは PostgreSQL と同一ではない） | 実測 | [Case 3](results/tidb/case3_check_20261203-171614.txt)、[pg_dump](results/tidb/r2_p1_dump_20261204-053956.txt) | いいえ（一般的な記載の範囲） |
| 25 | `information_schema.table_constraints` と `check_constraints` に NOT NULL の行が無い。PostgreSQL 17 は `2200_..._not_null`、18 は `products_id_not_null` の名前で出す | 4 | C | 一般的な記載のみ（同上） | 実測 | [Case 3](results/tidb/case3_check_20261203-171614.txt)、[r2_p1_meta の 2](results/tidb/r2_p1_meta_20261204-053852.txt) | いいえ（一般的な記載の範囲） |
| 26 | `enum_range`、`enum_first`、`enum_last` が `42883`（関数が無い） | 2 | C | 記載なし | 実測 | [r2_p1_enum の 4](results/tidb/r2_p1_enum_20261204-053724.txt) | はい（未記載の差分） |
| 27 | `to_date(text, text)` と `to_timestamp(text, text)` が `42883`（関数が無い） | 2 | C | 記載なし | 実測 | [r2_p1_datetime の 4](results/tidb/r2_p1_datetime_20261204-053800.txt) | はい（未記載の差分） |
| 28 | pgJDBC の `DatabaseMetaData` の `getPrimaryKeys`、`getIndexInfo`、`getBestRowIdentifier` が `42883` になる（`information_schema._pg_expandarray` が無いため）。`getTables`、`getColumns`、`getImportedKeys`、`getExportedKeys`、`getCrossReference`、権限の2つ、`getTypeInfo` は PostgreSQL と同じ行を返す。どのツールがこの3つを呼ぶかは確かめていない。Hibernate の `ddl-auto=validate` は通った | 4 | C | 一般的な記載のみ（カタログは一部しか実装されていない、ツールは使う前に確かめるべき、という記載） | 実測 | [MetaJdbc](results/tidb/r2_meta_jdbc_20261204-055422.txt) | はい（バグらしきもの） |
| 29 | データベースの照合順序が `C` で、text の ORDER BY と大小比較が文字コードの順になる（`'a' < 'B'` が f になり、大文字が小文字より前に並ぶ）。比べた PostgreSQL のコンテナは `en_US.utf8`。PostgreSQL でもデータベースを `C` で作れば同じ順になるので、既定の設定の違いとして危険度を C にした | 3 | C | 個別記載あり（Limits and Constraints のページ: 照合順序を明示しないテキストはバイト単位の順になる） | 実測 | [r2_p1_ident の 3、4](results/tidb/r2_p1_ident_20261204-053820.txt) | いいえ（記載あり） |
| 30 | 既定の `statement_timeout` が 12 時間（`43200000ms`）、`idle_in_transaction_session_timeout` が 5 分（`300000ms`）になっている。PostgreSQL の既定はどちらも 0（無制限）。トランザクションを開いたまま5分止まる処理は、既定のままなら接続を切られるはず（5分待つ実験はしていない。1秒に設定したときに `25P03` で切られることは PostgreSQL と同じだった）。公式ドキュメントの既定値（`statement_timeout` は60秒、アイドル状態のトランザクションは 600 秒）とも違う。インスタンスごとの設定で上書きされている可能性があり、どちらが本来の既定値かは確かめていない | 1 | C | 個別記載あり（Session Parameters と Limits and Constraints のページ。既定値が実測と違う） | 一部実測 | [r2_p1_session の 4、5](results/tidb/r2_p1_session_20261204-053840.txt) | はい（このインスタンスで観測した値と、記載の既定値が違う） |
| 31 | `pg_constraint` に NOT NULL の行（contype `n`、`products_id_not_null`）がある。PostgreSQL 17 には無く、18 にはある。定義の文字列は 18 が `NOT NULL id`、TiDB が `NOT NULL` | 4 | D | 一般的な記載のみ（カタログは PostgreSQL と同一ではない） | 実測 | [Case 3](results/tidb/case3_check_20261203-171614.txt) | いいえ |
| 32 | SERIALIZABLE を指定すると、BEGIN でも `SET SESSION CHARACTERISTICS` でも `WARNING 01000: SERIALIZABLE has been downgraded to REPEATABLE READ` を出し、`SHOW` は `repeatable read` を返す。JDBC では `setTransactionIsolation` のあとに Connection の警告にこの警告が入り、`getTransactionIsolation()` は 4 を返す | 5 | D | 個別記載あり（REPEATABLE READ に下げることと警告）。警告の文言と、SET のときにも出ることは記載なし | 実測 | [Case 4](results/tidb/case4_serializable_20261203-171619.txt)、[Case 8](results/tidb/case8_isowarn_20261203-172206.txt) | いいえ（記載あり） |
| 33 | 式の UNIQUE インデックス（`lower(email)`）の違反で、DETAIL が `Key ()=(foo) already exists.` になり、式の部分が空になる。PostgreSQL は `Key (lower(email))=(foo)` | 4 | D | 記載なし | 実測 | [r2_ddl の 2](results/tidb/r2_ddl_20261203-215402.txt) | はい（バグらしきもの） |
| 34 | その他のエラーの DETAIL と HINT の違い。`NULLS NOT DISTINCT` の DETAIL が `(NULL)`（PostgreSQL は `(null)`）。`WITH CHECK OPTION` の違反、NUMERIC の桁あふれ、デッドロックで DETAIL が無い（デッドロックは HINT も無い） | 4 | D | 記載なし | 実測 | [r2_ddl](results/tidb/r2_ddl_20261203-215402.txt)、[エラーの全欄](results/tidb/errfields_20261203-182028.txt) | いいえ |
| 35 | エラーに LOCATION（ソースのファイル、行、関数）の欄が無い。psql の `LINE` と `^` の行（エラーの位置）と、`CONTEXT` の行（ロック待ちのタイムアウトで PostgreSQL が出す `while updating tuple`）も無い | 4 | D | 記載なし | 実測 | [エラーの全欄](results/tidb/errfields_20261203-182028.txt)、[r2_p1_ident の 1](results/tidb/r2_p1_ident_20261204-053820.txt)、[p1-lock-timeout](results/tidb/p1-lock-timeout_RR_run1_20261204-055114.txt) | いいえ |
| 36 | SMALLINT の列に範囲外の値を入れたときのメッセージが違う。文字列リテラルと COPY では `smallint out of range` になる（PostgreSQL は `value "32768" is out of range for type smallint`）。bigint の 2147483648 では `integer out of range` になる（PostgreSQL は `smallint out of range`）。SQLSTATE はどれも `22003` で同じ | 4 | D | 記載なし | 実測 | [列に入る経路](results/tidb/probe_smallint_20261203-173042.txt) | いいえ |
| 37 | デッドロック（A が行1→行2、B が行2→行1）で、`40P01` を受け取るセッションが違う。PostgreSQL では先に待ち始めた A が、TiDB ではあとから循環を作った B が受け取る。どちらのデータベースでも、片方が `40P01` になり、もう片方は成功する。どちらを失敗させるかはアプリが当てにしてよい仕様ではないので、互換性の欠陥ではなく、実装による違いの観測として載せた | 5 | D | 記載なし | 実測 | [エラーの全欄](results/tidb/errfields_20261203-182028.txt) | いいえ |
| 38 | トランザクションの外で COMMIT や ROLLBACK を送っても、`WARNING 25P01: there is no transaction in progress` が出ない | 2 | D | 記載なし | 実測 | [r2_txerror](results/tidb/r2_txerror_20261203-215306.txt) | いいえ |
| 39 | 存在しない型に `DROP TYPE IF EXISTS` を実行しても NOTICE が出ない。`DROP TABLE IF EXISTS` では出る | 2 | D | 記載なし | 実測 | [DROP TYPE](results/tidb/probe_droptype_20261203-173242.txt) | いいえ |
| 40 | 応答タグが違う。`DROP DOMAIN` の応答が `DROP TYPE`、ロールの `GRANT` の応答が `GRANT` になる（PostgreSQL は `GRANT ROLE`） | 2 | D | 記載なし | 実測 | [r2_ddl の 11](results/tidb/r2_ddl_20261203-215402.txt)、[r2_rls](results/tidb/r2_rls_20261203-222956.txt) | いいえ |
| 41 | REAL を DOUBLE PRECISION として扱う。`r = 0.1` が t（PostgreSQL は f）、`0.1::real + 0.2::real` が `0.30000000000000004`（PostgreSQL は `0.3`）、`'1e39'::real` が `1e+39`（PostgreSQL は `22003`）。JDBC の `getObject` が Float ではなく Double を返す。等価比較の真偽と演算の結果が変わり、PostgreSQL では範囲外になる値が通るので A にした。危険度は、公式に記載があるかどうかとは別に、実務への影響で付けた（No. 9 も同じ） | 3 | A | 個別記載あり | 実測 | [r2_p1_types の 6](results/tidb/r2_p1_types_20261204-053736.txt)、[r2_probe_numlit の 2](results/tidb/r2_probe_numlit_20261204-055854.txt) | いいえ（記載あり） |
| 42 | `date_trunc('month', DATE ...)` が timestamp を返す（PostgreSQL は timestamptz）。`SHOW TimeZone` の列名が `timezone`、既定の値が `UTC`（比べた PostgreSQL のコンテナは `Etc/UTC`） | 3 | D | 個別記載あり（Session Parameters のページに `timezone` の既定値 `UTC`）。`date_trunc` の型と `SHOW` の列名は記載なし | 実測 | [r2_p1_datetime の 2、3](results/tidb/r2_p1_datetime_20261204-053800.txt) | いいえ |
| 43 | 持っていないアドバイザリーロックを `pg_advisory_unlock` で外そうとしたとき、PostgreSQL は `WARNING 01000: you don't own a lock of type ExclusiveLock` を出す。TiDB は出さない（返す値はどちらも f） | 2 | D | 記載なし | 実測 | [r2_p1_session の 1](results/tidb/r2_p1_session_20261204-053840.txt) | いいえ |
| 44 | メタデータの細かな違い。ResultSetMetaData の ENUM の列の `getColumnTypeName` が `text` を返す（PostgreSQL は型の名前）。`getDatabaseMinorVersion` が 0 を返す。`information_schema.sequences` の `start_value` と `increment` が数値の型になっている（PostgreSQL は文字列の型）。`getFunctions` で `pg_catalog.lower` を検索すると1行を返す（PostgreSQL は3行）。pg_dump の出力に `SET default_table_access_method` が無い | 4 | D | 一般的な記載のみ（カタログは PostgreSQL と同一ではない） | 実測 | [P1Jdbc](results/tidb/p1jdbc_20261204-053912.txt)、[r2_p1_meta](results/tidb/r2_p1_meta_20261204-053852.txt)、[MetaJdbc](results/tidb/r2_meta_jdbc_20261204-055422.txt)、[pg_dump](results/tidb/r2_p1_dump_20261204-053956.txt) | いいえ |
| 45 | timestamptz の値を timestamp（タイムゾーンなし）に変換すると、セッションの TimeZone ではなく UTC での日時になる。psql で `SET TIME ZONE 'Asia/Tokyo'` を実行したあと、timestamp の列に `DEFAULT CURRENT_TIMESTAMP` で入った値と `now()::timestamp` は、東京の時刻より 540 分前になる（PostgreSQL は差が0分）。`LOCALTIMESTAMP` と `now() AT TIME ZONE 'Asia/Tokyo'` は東京の時刻を返す。pgJDBC（JVM のタイムゾーンは Asia/Tokyo）では、そのまま接続しても、URL の `options` や `SET TIME ZONE` でセッションを Asia/Tokyo にしても、`DEFAULT CURRENT_TIMESTAMP` の値が `LocalDateTime.now()` より約9時間前になる（分単位に丸めた差が -32400 秒。第3・第4ラウンド）。同じ `created_at` 列に `setObject(LocalDateTime.now())` で入れた行と比べると、DEFAULT で入った行が約9時間前（同じく -32400 秒）になり、同じ列に基準の違う時刻が混ざる（第4ラウンド。PostgreSQL は差が0）。`DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` では、セッションが UTC でも Asia/Tokyo でも東京の時刻で入った。エラーは出ない | 3 | S | 記載なし（Session Parameters のページの「表示と解釈に影響する」は、timestamp への変換を挙げていない） | 実測 | [r3_ts_psql](results/tidb/r3_ts_psql_20261204-104722.txt)、[r4_ts_psql](results/tidb/r4_ts_psql_20261204-190459.txt)、[R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt) | はい（バグらしきもの） |
| 46 | pgJDBC の `setString` で timestamptz の列に日時の文字列を入れると、PostgreSQL は `42804`（列は timestamp with time zone、式は character varying）で拒否し、TiDB は受け付ける。TiDB では保存される時刻が9時間後にずれる（このずれは No. 2 に含めた）。URL に `stringtype=unspecified` を付けると PostgreSQL も受け付け、セッションの TimeZone（pgJDBC が JVM から渡した Asia/Tokyo）で東京の 12:00 として保存する。TiDB は同じ指定でも UTC の 12:00（+32400 秒）を保存した（第4ラウンド）。TiDB で `stringtype` を指定せずに `setString` を使って作ったアプリは、PostgreSQL に移すと `42804` で止まる。PostgreSQL では失敗する文が TiDB では通る違いなので C にした | 3 | C | 記載なし | 実測 | [R4TzDefaults](results/tidb/r4_tz_jdbc_20261204-190354.txt)、[R3TzJdbc](results/tidb/r3_tz_jdbc_20261204-104618.txt) | いいえ（報告01に書いた） |

## 公式ドキュメントと実測が食い違うもの

ここに挙げるのは PostgreSQL との差分ではない。TiDB は PostgreSQL と同じ結果を返したが、公式ドキュメントには違う挙動が書かれている。引用は [FACTCHECK.md](FACTCHECK.md) の表A、表D、表F にある。1つのビルド（`20261201-0dbe462`）で PostgreSQL と同じように動いたからといって、今後もそう動くとは限らない。報告では意図して改善したものか、保証していない実装なのかを確かめる依頼として書く。

| 項目 | 公式の記載 | 実測（PostgreSQL 17 と同じ） | 最小再現 |
|---|---|---|---|
| `DEFERRABLE INITIALLY DEFERRED` の外部キー | 互換性ページ: 受け付けるが、COMMIT ではなく即時に検査する。移行ガイド（英語版と日本語版）: 遅延外部キー検証はサポートしていない。`DEFERRABLE` の外部キーは即時に検証される | 親の無い子の INSERT は `INSERT 0 1` を返し、COMMIT で `23503` になる。子を先に入れ、同じトランザクションで親を入れると COMMIT が通る。`SET CONSTRAINTS` も PostgreSQL と同じ | [r2_probe_fk](results/tidb/r2_probe_fk_20261203-215735.txt) |
| `FOR EACH STATEMENT` のトリガー | 互換性ページ: 受け付けるが、行単位の意味で実行する。Limits and Constraints のページ: 受け付けるが、現在は行ごとの動作で実行する | 3行に対する INSERT ... SELECT、UPDATE、DELETE で、文単位トリガーは BEFORE と AFTER がそれぞれ1回ずつ動いた。0行の DELETE でもそれぞれ1回動いた | [r2_probe_trigger](results/tidb/r2_probe_trigger_20261203-221444.txt) |
| SMALLINT の範囲 | 互換性ページと型のページ: PostgreSQL の SMALLINT の範囲は強制されない | 列に入れる値は、UPDATE、INSERT ... SELECT、文字列、COPY のどの経路でも `22003` で拒否される。範囲外の値が通るのは、列に入れない式だけ（No. 18） | [列に入る経路](results/tidb/probe_smallint_20261203-173042.txt) |

## ランキング

### 記事で目を引くトップ3

1. **No. 2 オフセットの無い日時が UTC として入る**。psql で `SET TIME ZONE 'Asia/Tokyo'` を実行して1行 INSERT すると、保存される時刻が9時間ずれる。エラーは出ない。Session Parameters のページには、セッションのタイムゾーンが TIMESTAMPTZ の値の解釈に影響すると書かれていて、その記載とも合わない。Java の `LocalDateTime` で入れた値も、セッションを Asia/Tokyo にしたうえで9時間ずれる。同じ節で、timestamp の列に `DEFAULT CURRENT_TIMESTAMP` で9時間前の時刻が入ること（No. 45）も示せる
2. **No. 11、12 REPEATABLE READ のロックを取る読み取りと UPDATE が古い値で成功する**。`FOR UPDATE` が、ほかのセッションがコミット済みの更新を反映していない古い値を返す。UPDATE の `RETURNING` もその古い値から計算した結果を返し、COMMIT のときに初めて `40001` になる。PostgreSQL では同じ手順の読み取りや UPDATE の文で `40001` になるので、同じ2セッションの手順を並べると違いがそのまま見える
3. **No. 4 ENUM の `>=` で high が漏れる**。`CREATE TYPE ... AS ENUM ('low', 'medium', 'high')` の列に3つの値を入れ、`WHERE p >= 'medium'` で検索すると、PostgreSQL は medium と high の2行を返し、TiDB は medium の1行だけを返す。比較がラベルの文字列の順になることは Limits and Constraints のページに書かれている（互換性ページには並び順のことしか書かれていない）

### 実務危険度トップ5

1. **No. 2 オフセットの無い日時が UTC として入る（S）**。日本時間で動くアプリが `LocalDateTime` や日時のリテラルを使うと、保存される時刻が9時間ずれる。セッションのタイムゾーンを Asia/Tokyo にしても直らない。同じ形の文字列で検索すると、ずれて入った行が一致する
2. **No. 45 timestamp の列の `DEFAULT CURRENT_TIMESTAMP` に UTC の時刻が入る（S）**。作成日時を `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP` で持つアプリで、セッションが Asia/Tokyo でも9時間前の時刻が入る。同じ列にアプリが `LocalDateTime` で入れた行と比べると、DEFAULT の行が9時間前になる（第4ラウンド）。DEFAULT を `now() AT TIME ZONE 'Asia/Tokyo'` にすると、TiDB でも東京の時刻で入った
3. **No. 1 SERIALIZABLE で Write Skew が起きる（S）**。SERIALIZABLE に頼って不変条件（当直が1人以上など）を守っているアプリで、両方のトランザクションがコミットする。REPEATABLE READ に下がることは公式ドキュメントに書かれているが、JDBC では警告が例外にならない
4. **No. 4 ENUM の比較が文字列の順になる（A）**。状態や優先度を ENUM で持ち、`>=` や `<` で抽出するアプリで、誤った行が返る。Limits and Constraints のページには書かれているが、互換性ページには並び順のことしか書かれていない
5. **No. 6 timestamptz を文字列にすると UTC の時刻がオフセット無しで返る（A）**。SQL の中で文字列を組み立てる処理（`||` での連結、CSV の出力など）が、9時間ずれた時刻をオフセット無しで出力する

No. 3（NUMERIC の丸め、S）は、有効桁が29桁を超える値に限られ、公式ドキュメントにも書かれているので入れなかった。第2ラウンドで5位だった No. 8（`to_char` の日時の書式、A）は、No. 45 を入れたので6位になった。

### PingCAP 報告候補

第2ラウンドの監査の表（M-22）に合わせ、監査のあとに見つけた No. 45 を P0 に足した。報告は1件ずつ別に出し、関係するものは互いに参照する。同じ原因だとは書かない（原因は確かめていない）。下書きは日本語版と英語版を [reports/](reports/) に置いた（提出していない）。

| 優先度 | 報告テーマ | No. | 種類 | 下書き |
|---|---|---|---|---|
| P0 | オフセットの無い入力を、セッションの TimeZone を無視して timestamptz にする | 2、46 | バグ候補 | [ja](reports/ja/01-tz-naive-input.md)、[en](reports/en/01-tz-naive-input.md) |
| P0 | timestamptz を文字列にすると UTC でオフセットが無い | 6 | バグ候補 | [ja](reports/ja/02-tz-to-text.md)、[en](reports/en/02-tz-to-text.md) |
| P0 | timestamptz を timestamp にすると UTC の日時になる（監査のあとに追加） | 45 | バグ候補 | [ja](reports/ja/03-tz-to-timestamp.md)、[en](reports/en/03-tz-to-timestamp.md) |
| P1 | JDBC の接続時に TimeZone が反映されない | 7 | バグ候補 | [ja](reports/ja/04-jdbc-session-timezone.md)、[en](reports/en/04-jdbc-session-timezone.md) |
| P1 | REPEATABLE READ で、ロックを取る読み取りと UPDATE が古い値で成功し、COMMIT で `40001` になる | 10〜14 | 互換性の差 | [ja](reports/ja/05-rr-locking-reads.md)、[en](reports/en/05-rr-locking-reads.md) |
| P1 | JDBC の `DatabaseMetaData` の3つの API が失敗する | 28 | バグ候補 | [ja](reports/ja/06-jdbc-metadata.md)、[en](reports/en/06-jdbc-metadata.md) |
| P1 | `to_char` の日時の書式と、`to_date`・`to_timestamp` が無いこと | 8、27 | バグ候補・未記載の差分 | [ja](reports/ja/07-to-char.md)、[en](reports/en/07-to-char.md) |
| P1 | 括弧なしの `current_schema` と Flyway の起動 | 21 | 互換性の差 | [ja](reports/ja/08-current-schema.md)、[en](reports/en/08-current-schema.md) |
| P1 | DEFERRABLE UNIQUE を検査するタイミング | 17 | 互換性の差 | [ja](reports/ja/09-deferrable-unique.md)、[en](reports/en/09-deferrable-unique.md) |
| P2 | テーブル制約の違反でエラーの構造化フィールドが空になる | 16、33 | 互換性の差 | [ja](reports/ja/10-error-fields.md)、[en](reports/en/10-error-fields.md) |
| P2 | ENUM の関数が無いことと、互換性ページの記載（比較の順は Limits and Constraints のページに記載あり） | 4、26 | 文書改善・未記載の差分 | [ja](reports/ja/11-enum.md)、[en](reports/en/11-enum.md) |
| P2 | 公式ドキュメントの誤り（SMALLINT、遅延外部キー、文単位トリガー）。遅延外部キーは移行ガイドも対象 | 上の「食い違うもの」の3件 | 文書修正の依頼と仕様の確認 | [ja](reports/ja/12-docs-errors.md)、[en](reports/en/12-docs-errors.md) |

第2ラウンドの一覧にあった No. 18（SMALLINT の式の型）、19、20、23（受け付けない値と構文）、29、30（既定値）は、監査の表に入っていないので報告の対象から外した。No. 29 はその後、Limits and Constraints のページに記載があると分かった。No. 30 は記載の既定値と観測した値が違うが、インスタンスの設定による可能性があるので、報告の対象には入れていない。No. 22（EXCLUDE）は GiST に対応していないことが公式ドキュメントに書かれているので外した。

セキュリティ上の問題らしきものは見つからなかった（行レベルセキュリティと列単位の GRANT は、ロールを2つ作って確かめた範囲で PostgreSQL 17 と同じ結果だった。違いは `GRANT` の応答タグだけで、No. 40 に入れた）。

## やらなかった項目

| 項目 | 理由 |
|---|---|
| P2 の 5.9（長時間・大量のトランザクション） | 依頼者の決定どおり、P0 と②を先に進め、残りは時間で区切った。P1 で新しい差分（タイムゾーン、NUMERIC）が見つかったので、その確認を優先した。このインスタンスのコンソールには RU が表示されないため、大量更新でどれだけ消費するかを確かめる手段も無い |
| P2 の 5.10（JSONB、MERGE、bytea） | 同上。JSONB は `jsonb_build_object` に timestamptz を入れた結果だけを見た（No. 6 の確認の一部） |
| Spring Boot 以外のアプリ（Rails、Prisma など） | アプリは Spring Boot、JPA、Flyway の組み合わせ1つに絞った。ほかのフレームワークやドライバーでの動きは確かめていない |
| PostgreSQL 18 からの pg_dump | 手元の pg_dump 17.12 は、PostgreSQL 18 に対しては `server version mismatch` で止まる。確かめたかったのは TiDB から取ったダンプを PostgreSQL に復元できるかなので、TiDB と PostgreSQL 17 で確かめた |
| スケールゼロからの復帰、接続の切断と再接続 | 計画に入れていなかった。並列実験の途中で接続が切れたことは1回あった（ROUND2-RESULTS.md の並列実験の節） |
| LISTEN／NOTIFY の別セッション間の通知 | 同じセッションで通知を受け取れることだけを確かめた |
| `idle_in_transaction_session_timeout` の既定値（5分）を実際に待つこと | 1秒に設定したときの動きが PostgreSQL と同じことを確かめ、既定値は `SHOW` で読んだ |
| `pg_cancel_backend` と `pg_terminate_backend` | キャンセルは pgJDBC の `setQueryTimeout`（キャンセル要求を送る）で確かめた |
| `COLLATE` で照合順序を指定した並び替え（`"C"` 以外） | `COLLATE "C"` だけを試した |
| JDBC で、セッションのタイムゾーンを使う計算（No. 7） | 確かめたのは、接続直後と `SET TIME ZONE` のあとの `SHOW TimeZone`、timestamptz と timestamp の列への書き込みと読み戻し（第3ラウンド）、timestamp の列の3つの DEFAULT（第4ラウンド）まで。日付の境目、`to_char`、`extract(hour ...)` などの計算は JDBC から試していない |
| timestamp の列の DEFAULT を、UTC と Asia/Tokyo 以外のセッションで入れること | 第4ラウンドは監査の仕様どおり、この2つのセッションで実行した。`DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` がほかのセッションでも東京の時刻になるかは確かめていない |
| RU の実測 | このインスタンスのコンソールには RU が表示されない（依頼者が画面で確認） |
| 採番で、複数のノードが番号の範囲をまとめて確保する状況 | 2つのセッションから数回ずつ交互に入れた範囲だけを確かめた（`p1-seq`）。その範囲では、番号の振り方は PostgreSQL と同じだった。分散データベースで問題になりやすい、接続先のノードが分かれ、ノードごとに番号の範囲を確保する状況は作っていない |
| PostgreSQL 18 での第3・第4ラウンドの実験 | 第3・第4ラウンドは監査の仕様どおり PostgreSQL 17 と TiDB で実行した |

## 第2ラウンド監査への対応

第2ラウンドの成果物への統合監査指摘書（2026-12-04）の M-01〜M-30 について、何をしたかを1行ずつ書いた。指摘は事実を確かめてから取り込んだ。

| ID | 対応 |
|---|---|
| M-01 | 直した。PostgreSQL 17.12 と 18.7 の同じ名前のログ119件をスクリプトで比べ、違いが出た9件の中身を「読み方」に書いた。SQL の結果の意味が違ったのは NOT NULL 制約のメタデータ（No. 25、31）だけ |
| M-02 | 直した。監査用の一式（リポジトリの外）の INDEX.txt に、非公開のログは改行コードが CRLF で、末尾の空行も1行多いことを書いた |
| M-03 | 直した。PRACTICAL-SCENARIOS.md のシナリオ1・13と ROUND2-RESULTS.md の並列実験に、件数は成功率や衝突率として比べる数字ではないと注記した。2セッションの実験のログでは、待たずに終わった文の、送信から完了までの時間の中央値は PostgreSQL 17 が 0.003 秒（763文）、TiDB が 0.236 秒（1982文）だった |
| M-04 | 直した。No. 2、6、7 を別々の報告にし、互いに参照させた。同じ原因だとは書いていない |
| M-05 | 直した。No. 17、PRACTICAL-SCENARIOS.md の追加2、FACTCHECK.md の表F の同じ行を「文の終わりや COMMIT まで検査を遅らせない挙動を観測した」に直した |
| M-06 | 追加で実験した（ROUND3-RESULTS.md）。セッションを Asia/Tokyo にしても、`setObject(LocalDateTime)`、`setString`、リテラルで入れた値が9時間ずれた。No. 2 は JDBC の普通の使い方でも起きる。S ランクの発見なので、作業を続ける前に依頼者に知らせた |
| M-07 | 追加で実験した（同）。timestamp の列の `DEFAULT CURRENT_TIMESTAMP` と `now()::timestamp` が UTC の時刻になった。No. 45（S）として足した。`LocalDateTime` で書き込んで読み戻した値はずれない |
| M-08 | 直した。ハーネスがログのヘッダーにリポジトリからの相対パスを書くようにし、既存の12本のヘッダーを直した（ヘッダー以外の行は変えていない） |
| M-09 | 公開はまだしていない。公開するときはリポジトリだけにし、監査用の一式の `inputs/` と `private/` は出さない |
| M-10 | 直した。IPv4 の伏せ字の処理が、`version "` と `Temurin-` の直後、`Java` と `build` に空白を挟んだ直後、`+` の直前の数字を置き換えないようにした。既存のログの `<ip>` は書き換えず、ROUND2-RESULTS.md に JDK のバージョンだと注記した |
| M-11 | 依頼者の決定どおり、生成・照合のスクリプトを [tools/](tools/) に入れ、パスを相対パスにした。公式ページの写しは入れていない（監査用の一式にだけある） |
| M-12 | 直した。No. 41（REAL）を D から A にした |
| M-13 | 直した。No. 22 の公式記載を「一般的な記載のみ」にし、報告の単位から外した。FACTCHECK.md の表F にも GiST 非対応の原文を足した |
| M-14 | 直した。No. 10 を A から B にし、理由を書いた |
| M-15 | 直した。No. 37 に、互換性の欠陥ではなく実装による違いの観測だと書き添えた |
| M-16 | 直した。シナリオ1の位置づけを「TiDB への移行で、既存の設計上の問題が表に出やすくなる」にし、Transactional Outbox、冪等性キー、補償トランザクションを、実測していない一般的な設計の推奨として足した |
| M-17 | 書き直して実験し直した。1つの REPEATABLE READ のトランザクションで2件を続けて処理する形（`r3-queue-batch`）を PostgreSQL 17 と TiDB で3回ずつ実行し、第2ラウンドと同じ違いが出た。READ COMMITTED では違いが無かった。シナリオ3を REPEATABLE READ に限った話として書き直した |
| M-18 | 直した。ROUND2-RESULTS.md の採番の結論を「2セッション・少数回の範囲では同じ」に限定し、範囲をまとめて確保する状況を「やらなかった項目」に足した |
| M-19 | 直した。シナリオ5の回避策を、SQLSTATE と Hibernate の `getConstraintName()` を先に挙げる形にし、メッセージ本文から制約名を取り出す方法には、サーバーの言語設定に左右されることと、実測していないことを書き添えた |
| M-20 | 直した。追加1に、使ったのは Spring Framework 7.1.0 の `org.springframework.resilience.annotation.Retryable` で、Spring Retry ライブラリではないと書いた。第2ラウンド指示書の「Spring Retry など」も、そこで訂正したものとして扱った |
| M-21 | 直した。No. 2 の主証拠を psql の `r2_probe_tz` にし、JDBC の結果は移行したアプリで表に出る影響として添えた |
| M-22 | 直した。「PingCAP 報告候補」を監査の表に置き換え、監査のあとに見つけた No. 45 を P0 に足した |
| M-23 | 直した。公式ドキュメントの誤りの報告に移行ガイド（英語版と日本語版）を含め、意図した改善か保証外の実装かを確かめる依頼として書いた。FACTCHECK.md に移行ガイドの原文を足した |
| M-24 | 作った。[reports/](reports/) に、報告ごとの下書き12件を日本語と英語で置いた。下書きは、`tools/run_reports.sh` が `tools/reports/` のテンプレートとログから生成する。出力の抜粋はログから写す。本文のうちログの中身について書いた部分は、生成のときにログと照合し、合わなければ生成を止める。公式ドキュメントの引用と、ドライバーの jar を `javap` で読んだ内容は、この照合の対象外。提出はしていない。第4ラウンドの監査を受けて補足すると、照合は、指定した行がログにあるか、無いか、何行あるかを見るだけで、その行がどの接続方式や条件の出力かは見ていない。例外は報告01、03、04 のうち第4ラウンドの JDBC のログについての主張で、H-01 のあとは接続方式のブロックごとに照合する |
| M-25 | 直した。`harness/run_dump.py` が、ダンプ、復元、確認の各段階の終了コードと ERROR の行を確かめ、失敗していれば終了コード1で終わるようにした。`harness/selftest.py` で、PostgreSQL 18 に対する pg_dump が失敗したときに1になることを確かめた |
| M-26 | 直した。`harness/run_single.py` が psql の終了コードを返すようにした。`harness/selftest.py` で、接続できない接続先を指定すると0以外になることを確かめた |
| M-27 | 直した。`harness/run_two.py` の準備の確認で、`ready` の行と `(1 row)` が返ったことを確かめるようにした |
| M-28 | 直した。CA 証明書のパスを環境変数 `PGCOMPAT_CA_BUNDLE` で指定できるようにし、ファイルが無ければ、ファイルが無いことを書いたエラーで止まるようにした |
| M-29 | 第3ラウンドの `java/R3TzJdbc.java` は差を秒で出力し、差が 0 のときだけ「as meant」と書く。第2ラウンドの `TzJdbc.java` とそのログは残した。そのログには保存されたエポック秒も出力されていて、「as meant」の行のエポック秒はどれも期待値の 1796266800 と同じだった |
| M-30 | 入れた。`tools/gen_r2.py` に期待値の確認を足し、No. 2、11、12、シナリオ1・3と第3ラウンドの結果について、SQLSTATE、行、コマンドタグ、最終状態を生成のときに確かめる（ROUND3-RESULTS.md）。期待値をわざと変えた12通りで、生成が止まることを確かめた |

## 第3ラウンド監査への対応

第3ラウンドの成果物への統合監査指摘書（2026-12-04）の F-01〜F-11 について、何をしたかを1行ずつ書いた。指摘は事実を確かめてから取り込んだ。追加の実測は [ROUND4-RESULTS.md](ROUND4-RESULTS.ja.md) にある。

| ID | 対応 |
|---|---|
| F-01 | 追加で実験した。`java/R3TzJdbc.java` が、DEFAULT を `created_at` 列で、`LocalDateTime` を `ldt` 列で試していたことをコードで確かめた。新しい `java/R4TzDefaults.java` で、同じ `created_at` 列に `setObject(LocalDateTime.now())` で入れた行と DEFAULT で入った行を比べた。TiDB では (i)〜(iii) のどれでも DEFAULT の行が約9時間前（分単位に丸めた差が -32400 秒）で、PostgreSQL 17 は差が0だった。No. 45 と報告03 を実測に合わせて書き直した |
| F-02 | 追加で実験した。TiDB では、`DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` は JDBC の3通りと psql の2通りのどれでも東京の時刻で入った。`DEFAULT LOCALTIMESTAMP` は、pgJDBC でそのまま接続すると UTC の時刻で入り、セッションを Asia/Tokyo にしたときだけ東京の時刻で入った。監査の予想と同じ結果だった。PRACTICAL-SCENARIOS.md の追加3の回避策を、正しい時刻で入った書き方とその条件だけに絞った。「セッションの TimeZone を設定しても回避策にならない」という文は、オフセットの無い入力と `DEFAULT CURRENT_TIMESTAMP` についての文だと分かるように書き直した |
| F-03 | 直した。ROUND2-RESULTS.md の 5.6 から「セッションのタイムゾーンの違いだけで起きる」を消し、第3・第4ラウンドへの参照と、末尾の訂正の記録を足した |
| F-04 | 直した。新しいプログラムは、出力に監査の番号を出さないようにした。報告01、03、04 には新しいログ（`r4_tz_jdbc`）の出力を写す |
| F-05 | 2つのページは、PostgreSQL 互換版の `llms.txt`（https://docs.pingcap.com/tidbcloud/starter-postgresql/llms.txt）の一覧から見つけた。https://docs.pingcap.com/tidbcloud/pg-session-parameters/ と https://docs.pingcap.com/tidbcloud/pg-limits-constraints/ 。2026-12-04 18:59 JST に英語版と日本語版を `.md` で取得し、4つとも HTTP 200。写しは監査用の一式の `docs/` に入れた。(a)(b)(c) の3つとも原文にあった。(a) は報告01、02 に「TiDB 自身のドキュメントの説明とも合わない」と書く根拠として足し、報告03 にはこの文が timestamp への変換を挙げていないことを書いた。(b) は No. 30 を「個別記載あり（既定値が実測と違う）」にし、インスタンスごとの設定の可能性を書いた。(c) は報告12 と、この文書の「公式ドキュメントと実測が食い違うもの」に足した。指摘には無かったが、全行と報告の下書き12件をこの2ページと照らし合わせた。その結果、No. 4（比較の順）と No. 29（照合順序）が「個別記載あり」に、No. 7（既定値 UTC）が「一般的な記載のみ」に、No. 2 と 6 が「個別記載あり（実測と食い違う）」に変わった。報告11 は、比較の順が記載されていることを前提に書き直した。照らし合わせの途中で、報告09 の「互換性のページが `DEFERRABLE` に触れるのは外部キーだけ」が不正確だと分かった。同じページの「サポートされない機能」に「`DEFERRABLE` トランザクション」がある。検査を遅らせることを書いているのは外部キーだけ、という書き方に直し、後者はトランザクションの指定についての記載だと書き添えた（No. 17 の分類は変わらない）。FACTCHECK.md の表F にも原文を足した |
| F-06 | 1回実行した。`tidb_version()` は `42883`（関数が無い）になった。報告の下書きの「試していない」を、この結果に置き換えた |
| F-07 | No. 46（C）として別の項目にした。`stringtype=unspecified` では、PostgreSQL は `setString` を受け付けて東京の 12:00 で保存し、TiDB は9時間後の時刻で保存した。報告01 にも足した |
| F-08 | 依頼者の決定を待っている。下書きの書式は変えていない |
| F-09 | 直した。`harness/run_dump.py` が、準備と後片付けの出力の ERROR の行も確かめるようにした。`harness/selftest.py` に、実際の準備の手順に失敗する文を1つ足すと終了コード1になることの確認を足した（2026-12-04 に実行して 0 failed）。`tools/mutate_harness.py` で、この検査を外すと同じ入力で終了コード0になることを確かめた。保存済みのダンプのログ5本には、準備と後片付けの ERROR の行が無い |
| F-10 | 対応していない（任意の指摘）。実際の時刻は実行のたびに変わるので、3回一致の確認と期待値の照合ができない。報告03 は差を「540 分（9時間）」と書き、JDBC の出力の秒の差も写している |
| F-11 | 対応不要（監査の判断どおり） |

このほか、依頼者の決定で git の履歴を書き換えた。第2ラウンドの監査 M-08 でヘッダーを直す前の12本のログは、ヘッダーにホームフォルダのパスが入っていた。そのログを含む過去のコミットでは、ログを、ヘッダーを直したあとの内容に置き換えた。ヘッダーだけを直したコミットは空になったので取り除き、書き換えた時点で44あったコミットが43になった。すべてのコミットのハッシュが変わった。書き換えたあとの最新コミットの中身は書き換える前と同じ。

## 第4ラウンド監査への対応

最終ラウンド指示書（2026-12-04）の G-01〜G-11 について、何をしたかを1行ずつ書いた。外部レビューの指摘（F4-01〜F4-06、F4-08）は、コード、ログ、公式ページの写しで確かめてから取り込んだ。指示書の「やらないこと」にある F4-07（`stringtype=unspecified` と Asia/Tokyo の対照実験）、F-10、G-08 をほかのラウンドに広げること、新しい検証は行っていない。F-08（報告の宛先）は依頼者の決定を待っていて、下書きの書式は変えていない。

| ID | 対応 |
|---|---|
| G-01 | 直した。PRACTICAL-SCENARIOS.md のシナリオ4の本文を、比較と並べ替えがラベルの文字列の順になることは Limits and Constraints のページに書かれていて、最大値・最小値は挙げられていない、という書き方にした |
| G-02 | 直した。RESULTS.md の一覧の ENUM の行を「個別記載あり（比較）。MIN/MAX は挙げていない」にした。ROUND2-RESULTS.md の `r2_probe_tz` に Session Parameters のページの記載（TIMESTAMPTZ の表示と解釈、既定値 `UTC`）を、`r2_p1_session` に2つのページの既定値（`60000ms`、60 秒、600 秒）を足した。どれも各文書の訂正の記録に書いた。No. 2、4、6、7、29、30 を手がかりに全文書をスクリプトで検索すると、指示書の3か所のほかに、RESULTS.md の Case 2 の公式記載と、FACTCHECK.md の表A の ENUM の行と表D の2行目が古いままだった。そのあと2つのページを FINDINGS.md の全行と照らし合わせ直すと、No. 42 の既定値 `UTC` が「記載なし」のままだった。第3ラウンドの監査で「全行を照らし合わせた」と書いたときに見落としていた。どれも直した |
| G-03 | 直した。追加2の回避策から「UNIQUE を外してアプリで確かめる」を除いた。UNIQUE を残したまま、同じトランザクションで衝突しない一時的な値を経由して入れ替える手順、負の数を使うときの CHECK 制約と既存データの確認、並行して操作する処理があるときの直列化を書き、どれも実測していないと書き添えた。UNIQUE を外す方法が回避策にならない理由も書いた。確度は「実測（制約の挙動）。回避策は実測していない」にした |
| G-04 | 直した。「読み方」に、READ COMMITTED では同じスナップショットを読み続ける保証が無くなり、既存のシステムに無条件には当てはめられないことを足した。シナリオ1、3、13、15 の回避策に、READ COMMITTED で足りる場合に限るという条件を書き（シナリオ3と13は、何を確かめるかも書いた）、「読み方」を参照させた。PRACTICAL-SCENARIOS.md で READ COMMITTED を回避策として書いていたのは、この4か所だけだった |
| G-05 | 直した。`java/R4TzDefaults.java` は現在時刻との差を分単位に丸めて出す（`roundedMinute`）。FINDINGS.md の No. 7、No. 45、F-01、PRACTICAL-SCENARIOS.md の追加3、報告03 を「約9時間（分単位に丸めた差が -32400 秒）」にした。指示書には無かったが、報告04、ROUND3-RESULTS.md、ROUND4-RESULTS.md の同じ書き方も直した。固定のエポック秒どうしを比べる No. 2 の「32400 秒」は変えていない |
| G-06 | 入れた。`tools/logcheck.py` が、生成のときに読むテキストのログについて、最後の行が終了コードの行で、その値が期待どおりかを確かめる。期待値は既定で0。わざと失敗させる実験だけを、理由と一緒にログの名前で指定した（`r2_p1_session` は2、`spring_all_2*` は1）。2セッションの実験の JSON は、`status` が `ok` かを確かめ、第1ラウンドのもの（`status` が無い62本）では完了しなかった手順が無いかを確かめる。`results/` のテキストのログ658本のうち、終了コードの行が無い `javap` の出力3本を除く655本と、JSON 415本に同じ検査をかけると、通らないのは途中で接続が切れた `r2_par_stock` の1回目（終了コード1）だけだった。このログは ROUND2-RESULTS.md で中断した回として説明していて、生成の対象から名前で外してある |
| G-07 | 入れた。`same`、`ssame`、`nsame`、`nssame` に回数を書くようにし（`GLOB :: 3`）、ログの本数が違えば生成が止まるようにした。テンプレートの160か所（RESULTS 21、ROUND2 89、ROUND3 8、ROUND4 4、報告38）に3を書き、どれも3本で生成が通った |
| G-08 | 入れた。新しく作った `expectb` が、JDBC のログから接続方式のブロックを1つ切り出し、その中だけで期待値を確かめる。ROUND3-RESULTS.md で6ブロック（TiDB と PostgreSQL 17 の (i)〜(iii)）、ROUND4-RESULTS.md で8ブロック（同じく (i)〜(iv)）に使った。ほかの照合は、指定した行があるか、無いか、何行あるかを見るだけで、どの条件の行かは見ていない。このことを ROUND3-RESULTS.md と ROUND4-RESULTS.md の冒頭、`tools/gen_r2.py` の説明、この文書の M-24 の行に書いた |
| G-09 | 入れた。`tools/selftest_gen.py` が、ROUND4 と ROUND3 の TiDB の JDBC のログ3本の写しを、1本の数字を1つ変える、3本とも終了コードを1にする、1本を消す、(i) と (ii) の結果を入れ替える、の4通りで壊し、どれも狙った検査で生成が止まることを確かめる。2026-12-05 に実行すると、2つのページの4通りずつ、計8通りすべてが狙った検査で止まり、壊す前の写しから作ったページはリポジトリのページとバイト単位で同じだった（0 failed）。比べるために、監査の対象だったコミット「Apply the round 3 audit to FINDINGS and PRACTICAL-SCENARIOS」（2026-12-04。2026-12-05 に履歴を書き換える前の ID は 8b7141e）の生成スクリプトとテンプレートで同じ4通りを試すと、2つのページとも、止まったのは数字を変えたものだけで、残りの3通りは終了コード0で生成が通った（同日）。第1ラウンドの生成スクリプトでも、終了コードを1にする、1本を消す、JSON の手順を未完了にする、の3通りを手で試し、どれも止まった（この3通りは自己テストのファイルには入れていない） |
| G-10 | 公開するのはリポジトリだけにする。監査用の一式の `inputs/`、`private/`、`docs/` は入れない。`.gitignore` に `.env`、`*.env`、`.work/` が入っていることを確かめ、追跡されていなかったエディタの設定（`.vscode/`）を足した。全コミットに出てくるパスを一覧にし、`.env`、`.work/`、`.vscode/`、`inputs/`、`private/`、`docs/`、jar や class のファイルが一度も入っていないことを確かめた。このコミットの前の時点で、追跡しているファイルは1215本 |
| G-11 | 検査した。範囲は、このコミットの前の時点の全履歴（ref は main だけ、コミット54、異なる blob 1343）、コミットのメッセージ、作者とコミッターの名前とメールアドレス、ref の名前。手元の `.env` の値（ホスト、ユーザー、パスワード。ホストとユーザーは、その一部の長い文字列も別に探した）との完全一致は、大文字小文字を区別せずに探して0件。TiDB Cloud と AWS のホスト名は0件。資格情報入りの URL は0件。ローカルのパスと、この PC のユーザー名は0件。GitHub のアカウント名は、FACTCHECK.md の表C（PR と Issue の作者の欄）とコミットの作者名にだけある。本文のメールアドレスは0件で、コミットのメールアドレスはすべて GitHub の noreply のアドレス。秘密鍵とアクセストークンの形は0件。URL のホストは16種類で、公開のサイトとローカルの Docker のコンテナ名だけ。パスワードらしい代入は5種類で、SQL のテスト用の列の値、環境変数の参照、変数名だけ。IPv4 の形をしたものは JDK のバージョン `21.0.13.1` だけ。検査のスクリプト（リポジトリの外）が見落とさないことは、偽の値と `.env` の値をメモリの中でだけ検査の対象に足し、すべての種類で見つかることで確かめた。値はどこにも書き出していない |

### 第4ラウンドの監査の後の指摘（H-01〜H-03）

| ID | 対応 |
|---|---|
| H-01 | 直した。指摘の反例（TiDB の第4ラウンドの JDBC のログ3本で、`DEFAULT LOCALTIMESTAMP` の行だけを (i) と (ii) で入れ替え、`SHOW TimeZone` の行は残す）を手元でも試し、ROUND4-RESULTS.md の生成は止まるが、報告01、03、04 は日本語版と英語版の6本とも通ることを確かめた。`tools/gen_r2.py` に、書き出さずに `expectb` と同じ照合をする `checkb` を足した。報告01、03、04 の第4ラウンドの JDBC のログについての照合7か所（日本語版と英語版で同じ）を、主張ごとに接続方式のブロックを指定する `checkb` 25か所に置き換えた。同じ反例で、報告03 と 04 は止まり、報告01 は通る。報告01 は入れ替えた値について何も書いていないため。生成される報告の中身は変わらない（24本ともバイト単位で同じ） |
| H-02 | 直した。`tools/selftest_gen.py` に、`c_local DEFAULT LOCALTIMESTAMP` の行だけを (i) と (ii) で入れ替える場合（value）を足し、対象に報告01、03、04 の日本語版と英語版を入れた。第4ラウンドのログでは ROUND4-RESULTS.md と報告6本、第3ラウンドのログでは ROUND3-RESULTS.md を見る。第3ラウンドのログは (i) と (ii) の値の行が同じなので、value は試さない。報告01 にも value は試さない（入れ替えた値について主張していない）。2026-12-05 に実行すると、壊す前のページ8本はリポジトリとバイト単位で同じで、壊した37通りはすべて狙った検査で止まった（0 failed）。報告のテンプレートと `gen_r2.py` を H-01 の前に戻した写しで実行すると、12通りが FAIL になった。そのうち10通り（入れ替え6、value 4）は、報告の生成が終了コード0で通った |
| H-03 | 公開するときに依頼者がすること。2026-12-05 の時点で、リポジトリの ref は `refs/heads/main` だけで、タグ、stash、`refs/original/` は無い。push 先（remote）は設定されていない。履歴を書き換える前の控えは、リポジトリの外の git の bundle ファイルで、リポジトリの ref ではない。公開するときは `git push origin main` だけを使い、`--all` と `--mirror` は使わない。書き換える前の履歴をこのリポジトリの外で push したことがあるかは、依頼者が確かめる。G-11 の検査のスクリプトは、監査用の一式に入れた（値は入っていない。動かすには `.env` が要る） |

## 第5ラウンド: Aurora DSQL との比較

No. 11 と No. 12 の手順を Aurora DSQL でも実行し、PostgreSQL 17 と TiDB と並べた結果は [ROUND5-RESULTS.md](ROUND5-RESULTS.ja.md) にある。DSQL の結果は番号付きの発見には加えていない。
