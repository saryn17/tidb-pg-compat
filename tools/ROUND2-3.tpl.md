# 検証結果（第2ラウンド・3）: 並列実験、トランザクション中のエラー、受け付けても指定どおりに動かない DDL

[English](ROUND2-RESULTS-3.md) | **日本語**

このページは、8セッションの並列実験、トランザクション中のエラー、受け付けても指定どおりに動かない DDL を測った結果（区分 3.2、5.1、5.2）。環境、ほかのページ、ログの抜粋と照合の作り方は、[第2ラウンドの目次](ROUND2-RESULTS.ja.md)にある。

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

TiDB の `stock` の1回目は、途中で接続が切れた（2026-12-03 22:34〜22:35 JST。`08003` が 223 回、`08006` が 8 回、最後の検算の接続で `UnknownHostException`）。あらかじめ決めてあった止まる条件（サービスが不安定）に当たるので、そこで止めて報告し、再開の指示を受けてから取り直した。切れた回のログは [r2_par_stock_20261203-223512.txt](results/tidb/r2_par_stock_20261203-223512.txt) に残し、上の表には入れていない。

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
