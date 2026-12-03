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
             "selftest-timeout": selftest_timeout, "selftest-three": selftest_three}
LEVELS = {"S": "SERIALIZABLE", "RR": "REPEATABLE READ", "RC": "READ COMMITTED"}
