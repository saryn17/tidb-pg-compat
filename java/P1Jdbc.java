import java.sql.Connection;
import java.sql.DatabaseMetaData;
import java.sql.DriverManager;
import java.sql.JDBCType;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.ResultSetMetaData;
import java.sql.SQLException;
import java.sql.Statement;
import java.time.OffsetDateTime;
import java.util.Set;
import java.util.TreeMap;

/**
 * P1 of the round 2 brief, seen from JDBC (pgJDBC). Each part prints what the driver returned,
 * or the SQLSTATE and message of the error, and goes on.
 *  1. ENUM: Java class of getObject, getString, column type name; setString against an ENUM (3.3)
 *  2. ResultSetMetaData of expressions over SMALLINT, CHAR, REAL and NUMERIC columns (3.4)
 *  3. getShort() on a value outside the SMALLINT range (3.4)
 *  4. setQueryTimeout(2) on pg_sleep(30): does the cancel request stop it (5.8)
 *  5. one PreparedStatement run 7 times (pgJDBC switches to a server-side statement on the 5th),
 *     then ALTER TABLE adds a column, then the same statement runs twice more (5.8)
 *  6. timestamptz through JDBC with the session time zone set to Asia/Tokyo (5.6)
 *  7. DatabaseMetaData: getTables, getColumns, getPrimaryKeys, getImportedKeys, getIndexInfo, getTypeInfo (3.5)
 * Connection values come from JDBC_URL / DB_USER / DB_PASS. Tables r2_j, r2_j_child, r2_jps; type r2_j_prio.
 */
public class P1Jdbc {
    static final String URL = System.getenv("JDBC_URL");
    static final String USER = System.getenv("DB_USER");
    static final String PASS = System.getenv("DB_PASS");

    static void exec(Connection c, String sql) throws SQLException {
        try (Statement st = c.createStatement()) {
            st.execute(sql);
        }
    }

    static String err(SQLException e) {
        return "error " + e.getSQLState() + " " + e.getMessage().replace("\n", " / ");
    }

    static String jdbcType(int t) {
        try {
            return JDBCType.valueOf(t).getName();
        } catch (IllegalArgumentException e) {
            return "vendor type " + t;
        }
    }

    interface Part {
        void run(Connection c) throws Exception;
    }

    static void part(Connection c, String title, Part p) {
        System.out.println("== " + title);
        try {
            p.run(c);
        } catch (SQLException e) {
            System.out.println("  " + err(e));
        } catch (Exception e) {
            System.out.println("  " + e);
        }
    }

    public static void main(String[] args) throws Exception {
        try (Connection c = DriverManager.getConnection(URL, USER, PASS == null ? "" : PASS)) {
            exec(c, "DROP TABLE IF EXISTS r2_j_child");
            exec(c, "DROP TABLE IF EXISTS r2_j");
            exec(c, "DROP TABLE IF EXISTS r2_jps");
            exec(c, "DROP TYPE IF EXISTS r2_j_prio");
            exec(c, "CREATE TYPE r2_j_prio AS ENUM ('low', 'medium', 'high')");
            exec(c, "CREATE TABLE r2_j (id SERIAL PRIMARY KEY, v SMALLINT, p r2_j_prio, c CHAR(3), r REAL,"
                + " n NUMERIC(10,2), t TIMESTAMPTZ, vc VARCHAR(20) NOT NULL DEFAULT 'x')");
            exec(c, "CREATE INDEX r2_j_vc ON r2_j (vc)");
            exec(c, "CREATE TABLE r2_j_child (id INT PRIMARY KEY, j_id INT REFERENCES r2_j (id) ON DELETE CASCADE)");
            exec(c, "INSERT INTO r2_j (v, p, c, r, n, t) VALUES (32767, 'high', 'a', 0.1, 1.25, '2026-12-03 12:00:00+00')");

            part(c, "1. ENUM through JDBC", P1Jdbc::enumPart);
            part(c, "2. ResultSetMetaData of expressions", P1Jdbc::typesPart);
            part(c, "3. getShort() outside the SMALLINT range", P1Jdbc::getShortPart);
            part(c, "4. setQueryTimeout(2) on SELECT pg_sleep(30)", P1Jdbc::timeoutPart);
            part(c, "5. PreparedStatement 7 times, ALTER TABLE, then 2 more times", P1Jdbc::preparedPart);
            part(c, "6. timestamptz with SET TIME ZONE 'Asia/Tokyo' (the JVM runs in UTC)", P1Jdbc::timestampPart);
            part(c, "7. DatabaseMetaData", P1Jdbc::metadataPart);

            exec(c, "DROP TABLE IF EXISTS r2_j_child");
            exec(c, "DROP TABLE IF EXISTS r2_j");
            exec(c, "DROP TABLE IF EXISTS r2_jps");
            exec(c, "DROP TYPE IF EXISTS r2_j_prio");
        }
    }

    static void describe(ResultSet rs) throws SQLException {
        ResultSetMetaData md = rs.getMetaData();
        boolean row = rs.next();
        for (int i = 1; i <= md.getColumnCount(); i++) {
            String value;
            if (!row) {
                value = "(no row)";
            } else {
                Object o = rs.getObject(i);
                value = o == null ? "null" : o.getClass().getName() + " " + o;
            }
            System.out.println("  " + md.getColumnLabel(i) + ": getColumnType " + jdbcType(md.getColumnType(i))
                + ", getColumnTypeName " + md.getColumnTypeName(i) + ", getColumnClassName " + md.getColumnClassName(i)
                + ", getObject " + value);
        }
    }

    static void enumPart(Connection c) throws SQLException {
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery("SELECT p, p::text AS p_text FROM r2_j")) {
            describe(rs);
        }
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery("SELECT p FROM r2_j")) {
            rs.next();
            System.out.println("  getString: " + rs.getString(1));
        }
        try (PreparedStatement ps = c.prepareStatement("SELECT count(*) FROM r2_j WHERE p = ?")) {
            ps.setString(1, "high");
            try (ResultSet rs = ps.executeQuery()) {
                rs.next();
                System.out.println("  WHERE p = ? with setString(\"high\"): " + rs.getLong(1));
            }
        } catch (SQLException e) {
            System.out.println("  WHERE p = ? with setString(\"high\"): " + err(e));
        }
        try (PreparedStatement ps = c.prepareStatement("SELECT count(*) FROM r2_j WHERE p = ?::r2_j_prio")) {
            ps.setString(1, "high");
            try (ResultSet rs = ps.executeQuery()) {
                rs.next();
                System.out.println("  WHERE p = ?::r2_j_prio with setString(\"high\"): " + rs.getLong(1));
            }
        } catch (SQLException e) {
            System.out.println("  WHERE p = ?::r2_j_prio with setString(\"high\"): " + err(e));
        }
    }

    static void typesPart(Connection c) throws SQLException {
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery(
                "SELECT v, v::smallint AS cast_v, v + 1 AS plus_1, c, r, n FROM r2_j")) {
            describe(rs);
        }
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery(
                "SELECT sum(v) AS sum_v, avg(v) AS avg_v, count(*) AS count_all, max(v) AS max_v FROM r2_j")) {
            describe(rs);
        }
    }

    static void getShortPart(Connection c) {
        for (String sql : new String[] {"SELECT v FROM r2_j", "SELECT v + 1 AS v_plus_1 FROM r2_j",
                "SELECT 40000::smallint AS cast_40000"}) {
            try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery(sql)) {
                rs.next();
                String type = rs.getMetaData().getColumnTypeName(1);
                String asShort;
                try {
                    asShort = String.valueOf(rs.getShort(1));
                } catch (SQLException e) {
                    asShort = err(e);
                }
                System.out.println("  " + sql + " -> type " + type + ", getString " + rs.getString(1) + ", getShort " + asShort);
            } catch (SQLException e) {
                System.out.println("  " + sql + " -> " + err(e));
            }
        }
    }

    static void timeoutPart(Connection c) throws SQLException {
        long t0 = System.nanoTime();
        try (Statement st = c.createStatement()) {
            st.setQueryTimeout(2);
            st.executeQuery("SELECT pg_sleep(30)").close();
            System.out.println("  returned normally");
        } catch (SQLException e) {
            System.out.println("  " + err(e));
        }
        long secs = Math.round((System.nanoTime() - t0) / 1e9);
        System.out.println("  elapsed, rounded to whole seconds: " + secs);
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery("SELECT 1")) {
            rs.next();
            System.out.println("  the connection still works: SELECT 1 -> " + rs.getInt(1));
        }
    }

    static void preparedPart(Connection c) throws SQLException {
        exec(c, "CREATE TABLE r2_jps (id INT PRIMARY KEY, a TEXT)");
        exec(c, "INSERT INTO r2_jps VALUES (1, 'one')");
        try (PreparedStatement ps = c.prepareStatement("SELECT * FROM r2_jps WHERE id = ?")) {
            for (int i = 1; i <= 9; i++) {
                if (i == 8) {
                    exec(c, "ALTER TABLE r2_jps ADD COLUMN b TEXT DEFAULT 'bee'");
                    System.out.println("  ALTER TABLE r2_jps ADD COLUMN b TEXT DEFAULT 'bee'");
                }
                ps.setInt(1, 1);
                try (ResultSet rs = ps.executeQuery()) {
                    ResultSetMetaData md = rs.getMetaData();
                    StringBuilder sb = new StringBuilder();
                    while (rs.next()) {
                        for (int k = 1; k <= md.getColumnCount(); k++) {
                            sb.append(md.getColumnLabel(k)).append('=').append(rs.getString(k)).append(' ');
                        }
                    }
                    System.out.println("  execution " + i + ": " + md.getColumnCount() + " columns, " + sb.toString().trim());
                } catch (SQLException e) {
                    System.out.println("  execution " + i + ": " + err(e));
                }
            }
        }
    }

    static void timestampPart(Connection c) throws SQLException {
        exec(c, "SET TIME ZONE 'Asia/Tokyo'");
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery("SELECT t, t::text AS t_text FROM r2_j")) {
            rs.next();
            System.out.println("  getString: " + rs.getString(1));
            System.out.println("  t::text: " + rs.getString(2));
            System.out.println("  getObject(OffsetDateTime): " + rs.getObject(1, OffsetDateTime.class));
            System.out.println("  getTimestamp().toInstant(): " + rs.getTimestamp(1).toInstant());
        }
        try (PreparedStatement ps = c.prepareStatement("SELECT ?::timestamptz::text")) {
            ps.setObject(1, OffsetDateTime.parse("2026-12-03T21:00:00+09:00"));
            try (ResultSet rs = ps.executeQuery()) {
                rs.next();
                System.out.println("  setObject(OffsetDateTime 2026-12-03T21:00+09:00) read back as text: " + rs.getString(1));
            }
        }
        exec(c, "RESET TIME ZONE");
    }

    static void metadataPart(Connection c) throws SQLException {
        DatabaseMetaData md = c.getMetaData();
        System.out.println("  getDatabaseProductName: " + md.getDatabaseProductName());
        System.out.println("  getDatabaseMajorVersion.Minor: " + md.getDatabaseMajorVersion() + "." + md.getDatabaseMinorVersion());
        Set<String> mine = Set.of("r2_j", "r2_j_child", "r2_jps");
        try (ResultSet rs = md.getTables(null, "public", "r2%", new String[] {"TABLE"})) {
            while (rs.next()) {
                if (mine.contains(rs.getString("TABLE_NAME"))) {
                    System.out.println("  getTables: " + rs.getString("TABLE_NAME") + " " + rs.getString("TABLE_TYPE"));
                }
            }
        }
        try (ResultSet rs = md.getColumns(null, "public", "r2_j", "%")) {
            while (rs.next()) {
                System.out.println("  getColumns: " + rs.getString("COLUMN_NAME") + " DATA_TYPE " + jdbcType(rs.getInt("DATA_TYPE"))
                    + " TYPE_NAME " + rs.getString("TYPE_NAME") + " COLUMN_SIZE " + rs.getString("COLUMN_SIZE")
                    + " DECIMAL_DIGITS " + rs.getString("DECIMAL_DIGITS") + " NULLABLE " + rs.getInt("NULLABLE")
                    + " COLUMN_DEF " + rs.getString("COLUMN_DEF") + " IS_AUTOINCREMENT " + rs.getString("IS_AUTOINCREMENT"));
            }
        }
        try (ResultSet rs = md.getPrimaryKeys(null, "public", "r2_j")) {
            while (rs.next()) {
                System.out.println("  getPrimaryKeys: " + rs.getString("COLUMN_NAME") + " KEY_SEQ " + rs.getInt("KEY_SEQ")
                    + " PK_NAME " + rs.getString("PK_NAME"));
            }
        }
        try (ResultSet rs = md.getImportedKeys(null, "public", "r2_j_child")) {
            while (rs.next()) {
                System.out.println("  getImportedKeys: " + rs.getString("FKCOLUMN_NAME") + " -> " + rs.getString("PKTABLE_NAME")
                    + "." + rs.getString("PKCOLUMN_NAME") + " FK_NAME " + rs.getString("FK_NAME") + " PK_NAME " + rs.getString("PK_NAME")
                    + " UPDATE_RULE " + rs.getInt("UPDATE_RULE") + " DELETE_RULE " + rs.getInt("DELETE_RULE")
                    + " DEFERRABILITY " + rs.getInt("DEFERRABILITY"));
            }
        }
        try (ResultSet rs = md.getIndexInfo(null, "public", "r2_j", false, false)) {
            while (rs.next()) {
                System.out.println("  getIndexInfo: " + rs.getString("INDEX_NAME") + " NON_UNIQUE " + rs.getBoolean("NON_UNIQUE")
                    + " COLUMN_NAME " + rs.getString("COLUMN_NAME") + " ORDINAL_POSITION " + rs.getInt("ORDINAL_POSITION")
                    + " TYPE " + rs.getInt("TYPE"));
            }
        }
        Set<String> wanted = Set.of("int2", "int4", "int8", "bpchar", "varchar", "text", "float4", "float8", "numeric",
            "timestamptz", "date", "bool", "jsonb", "bytea", "uuid", "r2_j_prio");
        TreeMap<String, String> found = new TreeMap<>();
        int total = 0;
        try (ResultSet rs = md.getTypeInfo()) {
            while (rs.next()) {
                total++;
                String name = rs.getString("TYPE_NAME");
                if (wanted.contains(name)) {
                    found.put(name, jdbcType(rs.getInt("DATA_TYPE")));
                }
            }
        }
        System.out.println("  getTypeInfo: " + (total > 0 ? "some rows" : "no rows") + "; of the " + wanted.size()
            + " checked names, found " + found);
    }
}
