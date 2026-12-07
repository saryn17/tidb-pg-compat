"""Shared pieces: how to start psql against each target, and how to keep secrets out of logs.

Targets
  pg17  local postgres:17.12 container "pgcompat-pg17" on the docker network "pgcompat" (trust auth)
  pg18  local postgres:18.7 container "pgcompat-pg18" on the same network (trust auth)
  tidb  TiDB Cloud Starter (PostgreSQL compatible). Connection values TIDBPG_HOST / PORT / USER /
        PASSWORD / DATABASE come from .env at the repository root (git-ignored). When .env does
        not exist, they come from the user environment variables, read from the registry
        (HKCU\\Environment) so a running editor does not need a restart.
  dsql  Amazon Aurora DSQL, used in round 5 for comparison only. DSQLPG_HOST / REGION / AWS_PROFILE come from
        the same place. The password is an admin auth token (15 minutes) that the AWS CLI makes on this machine
        when the Target is created; it is never written to a file or printed.

psql runs inside the postgres:17.12 image for every target, so the client is the same.
Connection values reach docker as `-e NAME` (no value on the command line).
"""
from __future__ import annotations

import datetime as dt
import os
import re
import subprocess

IMAGE = "postgres:17.12"
NETWORK = "pgcompat"
LOCAL_CONTAINERS = {"pg17": "pgcompat-pg17", "pg18": "pgcompat-pg18"}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "results")
# The CA certificates mounted into the containers for the TiDB and DSQL connections (verify-full). PGCOMPAT_CA_BUNDLE
# (environment or .env) names a PEM file. When it is unset, the first file of this list that exists is used.
CA_BUNDLE_CANDIDATES = (
    r"C:\Program Files\Git\mingw64\etc\ssl\certs\ca-bundle.crt",
    "/etc/ssl/certs/ca-certificates.crt",
    "/etc/pki/tls/certs/ca-bundle.crt",
    "/etc/ssl/cert.pem",
)

PSQL = "exec stdbuf -oL -eL psql -X -v VERBOSITY=verbose -v ON_ERROR_STOP=0 -P pager=off -a 2>&1"
PSQL_INFO = "exec psql -X -At -v ON_ERROR_STOP=1 2>&1"
SERVER_SQL = "SELECT current_setting('server_version_num') || ' | ' || version();\n"
JST = dt.timezone(dt.timedelta(hours=9), "JST")


def _dotenv() -> dict[str, str] | None:
    path = os.path.join(ROOT, ".env")
    if not os.path.exists(path):
        return None
    values: dict[str, str] = {}
    with open(path, encoding="utf-8-sig") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
                value = value[1:-1]
            values[key.strip()] = value
    return values


def _user_env(name: str) -> str | None:
    dotenv = _dotenv()
    if dotenv is not None:
        return dotenv.get(name) or None
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            value, _ = winreg.QueryValueEx(key, name)
            return str(value)
    except (ImportError, OSError):
        return os.environ.get(name)


def ca_bundle(setting: str | None, isfile=os.path.isfile) -> str:
    """The setting when there is one; else the first candidate that exists; else the first candidate, so that
    Target stops with its name."""
    if setting:
        return setting
    for path in CA_BUNDLE_CANDIDATES:
        if isfile(path):
            return path
    return CA_BUNDLE_CANDIDATES[0]


CA_BUNDLE = ca_bundle(os.environ.get("PGCOMPAT_CA_BUNDLE") or _user_env("PGCOMPAT_CA_BUNDLE"))
DSQL_TOKEN_SECONDS = 900


def dsql_token(host: str, region: str, profile: str, runner=subprocess.run) -> str:
    """An admin auth token from the AWS CLI. On failure, stop without showing the CLI's output, which can carry
    account details."""
    cmd = ["aws", "dsql", "generate-db-connect-admin-auth-token", "--hostname", host, "--region", region,
           "--profile", profile, "--expires-in", str(DSQL_TOKEN_SECONDS), "--output", "text"]
    try:
        p = runner(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise SystemExit(f"could not run the AWS CLI to make a DSQL token ({type(e).__name__})")
    token = (p.stdout or "").strip()
    if p.returncode != 0 or not token:
        raise SystemExit(f"the AWS CLI did not make a DSQL token (exit code {p.returncode}); its output is not shown")
    return token


def dsql_secrets(host: str, token: str) -> list[str]:
    """What to redact for DSQL: the token, the host, the cluster id (first label of the host) and the access key id
    that the signed token carries in X-Amz-Credential."""
    secrets = [token, host, host.split(".")[0]]
    m = re.search(r"X-Amz-Credential=([A-Z0-9]{16,})", token)
    if m:
        secrets.append(m.group(1))
    return secrets


class Target:
    def __init__(self, name: str):
        self.name = name
        self.env: dict[str, str] = {}
        self.secrets: list[str] = []
        if name in LOCAL_CONTAINERS:
            self.docker_args = ["--network", NETWORK]
            self.env = {"PGHOST": LOCAL_CONTAINERS[name], "PGPORT": "5432", "PGUSER": "postgres",
                        "PGDATABASE": "postgres"}
        elif name in ("tidb", "dsql"):
            # postgres:17.12 has no CA bundle, so sslrootcert=system cannot work inside it.
            # Mount a CA bundle from the host, read-only (see CA_BUNDLE_CANDIDATES).
            if not os.path.isfile(CA_BUNDLE):
                raise SystemExit(f"CA bundle not found: {CA_BUNDLE}. Set PGCOMPAT_CA_BUNDLE (environment or .env) "
                                 "to a PEM file of public CA certificates, e.g. /etc/ssl/certs/ca-certificates.crt")
            self.docker_args = ["-v", f"{CA_BUNDLE}:/certs/ca-bundle.crt:ro"]
            if name == "dsql":
                self._dsql()
                return
            host = _user_env("TIDBPG_HOST")
            user = _user_env("TIDBPG_USER")
            password = _user_env("TIDBPG_PASSWORD")
            missing = [n for n, v in (("TIDBPG_HOST", host), ("TIDBPG_USER", user), ("TIDBPG_PASSWORD", password)) if not v]
            if missing:
                raise SystemExit("missing user environment variables: " + ", ".join(missing))
            self.env = {
                "PGHOST": host,
                "PGPORT": _user_env("TIDBPG_PORT") or "5432",
                "PGUSER": user,
                "PGPASSWORD": password,
                "PGDATABASE": _user_env("TIDBPG_DATABASE") or "postgres",
                "PGSSLMODE": "verify-full",
                "PGSSLROOTCERT": "/certs/ca-bundle.crt",
            }
            self.secrets = [password, host, user]
            for part in (host.split(".")[0], user.split(".")[0]):
                if len(part) >= 4:
                    self.secrets.append(part)
        else:
            raise SystemExit(f"unknown target {name!r} (pg17, pg18, tidb or dsql)")

    def _dsql(self) -> None:
        names = ("DSQLPG_HOST", "DSQLPG_REGION", "DSQLPG_AWS_PROFILE")
        host, region, profile = (_user_env(n) for n in names)
        missing = [n for n, v in zip(names, (host, region, profile)) if not v]
        if missing:
            raise SystemExit("missing user environment variables: " + ", ".join(missing))
        token = dsql_token(host, region, profile)
        self.env = {
            "PGHOST": host,
            "PGPORT": "5432",
            "PGUSER": "admin",
            "PGPASSWORD": token,
            "PGDATABASE": "postgres",
            "PGSSLMODE": "verify-full",
            "PGSSLROOTCERT": "/certs/ca-bundle.crt",
        }
        self.secrets = dsql_secrets(host, token)

    def psql_cmd(self, appname: str, psql: str = PSQL, container: str | None = None) -> list[str]:
        names = list(self.env) + ["PGAPPNAME"]
        cmd = ["docker", "run", "-i", "--rm", *self.docker_args]
        if container:
            cmd += ["--name", container]
        for n in names:
            cmd += ["-e", n]
        return cmd + [IMAGE, "sh", "-c", psql]

    def proc_env(self, appname: str) -> dict[str, str]:
        e = dict(os.environ)
        e.update(self.env)
        e["PGAPPNAME"] = appname
        return e

    def redact(self, text: str) -> str:
        for s in sorted(self.secrets, key=len, reverse=True):
            text = text.replace(s, "<redacted>")
        if self.name in ("tidb", "dsql"):
            text = redact_ipv4(text)
        return text


IPV4 = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
# Four-part version numbers look like IPv4 addresses (the JDK is 21.0.13.1). Keep a match when it follows one of
# these words, or when a build suffix "+" follows it.
VERSION_BEFORE = re.compile(r'(?:version "|Java |Temurin-|build )$')


def ipv4_matches(text: str) -> list[re.Match]:
    """IPv4-like strings in text, without the ones that are version numbers by the rule above."""
    out = []
    for m in IPV4.finditer(text):
        if VERSION_BEFORE.search(text[max(0, m.start() - 12):m.start()]) or text[m.end():m.end() + 1] == "+":
            continue
        out.append(m)
    return out


def redact_ipv4(text: str) -> str:
    for m in reversed(ipv4_matches(text)):
        text = text[:m.start()] + "<ip>" + text[m.end():]
    return text


def now_stamp() -> str:
    t = dt.datetime.now(dt.timezone.utc)
    return f"{t.astimezone(JST):%Y-%m-%d %H:%M:%S %Z} ({t:%Y-%m-%dT%H:%M:%SZ})"


def file_stamp() -> str:
    return dt.datetime.now(JST).strftime("%Y%m%d-%H%M%S")


def image_digest() -> str:
    out = subprocess.run(
        ["docker", "image", "inspect", IMAGE, "--format", "{{index .RepoDigests 0}}"],
        capture_output=True, text=True, check=True,
    )
    return out.stdout.strip()


def server_line(target: Target) -> str:
    """server_version_num and version(), read on a fresh connection, one line."""
    p = subprocess.run(
        target.psql_cmd("pgcompat-info", psql=PSQL_INFO), input=SERVER_SQL.encode("utf-8"),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=target.proc_env("pgcompat-info"), timeout=180,
    )
    text = target.redact(p.stdout.decode("utf-8", errors="replace")).strip()
    text = " / ".join(l for l in text.splitlines() if l.strip())
    return text if p.returncode == 0 else f"<failed, psql exit code {p.returncode}> {text}"


def header(target: Target, title: str) -> str:
    return (
        f"# {title}\n"
        f"# target: {target.name}\n"
        f"# run at: {now_stamp()}\n"
        f"# server: {server_line(target)}\n"
        f"# psql client: {IMAGE} ({image_digest()})\n"
    )


def out_dir(target: Target) -> str:
    d = os.path.join(RESULTS, target.name)
    os.makedirs(d, exist_ok=True)
    return d


def write_text(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
