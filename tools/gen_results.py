"""Fill RESULTS.md (English) or RESULTS.ja.md (Japanese) from a template, taking every log excerpt straight from
results/.

  python -I -X utf8 tools/gen_results.py . tools/RESULTS.en.tpl.md RESULTS.md
  python -I -X utf8 tools/gen_results.py . tools/RESULTS.tpl.md RESULTS.ja.md

The text that {{same}} writes is in English when the template's name ends with ".en.tpl.md", and in Japanese
otherwise.

Placeholders
  {{runat:REL}}   the "# run at:" value of a log
  {{sql:REL}}     a file's full text
  {{body:REL}}    a single-session log without its header block
  {{steps:REL}}   a two-session log's step trace (from "## <scenario>" up to "## prep")
  {{prep:REL}}    a two-session log's prep output
  {{same:GLOB :: N}}  checks that GLOB matches exactly N runs and that every run gave the same output, and names
                  the files. Stops with an error when the count is wrong or they differ, so the page never claims it
                  wrongly.
Every log a placeholder reads is checked first (tools/logcheck.py): a text log must end with its exit-code line and
every exit code must be 0; a two-session log (round 1 has no status field) must have no incomplete step and no
exited psql.
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import logcheck  # noqa: E402

root, template, output = sys.argv[1:4]
EN = os.path.basename(template).endswith(".en.tpl.md")


def read(rel):
    with open(os.path.join(root, rel), encoding="utf-8") as f:
        text = f.read()
    logcheck.check(rel, text)
    return text


def body(rel):
    text = read(rel)
    return text.split("\n\n", 1)[1].rstrip() + "\n"


def steps(rel):
    text = read(rel)
    start = text.index("\n## ") + 1
    end = text.index("\n## prep\n")
    return text[start:end].rstrip() + "\n"


def prep(rel):
    text = read(rel)
    return text.split("\n## prep\n", 1)[1].rstrip() + "\n"


def runat(rel):
    m = re.search(r"^# run at: (.+)$", read(rel), re.M)
    return m.group(1)


SKIP = re.compile(r'^NOTICE:  00000: (table|type) ".*" does not exist, skipping$')


def norm_single(rel):
    lines = body(rel).splitlines()
    out = []
    for i, l in enumerate(lines):
        if SKIP.match(l):
            continue
        if l.startswith("LOCATION:") and i and SKIP.match(lines[i - 1]):
            continue
        out.append(l)
    return out


def norm_two(rel):
    d = json.loads(read(rel))
    return [(s["brief"], s["session"], s["sql"], tuple(s["output"]), s.get("waited"), s.get("completed"))
            for s in d["steps"]]


def same(arg):
    pattern, n = logcheck.split_count(arg, "same")
    files = sorted(glob.glob(os.path.join(root, pattern)))
    logcheck.check_count(files, n, pattern, "same")
    if n < 2:
        raise SystemExit(f"same: {pattern}: comparing needs at least 2 runs")
    rels = [os.path.relpath(f, root).replace(os.sep, "/") for f in files]
    if pattern.endswith(".json"):
        ref = norm_two(rels[0])
        bad = [r for r in rels[1:] if norm_two(r) != ref]
        what = "match in the SQL, output and waiting of every step" if EN else "各手順の SQL・出力・待ちの有無"
        names = [r[:-5] + ".txt" for r in rels]
        for t in names:
            read(t)  # the text log: its prep's psql exit code
    else:
        ref = norm_single(rels[0])
        bad = [r for r in rels[1:] if norm_single(r) != ref]
        skipped = any(SKIP.match(l) for r in rels for l in body(r).splitlines())
        if EN:
            what = "give the same output" + (' (apart from the "does not exist, skipping" NOTICE)' if skipped else "")
        else:
            what = "出力（「存在しないので飛ばす」の NOTICE を除く）" if skipped else "出力"
        names = rels
    if bad:
        raise SystemExit(f"same: {bad} differ from {rels[0]}")
    if EN:
        return f"{len(names)} runs {what}: " + ", ".join(f"`{n}`" for n in names)
    listed = "、".join(f"`{n}`" for n in names)
    return f"{len(names)}回の{what}が一致: {listed}"


FUNCS = {"runat": runat, "sql": read, "body": body, "steps": steps, "prep": prep, "same": same}

with open(template, encoding="utf-8") as f:
    tpl = f.read()
result = re.sub(r"\{\{(\w+):([^}]+)\}\}", lambda m: FUNCS[m.group(1)](m.group(2)).rstrip("\n"), tpl)
left = re.findall(r"\{\{.*?\}\}", result)
if left:
    raise SystemExit(f"unfilled placeholders: {left}")
with open(output, "w", encoding="utf-8", newline="\n") as f:
    f.write(result)
print(f"wrote {output}: {len(result.splitlines())} lines")
