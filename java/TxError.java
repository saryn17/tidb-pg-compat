import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Savepoint;
import java.sql.Statement;

/**
 * What a JDBC application sees when it catches an error inside a transaction and carries on.
 * 1. catch the error, run another statement, then commit()
 * 2. catch the error and commit() at once (the error is swallowed)
 * 3. roll back to a Savepoint and commit()
 * 4. the same as 1 with the pgJDBC option autosave=always
 * Connection values come from JDBC_URL / DB_USER / DB_PASS. Table: r2_jtx.
 */
public class TxError {
    static final String URL = System.getenv("JDBC_URL");
    static final String USER = System.getenv("DB_USER");
    static final String PASS = System.getenv("DB_PASS");

    static Connection open(String extra) throws SQLException {
        String url = extra == null ? URL : URL + (URL.contains("?") ? "&" : "?") + extra;
        return DriverManager.getConnection(url, USER, PASS == null ? "" : PASS);
    }

    static void exec(Connection c, String sql) throws SQLException {
        try (Statement st = c.createStatement()) {
            st.execute(sql);
        }
    }

    static void tryExec(Connection c, String sql) {
        try {
            exec(c, sql);
            System.out.println("  ok   : " + sql);
        } catch (SQLException e) {
            System.out.println("  error: " + sql);
            System.out.println("         " + e.getSQLState() + " " + e.getMessage().replace("\n", " / "));
        }
    }

    static void tryCommit(Connection c) {
        try {
            c.commit();
            System.out.println("  commit(): returned normally");
        } catch (SQLException e) {
            System.out.println("  commit(): " + e.getClass().getSimpleName() + " " + e.getSQLState() + " "
                + e.getMessage().replace("\n", " / "));
        }
    }

    static void rows(Connection c) throws SQLException {
        StringBuilder sb = new StringBuilder("  rows : ");
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery("SELECT id FROM r2_jtx ORDER BY id")) {
            while (rs.next()) {
                sb.append(rs.getInt(1)).append(' ');
            }
        }
        System.out.println(sb.toString().stripTrailing());
    }

    static void reset(Connection c) throws SQLException {
        exec(c, "DROP TABLE IF EXISTS r2_jtx");
        exec(c, "CREATE TABLE r2_jtx (id INT PRIMARY KEY)");
        exec(c, "INSERT INTO r2_jtx VALUES (1)");
    }

    public static void main(String[] args) throws Exception {
        try (Connection admin = open(null)) {
            reset(admin);
            System.out.println("== 1. catch the error, run another statement, then commit()");
            try (Connection c = open(null)) {
                c.setAutoCommit(false);
                tryExec(c, "INSERT INTO r2_jtx VALUES (2)");
                tryExec(c, "INSERT INTO r2_jtx VALUES (1)");
                tryExec(c, "INSERT INTO r2_jtx VALUES (3)");
                tryCommit(c);
            }
            rows(admin);

            reset(admin);
            System.out.println();
            System.out.println("== 2. catch the error and commit() at once");
            try (Connection c = open(null)) {
                c.setAutoCommit(false);
                tryExec(c, "INSERT INTO r2_jtx VALUES (2)");
                tryExec(c, "INSERT INTO r2_jtx VALUES (1)");
                tryCommit(c);
            }
            rows(admin);

            reset(admin);
            System.out.println();
            System.out.println("== 3. roll back to a Savepoint, then commit()");
            try (Connection c = open(null)) {
                c.setAutoCommit(false);
                tryExec(c, "INSERT INTO r2_jtx VALUES (2)");
                Savepoint sp = c.setSavepoint("before_dup");
                tryExec(c, "INSERT INTO r2_jtx VALUES (1)");
                c.rollback(sp);
                System.out.println("  rollback(savepoint): ok");
                tryExec(c, "INSERT INTO r2_jtx VALUES (3)");
                tryCommit(c);
            }
            rows(admin);

            reset(admin);
            System.out.println();
            System.out.println("== 4. as 1, with autosave=always");
            try (Connection c = open("autosave=always")) {
                c.setAutoCommit(false);
                tryExec(c, "INSERT INTO r2_jtx VALUES (2)");
                tryExec(c, "INSERT INTO r2_jtx VALUES (1)");
                tryExec(c, "INSERT INTO r2_jtx VALUES (3)");
                tryCommit(c);
            }
            rows(admin);
        }
    }
}
