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
