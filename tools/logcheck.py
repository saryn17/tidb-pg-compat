"""Checks that tools/gen_results.py and tools/gen_r2.py run on every log a page cites.

- Exit codes. A text log in results/ ends with the exit code of the program that wrote it: "# exit code: N" (Java,
  Spring, pg_dump) or "# psql exit code: N" (psql; in a two-session log it is the prep's psql). The last non-blank
  line must be such a line, and every such line (pg_dump logs have one per step) must be the value expected for that
  experiment: 0 unless EXPECTED_EXIT names the experiment. The javap listings in results/tools/ are not checked; no
  experiment wrote them.
- Two-session logs (.json). The harness's status must be "ok". Round 1 logs have no status field; for them, no step
  may be marked not completed and no output may contain "<psql exited>".
- The number of runs. {{same:GLOB :: N}} and its kin stop unless GLOB matches exactly N logs.
"""
import fnmatch
import json
import re

# Experiments that are meant to end with a nonzero exit code: (glob relative to the repo root, code, why).
EXPECTED_EXIT = [
    ("results/*/r2_p1_session_*.txt", 2,
     "the script sets idle_in_transaction_session_timeout to 1s and waits, so the server ends the session"),
    ("results/tidb/spring_all_2*.txt", 1,
     "without spring.flyway.default-schema the application does not start on TiDB (FINDINGS.md No. 21); "
     "that is the result"),
]
NO_EXIT_LINE = ["results/tools/*_javap.txt"]
EXIT_LINE = re.compile(r"^# (?:psql )?exit code: (-?\d+)$", re.M)


def expected_exit(rel):
    for pattern, code, _why in EXPECTED_EXIT:
        if fnmatch.fnmatchcase(rel, pattern):
            return code
    return 0


def check_text(rel, text):
    """Stops (SystemExit) when a text log's exit-code lines are missing or not the expected value."""
    if any(fnmatch.fnmatchcase(rel, p) for p in NO_EXIT_LINE):
        return
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines or not EXIT_LINE.match(lines[-1]):
        raise SystemExit(f"exit code: {rel} does not end with an exit-code line")
    codes = [int(c) for c in EXIT_LINE.findall(text)]  # pg_dump logs have one per step; all must match
    want = expected_exit(rel)
    if any(c != want for c in codes):
        raise SystemExit(f"exit code: {rel} ends with exit code(s) {codes}, expected {want}")


def check_json(rel, text):
    """Stops when a two-session run did not finish cleanly."""
    d = json.loads(text)
    if "status" in d:
        if d["status"] != "ok":
            raise SystemExit(f"status: {rel} has status {d['status']!r}")
        return
    if any(s.get("completed") is False for s in d["steps"]):
        raise SystemExit(f"status: {rel} has a step that did not complete")
    if any("<psql exited>" in l for s in d["steps"] for l in s["output"]):
        raise SystemExit(f"status: {rel} has a psql session that exited")


def check(rel, text):
    """Run the checks that apply to a file the page cites. Files outside results/ are not checked."""
    if not rel.startswith("results/"):
        return
    if rel.endswith(".json"):
        check_json(rel, text)
    elif rel.endswith(".txt"):
        check_text(rel, text)


def split_count(arg, what):
    """'GLOB :: N' -> (GLOB, N). The number of runs must be given, so that no page relies on a default."""
    parts = [p.strip() for p in arg.split(" :: ")]
    if len(parts) != 2 or not parts[1].isdigit():
        raise SystemExit(f"{what}: write the expected number of runs, as {{{{{what}:GLOB :: N}}}}: {arg!r}")
    return parts[0], int(parts[1])


def check_count(files, n, pattern, what):
    if len(files) != n:
        raise SystemExit(f"{what}: {pattern} matches {len(files)} logs, expected {n}")
