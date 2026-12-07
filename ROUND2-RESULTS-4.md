# Results (round 2, page 4): the Spring Boot app

**English** | [日本語](ROUND2-RESULTS-4.ja.md)

This page has the results of starting the Spring Boot, JPA and Flyway app (`apps/spring-jpa`), its exceptions and its retries. The environment, the other pages, and how the log excerpts and checks are made are on the [round 2 contents page](ROUND2-RESULTS.md).

## Spring Boot app (`apps/spring-jpa`)

One startup of the app runs, in order, scenarios [2](PRACTICAL-SCENARIOS.md#scenario-2) (@Version), [5](PRACTICAL-SCENARIOS.md#scenario-5) (constraint names), [6](PRACTICAL-SCENARIOS.md#scenario-6) (migration at startup) and [8](PRACTICAL-SCENARIOS.md#scenario-8) (swallowed exceptions), the exception and retry for 40001 at COMMIT, and ENUM extraction. How to read the results is in [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.md).

### Startup without extra settings

Startup without extra settings. On TiDB, Flyway stops with a syntax error on `SELECT current_schema`, and the app does not start.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:26:45 JST (2026-12-03T13:26:45Z) / PostgreSQL 18 2026-12-03 22:27:02 JST (2026-12-03T13:27:02Z) / TiDB 2026-12-03 22:14:51 JST (2026-12-03T13:14:51Z) |
| Reproduced on TiDB | 3 runs give the same output (apart from timestamps, startup times and stack-trace lines): `results/tidb/spring_all_20261203-221515.txt`, `results/tidb/spring_all_20261203-221542.txt`, `results/tidb/spring_all_20261203-221609.txt` |
| PostgreSQL 18 vs 17 | The same apart from timestamps, startup times, stack-trace lines and the server version number (checked by script). Log: [spring_all_20261203-222719.txt](results/pg18/spring_all_20261203-222719.txt) |

PostgreSQL 17 ([spring_all_20261203-222702.txt](results/pg17/spring_all_20261203-222702.txt); timestamps, startup times and stack-trace lines are left out):

```text
reset: dropped r2app_* tables and type
INFO 1 --- [           main] pgcompat.app.App                         : Starting App v0.1.0 using Java 21.0.13.1 with PID 1 (/app/spring-jpa.jar started by root in /)
INFO 1 --- [           main] pgcompat.app.App                         : No active profile set, falling back to 1 default profile: "default"
INFO 1 --- [           main] org.flywaydb.core.FlywayExecutor         : Database: jdbc:postgresql://pgcompat-pgNN:5432/postgres (PostgreSQL N)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Schema history table "public"."r2app_flyway_history" does not exist yet
INFO 1 --- [           main] o.f.core.internal.command.DbValidate     : Successfully validated 2 migrations (execution time X)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Creating Schema History table "public"."r2app_flyway_history" with baseline ...
INFO 1 --- [           main] o.f.core.internal.command.DbBaseline     : Successfully baselined schema with version: 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Current version of schema "public": 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "1 - init"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "2 - seed"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Successfully applied 2 migrations to schema "public", now at version v2 (execution time X)
INFO 1 --- [           main] pgcompat.app.App                         : Started App
== migrate: Flyway history after startup
  1 v0 << Flyway Baseline >> BASELINE success=true
  2 v1 init SQL success=true
  3 v2 seed SQL success=true
  tasks: [{id=1, title=t1, p=high}, {id=2, title=t2, p=low}, {id=3, title=t3, p=medium}]
== enum: tasks by priority (declared order: low < medium < high)
  WHERE priority >= 'medium': [{id=1, title=t1, p=high}, {id=3, title=t3, p=medium}]
  ORDER BY priority DESC   : [{id=1, title=t1, p=high}, {id=3, title=t3, p=medium}, {id=2, title=t2, p=low}]
  max(priority)            : high
== version: @Version, two transactions, READ COMMITTED
  first transaction (-10): committed
  second transaction (-20): failed
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=true PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.orm.ObjectOptimisticLockingFailureException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?] for entity [pgcompat.app.Account with id '1']
      org.hibernate.StaleObjectStateException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?] for entity [pgcompat.app.Account with id '1']
        org.hibernate.StaleStateException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
  final row: {owner=x, balance=90, version=1}
== version: @Version, two transactions, REPEATABLE READ
WARN 1 --- [       Thread-4] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 40001
WARN 1 --- [       Thread-4] org.hibernate.orm.jdbc.error             : ERROR: could not serialize access due to concurrent update
  first transaction (-10): committed
  second transaction (-20): failed
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]; SQL [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
      org.hibernate.exception.LockAcquisitionException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
        org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  final row: {owner=x, balance=90, version=1}
== constraint: branch on the violated constraint
  -- duplicate email
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  Detail: Key (email)=(m1) already exists.
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_email_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  message by Hibernate's constraint name : That e-mail address is already registered
  message by the server's constraint field: That e-mail address is already registered
  -- duplicate nickname
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
  Detail: Key (nickname)=(n1) already exists.
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_nickname_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_nickname_key]: ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
  message by Hibernate's constraint name : That nickname is taken
  message by the server's constraint field: That nickname is taken
  -- negative age
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23514
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
  Detail: Failing row contains (4, m4, n4, -1).
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_age_check, getKind() CHECK]: could not execute statement [ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
        org.postgresql.util.PSQLException [SQLState 23514] [ServerErrorMessage.getConstraint() r2app_member_age_check]: ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
  message by Hibernate's constraint name : Age must be 0 or more
  message by the server's constraint field: Age must be 0 or more
  -- null email
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23502
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
  Detail: Failing row contains (5, null, n5, 30).
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
      org.hibernate.exception.ConstraintViolationException [getConstraintName() email, getKind() NOT_NULL]: could not execute statement [ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
        org.postgresql.util.PSQLException [SQLState 23502] [ServerErrorMessage.getConstraint() null]: ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
  message by Hibernate's constraint name : (generic) Invalid input
  message by the server's constraint field: (generic) Invalid input
== swallow: JPA, catch DataIntegrityViolationException inside @Transactional
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  Detail: Key (email)=(m1) already exists.
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_email_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 25P02
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: current transaction is aborted, commands ignored until end of transaction block
  call threw:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.orm.jpa.JpaSystemException: JDBC exception executing SQL [ERROR: current transaction is aborted, commands ignored until end of transaction block] [select m1_0.id,m1_0.age,m1_0.email,m1_0.nickname from r2app_member m1_0 where m1_0.id=?]
      org.hibernate.exception.GenericJDBCException: JDBC exception executing SQL [ERROR: current transaction is aborted, commands ignored until end of transaction block] [select m1_0.id,m1_0.age,m1_0.email,m1_0.nickname from r2app_member m1_0 where m1_0.id=?]
        org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
          org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  rows with id >= 10: []
== swallow: JdbcTemplate under the JPA transaction manager
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=true
    org.springframework.dao.DuplicateKeyException: StatementCallback; SQL [INSERT INTO r2app_member (id, email) VALUES (21, 'm1')]; ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  insert after the error failed:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.jdbc.UncategorizedSQLException: StatementCallback; uncategorized SQLException for SQL [INSERT INTO r2app_member (id, email) VALUES (22, 'm22')]; SQL state [25P02]; error code [0]; ERROR: current transaction is aborted, commands ignored until end of transaction block
      org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  method returns; the proxy commits
  call returned normally
  rows with id >= 20: []
== swallow: JdbcTemplate under JdbcTransactionManager
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=true
    org.springframework.dao.DuplicateKeyException: StatementCallback; SQL [INSERT INTO r2app_member (id, email) VALUES (31, 'm1')]; ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  insert after the error failed:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.jdbc.UncategorizedSQLException: StatementCallback; uncategorized SQLException for SQL [INSERT INTO r2app_member (id, email) VALUES (32, 'm32')]; SQL state [25P02]; error code [0]; ERROR: current transaction is aborted, commands ignored until end of transaction block
      org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  method returns; the proxy commits
  call returned normally
  rows with id >= 30: []
== retry: REPEATABLE READ debit, JPA, JpaTransactionManager, called directly (no retry)
  attempt 1: read balance 100, version 0
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: method returns; flush and commit happen in the proxy
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 40001
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: could not serialize access due to concurrent update
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]; SQL [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
      org.hibernate.exception.LockAcquisitionException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
        org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100, version 0
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: method returns; flush and commit happen in the proxy
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 40001
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: could not serialize access due to concurrent update
  attempt 2: read balance 100, version 0
  attempt 2: method returns; flush and commit happen in the proxy
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=1}
== retry: REPEATABLE READ debit, JdbcTemplate, JdbcTransactionManager (Spring Boot's default for JDBC-only apps), called directly (no retry)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: StatementCallback; SQL [UPDATE r2app_account SET balance = balance - 10 WHERE id = 1]; ERROR: could not serialize access due to concurrent update
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 2: read balance 100
  attempt 2: UPDATE returned 1; method returns, the proxy commits
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=0}
== retry: REPEATABLE READ debit, JdbcTemplate, DataSourceTransactionManager, called directly (no retry)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: StatementCallback; SQL [UPDATE r2app_account SET balance = balance - 10 WHERE id = 1]; ERROR: could not serialize access due to concurrent update
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 2: read balance 100
  attempt 2: UPDATE returned 1; method returns, the proxy commits
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=0}
```

TiDB ([spring_all_20261203-221515.txt](results/tidb/spring_all_20261203-221515.txt); the same):

```text
reset: dropped r2app_* tables and type
INFO 1 --- [           main] pgcompat.app.App                         : Starting App v0.1.0 using Java <ip> with PID 1 (/app/spring-jpa.jar started by root in /)
INFO 1 --- [           main] pgcompat.app.App                         : No active profile set, falling back to 1 default profile: "default"
INFO 1 --- [           main] org.flywaydb.core.FlywayExecutor         : Database: jdbc:postgresql://<redacted>:5432/postgres?sslmode=verify-full&sslrootcert=/certs/ca-bundle.crt (PostgreSQL N)
WARN 1 --- [           main] s.c.a.AnnotationConfigApplicationContext : Exception encountered during context initialization - cancelling refresh attempt: org.springframework.beans.factory.BeanCreationException: Error creating bean with name 'entityManagerFactory' defined in class path resource [org/springframework/boot/hibernate/autoconfigure/HibernateJpaConfiguration.class]: Failed to initialize dependency 'flywayInitializer' of LoadTimeWeaverAware bean 'entityManagerFactory': Error creating bean with name 'flywayInitializer' defined in class path resource [org/springframework/boot/flyway/autoconfigure/FlywayAutoConfiguration$FlywayConfiguration.class]: Unable to determine the current schema for the connection
---------------------------------------------------------
SQL State  : 42601
Error Code : 0
Message    : ERROR: syntax error at end of input
  Position: 22
ERROR 1 --- [           main] o.s.boot.SpringApplication               : Application run failed
org.springframework.beans.factory.BeanCreationException: Error creating bean with name 'entityManagerFactory' defined in class path resource [org/springframework/boot/hibernate/autoconfigure/HibernateJpaConfiguration.class]: Failed to initialize dependency 'flywayInitializer' of LoadTimeWeaverAware bean 'entityManagerFactory': Error creating bean with name 'flywayInitializer' defined in class path resource [org/springframework/boot/flyway/autoconfigure/FlywayAutoConfiguration$FlywayConfiguration.class]: Unable to determine the current schema for the connection
---------------------------------------------------------
SQL State  : 42601
Error Code : 0
Message    : ERROR: syntax error at end of input
  Position: 22
Caused by: org.springframework.beans.factory.BeanCreationException: Error creating bean with name 'flywayInitializer' defined in class path resource [org/springframework/boot/flyway/autoconfigure/FlywayAutoConfiguration$FlywayConfiguration.class]: Unable to determine the current schema for the connection
---------------------------------------------------------
SQL State  : 42601
Error Code : 0
Message    : ERROR: syntax error at end of input
  Position: 22
Caused by: org.flywaydb.core.internal.exception.FlywaySqlException: Unable to determine the current schema for the connection
---------------------------------------------------------
SQL State  : 42601
Error Code : 0
Message    : ERROR: syntax error at end of input
  Position: 22
Caused by: org.postgresql.util.PSQLException: ERROR: syntax error at end of input
  Position: 22
```

### Startup with `spring.flyway.default-schema=public`

Startup with `spring.flyway.default-schema=public` added. The app starts on TiDB too, and all scenarios ran.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 22:19:13 JST (2026-12-03T13:19:13Z) / PostgreSQL 18 2026-12-03 22:27:19 JST (2026-12-03T13:27:19Z) / TiDB 2026-12-03 22:19:37 JST (2026-12-03T13:19:37Z) |
| Reproduced on TiDB | 3 runs give the same output (apart from timestamps, startup times and stack-trace lines): `results/tidb/spring_all_defaultschema_20261203-222146.txt`, `results/tidb/spring_all_defaultschema_20261203-222428.txt`, `results/tidb/spring_all_defaultschema_20261203-222635.txt` |
| PostgreSQL 18 vs 17 | The same apart from timestamps, startup times, stack-trace lines and the server version number (checked by script). Log: [spring_all_defaultschema_20261203-222735.txt](results/pg18/spring_all_defaultschema_20261203-222735.txt) |

PostgreSQL 17 ([spring_all_defaultschema_20261203-221930.txt](results/pg17/spring_all_defaultschema_20261203-221930.txt); timestamps, startup times and stack-trace lines are left out):

```text
reset: dropped r2app_* tables and type
INFO 1 --- [           main] pgcompat.app.App                         : Starting App v0.1.0 using Java 21.0.13.1 with PID 1 (/app/spring-jpa.jar started by root in /)
INFO 1 --- [           main] pgcompat.app.App                         : No active profile set, falling back to 1 default profile: "default"
INFO 1 --- [           main] org.flywaydb.core.FlywayExecutor         : Database: jdbc:postgresql://pgcompat-pgNN:5432/postgres (PostgreSQL N)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Schema history table "public"."r2app_flyway_history" does not exist yet
INFO 1 --- [           main] o.f.core.internal.command.DbValidate     : Successfully validated 2 migrations (execution time X)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Creating Schema History table "public"."r2app_flyway_history" with baseline ...
INFO 1 --- [           main] o.f.core.internal.command.DbBaseline     : Successfully baselined schema with version: 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Current version of schema "public": 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "1 - init"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "2 - seed"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Successfully applied 2 migrations to schema "public", now at version v2 (execution time X)
INFO 1 --- [           main] pgcompat.app.App                         : Started App
== migrate: Flyway history after startup
  1 v0 << Flyway Baseline >> BASELINE success=true
  2 v1 init SQL success=true
  3 v2 seed SQL success=true
  tasks: [{id=1, title=t1, p=high}, {id=2, title=t2, p=low}, {id=3, title=t3, p=medium}]
== enum: tasks by priority (declared order: low < medium < high)
  WHERE priority >= 'medium': [{id=1, title=t1, p=high}, {id=3, title=t3, p=medium}]
  ORDER BY priority DESC   : [{id=1, title=t1, p=high}, {id=3, title=t3, p=medium}, {id=2, title=t2, p=low}]
  max(priority)            : high
== version: @Version, two transactions, READ COMMITTED
  first transaction (-10): committed
  second transaction (-20): failed
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=true PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.orm.ObjectOptimisticLockingFailureException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?] for entity [pgcompat.app.Account with id '1']
      org.hibernate.StaleObjectStateException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?] for entity [pgcompat.app.Account with id '1']
        org.hibernate.StaleStateException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
  final row: {owner=x, balance=90, version=1}
== version: @Version, two transactions, REPEATABLE READ
WARN 1 --- [       Thread-4] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 40001
WARN 1 --- [       Thread-4] org.hibernate.orm.jdbc.error             : ERROR: could not serialize access due to concurrent update
  first transaction (-10): committed
  second transaction (-20): failed
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]; SQL [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
      org.hibernate.exception.LockAcquisitionException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
        org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  final row: {owner=x, balance=90, version=1}
== constraint: branch on the violated constraint
  -- duplicate email
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  Detail: Key (email)=(m1) already exists.
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_email_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  message by Hibernate's constraint name : That e-mail address is already registered
  message by the server's constraint field: That e-mail address is already registered
  -- duplicate nickname
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
  Detail: Key (nickname)=(n1) already exists.
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_nickname_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_nickname_key]: ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
  message by Hibernate's constraint name : That nickname is taken
  message by the server's constraint field: That nickname is taken
  -- negative age
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23514
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
  Detail: Failing row contains (4, m4, n4, -1).
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_age_check, getKind() CHECK]: could not execute statement [ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
        org.postgresql.util.PSQLException [SQLState 23514] [ServerErrorMessage.getConstraint() r2app_member_age_check]: ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
  message by Hibernate's constraint name : Age must be 0 or more
  message by the server's constraint field: Age must be 0 or more
  -- null email
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23502
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
  Detail: Failing row contains (5, null, n5, 30).
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
      org.hibernate.exception.ConstraintViolationException [getConstraintName() email, getKind() NOT_NULL]: could not execute statement [ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
        org.postgresql.util.PSQLException [SQLState 23502] [ServerErrorMessage.getConstraint() null]: ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
  message by Hibernate's constraint name : (generic) Invalid input
  message by the server's constraint field: (generic) Invalid input
== swallow: JPA, catch DataIntegrityViolationException inside @Transactional
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  Detail: Key (email)=(m1) already exists.
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_email_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 25P02
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: current transaction is aborted, commands ignored until end of transaction block
  call threw:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.orm.jpa.JpaSystemException: JDBC exception executing SQL [ERROR: current transaction is aborted, commands ignored until end of transaction block] [select m1_0.id,m1_0.age,m1_0.email,m1_0.nickname from r2app_member m1_0 where m1_0.id=?]
      org.hibernate.exception.GenericJDBCException: JDBC exception executing SQL [ERROR: current transaction is aborted, commands ignored until end of transaction block] [select m1_0.id,m1_0.age,m1_0.email,m1_0.nickname from r2app_member m1_0 where m1_0.id=?]
        org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
          org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  rows with id >= 10: []
== swallow: JdbcTemplate under the JPA transaction manager
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=true
    org.springframework.dao.DuplicateKeyException: StatementCallback; SQL [INSERT INTO r2app_member (id, email) VALUES (21, 'm1')]; ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  insert after the error failed:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.jdbc.UncategorizedSQLException: StatementCallback; uncategorized SQLException for SQL [INSERT INTO r2app_member (id, email) VALUES (22, 'm22')]; SQL state [25P02]; error code [0]; ERROR: current transaction is aborted, commands ignored until end of transaction block
      org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  method returns; the proxy commits
  call returned normally
  rows with id >= 20: []
== swallow: JdbcTemplate under JdbcTransactionManager
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=true
    org.springframework.dao.DuplicateKeyException: StatementCallback; SQL [INSERT INTO r2app_member (id, email) VALUES (31, 'm1')]; ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  insert after the error failed:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.jdbc.UncategorizedSQLException: StatementCallback; uncategorized SQLException for SQL [INSERT INTO r2app_member (id, email) VALUES (32, 'm32')]; SQL state [25P02]; error code [0]; ERROR: current transaction is aborted, commands ignored until end of transaction block
      org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() r2app_member_email_key]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  method returns; the proxy commits
  call returned normally
  rows with id >= 30: []
== retry: REPEATABLE READ debit, JPA, JpaTransactionManager, called directly (no retry)
  attempt 1: read balance 100, version 0
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: method returns; flush and commit happen in the proxy
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 40001
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: could not serialize access due to concurrent update
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]; SQL [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
      org.hibernate.exception.LockAcquisitionException: could not execute statement [ERROR: could not serialize access due to concurrent update] [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
        org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100, version 0
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: method returns; flush and commit happen in the proxy
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 40001
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: could not serialize access due to concurrent update
  attempt 2: read balance 100, version 0
  attempt 2: method returns; flush and commit happen in the proxy
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=1}
== retry: REPEATABLE READ debit, JdbcTemplate, JdbcTransactionManager (Spring Boot's default for JDBC-only apps), called directly (no retry)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: StatementCallback; SQL [UPDATE r2app_account SET balance = balance - 10 WHERE id = 1]; ERROR: could not serialize access due to concurrent update
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 2: read balance 100
  attempt 2: UPDATE returned 1; method returns, the proxy commits
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=0}
== retry: REPEATABLE READ debit, JdbcTemplate, DataSourceTransactionManager, called directly (no retry)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: StatementCallback; SQL [UPDATE r2app_account SET balance = balance - 10 WHERE id = 1]; ERROR: could not serialize access due to concurrent update
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 2: read balance 100
  attempt 2: UPDATE returned 1; method returns, the proxy commits
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=0}
```

TiDB ([spring_all_defaultschema_20261203-222146.txt](results/tidb/spring_all_defaultschema_20261203-222146.txt); the same):

```text
reset: dropped r2app_* tables and type
INFO 1 --- [           main] pgcompat.app.App                         : Starting App v0.1.0 using Java <ip> with PID 1 (/app/spring-jpa.jar started by root in /)
INFO 1 --- [           main] pgcompat.app.App                         : No active profile set, falling back to 1 default profile: "default"
INFO 1 --- [           main] org.flywaydb.core.FlywayExecutor         : Database: jdbc:postgresql://<redacted>:5432/postgres?sslmode=verify-full&sslrootcert=/certs/ca-bundle.crt (PostgreSQL N)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Schema history table "public"."r2app_flyway_history" does not exist yet
INFO 1 --- [           main] o.f.core.internal.command.DbValidate     : Successfully validated 2 migrations (execution time X)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Creating Schema History table "public"."r2app_flyway_history" with baseline ...
INFO 1 --- [           main] o.f.core.internal.command.DbBaseline     : Successfully baselined schema with version: 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Current version of schema "public": 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "1 - init"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "2 - seed"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Successfully applied 2 migrations to schema "public", now at version v2 (execution time X)
INFO 1 --- [           main] pgcompat.app.App                         : Started App
== migrate: Flyway history after startup
  1 v0 << Flyway Baseline >> BASELINE success=true
  2 v1 init SQL success=true
  3 v2 seed SQL success=true
  tasks: [{id=1, title=t1, p=high}, {id=2, title=t2, p=low}, {id=3, title=t3, p=medium}]
== enum: tasks by priority (declared order: low < medium < high)
  WHERE priority >= 'medium': [{id=3, title=t3, p=medium}]
  ORDER BY priority DESC   : [{id=3, title=t3, p=medium}, {id=2, title=t2, p=low}, {id=1, title=t1, p=high}]
  max(priority)            : medium
== version: @Version, two transactions, READ COMMITTED
  first transaction (-10): committed
  second transaction (-20): failed
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=true PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.orm.ObjectOptimisticLockingFailureException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?] for entity [pgcompat.app.Account with id '1']
      org.hibernate.StaleObjectStateException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?] for entity [pgcompat.app.Account with id '1']
        org.hibernate.StaleStateException: Unexpected row count (expected row count 1 but was 0) [update r2app_account set balance=?,owner=?,version=? where id=? and version=?]
  final row: {owner=x, balance=90, version=1}
== version: @Version, two transactions, REPEATABLE READ
  first transaction (-10): committed
  second transaction (-20): failed
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: Hibernate transaction: Unable to commit against JDBC Connection; ERROR: could not serialize access due to concurrent update
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  final row: {owner=x, balance=90, version=1}
== constraint: branch on the violated constraint
  -- duplicate email
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  Detail: Key (email)=(m1) already exists.
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_email_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  message by Hibernate's constraint name : That e-mail address is already registered
  message by the server's constraint field: (generic) Invalid input
  -- duplicate nickname
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
  Detail: Key (nickname)=(n1) already exists.
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_nickname_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_nickname_key"
  message by Hibernate's constraint name : That nickname is taken
  message by the server's constraint field: (generic) Invalid input
  -- negative age
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23514
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
  Detail: Failing row contains (4, m4, n4, -1).
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_age_check, getKind() CHECK]: could not execute statement [ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
        org.postgresql.util.PSQLException [SQLState 23514] [ServerErrorMessage.getConstraint() null]: ERROR: new row for relation "r2app_member" violates check constraint "r2app_member_age_check"
  message by Hibernate's constraint name : Age must be 0 or more
  message by the server's constraint field: (generic) Invalid input
  -- null email
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23502
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
  Detail: Failing row contains (5, null, n5, 30).
  exception:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
      org.hibernate.exception.ConstraintViolationException [getConstraintName() email, getKind() NOT_NULL]: could not execute statement [ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
        org.postgresql.util.PSQLException [SQLState 23502] [ServerErrorMessage.getConstraint() null]: ERROR: null value in column "email" of relation "r2app_member" violates not-null constraint
  message by Hibernate's constraint name : (generic) Invalid input
  message by the server's constraint field: (generic) Invalid input
== swallow: JPA, catch DataIntegrityViolationException inside @Transactional
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 23505
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  Detail: Key (email)=(m1) already exists.
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=false
    org.springframework.dao.DataIntegrityViolationException: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.hibernate.exception.ConstraintViolationException [getConstraintName() r2app_member_email_key, getKind() UNIQUE]: could not execute statement [ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : HHH000247: ErrorCode: 0, SQLState: 25P02
WARN 1 --- [           main] org.hibernate.orm.jdbc.error             : ERROR: current transaction is aborted, commands ignored until end of transaction block
  call threw:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.orm.jpa.JpaSystemException: JDBC exception executing SQL [ERROR: current transaction is aborted, commands ignored until end of transaction block] [select m1_0.id,m1_0.age,m1_0.email,m1_0.nickname from r2app_member m1_0 where m1_0.id=?]
      org.hibernate.exception.GenericJDBCException: JDBC exception executing SQL [ERROR: current transaction is aborted, commands ignored until end of transaction block] [select m1_0.id,m1_0.age,m1_0.email,m1_0.nickname from r2app_member m1_0 where m1_0.id=?]
        org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
          org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  rows with id >= 10: []
== swallow: JdbcTemplate under the JPA transaction manager
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=true
    org.springframework.dao.DuplicateKeyException: StatementCallback; SQL [INSERT INTO r2app_member (id, email) VALUES (21, 'm1')]; ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  insert after the error failed:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.jdbc.UncategorizedSQLException: StatementCallback; uncategorized SQLException for SQL [INSERT INTO r2app_member (id, email) VALUES (22, 'm22')]; SQL state [25P02]; error code [0]; ERROR: current transaction is aborted, commands ignored until end of transaction block
      org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  method returns; the proxy commits
  call returned normally
  rows with id >= 20: []
== swallow: JdbcTemplate under JdbcTransactionManager
  caught inside the transaction:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=true DuplicateKey=true
    org.springframework.dao.DuplicateKeyException: StatementCallback; SQL [INSERT INTO r2app_member (id, email) VALUES (31, 'm1')]; ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
      org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  insert after the error failed:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.jdbc.UncategorizedSQLException: StatementCallback; uncategorized SQLException for SQL [INSERT INTO r2app_member (id, email) VALUES (32, 'm32')]; SQL state [25P02]; error code [0]; ERROR: current transaction is aborted, commands ignored until end of transaction block
      org.postgresql.util.PSQLException [SQLState 25P02] [ServerErrorMessage.getConstraint() null]: ERROR: current transaction is aborted, commands ignored until end of transaction block
        org.postgresql.util.PSQLException [SQLState 23505] [ServerErrorMessage.getConstraint() null]: ERROR: duplicate key value violates unique constraint "r2app_member_email_key"
  method returns; the proxy commits
  call returned normally
  rows with id >= 30: []
== retry: REPEATABLE READ debit, JPA, JpaTransactionManager, called directly (no retry)
  attempt 1: read balance 100, version 0
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: method returns; flush and commit happen in the proxy
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: Hibernate transaction: Unable to commit against JDBC Connection; ERROR: could not serialize access due to concurrent update
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100, version 0
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: method returns; flush and commit happen in the proxy
  attempt 2: read balance 100, version 0
  attempt 2: method returns; flush and commit happen in the proxy
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=1}
== retry: REPEATABLE READ debit, JdbcTemplate, JdbcTransactionManager (Spring Boot's default for JDBC-only apps), called directly (no retry)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: UPDATE returned 1; method returns, the proxy commits
  call threw:
    Spring types: ConcurrencyFailure=true TransientDataAccess=true OptimisticLocking=false PessimisticLocking=true DataIntegrityViolation=false DuplicateKey=false
    org.springframework.dao.CannotAcquireLockException: JDBC commit; ERROR: could not serialize access due to concurrent update
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: UPDATE returned 1; method returns, the proxy commits
  attempt 2: read balance 100
  attempt 2: UPDATE returned 1; method returns, the proxy commits
  call returned normally
  attempts: 2
  final row: {owner=x+, balance=90, version=0}
== retry: REPEATABLE READ debit, JdbcTemplate, DataSourceTransactionManager, called directly (no retry)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: UPDATE returned 1; method returns, the proxy commits
  call threw:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.transaction.TransactionSystemException: JDBC commit failed
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
== retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)
  attempt 1: read balance 100
  attempt 1: another connection (autocommit=true, same physical connection as the transaction: false) changed the owner column
  attempt 1: UPDATE returned 1; method returns, the proxy commits
  call threw:
    Spring types: ConcurrencyFailure=false TransientDataAccess=false OptimisticLocking=false PessimisticLocking=false DataIntegrityViolation=false DuplicateKey=false
    org.springframework.transaction.TransactionSystemException: JDBC commit failed
      org.postgresql.util.PSQLException [SQLState 40001] [ServerErrorMessage.getConstraint() null]: ERROR: could not serialize access due to concurrent update
  attempts: 1
  final row: {owner=x+, balance=100, version=0}
```

### Startup with `ddl-auto=validate`

With Hibernate's `ddl-auto=validate`, the entities were checked against the table definitions after the migration. On TiDB, `spring.flyway.default-schema=public` was added too.

| Item | Content |
|---|---|
| Run at | PostgreSQL 17 2026-12-03 23:00:10 JST (2026-12-03T14:00:10Z) / PostgreSQL 18 2026-12-03 23:00:23 JST (2026-12-03T14:00:23Z) / TiDB 2026-12-04 05:39:56 JST (2026-12-03T20:39:56Z) |
| Reproduced on TiDB | 3 runs give the same output (apart from timestamps, startup times and stack-trace lines): `results/tidb/spring_migrate_validate_20261204-054041.txt`, `results/tidb/spring_migrate_validate_20261204-054414.txt`, `results/tidb/spring_migrate_validate_20261204-054747.txt` |
| PostgreSQL 18 vs 17 | The same apart from timestamps, startup times, stack-trace lines and the server version number (checked by script). Log: [spring_migrate_validate_20261203-230035.txt](results/pg18/spring_migrate_validate_20261203-230035.txt) |

PostgreSQL 17 ([spring_migrate_validate_20261203-230023.txt](results/pg17/spring_migrate_validate_20261203-230023.txt); timestamps, startup times and stack-trace lines are left out):

```text
reset: dropped r2app_* tables and type
INFO 1 --- [           main] pgcompat.app.App                         : Starting App v0.1.0 using Java 21.0.13.1 with PID 1 (/app/spring-jpa.jar started by root in /)
INFO 1 --- [           main] pgcompat.app.App                         : No active profile set, falling back to 1 default profile: "default"
INFO 1 --- [           main] org.flywaydb.core.FlywayExecutor         : Database: jdbc:postgresql://pgcompat-pgNN:5432/postgres (PostgreSQL N)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Schema history table "public"."r2app_flyway_history" does not exist yet
INFO 1 --- [           main] o.f.core.internal.command.DbValidate     : Successfully validated 2 migrations (execution time X)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Creating Schema History table "public"."r2app_flyway_history" with baseline ...
INFO 1 --- [           main] o.f.core.internal.command.DbBaseline     : Successfully baselined schema with version: 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Current version of schema "public": 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "1 - init"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "2 - seed"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Successfully applied 2 migrations to schema "public", now at version v2 (execution time X)
INFO 1 --- [           main] pgcompat.app.App                         : Started App
== migrate: Flyway history after startup
  1 v0 << Flyway Baseline >> BASELINE success=true
  2 v1 init SQL success=true
  3 v2 seed SQL success=true
  tasks: [{id=1, title=t1, p=high}, {id=2, title=t2, p=low}, {id=3, title=t3, p=medium}]
```

TiDB ([spring_migrate_validate_20261204-054041.txt](results/tidb/spring_migrate_validate_20261204-054041.txt); the same):

```text
reset: dropped r2app_* tables and type
INFO 1 --- [           main] pgcompat.app.App                         : Starting App v0.1.0 using Java <ip> with PID 1 (/app/spring-jpa.jar started by root in /)
INFO 1 --- [           main] pgcompat.app.App                         : No active profile set, falling back to 1 default profile: "default"
INFO 1 --- [           main] org.flywaydb.core.FlywayExecutor         : Database: jdbc:postgresql://<redacted>:5432/postgres?sslmode=verify-full&sslrootcert=/certs/ca-bundle.crt (PostgreSQL N)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Schema history table "public"."r2app_flyway_history" does not exist yet
INFO 1 --- [           main] o.f.core.internal.command.DbValidate     : Successfully validated 2 migrations (execution time X)
INFO 1 --- [           main] o.f.c.i.s.JdbcTableSchemaHistory         : Creating Schema History table "public"."r2app_flyway_history" with baseline ...
INFO 1 --- [           main] o.f.core.internal.command.DbBaseline     : Successfully baselined schema with version: 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Current version of schema "public": 0
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "1 - init"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Migrating schema "public" to version "2 - seed"
INFO 1 --- [           main] o.f.core.internal.command.DbMigrate      : Successfully applied 2 migrations to schema "public", now at version v2 (execution time X)
INFO 1 --- [           main] pgcompat.app.App                         : Started App
== migrate: Flyway history after startup
  1 v0 << Flyway Baseline >> BASELINE success=true
  2 v1 init SQL success=true
  3 v2 seed SQL success=true
  tasks: [{id=1, title=t1, p=high}, {id=2, title=t2, p=low}, {id=3, title=t3, p=medium}]
```
