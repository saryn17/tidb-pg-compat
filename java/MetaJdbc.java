import java.sql.Connection;
import java.sql.DatabaseMetaData;
import java.sql.DriverManager;
import java.sql.JDBCType;
import java.sql.ResultSet;
import java.sql.ResultSetMetaData;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.Set;
import java.util.TreeMap;

/**
 * DatabaseMetaData calls one at a time. P1Jdbc part 7 ran them in one block, so on TiDB the error from
 * getPrimaryKeys hid the calls after it. Here each call prints its rows for our tables, or its error, and the
 * next call runs anyway. These are the calls that ORMs, migration tools and schema browsers make through pgJDBC.
 * Connection values come from JDBC_URL / DB_USER / DB_PASS. Tables r2_m, r2_m_child.
 */
public class MetaJdbc {
    static final Set<String> MINE = Set.of("r2_m", "r2_m_child");

    interface Call {
        ResultSet open(DatabaseMetaData md) throws SQLException;
    }

    static void exec(Connection c, String sql) throws SQLException {
        try (Statement st = c.createStatement()) {
            st.execute(sql);
        }
    }

    static String jdbcType(int t) {
        try {
            return JDBCType.valueOf(t).getName();
        } catch (IllegalArgumentException e) {
            return "vendor type " + t;
        }
    }

    /** Prints the listed columns of each row whose table column (if any) is one of ours, then the row count.
     *  With no columns listed it prints only the count. */
    static void call(DatabaseMetaData md, String name, String tableCol, String[] cols, Call call) {
        try (ResultSet rs = call.open(md)) {
            ResultSetMetaData rmd = rs.getMetaData();
            int total = 0;
            int shown = 0;
            while (rs.next()) {
                total++;
                if (cols.length == 0 || (tableCol != null && !MINE.contains(rs.getString(tableCol)))) {
                    continue;
                }
                StringBuilder sb = new StringBuilder();
                for (String col : cols) {
                    sb.append(col).append('=').append(rs.getString(col)).append(' ');
                }
                System.out.println("  " + name + ": " + sb.toString().trim());
                shown++;
            }
            System.out.println("  " + name + ": " + (tableCol == null ? total + " rows" : shown + " rows for our tables")
                + ", " + rmd.getColumnCount() + " columns");
        } catch (SQLException e) {
            System.out.println("  " + name + ": error " + e.getSQLState() + " " + e.getMessage().split("\n")[0]);
        }
    }

    public static void main(String[] args) throws Exception {
        try (Connection c = DriverManager.getConnection(System.getenv("JDBC_URL"), System.getenv("DB_USER"),
                System.getenv("DB_PASS") == null ? "" : System.getenv("DB_PASS"))) {
            exec(c, "DROP TABLE IF EXISTS r2_m_child");
            exec(c, "DROP TABLE IF EXISTS r2_m");
            exec(c, "CREATE TABLE r2_m (id INT PRIMARY KEY, code TEXT NOT NULL, ver INT, note TEXT)");
            exec(c, "CREATE UNIQUE INDEX r2_m_code ON r2_m (code)");
            exec(c, "CREATE INDEX r2_m_note ON r2_m (note)");
            exec(c, "CREATE TABLE r2_m_child (id INT, seq INT, m_id INT REFERENCES r2_m (id) ON DELETE CASCADE,"
                + " PRIMARY KEY (id, seq))");
            DatabaseMetaData md = c.getMetaData();

            System.out.println("== schemas and tables");
            call(md, "getSchemas", null, new String[] {}, m -> m.getSchemas());
            call(md, "getTables", "TABLE_NAME", new String[] {"TABLE_NAME", "TABLE_TYPE"},
                m -> m.getTables(null, "public", "r2_m%", new String[] {"TABLE"}));
            call(md, "getColumns", "TABLE_NAME", new String[] {"TABLE_NAME", "COLUMN_NAME", "TYPE_NAME", "NULLABLE"},
                m -> m.getColumns(null, "public", "r2_m", "%"));

            System.out.println("== keys and indexes");
            String[] pk = {"TABLE_NAME", "COLUMN_NAME", "KEY_SEQ", "PK_NAME"};
            call(md, "getPrimaryKeys(r2_m)", "TABLE_NAME", pk, m -> m.getPrimaryKeys(null, "public", "r2_m"));
            call(md, "getPrimaryKeys(r2_m_child)", "TABLE_NAME", pk, m -> m.getPrimaryKeys(null, "public", "r2_m_child"));
            String[] fk = {"FKTABLE_NAME", "FKCOLUMN_NAME", "PKTABLE_NAME", "PKCOLUMN_NAME", "FK_NAME", "PK_NAME",
                "UPDATE_RULE", "DELETE_RULE", "DEFERRABILITY"};
            call(md, "getImportedKeys(r2_m_child)", "FKTABLE_NAME", fk, m -> m.getImportedKeys(null, "public", "r2_m_child"));
            call(md, "getExportedKeys(r2_m)", "FKTABLE_NAME", fk, m -> m.getExportedKeys(null, "public", "r2_m"));
            call(md, "getCrossReference(r2_m, r2_m_child)", "FKTABLE_NAME", fk,
                m -> m.getCrossReference(null, "public", "r2_m", null, "public", "r2_m_child"));
            String[] ix = {"TABLE_NAME", "INDEX_NAME", "NON_UNIQUE", "COLUMN_NAME", "ORDINAL_POSITION", "TYPE"};
            call(md, "getIndexInfo(r2_m, unique=false)", "TABLE_NAME", ix, m -> m.getIndexInfo(null, "public", "r2_m", false, false));
            call(md, "getIndexInfo(r2_m, unique=true)", "TABLE_NAME", ix, m -> m.getIndexInfo(null, "public", "r2_m", true, false));
            call(md, "getBestRowIdentifier(r2_m)", null, new String[] {"COLUMN_NAME", "TYPE_NAME"},
                m -> m.getBestRowIdentifier(null, "public", "r2_m", DatabaseMetaData.bestRowSession, false));
            call(md, "getVersionColumns(r2_m)", null, new String[] {"COLUMN_NAME"}, m -> m.getVersionColumns(null, "public", "r2_m"));

            System.out.println("== privileges, functions, types");
            call(md, "getTablePrivileges(r2_m)", "TABLE_NAME", new String[] {"TABLE_NAME", "PRIVILEGE"},
                m -> m.getTablePrivileges(null, "public", "r2_m"));
            call(md, "getColumnPrivileges(r2_m.code)", "TABLE_NAME", new String[] {"TABLE_NAME", "COLUMN_NAME", "PRIVILEGE"},
                m -> m.getColumnPrivileges(null, "public", "r2_m", "code"));
            call(md, "getFunctions(lower)", null, new String[] {"FUNCTION_NAME"}, m -> m.getFunctions(null, "pg_catalog", "lower"));
            call(md, "getProcedures(lower)", null, new String[] {"PROCEDURE_NAME"}, m -> m.getProcedures(null, "pg_catalog", "lower"));
            Set<String> wanted = Set.of("int2", "int4", "int8", "text", "numeric", "timestamptz", "bool");
            try (ResultSet rs = md.getTypeInfo()) {
                TreeMap<String, String> found = new TreeMap<>();
                int total = 0;
                while (rs.next()) {
                    total++;
                    if (wanted.contains(rs.getString("TYPE_NAME"))) {
                        found.put(rs.getString("TYPE_NAME"), jdbcType(rs.getInt("DATA_TYPE")));
                    }
                }
                System.out.println("  getTypeInfo: " + (total > 0 ? "some rows" : "no rows") + "; of the " + wanted.size()
                    + " checked names, found " + found);
            } catch (SQLException e) {
                System.out.println("  getTypeInfo: error " + e.getSQLState() + " " + e.getMessage().split("\n")[0]);
            }

            exec(c, "DROP TABLE IF EXISTS r2_m_child");
            exec(c, "DROP TABLE IF EXISTS r2_m");
        }
    }
}
