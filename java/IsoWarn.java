import java.sql.*;

public class IsoWarn {
    public static void main(String[] args) throws Exception {
        String url  = System.getenv("JDBC_URL");
        String user = System.getenv("DB_USER");
        String pass = System.getenv("DB_PASS");
        try (Connection c = DriverManager.getConnection(url, user, pass)) {
            c.setAutoCommit(false);
            c.setTransactionIsolation(Connection.TRANSACTION_SERIALIZABLE);
            printWarnings("connection(after setTransactionIsolation)", c.getWarnings());
            c.clearWarnings();

            try (Statement s = c.createStatement()) {
                s.execute("SELECT 1");
                printWarnings("statement(SELECT 1)", s.getWarnings());
                try (ResultSet rs = s.executeQuery("SHOW transaction_isolation")) {
                    rs.next();
                    System.out.println("SHOW transaction_isolation = " + rs.getString(1));
                }
            }
            printWarnings("connection(after first statement)", c.getWarnings());
            System.out.println("getTransactionIsolation() = " + c.getTransactionIsolation()
                    + " (8=SERIALIZABLE, 4=REPEATABLE_READ, 2=READ_COMMITTED)");
            c.commit();
        }
    }

    static void printWarnings(String where, SQLWarning w) {
        if (w == null) {
            System.out.println(where + ": no warnings");
            return;
        }
        for (; w != null; w = w.getNextWarning()) {
            System.out.println(where + ": [" + w.getSQLState() + "] " + w.getMessage());
        }
    }
}
