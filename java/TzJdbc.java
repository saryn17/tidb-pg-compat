import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.TimeZone;

/**
 * Does a timestamp without an offset land at the right instant when the JVM runs in Asia/Tokyo?
 * pgJDBC sends the JVM's default time zone as the session TimeZone when it connects, so a Java app on a
 * server set to JST gets a session in Asia/Tokyo without any SET TIME ZONE.
 * Each row is meant to be 2026-12-03 12:00 in Tokyo, which is epoch 1796266800 (03:00 UTC).
 * Connection values come from JDBC_URL / DB_USER / DB_PASS. Table r2_jtz.
 */
public class TzJdbc {
    static final long TOKYO_NOON = 1796266800L;

    static void exec(Connection c, String sql) throws SQLException {
        try (Statement st = c.createStatement()) {
            st.execute(sql);
        }
    }

    static void insert(Connection c, String key, String how, Binder b) {
        try (PreparedStatement ps = c.prepareStatement("INSERT INTO r2_jtz (k, how, t) VALUES (?, ?, ?)")) {
            ps.setString(1, key);
            ps.setString(2, how);
            b.bind(ps);
            ps.executeUpdate();
        } catch (SQLException e) {
            System.out.println("  insert " + key + ": error " + e.getSQLState() + " " + e.getMessage());
        }
    }

    interface Binder {
        void bind(PreparedStatement ps) throws SQLException;
    }

    public static void main(String[] args) throws Exception {
        TimeZone.setDefault(TimeZone.getTimeZone("Asia/Tokyo"));
        System.out.println("JVM default time zone: " + TimeZone.getDefault().getID());
        try (Connection c = DriverManager.getConnection(System.getenv("JDBC_URL"), System.getenv("DB_USER"),
                System.getenv("DB_PASS") == null ? "" : System.getenv("DB_PASS"))) {
            try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery("SHOW TimeZone")) {
                rs.next();
                System.out.println("SHOW TimeZone right after connecting: " + rs.getString(1));
            }
            exec(c, "DROP TABLE IF EXISTS r2_jtz");
            exec(c, "CREATE TABLE r2_jtz (k TEXT PRIMARY KEY, how TEXT, t TIMESTAMPTZ)");

            System.out.println("== inserts (each one means 2026-12-03 12:00 in Tokyo)");
            insert(c, "a", "setTimestamp(Timestamp.valueOf(\"2026-12-03 12:00:00\"))",
                ps -> ps.setTimestamp(3, Timestamp.valueOf("2026-12-03 12:00:00")));
            insert(c, "b", "setObject(LocalDateTime 2026-12-03T12:00)",
                ps -> ps.setObject(3, LocalDateTime.of(2026, 12, 3, 12, 0)));
            insert(c, "c", "setObject(OffsetDateTime 2026-12-03T12:00+09:00)",
                ps -> ps.setObject(3, OffsetDateTime.of(2026, 12, 3, 12, 0, 0, 0, ZoneOffset.ofHours(9))));
            insert(c, "d", "setString(\"2026-12-03 12:00:00\") on a timestamptz column",
                ps -> ps.setString(3, "2026-12-03 12:00:00"));
            try {
                exec(c, "INSERT INTO r2_jtz (k, how, t) VALUES ('e', 'literal in the SQL text', '2026-12-03 12:00:00')");
            } catch (SQLException e) {
                System.out.println("  insert e: error " + e.getSQLState() + " " + e.getMessage());
            }
            try {
                exec(c, "INSERT INTO r2_jtz (k, how, t) VALUES ('f', 'now()-style default: LOCALTIMESTAMP', LOCALTIMESTAMP)");
                System.out.println("  (row f holds LOCALTIMESTAMP; only its offset from now() is printed below)");
            } catch (SQLException e) {
                System.out.println("  insert f: error " + e.getSQLState() + " " + e.getMessage());
            }

            System.out.println("== what was stored (expected epoch " + TOKYO_NOON + " for rows a to e)");
            try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery(
                    "SELECT k, how, extract(epoch FROM t)::bigint AS epoch, t::text AS t_text FROM r2_jtz WHERE k <> 'f' ORDER BY k")) {
                while (rs.next()) {
                    long ep = rs.getLong(3);
                    long diffH = (ep - TOKYO_NOON) / 3600;
                    System.out.println("  " + rs.getString(1) + " " + rs.getString(2) + ": epoch " + ep + " ("
                        + (diffH == 0 ? "as meant" : "off by " + diffH + " h") + "), t::text " + rs.getString(4));
                }
            }
            try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery(
                    "SELECT round(extract(epoch FROM (now() - t)) / 3600) AS hours FROM r2_jtz WHERE k = 'f'")) {
                if (rs.next()) {
                    System.out.println("  f LOCALTIMESTAMP into timestamptz: now() - t, rounded to hours = " + rs.getString(1));
                }
            }

            System.out.println("== read back through JDBC (JVM in Asia/Tokyo)");
            try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery(
                    "SELECT k, t FROM r2_jtz WHERE k IN ('a', 'c') ORDER BY k")) {
                while (rs.next()) {
                    System.out.println("  " + rs.getString(1) + ": getTimestamp " + rs.getTimestamp(2)
                        + ", getObject(OffsetDateTime) " + rs.getObject(2, OffsetDateTime.class));
                }
            }
            exec(c, "DROP TABLE IF EXISTS r2_jtz");
        }
    }
}
