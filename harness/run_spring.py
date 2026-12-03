"""Build apps/spring-jpa with Maven in a container, then run one scenario against a target.

  python -I harness/run_spring.py build
  python -I harness/run_spring.py pg17 all
  python -I harness/run_spring.py tidb retry
  python -I harness/run_spring.py tidb all --prop spring.flyway.default-schema=public --label defaultschema

The Maven cache lives in the docker volume "pgcompat-m2". The jar runs in the JDK container
with JDBC_URL / DB_USER / DB_PASS passed as `-e NAME`, as run_java.py does.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (CA_BUNDLE, LOCAL_CONTAINERS, NETWORK, ROOT, Target, file_stamp, now_stamp,  # noqa: E402
                    out_dir, server_line, write_text)
from run_java import JDK_IMAGE, digest, jdk_version  # noqa: E402

MAVEN_IMAGE = "maven:3.9-eclipse-temurin-21"
APP = os.path.join(ROOT, "apps", "spring-jpa")
JAR = os.path.join(APP, "target", "spring-jpa.jar")


def build() -> int:
    cmd = ["docker", "run", "--rm", "-v", f"{APP}:/app", "-v", "pgcompat-m2:/root/.m2", "-w", "/app",
           MAVEN_IMAGE, "mvn", "-B", "-q", "package", "-DskipTests"]
    p = subprocess.run(cmd, timeout=1800)
    print(f"build exit code {p.returncode}; maven image {digest(MAVEN_IMAGE)}")
    return p.returncode


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("scenario", nargs="?", default="all")
    ap.add_argument("--prop", action="append", default=[],
                    help="Spring property key=value, passed to the jar as --key=value (repeatable)")
    ap.add_argument("--label", help="extra part of the file name, e.g. the workaround being tried")
    ap.add_argument("--no-save", action="store_true")
    a = ap.parse_args()
    if a.target == "build":
        return build()
    if not os.path.exists(JAR):
        raise SystemExit("no jar; run: python -I harness/run_spring.py build")
    target = Target(a.target)
    env = dict(os.environ)
    cmd = ["docker", "run", "--rm", "-v", f"{os.path.dirname(JAR)}:/app:ro"]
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
            "java", "-jar", "/app/spring-jpa.jar", a.scenario, *[f"--{p}" for p in a.prop]]
    head = (
        f"# spring-jpa {a.scenario}\n"
        f"# spring properties on the command line: {' '.join(a.prop) if a.prop else '(none)'}\n"
        f"# target: {target.name}\n"
        f"# run at: {now_stamp()}\n"
        f"# server: {server_line(target)}\n"
        f"# jdk image: {JDK_IMAGE} ({digest(JDK_IMAGE)}) {jdk_version()}\n"
        f"# app: apps/spring-jpa (Spring Boot 4.2.0, pgJDBC 42.7.15)\n\n"
    )
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=900)
    body = target.redact(p.stdout.decode("utf-8", errors="replace"))
    text = head + f"{body}\n# exit code: {p.returncode}\n"
    sys.stdout.reconfigure(encoding="utf-8")
    if not a.no_save:
        name = f"spring_{a.scenario}" + (f"_{a.label}" if a.label else "")
        path = os.path.join(out_dir(target), f"{name}_{file_stamp()}.txt")
        write_text(path, text)
        print(f"saved: {path}")
    print(text)
    return p.returncode


if __name__ == "__main__":
    sys.exit(main())
