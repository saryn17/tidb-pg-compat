"""Multi-session scenarios. Case 5, 6, 7-1 and 7-2 are copied from the brief's step tables;
the others are this repository's own. selftest-* exist only to check harness/run_two.py.

A step is (step number, session, sql). Two special values:
  AWAIT               record the result of the session's step that is still waiting
  COMMIT_OR_ROLLBACK  COMMIT if the session's previous step had no ERROR, else ROLLBACK
"""
AWAIT = "@AWAIT"
COMMIT_OR_ROLLBACK = "@COMMIT_OR_ROLLBACK"

DOCTORS_PREP = """DROP TABLE IF EXISTS doctors;
CREATE TABLE doctors (name TEXT PRIMARY KEY, on_call BOOLEAN NOT NULL);
INSERT INTO doctors VALUES ('alice', true), ('bob', true);
"""

ACCOUNTS_PREP = """DROP TABLE IF EXISTS accounts;
CREATE TABLE accounts (id INT PRIMARY KEY, balance INT NOT NULL);
INSERT INTO accounts VALUES (1, 100);
"""


def case5(level: str):
    return DOCTORS_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "A", "SELECT count(*) FROM doctors WHERE on_call;"),
        (4, "B", "SELECT count(*) FROM doctors WHERE on_call;"),
        (5, "A", "UPDATE doctors SET on_call = false WHERE name = 'alice';"),
        (6, "B", "UPDATE doctors SET on_call = false WHERE name = 'bob';"),
        (7, "A", "COMMIT;"),
        (8, "B", "COMMIT;"),
        (9, "A", "SELECT * FROM doctors;"),
    ]


def case6(level: str):
    return DOCTORS_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "A", "SELECT name FROM doctors WHERE on_call FOR UPDATE;"),
        (4, "B", "SELECT name FROM doctors WHERE on_call FOR UPDATE;"),
        (5, "A", "UPDATE doctors SET on_call = false WHERE name = 'alice';"),
        (6, "A", "COMMIT;"),
        (7, "B", AWAIT),
        (8, "B", "ROLLBACK;"),
    ]


def _case7(level: str, set_a: str, set_b: str):
    return ACCOUNTS_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "A", "SELECT balance FROM accounts WHERE id = 1;"),
        (4, "B", "SELECT balance FROM accounts WHERE id = 1;"),
        (5, "A", f"UPDATE accounts SET balance = {set_a} WHERE id = 1;"),
        (6, "B", f"UPDATE accounts SET balance = {set_b} WHERE id = 1;"),
        (7, "A", "COMMIT;"),
        (8, "B", AWAIT),
        (8, "B", COMMIT_OR_ROLLBACK),
        (9, "A", "SELECT balance FROM accounts WHERE id = 1;"),
    ]


def case7_1(level: str):
    return _case7(level, "90", "80")


def case7_2(level: str):
    return _case7(level, "balance - 10", "balance - 20")


# Not in the brief: follow-ups to narrow down what TiDB returned in case6 RR.
# Step numbers here are this file's own sequence, not the brief's.

def case6_detail(level: str):
    """case6, but show on_call, read again without a lock, then take bob off call and commit."""
    return DOCTORS_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "A", "SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;"),
        (4, "B", "SELECT name, on_call FROM doctors WHERE on_call FOR UPDATE;"),
        (5, "A", "UPDATE doctors SET on_call = false WHERE name = 'alice';"),
        (6, "A", "COMMIT;"),
        (7, "B", AWAIT),
        (8, "B", "SELECT name, on_call FROM doctors ORDER BY name;"),
        (9, "B", "UPDATE doctors SET on_call = false WHERE name = 'bob';"),
        (10, "B", COMMIT_OR_ROLLBACK),
        (11, "A", "SELECT name, on_call FROM doctors ORDER BY name;"),
    ]


T_LOCK_PREP = """DROP TABLE IF EXISTS t_lock;
CREATE TABLE t_lock (id INT PRIMARY KEY, v INT NOT NULL);
INSERT INTO t_lock VALUES (1, 0);
"""


def mr_forupdate(level: str):
    """One row. B locks it with a WHERE that only the old version matches, while A changes it."""
    return T_LOCK_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "A", "UPDATE t_lock SET v = 1 WHERE id = 1;"),
        (4, "B", "SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;"),
        (5, "A", "COMMIT;"),
        (6, "B", AWAIT),
        (7, "B", "SELECT id, v FROM t_lock;"),
        (8, "B", "UPDATE t_lock SET v = v + 10 WHERE id = 1;"),
        (9, "B", COMMIT_OR_ROLLBACK),
        (10, "A", "SELECT id, v FROM t_lock;"),
    ]


def mr_forupdate_nowrite(level: str):
    """mr-forupdate, but B writes nothing after the lock and commits."""
    return T_LOCK_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "A", "UPDATE t_lock SET v = 1 WHERE id = 1;"),
        (4, "B", "SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;"),
        (5, "A", "COMMIT;"),
        (6, "B", AWAIT),
        (7, "B", COMMIT_OR_ROLLBACK),
        (8, "A", "SELECT id, v FROM t_lock;"),
    ]


# ---------------------------------------------------------------------------
# Round 2. Names start with r2-. Each pins down one question; see PLAN.md (P0-3, 3.2).
# ---------------------------------------------------------------------------

def r2_c7_returning(level: str):
    """Case 7-2 with RETURNING and a SELECT inside B's transaction: what B sees before COMMIT."""
    return ACCOUNTS_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "A", "SELECT balance FROM accounts WHERE id = 1;"),
        (4, "B", "SELECT balance FROM accounts WHERE id = 1;"),
        (5, "A", "UPDATE accounts SET balance = balance - 10 WHERE id = 1 RETURNING balance;"),
        (6, "B", "UPDATE accounts SET balance = balance - 20 WHERE id = 1 RETURNING balance;"),
        (7, "A", "COMMIT;"),
        (8, "B", AWAIT),
        (9, "B", "SELECT balance FROM accounts WHERE id = 1;"),
        (10, "B", COMMIT_OR_ROLLBACK),
        (11, "A", "SELECT balance FROM accounts WHERE id = 1;"),
    ]


def _t_lock_wait(level: str, a_step: str, b_lock: str, a_end: str = "COMMIT;", b_write: bool = True):
    """mr-forupdate shape. A does a_step, B runs b_lock (may wait), A ends, B reads, maybe writes, ends."""
    steps = [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "A", a_step),
        (4, "B", b_lock),
        (5, "A", a_end),
        (6, "B", AWAIT),
        (7, "B", "SELECT id, v FROM t_lock;"),
    ]
    if b_write:
        steps.append((8, "B", "UPDATE t_lock SET v = v + 10 WHERE id = 1 RETURNING v;"))
        steps.append((9, "B", "SELECT id, v FROM t_lock;"))
    steps.append((10, "B", COMMIT_OR_ROLLBACK))
    steps.append((11, "A", "SELECT id, v FROM t_lock;"))
    return T_LOCK_PREP, steps


A_UPDATE = "UPDATE t_lock SET v = 1 WHERE id = 1;"
B_FOR_UPDATE_V0 = "SELECT id, v FROM t_lock WHERE v = 0 FOR UPDATE;"


def r2_mr_returning(level: str):
    """mr-forupdate with RETURNING on B's UPDATE and a SELECT after it."""
    return _t_lock_wait(level, A_UPDATE, B_FOR_UPDATE_V0)


def r2_cx_plain(level: str):
    """Control: B reads without FOR UPDATE, then writes."""
    return _t_lock_wait(level, A_UPDATE, "SELECT id, v FROM t_lock WHERE v = 0;")


def r2_cx_plain_nowrite(level: str):
    """Control: B reads without FOR UPDATE and commits without writing."""
    return _t_lock_wait(level, A_UPDATE, "SELECT id, v FROM t_lock WHERE v = 0;", b_write=False)


def r2_cx_rollback(level: str):
    """Control: A rolls back instead of committing."""
    return _t_lock_wait(level, A_UPDATE, B_FOR_UPDATE_V0, a_end="ROLLBACK;")


def r2_cx_lockonly(level: str):
    """Control: A only locks the row (FOR UPDATE) and commits without changing it."""
    return _t_lock_wait(level, "SELECT id, v FROM t_lock WHERE id = 1 FOR UPDATE;", B_FOR_UPDATE_V0)


def r2_cx_after_commit(level: str):
    """Control: A changes and commits the row after B's BEGIN but before B's first statement."""
    return T_LOCK_PREP, [
        (1, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "A", A_UPDATE),
        (3, "B", B_FOR_UPDATE_V0),
        (4, "B", "SELECT id, v FROM t_lock;"),
        (5, "B", COMMIT_OR_ROLLBACK),
        (6, "A", "SELECT id, v FROM t_lock;"),
    ]


def r2_cx_after_commit_plain(level: str):
    """Control: as r2-cx-after-commit, B's first statement is a plain SELECT."""
    return T_LOCK_PREP, [
        (1, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "A", A_UPDATE),
        (3, "B", "SELECT id, v FROM t_lock;"),
        (4, "B", COMMIT_OR_ROLLBACK),
        (5, "A", "SELECT id, v FROM t_lock;"),
    ]


def _t_lock_changed(level: str, b_lock: str):
    """No waiting: B takes its snapshot, A changes and commits the row, then B locks it and commits without writing."""
    return T_LOCK_PREP, [
        (1, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", "SELECT id, v FROM t_lock;"),
        (3, "A", A_UPDATE),
        (4, "B", b_lock),
        (5, "B", "SELECT id, v FROM t_lock;"),
        (6, "B", COMMIT_OR_ROLLBACK),
        (7, "A", "SELECT id, v FROM t_lock;"),
    ]


def r2_cx_c_lock(level: str):
    """Does B hold the row lock after its FOR UPDATE returns? Session C updates the row meanwhile."""
    return T_LOCK_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "A", A_UPDATE),
        (4, "B", "SELECT id, v FROM t_lock WHERE id = 1 FOR UPDATE;"),
        (5, "A", "COMMIT;"),
        (6, "B", AWAIT),
        (7, "C", "UPDATE t_lock SET v = v + 100 WHERE id = 1;"),
        (8, "B", "SELECT id, v FROM t_lock;"),
        (9, "B", COMMIT_OR_ROLLBACK),
        (10, "C", AWAIT),
        (11, "A", "SELECT id, v FROM t_lock;"),
    ]


def r2_cx_lock_other(level: str):
    """Case 6 hypothesis, control: B locks only bob; A changes alice and commits; B updates bob and commits."""
    return DOCTORS_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "B", "SELECT name, on_call FROM doctors WHERE name = 'bob' FOR UPDATE;"),
        (4, "A", "UPDATE doctors SET on_call = false WHERE name = 'alice';"),
        (5, "A", "COMMIT;"),
        (6, "B", "UPDATE doctors SET on_call = false WHERE name = 'bob';"),
        (7, "B", COMMIT_OR_ROLLBACK),
        (8, "A", "SELECT name, on_call FROM doctors ORDER BY name;"),
    ]


def r2_cx_lock_changed(level: str):
    """Case 6 hypothesis: B locks alice after A changed and committed it (no waiting), writes nothing, commits."""
    return DOCTORS_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "B", "SELECT name, on_call FROM doctors ORDER BY name;"),
        (4, "A", "UPDATE doctors SET on_call = false WHERE name = 'alice';"),
        (5, "A", "COMMIT;"),
        (6, "B", "SELECT name, on_call FROM doctors WHERE name = 'alice' FOR UPDATE;"),
        (7, "B", COMMIT_OR_ROLLBACK),
        (8, "A", "SELECT name, on_call FROM doctors ORDER BY name;"),
    ]


LOCK_KINDS = {"update": "FOR UPDATE", "nokey": "FOR NO KEY UPDATE", "share": "FOR SHARE",
              "keyshare": "FOR KEY SHARE", "nowait": "FOR UPDATE NOWAIT", "skip": "FOR UPDATE SKIP LOCKED"}


def _lock_wait_kind(kind: str):
    return lambda level: _t_lock_wait(level, A_UPDATE, f"SELECT id, v FROM t_lock WHERE v = 0 {LOCK_KINDS[kind]};")


def _lock_changed_kind(kind: str):
    return lambda level: _t_lock_changed(level, f"SELECT id, v FROM t_lock WHERE v = 0 {LOCK_KINDS[kind]};")


ITEMS_PREP = """DROP TABLE IF EXISTS r2_items;
CREATE TABLE r2_items (id INT PRIMARY KEY, qty INT NOT NULL, version INT NOT NULL);
INSERT INTO r2_items VALUES (1, 1, 0);
"""

TAKE_ONE = "UPDATE r2_items SET qty = qty - 1 WHERE id = 1 AND qty > 0 RETURNING qty;"


def r2_stock(level: str):
    """Conditional decrement. Both sessions take the last item; B's UPDATE waits for A."""
    return ITEMS_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "A", TAKE_ONE),
        (4, "B", TAKE_ONE),
        (5, "A", "COMMIT;"),
        (6, "B", AWAIT),
        (7, "B", "SELECT qty FROM r2_items WHERE id = 1;"),
        (8, "B", COMMIT_OR_ROLLBACK),
        (9, "A", "SELECT qty FROM r2_items WHERE id = 1;"),
    ]


def r2_stock_read(level: str):
    """Conditional decrement after both read qty = 1; A commits before B's UPDATE (no waiting)."""
    return ITEMS_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "A", "SELECT qty FROM r2_items WHERE id = 1;"),
        (4, "B", "SELECT qty FROM r2_items WHERE id = 1;"),
        (5, "A", TAKE_ONE),
        (6, "A", "COMMIT;"),
        (7, "B", TAKE_ONE),
        (8, "B", "SELECT qty FROM r2_items WHERE id = 1;"),
        (9, "B", COMMIT_OR_ROLLBACK),
        (10, "A", "SELECT qty FROM r2_items WHERE id = 1;"),
    ]


def r2_version(level: str):
    """Optimistic locking with a version column, as JPA @Version does. Both read version 0."""
    return ITEMS_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "A", "SELECT qty, version FROM r2_items WHERE id = 1;"),
        (4, "B", "SELECT qty, version FROM r2_items WHERE id = 1;"),
        (5, "A", "UPDATE r2_items SET qty = 5, version = version + 1 WHERE id = 1 AND version = 0;"),
        (6, "A", "COMMIT;"),
        (7, "B", "UPDATE r2_items SET qty = 7, version = version + 1 WHERE id = 1 AND version = 0;"),
        (8, "B", COMMIT_OR_ROLLBACK),
        (9, "A", "SELECT qty, version FROM r2_items WHERE id = 1;"),
    ]


KV_PREP = """DROP TABLE IF EXISTS r2_kv;
CREATE TABLE r2_kv (k INT PRIMARY KEY, v TEXT NOT NULL);
"""


def _upsert(action_a: str, action_b: str):
    def scen(level: str):
        return KV_PREP, [
            (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
            (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
            (3, "A", f"INSERT INTO r2_kv VALUES (1, 'a') ON CONFLICT (k) {action_a} RETURNING v;"),
            (4, "B", f"INSERT INTO r2_kv VALUES (1, 'b') ON CONFLICT (k) {action_b} RETURNING v;"),
            (5, "A", "COMMIT;"),
            (6, "B", AWAIT),
            (7, "B", COMMIT_OR_ROLLBACK),
            (8, "A", "SELECT k, v FROM r2_kv;"),
        ]
    return scen


JOBS_PREP = """DROP TABLE IF EXISTS r2_jobs;
CREATE TABLE r2_jobs (id INT PRIMARY KEY, status TEXT NOT NULL);
INSERT INTO r2_jobs VALUES (1, 'new'), (2, 'new'), (3, 'new');
"""
NEXT_JOB = "SELECT id FROM r2_jobs WHERE status = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;"


def r2_queue(level: str):
    """Two workers take the next job with SKIP LOCKED at the same time."""
    return JOBS_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "A", NEXT_JOB),
        (4, "B", NEXT_JOB),
        (5, "A", "UPDATE r2_jobs SET status = 'done' WHERE id = 1;"),
        (6, "A", "COMMIT;"),
        (7, "B", "UPDATE r2_jobs SET status = 'done' WHERE id = 2;"),
        (8, "B", COMMIT_OR_ROLLBACK),
        (9, "A", "SELECT id, status FROM r2_jobs ORDER BY id;"),
    ]


def r2_queue_stale(level: str):
    """Worker B already has a snapshot; A finishes job 1 and commits; B then asks for the next job."""
    return JOBS_PREP, [
        (1, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", "SELECT count(*) FROM r2_jobs WHERE status = 'new';"),
        (3, "A", "UPDATE r2_jobs SET status = 'done' WHERE id = 1;"),
        (4, "B", NEXT_JOB),
        (5, "B", COMMIT_OR_ROLLBACK),
        (6, "A", "SELECT id, status FROM r2_jobs ORDER BY id;"),
    ]


def r3_queue_batch(level: str):
    """Round 3 (audit M-17). Worker B handles two jobs in a row in one transaction. B takes job 1; meanwhile
    worker A takes the next free job (2, since 1 is locked), finishes it and commits; B marks job 1 done and asks
    for its next job in the same transaction."""
    return JOBS_PREP, [
        (1, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", NEXT_JOB),
        (3, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (4, "A", NEXT_JOB),
        (5, "A", "UPDATE r2_jobs SET status = 'done' WHERE id = 2;"),
        (6, "A", "COMMIT;"),
        (7, "B", "UPDATE r2_jobs SET status = 'done' WHERE id = 1;"),
        (8, "B", NEXT_JOB),
        (9, "B", COMMIT_OR_ROLLBACK),
        (10, "A", "SELECT id, status FROM r2_jobs ORDER BY id;"),
    ]


R3_SCENARIOS = {
    "r3-queue-batch": r3_queue_batch,
}


R2_SCENARIOS = {
    "r2-c7-returning": r2_c7_returning,
    "r2-mr-returning": r2_mr_returning,
    "r2-cx-plain": r2_cx_plain,
    "r2-cx-plain-nowrite": r2_cx_plain_nowrite,
    "r2-cx-rollback": r2_cx_rollback,
    "r2-cx-lockonly": r2_cx_lockonly,
    "r2-cx-after-commit": r2_cx_after_commit,
    "r2-cx-after-commit-plain": r2_cx_after_commit_plain,
    "r2-cx-c-lock": r2_cx_c_lock,
    "r2-cx-lock-other": r2_cx_lock_other,
    "r2-cx-lock-changed": r2_cx_lock_changed,
    **{f"r2-lockwait-{k}": _lock_wait_kind(k) for k in ("update", "nokey", "share", "keyshare")},
    **{f"r2-lockchanged-{k}": _lock_changed_kind(k) for k in LOCK_KINDS},
    "r2-stock": r2_stock,
    "r2-stock-read": r2_stock_read,
    "r2-version": r2_version,
    "r2-upsert-update": _upsert("DO UPDATE SET v = r2_kv.v || '+a'", "DO UPDATE SET v = r2_kv.v || '+b'"),
    "r2-upsert-nothing": _upsert("DO NOTHING", "DO NOTHING"),
    "r2-queue": r2_queue,
    "r2-queue-stale": r2_queue_stale,
}


# P1 of the round 2 brief (5.3 advisory locks, 5.7 sequences, 5.8 lock_timeout).
NO_PREP = "SELECT 1 AS no_prep;\n"


def p1_adv_session(level: str):
    """Session-level advisory lock: B's try fails while A holds the key, B's lock waits until A unlocks.
    No transaction is opened, so the level is not used."""
    return NO_PREP, [
        (1, "A", "SELECT pg_advisory_lock(7001);"),
        (2, "B", "SELECT pg_try_advisory_lock(7001) AS b_try;"),
        (3, "B", "SELECT pg_advisory_lock(7001);"),
        (4, "A", "SELECT pg_advisory_unlock(7001) AS a_unlock;"),
        (5, "B", AWAIT),
        (6, "A", "SELECT pg_try_advisory_lock(7001) AS a_try_while_b_holds;"),
        (7, "B", "SELECT pg_advisory_unlock(7001) AS b_unlock;"),
    ]


def p1_adv_xact(level: str):
    """Transaction-level advisory lock: held until A's COMMIT."""
    return NO_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "A", "SELECT pg_advisory_xact_lock(7002);"),
        (3, "B", "SELECT pg_try_advisory_xact_lock(7002) AS b_try;"),
        (4, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (5, "B", "SELECT pg_advisory_xact_lock(7002);"),
        (6, "A", "COMMIT;"),
        (7, "B", AWAIT),
        (8, "B", "COMMIT;"),
        (9, "A", "SELECT pg_try_advisory_xact_lock(7002) AS a_try_after_b_commit;"),
    ]


def p1_lock_timeout(level: str):
    """B sets lock_timeout = 1s and updates the row A holds. If the setting is ignored, B waits for A's COMMIT."""
    return ITEMS_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "A", "UPDATE r2_items SET qty = 5 WHERE id = 1;"),
        (3, "B", "SET lock_timeout = '1s';"),
        (4, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (5, "B", "UPDATE r2_items SET qty = 7 WHERE id = 1;"),
        (6, "A", "COMMIT;"),
        (7, "B", AWAIT),
        (8, "B", COMMIT_OR_ROLLBACK),
        (9, "A", "SELECT qty FROM r2_items WHERE id = 1;"),
    ]


SEQ_PREP = """DROP TABLE IF EXISTS r2_seq_serial;
DROP TABLE IF EXISTS r2_seq_ident;
DROP SEQUENCE IF EXISTS r2_seq;
CREATE TABLE r2_seq_serial (id SERIAL PRIMARY KEY, who TEXT NOT NULL);
CREATE TABLE r2_seq_ident (id INT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, who TEXT NOT NULL);
CREATE SEQUENCE r2_seq;
"""


def p1_seq(level: str):
    """Two sessions take numbers in turn from SERIAL, IDENTITY and a plain sequence.
    A rolls one insert back and one of B's inserts fails on NOT NULL, to show the gaps."""
    return SEQ_PREP, [
        (1, "A", "INSERT INTO r2_seq_serial (who) VALUES ('A1') RETURNING id;"),
        (2, "B", "INSERT INTO r2_seq_serial (who) VALUES ('B1') RETURNING id;"),
        (3, "A", "INSERT INTO r2_seq_serial (who) VALUES ('A2') RETURNING id;"),
        (4, "B", "INSERT INTO r2_seq_serial (who) VALUES ('B2') RETURNING id;"),
        (5, "A", "SELECT currval('r2_seq_serial_id_seq') AS a_currval, lastval() AS a_lastval;"),
        (6, "B", "SELECT currval('r2_seq_serial_id_seq') AS b_currval, lastval() AS b_lastval;"),
        (7, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (8, "A", "INSERT INTO r2_seq_serial (who) VALUES ('A3 rolled back') RETURNING id;"),
        (9, "A", "ROLLBACK;"),
        (10, "B", "INSERT INTO r2_seq_serial (who) VALUES (NULL) RETURNING id;"),
        (11, "B", "INSERT INTO r2_seq_serial (who) VALUES ('B3') RETURNING id;"),
        (12, "A", "INSERT INTO r2_seq_serial (who) VALUES ('A4') RETURNING id;"),
        (13, "A", "INSERT INTO r2_seq_ident (who) VALUES ('A1') RETURNING id;"),
        (14, "B", "INSERT INTO r2_seq_ident (who) VALUES ('B1') RETURNING id;"),
        (15, "A", "INSERT INTO r2_seq_ident (who) VALUES ('A2') RETURNING id;"),
        (16, "B", "SELECT nextval('r2_seq') AS b_next;"),
        (17, "A", "SELECT nextval('r2_seq') AS a_next;"),
        (18, "B", "SELECT nextval('r2_seq') AS b_next2;"),
        (19, "A", "SELECT id, who FROM r2_seq_serial ORDER BY id;"),
        (20, "A", "SELECT id, who FROM r2_seq_ident ORDER BY id;"),
    ]


P1_SCENARIOS = {
    "p1-adv-session": p1_adv_session,
    "p1-adv-xact": p1_adv_xact,
    "p1-lock-timeout": p1_lock_timeout,
    "p1-seq": p1_seq,
}


def selftest_prep_error(level: str):
    """The runner must stop when the prep SQL fails."""
    return "SELECT * FROM selftest_no_such_table;\n", [(1, "A", "SELECT 1;")]


def selftest_exit(level: str):
    """The runner must stop when a session's psql exits in the middle of a scenario."""
    return T_LOCK_PREP, [(1, "A", "SELECT 1;"), (2, "A", "\\q"), (3, "B", "SELECT 2;")]


def selftest_timeout(level: str):
    """The runner must stop when a waiting step is not collected in time (run with --long-wait 3)."""
    return T_LOCK_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "A", "UPDATE t_lock SET v = 1 WHERE id = 1;"),
        (3, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (4, "B", "UPDATE t_lock SET v = 2 WHERE id = 1;"),
        (5, "B", AWAIT),
        (6, "A", "COMMIT;"),
    ]


def selftest_three(level: str):
    """Three sessions; C waits on B's lock and is collected after B commits."""
    return T_LOCK_PREP, [
        (1, "A", f"BEGIN ISOLATION LEVEL {level};"),
        (2, "B", f"BEGIN ISOLATION LEVEL {level};"),
        (3, "C", f"BEGIN ISOLATION LEVEL {level};"),
        (4, "B", "UPDATE t_lock SET v = v + 1 WHERE id = 1;"),
        (5, "C", "UPDATE t_lock SET v = v + 10 WHERE id = 1;"),
        (6, "B", "COMMIT;"),
        (7, "C", AWAIT),
        (8, "C", COMMIT_OR_ROLLBACK),
        (9, "A", "SELECT id, v FROM t_lock;"),
        (10, "A", "COMMIT;"),
    ]


SCENARIOS = {"case5": case5, "case6": case6, "case7-1": case7_1, "case7-2": case7_2,
             "case6-detail": case6_detail, "mr-forupdate": mr_forupdate,
             "mr-forupdate-nowrite": mr_forupdate_nowrite,
             "selftest-prep-error": selftest_prep_error, "selftest-exit": selftest_exit,
             "selftest-timeout": selftest_timeout, "selftest-three": selftest_three,
             **R2_SCENARIOS, **P1_SCENARIOS, **R3_SCENARIOS}
LEVELS = {"S": "SERIALIZABLE", "RR": "REPEATABLE READ", "RC": "READ COMMITTED"}
