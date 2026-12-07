# Results (round 2, page 4): the Spring Boot app

**English** | [日本語](ROUND2-RESULTS-4.ja.md)

This page has the results of starting the Spring Boot, JPA and Flyway app (`apps/spring-jpa`), its exceptions and its retries. The environment, the other pages, and how the log excerpts and checks are made are on the [round 2 contents page](ROUND2-RESULTS.md).

## Spring Boot app (`apps/spring-jpa`)

One startup of the app runs, in order, scenarios [2](PRACTICAL-SCENARIOS.md#scenario-2) (@Version), [5](PRACTICAL-SCENARIOS.md#scenario-5) (constraint names), [6](PRACTICAL-SCENARIOS.md#scenario-6) (migration at startup) and [8](PRACTICAL-SCENARIOS.md#scenario-8) (swallowed exceptions), the exception and retry for 40001 at COMMIT, and ENUM extraction. How to read the results is in [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.md).

### Startup without extra settings

Startup without extra settings. On TiDB, Flyway stops with a syntax error on `SELECT current_schema`, and the app does not start.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/spring_all_20261203-222702.txt}} / PostgreSQL 18 {{runat:results/pg18/spring_all_20261203-222719.txt}} / TiDB {{runat:results/tidb/spring_all_20261203-221515.txt}} |
| Reproduced on TiDB | {{ssame:results/tidb/spring_all_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{seq:results/pg17/spring_all_20261203-222702.txt|results/pg18/spring_all_20261203-222719.txt}}. Log: [spring_all_20261203-222719.txt](results/pg18/spring_all_20261203-222719.txt) |

PostgreSQL 17 ([spring_all_20261203-222702.txt](results/pg17/spring_all_20261203-222702.txt); timestamps, startup times and stack-trace lines are left out):

```text
{{sbody:results/pg17/spring_all_20261203-222702.txt}}
```

TiDB ([spring_all_20261203-221515.txt](results/tidb/spring_all_20261203-221515.txt); the same):

```text
{{sbody:results/tidb/spring_all_20261203-221515.txt}}
```

### Startup with `spring.flyway.default-schema=public`

Startup with `spring.flyway.default-schema=public` added. The app starts on TiDB too, and all scenarios ran.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/spring_all_defaultschema_20261203-221930.txt}} / PostgreSQL 18 {{runat:results/pg18/spring_all_defaultschema_20261203-222735.txt}} / TiDB {{runat:results/tidb/spring_all_defaultschema_20261203-222146.txt}} |
| Reproduced on TiDB | {{ssame:results/tidb/spring_all_defaultschema_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{seq:results/pg17/spring_all_defaultschema_20261203-221930.txt|results/pg18/spring_all_defaultschema_20261203-222735.txt}}. Log: [spring_all_defaultschema_20261203-222735.txt](results/pg18/spring_all_defaultschema_20261203-222735.txt) |

PostgreSQL 17 ([spring_all_defaultschema_20261203-221930.txt](results/pg17/spring_all_defaultschema_20261203-221930.txt); timestamps, startup times and stack-trace lines are left out):

```text
{{sbody:results/pg17/spring_all_defaultschema_20261203-221930.txt}}
```

TiDB ([spring_all_defaultschema_20261203-222146.txt](results/tidb/spring_all_defaultschema_20261203-222146.txt); the same):

```text
{{sbody:results/tidb/spring_all_defaultschema_20261203-222146.txt}}
```

### Startup with `ddl-auto=validate`

With Hibernate's `ddl-auto=validate`, the entities were checked against the table definitions after the migration. On TiDB, `spring.flyway.default-schema=public` was added too.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 {{runat:results/pg17/spring_migrate_validate_20261203-230023.txt}} / PostgreSQL 18 {{runat:results/pg18/spring_migrate_validate_20261203-230035.txt}} / TiDB {{runat:results/tidb/spring_migrate_validate_20261204-054041.txt}} |
| Reproduced on TiDB | {{ssame:results/tidb/spring_migrate_validate_2*.txt :: 3}} |
| PostgreSQL 18 vs 17 | {{seq:results/pg17/spring_migrate_validate_20261203-230023.txt|results/pg18/spring_migrate_validate_20261203-230035.txt}}. Log: [spring_migrate_validate_20261203-230035.txt](results/pg18/spring_migrate_validate_20261203-230035.txt) |

PostgreSQL 17 ([spring_migrate_validate_20261203-230023.txt](results/pg17/spring_migrate_validate_20261203-230023.txt); timestamps, startup times and stack-trace lines are left out):

```text
{{sbody:results/pg17/spring_migrate_validate_20261203-230023.txt}}
```

TiDB ([spring_migrate_validate_20261204-054041.txt](results/tidb/spring_migrate_validate_20261204-054041.txt); the same):

```text
{{sbody:results/tidb/spring_migrate_validate_20261204-054041.txt}}
```
