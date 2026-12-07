# 検証結果（第2ラウンド・6）: 識別子、セッション、メタデータ、JDBC、pg_dump、2セッションの確認

[English](ROUND2-RESULTS-6.md) | **日本語**

このページは、識別子、セッションの設定、メタデータ、JDBC の DatabaseMetaData、pg_dump、2セッションのアドバイザリーロック、`lock_timeout`、採番を測った結果。環境、ほかのページ、ログの抜粋と照合の作り方は、[第2ラウンドの目次](ROUND2-RESULTS.ja.md)にある。

## 識別子、セッション、メタデータ、JDBC、pg_dump、2セッションの確認

実行のしかたと回数は、[ROUND2-RESULTS-5.md](ROUND2-RESULTS-5.ja.md) の冒頭にある。

### 識別子、スキーマ、照合順序（`sql/r2_p1_ident.sql`）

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

### アドバイザリーロック、LISTEN／NOTIFY、READ ONLY、タイムアウト（`sql/r2_p1_session.sql`）

アドバイザリーロックの関数、同じセッションでの LISTEN／NOTIFY（通知を受け取る）、READ ONLY のトランザクションと `default_transaction_read_only`、`statement_timeout` を 1 秒にしたときの `57014`、`idle_in_transaction_session_timeout` を 1 秒にしたときに接続が切られること（`25P03`）は同じ。違ったもの:

- 持っていないアドバイザリーロックを外したときの WARNING が無い
- 既定の `statement_timeout` が `43200000ms`（12時間）、`idle_in_transaction_session_timeout` が `300000ms`（5分）。PostgreSQL の既定はどちらも 0（無制限）。既定のままなら、トランザクションを開いたまま5分何もしない接続は切られるはず（5分待つ実験はしていない）。互換性ページ、型のページ、FAQ には、この既定値の記載が無い。2026-12-04 に取得した次の2つのページは既定値を書いていて、このインスタンスで観測した値と違う。Session Parameters のページ（https://docs.pingcap.com/tidbcloud/pg-session-parameters/ ）は `statement_timeout` の既定値を `60000ms`、Limits and Constraints のページ（https://docs.pingcap.com/tidbcloud/pg-limits-constraints/ ）は表の "Statement timeout" の行に "60 seconds by default"、"Idle transaction timeout" の行に "600 seconds (10 minutes) by default" と書く。インスタンスごとの設定で上書きされている可能性があり、どちらが本来の既定値かは確かめていない（FINDINGS.md の No. 30）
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

### メタデータ（`sql/r2_p1_meta.sql`）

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

### JDBC から見た ENUM、型、タイムアウト、プリペアド文、日時、メタデータ（`java/P1Jdbc.java`）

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

### JDBC の DatabaseMetaData を1つずつ（`java/MetaJdbc.java`）

`P1Jdbc` の 7 が `getPrimaryKeys` のエラーで止まったので、JDBC の DatabaseMetaData の呼び出しを1つずつ実行した。TiDB では `getPrimaryKeys`、`getIndexInfo`、`getBestRowIdentifier` が `42883`（`information_schema._pg_expandarray` が無い）。`getSchemas` の行数、`getTables`、`getColumns`、`getImportedKeys`、`getExportedKeys`、`getCrossReference`、`getVersionColumns`、`getTablePrivileges`、`getColumnPrivileges`、`getProcedures`、`getTypeInfo` は PostgreSQL と同じ。`getFunctions` で `pg_catalog.lower` を引くと、PostgreSQL は3行、TiDB は1行。どのツールがこの3つの呼び出しを使うかは確かめていない。Spring アプリの `ddl-auto=validate` は TiDB でも通った（[ROUND2-RESULTS-4.md](ROUND2-RESULTS-4.ja.md) の `ddl-auto=validate` の節）。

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

### pg_dump と PostgreSQL への復元（`harness/run_dump.py`）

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
