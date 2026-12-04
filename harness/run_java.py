"""Run a single-file Java program from java/ with pgJDBC, inside a JDK container.

  python -I harness/run_java.py pg17                      # Case 8: java/IsoWarn.java
  python -I harness/run_java.py tidb ErrFields
  python -I harness/run_java.py pg18 Counter -- 8 200     # arguments after --
  python -I harness/run_java.py tidb R3TzJdbc --jvm=-Duser.timezone=Asia/Tokyo

The JDK runs in a container so it can reach the local PostgreSQL on the docker network
without publishing a port. JDBC_URL / DB_USER / DB_PASS reach docker as `-e NAME` (no value
on the command line), as the brief's example expects. The JDK version is read in a separate
container that gets no connection values, so it is written to the header without redaction.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (CA_BUNDLE, LOCAL_CONTAINERS, NETWORK, ROOT, Target, file_stamp, now_stamp,  # noqa: E402
                    out_dir, server_line, write_text)

JDK_IMAGE = "eclipse-temurin:21-jdk"
DRIVER = "postgresql-42.7.15.jar"


def digest(image: str) -> str:
    out = subprocess.run(["docker", "image", "inspect", image, "--format", "{{index .RepoDigests 0}}"],
                         capture_output=True, text=True, check=True)
    return out.stdout.strip()


def jdk_version() -> str:
    out = subprocess.run(["docker", "run", "--rm", JDK_IMAGE, "java", "-version"],
                         capture_output=True, text=True, timeout=120)
    return " / ".join(l.strip() for l in (out.stderr + out.stdout).splitlines() if l.strip())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("cls", nargs="?", default="IsoWarn", help="java/<cls>.java")
    ap.add_argument("args", nargs="*", help="program arguments (put them after --)")
    ap.add_argument("--label", help="file name prefix (default: case8_isowarn for IsoWarn, else the class name)")
    ap.add_argument("--jvm", action="append", default=[],
                    help="a JVM option, repeatable; write it with '=', e.g. --jvm=-Duser.timezone=Asia/Tokyo")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--no-save", action="store_true")
    a = ap.parse_args()
    target = Target(a.target)
    src = os.path.join(ROOT, "java", f"{a.cls}.java")
    if not os.path.exists(src):
        raise SystemExit(f"no such file: {src}")
    label = a.label or ("case8_isowarn" if a.cls == "IsoWarn" else a.cls.lower())
    env = dict(os.environ)
    java_dir = os.path.join(ROOT, "java")
    cmd = ["docker", "run", "--rm", "-v", f"{java_dir}:/work:ro"]
    if target.name in LOCAL_CONTAINERS:
        cmd += ["--network", NETWORK]
        env.update(JDBC_URL=f"jdbc:postgresql://{LOCAL_CONTAINERS[target.name]}:5432/postgres",
                   DB_USER="postgres", DB_PASS="")
    else:
        t = target.env
        cmd += ["-v", f"{CA_BUNDLE}:/certs/ca-bundle.crt:ro"]
        env.update(
            JDBC_URL=(f"jdbc:postgresql://{t['PGHOST']}:{t['PGPORT']}/{t['PGDATABASE']}"
                      "?sslmode=verify-full&sslrootcert=/certs/ca-bundle.crt"),
            DB_USER=t["PGUSER"], DB_PASS=t["PGPASSWORD"],
        )
    cmd += ["-e", "JDBC_URL", "-e", "DB_USER", "-e", "DB_PASS", JDK_IMAGE,
            "java", *a.jvm, "-cp", f"/work/lib/{DRIVER}", f"/work/{a.cls}.java", *a.args]
    head = (
        f"# {label} {' '.join(a.jvm)} java/{a.cls}.java {' '.join(a.args)}".replace("  ", " ").rstrip() + "\n"
        f"# target: {target.name}\n"
        f"# run at: {now_stamp()}\n"
        f"# server: {server_line(target)}\n"
        f"# jdk image: {JDK_IMAGE} ({digest(JDK_IMAGE)}) {jdk_version()}\n"
        f"# driver: {DRIVER}\n\n"
    )
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=a.timeout)
    body = target.redact(p.stdout.decode("utf-8", errors="replace"))
    text = head + f"{body}\n# exit code: {p.returncode}\n"
    sys.stdout.reconfigure(encoding="utf-8")
    if not a.no_save:
        path = os.path.join(out_dir(target), f"{label}_{file_stamp()}.txt")
        write_text(path, text)
        print(f"saved: {path}")
    print(text)
    return p.returncode


if __name__ == "__main__":
    sys.exit(main())
