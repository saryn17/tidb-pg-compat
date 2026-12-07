import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.sql.Timestamp;
import java.time.Duration;
import java.time.LocalDateTime;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.TimeZone;

/**
 * Round 3 (audit M-06 and M-07). Run with -Duser.timezone=Asia/Tokyo.
 * Round 6 also ran it, unchanged, with -Duser.timezone=UTC (ROUND6-RESULTS.md).
 *
 * Three ways to connect:
 *   (i)   as is
 *   (ii)  the URL also carries options=-c%20TimeZone=Asia/Tokyo
 *   (iii) as is, then SET TIME ZONE 'Asia/Tokyo'
 *
 * M-06, on each connection: insert "2026-12-03 12:00 in Tokyo" (epoch 1796266800) into a timestamptz column
 * five ways and print the stored epoch and its difference from 1796266800 in seconds.
 * M-07, on (i) and (iii): a timestamp (without time zone) column with DEFAULT CURRENT_TIMESTAMP, and a
 * LocalDateTime written with setObject and read back with getObject.
 *
 * Every printed value is the same on every run: differences from the client clock are rounded to the minute
 * (and printed in seconds), the raw current time is not printed.
 * Connection values come from JDBC_URL / DB_USER / DB_PASS. Tables r3_jtz and r3_ts, dropped at the end.
 */
public class R3TzJdbc {
    static final long TOKYO_NOON = 1796266800L;

    static void exec(Connection c, String sql) throws SQLException {
        try (Statement st = c.createStatement()) {
            st.execute(sql);
        }
    }

    static String show(Connection c) throws SQLException {
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery("SHOW TimeZone")) {
            rs.next();
            return rs.getString(1);
        }
    }

    interface Binder {
        void bind(PreparedStatement ps) throws SQLException;
    }

    static void insert(Connection c, String key, String how, Binder b) {
        try (PreparedStatement ps = c.prepareStatement("INSERT INTO r3_jtz (k, how, t) VALUES (?, ?, ?)")) {
            ps.setString(1, key);
            ps.setString(2, how);
            b.bind(ps);
            ps.executeUpdate();
        } catch (SQLException e) {
            System.out.println("    insert " + key + " " + how + ": error " + e.getSQLState() + " " + firstLine(e));
        }
    }

    static String firstLine(SQLException e) {
        String m = String.valueOf(e.getMessage());
        int i = m.indexOf('\n');
        return i < 0 ? m : m.substring(0, i);
    }

    static String diffText(long seconds) {
        if (seconds == 0) {
            return "difference 0 s (as meant)";
        }
        long abs = Math.abs(seconds);
        return "difference " + seconds + " s (" + (seconds < 0 ? "-" : "+") + (abs / 3600) + " h " + (abs % 3600 / 60)
            + " min)";
    }

    static void m06(Connection c) throws SQLException {
        exec(c, "DROP TABLE IF EXISTS r3_jtz");
        exec(c, "CREATE TABLE r3_jtz (k TEXT PRIMARY KEY, how TEXT, t TIMESTAMPTZ)");
        System.out.println("  M-06 timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch " + TOKYO_NOON + ")");
        insert(c, "a", "setObject(LocalDateTime 2026-12-03T12:00)",
            ps -> ps.setObject(3, LocalDateTime.of(2026, 12, 3, 12, 0)));
        insert(c, "b", "setString(\"2026-12-03 12:00:00\")",
            ps -> ps.setString(3, "2026-12-03 12:00:00"));
        insert(c, "c", "setTimestamp(Timestamp.valueOf(\"2026-12-03 12:00:00\"))",
            ps -> ps.setTimestamp(3, Timestamp.valueOf("2026-12-03 12:00:00")));
        insert(c, "d", "setObject(OffsetDateTime 2026-12-03T12:00+09:00)",
            ps -> ps.setObject(3, OffsetDateTime.of(2026, 12, 3, 12, 0, 0, 0, ZoneOffset.ofHours(9))));
        try {
            exec(c, "INSERT INTO r3_jtz (k, how, t) VALUES ('e', 'literal ''2026-12-03 12:00:00'' in the SQL text', '2026-12-03 12:00:00')");
        } catch (SQLException e) {
            System.out.println("    insert e literal: error " + e.getSQLState() + " " + firstLine(e));
        }
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery(
                "SELECT k, how, extract(epoch FROM t)::bigint FROM r3_jtz ORDER BY k")) {
            while (rs.next()) {
                long ep = rs.getLong(3);
                System.out.println("    " + rs.getString(1) + " " + rs.getString(2) + ": epoch " + ep + ", "
                    + diffText(ep - TOKYO_NOON));
            }
        }
        exec(c, "DROP TABLE IF EXISTS r3_jtz");
    }

    static void m07(Connection c) throws SQLException {
        exec(c, "DROP TABLE IF EXISTS r3_ts");
        exec(c, "CREATE TABLE r3_ts (id INT PRIMARY KEY, created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, ldt TIMESTAMP)");
        System.out.println("  M-07 timestamp (without time zone) column");
        LocalDateTime before = LocalDateTime.now();
        exec(c, "INSERT INTO r3_ts (id) VALUES (1)");
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery("SELECT created_at FROM r3_ts WHERE id = 1")) {
            rs.next();
            LocalDateTime created = rs.getObject(1, LocalDateTime.class);
            long sec = Duration.between(before, created).getSeconds();
            long rounded = Math.round(sec / 60.0) * 60;
            System.out.println("    1. DEFAULT CURRENT_TIMESTAMP: created_at minus the JVM's LocalDateTime.now(), rounded to the minute: "
                + rounded + " s" + (rounded == 0 ? " (the same wall clock)" : ""));
        }
        try (PreparedStatement ps = c.prepareStatement("INSERT INTO r3_ts (id, ldt) VALUES (2, ?)")) {
            ps.setObject(1, LocalDateTime.of(2026, 12, 3, 12, 0));
            ps.executeUpdate();
        }
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery("SELECT ldt, ldt::text FROM r3_ts WHERE id = 2")) {
            rs.next();
            System.out.println("    2. setObject(LocalDateTime 2026-12-03T12:00): getObject(LocalDateTime) "
                + rs.getObject(1, LocalDateTime.class) + ", ldt::text " + rs.getString(2));
        }
        exec(c, "DROP TABLE IF EXISTS r3_ts");
    }

    public static void main(String[] args) throws Exception {
        System.out.println("JVM: user.timezone=" + System.getProperty("user.timezone") + ", default zone "
            + TimeZone.getDefault().getID());
        String base = System.getenv("JDBC_URL");
        String user = System.getenv("DB_USER");
        String pass = System.getenv("DB_PASS") == null ? "" : System.getenv("DB_PASS");
        String[][] modes = {
            {"(i)", "connect as is", base},
            {"(ii)", "URL with options=-c%20TimeZone=Asia/Tokyo",
                base + (base.contains("?") ? "&" : "?") + "options=-c%20TimeZone=Asia/Tokyo"},
            {"(iii)", "connect as is, then SET TIME ZONE 'Asia/Tokyo'", base},
        };
        for (String[] m : modes) {
            System.out.println("== " + m[0] + " " + m[1]);
            try (Connection c = DriverManager.getConnection(m[2], user, pass)) {
                System.out.println("  SHOW TimeZone right after connecting: " + show(c));
                if (m[0].equals("(iii)")) {
                    exec(c, "SET TIME ZONE 'Asia/Tokyo'");
                    System.out.println("  SHOW TimeZone after SET TIME ZONE: " + show(c));
                }
                m06(c);
                if (!m[0].equals("(ii)")) {
                    m07(c);
                }
            } catch (SQLException e) {
                System.out.println("  error " + e.getSQLState() + " " + firstLine(e));
            }
        }
    }
}
