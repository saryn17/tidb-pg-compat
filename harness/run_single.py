"""Run one SQL script through psql (one session) and save the raw output.

  python -I harness/run_single.py pg17 sql/case1_smallint.sql
  python -I harness/run_single.py tidb --label env --sql "SELECT version();"
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, Target, file_stamp, header, out_dir, write_text  # noqa: E402


def run_sql_code(target: Target, sql: str, appname: str = "pgcompat-single", timeout: int = 180) -> tuple[int, str]:
    """psql's exit code, and its output with the exit code appended. SQL errors do not make the exit code
    nonzero (ON_ERROR_STOP=0); a failed connection or a killed psql does."""
    p = subprocess.run(
        target.psql_cmd(appname), input=sql.encode("utf-8"), stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, env=target.proc_env(appname), timeout=timeout,
    )
    text = p.stdout.decode("utf-8", errors="replace")
    return p.returncode, target.redact(text) + f"\n# psql exit code: {p.returncode}\n"


def run_sql(target: Target, sql: str, appname: str = "pgcompat-single", timeout: int = 180) -> str:
    return run_sql_code(target, sql, appname, timeout)[1]


def display_path(path: str) -> str:
    """The path as written in a log header: relative to the repository root when it is inside it."""
    full = os.path.abspath(path)
    try:
        rel = os.path.relpath(full, ROOT)
    except ValueError:  # another drive
        return path.replace(os.sep, "/")
    return (path if rel.startswith("..") else rel).replace(os.sep, "/")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--sql")
    ap.add_argument("--label")
    ap.add_argument("--no-save", action="store_true")
    a = ap.parse_args()
    target = Target(a.target)
    if a.file:
        with open(a.file, encoding="utf-8") as f:
            sql = f.read()
        label = a.label or os.path.splitext(os.path.basename(a.file))[0]
        title = f"{label} ({display_path(a.file)})"
    elif a.sql:
        sql = a.sql if a.sql.endswith("\n") else a.sql + "\n"
        label = a.label or "adhoc"
        title = label
    else:
        ap.error("give a file or --sql")
    code, out = run_sql_code(target, sql)
    text = header(target, title) + "\n" + out
    if not a.no_save:
        path = os.path.join(out_dir(target), f"{label}_{file_stamp()}.txt")
        write_text(path, text)
        print(f"saved: {path}")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    if code != 0:
        print(f"psql exited with code {code}", file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
