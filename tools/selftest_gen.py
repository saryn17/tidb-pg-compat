"""Self-test for tools/gen_r2.py: damaged copies of the JDBC logs must stop the generation of every page that uses them.

  python -I -X utf8 tools/selftest_gen.py [repo root]

The script copies tools/ and results/ into a temporary folder, damages the copy in one way, runs gen_r2.py on the copy
for each template that reads the damaged logs, and checks that it stops with the message of a check meant to catch
that damage:
  number    one value in one log changed (-32400 s to -32340 s)         -> "same:" (the three runs differ), or the
                                                                           block check, when it comes first
  exit      all three logs end with "# exit code: 1"                    -> "exit code:"
  missing   one of the three logs deleted                               -> "same:" ... "expected 3"
  swap      in all three logs, the results under "== (i)" and "== (ii)" swapped, headers kept
                                                                        -> "expectb:" ... "block (i)"
  value     in all three logs, only the "c_local DEFAULT LOCALTIMESTAMP" lines of (i) and (ii) swapped; the
            "SHOW TimeZone" lines stay, so only a check of that value in its block can catch it
                                                                        -> "expectb:" ... "block (i)"
Round 4 logs (results/tidb/r4_tz_jdbc_*.txt): ROUND4-RESULTS.md, ROUND4-RESULTS.ja.md and the report drafts 03 and
04 (ja, en) get all five; report 01 gets the first four, as it makes no claim about the swapped value. Round 3 logs
(results/tidb/r3_tz_jdbc_*.txt): ROUND3-RESULTS.md and ROUND3-RESULTS.ja.md get the first four; the value lines of
their blocks are the same in (i) and (ii), so swapping them changes nothing.
The report drafts (reports/) and their templates (tools/reports/) are kept on the author's machine and are not in the
published repository. Where tools/reports/ is absent, the report targets are skipped, and each skip is printed.
Before the damaged runs, the undamaged copy must generate pages byte-identical to the ones in the repository, so a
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
FOUR = ["number", "exit", "missing", "swap"]
ALL = FOUR + ["value"]
REPORTS = [(f"tools/reports/{lang}/{name}.tpl.md", f"reports/{lang}/{name}.md", cases)
           for lang in ("ja", "en")
           for name, cases in (("01-tz-naive-input", FOUR), ("03-tz-to-timestamp", ALL),
                               ("04-jdbc-session-timezone", ALL))]
TARGETS = [("results/tidb/r4_tz_jdbc_*.txt", [("tools/ROUND4.en.tpl.md", "ROUND4-RESULTS.md", ALL),
                                              ("tools/ROUND4.tpl.md", "ROUND4-RESULTS.ja.md", ALL)] + REPORTS),
           ("results/tidb/r3_tz_jdbc_*.txt", [("tools/ROUND3.en.tpl.md", "ROUND3-RESULTS.md", FOUR),
                                              ("tools/ROUND3.tpl.md", "ROUND3-RESULTS.ja.md", FOUR)])]
EXPECT = {"number": [["same:", "differ"], ["expectb:", "block (i)"]], "exit": [["exit code:", "expected 0"]],
          "missing": [["same:", "expected 3"]], "swap": [["expectb:", "block (i)"]],
          "value": [["expectb:", "block (i)"]]}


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


def heads(lines):
    return [next(k for k, l in enumerate(lines) if l.startswith(f"== {b} ")) for b in ("(i)", "(ii)", "(iii)")]


def change_number(text):
    lines = text.split("\n")
    start = heads(lines)[0]
    k = next(i for i in range(start, len(lines)) if "-32400 s" in lines[i])
    lines[k] = lines[k].replace("-32400 s", "-32340 s", 1)
    return "\n".join(lines)


def exit_one(text):
    return re.sub(r"^# exit code: 0$", "# exit code: 1", text, flags=re.M)


def swap_i_ii(text):
    lines = text.split("\n")
    i, ii, iii = heads(lines)
    return "\n".join(lines[:i + 1] + lines[ii + 1:iii] + [lines[ii]] + lines[i + 1:ii] + lines[iii:])


def swap_value(text):
    lines = text.split("\n")
    i, ii, iii = heads(lines)
    key = "    c_local DEFAULT LOCALTIMESTAMP: "
    a = next(k for k in range(i, ii) if lines[k].startswith(key))
    b = next(k for k in range(ii, iii) if lines[k].startswith(key))
    lines[a], lines[b] = lines[b], lines[a]
    return "\n".join(lines)


def damage(work, pattern, case):
    files = logs(work, pattern)
    if case == "number":
        edit(files[1], change_number)
    elif case == "missing":
        os.remove(files[2])
    else:
        for f in files:
            edit(f, {"exit": exit_one, "swap": swap_i_ii, "value": swap_value}[case])


def generate(work, template, out):
    p = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(work, "tools", "gen_r2.py"), work,
                        os.path.join(work, template), out], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, (p.stdout + p.stderr).strip()


def fresh_copy(tmp):
    work = os.path.join(tmp, "repo")
    if os.path.exists(work):
        shutil.rmtree(work)
    for d in ("tools", "results", "java", "sql"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(work, d))
    return work


def main():
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "out.md")
        for pattern, pages in TARGETS:
            work = fresh_copy(tmp)
            ok_pages = []
            for template, page, cases in pages:
                if template.startswith("tools/reports/") and not os.path.exists(os.path.join(ROOT, template)):
                    print(f"{page}: skipped, {template} is not in this checkout")
                    continue
                code, msg = generate(work, template, out)
                with open(os.path.join(ROOT, page), "rb") as a, open(out, "rb") as b:
                    same_bytes = code == 0 and a.read() == b.read()
                print(f"{page} undamaged: exit {code}, identical to the page in the repository: {same_bytes}")
                if same_bytes:
                    ok_pages.append((template, page, cases))
                else:
                    print(f"  FAIL: {msg}")
                    failed += 1
            for case in ALL:
                runs = [(t, p) for t, p, cases in ok_pages if case in cases]
                if not runs:
                    continue
                work = fresh_copy(tmp)
                damage(work, pattern, case)
                for template, page in runs:
                    code, msg = generate(work, template, out)
                    last = msg.splitlines()[-1] if msg else ""
                    ok = code != 0 and any(all(w in last for w in words) for words in EXPECT[case])
                    print(f"{page} {case}: exit {code}, {'stopped by the intended check' if ok else 'FAIL'}: {last}")
                    failed += not ok
    print(f"{'0 failed' if not failed else f'{failed} failed'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
