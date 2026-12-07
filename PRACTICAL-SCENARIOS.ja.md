# 実務シナリオ: PostgreSQL と PostgreSQL 互換 TiDB で、アプリから見て何が変わるか

[English](PRACTICAL-SCENARIOS.md) | **日本語**

このページは、「実務だと、例えばこういう時に問題が起きる」を、シナリオごとに測った結果（主に第2ラウンド）。シナリオごとに、表、説明、2セッションのタイムラインを付けた。シナリオ3と追加3の実測の一部は第3ラウンド（[ROUND3-RESULTS.md](ROUND3-RESULTS.ja.md)）、追加3の作成日時の比較と回避策は第4ラウンド（[ROUND4-RESULTS.md](ROUND4-RESULTS.ja.md)）と第6ラウンド（[ROUND6-RESULTS.md](ROUND6-RESULTS.ja.md)）で測った。

## 読み方

- 比べたのは PostgreSQL 17.12、PostgreSQL 18.7（どちらもローカルの Docker）と、TiDB Cloud Starter（PostgreSQL 互換、us-east-1、ビルド `20261201-0dbe462`）。第2ラウンドで実行したシナリオでは、PostgreSQL 17.12 と 18.7 の結果はすべて同じだった。並列実験は結果ごとの回数が毎回変わるが、エラーの出る文と、最終値の検算の結果は同じだった。第3・第4ラウンドの手順（シナリオ3の `r3-queue-batch`、追加3の timestamp の列と JDBC）は、PostgreSQL 17 と TiDB で実行した
- TiDB では各手順を3回実行し、3回とも同じ結果だった。並列実験（8セッション × 100回）では、回数ではなく、エラーの出る文の種類と、最終値が成功件数と合うかを3回とも確かめた。自動コミットで在庫を減らす並列実験の1回目は、途中で TiDB への接続が切れたので（[そのログ](results/tidb/r2_par_stock_20261203-223512.txt)）、もう一度実行した
- 並列実験の回数（シナリオ1、13）は、成功率や衝突率として PostgreSQL と比べる数字ではない。PostgreSQL はローカルの Docker、TiDB は us-east-1 にあり、1文の往復にかかる時間が桁違いなので、同時に重なるトランザクションの数が違う。2セッションの実験のログで、待たずに終わった文について送信から完了までの時間の中央値を見ると、PostgreSQL 17 で 0.003 秒（763文）、TiDB で 0.236 秒（1982文）だった。比べられるのは、どの文でエラーが出るかと、最終値が成功件数と合うかだけ
- アプリの実験は `apps/spring-jpa`（Spring Boot 4.2.0、Hibernate 7.4.15、Flyway 12.11.0、pgJDBC 42.7.15）で行った
- 「PostgreSQL では」「TiDB では」の欄は実測。「業務への影響」は、その実測からアプリの動きを考えたもの
- シナリオの番号は固定で、9〜12 は欠番
- 危険度は [FINDINGS.md](FINDINGS.ja.md) の「読み方」の定義で付けた（S: データが知らないうちにおかしくなる、A: エラーにならずに誤った結果になる、B: エラーは出るが場所や種類が違う、C: 運用やツール、D: 表示）
- 確度の「実測」はデータベースの応答を実測したもの。外部 API の呼び出しなど、データベースの外の動きは実行していない。その部分は表の中で「アプリの動き」と書いた
- 回避策は、実測したと書いたもの以外は実測していない
- 回避策の「READ COMMITTED を使う」は、業務に必要な分離レベルを READ COMMITTED で満たせる場合の選択肢。READ COMMITTED では、トランザクションの中で同じスナップショットを読み続ける保証が無くなる。今回のシナリオで差が消えたことは実測だが、既存のシステムに無条件には当てはめられない

### 用語

| 用語 | 意味 |
|---|---|
| トランザクション | BEGIN から COMMIT までの、まとめて成功させるか、まとめて取り消す一連の処理 |
| 分離レベル | 同時に動くほかのトランザクションの変更が、どこまで見えるかの決まり。PostgreSQL と TiDB の既定はどちらも READ COMMITTED |
| READ COMMITTED（RC） | 文ごとに、その時点でコミット済みのデータを見る |
| REPEATABLE READ（RR） | トランザクションの最初の文の時点のデータ（スナップショット）を最後まで見続ける。JPA の `@Transactional(isolation = REPEATABLE_READ)` や、TiDB で SERIALIZABLE を指定したとき（RR に下げられる）にこの動きになる |
| `40001` | 同時実行の衝突で処理を続けられないときのエラー番号（serialization failure）。アプリはトランザクションを最初からやり直すのが標準的な対応 |
| `FOR UPDATE` | 読んだ行にロックをかけ、ほかのトランザクションが変更できないようにする |
| `SKIP LOCKED` | ロックされている行を待たずに飛ばす。ジョブキューでよく使う |
| `RETURNING` | UPDATE や INSERT で変更したあとの値を、その文の結果として返す |

## 一覧

No. は、シナリオの候補の一覧で付けた番号。「追加」は、その一覧に無かったもの。

| No. | シナリオ | PostgreSQL との差分 | 危険度 | 確度 |
|---|---|---|---|---|
| 追加3 | 日本時間の日時を保存する | あり（オフセットの無い日時と、timestamp の列の `DEFAULT CURRENT_TIMESTAMP` が9時間ずれる） | S | 実測 |
| 4 | 優先度「中以上」のタスクを抽出する | あり（エラーなしで high が漏れる） | A | 実測 |
| 1 | 在庫を確保してから決済 API を呼ぶ | RR ではあり（失敗が COMMIT まで遅れる）。RC ではなし | B | 実測（決済は呼んでいない） |
| 3 | ジョブキューから1件ずつ取り、続けて処理する | RR ではあり（ほかのワーカーが終えたジョブを取る）。RC ではなし | B | 実測（ジョブの処理は実行していない） |
| 13 | 閲覧数などのカウンタを UPDATE で増やす | RR ではあり（失敗が COMMIT まで遅れる）。自動コミットと RC ではなし | B | 実測 |
| 追加1 | COMMIT のときの `40001` を Spring の再試行で処理する | あり（DataSourceTransactionManager では再試行されない） | B | 実測 |
| 5 | 会員登録で「このメールアドレスは登録済みです」と返す | あり（サーバーが返すエラーの、制約名の欄が空） | B | 実測 |
| 追加2 | 表示順を UNIQUE 制約のまま入れ替える | あり（DEFERRABLE でも、文の終わりや COMMIT まで検査を遅らせない） | B | 実測 |
| 6 | アプリの起動時にマイグレーションツールを実行する | あり（設定を足さないと Flyway が起動しない） | C | 実測 |
| 15 | 会議室予約の重複防止（EXCLUDE 制約） | あり（CREATE TABLE が構文エラー） | C | 実測 |
| 2、7、8、14 | @Version、論理削除と部分 UNIQUE、例外の握りつぶし、行レベルセキュリティ | なし | なし | 実測 |

---

## 追加3: 日本時間の日時を保存する

| 項目 | 内容 |
|---|---|
| シナリオ名 | 日本時間の日時をオフセットを付けずに保存し、作成日時を DEFAULT で付ける |
| どんなシステムで、何をしたいとき | 予約や締め切りの日時を、画面で入力された日本時間のまま（`2026-12-03 12:00`）保存する。作成日時はデータベースの DEFAULT で付ける |
| よくあるコード | psql や SQL で `SET TIME ZONE 'Asia/Tokyo';` → `INSERT INTO events (t) VALUES ('2026-12-03 12:00:00');`（`t` は timestamptz）。Java では `ps.setObject(1, LocalDateTime.of(2026, 12, 3, 12, 0))`。作成日時は `created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP` |
| PostgreSQL では | オフセットの無い `'2026-12-03 12:00:00'` を、セッションのタイムゾーンの東京の 12:00（エポック秒 1796266800）として保存する。timestamp の列の `DEFAULT CURRENT_TIMESTAMP` は東京の時刻になる。pgJDBC は JVM のタイムゾーン（Asia/Tokyo）をセッションに渡し、`LocalDateTime` も東京の 12:00 になる。`setString` は `42804` で拒否する（URL に `stringtype=unspecified` を付けると受け付け、東京の 12:00 で保存する） |
| TiDB では | オフセットの無い入力を、セッションが Asia/Tokyo でも UTC の 12:00（東京の 21:00、1796299200）として保存する。エラーは出ない。timestamp の列の `DEFAULT CURRENT_TIMESTAMP` は、東京の時刻より 540 分前（UTC の時刻）になる。同じ `created_at` 列にアプリが `setObject(LocalDateTime.now())` で入れた行より、約9時間前の値で入る（分単位に丸めた差が -32400 秒）。pgJDBC の `setObject(LocalDateTime)`、`setString`、SQL 文中のリテラルも9時間ずれ、URL の `options` や `SET TIME ZONE` でセッションを Asia/Tokyo にしても変わらない。URL に `stringtype=unspecified` を付けた接続（セッションは UTC）でも、`setString` は9時間ずれた。`'2026-12-03 12:00:00+09'` のようなオフセット付きの入力、`setTimestamp`、`setObject(OffsetDateTime)` はずれない。`LocalDateTime` を timestamp の列に入れて読み戻した値もずれない |
| 業務への影響 | 予約や締め切りの時刻が9時間後にずれて保存され、エラーでは気づけない。作成日時は9時間前の値で入る。同じ `created_at` 列に、アプリが `LocalDateTime` で入れた行と DEFAULT で入った行が混ざると、基準の違う時刻が同じ列に並ぶ（実測。DEFAULT の行が約9時間前。分単位に丸めた差が -32400 秒）。同じセッションで `WHERE t = '2026-12-03 12:00:00'` と検索すると、ずれて入った行が見つかり、オフセット付きで正しく入れた行は見つからない（実測） |
| 危険度 | S（エラーが出ないまま、保存される時刻が9時間ずれる） |
| 回避策 | 日時はオフセット付きで渡す（`'2026-12-03 12:00:00+09'`、`setObject(OffsetDateTime)`、`setTimestamp`。どれも TiDB で正しく入った。実測）。作成日時の DEFAULT は `DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` にする。pgJDBC の3通りの接続（そのまま、URL の `options`、接続後の `SET TIME ZONE`）のどれでも、JVM が Asia/Tokyo でも UTC でも、psql の UTC と Asia/Tokyo のセッションでも、TiDB と PostgreSQL 17 の両方で東京の時刻で入った（実測）。セッションのタイムゾーンを使う処理（`DEFAULT LOCALTIMESTAMP` など）があるなら、接続のあとに `SET TIME ZONE 'Asia/Tokyo'` を送る。JVM が Asia/Tokyo でも UTC でも、2つのデータベースで TimeZone がそろった接続はこれだけで、`DEFAULT LOCALTIMESTAMP` も両方で東京の時刻で入った（実測）。URL の `options` では、JVM が UTC のとき、PostgreSQL のセッションは UTC、TiDB のセッションは Asia/Tokyo になり、2つのデータベースでそろわなかった（No. 7）。アプリが `setObject(LocalDateTime.now())` で入れる形も、timestamp の列では東京の時刻のまま入った（実測）。セッションの TimeZone を Asia/Tokyo にしても、オフセットの無い入力と `DEFAULT CURRENT_TIMESTAMP` のずれは直らない（実測） |
| 確度 | 実測（psql と pgJDBC）。業務への影響のうち、画面やほかのシステムでの見え方は、アプリの動きから判断したもの |
| 根拠 | psql: `r2_probe_tz`（[PostgreSQL 17](results/pg17/r2_probe_tz_20261204-054605.txt)、[TiDB](results/tidb/r2_probe_tz_20261204-054619.txt)）、`r3_ts_psql`（[PostgreSQL 17](results/pg17/r3_ts_psql_20261204-104527.txt)、[TiDB](results/tidb/r3_ts_psql_20261204-104722.txt)）。`r4_ts_psql`（[PostgreSQL 17](results/pg17/r4_ts_psql_20261204-190245.txt)、[TiDB](results/tidb/r4_ts_psql_20261204-190459.txt)）。pgJDBC: `R3TzJdbc`（[PostgreSQL 17](results/pg17/r3_tz_jdbc_20261204-104510.txt)、[TiDB](results/tidb/r3_tz_jdbc_20261204-104618.txt)）、`R4TzDefaults`（[PostgreSQL 17](results/pg17/r4_tz_jdbc_20261204-190231.txt)、[TiDB](results/tidb/r4_tz_jdbc_20261204-190354.txt)）、JVM を UTC にした `R4TzDefaults`（[PostgreSQL 17](results/pg17/r6_r4_tz_jdbc_utc_20261207-125432.txt)、[TiDB](results/tidb/r6_r4_tz_jdbc_utc_20261207-125753.txt)、[ROUND6-RESULTS.md](ROUND6-RESULTS.ja.md)）。FINDINGS.md の No. 2、7、45、46 |

日本時間で動く業務アプリが、予約の日時を `'2026-12-03 12:00:00'` のようにオフセットを付けずに保存する場面です。主な証拠は psql だけで実行した結果です。`SET TIME ZONE 'Asia/Tokyo'` でセッションを東京の時間帯にしてから timestamptz の列に入れると、PostgreSQL は東京の 12:00 として保存し、TiDB は UTC の 12:00、つまり東京の 21:00 として保存しました。エラーは出ません。同じ表の timestamp の列に `DEFAULT CURRENT_TIMESTAMP` で作成日時を入れると、PostgreSQL では東京の時刻になり、TiDB では9時間前の UTC の時刻になりました。

移行した Java のアプリでも、同じようにずれます。pgJDBC で `LocalDateTime` を timestamptz の列に渡すと9時間ずれ、URL の `options` や `SET TIME ZONE` でセッションを東京の時間帯にしても直りませんでした。`LocalDateTime` を timestamptz の列に渡すのは、型の選び方としてはアプリ側にも問題がありえます。それでも PostgreSQL では東京の時刻として入っていたので、移行したとたんにずれます。timestamp の列に `LocalDateTime` で書き込んで読み戻した値は、ずれませんでした。同じ `created_at` 列に、アプリが `LocalDateTime` で入れた行と DEFAULT で入った行を並べると、DEFAULT の行だけが9時間前になります。作成日時の DEFAULT を `now() AT TIME ZONE 'Asia/Tokyo'` にすると、TiDB でも東京の時刻で入りました。

タイムライン（psql、1セッションで起きる）:

| 順 | 文 | PostgreSQL | TiDB |
|---|---|---|---|
| 1 | `SET TIME ZONE 'Asia/Tokyo';` | `SET` | `SET` |
| 2 | timestamptz の列に `'2026-12-03 12:00:00'` を入れる | 東京の 12:00（1796266800） | 東京の 21:00（1796299200） |
| 3 | 同じ列に `'2026-12-03 12:00:00+09'` を入れる | 東京の 12:00 | 東京の 12:00 |
| 4 | `WHERE t = '2026-12-03 12:00:00'` で検索する | 2 と 3 の行 | 2 の行だけ |
| 5 | timestamp の列に `DEFAULT CURRENT_TIMESTAMP` で1行入れ、東京の現在時刻と比べる | 差0分 | 540 分前 |
| 6 | 同じ行の `DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` の列を、東京の現在時刻と比べる | 差0分 | 差0分 |

1〜4 は `r2_probe_tz`、5 は `r3_ts_psql` と `r4_ts_psql`、6 は `r4_ts_psql` の結果。

---

## シナリオ4: 優先度「中以上」のタスクを抽出する

| 項目 | 内容 |
|---|---|
| シナリオ名 | 優先度が「中」以上のタスクを一覧や通知の対象にする |
| どんなシステムで、何をしたいとき | タスク管理で、優先度を ENUM 型（`low`、`medium`、`high` の順に宣言）で持つ。「中以上」を抜き出して通知したい |
| よくあるコード | `CREATE TYPE priority AS ENUM ('low', 'medium', 'high');` → `SELECT ... FROM tasks WHERE priority >= 'medium';`、`ORDER BY priority DESC`、`max(priority)` |
| PostgreSQL では | 宣言した順で比べる。`>= 'medium'` は high と medium を返す。降順は high、medium、low。最大値は high |
| TiDB では | ラベルの文字列の順（high < low < medium）で比べる。`>= 'medium'` は medium だけを返す。降順は medium、low、high。最大値は medium。どれもエラーにならない |
| 業務への影響 | いちばん優先度の高いタスクが、エラーも出ないまま通知や一覧から抜ける。「優先度の高い順」の画面では、high が最後に並ぶ |
| 危険度 | A（エラーにならず、アプリが誤った結果で動く） |
| 回避策 | ENUM どうしの比較や並べ替えに頼らない。並び順用の整数の列を持つか、`WHERE priority IN ('medium', 'high')` のように値を列挙する |
| 確度 | 実測 |
| 根拠 | Spring アプリの `enum` シナリオ（[PostgreSQL 17](results/pg17/spring_all_20261203-222702.txt)、[TiDB](results/tidb/spring_all_defaultschema_20261203-222146.txt)）、第1ラウンドの Case 2（[TiDB](results/tidb/case2_enum_20261203-171601.txt)） |

タスクの優先度を ENUM 型で持ち、low、medium、high の順に宣言して、「中以上」を `WHERE priority >= 'medium'` で抜き出す場面です。PostgreSQL は ENUM を宣言した順で比べるので、medium と high が返ります。TiDB はラベルの文字列の順（high < low < medium）で比べるので、medium だけが返り、high が漏れます。エラーは出ません。並べ替えと最大値も文字列の順になり、優先度の降順は medium、low、high、最大値は medium でした。通知の対象や一覧画面から、いちばん優先度の高いタスクがエラーも出ないまま抜けます。比較と並べ替えがラベルの文字列の順になることは、公式の Limits and Constraints のページに書かれています（互換性のページにあるのは並び順についての1文だけです）。最大値・最小値（`max`、`min`）は挙げられていません。

タイムライン（1セッションで起きる。タスクは high、low、medium が1件ずつ）:

| 順 | アプリ | PostgreSQL | TiDB |
|---|---|---|---|
| 1 | Flyway で `CREATE TYPE r2app_priority AS ENUM ('low', 'medium', 'high')` とタスク3件を入れる | 成功 | 成功（下のシナリオ6の設定が要る） |
| 2 | `WHERE priority >= 'medium'` | t1 high、t3 medium | t3 medium |
| 3 | `ORDER BY priority DESC` | high、medium、low | medium、low、high |
| 4 | `max(priority)` | high | medium |

---

## シナリオ1: 在庫を確保してから決済 API を呼ぶ

| 項目 | 内容 |
|---|---|
| シナリオ名 | 在庫を確保してから決済する |
| どんなシステムで、何をしたいとき | EC サイトで、最後の1個を2人が同時に買う。在庫を減らせた人だけ決済に進ませたい |
| よくあるコード | `BEGIN ISOLATION LEVEL REPEATABLE READ;` → `UPDATE items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;` → 更新した行数が1なら決済 API を呼ぶ → `COMMIT;` |
| PostgreSQL では | B の UPDATE は A の COMMIT を待ち、その後 `40001` で失敗する。B は決済に進まない |
| TiDB では | B の UPDATE は A の COMMIT を待ったあと、`UPDATE 1` と在庫 `0` を返す。そのあとの B の SELECT も在庫 0 を返す。B の COMMIT で初めて `40001` になる。最終的な在庫は 0 で、マイナスにはならない。先に `SELECT ... FOR UPDATE` で在庫を読む書き方でも、B の FOR UPDATE は A の COMMIT を待ったあと、A が変更する前の値を返す（`r2-mr-returning`） |
| 業務への影響 | B のアプリは確保できたと判断して決済 API を呼ぶ。COMMIT が失敗しても決済は取り消されないので、商品の無い注文に課金が残る。返金や取り消しの処理が要る。ただし、COMMIT の前に外部 API を呼ぶ設計は PostgreSQL でも安全ではない。遅延制約、SERIALIZABLE の衝突、通信障害などで COMMIT は失敗することがある。この手順では PostgreSQL が UPDATE の時点で止めたにすぎず、TiDB への移行で、既存の設計上の問題が表に出やすくなる、という位置づけ |
| 危険度 | B（データベースのデータは不整合にならない。`40001` の出る場所が UPDATE ではなく COMMIT）。古い値を読んでから COMMIT で失敗するまでの間に外部への副作用がある処理では、A 相当として扱う。PostgreSQL の REPEATABLE READ では、在庫を減らす UPDATE の時点で `40001` になるので、決済 API の呼び出しがその文より後にあれば、実行される前に止まる |
| 回避策 | 業務に必要な分離レベルを READ COMMITTED で満たせるなら、READ COMMITTED を使う（下の RC の結果を参照。このシナリオで差が消えたことは実測）。トランザクションの中で同じスナップショットを読み続ける保証は無くなるので、既存のシステムに無条件には当てはめられない（「読み方」を参照）。COMMIT の `40001` も再試行の対象にする。決済を COMMIT のあとに回すだけでは足りない。その場合は、決済に失敗すると「在庫を確保したのに決済されていない」状態が残る。一般的な設計としては、Transactional Outbox（外部への依頼を同じトランザクションで表に書き、COMMIT のあとに別の処理が送る）、冪等性キー（同じ注文の決済を二度送っても一度しか課金されない）、補償トランザクション（決済に失敗したら在庫を戻す）を組み合わせる。この3つは実測していない一般的な推奨 |
| 確度 | 実測（データベースの応答）。決済 API は呼んでいない |
| 根拠 | `r2-stock`（同時に UPDATE）、`r2-stock-read`（A の COMMIT の後に B が UPDATE）。ログは [PostgreSQL 17](results/pg17/r2-stock_RR_run1_20261203-182701.txt)、[TiDB](results/tidb/r2-stock_RR_run1_20261203-185710.txt)、[TiDB・A の COMMIT 後](results/tidb/r2-stock-read_RR_run1_20261203-185843.txt)、[RC の TiDB](results/tidb/r2-stock_RC_run1_20261203-185758.txt)、[FOR UPDATE の TiDB](results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt) |

最後の1個を2人が同時に買う場面です。`qty > 0` の条件付き UPDATE で在庫を減らし、更新できた行数が1なら決済に進む、よくある書き方です。REPEATABLE READ では、PostgreSQL はあとから来た B の UPDATE を、その場で `40001` のエラーにします。B は決済に進みません。TiDB では B の UPDATE が「1行更新した」と返り、RETURNING で返る在庫も 0 です。B のアプリは確保できたと判断して決済 API を呼び、そのあとの COMMIT で初めて `40001` が返ります。データベースの在庫は 0 のままで、マイナスにはなりません。問題になるのは、データベースの外で行った決済が取り消されないことです。READ COMMITTED（両方の既定）では、B は A の COMMIT を待ったあとに「0行更新」を受け取り、PostgreSQL と同じでした。

COMMIT の前に外部 API を呼ぶ設計は、PostgreSQL でも COMMIT が失敗することがあるので、もともと安全ではありません。この手順では PostgreSQL が UPDATE の時点で止めてくれただけです。TiDB に移すと、REPEATABLE READ のよくある手順でその問題が表に出やすくなります。

タイムライン（REPEATABLE READ、在庫は1から始める）:

| 順 | セッション A | セッション B | PostgreSQL | TiDB |
|---|---|---|---|---|
| 1 | `BEGIN ISOLATION LEVEL REPEATABLE READ;` | | | |
| 2 | | `BEGIN ISOLATION LEVEL REPEATABLE READ;` | | |
| 3 | `UPDATE ... WHERE id = 1 AND qty > 0 RETURNING qty;` | | `0`、`UPDATE 1` | 同じ |
| 4 | | 同じ UPDATE | A を待つ | A を待つ |
| 5 | `COMMIT;` | | `COMMIT` | `COMMIT` |
| 6 | | （待ちが解ける） | `ERROR: 40001` | `0`、`UPDATE 1` |
| 7 | | 決済 API を呼ぶ（アプリの動き） | 呼ばない | 呼ぶ |
| 8 | | `SELECT qty ...` | `25P02`（トランザクションは失敗済み） | `0` |
| 9 | | `COMMIT;` | （ROLLBACK を送る） | `ERROR: 40001` |
| 10 | 在庫を確かめる | | `0` | `0` |

並列で実行した場合（8セッションがそれぞれ100回、在庫400個を取り合う。REPEATABLE READ）:

| | PostgreSQL 17 | PostgreSQL 18 | TiDB 1回目 | TiDB 2回目 | TiDB 3回目 |
|---|---|---|---|---|---|
| UPDATE で `40001` | 685 | 671 | 0 | 0 | 0 |
| UPDATE が `UPDATE 1` を返したあと、COMMIT で `40001` | 0 | 0 | 623 | 600 | 648 |
| 確保できた（UPDATE 1 と COMMIT がどちらも成功） | 115 | 129 | 177 | 200 | 152 |
| 最終的な在庫（400 − 確保できた数と一致するか） | 285（一致） | 271（一致） | 223（一致） | 200（一致） | 248（一致） |

この表の回数は、成功率や衝突率として PostgreSQL と比べる数字ではない（1文の往復にかかる時間が桁違いなので、同時に重なるトランザクションの数が違う。「読み方」を参照）。比べられるのは、`40001` が UPDATE と COMMIT のどちらで出るかと、最終的な在庫が確保できた数と合うかだけ。

TiDB の 600〜648 回は、UPDATE のあとに決済 API を呼ぶ書き方なら、在庫を確保できていないのに決済に進む回数に当たる（アプリの動き。決済は呼んでいない）。PostgreSQL では、確保できなかった試行はすべて UPDATE の時点で止まった。READ COMMITTED では、PostgreSQL 17、18、TiDB の3回のどれも、400回が確保でき、400回が在庫切れ（`UPDATE 0`）で、エラーは無かった。ログは [PostgreSQL 17](results/pg17/r2_par_stock-rr_20261203-215850.txt)、[PostgreSQL 18](results/pg18/r2_par_stock-rr_20261203-215933.txt)、TiDB の [1回目](results/tidb/r2_par_stock-rr_20261203-224016.txt)・[2回目](results/tidb/r2_par_stock-rr_20261203-230404.txt)・[3回目](results/tidb/r2_par_stock-rr_20261203-231937.txt)、TiDB・RC の [1回目](results/tidb/r2_par_stock-rc_20261203-223722.txt)・[2回目](results/tidb/r2_par_stock-rc_20261203-230108.txt)・[3回目](results/tidb/r2_par_stock-rc_20261203-231642.txt)。

---

## シナリオ3: ジョブキューから1件ずつ取り、続けて処理する

| 項目 | 内容 |
|---|---|
| シナリオ名 | ジョブキューから1件ずつ取り、1つのトランザクションで続けて処理する |
| どんなシステムで、何をしたいとき | メール送信や画像変換のジョブを表に積み、複数のワーカーが1件ずつ取って処理する。往復を減らすため、ワーカーは1つのトランザクションの中で、1件終えたら次の1件を取る。同じジョブを2回処理したくない |
| よくあるコード | `BEGIN ISOLATION LEVEL REPEATABLE READ;` → `SELECT id FROM jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;` → ジョブを処理 → `UPDATE jobs SET status = 'done' WHERE id = ...;` → 同じ SELECT で次の1件を取る → … → `COMMIT;` |
| PostgreSQL では | REPEATABLE READ で、ワーカー B がジョブ1を処理している間に、ワーカー A がジョブ2を取って終え、コミットする。その後 B が2件目を取りにいくと、その文が `40001` になる |
| TiDB では | 同じ手順で、B の2件目の取り出しが、A が終えたジョブ2を返す。B の COMMIT で `40001` になる。READ COMMITTED では、どちらも B の2件目はジョブ3で、COMMIT も通る |
| 業務への影響 | B がジョブ2を処理する作りなら、メール送信のようにデータベースの外に残る処理は A と B で2回実行される（アプリの動き。ジョブの処理は実行していない）。B の COMMIT が失敗してジョブ1の `done` が取り消されるのは、PostgreSQL でも同じ |
| 危険度 | B（REPEATABLE READ のワーカーだけ。データベースのジョブの状態は不整合にならない。`40001` の出る場所が COMMIT）。古い値を読んでから COMMIT で失敗するまでの間に外部への副作用がある処理では、A 相当として扱う。PostgreSQL の REPEATABLE READ では、2件目を取る文の時点で `40001` になるので、副作用がその文より後にあれば、実行される前に止まる |
| 回避策 | ワーカーの処理が READ COMMITTED で足りるなら、READ COMMITTED で動かす（RC では違いが無かった。実測）。トランザクションの中で同じスナップショットを読み続ける保証は無くなるので、2件目以降の処理が1件目と同じ時点のデータを前提にしていないかを確かめる（「読み方」を参照）。1件ごとに短いトランザクションにする。外部への処理は二重に実行しても困らない作りにする。TiDB の RR では、`UPDATE ... WHERE status = 'new'` の更新行数で確かめる方法も、COMMIT までは当てにならない。条件付き UPDATE が、ほかのトランザクションがコミットした変更より前の値で条件を判定し、`UPDATE 1` を返すため（[`r2-version` の TiDB](results/tidb/r2-version_RR_run1_20261203-185954.txt)） |
| 確度 | 実測（データベースの応答）。ジョブの処理は実行していない |
| 根拠 | `r3-queue-batch`（第3ラウンド。[PostgreSQL 17・RR](results/pg17/r3-queue-batch_RR_run1_20261204-104534.txt)、[TiDB・RR](results/tidb/r3-queue-batch_RR_run1_20261204-104755.txt)、[PostgreSQL 17・RC](results/pg17/r3-queue-batch_RC_run1_20261204-104543.txt)、[TiDB・RC](results/tidb/r3-queue-batch_RC_run1_20261204-104825.txt)）。第2ラウンドの `r2-queue-stale`（B がジョブを取る前に残りの件数を読む形。[PostgreSQL 17・RR](results/pg17/r2-queue-stale_RR_run1_20261203-182803.txt)、[TiDB・RR](results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt)、[TiDB・RC](results/tidb/r2-queue-stale_RC_run1_20261203-190603.txt)）と `r2-queue`（同時に取る。[TiDB・RR](results/tidb/r2-queue_RR_run1_20261203-190415.txt)） |

ジョブキューでは、`FOR UPDATE SKIP LOCKED` を使って、ほかのワーカーが取っていないジョブを1件ずつ取る書き方がよく使われます。ここでの違いは、ワーカーが REPEATABLE READ で動くときに限った話です。READ COMMITTED（両方の既定）では PostgreSQL と同じでした。

REPEATABLE READ のワーカー B が、1つのトランザクションでジョブを続けて処理するとします。B がジョブ1を処理している間に、ワーカー A がジョブ2を取って終え、コミットします。B がジョブ1を終えて次を取りにいくと、PostgreSQL はその文で `40001` を返します。TiDB は、B のトランザクションが始まった時点のデータではジョブ2が `new` なので、ジョブ2を B に返します。B がそれを処理すれば、メール送信のようにデータベースの外に残る処理は2回実行されます。そのあとの B の COMMIT は `40001` になります。

2つのワーカーが同時に1件ずつ取る場面は、どちらの分離レベルでも PostgreSQL と同じでした。B がジョブを取る前に残りの件数を読む手順（`r2-queue-stale`）でも、同じ違いが出ました。

タイムライン（REPEATABLE READ、ジョブ1〜3が `new`）:

| 順 | ワーカー A | ワーカー B | PostgreSQL | TiDB |
|---|---|---|---|---|
| 1 | | `BEGIN ISOLATION LEVEL REPEATABLE READ;` | | |
| 2 | | `SELECT id ... FOR UPDATE SKIP LOCKED;` | `1` | `1` |
| 3 | `BEGIN ISOLATION LEVEL REPEATABLE READ;` | | | |
| 4 | `SELECT id ... FOR UPDATE SKIP LOCKED;` | | `2` | `2` |
| 5 | `UPDATE r2_jobs SET status = 'done' WHERE id = 2;` | | `UPDATE 1` | `UPDATE 1` |
| 6 | `COMMIT;` | | `COMMIT` | `COMMIT` |
| 7 | | `UPDATE r2_jobs SET status = 'done' WHERE id = 1;` | `UPDATE 1` | `UPDATE 1` |
| 8 | | `SELECT id ... FOR UPDATE SKIP LOCKED;`（2件目） | `ERROR: 40001` | `2`（A が終えたジョブ） |
| 9 | | `COMMIT;` | （ROLLBACK を送る） | `ERROR: 40001` |
| 10 | 状態を確かめる | | 1 `new`、2 `done`、3 `new` | 同じ |

READ COMMITTED では、手順8でどちらもジョブ3を返し、COMMIT が通った。

---

## シナリオ13: 閲覧数などのカウンタを UPDATE で増やす

| 項目 | 内容 |
|---|---|
| シナリオ名 | 同じ行のカウンタを、多数の利用者が同時に1ずつ増やす |
| どんなシステムで、何をしたいとき | ページの閲覧数、いいねの数、ポイントの付与回数など。取りこぼしなく数えたい |
| よくあるコード | `UPDATE counters SET n = n + 1 WHERE id = 1;` を自動コミットで送る。または `@Transactional` の中で、現在の値を読んでから同じ UPDATE を送る |
| PostgreSQL では | 8セッション × 100回で、自動コミットと READ COMMITTED は 800 回すべて成功し、最終値は 800。REPEATABLE READ（BEGIN、SELECT、UPDATE、COMMIT）は、PostgreSQL 17 で 690 回、18 で 692 回が UPDATE で `40001` になった。最終値は成功した回数（110、108）と一致 |
| TiDB では | 自動コミットと READ COMMITTED は3回とも 800 回成功し、最終値は 800。REPEATABLE READ は、3回でそれぞれ 548 回、684 回、678 回が、UPDATE で `UPDATE 1` を受け取ったあと、COMMIT で `40001` になった。最終値は成功した回数（252、116、122）と一致 |
| 業務への影響 | 自動コミットや READ COMMITTED で書いたカウンタは、そのまま動く。REPEATABLE READ では両方とも衝突した回が失敗し、やり直しが要る。TiDB では UPDATE が成功を返すので、UPDATE のあとに書いた処理（ログ、通知など）は、失敗する回の分も実行される（アプリの動き）。COMMIT の失敗が再試行の対象になるかは、追加1のとおりトランザクションマネージャによって変わる |
| 危険度 | B（REPEATABLE READ のみ。`40001` の出る場所が COMMIT） |
| 回避策 | カウンタは自動コミットか READ COMMITTED で、`n = n + 1` の1文で更新する（この2つは TiDB でも 800 回すべて成功した。実測）。同じトランザクションのほかの処理が REPEATABLE READ のスナップショットを前提にしているなら、READ COMMITTED に変えるとその保証は無くなる。その場合は、カウンタの更新だけを別の短いトランザクションか自動コミットに分けられるかを確かめる（「読み方」を参照。分ける形は実測していない） |
| 確度 | 実測 |
| 根拠 | 並列実験。自動コミット（[PostgreSQL 17](results/pg17/r2_par_counter_20261203-215819.txt)、TiDB の [1回目](results/tidb/r2_par_counter_20261203-220037.txt)・[2回目](results/tidb/r2_par_counter_20261203-224933.txt)・[3回目](results/tidb/r2_par_counter_20261203-230510.txt)）、READ COMMITTED（[PostgreSQL 17](results/pg17/r2_par_counter-rc_20261203-215824.txt)、TiDB の [1回目](results/tidb/r2_par_counter-rc_20261203-220528.txt)・[2回目](results/tidb/r2_par_counter-rc_20261203-225231.txt)・[3回目](results/tidb/r2_par_counter-rc_20261203-230807.txt)）、REPEATABLE READ（[PostgreSQL 17](results/pg17/r2_par_counter-rr_20261203-215829.txt)、[PostgreSQL 18](results/pg18/r2_par_counter-rr_20261203-215912.txt)、TiDB の [1回目](results/tidb/r2_par_counter-rr_20261203-221008.txt)・[2回目](results/tidb/r2_par_counter-rr_20261203-225526.txt)・[3回目](results/tidb/r2_par_counter-rr_20261203-231102.txt)）、読んだ値で書き戻す形（[PostgreSQL 17](results/pg17/r2_par_lost-update_20261203-215835.txt)、TiDB の [1回目](results/tidb/r2_par_lost-update_20261203-223429.txt)・[2回目](results/tidb/r2_par_lost-update_20261203-225828.txt)・[3回目](results/tidb/r2_par_lost-update_20261203-231403.txt)） |

閲覧数のカウンタを、8つのセッションが100回ずつ同時に `n = n + 1` で増やしました。自動コミットと READ COMMITTED では、両方とも 800 回すべて成功し、最終値は 800 でした。REPEATABLE READ では、両方とも衝突した回が `40001` で失敗し、最終値は成功した回数と一致しました。違うのは失敗する場所で、PostgreSQL は UPDATE、TiDB は `UPDATE 1` を返したあとの COMMIT です。UPDATE のあとに書いた処理は、TiDB では失敗する回の分も実行されます。読んだ値に1を足して書き戻す形は、READ COMMITTED で両方とも更新が失われました（PostgreSQL 17 で 700 回、TiDB の3回で 680、686、685 回）。PostgreSQL でも起きることで、差分ではありません。回数は成功率や衝突率として PostgreSQL と比べる数字ではありません（「読み方」を参照）。比べられるのは、`40001` の出る文と、最終値が成功した回数と合うかだけです。

タイムライン（REPEATABLE READ。カウンタは 0 から始める）:

| 順 | セッション A | セッション B | PostgreSQL | TiDB |
|---|---|---|---|---|
| 1 | `BEGIN ISOLATION LEVEL REPEATABLE READ;`、`SELECT n ...` | `BEGIN ISOLATION LEVEL REPEATABLE READ;`、`SELECT n ...` | | |
| 2 | `UPDATE counters SET n = n + 1 WHERE id = 1;` | | `UPDATE 1` | `UPDATE 1` |
| 3 | | 同じ UPDATE | A を待つ | A を待つ |
| 4 | `COMMIT;` | | `COMMIT` | `COMMIT` |
| 5 | | （待ちが解ける） | `ERROR: 40001` | `UPDATE 1` |
| 6 | | `COMMIT;` | （ROLLBACK を送る） | `ERROR: 40001` |
| 7 | カウンタを確かめる | | `1` | `1` |

並列実験のログは、結果の種類ごとの回数だけを記録している。この表は、ログにある種類（PostgreSQL の「UPDATE で `40001`」、TiDB の「`UPDATE 1` の後、COMMIT で `40001`」）を1回の衝突として並べたもの。B が A を待ち、待ちが解けたあとに PostgreSQL は `40001`、TiDB は `UPDATE 1` を返す順番は、2セッションの実験のシナリオ1（`r2-stock`。最初の SELECT は無く、UPDATE に条件 `qty > 0` が付く）で確かめた。カウンタの形そのものは、2セッションの実験では実行していない。

---

## 追加1: COMMIT のときの `40001` を Spring の再試行で処理する

| 項目 | 内容 |
|---|---|
| シナリオ名 | 同時更新で衝突したら、Spring の `@Retryable` でやり直す |
| どんなシステムで、何をしたいとき | 口座やポイントの残高を REPEATABLE READ で引き落とす。ほかの更新と衝突すると `40001` が返るので、メソッドごと自動でやり直したい |
| よくあるコード | `@Transactional(isolation = REPEATABLE_READ)` のメソッドで残高を読み、`UPDATE ... SET balance = balance - 10`。その外側に `@Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)`。Spring の `ConcurrencyFailureException` は、同時実行の衝突を表す例外の親クラス。`@Retryable` は Spring Framework 7.1.0 の `org.springframework.resilience.annotation.Retryable`（Spring Boot 4.2.0 に含まれるバージョン）で、従来の Spring Retry ライブラリ（`org.springframework.retry`）の同名のアノテーションとは別のもの。Spring Retry は試していない |
| PostgreSQL では | 別の接続が同じ行を変更してコミットしたあとの UPDATE で `40001` になる。JPA、JdbcTransactionManager、DataSourceTransactionManager のどれでも `CannotAcquireLockException`（`ConcurrencyFailureException` の一種）が届き、2回目で成功した |
| TiDB では | UPDATE は `UPDATE 1` を返し、`40001` は COMMIT で出る。JPA（`Hibernate transaction: Unable to commit against JDBC Connection`）と JdbcTransactionManager（`JDBC commit`）では `CannotAcquireLockException` に変換され、2回目で成功した。DataSourceTransactionManager では `TransactionSystemException: JDBC commit failed` になり、`ConcurrencyFailureException` ではないので再試行されず、呼び出しが失敗した |
| 業務への影響 | PostgreSQL では自動でやり直されていた引き落としが、TiDB ではエラー画面になる。該当するのは、DataSourceTransactionManager を手で登録している既存のアプリ。JdbcTemplate で書いた場合、UPDATE のあとに書いた処理は、TiDB では COMMIT の失敗より前に実行される（PostgreSQL では UPDATE で止まる）。JPA は COMMIT のときに UPDATE を送るので、この点は両方で同じ |
| 危険度 | B（エラーは出る。出る場所と例外の型が違い、再試行の対象から外れる） |
| 回避策 | JDBC だけのアプリは、Spring Boot が自動で作る JdbcTransactionManager を使う（Spring Boot 4.2.0 はトランザクションマネージャの Bean が無いときにこれを作る）。手で登録するなら `JdbcTransactionManager` にする。再試行の条件を、例外の型ではなく原因の SQLSTATE `40001` で判定する |
| 確度 | 実測。回避策のうち、JdbcTransactionManager で再試行されることは実測。SQLSTATE で判定する方法は実測していない。Spring Retry ライブラリは使っていない。実測したのは Spring Framework 自身の再試行の機能 |
| 根拠 | Spring アプリの `retry` シナリオ（[PostgreSQL 17](results/pg17/spring_all_20261203-222702.txt)、[TiDB](results/tidb/spring_all_defaultschema_20261203-222146.txt)）、Spring Boot の自動構成の逆アセンブル（[javap](results/tools/spring-boot-jdbc-4.2.0_txmanager_javap.txt)） |

残高を REPEATABLE READ で引き落とすメソッドに `@Retryable(includes = ConcurrencyFailureException.class)` を付け、衝突したら自動でやり直す場面です。1回目の途中で、別の接続が同じ行を更新してコミットします。PostgreSQL は UPDATE で `40001` を返し、3つのトランザクションマネージャのどれでも `CannotAcquireLockException` が届いて、2回目で成功しました。TiDB は COMMIT で `40001` を返します。JPA と JdbcTransactionManager は COMMIT の失敗も同じ例外に変換し、再試行されました。DataSourceTransactionManager では `TransactionSystemException` になり、再試行されずに呼び出しが失敗しました。

タイムライン（REPEATABLE READ、DataSourceTransactionManager、残高は100から始める）:

| 順 | アプリの接続（再試行つきのメソッド） | 別の接続（自動コミット） | PostgreSQL | TiDB |
|---|---|---|---|---|
| 1 | BEGIN、`SELECT balance` | | `100` | `100` |
| 2 | | `UPDATE r2app_account SET owner = owner \|\| '+'` | 成功 | 成功 |
| 3 | `UPDATE ... SET balance = balance - 10` | | `40001`（`CannotAcquireLockException`） | `UPDATE 1` |
| 4 | メソッドが戻り、COMMIT | | （3で失敗済み） | `40001`（`TransactionSystemException`） |
| 5 | `@Retryable` が判定する | | 再試行する。2回目で成功し、残高 90 | 再試行しない。呼び出しが失敗し、残高 100 |

---

<a id="scenario-5"></a>
## シナリオ5: 会員登録で「このメールアドレスは登録済みです」と返す

| 項目 | 内容 |
|---|---|
| シナリオ名 | 違反した制約の名前で、画面に出す文言を変える |
| どんなシステムで、何をしたいとき | 会員登録で、メールアドレスの重複、ニックネームの重複、年齢のマイナスを、それぞれ別の文言で返したい |
| よくあるコード | `saveAndFlush` の `DataIntegrityViolationException` を捕まえ、制約名（`r2app_member_email_key` など）で文言を選ぶ。制約名は Hibernate の `ConstraintViolationException.getConstraintName()` か、pgJDBC の `PSQLException.getServerErrorMessage().getConstraint()` で取る |
| PostgreSQL では | どちらの方法でも制約名が取れ、制約ごとの文言になった |
| TiDB では | Hibernate の `getConstraintName()` は PostgreSQL と同じ名前を返した。pgJDBC の `getConstraint()` は `null` を返し、どの違反も汎用の文言になった。SQLSTATE とメッセージ本文は PostgreSQL と同じ |
| 業務への影響 | サーバーが返すエラーの欄を読む書き方では、利用者に「入力が正しくありません」としか返せなくなる。どの項目を直せばよいかが利用者に伝わらない |
| 危険度 | B（エラーは出る。エラーの欄の中身が違う） |
| 回避策 | まず SQLSTATE（`23505`、`23514` など）で分け、制約ごとの文言が要るところは Hibernate の `getConstraintName()` で名前を取る（TiDB でも名前が取れた。実測）。pgJDBC のサーバーの欄（`getConstraint()`）を読んでいる箇所を洗い出す。メッセージ本文から制約名を取り出す形は、文言がサーバーの言語設定に左右されるので脆い。この形は実測していない。TiDB ではサーバーの欄が空なので、Hibernate もメッセージ本文から名前を取り出していると考えられる。言語設定を変えた環境では確かめていない |
| 確度 | 実測 |
| 根拠 | Spring アプリの `constraint` シナリオ（[PostgreSQL 17](results/pg17/spring_all_20261203-222702.txt)、[TiDB](results/tidb/spring_all_defaultschema_20261203-222146.txt)）、エラーの全項目（[TiDB](results/tidb/errfields_20261203-182028.txt)） |

会員登録で、メールアドレスの重複なら「このメールアドレスは登録済みです」、ニックネームの重複なら「このニックネームは使われています」と、違反した制約の名前で文言を分ける場面です。制約名の取り出し方は2通りあり、結果が分かれました。Hibernate の `getConstraintName()` は、TiDB でも PostgreSQL と同じ名前を返しました。TiDB のサーバーの欄は空なので、Hibernate はメッセージ本文から取り出していると考えられます。pgJDBC の `getServerErrorMessage().getConstraint()` でサーバーの欄を読む書き方では、TiDB は `null` を返し、どの違反も汎用の文言になりました。NOT NULL の違反は、PostgreSQL でもサーバーの欄が `null` で、両方とも汎用の文言でした。

タイムライン（1セッションで起きる。会員 m1 / n1 が登録済み）:

| 順 | アプリ | PostgreSQL | TiDB |
|---|---|---|---|
| 1 | メール m1 で登録 | `23505`、本文に制約名。`getConstraint()` は `r2app_member_email_key` | `23505`、本文に制約名。`getConstraint()` は `null` |
| 2 | 文言を選ぶ（Hibernate の名前） | 「登録済みです」 | 「登録済みです」 |
| 3 | 文言を選ぶ（サーバーの欄） | 「登録済みです」 | 汎用の文言 |
| 4 | ニックネーム n1 での登録と、年齢 -1 での登録（別々に） | それぞれの文言 | Hibernate の名前ならそれぞれの文言、サーバーの欄なら汎用の文言 |

---

## 追加2: 表示順を UNIQUE 制約のまま入れ替える

| 項目 | 内容 |
|---|---|
| シナリオ名 | 並び順の列に UNIQUE を付けたまま、2行の順番を入れ替える |
| どんなシステムで、何をしたいとき | メニューやカテゴリの表示順を `pos` 列で持ち、重複を UNIQUE で防ぐ。ドラッグ操作で2つの順番を入れ替えたい |
| よくあるコード | `pos INT UNIQUE DEFERRABLE INITIALLY IMMEDIATE` にして `UPDATE items SET pos = 3 - pos;`。または `INITIALLY DEFERRED` にして、1つのトランザクションで2行を順に UPDATE する |
| PostgreSQL では | DEFERRABLE の UNIQUE は、文の終わり（INITIALLY IMMEDIATE）か COMMIT（INITIALLY DEFERRED）でまとめて検査される。どちらの入れ替えも通った |
| TiDB では | DEFERRABLE を受け付けるが、文の終わりや COMMIT まで検査を遅らせない挙動を観測した。1文の入れ替えも、2文に分けた入れ替えも、最初の UPDATE が `23505` になり、データは入れ替え前のまま |
| 業務への影響 | 並べ替えの操作がエラーになる。データは入れ替え前のまま残る |
| 危険度 | B（PostgreSQL では通る操作がエラーになる。エラーの出る場所が違う） |
| 回避策 | UNIQUE を残したまま、同じトランザクションの中で、他の行と衝突しない一時的な値を経由して入れ替える（例: 行1を一時的な値にし、行2を 1 に、行1を 2 にする）。一時的な値に負の数を使うなら、`pos` に CHECK 制約（`pos > 0` など）が無いか、既存のデータと衝突しないかを確かめる。並行して同じ並びを操作する処理があるなら、直列化も考える。この手順は実測していない。UNIQUE を外してアプリで重複を確かめる方法は回避策にならない。並行して動く2つのトランザクションが、両方とも「重複なし」と判断して同じ値を書けるため |
| 確度 | 実測（制約の挙動）。回避策は実測していない |
| 根拠 | `r2_ddl.sql` の 5（[PostgreSQL 17](results/pg17/r2_ddl_20261203-183541.txt)、[TiDB](results/tidb/r2_ddl_20261203-215402.txt)） |

メニューの表示順を `pos` 列で持ち、UNIQUE で重複を防いだうえで、2つの行の順番を入れ替える場面です。PostgreSQL では、DEFERRABLE を付けた UNIQUE は、文の終わり（INITIALLY IMMEDIATE）か COMMIT（INITIALLY DEFERRED）にまとめて検査されます。そのため `UPDATE ... SET pos = 3 - pos` の1文でも、2文に分けた入れ替えでも通ります。TiDB は DEFERRABLE を受け付けますが、文の終わりや COMMIT まで検査を遅らせませんでした。1文の入れ替えも2文に分けた入れ替えも、最初の UPDATE が `23505` になり、データは入れ替え前のまま残ります。内部で1行ごとに検査しているかどうかは、外からの観測では決められません。DEFERRABLE を付けない UNIQUE では、PostgreSQL も1文の入れ替えを `23505` にし、両方とも同じでした。

タイムライン（1セッションで起きる。`INITIALLY DEFERRED`、行1の pos は 1、行2の pos は 2）:

| 順 | アプリ | PostgreSQL | TiDB |
|---|---|---|---|
| 1 | `BEGIN;` | | |
| 2 | `UPDATE r2_pos_dd SET pos = 2 WHERE id = 1;` | `UPDATE 1`（検査は COMMIT まで待つ） | `23505` |
| 3 | `UPDATE r2_pos_dd SET pos = 1 WHERE id = 2;` | `UPDATE 1` | `25P02`（トランザクションは失敗済み） |
| 4 | `COMMIT;` | `COMMIT`。行1が 2、行2が 1 | `ROLLBACK`。行1が 1、行2が 2 のまま |

---

<a id="scenario-6"></a>
## シナリオ6: アプリの起動時にマイグレーションツールを実行する

| 項目 | 内容 |
|---|---|
| シナリオ名 | Spring Boot の起動時に Flyway がマイグレーションを実行する |
| どんなシステムで、何をしたいとき | アプリの起動と同時に、テーブル定義の変更（`V1__init.sql`、`V2__seed.sql`）を自動で適用したい |
| よくあるコード | `spring-boot-starter-flyway` と `flyway-database-postgresql` を依存関係に入れ、`src/main/resources/db/migration` に SQL を置く |
| PostgreSQL では | アプリが起動し、V1 と V2 が適用された |
| TiDB では | 設定を足さないと、Flyway が `Unable to determine the current schema for the connection`（元のエラーは `42601 syntax error at end of input`、位置 22）で止まり、アプリが起動しなかった。`spring.flyway.default-schema=public` を設定すると起動し、V1 と V2 が適用された |
| 業務への影響 | PostgreSQL 向けに作ったアプリが、接続先を TiDB に変えただけでは起動しない。原因がメッセージから読み取りにくい |
| 危険度 | C（運用やツールに影響する。エラーで止まるので気づける） |
| 回避策 | `spring.flyway.default-schema=public`（Flyway 単体なら `defaultSchema`）を設定する。実測したのはこの設定だけ |
| 確度 | 実測。止まった原因が `SELECT current_schema` だという点は、Flyway の逆アセンブルと、TiDB でその文だけを送って確かめた結果からの判断 |
| 根拠 | Spring アプリの起動（[TiDB・設定なし](results/tidb/spring_all_20261203-221515.txt)、[TiDB・設定あり](results/tidb/spring_all_defaultschema_20261203-222146.txt)、[PostgreSQL 17](results/pg17/spring_all_20261203-222702.txt)）、括弧なしの関数（[TiDB](results/tidb/r2_probe_sqlfuncs_20261203-221738.txt)）、[Flyway の javap](results/tools/flyway-database-postgresql-12.11.0_javap.txt) |

Spring Boot と Flyway で、アプリの起動時にマイグレーションを実行する場面です。PostgreSQL ではアプリが起動し、V1 と V2 が適用されました。TiDB では、マイグレーションの前の段階で「接続の現在のスキーマを判定できない」というエラーになり、アプリが起動しませんでした。Flyway 12.11.0 は、現在のスキーマを調べるときに `SELECT current_schema` を送ります（JAR の逆アセンブルで確認）。TiDB は括弧の無い `current_schema` を構文エラー（`42601`）にし、`current_schema()` と括弧を付ければ通しました。エラーの位置 22 は、この21文字の文の末尾に当たります。`spring.flyway.default-schema=public` を設定すると、TiDB でもアプリが起動し、マイグレーションが適用されました。

タイムライン（1セッションで起きる）:

| 順 | Flyway が送る文 | PostgreSQL | TiDB |
|---|---|---|---|
| 1 | `SHOW search_path`（接続をラップするときに、親クラスのコンストラクタが送る） | 成功 | 成功 |
| 2 | `SELECT CURRENT_USER` | 成功 | 成功（`postgres` を返す） |
| 3 | `SELECT current_schema`（既定のスキーマを設定していないとき） | `public` | `42601`。Flyway が止まり、アプリが起動しない |
| 4 | 履歴テーブルの作成と V1、V2 の適用 | 成功 | 3を避ける設定を入れれば成功 |

1〜3 の文と順番は Flyway の逆アセンブルから読んだもの。TiDB での成否は、同じ文を psql で送って確かめた。2 と 3 の間に `pg_roles` を参照する問い合わせもあるが、TiDB での成否は確かめていない。

---

## シナリオ15: 会議室予約の重複防止（EXCLUDE 制約）

| 項目 | 内容 |
|---|---|
| シナリオ名 | 同じ会議室の時間帯が重なる予約を、データベースの制約で防ぐ |
| どんなシステムで、何をしたいとき | 会議室予約で、時間帯の重なる予約を確実に拒否したい |
| よくあるコード | `CREATE TABLE booking (id INT PRIMARY KEY, during TSRANGE, EXCLUDE USING gist (during WITH &&));` |
| PostgreSQL では | 重なる2件目の INSERT が `23P01` で拒否された |
| TiDB では | `CREATE TABLE` が `42601 syntax error at or near "USING"` になり、テーブルができない |
| 業務への影響 | マイグレーションが止まる。制約がエラーも出ないまま無視されて、二重予約が入るわけではない。重なりの検査は、アプリか別の仕組みで作り直す必要がある |
| 危険度 | C（エラーで止まるので気づける） |
| 回避策 | 会議室の行を `SELECT ... FROM rooms WHERE id = ? FOR UPDATE` でロックしてから重なりを確かめ、同じ会議室の予約を1件ずつ処理する（予約の行を FOR UPDATE しても、まだ無い予約は防げない）。REPEATABLE READ の TiDB では FOR UPDATE が古い値を返すので（シナリオ1）、この確認は READ COMMITTED のトランザクションで行う。同じトランザクションのほかの処理が REPEATABLE READ のスナップショットを前提にしていないことが条件になる（「読み方」を参照）。時間枠を固定の区切りにできるなら、枠ごとの行に UNIQUE を付ける |
| 確度 | 実測（制約を作れるかどうか）。回避策は実測していない |
| 根拠 | `r2_ddl.sql` の 7（[PostgreSQL 17](results/pg17/r2_ddl_20261203-183541.txt)、[TiDB](results/tidb/r2_ddl_20261203-215402.txt)） |

会議室の予約で、時間帯の重なる予約を EXCLUDE 制約で防ぐ場面です。PostgreSQL では、重なる2件目の予約が `23P01` で拒否されました。TiDB は `CREATE TABLE` の時点で `EXCLUDE USING gist` を構文エラーにしました。制約がエラーも出ないまま無視されて二重予約が入るのではなく、テーブルを作る段階で失敗します。マイグレーションが止まるので気づけますが、重なりの検査はアプリか別の仕組みで作り直す必要があります。アプリで作り直す場合、REPEATABLE READ の TiDB では `FOR UPDATE` が古い値を返す点（シナリオ1）に気を付ける必要があります。

タイムライン（1セッションで起きる）:

| 順 | アプリ | PostgreSQL | TiDB |
|---|---|---|---|
| 1 | `CREATE TABLE r2_booking (... EXCLUDE USING gist (during WITH &&));` | `CREATE TABLE` | `42601` |
| 2 | 10:00〜11:00 を予約 | `INSERT 0 1` | `42P01`（テーブルが無い） |
| 3 | 10:30〜11:30 を予約 | `23P01`（重なりを拒否） | `42P01` |

---

## 差分が無かったシナリオ

PostgreSQL と同じ結果だったもの。PostgreSQL でも起きる注意点は、TiDB でも同じく起きる。

| No. | シナリオ | 結果（PostgreSQL と TiDB で同じ） | 根拠 |
|---|---|---|---|
| <a id="scenario-2"></a>2 | JPA の `@Version` で楽観ロック | READ COMMITTED では両方とも `ObjectOptimisticLockingFailureException` が届き、「他の人が更新しました」と出し分けられる。REPEATABLE READ では両方とも `CannotAcquireLockException`（楽観ロックの例外ではない）。TiDB は COMMIT で、PostgreSQL は flush の UPDATE で出るが、Hibernate は COMMIT のときに flush するので、どちらもトランザクションの終わりで届く | [PostgreSQL 17](results/pg17/spring_all_20261203-222702.txt)、[TiDB](results/tidb/spring_all_defaultschema_20261203-222146.txt) |
| 7 | 論理削除と部分 UNIQUE インデックス | `WHERE deleted_at IS NULL` の UNIQUE で、削除済みと同じメールの有効な1件目は入り、有効な2件目は `23505` | `r2_ddl.sql` の 1（[PostgreSQL 17](results/pg17/r2_ddl_20261203-183541.txt)、[TiDB](results/tidb/r2_ddl_20261203-215402.txt)） |
| <a id="scenario-8"></a>8 | 例外を握りつぶして処理を続ける | 一部だけコミットされることは無かった。エラーの後の文は `25P02` になる。JPA は次の問い合わせで例外が出る。JdbcTemplate と素の JDBC では、エラーのあとでも COMMIT が例外を出さずに戻るが、トランザクション全体は取り消されている。SAVEPOINT や pgJDBC の `autosave=always` を使えば、エラーの前後の行は残る | Spring アプリの `swallow`（同上）、[JDBC](results/tidb/r2_txerror_jdbc_20261203-215444.txt)、[SQL](results/tidb/r2_txerror_20261203-215306.txt) |
| 14 | 行レベルセキュリティと列単位の GRANT | ほかのテナントの行は見えず、UPDATE と DELETE は0行、ほかのテナント名義の INSERT は `42501`。権限の無い列の SELECT と UPDATE は `42501`。違いは `GRANT` の応答タグ（PostgreSQL は `GRANT ROLE`）だけ | `r2_rls.sql`（[PostgreSQL 17](results/pg17/r2_rls_20261203-220809.txt)、[TiDB](results/tidb/r2_rls_20261203-222956.txt)） |
