"""Case 8: run java/IsoWarn.java (the brief's file, unchanged) with pgJDBC, inside a JDK container.

  python -I harness/run_java.py pg17
  python -I harness/run_java.py tidb

The JDK runs in a container so it can reach the local PostgreSQL on the docker network
without publishing a port. JDBC_URL / DB_USER / DB_PASS reach docker as `-e NAME` (no value
on the command line), as the brief's example expects.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CA_BUNDLE, NETWORK, PG_CONTAINER, ROOT, Target, file_stamp, now_stamp, out_dir, write_text  # noqa: E402

JDK_IMAGE = "eclipse-temurin:21-jdk"
DRIVER = "postgresql-42.7.15.jar"


def digest(image: str) -> str:
    out = subprocess.run(["docker", "image", "inspect", image, "--format", "{{index .RepoDigests 0}}"],
                         capture_output=True, text=True, check=True)
    return out.stdout.strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    a = ap.parse_args()
    target = Target(a.target)
    env = dict(os.environ)
    java_dir = os.path.join(ROOT, "java")
    cmd = ["docker", "run", "--rm", "-v", f"{java_dir}:/work:ro"]
    if target.name == "pg17":
        cmd += ["--network", NETWORK]
        env.update(JDBC_URL=f"jdbc:postgresql://{PG_CONTAINER}:5432/postgres", DB_USER="postgres", DB_PASS="")
    else:
        t = target.env
        cmd += ["-v", f"{CA_BUNDLE}:/certs/ca-bundle.crt:ro"]
        env.update(
            JDBC_URL=(f"jdbc:postgresql://{t['PGHOST']}:{t['PGPORT']}/{t['PGDATABASE']}"
                      "?sslmode=verify-full&sslrootcert=/certs/ca-bundle.crt"),
            DB_USER=t["PGUSER"], DB_PASS=t["PGPASSWORD"],
        )
    cmd += ["-e", "JDBC_URL", "-e", "DB_USER", "-e", "DB_PASS", JDK_IMAGE,
            "sh", "-c", f"java -version 2>&1; exec java -cp /work/lib/{DRIVER} /work/IsoWarn.java 2>&1"]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=300)
    body = target.redact(p.stdout.decode("utf-8", errors="replace"))
    text = (
        "# case8 IsoWarn.java\n"
        f"# target: {target.name}\n"
        f"# run at: {now_stamp()}\n"
        f"# jdk image: {JDK_IMAGE} ({digest(JDK_IMAGE)})\n"
        f"# driver: {DRIVER}\n\n"
        f"{body}\n# exit code: {p.returncode}\n"
    )
    path = os.path.join(out_dir(target), f"case8_isowarn_{file_stamp()}.txt")
    write_text(path, text)
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"saved: {path}")
    print(text)


if __name__ == "__main__":
    main()
