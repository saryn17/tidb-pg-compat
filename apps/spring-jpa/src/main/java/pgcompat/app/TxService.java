package pgcompat.app;

import java.sql.Connection;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.concurrent.atomic.AtomicInteger;

import javax.sql.DataSource;

import org.postgresql.PGConnection;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DataSourceUtils;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;

/** @Transactional methods. Called through the Spring proxy from Runner or RetryFacade. */
@Service
public class TxService {
    final Repos.MemberRepo members;
    final Repos.AccountRepo accounts;
    final JdbcTemplate jdbc;
    final DataSource ds;
    final AtomicInteger attempts = new AtomicInteger();

    TxService(Repos.MemberRepo members, Repos.AccountRepo accounts, JdbcTemplate jdbc, DataSource ds) {
        this.members = members;
        this.accounts = accounts;
        this.jdbc = jdbc;
        this.ds = ds;
    }

    /**
     * Another client changes the owner column and commits, on a connection taken straight from the pool
     * (autocommit). A JdbcTemplate would join the running transaction instead, so this does not use one.
     * Prints whether the connection really differs from the transaction's.
     */
    void otherConnectionChangesOwner() {
        Connection txc = DataSourceUtils.getConnection(ds);
        try (Connection c = ds.getConnection(); Statement st = c.createStatement()) {
            boolean same = c.unwrap(PGConnection.class) == txc.unwrap(PGConnection.class);
            st.executeUpdate("UPDATE r2app_account SET owner = owner || '+' WHERE id = 1");
            System.out.println("  attempt 1: another connection (autocommit=" + c.getAutoCommit()
                + ", same physical connection as the transaction: " + same + ") changed the owner column");
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        } finally {
            DataSourceUtils.releaseConnection(txc, ds);
        }
    }

    /** Fields of a proxied bean are not reachable through the proxy; use these. */
    public void resetAttempts() {
        attempts.set(0);
    }

    public int attemptCount() {
        return attempts.get();
    }

    /** Scenario 8: save, catch a constraint violation inside the transaction, save again, return (commit). */
    @Transactional
    public void swallowJpa() {
        members.save(new Member(10, "m10", null, 1));
        try {
            members.saveAndFlush(new Member(11, "m1", null, 1));   // duplicate email
            System.out.println("  saveAndFlush(duplicate): no exception");
        } catch (DataIntegrityViolationException e) {
            Show.chain("  caught inside the transaction:", e);
        }
        members.save(new Member(12, "m12", null, 1));
        System.out.println("  method returns; the proxy commits");
    }

    /** The same with JdbcTemplate under the JPA transaction manager. */
    @Transactional
    public void swallowJdbcUnderJpa() {
        jdbc.update("INSERT INTO r2app_member (id, email) VALUES (20, 'm20')");
        try {
            jdbc.update("INSERT INTO r2app_member (id, email) VALUES (21, 'm1')");
            System.out.println("  insert(duplicate): no exception");
        } catch (DataIntegrityViolationException e) {
            Show.chain("  caught inside the transaction:", e);
        }
        try {
            jdbc.update("INSERT INTO r2app_member (id, email) VALUES (22, 'm22')");
            System.out.println("  insert after the error: ok");
        } catch (RuntimeException e) {
            Show.chain("  insert after the error failed:", e);
        }
        System.out.println("  method returns; the proxy commits");
    }

    /** The same with JdbcTemplate under JdbcTransactionManager. */
    @Transactional("jdbcTx")
    public void swallowJdbc() {
        jdbc.update("INSERT INTO r2app_member (id, email) VALUES (30, 'm30')");
        try {
            jdbc.update("INSERT INTO r2app_member (id, email) VALUES (31, 'm1')");
            System.out.println("  insert(duplicate): no exception");
        } catch (DataIntegrityViolationException e) {
            Show.chain("  caught inside the transaction:", e);
        }
        try {
            jdbc.update("INSERT INTO r2app_member (id, email) VALUES (32, 'm32')");
            System.out.println("  insert after the error: ok");
        } catch (RuntimeException e) {
            Show.chain("  insert after the error failed:", e);
        }
        System.out.println("  method returns; the proxy commits");
    }

    /**
     * REPEATABLE READ debit, JPA. Reads the account, lets another connection change the row and commit
     * (first attempt only), then changes the balance. Hibernate writes it at commit.
     */
    @Transactional(isolation = Isolation.REPEATABLE_READ)
    public void debitJpa() {
        int n = attempts.incrementAndGet();
        Account a = accounts.findById(1L).orElseThrow();
        System.out.println("  attempt " + n + ": read balance " + a.getBalance() + ", version " + a.getVersion());
        if (n == 1) {
            otherConnectionChangesOwner();
        }
        a.setBalance(a.getBalance() - 10);
        System.out.println("  attempt " + n + ": method returns; flush and commit happen in the proxy");
    }

    /** REPEATABLE READ debit, plain JDBC under JdbcTransactionManager (Spring Boot's choice for JDBC-only apps). */
    @Transactional(value = "jdbcTx", isolation = Isolation.REPEATABLE_READ)
    public void debitJdbc() {
        debitPlain();
    }

    /** The same under DataSourceTransactionManager. */
    @Transactional(value = "dsTx", isolation = Isolation.REPEATABLE_READ)
    public void debitDs() {
        debitPlain();
    }

    void debitPlain() {
        int n = attempts.incrementAndGet();
        Long b = jdbc.queryForObject("SELECT balance FROM r2app_account WHERE id = 1", Long.class);
        System.out.println("  attempt " + n + ": read balance " + b);
        if (n == 1) {
            otherConnectionChangesOwner();
        }
        int rows = jdbc.update("UPDATE r2app_account SET balance = balance - 10 WHERE id = 1");
        System.out.println("  attempt " + n + ": UPDATE returned " + rows + "; method returns, the proxy commits");
    }
}
