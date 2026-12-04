"""Self-test for tools/gen_r2.py: four damaged copies of the JDBC logs must each stop the generation.

  python -I -X utf8 tools/selftest_gen.py [repo root]

For ROUND4 (results/tidb/r4_tz_jdbc_*.txt) and ROUND3 (results/tidb/r3_tz_jdbc_*.txt), the script copies tools/ and
results/ into a temporary folder, damages the copy in one way, runs gen_r2.py on the copy and checks that it stops
with the message of the check meant to catch that damage:
  number    one value in one log changed (-32400 s to -32340 s)         -> "same:" (the three runs differ)
  exit      all three logs end with "# exit code: 1"                    -> "exit code:"
  missing   one of the three logs deleted                               -> "same:" ... "expected 3"
  swap      in all three logs, the results under "== (i)" and "== (ii)" swapped, headers kept
                                                                        -> "expectb:"
Before the damaged runs, the undamaged copy must generate a page byte-identical to the one in the repository, so a
failure below is caused by the damage and not by the copy. Nothing in the repository is changed.
Exit code 0 when every case behaves as described, 1 otherwise.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), ".."))
TARGETS = [("tools/ROUND4.tpl.md", "results/tidb/r4_tz_jdbc_*.txt", "ROUND4-RESULTS.md"),
           ("tools/ROUND3.tpl.md", "results/tidb/r3_tz_jdbc_*.txt", "ROUND3-RESULTS.md")]


def logs(work, pattern):
    files = sorted(glob.glob(os.path.join(work, pattern)))
    if len(files) != 3:
        raise SystemExit(f"selftest: expected 3 logs for {pattern}, found {len(files)}")
    return files


def edit(path, fn):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    new = fn(text)
    if new == text:
        raise SystemExit(f"selftest: the damage did not change {path}")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)


def change_number(text):
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("== (i) "))
    k = next(i for i in range(start, len(lines)) if "-32400 s" in lines[i])
    lines[k] = lines[k].replace("-32400 s", "-32340 s", 1)
    return "\n".join(lines)


def exit_one(text):
    return re.sub(r"^# exit code: 0$", "# exit code: 1", text, flags=re.M)


def swap_i_ii(text):
    lines = text.split("\n")
    i = next(k for k, l in enumerate(lines) if l.startswith("== (i) "))
    ii = next(k for k, l in enumerate(lines) if l.startswith("== (ii) "))
    iii = next(k for k, l in enumerate(lines) if l.startswith("== (iii) "))
    return "\n".join(lines[:i + 1] + lines[ii + 1:iii] + [lines[ii]] + lines[i + 1:ii] + lines[iii:])


def damage(work, pattern, case):
    files = logs(work, pattern)
    if case == "number":
        edit(files[1], change_number)
    elif case == "exit":
        for f in files:
            edit(f, exit_one)
    elif case == "missing":
        os.remove(files[2])
    elif case == "swap":
        for f in files:
            edit(f, swap_i_ii)


EXPECT = {"number": ["same:", "differ"], "exit": ["exit code:", "expected 0"],
          "missing": ["same:", "expected 3"], "swap": ["expectb:", "block (i)"]}


def generate(work, template, out):
    p = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(work, "tools", "gen_r2.py"), work,
                        os.path.join(work, template), out], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, (p.stdout + p.stderr).strip()


def fresh_copy(tmp):
    work = os.path.join(tmp, "repo")
    if os.path.exists(work):
        shutil.rmtree(work)
    for d in ("tools", "results"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(work, d))
    return work


def main():
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for template, pattern, page in TARGETS:
            work = fresh_copy(tmp)
            out = os.path.join(tmp, "out.md")
            code, msg = generate(work, template, out)
            with open(os.path.join(ROOT, page), "rb") as a, open(out, "rb") as b:
                same_bytes = code == 0 and a.read() == b.read()
            print(f"{page} undamaged: exit {code}, identical to the page in the repository: {same_bytes}")
            if not same_bytes:
                print(f"  FAIL: {msg}")
                failed += 1
                continue
            for case, words in EXPECT.items():
                work = fresh_copy(tmp)
                damage(work, pattern, case)
                code, msg = generate(work, template, out)
                last = msg.splitlines()[-1] if msg else ""
                ok = code != 0 and all(w in last for w in words)
                print(f"{page} {case}: exit {code}, {'stopped by the intended check' if ok else 'FAIL'}: {last}")
                failed += not ok
    print(f"{'0 failed' if not failed else f'{failed} failed'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
