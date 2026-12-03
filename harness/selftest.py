"""Self-test for harness/run_two.py against the local pg17 container only.

  python -I harness/selftest.py

1. Broken inputs must fail with exit code 1 and the expected reason.
2. A three-session scenario must pass.
3. Scenarios from round 1 must give the same steps as the round 1 logs (SQL, output, waited, completed).
"""
import glob
import json
import os
import subprocess
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, "harness"))
from common import Target  # noqa: E402
import run_two  # noqa: E402

PY = sys.executable
fails = []


def cli(*args):
    p = subprocess.run([PY, "-I", os.path.join(root, "harness", "run_two.py"), *args],
                       capture_output=True, text=True, encoding="utf-8", cwd=root)
    return p.returncode, p.stdout, p.stderr


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))
    if not cond:
        fails.append(name)


# 1. broken inputs
code, out, err = cli("pg17", "selftest-prep-error", "RC", "--no-save")
check("prep error -> exit 1", code == 1, f"exit {code}")
check("prep error -> reason", "prep printed ERROR:" in err and "42P01" in err, err.strip())
check("prep error -> no step was sent", "step  1" not in out, out[-400:])

code, out, err = cli("pg17", "selftest-exit", "RC", "--no-save")
check("psql exit -> exit 1", code == 1, f"exit {code}")
check("psql exit -> reason", "step 2 (A): psql exited" in err, err.strip())
check("psql exit -> step 3 not sent", "step  3" not in out, out[-400:])

code, out, err = cli("pg17", "selftest-timeout", "RC", "--no-save", "--long-wait", "3")
check("collect timeout -> exit 1", code == 1, f"exit {code}")
check("collect timeout -> reason", "step 4 (B): output not collected within the long wait" in err, err.strip())
check("collect timeout -> step 6 not sent", "step  6" not in out, out[-400:])

# 2. three sessions
code, out, err = cli("pg17", "selftest-three", "RC", "--no-save")
check("three sessions -> exit 0", code == 0, f"exit {code} {err.strip()}")
check("three sessions -> C waited", "step  5 C" in out and "WAITED" in out.split("step  5 C")[1].split("step  6")[0], out)
check("three sessions -> final 11", "  1 | 11" in out, out[-600:])
check("three sessions -> header has server line", "# server: 1700" in out, out[:600])

# 3. round 1 scenarios give the same steps
def norm(steps):
    return [(s["brief"], s["session"], s["sql"], tuple(s["output"]), s.get("waited"), s.get("completed"))
            for s in steps]


target = Target("pg17")
for scen, lv in (("mr-forupdate", "RR"), ("mr-forupdate", "RC"), ("case6-detail", "RR"),
                 ("case6-detail", "RC"), ("case7-1", "RR"), ("case5", "S")):
    old = sorted(glob.glob(os.path.join(root, "results", "pg17", f"{scen}_{lv}_run1_*.json")))[0]
    ref = norm(json.load(open(old, encoding="utf-8"))["steps"])
    res = run_two.run_once(target, scen, lv, 5.0, 90.0)
    check(f"{scen} {lv} -> status ok", res["status"] == "ok", str(res["failure"]))
    check(f"{scen} {lv} -> same steps as round 1", norm(res["steps"]) == ref,
          f"{norm(res['steps'])} != {ref}")

print(f"\n{len(fails)} failed" + (": " + ", ".join(fails) if fails else ""))
sys.exit(1 if fails else 0)
