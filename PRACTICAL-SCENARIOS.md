# Practical scenarios: what an application sees differently on PostgreSQL and PostgreSQL-compatible TiDB

**English** | [日本語](PRACTICAL-SCENARIOS.ja.md)

This page has the results of measuring, scenario by scenario (mostly in round 2), "in practice, things go wrong in cases like this". Each scenario has a table, a description and a two-session timeline. Part of scenario 3 and extra 3 was measured in round 3 ([ROUND3-RESULTS.md](ROUND3-RESULTS.md)), and the comparison of creation times and the workaround in extra 3 in round 4 ([ROUND4-RESULTS.md](ROUND4-RESULTS.md)) and round 6 ([ROUND6-RESULTS.md](ROUND6-RESULTS.md)).

## How to read

- Compared: PostgreSQL 17.12 and PostgreSQL 18.7 (both in local Docker) and TiDB Cloud Starter (PostgreSQL compatible, us-east-1, build `20261201-0dbe462`). In the scenarios run in round 2, PostgreSQL 17.12 and 18.7 gave the same results. The counts of the parallel experiments vary from run to run, but which statements raised errors and the check of the final values were the same. The steps of rounds 3 and 4 (`r3-queue-batch` in scenario 3, and the timestamp column and JDBC in extra 3) ran on PostgreSQL 17 and TiDB
- TiDB was run 3 times and gave the same result each time. For the parallel experiments (8 sessions × 100 times), the 3 runs were compared not by counts but by which kinds of statements raise errors and whether the final value matches the number of successes. In the first run of the parallel experiment that decrements stock in autocommit, the connection to TiDB dropped partway ([that log](results/tidb/r2_par_stock_20261203-223512.txt)), so it was run again
- The counts of the parallel experiments (scenarios 1, 13) are not numbers to compare with PostgreSQL as success or conflict rates. PostgreSQL is in local Docker and TiDB is in us-east-1, so the round-trip time of one statement differs by orders of magnitude, and so does the number of transactions that overlap in time. In the two-session logs, the median time from sending a statement that did not wait to its completion is 0.003 s on PostgreSQL 17 (763 statements) and 0.236 s on TiDB (1982 statements). What can be compared is which statement raises the error and whether the final value matches the number of successes
- The app experiments used `apps/spring-jpa` (Spring Boot 4.2.0, Hibernate 7.4.15, Flyway 12.11.0, pgJDBC 42.7.15)
- The "On PostgreSQL" and "On TiDB" rows are measured. "Impact on the business" is the app's behavior as inferred from those measurements
- Scenario numbers are fixed. Numbers 9 to 12 are not used
- Severity follows the definitions in "How to read" in [FINDINGS.md](FINDINGS.md) (S: data is silently corrupted, A: no error and a wrong result, B: an error is raised but at a different place or of a different kind, C: operations and tools, D: display)
- "Measured" in Confidence means the database's responses were measured. Behavior outside the database, such as calls to external APIs, was not run. The tables call those parts "the app's behavior"
- Workarounds were not measured unless the text says they were
- The workaround "use READ COMMITTED" is an option when READ COMMITTED meets the isolation the business needs. READ COMMITTED drops the guarantee of reading the same snapshot throughout the transaction. That the difference disappeared in these scenarios is measured, but this cannot be applied to an existing system without conditions

### Terms

| Term | Meaning |
|---|---|
| Transaction | A series of operations from BEGIN to COMMIT that succeed together or are undone together |
| Isolation level | The rule for how much of the changes of other concurrent transactions are visible. The default is READ COMMITTED on both PostgreSQL and TiDB |
| READ COMMITTED (RC) | Each statement sees the data committed at that point |
| REPEATABLE READ (RR) | Sees the data as of the first statement of the transaction (the snapshot) until the end. This is what you get with JPA's `@Transactional(isolation = REPEATABLE_READ)`, and on TiDB when SERIALIZABLE is requested (it is downgraded to RR) |
| `40001` | The error code when a concurrency conflict stops the work (serialization failure). The standard response is for the app to retry from the start |
| `FOR UPDATE` | Locks the rows read, so that other transactions cannot change them |
| `SKIP LOCKED` | Skips locked rows without waiting. Common in job queues |
| `RETURNING` | Returns the values after an UPDATE or INSERT has changed them, in the same statement |

## Summary

No. is the number in the list of candidate scenarios. "Extra" means not in that list.

| No. | Scenario | Difference from PostgreSQL | Severity | Confidence |
|---|---|---|---|---|
| Extra 3 | Storing Japan-time date-times | Yes (date-times without an offset and a timestamp column's `DEFAULT CURRENT_TIMESTAMP` are 9 hours off) | S | Measured |
| 4 | Selecting tasks with priority "medium or higher" | Yes (high is missed, without an error) | A | Measured |
| 1 | Reserving stock, then calling a payment API | Yes in RR (the failure is delayed to COMMIT). None in RC | B | Measured (no payment was called) |
| 3 | Taking jobs one at a time from a queue and processing them in a row | Yes in RR (a job another worker has finished is taken). None in RC | B | Measured (the jobs were not run) |
| 13 | Incrementing a counter such as page views with UPDATE | Yes in RR (the failure is delayed to COMMIT). None in autocommit and RC | B | Measured |
| Extra 1 | Catching `40001` at COMMIT with Spring's retry | Yes (not retried with DataSourceTransactionManager) | B | Measured |
| 5 | Returning "this email address is already registered" at sign-up | Yes (the server's constraint name field is empty) | B | Measured |
| Extra 2 | Swapping display positions with the UNIQUE constraint in place | Yes (even with DEFERRABLE, the check is not deferred to the end of the statement or to COMMIT) | B | Measured |
| 6 | A migration tool runs at app startup | Yes (Flyway does not start without a setting) | C | Measured |
| 15 | Preventing double booking of meeting rooms (EXCLUDE constraint) | Yes (CREATE TABLE is a syntax error) | C | Measured |
| 2, 7, 8, 14 | @Version, soft delete and partial UNIQUE, swallowing exceptions, row-level security | None | None | Measured |

---

## Extra 3: storing Japan-time date-times

| Item | Content |
|---|---|
| Scenario | Store Japan-time date-times without an offset, and set the creation time with a DEFAULT |
| System and goal | Store the date-time of a booking or deadline in Japan time as entered on screen (`2026-12-03 12:00`). The creation time is set by a DEFAULT in the database |
| Typical code | In psql or SQL, `SET TIME ZONE 'Asia/Tokyo';` → `INSERT INTO events (t) VALUES ('2026-12-03 12:00:00');` (`t` is timestamptz). In Java, `ps.setObject(1, LocalDateTime.of(2026, 12, 3, 12, 0))`. The creation time is `created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP` |
| On PostgreSQL | `'2026-12-03 12:00:00'` without an offset is stored as 12:00 in Tokyo, the session time zone (epoch 1796266800). A timestamp column's `DEFAULT CURRENT_TIMESTAMP` stores Tokyo time. pgJDBC passes the JVM's time zone (Asia/Tokyo) to the session, and `LocalDateTime` also becomes 12:00 in Tokyo. `setString` is rejected with `42804` (with `stringtype=unspecified` in the URL it is accepted and stored as 12:00 in Tokyo) |
| On TiDB | Input without an offset is stored as 12:00 UTC (21:00 in Tokyo, 1796299200), even with the session in Asia/Tokyo. No error. A timestamp column's `DEFAULT CURRENT_TIMESTAMP` is 540 minutes behind the current time in Tokyo (UTC time). It goes in about 9 hours earlier than a row the app wrote to the same `created_at` column with `setObject(LocalDateTime.now())` (the difference rounded to the minute is -32400 s). pgJDBC's `setObject(LocalDateTime)`, `setString` and literals in the SQL text are also 9 hours off, and setting the session to Asia/Tokyo with the URL's `options` or `SET TIME ZONE` does not change this. On a connection with `stringtype=unspecified` in the URL (session in UTC), `setString` was also 9 hours off. Input with an offset such as `'2026-12-03 12:00:00+09'`, `setTimestamp`, `setObject(OffsetDateTime)`, and the round trip of writing a `LocalDateTime` to a timestamp column and reading it back are not shifted |
| Impact on the business | Booking and deadline times are stored 9 hours later, and no error shows it. Creation times go in 9 hours earlier. When rows the app wrote with `LocalDateTime` and rows that took the DEFAULT are mixed in the same `created_at` column, the column holds times on different bases (measured: the DEFAULT rows are about 9 hours earlier, and the difference rounded to the minute is -32400 s). A search in the same session with `WHERE t = '2026-12-03 12:00:00'` finds the shifted row, and not the row written correctly with an offset (measured) |
| Severity | S (the stored time is silently 9 hours off) |
| Workaround | Pass date-times with an offset (`'2026-12-03 12:00:00+09'`, `setObject(OffsetDateTime)`, `setTimestamp`; each was stored correctly on TiDB, measured). Make the creation time's DEFAULT `DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')`. It stored Tokyo time on both TiDB and PostgreSQL 17 with each of the three pgJDBC connections (plain, the URL's `options`, `SET TIME ZONE` after connecting), with the JVM in Asia/Tokyo and in UTC, and in psql sessions in UTC and in Asia/Tokyo (measured). If something relies on the session time zone (such as `DEFAULT LOCALTIMESTAMP`), send `SET TIME ZONE 'Asia/Tokyo'` after connecting. With the JVM in Asia/Tokyo and in UTC, this was the only connection where both databases had the same TimeZone, and `DEFAULT LOCALTIMESTAMP` stored Tokyo time on both (measured). With the URL's `options` and the JVM in UTC, the session was UTC on PostgreSQL and Asia/Tokyo on TiDB, so the two databases did not match (No. 7). Writing `setObject(LocalDateTime.now())` from the app also kept the Tokyo time in a timestamp column (measured). Setting the session TimeZone to Asia/Tokyo does not fix the shift of input without an offset or of `DEFAULT CURRENT_TIMESTAMP` (measured) |
| Confidence | Measured (psql and pgJDBC). In the impact on the business, how it looks on screens and in other systems is inferred from the app's behavior |
| Evidence | psql: `r2_probe_tz` ([PostgreSQL 17](results/pg17/r2_probe_tz_20261204-054605.txt), [TiDB](results/tidb/r2_probe_tz_20261204-054619.txt)), `r3_ts_psql` ([PostgreSQL 17](results/pg17/r3_ts_psql_20261204-104527.txt), [TiDB](results/tidb/r3_ts_psql_20261204-104722.txt)). `r4_ts_psql` ([PostgreSQL 17](results/pg17/r4_ts_psql_20261204-190245.txt), [TiDB](results/tidb/r4_ts_psql_20261204-190459.txt)). pgJDBC: `R3TzJdbc` ([PostgreSQL 17](results/pg17/r3_tz_jdbc_20261204-104510.txt), [TiDB](results/tidb/r3_tz_jdbc_20261204-104618.txt)), `R4TzDefaults` ([PostgreSQL 17](results/pg17/r4_tz_jdbc_20261204-190231.txt), [TiDB](results/tidb/r4_tz_jdbc_20261204-190354.txt)), `R4TzDefaults` with the JVM in UTC ([PostgreSQL 17](results/pg17/r6_r4_tz_jdbc_utc_20261207-125432.txt), [TiDB](results/tidb/r6_r4_tz_jdbc_utc_20261207-125753.txt), [ROUND6-RESULTS.md](ROUND6-RESULTS.md)). No. 2, 7, 45 and 46 in FINDINGS.md |

A business app that runs on Japan time stores the date-time of a booking without an offset, as in `'2026-12-03 12:00:00'`. The main evidence comes from runs in psql alone. After `SET TIME ZONE 'Asia/Tokyo'`, a value inserted into a timestamptz column was stored by PostgreSQL as 12:00 in Tokyo, and by TiDB as 12:00 UTC, which is 21:00 in Tokyo. No error is raised. When a timestamp column in the same table got the creation time from `DEFAULT CURRENT_TIMESTAMP`, PostgreSQL stored Tokyo time and TiDB stored UTC time, 9 hours earlier.

As an effect that shows up on migration, Java apps are shifted the same way. With pgJDBC, a `LocalDateTime` passed to a timestamptz column is 9 hours off, and setting the session to Tokyo with the URL's `options` or `SET TIME ZONE` did not fix it. Passing a `LocalDateTime` to a timestamptz column can be questioned as a type choice on the app side. Still, PostgreSQL stored it as Tokyo time, so the shift starts as soon as the app moves. The combination of a timestamp column and `LocalDateTime` was not shifted on a write and read round trip. When rows the app wrote with `LocalDateTime` and rows that took the DEFAULT are put side by side in the same `created_at` column, only the DEFAULT rows are 9 hours earlier. With the creation time's DEFAULT set to `now() AT TIME ZONE 'Asia/Tokyo'`, TiDB also stored the Tokyo time.

Timeline (psql, in one session):

| Step | Statement | PostgreSQL | TiDB |
|---|---|---|---|
| 1 | `SET TIME ZONE 'Asia/Tokyo';` | `SET` | `SET` |
| 2 | Insert `'2026-12-03 12:00:00'` into the timestamptz column | 12:00 in Tokyo (1796266800) | 21:00 in Tokyo (1796299200) |
| 3 | Insert `'2026-12-03 12:00:00+09'` into the same column | 12:00 in Tokyo | 12:00 in Tokyo |
| 4 | Search with `WHERE t = '2026-12-03 12:00:00'` | The rows of 2 and 3 | Only the row of 2 |
| 5 | Insert a row into the timestamp column with `DEFAULT CURRENT_TIMESTAMP`, and compare it with the current time in Tokyo | 0 minutes apart | 540 minutes behind |
| 6 | Compare the same row's `DEFAULT (now() AT TIME ZONE 'Asia/Tokyo')` column with the current time in Tokyo | 0 minutes apart | 0 minutes apart |

Steps 1 to 4 are from `r2_probe_tz`, 5 from `r3_ts_psql` and `r4_ts_psql`, and 6 from `r4_ts_psql`.

---

## Scenario 4: selecting tasks with priority "medium or higher"

| Item | Content |
|---|---|
| Scenario | Use the tasks with priority "medium" or higher for a list or notifications |
| System and goal | In task management, the priority is an ENUM type (declared in the order `low`, `medium`, `high`). The goal is to pick out "medium or higher" and send notifications |
| Typical code | `CREATE TYPE priority AS ENUM ('low', 'medium', 'high');` → `SELECT ... FROM tasks WHERE priority >= 'medium';`, `ORDER BY priority DESC`, `max(priority)` |
| On PostgreSQL | Compares in the declared order. `>= 'medium'` returns high and medium. Descending order is high, medium, low. The maximum is high |
| On TiDB | Compares in the order of the label text (high < low < medium). `>= 'medium'` returns only medium. Descending order is medium, low, high. The maximum is medium. None of these raises an error |
| Impact on the business | The highest-priority tasks silently drop out of notifications and lists. On a "highest priority first" screen, high comes last |
| Severity | A (no error, and the app goes on with a wrong result) |
| Workaround | Do not rely on comparing or sorting ENUM values. Keep an integer column for the order, or list the values, as in `WHERE priority IN ('medium', 'high')` |
| Confidence | Measured |
| Evidence | The `enum` scenario of the Spring app ([PostgreSQL 17](results/pg17/spring_all_20261203-222702.txt), [TiDB](results/tidb/spring_all_defaultschema_20261203-222146.txt)), Case 2 of round 1 ([TiDB](results/tidb/case2_enum_20261203-171601.txt)) |

Task priority is an ENUM type, declared in the order low, medium, high, and "medium or higher" is picked out with `WHERE priority >= 'medium'`. PostgreSQL compares ENUMs in the declared order, so medium and high are returned. TiDB compares in the order of the label text (high < low < medium), so only medium is returned and high is missed. No error is raised. Sorting and the maximum also follow the text order. Descending priority was medium, low, high, and the maximum was medium. The highest-priority tasks silently drop out of notifications and list screens. The official Limits and Constraints page says that comparison and sorting follow the label text (the compatibility page has only one sentence, on the sort order). It does not name maximum and minimum (`max`, `min`).

Timeline (in one session; one task each of high, low and medium):

| Step | App | PostgreSQL | TiDB |
|---|---|---|---|
| 1 | Flyway runs `CREATE TYPE r2app_priority AS ENUM ('low', 'medium', 'high')` and inserts 3 tasks | Succeeds | Succeeds (needs the setting in scenario 6 below) |
| 2 | `WHERE priority >= 'medium'` | t1 high, t3 medium | t3 medium |
| 3 | `ORDER BY priority DESC` | high, medium, low | medium, low, high |
| 4 | `max(priority)` | high | medium |

---

## Scenario 1: reserving stock, then calling a payment API

| Item | Content |
|---|---|
| Scenario | Reserve stock, then take payment |
| System and goal | On an e-commerce site, two people buy the last item at the same time. Only the one who decremented the stock should go on to payment |
| Typical code | `BEGIN ISOLATION LEVEL REPEATABLE READ;` → `UPDATE items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;` → if 1 row was updated, call the payment API → `COMMIT;` |
| On PostgreSQL | B's UPDATE waits for A's COMMIT, then fails with `40001`. B does not go on to payment |
| On TiDB | B's UPDATE waits for A's COMMIT, then returns `UPDATE 1` and stock `0`. B's later SELECT also returns stock 0. `40001` comes only at B's COMMIT. The final stock is 0, not negative. When the stock is first read with `SELECT ... FOR UPDATE`, B's FOR UPDATE waits for A's COMMIT and then returns the value from before A changed it (`r2-mr-returning`) |
| Impact on the business | B's app decides it has the item and calls the payment API. The failed COMMIT does not cancel the payment, so a charge remains for an order with no item, and refund or cancellation handling is needed. Calling an external API before COMMIT is not safe on PostgreSQL either. COMMIT can fail there too, because of deferred constraints, SERIALIZABLE conflicts, network failures and so on. In these steps PostgreSQL only happened to stop at the UPDATE. Moving to TiDB makes this existing design problem more likely to show |
| Severity | B (the data in the database is not corrupted. `40001` comes at COMMIT, not at the UPDATE). Where a process has a side effect outside the database between reading the old value and failing at COMMIT, treat this as A. On PostgreSQL in REPEATABLE READ, `40001` comes at the UPDATE that reduces the stock, so a payment API call placed after that statement is stopped before it runs |
| Workaround | If READ COMMITTED meets the isolation the business needs, use READ COMMITTED (see the RC results below; that the difference disappears in this scenario is measured). The guarantee of reading the same snapshot within the transaction is lost, so this cannot be applied to an existing system without conditions (see "How to read"). Also retry on `40001` at COMMIT. Moving the payment after COMMIT is not enough on its own, as a failed payment then leaves stock reserved but not paid for. As a general design, combine Transactional Outbox (write the request to the external system to a table in the same transaction, and have another process send it after COMMIT), idempotency keys (sending the payment for the same order twice charges only once) and compensating transactions (return the stock if the payment fails). These three are general advice and were not measured |
| Confidence | Measured (the database's responses). The payment API was not called |
| Evidence | `r2-stock` (UPDATE at the same time), `r2-stock-read` (B's UPDATE after A's COMMIT). Logs: [PostgreSQL 17](results/pg17/r2-stock_RR_run1_20261203-182701.txt), [TiDB](results/tidb/r2-stock_RR_run1_20261203-185710.txt), [TiDB, after A's COMMIT](results/tidb/r2-stock-read_RR_run1_20261203-185843.txt), [TiDB in RC](results/tidb/r2-stock_RC_run1_20261203-185758.txt), [TiDB with FOR UPDATE](results/tidb/r2-mr-returning_RR_run1_20261203-183025.txt) |

Two people buy the last item at the same time. The stock is decremented with an UPDATE conditioned on `qty > 0`, and the app goes on to payment if 1 row was updated. This is a common way to write it. In REPEATABLE READ, PostgreSQL fails B's later UPDATE with `40001` on the spot, and B does not go on to payment. On TiDB, B's UPDATE reports 1 row updated, and the stock returned by RETURNING is 0. B's app decides it has the item and calls the payment API, and `40001` comes only at the later COMMIT. The stock in the database stays at 0 and does not go negative. But the payment made outside the database is not cancelled. In READ COMMITTED (the default on both), B waited for A's COMMIT and then got 0 rows updated, the same as PostgreSQL.

Calling an external API before COMMIT is not safe on PostgreSQL either, because COMMIT can fail there too. In these steps PostgreSQL only happened to stop it at the UPDATE. After a move to TiDB, the problem is more likely to show in common REPEATABLE READ code.

Timeline (REPEATABLE READ, stock starts at 1):

| Step | Session A | Session B | PostgreSQL | TiDB |
|---|---|---|---|---|
| 1 | `BEGIN ISOLATION LEVEL REPEATABLE READ;` | | | |
| 2 | | `BEGIN ISOLATION LEVEL REPEATABLE READ;` | | |
| 3 | `UPDATE ... WHERE id = 1 AND qty > 0 RETURNING qty;` | | `0`, `UPDATE 1` | Same |
| 4 | | The same UPDATE | Waits for A | Waits for A |
| 5 | `COMMIT;` | | `COMMIT` | `COMMIT` |
| 6 | | (the wait ends) | `ERROR: 40001` | `0`, `UPDATE 1` |
| 7 | | Calls the payment API (the app's behavior) | Not called | Called |
| 8 | | `SELECT qty ...` | `25P02` (the transaction has already failed) | `0` |
| 9 | | `COMMIT;` | (sends ROLLBACK) | `ERROR: 40001` |
| 10 | Checks the stock | | `0` | `0` |

Parallel runs (8 sessions, 100 times each, competing for 400 items of stock; REPEATABLE READ):

| | PostgreSQL 17 | PostgreSQL 18 | TiDB run 1 | TiDB run 2 | TiDB run 3 |
|---|---|---|---|---|---|
| `40001` at the UPDATE | 685 | 671 | 0 | 0 | 0 |
| `40001` at COMMIT after the UPDATE returned `UPDATE 1` | 0 | 0 | 623 | 600 | 648 |
| Reserved (both UPDATE 1 and COMMIT succeeded) | 115 | 129 | 177 | 200 | 152 |
| Final stock (does it equal 400 − reserved?) | 285 (yes) | 271 (yes) | 223 (yes) | 200 (yes) | 248 (yes) |

The counts in this table are not numbers to compare with PostgreSQL as success or conflict rates (the round-trip time of one statement differs by orders of magnitude, so the number of transactions that overlap in time differs; see "How to read"). What can be compared is whether `40001` comes at the UPDATE or at COMMIT, and whether the final stock matches the number reserved.

For code that calls the payment API after the UPDATE, TiDB's 600 to 648 are the number of times it would go on to payment without having reserved stock (the app's behavior; no payment was called). On PostgreSQL, every attempt that did not reserve stock stopped at the UPDATE. In READ COMMITTED, on PostgreSQL 17 and 18 and in each of the 3 TiDB runs, 400 attempts reserved stock and 400 found it sold out (`UPDATE 0`), with no errors. Logs: [PostgreSQL 17](results/pg17/r2_par_stock-rr_20261203-215850.txt), [PostgreSQL 18](results/pg18/r2_par_stock-rr_20261203-215933.txt), TiDB [run 1](results/tidb/r2_par_stock-rr_20261203-224016.txt), [run 2](results/tidb/r2_par_stock-rr_20261203-230404.txt), [run 3](results/tidb/r2_par_stock-rr_20261203-231937.txt), TiDB in RC [run 1](results/tidb/r2_par_stock-rc_20261203-223722.txt), [run 2](results/tidb/r2_par_stock-rc_20261203-230108.txt), [run 3](results/tidb/r2_par_stock-rc_20261203-231642.txt).

---

## Scenario 3: taking jobs one at a time from a queue and processing them in a row

| Item | Content |
|---|---|
| Scenario | Take jobs one at a time from a job queue and process them in a row in one transaction |
| System and goal | Jobs such as sending email or converting images are queued in a table, and several workers take them one at a time. To save round trips, a worker takes the next job after finishing one, within one transaction. No job should be processed twice |
| Typical code | `BEGIN ISOLATION LEVEL REPEATABLE READ;` → `SELECT id FROM jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;` → process the job → `UPDATE jobs SET status = 'done' WHERE id = ...;` → take the next one with the same SELECT → … → `COMMIT;` |
| On PostgreSQL | In REPEATABLE READ, while worker B processes job 1, worker A takes job 2, finishes it and commits. When B then goes for a second job, that statement fails with `40001` |
| On TiDB | With the same steps, B's second take returns job 2, which A has finished. `40001` comes at B's COMMIT. In READ COMMITTED, B's second job is job 3 on both, and the COMMIT succeeds |
| Impact on the business | If B goes on to process job 2, work that leaves effects outside the database, such as sending email, runs twice, once by A and once by B (the app's behavior; the jobs were not run). That B's failed COMMIT undoes job 1's `done` is the same on PostgreSQL |
| Severity | B (only for REPEATABLE READ workers. The job states in the database are not corrupted. `40001` comes at COMMIT). Where a process has a side effect outside the database between reading the old value and failing at COMMIT, treat this as A. On PostgreSQL in REPEATABLE READ, `40001` comes at the statement that takes the second job, so a side effect placed after that statement is stopped before it runs |
| Workaround | If READ COMMITTED is enough for the worker, run it in READ COMMITTED (RC showed no difference; measured). The guarantee of reading the same snapshot within the transaction is lost, so check that the processing of the second and later jobs does not assume the data as of the first one (see "How to read"). Use a short transaction per job. Make external work safe to run twice. In RR on TiDB, the updated row count of `UPDATE ... WHERE status = 'new'` cannot be trusted until COMMIT either, because a conditional UPDATE decides on the value from before a change committed elsewhere and returns `UPDATE 1` ([TiDB's `r2-version`](results/tidb/r2-version_RR_run1_20261203-185954.txt)) |
| Confidence | Measured (the database's responses). The jobs were not run |
| Evidence | `r3-queue-batch` (round 3; [PostgreSQL 17, RR](results/pg17/r3-queue-batch_RR_run1_20261204-104534.txt), [TiDB, RR](results/tidb/r3-queue-batch_RR_run1_20261204-104755.txt), [PostgreSQL 17, RC](results/pg17/r3-queue-batch_RC_run1_20261204-104543.txt), [TiDB, RC](results/tidb/r3-queue-batch_RC_run1_20261204-104825.txt)). Round 2's `r2-queue-stale` (B reads the number of remaining jobs before taking one; [PostgreSQL 17, RR](results/pg17/r2-queue-stale_RR_run1_20261203-182803.txt), [TiDB, RR](results/tidb/r2-queue-stale_RR_run1_20261203-190530.txt), [TiDB, RC](results/tidb/r2-queue-stale_RC_run1_20261203-190603.txt)) and `r2-queue` (taking at the same time; [TiDB, RR](results/tidb/r2-queue_RR_run1_20261203-190415.txt)) |

Job queues commonly use `FOR UPDATE SKIP LOCKED` to take, one at a time, jobs that other workers have not taken. The difference here applies only when the workers run in REPEATABLE READ. In READ COMMITTED (the default on both), TiDB behaved as PostgreSQL did.

Say a REPEATABLE READ worker B processes jobs in a row in one transaction. While B processes job 1, worker A takes job 2, finishes it and commits. When B finishes job 1 and goes for the next, PostgreSQL returns `40001` at that statement. TiDB returns job 2 to B, because job 2 is `new` in the data as of the start of B's transaction. If B processes it, work that leaves effects outside the database, such as sending email, runs twice. B's later COMMIT then fails with `40001`.

When two workers each take one job at the same time, both isolation levels behaved as on PostgreSQL. Steps in which B reads the number of remaining jobs before taking one (`r2-queue-stale`) showed the same difference.

Timeline (REPEATABLE READ, jobs 1 to 3 are `new`):

| Step | Worker A | Worker B | PostgreSQL | TiDB |
|---|---|---|---|---|
| 1 | | `BEGIN ISOLATION LEVEL REPEATABLE READ;` | | |
| 2 | | `SELECT id ... FOR UPDATE SKIP LOCKED;` | `1` | `1` |
| 3 | `BEGIN ISOLATION LEVEL REPEATABLE READ;` | | | |
| 4 | `SELECT id ... FOR UPDATE SKIP LOCKED;` | | `2` | `2` |
| 5 | `UPDATE r2_jobs SET status = 'done' WHERE id = 2;` | | `UPDATE 1` | `UPDATE 1` |
| 6 | `COMMIT;` | | `COMMIT` | `COMMIT` |
| 7 | | `UPDATE r2_jobs SET status = 'done' WHERE id = 1;` | `UPDATE 1` | `UPDATE 1` |
| 8 | | `SELECT id ... FOR UPDATE SKIP LOCKED;` (second job) | `ERROR: 40001` | `2` (the job A finished) |
| 9 | | `COMMIT;` | (sends ROLLBACK) | `ERROR: 40001` |
| 10 | Checks the states | | 1 `new`, 2 `done`, 3 `new` | Same |

In READ COMMITTED, step 8 returned job 3 on both, and the COMMIT succeeded.

---

## Scenario 13: incrementing a counter such as page views with UPDATE

| Item | Content |
|---|---|
| Scenario | Many users increment the counter in the same row by 1 at the same time |
| System and goal | Page views, likes, the number of times points were given and so on. Every increment should be counted |
| Typical code | Send `UPDATE counters SET n = n + 1 WHERE id = 1;` in autocommit. Or, inside `@Transactional`, read the current value and then send the same UPDATE |
| On PostgreSQL | With 8 sessions × 100 times, autocommit and READ COMMITTED succeeded all 800 times, and the final value is 800. In REPEATABLE READ (BEGIN, SELECT, UPDATE, COMMIT), 690 attempts on PostgreSQL 17 and 692 on 18 failed at the UPDATE with `40001`. The final values match the numbers of successes (110, 108) |
| On TiDB | Autocommit and READ COMMITTED succeeded 800 times in each of the 3 runs, and the final value is 800. In REPEATABLE READ, 548, 684 and 678 attempts in the 3 runs got `UPDATE 1` from the UPDATE and then `40001` at COMMIT. The final values match the numbers of successes (252, 116, 122) |
| Impact on the business | Counters written with autocommit or READ COMMITTED work as they are. In REPEATABLE READ, the conflicting attempts fail on both and must be retried. On TiDB the UPDATE reports success, so code written after the UPDATE (logging, notifications and so on) also runs for the attempts that will fail (the app's behavior). Whether the retry mechanism catches the COMMIT failure depends on the transaction manager, as in extra 1 |
| Severity | B (REPEATABLE READ only. `40001` comes at COMMIT) |
| Workaround | Update the counter in one statement, `n = n + 1`, in autocommit or READ COMMITTED (both succeeded all 800 times on TiDB too; measured). If other work in the same transaction assumes the REPEATABLE READ snapshot, switching to READ COMMITTED drops that guarantee. In that case, check whether the counter update alone can be split into a separate short transaction or autocommit (see "How to read"; splitting it was not measured) |
| Confidence | Measured |
| Evidence | Parallel experiments. Autocommit ([PostgreSQL 17](results/pg17/r2_par_counter_20261203-215819.txt), TiDB [run 1](results/tidb/r2_par_counter_20261203-220037.txt), [run 2](results/tidb/r2_par_counter_20261203-224933.txt), [run 3](results/tidb/r2_par_counter_20261203-230510.txt)), READ COMMITTED ([PostgreSQL 17](results/pg17/r2_par_counter-rc_20261203-215824.txt), TiDB [run 1](results/tidb/r2_par_counter-rc_20261203-220528.txt), [run 2](results/tidb/r2_par_counter-rc_20261203-225231.txt), [run 3](results/tidb/r2_par_counter-rc_20261203-230807.txt)), REPEATABLE READ ([PostgreSQL 17](results/pg17/r2_par_counter-rr_20261203-215829.txt), [PostgreSQL 18](results/pg18/r2_par_counter-rr_20261203-215912.txt), TiDB [run 1](results/tidb/r2_par_counter-rr_20261203-221008.txt), [run 2](results/tidb/r2_par_counter-rr_20261203-225526.txt), [run 3](results/tidb/r2_par_counter-rr_20261203-231102.txt)), writing back a value that was read ([PostgreSQL 17](results/pg17/r2_par_lost-update_20261203-215835.txt), TiDB [run 1](results/tidb/r2_par_lost-update_20261203-223429.txt), [run 2](results/tidb/r2_par_lost-update_20261203-225828.txt), [run 3](results/tidb/r2_par_lost-update_20261203-231403.txt)) |

Eight sessions each incremented a page-view counter 100 times at the same time with `n = n + 1`. In autocommit and READ COMMITTED, all 800 succeeded on both, and the final value was 800. In REPEATABLE READ, the conflicting attempts failed with `40001` on both, and the final value matched the number of successes. What differs is where the failure comes. PostgreSQL fails at the UPDATE, and TiDB at COMMIT after the UPDATE returned `UPDATE 1`. On TiDB, code written after the UPDATE also runs for the attempts that will fail. Adding 1 to a value that was read and writing it back lost updates on both in READ COMMITTED (700 on PostgreSQL 17, and 680, 686 and 685 in the 3 TiDB runs). This happens on PostgreSQL too, so it is not a difference. The counts are not numbers to compare with PostgreSQL as success or conflict rates (see "How to read"). What can be compared is which statement raises `40001` and whether the final value matches the number of successes.

Timeline (REPEATABLE READ; the counter starts at 0):

| Step | Session A | Session B | PostgreSQL | TiDB |
|---|---|---|---|---|
| 1 | `BEGIN ISOLATION LEVEL REPEATABLE READ;`, `SELECT n ...` | `BEGIN ISOLATION LEVEL REPEATABLE READ;`, `SELECT n ...` | | |
| 2 | `UPDATE counters SET n = n + 1 WHERE id = 1;` | | `UPDATE 1` | `UPDATE 1` |
| 3 | | The same UPDATE | Waits for A | Waits for A |
| 4 | `COMMIT;` | | `COMMIT` | `COMMIT` |
| 5 | | (the wait ends) | `ERROR: 40001` | `UPDATE 1` |
| 6 | | `COMMIT;` | (sends ROLLBACK) | `ERROR: 40001` |
| 7 | Checks the counter | | `1` | `1` |

The logs of the parallel experiments record only the count of each kind of result. This table lays out the kinds in the logs (on PostgreSQL "`40001` at the UPDATE", on TiDB "`40001` at COMMIT after `UPDATE 1`") as one conflict. The order of events, where B waits for A and after the wait PostgreSQL returns `40001` and TiDB returns `UPDATE 1`, was confirmed in the two-session experiment of scenario 1 (`r2-stock`; it has no first SELECT, and the UPDATE has the condition `qty > 0`). The counter itself was not run as a two-session experiment.

---

## Extra 1: catching `40001` at COMMIT with Spring's retry

| Item | Content |
|---|---|
| Scenario | Retry with Spring's `@Retryable` when a concurrent update conflicts |
| System and goal | Debit an account or point balance in REPEATABLE READ. A conflict with another update returns `40001`, so the whole method should be retried automatically |
| Typical code | A `@Transactional(isolation = REPEATABLE_READ)` method reads the balance and runs `UPDATE ... SET balance = balance - 10`. Around it, `@Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)`. Spring's `ConcurrencyFailureException` is the parent class of the exceptions for concurrency conflicts. The `@Retryable` is `org.springframework.resilience.annotation.Retryable` from Spring Framework 7.1.0 (the version in Spring Boot 4.2.0), not the annotation of the same name in the older Spring Retry library (`org.springframework.retry`). Spring Retry was not tried |
| On PostgreSQL | `40001` at the UPDATE after another connection changed the same row and committed. With each of JPA, JdbcTransactionManager and DataSourceTransactionManager, `CannotAcquireLockException` (a kind of `ConcurrencyFailureException`) arrived, and the second attempt succeeded |
| On TiDB | The UPDATE returns `UPDATE 1`, and `40001` comes at COMMIT. With JPA (`Hibernate transaction: Unable to commit against JDBC Connection`) and JdbcTransactionManager (`JDBC commit`) it was translated into `CannotAcquireLockException`, and the second attempt succeeded. With DataSourceTransactionManager it became `TransactionSystemException: JDBC commit failed`, which is not a `ConcurrencyFailureException`, so it was not retried and the call failed |
| Impact on the business | A debit that PostgreSQL retried automatically ends on an error screen on TiDB. Existing apps that register DataSourceTransactionManager by hand are affected. With JdbcTemplate, code written after the UPDATE runs on TiDB before the COMMIT fails (on PostgreSQL it stops at the UPDATE). JPA sends the UPDATE at COMMIT, so on this point both are the same |
| Severity | B (an error is raised, but at a different place and with a different exception type, which takes it out of the retry) |
| Workaround | Apps that use only JDBC should use the JdbcTransactionManager that Spring Boot creates automatically (Spring Boot 4.2.0 creates it when there is no transaction manager bean). If you register one by hand, make it `JdbcTransactionManager`. Decide whether to retry by the cause's SQLSTATE `40001`, not by the exception type |
| Confidence | Measured. Of the workarounds, that JdbcTransactionManager retries is measured. Deciding by SQLSTATE was not measured. The Spring Retry library was not used. What was measured is Spring Framework's own retry feature |
| Evidence | The `retry` scenario of the Spring app ([PostgreSQL 17](results/pg17/spring_all_20261203-222702.txt), [TiDB](results/tidb/spring_all_defaultschema_20261203-222146.txt)), disassembly of Spring Boot's autoconfiguration ([javap](results/tools/spring-boot-jdbc-4.2.0_txmanager_javap.txt)) |

A method that debits a balance in REPEATABLE READ has `@Retryable(includes = ConcurrencyFailureException.class)`, so that it retries automatically on a conflict. Partway through the first attempt, another connection updates the same row and commits. PostgreSQL returns `40001` at the UPDATE. With each of the three transaction managers, `CannotAcquireLockException` arrived and the second attempt succeeded. TiDB returns `40001` at COMMIT. JPA and JdbcTransactionManager translate the COMMIT failure into the same exception, and the method was retried. With DataSourceTransactionManager it became `TransactionSystemException`, was not retried, and the call failed.

Timeline (REPEATABLE READ, DataSourceTransactionManager, balance starts at 100):

| Step | App's connection (the method with retry) | Another connection (autocommit) | PostgreSQL | TiDB |
|---|---|---|---|---|
| 1 | BEGIN, `SELECT balance` | | `100` | `100` |
| 2 | | `UPDATE r2app_account SET owner = owner \|\| '+'` | Succeeds | Succeeds |
| 3 | `UPDATE ... SET balance = balance - 10` | | `40001` (`CannotAcquireLockException`) | `UPDATE 1` |
| 4 | The method returns, COMMIT | | (already failed at 3) | `40001` (`TransactionSystemException`) |
| 5 | `@Retryable` decides | | Retries. The second attempt succeeds, balance 90 | Does not retry. The call fails, balance 100 |

---

<a id="scenario-5"></a>
## Scenario 5: returning "this email address is already registered" at sign-up

| Item | Content |
|---|---|
| Scenario | Choose the message shown on screen by the name of the violated constraint |
| System and goal | At member sign-up, return separate messages for a duplicate email address, a duplicate nickname and a negative age |
| Typical code | Catch `DataIntegrityViolationException` from `saveAndFlush` and look up the message by constraint name (`r2app_member_email_key` and so on). The constraint name comes from Hibernate's `ConstraintViolationException.getConstraintName()` or from pgJDBC's `PSQLException.getServerErrorMessage().getConstraint()` |
| On PostgreSQL | Both ways gave the constraint name, and each constraint got its own message |
| On TiDB | Hibernate's `getConstraintName()` returned the same name as on PostgreSQL. pgJDBC's `getConstraint()` returned `null`, and every violation got the generic message. The SQLSTATE and the message text are the same as on PostgreSQL |
| Impact on the business | Code that reads the server's error field can only tell the user that the input is not valid. The user is not told which field to fix |
| Severity | B (an error is raised. The content of the error fields differs) |
| Workaround | Branch on SQLSTATE first (`23505`, `23514` and so on), and where a per-constraint message is needed, get the name with Hibernate's `getConstraintName()` (the name was available on TiDB too; measured). Find the places that read pgJDBC's server field (`getConstraint()`). Taking the constraint name from the message text is fragile, because the wording depends on the server's language setting. This was not measured. On TiDB the server field is empty, so Hibernate probably takes the name from the message text. This was not checked in an environment with a different language setting |
| Confidence | Measured |
| Evidence | The `constraint` scenario of the Spring app ([PostgreSQL 17](results/pg17/spring_all_20261203-222702.txt), [TiDB](results/tidb/spring_all_defaultschema_20261203-222146.txt)), all error fields ([TiDB](results/tidb/errfields_20261203-182028.txt)) |

At member sign-up, the message depends on the name of the violated constraint: "this email address is already registered" for a duplicate email address, and "this nickname is taken" for a duplicate nickname. There are two ways to get the constraint name, and they gave different results. Hibernate's `getConstraintName()` returned the same name on TiDB as on PostgreSQL. TiDB's server field is empty, so Hibernate probably takes the name from the message text. Code that reads the server field with pgJDBC's `getServerErrorMessage().getConstraint()` got `null` from TiDB, and every violation got the generic message. For NOT NULL violations, the server field is `null` on PostgreSQL too, and both gave the generic message.

Timeline (in one session; member m1 / n1 is already registered):

| Step | App | PostgreSQL | TiDB |
|---|---|---|---|
| 1 | Sign up with email m1 | `23505`, constraint name in the text. `getConstraint()` is `r2app_member_email_key` | `23505`, constraint name in the text. `getConstraint()` is `null` |
| 2 | Choose the message (Hibernate's name) | "already registered" | "already registered" |
| 3 | Choose the message (server field) | "already registered" | The generic message |
| 4 | Sign up with nickname n1, and with age -1 (separately) | Each message | Each message with Hibernate's name, the generic message with the server field |

---

## Extra 2: swapping display positions with the UNIQUE constraint in place

| Item | Content |
|---|---|
| Scenario | Swap the positions of two rows while the position column keeps its UNIQUE |
| System and goal | The display order of menus or categories is in a `pos` column, with UNIQUE to prevent duplicates. A drag operation should swap two positions |
| Typical code | `pos INT UNIQUE DEFERRABLE INITIALLY IMMEDIATE` and `UPDATE items SET pos = 3 - pos;`. Or `INITIALLY DEFERRED` and two UPDATEs, one per row, in one transaction |
| On PostgreSQL | A DEFERRABLE UNIQUE is checked all at once at the end of the statement (INITIALLY IMMEDIATE) or at COMMIT (INITIALLY DEFERRED). Both swaps succeeded |
| On TiDB | DEFERRABLE is accepted, but the check was not deferred to the end of the statement or to COMMIT. In both the one-statement swap and the two-statement swap, the first UPDATE fails with `23505`, and the data stays as it was before the swap |
| Impact on the business | The reorder operation fails with an error. The data stays as it was before the swap |
| Severity | B (an operation that succeeds on PostgreSQL fails. The error comes at a different place) |
| Workaround | Keep the UNIQUE and swap through a temporary value that does not collide with other rows, in the same transaction (for example, set row 1 to a temporary value, row 2 to 1, and then row 1 to 2). If a negative number is used as the temporary value, check that `pos` has no CHECK constraint (such as `pos > 0`) and that the value does not collide with existing data. If other processes reorder the same list at the same time, consider serializing them. These steps were not measured. Dropping the UNIQUE and checking for duplicates in the app is not a workaround, because two concurrent transactions can both decide there is no duplicate and write the same value |
| Confidence | Measured (constraint behavior). The workaround was not measured |
| Evidence | Part 5 of `r2_ddl.sql` ([PostgreSQL 17](results/pg17/r2_ddl_20261203-183541.txt), [TiDB](results/tidb/r2_ddl_20261203-215402.txt)) |

The display order of a menu is in a `pos` column, UNIQUE prevents duplicates, and two rows swap their positions. On PostgreSQL, a UNIQUE with DEFERRABLE is checked all at once at the end of the statement (INITIALLY IMMEDIATE) or at COMMIT (INITIALLY DEFERRED). So both a single `UPDATE ... SET pos = 3 - pos` and a swap split into two statements succeed. TiDB accepts DEFERRABLE but did not defer the check to the end of the statement or to COMMIT. In both the one-statement and the two-statement swap, the first UPDATE fails with `23505`, and the data stays as it was. Whether TiDB checks row by row internally cannot be decided from outside. With a UNIQUE without DEFERRABLE, PostgreSQL also fails the one-statement swap with `23505`, so the two behave the same there.

Timeline (in one session; `INITIALLY DEFERRED`, row 1 has pos 1, row 2 has pos 2):

| Step | App | PostgreSQL | TiDB |
|---|---|---|---|
| 1 | `BEGIN;` | | |
| 2 | `UPDATE r2_pos_dd SET pos = 2 WHERE id = 1;` | `UPDATE 1` (the check waits until COMMIT) | `23505` |
| 3 | `UPDATE r2_pos_dd SET pos = 1 WHERE id = 2;` | `UPDATE 1` | `25P02` (the transaction has already failed) |
| 4 | `COMMIT;` | `COMMIT`. Row 1 is 2, row 2 is 1 | `ROLLBACK`. Row 1 stays 1, row 2 stays 2 |

---

<a id="scenario-6"></a>
## Scenario 6: a migration tool runs at app startup

| Item | Content |
|---|---|
| Scenario | Flyway runs migrations when Spring Boot starts |
| System and goal | Apply schema changes (`V1__init.sql`, `V2__seed.sql`) automatically when the app starts |
| Typical code | Add `spring-boot-starter-flyway` and `flyway-database-postgresql` as dependencies and put the SQL in `src/main/resources/db/migration` |
| On PostgreSQL | The app started, and V1 and V2 were applied |
| On TiDB | Without an extra setting, Flyway stopped with `Unable to determine the current schema for the connection` (caused by `42601 syntax error at end of input`, position 22), and the app did not start. With `spring.flyway.default-schema=public`, it started and V1 and V2 were applied |
| Impact on the business | An app built for PostgreSQL does not start when only the connection target is changed to TiDB. The cause is hard to read from the message |
| Severity | C (affects operations and tools. It stops with an error, so it is noticed) |
| Workaround | Set `spring.flyway.default-schema=public` (`defaultSchema` for Flyway alone). This setting is the only one measured |
| Confidence | Measured. That the stop is caused by `SELECT current_schema` is a judgment based on the disassembly of Flyway and a separate check on TiDB |
| Evidence | Spring app startup ([TiDB, no setting](results/tidb/spring_all_20261203-221515.txt), [TiDB, with the setting](results/tidb/spring_all_defaultschema_20261203-222146.txt), [PostgreSQL 17](results/pg17/spring_all_20261203-222702.txt)), functions without parentheses ([TiDB](results/tidb/r2_probe_sqlfuncs_20261203-221738.txt)), [Flyway javap](results/tools/flyway-database-postgresql-12.11.0_javap.txt) |

Spring Boot and Flyway run migrations when the app starts. On PostgreSQL the app started, and V1 and V2 were applied. On TiDB, an error saying that the current schema of the connection could not be determined came before the migrations, and the app did not start. Flyway 12.11.0 sends `SELECT current_schema` when it looks up the current schema (confirmed by disassembling the JAR). TiDB makes `current_schema` without parentheses a syntax error (`42601`), and accepts it with parentheses, `current_schema()`. The error position 22 is the end of this 21-character statement. With `spring.flyway.default-schema=public`, the app started on TiDB too, and the migrations were applied.

Timeline (in one session):

| Step | Statement Flyway sends | PostgreSQL | TiDB |
|---|---|---|---|
| 1 | `SHOW search_path` (sent by the parent class's constructor when it wraps the connection) | Succeeds | Succeeds |
| 2 | `SELECT CURRENT_USER` | Succeeds | Succeeds (returns `postgres`) |
| 3 | `SELECT current_schema` (when no default schema is set) | `public` | `42601`. Flyway stops, and the app does not start |
| 4 | Creating the history table and applying V1 and V2 | Succeeds | Succeeds with the setting that avoids 3 |

The statements of 1 to 3 and their order were read from the disassembly of Flyway. Whether they succeed on TiDB was checked by sending the same statements in psql. There is also a query on `pg_roles` between 2 and 3, and whether it succeeds on TiDB was not checked.

---

## Scenario 15: preventing double booking of meeting rooms (EXCLUDE constraint)

| Item | Content |
|---|---|
| Scenario | Prevent bookings of the same room with overlapping time ranges by a database constraint |
| System and goal | In meeting-room booking, reject every booking whose time range overlaps another |
| Typical code | `CREATE TABLE booking (id INT PRIMARY KEY, during TSRANGE, EXCLUDE USING gist (during WITH &&));` |
| On PostgreSQL | The second, overlapping INSERT was rejected with `23P01` |
| On TiDB | `CREATE TABLE` fails with `42601 syntax error at or near "USING"`, and the table is not created |
| Impact on the business | The migration stops. This is not a case where the constraint is silently ignored and double bookings go in. The overlap check has to be rebuilt in the app or by another mechanism |
| Severity | C (it stops with an error, so it is noticed) |
| Workaround | Lock the room's row with `SELECT ... FROM rooms WHERE id = ? FOR UPDATE` and then check for overlaps, so that bookings for the same room are handled one at a time (FOR UPDATE on booking rows cannot stop bookings that do not exist yet). On TiDB in REPEATABLE READ, FOR UPDATE returns old values (scenario 1), so do this check in a READ COMMITTED transaction. The condition is that other work in the same transaction does not assume the REPEATABLE READ snapshot (see "How to read"). If the time slots can be fixed intervals, put a UNIQUE on a row per slot |
| Confidence | Measured (whether the constraint is accepted). The workaround was not measured |
| Evidence | Part 7 of `r2_ddl.sql` ([PostgreSQL 17](results/pg17/r2_ddl_20261203-183541.txt), [TiDB](results/tidb/r2_ddl_20261203-215402.txt)) |

In meeting-room booking, an EXCLUDE constraint prevents bookings with overlapping time ranges. On PostgreSQL, the second, overlapping booking was rejected with `23P01`. TiDB made `EXCLUDE USING gist` a syntax error at `CREATE TABLE`. The constraint is not silently ignored, letting double bookings in. It fails when the table is created. The migration stops, so this is noticed, but the overlap check has to be rebuilt in the app or by another mechanism. An app-side rebuild has to account for `FOR UPDATE` returning old values on TiDB in REPEATABLE READ (scenario 1).

Timeline (in one session):

| Step | App | PostgreSQL | TiDB |
|---|---|---|---|
| 1 | `CREATE TABLE r2_booking (... EXCLUDE USING gist (during WITH &&));` | `CREATE TABLE` | `42601` |
| 2 | Book 10:00 to 11:00 | `INSERT 0 1` | `42P01` (no such table) |
| 3 | Book 10:30 to 11:30 | `23P01` (overlap rejected) | `42P01` |

---

## Scenarios with no difference

These gave the same results as PostgreSQL. Pitfalls that exist on PostgreSQL exist on TiDB too.

| No. | Scenario | Result (the same on PostgreSQL and TiDB) | Evidence |
|---|---|---|---|
| <a id="scenario-2"></a>2 | Optimistic locking with JPA's `@Version` | In READ COMMITTED, `ObjectOptimisticLockingFailureException` arrives on both, so the app can tell the user that someone else updated the record. In REPEATABLE READ, both give `CannotAcquireLockException` (not the optimistic locking exception). TiDB raises it at COMMIT and PostgreSQL at the UPDATE of the flush, but Hibernate flushes at COMMIT, so on both it arrives at the end of the transaction | [PostgreSQL 17](results/pg17/spring_all_20261203-222702.txt), [TiDB](results/tidb/spring_all_defaultschema_20261203-222146.txt) |
| 7 | Soft delete and a partial UNIQUE index | With a UNIQUE on `WHERE deleted_at IS NULL`, the first active row with the same email as a deleted one goes in, and a second active one gets `23505` | Part 1 of `r2_ddl.sql` ([PostgreSQL 17](results/pg17/r2_ddl_20261203-183541.txt), [TiDB](results/tidb/r2_ddl_20261203-215402.txt)) |
| <a id="scenario-8"></a>8 | Swallowing an exception and carrying on | Nothing was partly committed. Statements after an error get `25P02`. JPA raises an exception at the next query. With JdbcTemplate and plain JDBC, COMMIT after an error returns without an exception, and the whole transaction is silently rolled back. With SAVEPOINT or pgJDBC's `autosave=always`, the rows before and after the error remain | The Spring app's `swallow` (as above), [JDBC](results/tidb/r2_txerror_jdbc_20261203-215444.txt), [SQL](results/tidb/r2_txerror_20261203-215306.txt) |
| 14 | Row-level security and column-level GRANT | Other tenants' rows are not visible, UPDATE and DELETE affect 0 rows, and an INSERT in another tenant's name gets `42501`. SELECT and UPDATE of a column without the privilege get `42501`. The only difference is the `GRANT` command tag (PostgreSQL: `GRANT ROLE`) | `r2_rls.sql` ([PostgreSQL 17](results/pg17/r2_rls_20261203-220809.txt), [TiDB](results/tidb/r2_rls_20261203-222956.txt)) |
