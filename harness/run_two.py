"""Run a multi-session scenario: one psql process per session, fed one statement at a time.

  python -I harness/run_two.py pg17 case7-1 RR
  python -I harness/run_two.py tidb case7-1 RR --runs 3

Sessions are the names used in the scenario's steps (A, B, C, ..., at most 8).
After each statement the runner sends `\\echo @@DONE n@@` and reads until that line comes back.
If it does not come back within --block seconds, the step is recorded as waiting and the
scenario moves on; its output is collected later (AWAIT, or before the session's next step).
psql runs with -a, so each statement is echoed when psql reads it, which is only after the
previous statement finished. Output lines carry the time they arrived.

A run fails, stops at once and makes the exit code nonzero when
  - the prep SQL prints an ERROR line or psql exits nonzero on it,
  - a session does not return the row of its ready check (SELECT 1 AS ready),
  - a session's psql exits (end of output) before a step's marker comes back,
  - a waiting step's output is not collected within --long-wait seconds.
A failed run is saved with the prefix FAILED_ so that run globs do not pick it up.
"""
from __future__ import annotations

import argparse
import json
import os
import queue
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Target, file_stamp, header, out_dir, write_text  # noqa: E402
from run_single import run_sql  # noqa: E402
from scenarios import AWAIT, COMMIT_OR_ROLLBACK, LEVELS, SCENARIOS  # noqa: E402

MAX_SESSIONS = 8
BRIEF_SCENARIOS = ("case5", "case6", "case7-1", "case7-2")


class RunFailed(Exception):
    pass


class Session:
    def __init__(self, name: str, target: Target, t0: float, tag: str):
        self.name, self.target, self.t0 = name, target, t0
        app = f"pgcompat-{name}"
        self.container = f"pgcompat-{tag}-{name.lower()}"
        self.proc = subprocess.Popen(
            target.psql_cmd(app, container=self.container), stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=target.proc_env(app), bufsize=0,
        )
        self.lines: "queue.Queue[tuple[float, str | None]]" = queue.Queue()
        self.raw: list[tuple[float, str]] = []
        self.pending: dict | None = None
        self.last: dict | None = None
        self.exited = False
        threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self) -> None:
        for b in iter(self.proc.stdout.readline, b""):
            line = self.target.redact(b.decode("utf-8", errors="replace").rstrip("\r\n"))
            t = time.monotonic() - self.t0
            self.raw.append((t, line))
            self.lines.put((t, line))
        self.lines.put((time.monotonic() - self.t0, None))

    def send(self, step: dict) -> None:
        payload = f"{step['sql']}\n\\echo @@DONE {step['n']}@@\n"
        step["sent_at"] = round(time.monotonic() - self.t0, 3)
        try:
            self.proc.stdin.write(payload.encode("utf-8"))
            self.proc.stdin.flush()
        except OSError as e:
            step["output"].append(f"<send failed: {e}>")
            self.exited = True

    def collect(self, step: dict, timeout: float) -> str:
        """Read output for `step` until its marker. Returns "done", "timeout" or "exited"."""
        if self.exited:
            step["output"].append("<psql exited>")
            return "exited"
        marker = f"@@DONE {step['n']}@@"
        deadline = time.monotonic() + timeout
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                return "timeout"
            try:
                t, line = self.lines.get(timeout=left)
            except queue.Empty:
                return "timeout"
            if line is None:
                self.exited = True
                step["output"].append("<psql exited>")
                step["exited_at"] = round(t, 3)
                return "exited"
            if line == marker:
                step["done_at"] = round(t, 3)
                return "done"
            if line.startswith("\\echo @@DONE"):
                continue
            step["output"].append(line)
            step.setdefault("first_output_at", round(t, 3))

    def close(self) -> None:
        try:
            self.proc.stdin.write(b"\\q\n")
            self.proc.stdin.flush()
            self.proc.stdin.close()
        except OSError:
            pass
        try:
            self.proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            subprocess.run(["docker", "rm", "-f", self.container], capture_output=True)


def has_error(step: dict | None) -> bool:
    return bool(step) and any(l.startswith("ERROR:") for l in step["output"])


def prep_failure(prep_out: str) -> str | None:
    errors = [l for l in prep_out.splitlines() if l.startswith("ERROR:")]
    if errors:
        return "prep printed " + errors[0]
    last = prep_out.rstrip().splitlines()[-1] if prep_out.strip() else ""
    if last.startswith("# psql exit code:") and last.split(":")[1].strip() != "0":
        return "prep psql " + last[2:]
    return None


def ready_ok(output: list[str]) -> bool:
    """The ready check returned its one row: the column header `ready`, the value 1 and `(1 row)`."""
    stripped = [l.strip() for l in output]
    return "ready" in stripped and "1" in stripped and "(1 row)" in stripped


def session_names(steps_def: list) -> list[str]:
    names: list[str] = []
    for _, name, _ in steps_def:
        if name not in names:
            names.append(name)
    if len(names) > MAX_SESSIONS:
        raise SystemExit(f"{len(names)} sessions; at most {MAX_SESSIONS}")
    return names


def finish(step: dict, how: str, waited_collect: bool) -> None:
    """Record how collecting a step ended; raise when it did not complete."""
    step["completed"] = how == "done"
    if how == "done":
        return
    step["failure"] = how
    where = f"step {step['brief']} ({step['session']})"
    if how == "exited":
        raise RunFailed(f"{where}: psql exited before the step finished")
    raise RunFailed(f"{where}: output not collected within the long wait" if waited_collect
                    else f"{where}: no marker")


def run_once(target: Target, scen: str, level_key: str, block: float, long_wait: float) -> dict:
    level = LEVELS[level_key]
    prep, steps_def = SCENARIOS[scen](level)
    names = session_names(steps_def)
    result = {"target": target.name, "scenario": scen, "level": level, "block_seconds": block,
              "long_wait_seconds": long_wait, "sessions": names, "status": "ok", "failure": None,
              "prep_output": "", "steps": [], "raw": {}}
    result["prep_output"] = prep_out = run_sql(target, prep, appname="pgcompat-prep")
    bad = prep_failure(prep_out)
    if bad:
        result["status"], result["failure"] = "failed", bad
        return result
    t0 = time.monotonic()
    tag = f"{os.getpid()}-{int(time.time())}"
    sessions = {n: Session(n, target, t0, tag) for n in names}
    record: list[dict] = result["steps"]
    try:
        for name, s in sessions.items():
            ready = {"n": 0, "brief": 0, "session": name, "sql": "SELECT 1 AS ready;", "output": []}
            s.send(ready)
            how = s.collect(ready, long_wait)
            if how != "done":
                raise RunFailed(f"session {name} did not become ready ({how}): " + " / ".join(ready["output"]))
            if not ready_ok(ready["output"]):
                raise RunFailed(f"session {name} did not return the ready row: " + " / ".join(ready["output"]))
        for i, (brief, name, sql) in enumerate(steps_def, start=1):
            s = sessions[name]
            if sql == AWAIT:
                step = s.pending
                if step is None:
                    record.append({"n": i, "brief": brief, "session": name, "sql": AWAIT,
                                   "note": "nothing was waiting (the earlier step had already finished)", "output": []})
                    continue
                step["awaited_from"] = round(time.monotonic() - t0, 3)
                s.pending = None
                record.append({"n": i, "brief": brief, "session": name, "sql": AWAIT,
                               "note": f"result of step {step['brief']} is shown there", "output": []})
                finish(step, s.collect(step, long_wait), True)
                s.last = step
                continue
            if s.pending is not None:
                p, s.pending = s.pending, None
                finish(p, s.collect(p, long_wait), True)
                s.last = p
            if sql == COMMIT_OR_ROLLBACK:
                sql = "ROLLBACK;" if has_error(s.last) else "COMMIT;"
            step = {"n": i, "brief": brief, "session": name, "sql": sql, "output": []}
            record.append(step)
            s.send(step)
            how = s.collect(step, block)
            if how == "done":
                step["completed"], step["waited"] = True, False
                s.last = step
            elif how == "timeout":
                step["waited"] = True
                s.pending = step
            else:
                finish(step, how, False)
        for s in sessions.values():
            if s.pending is not None:
                p, s.pending = s.pending, None
                finish(p, s.collect(p, long_wait), True)
    except RunFailed as e:
        result["status"], result["failure"] = "failed", str(e)
    finally:
        for s in sessions.values():
            s.close()
    result["raw"] = {n: s.raw for n, s in sessions.items()}
    return result


def render(result: dict) -> str:
    numbering = ("step numbers follow the brief's table" if result["scenario"] in BRIEF_SCENARIOS
                 else "not in the brief; step numbers are harness/scenarios.py's own")
    out = [f"## {result['scenario']} / {result['level']}  (wait threshold {result['block_seconds']}s)",
           f"## {numbering}; times are seconds since all sessions started", ""]
    if result["status"] != "ok":
        out.insert(0, f"## RUN FAILED: {result['failure']}")
    for st in result["steps"]:
        if st["sql"] == AWAIT:
            out.append(f"step {st['brief']:>2} {st['session']}  (record) {st['note']}")
            continue
        line = f"step {st['brief']:>2} {st['session']}  [sent {st['sent_at']:7.3f}s"
        if st.get("done_at") is not None:
            line += f", done {st['done_at']:7.3f}s"
        line += "]"
        if st.get("waited"):
            line += "  WAITED (no reply within threshold)"
        if st.get("completed") is False:
            line += f"  NOT COMPLETED ({st.get('failure')})"
        elif st.get("waited") and "completed" not in st:
            line += "  NOT COLLECTED (run stopped)"
        out.append(line)
        for l in st["output"]:
            out.append("        | " + l)
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("scenario", choices=sorted(SCENARIOS))
    ap.add_argument("level", choices=sorted(LEVELS))
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--block", type=float, default=5.0)
    ap.add_argument("--long-wait", type=float, default=90.0)
    ap.add_argument("--no-save", action="store_true")
    ap.add_argument("--prefix", default="", help="put before the log file name, to keep a recheck apart from the main runs")
    a = ap.parse_args()
    target = Target(a.target)
    sys.stdout.reconfigure(encoding="utf-8")
    for r in range(1, a.runs + 1):
        title = f"{a.scenario} {LEVELS[a.level]} run {r}/{a.runs}"
        head = header(target, title)
        result = run_once(target, a.scenario, a.level, a.block, a.long_wait)
        text = head + "\n" + render(result) + "\n## prep\n" + result["prep_output"]
        failed = result["status"] != "ok"
        if not a.no_save:
            prefix = "FAILED_" if failed else ""
            base = os.path.join(out_dir(target), f"{prefix}{a.prefix}{a.scenario}_{a.level}_run{r}_{file_stamp()}")
            write_text(base + ".txt", text)
            write_text(base + ".json", json.dumps(result, ensure_ascii=False, indent=1))
            print(f"saved: {base}.txt")
        print(text)
        if failed:
            print(f"RUN FAILED: {result['failure']}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
