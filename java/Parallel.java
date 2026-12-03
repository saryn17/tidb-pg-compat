import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Parallel workloads. Each thread has its own connection. Prints the final state and the count of
 * each outcome; no timings, so the data part can be compared between runs.
 *
 *   java Parallel.java <mode> <threads> <iterations>
 *
 * modes
 *   counter        autocommit UPDATE n = n + 1                      expect n = threads * iterations
 *   counter-rc     BEGIN (RC); UPDATE n = n + 1; COMMIT              same
 *   counter-rr     BEGIN (RR); SELECT n; UPDATE n = n + 1; COMMIT    n = number of successful commits
 *   lost-update    BEGIN (RC); SELECT n; UPDATE n = <read + 1>; COMMIT   lost updates expected on PostgreSQL too
 *   stock          autocommit UPDATE qty = qty - 1 WHERE qty > 0; qty starts at threads * iterations / 2
 *   stock-rc       the same inside BEGIN (RC) ... COMMIT
 *   stock-rr       the same inside BEGIN (RR) ... COMMIT
 *   upsert         autocommit INSERT ... ON CONFLICT (k) DO UPDATE SET n = n + 1, k in 1..5
 */
public class Parallel {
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

    static long one(Connection c, String sql) throws SQLException {
        try (Statement st = c.createStatement(); ResultSet rs = st.executeQuery(sql)) {
            rs.next();
            return rs.getLong(1);
        }
    }

    static final Map<String, AtomicInteger> outcomes = new ConcurrentHashMap<>();

    static void count(String what) {
        outcomes.computeIfAbsent(what, k -> new AtomicInteger()).incrementAndGet();
    }

    static String where(String step, SQLException e) {
        return step + " " + e.getSQLState();
    }

    interface Work {
        void run(Connection c, int thread, int i) throws SQLException;
    }

    public static void main(String[] args) throws Exception {
        String mode = args[0];
        int threads = Integer.parseInt(args[1]);
        int iters = Integer.parseInt(args[2]);
        if (threads > 8) {
            throw new IllegalArgumentException("at most 8 threads");
        }
        int stock = threads * iters / 2;
        try (Connection c = open()) {
            exec(c, "DROP TABLE IF EXISTS r2_par");
            exec(c, "CREATE TABLE r2_par (id INT PRIMARY KEY, n BIGINT NOT NULL)");
            exec(c, "INSERT INTO r2_par VALUES (1, " + (mode.startsWith("stock") ? stock : 0) + ")");
            exec(c, "DROP TABLE IF EXISTS r2_par_kv");
            exec(c, "CREATE TABLE r2_par_kv (k INT PRIMARY KEY, n BIGINT NOT NULL)");
        }
        Work w = switch (mode) {
            case "counter" -> (c, t, i) -> {
                try {
                    exec(c, "UPDATE r2_par SET n = n + 1 WHERE id = 1");
                    count("ok");
                } catch (SQLException e) {
                    count(where("UPDATE", e));
                }
            };
            case "counter-rc", "counter-rr" -> {
                int level = mode.endsWith("rr") ? Connection.TRANSACTION_REPEATABLE_READ : Connection.TRANSACTION_READ_COMMITTED;
                yield (c, t, i) -> tx(c, level, mode.endsWith("rr"), "UPDATE r2_par SET n = n + 1 WHERE id = 1", false);
            }
            case "lost-update" -> (c, t, i) -> {
                c.setAutoCommit(false);
                c.setTransactionIsolation(Connection.TRANSACTION_READ_COMMITTED);
                String step = "SELECT";
                try {
                    long n = one(c, "SELECT n FROM r2_par WHERE id = 1");
                    step = "UPDATE";
                    exec(c, "UPDATE r2_par SET n = " + (n + 1) + " WHERE id = 1");
                    step = "COMMIT";
                    c.commit();
                    count("committed");
                } catch (SQLException e) {
                    count(where(step, e));
                    c.rollback();
                }
            };
            case "stock" -> (c, t, i) -> {
                try (Statement st = c.createStatement()) {
                    int n = st.executeUpdate("UPDATE r2_par SET n = n - 1 WHERE id = 1 AND n > 0");
                    count(n == 1 ? "took one (UPDATE 1)" : "sold out (UPDATE " + n + ")");
                } catch (SQLException e) {
                    count(where("UPDATE", e));
                }
            };
            case "stock-rc", "stock-rr" -> {
                int level = mode.endsWith("rr") ? Connection.TRANSACTION_REPEATABLE_READ : Connection.TRANSACTION_READ_COMMITTED;
                yield (c, t, i) -> tx(c, level, false, "UPDATE r2_par SET n = n - 1 WHERE id = 1 AND n > 0", true);
            }
            case "upsert" -> (c, t, i) -> {
                try (PreparedStatement ps = c.prepareStatement(
                        "INSERT INTO r2_par_kv VALUES (?, 1) ON CONFLICT (k) DO UPDATE SET n = r2_par_kv.n + 1")) {
                    ps.setInt(1, 1 + (t + i) % 5);
                    ps.executeUpdate();
                    count("ok");
                } catch (SQLException e) {
                    count(where("UPSERT", e));
                }
            };
            default -> throw new IllegalArgumentException(mode);
        };

        CountDownLatch start = new CountDownLatch(1);
        List<Thread> ts = new ArrayList<>();
        for (int t = 0; t < threads; t++) {
            final int tt = t;
            Thread th = new Thread(() -> {
                try (Connection c = open()) {
                    start.await();
                    for (int i = 0; i < iters; i++) {
                        w.run(c, tt, i);
                    }
                } catch (Exception e) {
                    count("thread died: " + e);
                }
            });
            th.start();
            ts.add(th);
        }
        start.countDown();
        for (Thread th : ts) {
            th.join();
        }

        System.out.println("mode " + mode + ", threads " + threads + ", iterations " + iters
            + (mode.startsWith("stock") ? ", initial qty " + stock : ""));
        Map<String, Integer> sorted = new TreeMap<>();
        outcomes.forEach((k, v) -> sorted.put(k, v.get()));
        sorted.forEach((k, v) -> System.out.println("  " + k + ": " + v));
        try (Connection c = open()) {
            if (mode.equals("upsert")) {
                System.out.println("  rows " + one(c, "SELECT count(*) FROM r2_par_kv")
                    + ", sum(n) " + one(c, "SELECT coalesce(sum(n), 0) FROM r2_par_kv")
                    + " (expected sum " + threads * iters + ")");
            } else {
                long n = one(c, "SELECT n FROM r2_par WHERE id = 1");
                System.out.println("  final n " + n);
                int good = sorted.getOrDefault("ok", 0) + sorted.getOrDefault("committed", 0)
                    + sorted.getOrDefault("took one (UPDATE 1)", 0);
                if (mode.startsWith("stock")) {
                    System.out.println("  check: final n = initial - successes ? " + (n == stock - good)
                        + "; final n >= 0 ? " + (n >= 0));
                } else if (!mode.equals("lost-update")) {
                    System.out.println("  check: final n = successes ? " + (n == good));
                } else {
                    System.out.println("  lost updates: " + (good - n));
                }
            }
        }
    }

    /** One transaction around `sql`. For stock, success means UPDATE 1 and a good COMMIT. */
    static void tx(Connection c, int level, boolean readFirst, String sql, boolean stock) throws SQLException {
        c.setAutoCommit(false);
        c.setTransactionIsolation(level);
        String step = "SELECT";
        int n = -1;
        try {
            if (readFirst) {
                one(c, "SELECT n FROM r2_par WHERE id = 1");
            }
            step = "UPDATE";
            try (Statement st = c.createStatement()) {
                n = st.executeUpdate(sql);
            }
            step = "COMMIT";
            c.commit();
            if (stock) {
                count(n == 1 ? "took one (UPDATE 1)" : "sold out (UPDATE " + n + ")");
            } else {
                count("committed");
            }
        } catch (SQLException e) {
            count(where(step, e) + (n >= 0 ? " after UPDATE " + n : ""));
            c.rollback();
        }
    }
}
