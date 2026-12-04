"""Turn each guard off and confirm the broken input then passes as ok (so the guard is what catches it)."""
import os, sys
root = sys.argv[1]
sys.path.insert(0, os.path.join(root, "harness"))
from common import Target
import run_two

t = Target("pg17")
# guard 1: prep check off
orig = run_two.prep_failure
run_two.prep_failure = lambda s: None
r = run_two.run_once(t, "selftest-prep-error", "RC", 5.0, 90.0)
print("prep guard off  ->", r["status"], r["failure"])
run_two.prep_failure = orig

# guard 2: treat EOF as done (the round 1 behaviour)
orig_collect = run_two.Session.collect
def eof_is_done(self, step, timeout):
    how = orig_collect(self, step, timeout)
    return "done" if how == "exited" else how
run_two.Session.collect = eof_is_done
r = run_two.run_once(t, "selftest-exit", "RC", 5.0, 90.0)
print("exit guard off  ->", r["status"], r["failure"])

# guard 3: treat collect timeout as done
def timeout_is_done(self, step, timeout):
    how = orig_collect(self, step, timeout)
    return "done" if how == "timeout" and step.get("waited") else how
run_two.Session.collect = timeout_is_done
r = run_two.run_once(t, "selftest-timeout", "RC", 5.0, 3.0)
print("timeout guard off ->", r["status"], r["failure"])
run_two.Session.collect = orig_collect

# guard 4: run_dump.py ignores the setup output and looks only at psql's exit code (the behaviour before
# the round 3 audit). The setup is the real one plus a failing statement; with the guard off run_dump exits 0
import subprocess, tempfile
with tempfile.TemporaryDirectory() as d:
    bad = os.path.join(d, "setup_with_error.sql")
    real = open(os.path.join(root, "sql", "r2_p1_dump_setup.sql"), encoding="utf-8").read()
    with open(bad, "w", encoding="utf-8", newline="\n") as f:
        f.write(real + "\nSELECT * FROM r2_selftest_no_such_table;\n")
    code = ("import sys; sys.path.insert(0, sys.argv[1]); import run_dump; orig = run_dump.stage_failure; "
            "run_dump.stage_failure = lambda n, c, t: orig(n, c, '' if n.startswith('1 ') else t); "
            "sys.argv = ['run_dump.py', 'pg17', '--no-save', '--setup', sys.argv[2]]; sys.exit(run_dump.main())")
    p = subprocess.run([sys.executable, "-I", "-c", code, os.path.join(root, "harness"), bad],
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8")
    print("dump setup guard off ->", "exit", p.returncode, p.stderr.strip() or "(no failure reported)")
