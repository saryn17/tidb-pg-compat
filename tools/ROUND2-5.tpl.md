# 検証結果（第2ラウンド・5）: ENUM、型、数値、日時

[English](ROUND2-RESULTS-5.md) | **日本語**

このページは、ENUM、型、数値、日時の扱いを psql と JDBC で測った結果。環境、ほかのページ、ログの抜粋と照合の作り方は、[第2ラウンドの目次](ROUND2-RESULTS.ja.md)にある。

## ENUM、型、数値、日時

このページと [ROUND2-RESULTS-6.md](ROUND2-RESULTS-6.ja.md) の確認は、1セッションの SQL を psql で、JDBC から見えるものを Java で、2セッションのものを [ROUND2-RESULTS-2.md](ROUND2-RESULTS-2.ja.md) の実験と同じハーネスで実行した。TiDB は3回、PostgreSQL 17 と 18 は1回ずつ。結果を詳しく見るための確認（`r2_probe_numlit`、`r2_probe_tz`、`r2_probe_tztext`、`TzJdbc`、`MetaJdbc`）も、この2ページに入れた。

### ENUM（`sql/r2_p1_enum.sql`）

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

### 型（`sql/r2_p1_types.sql`）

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

### 数値（`sql/r2_p1_numeric.sql`）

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

### 数値の桁数と指数表記（`sql/r2_probe_numlit.sql`）

`r2_p1_types` と `r2_p1_numeric` の結果を詳しく見るための確認。TiDB の NUMERIC は、整数部が `79228162514264337593543950335`（2 の 96 乗から 1 を引いた値）までで、それを超えると `22P02 invalid input syntax for type numeric` になる。`1e29` 以上の指数表記のリテラルも同じエラーになる。有効桁が29桁ほどを超える値は、エラーなしで丸めて保存する。NUMERIC(38,20) の列に `'123456789012345678.12345678901234567890'` を入れると `123456789012345678.12345678901` になり、小数第12位から後が消える。精度を指定しない NUMERIC の列でも同じで、小数40桁の値は28桁に丸められた。送った値の定数も同じように丸められるので、SQL の中で `=` で比べると t になる。`'Infinity'::numeric` も `22P02`。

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

### 日時（`sql/r2_p1_datetime.sql`）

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

### オフセットの無い日時と timestamptz（`sql/r2_probe_tz.sql`）

`r2_p1_datetime` の結果を詳しく見るための確認。セッションを Asia/Tokyo にして、東京の正午のつもりの `'2026-12-03 12:00:00'` を timestamptz の列に5つの経路で入れ、入った時刻を UTC のエポック秒で比べた。PostgreSQL は5つとも 1796266800（東京の 12:00）。TiDB はオフセット付き（`+09`）だけが 1796266800 で、リテラル、`::timestamp` を経たもの、timestamp の列からの代入、PREPARE の引数の4つは 1796299200（UTC の 12:00、東京の 21:00）になった。エラーは出ない。

同じセッションで `WHERE t = '2026-12-03 12:00:00'` と探すと、PostgreSQL は5行、TiDB はずれた4行を返し、正しく入った行を返さない。`WHERE t = '2026-12-03 12:00:00+09'` では TiDB は正しく入った1行だけを返す。America/New_York では `'2026-12-03 12:00:00'::timestamptz` が `07:00:00-05` になり（PostgreSQL は `12:00:00-05`）、ずれ幅はオフセットと同じ。`date` から timestamptz への変換は両方とも東京の 0 時。互換性ページ、型のページ、FAQ には、オフセットの無い入力の解釈とセッションのタイムゾーンについての記載が無い。2026-12-04 に取得した Session Parameters のページ（https://docs.pingcap.com/tidbcloud/pg-session-parameters/ ）は "The session time zone affects display and interpretation of `TIMESTAMPTZ` values." と書き、`timezone` の既定値を `UTC` とする。この実測は、この記載とも合わない（FINDINGS.md の No. 2）。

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

### timestamptz を文字列にする（`sql/r2_probe_tztext.sql`）

JDBC の確認（[ROUND2-RESULTS-6.md](ROUND2-RESULTS-6.ja.md) の `P1Jdbc` の 6）で、Asia/Tokyo のセッションの `t::text` が TiDB では `2026-12-03 12:00:00` になった。この確認は、ほかの文字列や JSON への変換でも同じかを見る。値は 2026-12-03 12:00 UTC（東京の 21:00）。`to_char`、`to_json`、`json_build_object`、`row_to_json`、`json_agg`、`jsonb_build_object` は、PostgreSQL と同じく東京の時刻を返した。`::text`、`CAST(t AS varchar)`、`||`、`concat()`、`format('%s')` は、TiDB では UTC の時刻をオフセット無しで返した（`2026-12-03 12:00:00`。PostgreSQL は `2026-12-03 21:00:00+09`）。America/New_York でも `::text` は `2026-12-03 12:00:00` のまま。`t::text::timestamptz = t` は両方とも t（TiDB は入力の側も UTC として読むので、往復すると元に戻る）。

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

### JVM が日本時間のときの JDBC（`java/TzJdbc.java`）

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
