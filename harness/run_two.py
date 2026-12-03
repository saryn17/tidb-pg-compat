"""Run a two-session scenario: two psql processes, fed one statement at a time.

  python -I harness/run_two.py pg17 case7-1 RR
  python -I harness/run_two.py tidb case7-1 RR --runs 3

After each statement the runner sends `\\echo @@DONE n@@` and reads until that line comes back.
If it does not come back within --block seconds, the step is recorded as waiting and the
scenario moves on; its output is collected later (AWAIT, or before the session's next step).
psql runs with -a, so each statement is echoed when psql reads it, which is only after the
previous statement finished. Output lines carry the time they arrived.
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

LONG_WAIT = 90.0


class Session:
    def __init__(self, name: str, target: Target, t0: float):
        self.name, self.target, self.t0 = name, target, t0
        app = f"pgcompat-{name}"
        self.proc = subprocess.Popen(
            target.psql_cmd(app), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, env=target.proc_env(app), bufsize=0,
        )
        self.lines: "queue.Queue[tuple[float, str | None]]" = queue.Queue()
        self.raw: list[tuple[float, str]] = []
        self.pending: dict | None = None
        self.last: dict | None = None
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
        self.proc.stdin.write(payload.encode("utf-8"))
        self.proc.stdin.flush()

    def collect(self, step: dict, timeout: float) -> bool:
        """Read output for `step` until its marker. Returns True when the marker arrived."""
        marker = f"@@DONE {step['n']}@@"
        deadline = time.monotonic() + timeout
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                return False
            try:
                t, line = self.lines.get(timeout=left)
            except queue.Empty:
                return False
            if line is None:
                step["output"].append("<psql exited>")
                step["done_at"] = round(t, 3)
                return True
            if line == marker:
                step["done_at"] = round(t, 3)
                return True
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


def has_error(step: dict | None) -> bool:
    return bool(step) and any(l.startswith("ERROR:") for l in step["output"])


def run_once(target: Target, scen: str, level_key: str, block: float) -> dict:
    level = LEVELS[level_key]
    prep, steps_def = SCENARIOS[scen](level)
    prep_out = run_sql(target, prep, appname="pgcompat-prep")
    t0 = time.monotonic()
    sessions = {n: Session(n, target, t0) for n in ("A", "B")}
    record: list[dict] = []
    try:
        for name, s in sessions.items():
            ready = {"n": 0, "session": name, "sql": "SELECT 1 AS ready;", "output": []}
            s.send(ready)
            if not s.collect(ready, LONG_WAIT):
                raise SystemExit(f"session {name} did not become ready")
        for i, (brief, name, sql) in enumerate(steps_def, start=1):
            s = sessions[name]
            if sql == AWAIT:
                step = s.pending
                if step is None:
                    record.append({"n": i, "brief": brief, "session": name, "sql": AWAIT,
                                   "note": "nothing was waiting (the earlier step had already finished)", "output": []})
                    continue
                step["awaited_from"] = round(time.monotonic() - t0, 3)
                step["completed"] = s.collect(step, LONG_WAIT)
                s.pending, s.last = None, step
                record.append({"n": i, "brief": brief, "session": name, "sql": AWAIT,
                               "note": f"result of step {step['brief']} is shown there", "output": []})
                continue
            if s.pending is not None:
                p = s.pending
                p["completed"] = s.collect(p, LONG_WAIT)
                s.pending, s.last = None, p
            if sql == COMMIT_OR_ROLLBACK:
                sql = "ROLLBACK;" if has_error(s.last) else "COMMIT;"
            step = {"n": i, "brief": brief, "session": name, "sql": sql, "output": []}
            record.append(step)
            s.send(step)
            if s.collect(step, block):
                step["completed"] = True
                step["waited"] = False
                s.last = step
            else:
                step["waited"] = True
                s.pending = step
        for s in sessions.values():
            if s.pending is not None:
                p = s.pending
                p["completed"] = s.collect(p, LONG_WAIT)
                s.pending = None
    finally:
        for s in sessions.values():
            s.close()
    return {
        "target": target.name, "scenario": scen, "level": level, "block_seconds": block,
        "prep_output": prep_out, "steps": record,
        "raw": {n: s.raw for n, s in sessions.items()},
    }


def render(result: dict) -> str:
    from_brief = result["scenario"] in ("case5", "case6", "case7-1", "case7-2")
    numbering = ("step numbers follow the brief's table" if from_brief
                 else "not in the brief; step numbers are harness/scenarios.py's own")
    out = [f"## {result['scenario']} / {result['level']}  (wait threshold {result['block_seconds']}s)",
           f"## {numbering}; times are seconds since both sessions started", ""]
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
            line += "  NOT COMPLETED"
        out.append(line)
        for l in st["output"]:
            out.append("        | " + l)
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("scenario", choices=sorted(SCENARIOS))
    ap.add_argument("level", choices=sorted(LEVELS))
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--block", type=float, default=5.0)
    a = ap.parse_args()
    target = Target(a.target)
    sys.stdout.reconfigure(encoding="utf-8")
    for r in range(1, a.runs + 1):
        title = f"{a.scenario} {LEVELS[a.level]} run {r}/{a.runs}"
        result = run_once(target, a.scenario, a.level, a.block)
        text = header(target, title) + "\n" + render(result) + "\n## prep\n" + result["prep_output"]
        base = os.path.join(out_dir(target), f"{a.scenario}_{a.level}_run{r}_{file_stamp()}")
        write_text(base + ".txt", text)
        write_text(base + ".json", json.dumps(result, ensure_ascii=False, indent=1))
        print(f"saved: {base}.txt")
        print(text)


if __name__ == "__main__":
    main()
