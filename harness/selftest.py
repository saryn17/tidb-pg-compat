"""Self-test for the harness against the local pg17 and pg18 containers only. It never connects to TiDB or DSQL.

  python -I harness/selftest.py

1. Broken inputs must fail with exit code 1 and the expected reason.
2. A three-session scenario must pass.
3. Scenarios from round 1 must give the same steps as the round 1 logs (SQL, output, waited, completed).
4 to 7. The ready check, run_single and run_dump fail when they should.
8. The dsql target, with fake settings and a fake token: what is redacted, and how a failure stops.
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

# 4. the ready check looks at the returned row, not only at the end marker
real = ["SELECT 1 AS ready;", " ready ", "-------", "     1", "(1 row)", ""]
check("ready row -> accepted", run_two.ready_ok(real))
check("ready error -> refused", not run_two.ready_ok(["SELECT 1 AS ready;", "ERROR:  57P01: terminating connection"]))
check("ready empty -> refused", not run_two.ready_ok([]))


# 5. run_single returns psql's exit code (a connection that fails must not end with 0)
def other(cmd, *args):
    p = subprocess.run([PY, "-I", os.path.join(root, "harness", cmd), *args],
                       capture_output=True, text=True, encoding="utf-8", cwd=root)
    return p.returncode, p.stdout, p.stderr


code, out, err = other("run_single.py", "pg17", "--sql", "SELECT 1 AS ok;", "--no-save")
check("run_single ok -> exit 0", code == 0, f"exit {code} {err.strip()}")
import run_single  # noqa: E402

bad_target = Target("pg17")
bad_target.env["PGHOST"] = "pgcompat-no-such-host"
code, text = run_single.run_sql_code(bad_target, "SELECT 1;\n")
check("run_sql_code bad host -> nonzero", code != 0, f"exit {code}")
orig_target = run_single.Target
run_single.Target = lambda name: bad_target
argv = sys.argv
sys.argv = ["run_single.py", "pg17", "--sql", "SELECT 1;", "--no-save"]
try:
    rc = run_single.main()
finally:
    run_single.Target, sys.argv = orig_target, argv
check("run_single main bad host -> nonzero", isinstance(rc, int) and rc != 0, f"returned {rc!r}")
check("run_single header path is relative", run_single.display_path(os.path.join(root, "sql", "env.sql")) == "sql/env.sql",
      run_single.display_path(os.path.join(root, "sql", "env.sql")))

# 6. run_dump fails when a stage fails (pg_dump 17.12 refuses PostgreSQL 18) and passes on pg17
code, out, err = other("run_dump.py", "pg18", "--no-save")
check("run_dump pg18 -> exit 1", code == 1, f"exit {code}")
check("run_dump pg18 -> reason", "2a pg_dump --schema-only: exit code 1" in err, err.strip())
check("run_dump pg18 -> result line", "# result: failed (" in out, out[-300:])
code, out, err = other("run_dump.py", "pg17", "--no-save")
check("run_dump pg17 -> exit 0", code == 0, f"exit {code} {err.strip()}")
check("run_dump pg17 -> result ok", "# result: ok" in out, out[-300:])

# 7. run_dump fails when the setup prints an ERROR. psql runs with ON_ERROR_STOP=0, so its exit code stays 0;
#    the real setup plus one failing statement, so that the other stages still pass
import tempfile  # noqa: E402

with tempfile.TemporaryDirectory() as d:
    bad = os.path.join(d, "setup_with_error.sql")
    real = open(os.path.join(root, "sql", "r2_p1_dump_setup.sql"), encoding="utf-8").read()
    with open(bad, "w", encoding="utf-8", newline="\n") as f:
        f.write(real + "\nSELECT * FROM r2_selftest_no_such_table;\n")
    code, out, err = other("run_dump.py", "pg17", "--no-save", "--setup", bad)
check("run_dump setup error -> exit 1", code == 1, f"exit {code}")
check("run_dump setup error -> reason", "1 setup: an ERROR line in the output" in err, err.strip())
check("run_dump setup error -> other stages ok", "2a" not in err and "3b" not in err and "4 cleanup" not in err,
      err.strip())

# 8. dsql, without a connection or the AWS CLI: what gets redacted, where the token goes, and how a failure stops
import common  # noqa: E402

fake_cid = "abcdefghijklmnopqrstuvwxyz"
fake_host = f"{fake_cid}.dsql.us-east-1.on.aws"
fake_key = "AKIAFAKEFAKEFAKE1234"
fake_token = (f"{fake_host}/?Action=DbConnectAdmin&X-Amz-Algorithm=AWS4-HMAC-SHA256"
              f"&X-Amz-Credential={fake_key}%2F20261205%2Fus-east-1%2Fdsql%2Faws4_request&X-Amz-Signature=0123abcd")
fake_settings = {"DSQLPG_HOST": fake_host, "DSQLPG_REGION": "us-east-1", "DSQLPG_AWS_PROFILE": "p"}
orig_env, orig_tok = common._user_env, common.dsql_token
token_calls = []
try:
    common._user_env = fake_settings.get
    common.dsql_token = lambda host, region, profile: token_calls.append(host) or fake_token
    t = Target("dsql")
    red = t.redact(f"password {fake_token}\nhost {fake_host}\ncluster {fake_cid}\nkey {fake_key}\naddr 10.1.2.3\n")
    check("dsql redact -> nothing left",
          not any(s in red for s in (fake_cid, fake_key, "X-Amz-Signature", "10.1.2.3")), red)
    check("dsql redact -> each value marked", red.count("<redacted>") == 4 and "<ip>" in red, red)
    check("dsql env -> admin, token as password", t.env["PGUSER"] == "admin" and t.env["PGPASSWORD"] == fake_token,
          str({k: v for k, v in t.env.items() if k != "PGPASSWORD"}))
    check("dsql token -> not on the docker command line", fake_token not in " ".join(t.psql_cmd("x")))
    common._user_env = lambda n: None if n == "DSQLPG_AWS_PROFILE" else fake_settings.get(n)
    token_calls.clear()
    try:
        Target("dsql")
        msg = "no SystemExit"
    except SystemExit as e:
        msg = str(e)
    check("dsql missing setting -> stops", msg == "missing user environment variables: DSQLPG_AWS_PROFILE", msg)
    check("dsql missing setting -> AWS CLI not run", not token_calls, str(token_calls))
finally:
    common._user_env, common.dsql_token = orig_env, orig_tok


class FailedCli:
    returncode, stdout = 255, ""
    stderr = "An error occurred (AccessDenied): User: arn:aws:iam::123456789012:user/x is not authorized"


def run_failed(*a, **k):
    return FailedCli


def run_missing(*a, **k):
    raise FileNotFoundError("aws")


for label, runner, want in (
        ("exit 255", run_failed, "(exit code 255); its output is not shown"),
        ("no aws", run_missing, "could not run the AWS CLI to make a DSQL token (FileNotFoundError)")):
    try:
        common.dsql_token(fake_host, "us-east-1", "p", runner=runner)
        msg = "no SystemExit"
    except SystemExit as e:
        msg = str(e)
    check(f"dsql token {label} -> stops", want in msg, msg)
    check(f"dsql token {label} -> CLI output not shown", "123456789012" not in msg and "AccessDenied" not in msg, msg)

print(f"\n{len(fails)} failed" + (": " + ", ".join(fails) if fails else ""))
sys.exit(1 if fails else 0)
