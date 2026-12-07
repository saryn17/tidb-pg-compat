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
 * Round 4. Run with -Duser.timezone=Asia/Tokyo.
 * Round 6 also ran it, unchanged, with -Duser.timezone=UTC (ROUND6-RESULTS.md).
 *
 * Four ways to connect:
 *   (i)   as is
 *   (ii)  the URL also carries options=-c%20TimeZone=Asia/Tokyo
 *   (iii) as is, then SET TIME ZONE 'Asia/Tokyo'
 *   (iv)  the URL also carries stringtype=unspecified
 *
 * On (i) to (iii):
 *   1. timestamptz column: insert "2026-12-03 12:00 in Tokyo" (epoch 1796266800) five ways and print the stored
 *      epoch and its difference from 1796266800 in seconds (the same as round 3).
 *   2. timestamp (without time zone) columns: created_at DEFAULT CURRENT_TIMESTAMP, c_local DEFAULT LOCALTIMESTAMP,
 *      c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'). Row 1 takes all three defaults; print each value minus the
 *      JVM's LocalDateTime.now(). Row 2 sets created_at with setObject(LocalDateTime.now()); print row 1's created_at
 *      minus row 2's (two values in the same column).
 * On (iv): setString("2026-12-03 12:00:00") into a timestamptz column, as in 1.
 *
 * Every printed value is the same on every run: differences from the client clock are rounded to the minute
 * (and printed in seconds), the raw current time is not printed.
 * Connection values come from JDBC_URL / DB_USER / DB_PASS. Tables r4_jtz and r4_ts, dropped at the end.
 */
public class R4TzDefaults {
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
        try (PreparedStatement ps = c.prepareStatement("INSERT INTO r4_jtz (k, how, t) VALUES (?, ?, ?)")) {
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

    static long roundedMinute(LocalDateTime from, LocalDateTime to) {
        long sec = Duration.between(from, to).getSeconds();
        return Math.round(sec / 60.0) * 60;
    }

    static String minuteText(long rounded) {
        return rounded + " s" + (rounded == 0 ? " (the same wall clock)" : "");
    }

    static void printEpochs(Connection c) throws SQLException {
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery(
                "SELECT k, how, extract(epoch FROM t)::bigint FROM r4_jtz ORDER BY k")) {
            while (rs.next()) {
                long ep = rs.getLong(3);
                System.out.println("    " + rs.getString(1) + " " + rs.getString(2) + ": epoch " + ep + ", "
                    + diffText(ep - TOKYO_NOON));
            }
        }
    }

    static void timestamptzInputs(Connection c) throws SQLException {
        exec(c, "DROP TABLE IF EXISTS r4_jtz");
        exec(c, "CREATE TABLE r4_jtz (k TEXT PRIMARY KEY, how TEXT, t TIMESTAMPTZ)");
        System.out.println("  timestamptz column, each insert means 2026-12-03 12:00 in Tokyo (epoch " + TOKYO_NOON + ")");
        insert(c, "a", "setObject(LocalDateTime 2026-12-03T12:00)",
            ps -> ps.setObject(3, LocalDateTime.of(2026, 12, 3, 12, 0)));
        insert(c, "b", "setString(\"2026-12-03 12:00:00\")",
            ps -> ps.setString(3, "2026-12-03 12:00:00"));
        insert(c, "c", "setTimestamp(Timestamp.valueOf(\"2026-12-03 12:00:00\"))",
            ps -> ps.setTimestamp(3, Timestamp.valueOf("2026-12-03 12:00:00")));
        insert(c, "d", "setObject(OffsetDateTime 2026-12-03T12:00+09:00)",
            ps -> ps.setObject(3, OffsetDateTime.of(2026, 12, 3, 12, 0, 0, 0, ZoneOffset.ofHours(9))));
        try {
            exec(c, "INSERT INTO r4_jtz (k, how, t) VALUES ('e', 'literal ''2026-12-03 12:00:00'' in the SQL text', '2026-12-03 12:00:00')");
        } catch (SQLException e) {
            System.out.println("    insert e literal: error " + e.getSQLState() + " " + firstLine(e));
        }
        printEpochs(c);
        exec(c, "DROP TABLE IF EXISTS r4_jtz");
    }

    static void timestampDefaults(Connection c) throws SQLException {
        exec(c, "DROP TABLE IF EXISTS r4_ts");
        exec(c, "CREATE TABLE r4_ts (id INT PRIMARY KEY,"
            + " created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,"
            + " c_local TIMESTAMP NOT NULL DEFAULT LOCALTIMESTAMP,"
            + " c_at_tz TIMESTAMP NOT NULL DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'))");
        System.out.println("  timestamp (without time zone) columns, row 1 takes every default."
            + " Each value minus the JVM's LocalDateTime.now(), rounded to the minute:");
        LocalDateTime before = LocalDateTime.now();
        exec(c, "INSERT INTO r4_ts (id) VALUES (1)");
        LocalDateTime row1;
        try (Statement st = c.createStatement();
             ResultSet rs = st.executeQuery("SELECT created_at, c_local, c_at_tz FROM r4_ts WHERE id = 1")) {
            rs.next();
            row1 = rs.getObject(1, LocalDateTime.class);
            System.out.println("    created_at DEFAULT CURRENT_TIMESTAMP: " + minuteText(roundedMinute(before, row1)));
            System.out.println("    c_local DEFAULT LOCALTIMESTAMP: "
                + minuteText(roundedMinute(before, rs.getObject(2, LocalDateTime.class))));
            System.out.println("    c_at_tz DEFAULT (now() AT TIME ZONE 'Asia/Tokyo'): "
                + minuteText(roundedMinute(before, rs.getObject(3, LocalDateTime.class))));
        }
        try (PreparedStatement ps = c.prepareStatement("INSERT INTO r4_ts (id, created_at) VALUES (2, ?)")) {
            ps.setObject(1, LocalDateTime.now());
            ps.executeUpdate();
        }
        try (Statement st = c.createStatement();
             ResultSet rs = st.executeQuery("SELECT created_at FROM r4_ts WHERE id = 2")) {
            rs.next();
            LocalDateTime row2 = rs.getObject(1, LocalDateTime.class);
            System.out.println("  same column created_at: row 1 (the default) minus row 2 (setObject(LocalDateTime.now())),"
                + " rounded to the minute: " + minuteText(roundedMinute(row2, row1)));
        }
        exec(c, "DROP TABLE IF EXISTS r4_ts");
    }

    static void stringUnspecified(Connection c) throws SQLException {
        exec(c, "DROP TABLE IF EXISTS r4_jtz");
        exec(c, "CREATE TABLE r4_jtz (k TEXT PRIMARY KEY, how TEXT, t TIMESTAMPTZ)");
        System.out.println("  timestamptz column, the insert means 2026-12-03 12:00 in Tokyo (epoch " + TOKYO_NOON + ")");
        insert(c, "b", "setString(\"2026-12-03 12:00:00\")",
            ps -> ps.setString(3, "2026-12-03 12:00:00"));
        printEpochs(c);
        exec(c, "DROP TABLE IF EXISTS r4_jtz");
    }

    static String withParam(String base, String param) {
        return base + (base.contains("?") ? "&" : "?") + param;
    }

    public static void main(String[] args) throws Exception {
        System.out.println("JVM: user.timezone=" + System.getProperty("user.timezone") + ", default zone "
            + TimeZone.getDefault().getID());
        String base = System.getenv("JDBC_URL");
        String user = System.getenv("DB_USER");
        String pass = System.getenv("DB_PASS") == null ? "" : System.getenv("DB_PASS");
        String[][] modes = {
            {"(i)", "connect as is", base},
            {"(ii)", "URL with options=-c%20TimeZone=Asia/Tokyo", withParam(base, "options=-c%20TimeZone=Asia/Tokyo")},
            {"(iii)", "connect as is, then SET TIME ZONE 'Asia/Tokyo'", base},
            {"(iv)", "URL with stringtype=unspecified", withParam(base, "stringtype=unspecified")},
        };
        int failed = 0;
        for (String[] m : modes) {
            System.out.println("== " + m[0] + " " + m[1]);
            try (Connection c = DriverManager.getConnection(m[2], user, pass)) {
                System.out.println("  SHOW TimeZone right after connecting: " + show(c));
                if (m[0].equals("(iii)")) {
                    exec(c, "SET TIME ZONE 'Asia/Tokyo'");
                    System.out.println("  SHOW TimeZone after SET TIME ZONE: " + show(c));
                }
                if (m[0].equals("(iv)")) {
                    stringUnspecified(c);
                } else {
                    timestamptzInputs(c);
                    timestampDefaults(c);
                }
            } catch (SQLException e) {
                failed++;
                System.out.println("  error " + e.getSQLState() + " " + firstLine(e));
            }
        }
        System.exit(failed == 0 ? 0 : 1);
    }
}
