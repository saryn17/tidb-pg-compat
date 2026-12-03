import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

import org.postgresql.util.PSQLException;
import org.postgresql.util.ServerErrorMessage;

/**
 * Prints every field of the server's error message (pgJDBC getServerErrorMessage()) for the
 * SQLSTATEs an application branches on: 23505, 23503, 23502, 23514, 22001, 22003, 55P03, 40001, 40P01.
 * Connection values come from JDBC_URL / DB_USER / DB_PASS. Output has no timings, so runs can be compared.
 * Tables: ef_main, ef_parent, ef_child, ef_dl (dropped and created here; child before parent).
 */
public class ErrFields {
    static final String URL = System.getenv("JDBC_URL");
    static final String USER = System.getenv("DB_USER");
    static final String PASS = System.getenv("DB_PASS");

    static Connection open() throws SQLException {
        return DriverManager.getConnection(URL, USER, PASS == null ? "" : PASS);
    }

    static void exec(Connection c, String sql) throws SQLException {
        try (Statement st = c.createStatement()) {
            st.execute(sql);
        }
    }

    static String f(Object o) {
        return o == null ? "(null)" : o.toString().replace("\n", "\n                   ");
    }

    static void dump(SQLException e) {
        System.out.println("  exception      : " + e.getClass().getName());
        System.out.println("  getSQLState()  : " + f(e.getSQLState()));
        System.out.println("  getMessage()   : " + f(e.getMessage()));
        if (e instanceof PSQLException p) {
            ServerErrorMessage m = p.getServerErrorMessage();
            if (m == null) {
                System.out.println("  getServerErrorMessage() is null");
            } else {
                System.out.println("  severity       : " + f(m.getSeverity()));
                System.out.println("  SQLState       : " + f(m.getSQLState()));
                System.out.println("  message        : " + f(m.getMessage()));
                System.out.println("  detail         : " + f(m.getDetail()));
                System.out.println("  hint           : " + f(m.getHint()));
                System.out.println("  position       : " + m.getPosition());
                System.out.println("  where          : " + f(m.getWhere()));
                System.out.println("  schema         : " + f(m.getSchema()));
                System.out.println("  table          : " + f(m.getTable()));
                System.out.println("  column         : " + f(m.getColumn()));
                System.out.println("  datatype       : " + f(m.getDatatype()));
                System.out.println("  constraint     : " + f(m.getConstraint()));
                System.out.println("  file           : " + f(m.getFile()));
                System.out.println("  line           : " + m.getLine());
                System.out.println("  routine        : " + f(m.getRoutine()));
                System.out.println("  internalQuery  : " + f(m.getInternalQuery()));
                System.out.println("  internalPos    : " + m.getInternalPosition());
            }
        }
        if (e.getNextException() != null) {
            System.out.println("  next exception :");
            dump(e.getNextException());
        }
    }

    /** Run one statement in autocommit and print the error, or that there was none. */
    static void one(Connection c, String label, String sql) {
        System.out.println();
        System.out.println("== " + label);
        System.out.println("  sql            : " + sql);
        try {
            exec(c, sql);
            System.out.println("  NO ERROR");
        } catch (SQLException e) {
            dump(e);
        }
    }

    static void setup(Connection c) throws SQLException {
        for (String s : new String[] {
            "DROP TABLE IF EXISTS ef_child",
            "DROP TABLE IF EXISTS ef_parent",
            "DROP TABLE IF EXISTS ef_main",
            "DROP TABLE IF EXISTS ef_dl",
            "CREATE TABLE ef_parent (id INT PRIMARY KEY)",
            "CREATE TABLE ef_child (id INT PRIMARY KEY, parent_id INT NOT NULL REFERENCES ef_parent (id))",
            "CREATE TABLE ef_main ("
                + " id INT PRIMARY KEY,"
                + " code TEXT CONSTRAINT ef_main_code_named UNIQUE,"
                + " tag TEXT UNIQUE,"
                + " name VARCHAR(3),"
                + " small SMALLINT,"
                + " price NUMERIC(10,2) CHECK (price > 0),"
                + " stock INT,"
                + " note TEXT NOT NULL DEFAULT '',"
                + " CONSTRAINT price_or_stock CHECK (price < 1000000 OR stock = 0))",
            "CREATE TABLE ef_dl (id INT PRIMARY KEY, v INT NOT NULL)",
            "INSERT INTO ef_parent VALUES (1)",
            "INSERT INTO ef_child VALUES (1, 1)",
            "INSERT INTO ef_main (id, code, tag, price, stock) VALUES (1, 'A', 't1', 10, 5)",
            "INSERT INTO ef_dl VALUES (1, 0), (2, 0)",
        }) {
            exec(c, s);
        }
    }

    public static void main(String[] args) throws Exception {
        try (Connection c = open()) {
            setup(c);
            System.out.println("setup done");

            one(c, "23505 primary key", "INSERT INTO ef_main (id, code, tag) VALUES (1, 'B', 't2')");
            one(c, "23505 named UNIQUE", "INSERT INTO ef_main (id, code, tag) VALUES (2, 'A', 't2')");
            one(c, "23505 unnamed UNIQUE", "INSERT INTO ef_main (id, code, tag) VALUES (3, 'C', 't1')");
            one(c, "23503 child INSERT without parent", "INSERT INTO ef_child VALUES (2, 99)");
            one(c, "23503 parent DELETE with a child", "DELETE FROM ef_parent WHERE id = 1");
            one(c, "23502 NOT NULL column set to NULL", "INSERT INTO ef_main (id, note) VALUES (4, NULL)");
            one(c, "23502 NOT NULL foreign key column", "INSERT INTO ef_child VALUES (3, NULL)");
            one(c, "23514 named CHECK on INSERT", "INSERT INTO ef_main (id, price) VALUES (5, -1)");
            one(c, "23514 unnamed CHECK on UPDATE", "UPDATE ef_main SET price = -1 WHERE id = 1");
            one(c, "23514 composite CHECK on INSERT", "INSERT INTO ef_main (id, price, stock) VALUES (6, 2000000, 1)");
            one(c, "23514 composite CHECK on UPDATE", "UPDATE ef_main SET price = 2000000 WHERE id = 1");
            one(c, "CHECK with NULL (PostgreSQL passes it)", "INSERT INTO ef_main (id, price, stock) VALUES (7, NULL, NULL)");
            one(c, "composite CHECK with NULL stock (PostgreSQL passes it)",
                "INSERT INTO ef_main (id, price, stock) VALUES (8, 2000000, NULL)");
            one(c, "22001 VARCHAR(3) too long", "INSERT INTO ef_main (id, name) VALUES (9, 'abcd')");
            one(c, "22003 SMALLINT column out of range", "INSERT INTO ef_main (id, small) VALUES (10, 40000)");
            one(c, "22003 NUMERIC(10,2) overflow", "INSERT INTO ef_main (id, price) VALUES (11, 123456789012)");
            System.out.println();
            System.out.println("== rows in ef_main after the statements above");
            try (Statement st = c.createStatement(); var rs = st.executeQuery(
                    "SELECT id, code, tag, price, stock FROM ef_main ORDER BY id")) {
                while (rs.next()) {
                    System.out.println("  row: " + rs.getInt(1) + ", " + rs.getString(2) + ", " + rs.getString(3)
                        + ", " + rs.getString(4) + ", " + rs.getString(5));
                }
            }
        }

        lockNowait();
        lockTimeout();
        serialization();
        deadlock();
    }

    /** 55P03: another session holds the row lock; FOR UPDATE NOWAIT. */
    static void lockNowait() throws Exception {
        System.out.println();
        System.out.println("== 55P03 FOR UPDATE NOWAIT on a row locked by another session");
        try (Connection a = open(); Connection b = open()) {
            a.setAutoCommit(false);
            exec(a, "SELECT id FROM ef_dl WHERE id = 1 FOR UPDATE");
            b.setAutoCommit(false);
            try {
                exec(b, "SELECT id FROM ef_dl WHERE id = 1 FOR UPDATE NOWAIT");
                System.out.println("  NO ERROR");
            } catch (SQLException e) {
                dump(e);
            }
            b.rollback();
            a.rollback();
        }
    }

    /** 55P03: lock_timeout = 1s while another session holds the row lock. */
    static void lockTimeout() throws Exception {
        System.out.println();
        System.out.println("== 55P03 lock_timeout = '1s' on a row locked by another session");
        try (Connection a = open(); Connection b = open()) {
            a.setAutoCommit(false);
            exec(a, "UPDATE ef_dl SET v = v + 1 WHERE id = 1");
            b.setAutoCommit(false);
            try {
                exec(b, "SET lock_timeout = '1s'");
                System.out.println("  SET lock_timeout: ok");
            } catch (SQLException e) {
                System.out.println("  SET lock_timeout failed:");
                dump(e);
                b.rollback();
            }
            ExecutorService ex = Executors.newSingleThreadExecutor();
            Future<SQLException> fut = ex.submit(() -> {
                try {
                    exec(b, "UPDATE ef_dl SET v = v + 10 WHERE id = 1");
                    return null;
                } catch (SQLException e) {
                    return e;
                }
            });
            try {
                SQLException e = fut.get(20, TimeUnit.SECONDS);
                if (e == null) {
                    System.out.println("  NO ERROR");
                } else {
                    dump(e);
                }
            } catch (TimeoutException t) {
                System.out.println("  still waiting after 20 s; rolling back the holder");
                a.rollback();
                SQLException e = fut.get(60, TimeUnit.SECONDS);
                System.out.println(e == null ? "  then: NO ERROR" : "  then:");
                if (e != null) {
                    dump(e);
                }
            }
            ex.shutdownNow();
            b.rollback();
            a.rollback();
        }
    }

    /** 40001: REPEATABLE READ; another session updates and commits the row after our snapshot. */
    static void serialization() throws Exception {
        System.out.println();
        System.out.println("== 40001 REPEATABLE READ, row changed and committed by another session after the snapshot");
        try (Connection a = open(); Connection b = open()) {
            a.setAutoCommit(false);
            a.setTransactionIsolation(Connection.TRANSACTION_REPEATABLE_READ);
            exec(a, "SELECT v FROM ef_dl WHERE id = 2");
            exec(b, "UPDATE ef_dl SET v = v + 1 WHERE id = 2");
            String where = "UPDATE";
            try {
                exec(a, "UPDATE ef_dl SET v = v + 10 WHERE id = 2");
                System.out.println("  UPDATE: no error");
                where = "COMMIT";
                a.commit();
                System.out.println("  COMMIT: no error");
            } catch (SQLException e) {
                System.out.println("  error at " + where + ":");
                dump(e);
                a.rollback();
            }
        }
    }

    /** 40P01: A locks row 1, B locks row 2, then each asks for the other's row. */
    static void deadlock() throws Exception {
        System.out.println();
        System.out.println("== 40P01 deadlock (A: row 1 then row 2, B: row 2 then row 1)");
        try (Connection a = open(); Connection b = open()) {
            a.setAutoCommit(false);
            b.setAutoCommit(false);
            exec(a, "UPDATE ef_dl SET v = v + 1 WHERE id = 1");
            exec(b, "UPDATE ef_dl SET v = v + 1 WHERE id = 2");
            ExecutorService ex = Executors.newFixedThreadPool(2);
            Future<SQLException> fa = ex.submit(() -> {
                try {
                    exec(a, "UPDATE ef_dl SET v = v + 1 WHERE id = 2");
                    return null;
                } catch (SQLException e) {
                    return e;
                }
            });
            Thread.sleep(500);
            Future<SQLException> fb = ex.submit(() -> {
                try {
                    exec(b, "UPDATE ef_dl SET v = v + 1 WHERE id = 1");
                    return null;
                } catch (SQLException e) {
                    return e;
                }
            });
            report("A", a, fa);
            report("B", b, fb);
            ex.shutdownNow();
        }
    }

    static void report(String who, Connection c, Future<SQLException> fut) throws Exception {
        try {
            SQLException e = fut.get(60, TimeUnit.SECONDS);
            if (e == null) {
                System.out.println("  session " + who + ": no error");
                c.commit();
            } else {
                System.out.println("  session " + who + ":");
                dump(e);
                c.rollback();
            }
        } catch (TimeoutException t) {
            System.out.println("  session " + who + ": still waiting after 60 s; rolling back");
            c.rollback();
        }
    }
}
