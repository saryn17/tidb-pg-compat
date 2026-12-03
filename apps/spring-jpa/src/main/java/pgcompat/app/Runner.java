package pgcompat.app;

import java.util.List;
import java.util.Map;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.atomic.AtomicReference;

import org.springframework.boot.CommandLineRunner;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * Scenarios (argument): migrate, enum, version, constraint, swallow, retry, all.
 * Flyway has already run when this starts; a failed migration stops the app before this point.
 */
@Component
public class Runner implements CommandLineRunner {
    final JdbcTemplate jdbc;
    final Repos.AccountRepo accounts;
    final Repos.MemberRepo members;
    final TxService tx;
    final RetryFacade retry;
    final PlatformTransactionManager tm;

    Runner(JdbcTemplate jdbc, Repos.AccountRepo accounts, Repos.MemberRepo members, TxService tx, RetryFacade retry,
           PlatformTransactionManager tm) {
        this.jdbc = jdbc;
        this.accounts = accounts;
        this.members = members;
        this.tx = tx;
        this.retry = retry;
        this.tm = tm;
    }

    @Override
    public void run(String... args) throws Exception {
        String what = args.length == 0 ? "all" : args[0];
        boolean all = what.equals("all");
        if (all || what.equals("migrate")) migrate();
        if (all || what.equals("enum")) enumFilter();
        if (all || what.equals("version")) {
            version(TransactionDefinition.ISOLATION_READ_COMMITTED, "READ COMMITTED");
            version(TransactionDefinition.ISOLATION_REPEATABLE_READ, "REPEATABLE READ");
        }
        if (all || what.equals("constraint")) constraint();
        if (all || what.equals("swallow")) swallow();
        if (all || what.equals("retry")) retryScenario();
    }

    void title(String s) {
        System.out.println();
        System.out.println("== " + s);
    }

    void migrate() {
        title("migrate: Flyway history after startup");
        for (Map<String, Object> r : jdbc.queryForList(
                "SELECT installed_rank, version, description, type, success FROM r2app_flyway_history ORDER BY installed_rank")) {
            System.out.println("  " + r.get("installed_rank") + " v" + r.get("version") + " " + r.get("description")
                + " " + r.get("type") + " success=" + r.get("success"));
        }
        System.out.println("  tasks: " + jdbc.queryForList("SELECT id, title, priority::text AS p FROM r2app_task ORDER BY id"));
    }

    /** Scenario 4: list the tasks of priority medium or higher. The enum is declared low, medium, high. */
    void enumFilter() {
        title("enum: tasks by priority (declared order: low < medium < high)");
        System.out.println("  WHERE priority >= 'medium': " + jdbc.queryForList(
            "SELECT id, title, priority::text AS p FROM r2app_task WHERE priority >= 'medium' ORDER BY id"));
        System.out.println("  ORDER BY priority DESC   : " + jdbc.queryForList(
            "SELECT id, title, priority::text AS p FROM r2app_task ORDER BY priority DESC, id"));
        System.out.println("  max(priority)            : " + jdbc.queryForObject(
            "SELECT max(priority)::text FROM r2app_task", String.class));
    }

    void resetAccount() {
        jdbc.update("UPDATE r2app_account SET owner = 'x', balance = 100, version = 0 WHERE id = 1");
    }

    void printAccount() {
        System.out.println("  final row: " + jdbc.queryForMap("SELECT owner, balance, version FROM r2app_account WHERE id = 1"));
    }

    /** Scenario 2: two transactions load the same entity; the first commits; then the second commits. */
    void version(int isolation, String name) throws Exception {
        title("version: @Version, two transactions, " + name);
        resetAccount();
        TransactionTemplate tt = new TransactionTemplate(tm);
        tt.setIsolationLevel(isolation);
        CountDownLatch read1 = new CountDownLatch(1), read2 = new CountDownLatch(1), done1 = new CountDownLatch(1);
        AtomicReference<Throwable> e1 = new AtomicReference<>(), e2 = new AtomicReference<>();
        Thread t1 = new Thread(() -> {
            try {
                tt.executeWithoutResult(s -> {
                    Account a = accounts.findById(1L).orElseThrow();
                    read1.countDown();
                    await(read2);
                    a.setBalance(a.getBalance() - 10);
                });
            } catch (Throwable e) {
                e1.set(e);
            } finally {
                read1.countDown();
                done1.countDown();
            }
        });
        Thread t2 = new Thread(() -> {
            try {
                tt.executeWithoutResult(s -> {
                    await(read1);
                    Account b = accounts.findById(1L).orElseThrow();
                    read2.countDown();
                    await(done1);
                    b.setBalance(b.getBalance() - 20);
                });
            } catch (Throwable e) {
                e2.set(e);
            } finally {
                read2.countDown();
            }
        });
        t1.start();
        t2.start();
        t1.join();
        t2.join();
        report("  first transaction (-10)", e1.get());
        report("  second transaction (-20)", e2.get());
        printAccount();
    }

    static void await(CountDownLatch l) {
        try {
            l.await();
        } catch (InterruptedException e) {
            throw new IllegalStateException(e);
        }
    }

    static void report(String label, Throwable e) {
        if (e == null) {
            System.out.println(label + ": committed");
        } else {
            Show.chain(label + ": failed", e);
        }
    }

    /** Scenario 5: the application picks a message by constraint name. */
    void constraint() {
        title("constraint: branch on the violated constraint");
        Map<String, String> messages = Map.of(
            "r2app_member_email_key", "That e-mail address is already registered",
            "r2app_member_nickname_key", "That nickname is taken",
            "r2app_member_age_check", "Age must be 0 or more");
        List<Object[]> cases = List.of(
            new Object[] {"duplicate email", new Member(2, "m1", "n2", 30)},
            new Object[] {"duplicate nickname", new Member(3, "m3", "n1", 30)},
            new Object[] {"negative age", new Member(4, "m4", "n4", -1)},
            new Object[] {"null email", new Member(5, null, "n5", 30)});
        for (Object[] c : cases) {
            System.out.println();
            System.out.println("  -- " + c[0]);
            try {
                members.saveAndFlush((Member) c[1]);
                System.out.println("  saved (no exception)");
            } catch (DataIntegrityViolationException e) {
                Show.chain("  exception:", e);
                String name = null;
                for (Throwable t = e; t != null; t = t.getCause()) {
                    if (t instanceof org.hibernate.exception.ConstraintViolationException h) {
                        name = h.getConstraintName();
                    }
                }
                String serverName = null;
                for (Throwable t = e; t != null; t = t.getCause()) {
                    if (t instanceof org.postgresql.util.PSQLException p && p.getServerErrorMessage() != null) {
                        serverName = p.getServerErrorMessage().getConstraint();
                    }
                }
                System.out.println("  message by Hibernate's constraint name : "
                    + messages.getOrDefault(String.valueOf(name), "(generic) Invalid input"));
                System.out.println("  message by the server's constraint field: "
                    + messages.getOrDefault(String.valueOf(serverName), "(generic) Invalid input"));
            }
        }
    }

    /** Scenario 8: an exception is caught inside the transaction and the method returns normally. */
    void swallow() {
        title("swallow: JPA, catch DataIntegrityViolationException inside @Transactional");
        call(tx::swallowJpa);
        System.out.println("  rows with id >= 10: " + ids(10, 19));
        title("swallow: JdbcTemplate under the JPA transaction manager");
        call(tx::swallowJdbcUnderJpa);
        System.out.println("  rows with id >= 20: " + ids(20, 29));
        title("swallow: JdbcTemplate under JdbcTransactionManager");
        call(tx::swallowJdbc);
        System.out.println("  rows with id >= 30: " + ids(30, 39));
    }

    List<Long> ids(int from, int to) {
        return jdbc.queryForList("SELECT id FROM r2app_member WHERE id BETWEEN ? AND ? ORDER BY id", Long.class, from, to);
    }

    static void call(Runnable r) {
        try {
            r.run();
            System.out.println("  call returned normally");
        } catch (RuntimeException e) {
            Show.chain("  call threw:", e);
        }
    }

    /**
     * The serialization failure on a REPEATABLE READ debit: which exception reaches the caller, and whether a
     * retry narrowed to ConcurrencyFailureException catches it. Each transaction manager is called once
     * directly (no retry), then once through RetryFacade.
     */
    void retryScenario() {
        debit("JPA, JpaTransactionManager", tx::debitJpa, retry::debitJpa);
        debit("JdbcTemplate, JdbcTransactionManager (Spring Boot's default for JDBC-only apps)", tx::debitJdbc,
            retry::debitJdbc);
        debit("JdbcTemplate, DataSourceTransactionManager", tx::debitDs, retry::debitDs);
    }

    void debit(String what, Runnable direct, Runnable retried) {
        title("retry: REPEATABLE READ debit, " + what + ", called directly (no retry)");
        resetAccount();
        tx.resetAttempts();
        call(direct);
        System.out.println("  attempts: " + tx.attemptCount());
        printAccount();

        title("retry: the same through @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2)");
        resetAccount();
        tx.resetAttempts();
        call(retried);
        System.out.println("  attempts: " + tx.attemptCount());
        printAccount();
    }
}
