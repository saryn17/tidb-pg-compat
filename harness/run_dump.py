"""pg_dump against a target, then restore the dump into a scratch database on pg17 (brief 3.5).

  python -I harness/run_dump.py tidb
  python -I harness/run_dump.py pg17

Steps, all in one saved log:
  1. create the r2_dump_* tables on the target (sql/r2_p1_dump_setup.sql)
  2. pg_dump --schema-only and pg_dump --data-only, limited with -t to public.r2_dump*, so no other table
     of the instance is read
  3. drop and create the database r2_restore on the pg17 container, and feed it the schema dump and then
     the data dump with psql (errors do not stop psql), then list what arrived
  4. drop the r2_dump_* tables on the target
pg_dump is the one in the postgres:17.12 image (the same image the harness uses for psql).

The log ends with "# result: ok" or "# result: failed (...)", and the exit code is 1 when a stage failed:
a nonzero exit code of psql or pg_dump at any stage, or an ERROR line in the output of steps 1, 3a to 3d
and 4. (DROP ... IF EXISTS on a missing object prints a NOTICE, not an ERROR.)
--setup replaces the setup file; the self-test uses it to feed a setup that fails.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, Target, file_stamp, header, out_dir, write_text  # noqa: E402
from run_single import run_sql_code  # noqa: E402

DUMP_FLAGS = "--no-owner --no-privileges -t 'public.r2_dump*'"
RESTORE_DB = "r2_restore"
CLEANUP = """DROP VIEW IF EXISTS r2_dump_view;
DROP TABLE IF EXISTS r2_dump_child;
DROP TABLE IF EXISTS r2_dump;
"""
CHECK_RESTORE = r"""\dt r2_dump*
\dv r2_dump*
SELECT id, name, qty, price, created_at FROM r2_dump ORDER BY id;
SELECT id, dump_id FROM r2_dump_child ORDER BY id;
SELECT conname, contype FROM pg_constraint WHERE conrelid IN ('r2_dump'::regclass, 'r2_dump_child'::regclass) ORDER BY conname;
SELECT indexname FROM pg_indexes WHERE tablename LIKE 'r2_dump%' ORDER BY indexname;
SELECT last_value, is_called FROM r2_dump_id_seq;
INSERT INTO r2_dump (name, qty, price) VALUES ('after restore', 1, 1.00) RETURNING id;
"""


def pg_dump(target: Target, mode: str, timeout: int = 300) -> tuple[int, str]:
    cmd = target.psql_cmd("pgcompat-dump", psql=f"exec pg_dump {mode} {DUMP_FLAGS} 2>&1")
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=target.proc_env("pgcompat-dump"),
                       timeout=timeout)
    return p.returncode, target.redact(p.stdout.decode("utf-8", errors="replace"))


def pg17_admin(sql: str) -> tuple[int, str]:
    p = subprocess.run(["docker", "exec", "-i", "pgcompat-pg17", "psql", "-X", "-U", "postgres", "-d", "postgres",
                        "-v", "ON_ERROR_STOP=0"], input=sql.encode("utf-8"), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, timeout=120)
    return p.returncode, p.stdout.decode("utf-8", errors="replace") + f"# exit code: {p.returncode}\n"


def restore(sql: str) -> tuple[int, str]:
    p = subprocess.run(["docker", "exec", "-i", "pgcompat-pg17", "psql", "-X", "-U", "postgres", "-d", RESTORE_DB,
                        "-v", "ON_ERROR_STOP=0", "-v", "VERBOSITY=verbose"], input=sql.encode("utf-8"),
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300)
    return p.returncode, p.stdout.decode("utf-8", errors="replace") + f"# psql exit code: {p.returncode}\n"


def stage_failure(name: str, code: int, text: str) -> str | None:
    """Why a stage failed, or None. psql runs with ON_ERROR_STOP=0, so an SQL error shows only as an ERROR line."""
    if code != 0:
        return f"{name}: exit code {code}"
    if any(l.startswith(("ERROR:", "psql:")) and "ERROR:" in l for l in text.splitlines()):
        return f"{name}: an ERROR line in the output"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--no-save", action="store_true")
    ap.add_argument("--setup", default=os.path.join(ROOT, "sql", "r2_p1_dump_setup.sql"), help=argparse.SUPPRESS)
    a = ap.parse_args()
    target = Target(a.target)
    setup = open(a.setup, encoding="utf-8").read()
    parts = [header(target, "pg_dump of public.r2_dump*, restored into pg17 database r2_restore")]
    failures: list[str] = []

    def check(name: str, code: int, text: str) -> None:
        why = stage_failure(name, code, text)
        if why:
            failures.append(why)

    code, out = run_sql_code(target, setup)
    check("1 setup", code, out)
    parts.append("## 1. setup on the target (sql/r2_p1_dump_setup.sql)\n" + out)
    code_s, schema = pg_dump(target, "--schema-only")
    check("2a pg_dump --schema-only", code_s, "")
    parts.append(f"## 2a. pg_dump --schema-only {DUMP_FLAGS} (exit code {code_s})\n{schema}")
    code_d, data = pg_dump(target, "--data-only")
    check("2b pg_dump --data-only", code_d, "")
    parts.append(f"## 2b. pg_dump --data-only {DUMP_FLAGS} (exit code {code_d})\n{data}")
    code, out = pg17_admin(f"DROP DATABASE IF EXISTS {RESTORE_DB};\nCREATE DATABASE {RESTORE_DB};\n")
    check("3a recreate r2_restore", code, out)
    parts.append("## 3a. recreate database r2_restore on pg17\n" + out)
    if code_s == 0:
        code, out = restore(schema)
        check("3b restore schema", code, out)
        parts.append("## 3b. restore the schema dump\n" + out)
    else:
        parts.append("## 3b. restore the schema dump: skipped, pg_dump --schema-only failed\n")
    if code_d == 0:
        code, out = restore(data)
        check("3c restore data", code, out)
        parts.append("## 3c. restore the data dump\n" + out)
    else:
        parts.append("## 3c. restore the data dump: skipped, pg_dump --data-only failed\n")
    code, out = restore(CHECK_RESTORE)
    check("3d check restore", code, out)
    parts.append("## 3d. what arrived in r2_restore\n" + out)
    code, out = run_sql_code(target, CLEANUP)
    check("4 cleanup", code, out)
    parts.append("## 4. cleanup on the target\n" + out)
    parts.append("# result: " + ("ok" if not failures else "failed (" + "; ".join(failures) + ")") + "\n")
    text = "\n".join(parts)
    sys.stdout.reconfigure(encoding="utf-8")
    if not a.no_save:
        path = os.path.join(out_dir(target), f"r2_p1_dump_{file_stamp()}.txt")
        write_text(path, text)
        print(f"saved: {path}")
    print(text)
    if failures:
        print("failed: " + "; ".join(failures), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
