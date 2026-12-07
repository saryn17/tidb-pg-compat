# 検証結果（第2ラウンド・4）: Spring Boot のアプリ

[English](ROUND2-RESULTS-4.md) | **日本語**

このページは、Spring Boot、JPA、Flyway のアプリ（`apps/spring-jpa`）の起動、例外、再試行を測った結果。環境、ほかのページ、ログの抜粋と照合の作り方は、[第2ラウンドの目次](ROUND2-RESULTS.ja.md)にある。

## Spring Boot のアプリ（`apps/spring-jpa`）

このアプリは、[シナリオ2](PRACTICAL-SCENARIOS.ja.md#scenario-2)（@Version）、[5](PRACTICAL-SCENARIOS.ja.md#scenario-5)（制約名）、[6](PRACTICAL-SCENARIOS.ja.md#scenario-6)（起動時のマイグレーション）、[8](PRACTICAL-SCENARIOS.ja.md#scenario-8)（例外の握りつぶし）、COMMIT 時の 40001 の例外と再試行、ENUM の抽出を、1回の起動で順に実行する。結果の読み方は [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.ja.md)。

### 設定を足さずに起動

設定を足さない起動。TiDB では Flyway が `SELECT current_schema` の構文エラーで止まり、アプリが起動しない。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/spring_all_20261203-222702.txt}} / PostgreSQL 18 {{runat:results/pg18/spring_all_20261203-222719.txt}} / TiDB {{runat:results/tidb/spring_all_20261203-221515.txt}} |
| TiDB の再現 | {{ssame:results/tidb/spring_all_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{seq:results/pg17/spring_all_20261203-222702.txt|results/pg18/spring_all_20261203-222719.txt}}。ログは [spring_all_20261203-222719.txt](results/pg18/spring_all_20261203-222719.txt) |

PostgreSQL 17（[spring_all_20261203-222702.txt](results/pg17/spring_all_20261203-222702.txt)。時刻、起動時間、スタックトレースの行を除いて載せた）:

```text
{{sbody:results/pg17/spring_all_20261203-222702.txt}}
```

TiDB（[spring_all_20261203-221515.txt](results/tidb/spring_all_20261203-221515.txt)。同上）:

```text
{{sbody:results/tidb/spring_all_20261203-221515.txt}}
```

### `spring.flyway.default-schema=public` を足して起動

`spring.flyway.default-schema=public` を足した起動。TiDB でも起動し、すべてのシナリオを実行できた。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/spring_all_defaultschema_20261203-221930.txt}} / PostgreSQL 18 {{runat:results/pg18/spring_all_defaultschema_20261203-222735.txt}} / TiDB {{runat:results/tidb/spring_all_defaultschema_20261203-222146.txt}} |
| TiDB の再現 | {{ssame:results/tidb/spring_all_defaultschema_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{seq:results/pg17/spring_all_defaultschema_20261203-221930.txt|results/pg18/spring_all_defaultschema_20261203-222735.txt}}。ログは [spring_all_defaultschema_20261203-222735.txt](results/pg18/spring_all_defaultschema_20261203-222735.txt) |

PostgreSQL 17（[spring_all_defaultschema_20261203-221930.txt](results/pg17/spring_all_defaultschema_20261203-221930.txt)。時刻、起動時間、スタックトレースの行を除いて載せた）:

```text
{{sbody:results/pg17/spring_all_defaultschema_20261203-221930.txt}}
```

TiDB（[spring_all_defaultschema_20261203-222146.txt](results/tidb/spring_all_defaultschema_20261203-222146.txt)。同上）:

```text
{{sbody:results/tidb/spring_all_defaultschema_20261203-222146.txt}}
```

### `ddl-auto=validate` で起動

Hibernate の `ddl-auto=validate` で、マイグレーションの後にエンティティとテーブルの定義を照合させた。TiDB では `spring.flyway.default-schema=public` も足した。

| 項目 | 内容 |
|---|---|
| 実行日時 | PostgreSQL 17 {{runat:results/pg17/spring_migrate_validate_20261203-230023.txt}} / PostgreSQL 18 {{runat:results/pg18/spring_migrate_validate_20261203-230035.txt}} / TiDB {{runat:results/tidb/spring_migrate_validate_20261204-054041.txt}} |
| TiDB の再現 | {{ssame:results/tidb/spring_migrate_validate_2*.txt :: 3}} |
| PostgreSQL 18 | PostgreSQL 17 と{{seq:results/pg17/spring_migrate_validate_20261203-230023.txt|results/pg18/spring_migrate_validate_20261203-230035.txt}}。ログは [spring_migrate_validate_20261203-230035.txt](results/pg18/spring_migrate_validate_20261203-230035.txt) |

PostgreSQL 17（[spring_migrate_validate_20261203-230023.txt](results/pg17/spring_migrate_validate_20261203-230023.txt)。時刻、起動時間、スタックトレースの行を除いて載せた）:

```text
{{sbody:results/pg17/spring_migrate_validate_20261203-230023.txt}}
```

TiDB（[spring_migrate_validate_20261204-054041.txt](results/tidb/spring_migrate_validate_20261204-054041.txt)。同上）:

```text
{{sbody:results/tidb/spring_migrate_validate_20261204-054041.txt}}
```
