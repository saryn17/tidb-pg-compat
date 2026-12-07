"""Fill a result page (ROUND2-RESULTS.md, ROUND2-RESULTS-1.md to ROUND2-RESULTS-7.md, ROUND3-RESULTS.md to
ROUND6-RESULTS.md, or their Japanese versions *.ja.md) from a template, taking every log excerpt straight from results/.

  python -I -X utf8 tools/gen_r2.py . tools/ROUND2.en.tpl.md ROUND2-RESULTS.md
  python -I -X utf8 tools/gen_r2.py . tools/ROUND2.tpl.md ROUND2-RESULTS.ja.md
  (the same for ROUND2-1 to ROUND2-7 and ROUND3 to ROUND6)

The text that placeholders write (run counts, "the same apart from LOCATION lines", the expected lines, the table of
parallel runs) is in English when the template's name ends with ".en.tpl.md", and in Japanese otherwise.

Placeholders (REL is a path relative to the repo root)
  {{runat:REL}}      the "# run at:" value of a log
  {{sql:REL}}        a file's full text
  {{body:REL}}       a single-session log without its header block
  {{steps:REL}}      a two-session log's step trace (from "## <scenario>" up to "## prep")
  {{prep:REL}}       a two-session log's prep output
  {{same:GLOB :: N}} GLOB matches exactly N runs and every run gave the same output (two-session: also status
                     ok); names the files. Stops with an error when the count is wrong or they differ.
  {{eq:RELA|RELB}}   two logs of different targets gave the same output apart from LOCATION lines.
                     Stops with an error when they differ, so the page never claims it wrongly.
  {{par:REL,REL,...}} a table of parallel-run logs: target, file, the counted outcomes, the check line.
                     Stops when a check line is not all true.
  {{expect:GLOB :: N :: WANT...}}  every two-session log matching GLOB: step N's output has the expected text
                     (WANT is TEXT, !TEXT for "no line has it" or #N TEXT for "exactly N lines have it").
                     Three identical runs show the result is reproducible, not that it is the one meant;
                     this checks the SQLSTATE, rows and tags the page's claims rest on. Stops when not met.
  {{expectl:GLOB :: WANT...}}  the same for single-session logs (whole output, header dropped).
                     expect and expectl look at whether a line is there and how many there are. They do not check
                     which condition (connection mode, session, step block) a line belongs to.
  {{expectb:GLOB :: BLOCK :: WANT...}}  as expectl, within the block headed "== BLOCK" only. Used for the JDBC
                     logs of rounds 3 and 4, whose blocks are the connection modes (i), (ii), ...
  {{build:GLOB}}     the TiDB build in the headers of the logs; stops when one lacks it or they differ.
  {{server:GLOB}}    the "# server:" header value (server_version_num | version()) of the text logs; stops when one
                     lacks it, records a failed query, or they differ. Used for Aurora DSQL in round 5.
  {{waited:GLOB :: N :: yes|no}}  every two-session log matching GLOB: step N waited (no reply within the
                     threshold) or did not. Stops when not met. expect cannot see this; it is in the step's record.
Every log a placeholder reads is checked first (tools/logcheck.py): a text log must end with its exit-code line and
every exit code must be the experiment's expected value (0 unless logcheck.EXPECTED_EXIT says otherwise); a
two-session log must have status ok (round 1 logs, which have no status, must have no incomplete step).
Placeholders that write little or nothing (of these, only checkb is used by the templates in tools/):
  {{part:REL :: START :: END}}  the lines of a log from the line containing START up to the line containing END.
  {{buildid:GLOB}} {{nsame:GLOB :: N}} {{nssame:GLOB :: N}}  the build name only; the number of identical runs
                     only (nssame for Spring logs, as ssame).
  {{check:...}} {{checkl:...}} {{checkeq:...}}  as expect, expectl and eq, but they write nothing. Like expect and
                     expectl, check and checkl look at whether a line is there and how many, not at its condition.
  {{checkb:GLOB :: BLOCK :: WANT...}}  as expectb, but writes nothing. ROUND6 uses it for a claim about a JDBC log
                     that it links to but does not quote, so the claim is checked in its connection mode's block.
  {{checkparteq:RELA|RELB :: START :: END}}  the same part of two logs is identical apart from LOCATION lines and
                     psql's error-field NAME lines; writes nothing.
Normalisation for same/eq: the header block, "does not exist, skipping" notices, server PIDs, and the random
keys of pg_dump's restrict / unrestrict lines.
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


def t(ja, en):
    """The Japanese or the English wording of a placeholder's text, by the template's language."""
    return en if EN else ja


SEP = t("、", ", ")


def read(rel):
    """A file's text. A log in results/ is checked first (logcheck.check: exit code, or the two-session status)."""
    with open(os.path.join(root, rel), encoding="utf-8") as f:
        text = f.read()
    logcheck.check(rel, text)
    return text


def strip_header(text):
    lines = text.splitlines()
    i = 0
    while i < len(lines) and (lines[i].startswith("# ") or not lines[i].strip()):
        i += 1
    return lines[i:]


def body(rel):
    return "\n".join(strip_header(read(rel))).rstrip() + "\n"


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


SKIP = re.compile(r'^NOTICE:  00000: .* does not exist, skipping$')
PID = re.compile(r"(server process with PID|[Pp]rocess) \d+")
RESTRICT = re.compile(r"^\\(un)?restrict \S+$")  # pg_dump writes a new random key on every run


def norm_lines(lines, drop_location):
    out = []
    for i, l in enumerate(lines):
        if SKIP.match(l):
            continue
        if l.startswith("LOCATION:") and (drop_location or (i and SKIP.match(lines[i - 1]))):
            continue
        l = RESTRICT.sub(lambda m: "\\" + (m.group(1) or "") + "restrict KEY", l)
        out.append(PID.sub(r"\1 N", l))
    return out


def norm_single(rel, drop_location=False):
    return norm_lines(strip_header(read(rel)), drop_location)


def norm_two(rel, drop_location=False):
    d = json.loads(read(rel))
    return d.get("status"), [(s["brief"], s["session"], s["sql"], tuple(norm_lines(s["output"], drop_location)),
                              s.get("waited"), s.get("completed")) for s in d["steps"]]


def same(arg):
    pattern, n = logcheck.split_count(arg, "same")
    files = sorted(glob.glob(os.path.join(root, pattern)))
    logcheck.check_count(files, n, pattern, "same")
    if n < 2:
        raise SystemExit(f"same: {pattern}: comparing needs at least 2 runs")
    rels = [os.path.relpath(f, root).replace(os.sep, "/") for f in files]
    if pattern.endswith(".json"):
        vals = [norm_two(r) for r in rels]
        if any(v[0] != "ok" for v in vals):
            raise SystemExit(f"same: a run of {pattern} is not ok")
        what = t("各手順の SQL・出力・待ちの有無", "match in the SQL, output and waiting of every step")
        names = [r[:-5] + ".txt" for r in rels]
        for name in names:
            read(name)  # the text log: its prep's psql exit code
    else:
        vals = [norm_single(r) for r in rels]
        body_lines = [l for r in rels for l in strip_header(read(r))]
        dropped = []
        if any(SKIP.match(l) for l in body_lines):
            dropped.append(t("「存在しないので飛ばす」の NOTICE 行", 'the "does not exist, skipping" NOTICE lines'))
        if any(RESTRICT.match(l) for l in body_lines):
            dropped.append(t("pg_dump が毎回変える `\\restrict` の鍵", "the `\\restrict` key that pg_dump changes on every run"))
        if EN:
            what = "give the same output" + (f" (apart from {' and '.join(dropped)})" if dropped else "")
        else:
            what = f"出力（{'、'.join(dropped)}を除く）" if dropped else "出力"
        names = rels
    bad = [r for r, v in zip(rels[1:], vals[1:]) if v != vals[0]]
    if bad:
        raise SystemExit(f"same: {bad} differ from {rels[0]}")
    listed = SEP.join(f"`{n}`" for n in names)
    return t(f"{len(names)}回の{what}が一致: {listed}", f"{len(names)} runs {what}: {listed}")


def eq(arg):
    a, b = arg.split("|")
    if a.endswith(".json"):
        va, vb = norm_two(a, True)[1], norm_two(b, True)[1]  # steps only: round 1 logs have no status field
    else:
        va, vb = norm_single(a, True), norm_single(b, True)
    if va != vb:
        raise SystemExit(f"eq: {a} and {b} differ")
    return t("LOCATION 行を除いて一致（機械で照合）", "The same apart from LOCATION lines (checked by script)")


def eqj(arg):
    """As eq, also dropping the JDK version lines that the round 1 Java runner printed in the body."""
    a, b = arg.split("|")
    jdk = re.compile(r"^(openjdk version |OpenJDK )")
    va = [l for l in norm_single(a, True) if not jdk.match(l)]
    vb = [l for l in norm_single(b, True) if not jdk.match(l)]
    if va != vb:
        raise SystemExit(f"eqj: {a} and {b} differ")
    return t("LOCATION 行と、JDK のバージョン表示（第1ラウンドの実行器は本文に出していた）を除いて一致（機械で照合）",
             "The same apart from LOCATION lines and the JDK version, which the round 1 runner printed in the body "
             "(checked by script)")


def par(arg):
    rows = [t("| 対象 | ログ | 結果の種類と回数 | 検算 |", "| Target | Log | Outcomes and counts | Check |"), "|---|---|---|---|"]
    for rel in arg.split(","):
        rel = rel.strip()
        target = rel.split("/")[1]
        lines = strip_header(read(rel))
        counts = [l.strip() for l in lines if re.match(r"^  \S.*: \d+$", l)]
        check = [l.strip() for l in lines if l.strip().startswith("check:")]
        text = "\n".join(lines)
        m = re.search(r"sum\(n\) (\d+) \(expected sum (\d+)\)", text)
        if not check and m:  # upsert: the log prints the sum and the expected sum
            check = [f"check: sum(n) = expected sum ? {'true' if m.group(1) == m.group(2) else 'false'}"]
        mc, mf, ml = (re.search(p, text) for p in (r"committed: (\d+)", r"final n (\d+)", r"lost updates: (\d+)"))
        if not check and mc and mf and ml:  # lost-update: the log counts the lost updates
            ok = int(mf.group(1)) == int(mc.group(1)) - int(ml.group(1))
            check = [f"check: final n = committed - lost updates ? {'true' if ok else 'false'}"]
        if len(check) != 1 or "false" in check[0] or "true" not in check[0]:
            raise SystemExit(f"par: {rel} check line is {check}")
        final = [l.strip() for l in lines if l.strip().startswith("final ")]
        name = os.path.basename(rel)
        rows.append(f"| {target} | [{name}]({rel}) | {SEP.join(counts)}{t('。', '; ')}{SEP.join(final)} | "
                    f"{check[0][len('check: '):]} |")
    return "\n".join(rows)


def spring_norm(rel):
    """Spring logs: drop the header, log-line timestamps, startup timings, stack frames and blank lines;
    write the server version and container name in a target-neutral form."""
    out = []
    for l in read(rel).splitlines():
        if l.startswith("# ") or not l.strip() or re.match(r"^\s+at ", l) or re.match(r"^\s+\.\.\. \d+ (common frames omitted|more)", l):
            continue
        l = re.sub(r"^\d{4}-\d\d-\d\dT[\d:.]+Z\s+", "", l)
        l = re.sub(r"\(execution time [\d:.]+s\)", "(execution time X)", l)
        l = re.sub(r"Started App in [\d.]+ seconds \(process running for [\d.]+\)", "Started App", l)
        l = re.sub(r"PostgreSQL \d+\.\d+", "PostgreSQL N", l)
        l = re.sub(r"pgcompat-pg1[78]", "pgcompat-pgNN", l)
        out.append(l)
    return out


def sbody(rel):
    return "\n".join(spring_norm(rel)) + "\n"


def ssame(arg):
    pattern, n = logcheck.split_count(arg, "ssame")
    files = sorted(glob.glob(os.path.join(root, pattern)))
    logcheck.check_count(files, n, pattern, "ssame")
    if n < 2:
        raise SystemExit(f"ssame: {pattern}: comparing needs at least 2 runs")
    rels = [os.path.relpath(f, root).replace(os.sep, "/") for f in files]
    vals = [spring_norm(r) for r in rels]
    bad = [r for r, v in zip(rels[1:], vals[1:]) if v != vals[0]]
    if bad:
        raise SystemExit(f"ssame: {bad} differ from {rels[0]}")
    return t(f"{len(rels)}回の出力（時刻、起動時間、スタックトレースの行を除く）が一致: ",
             f"{len(rels)} runs give the same output (apart from timestamps, startup times and stack-trace lines): "
             ) + SEP.join(f"`{r}`" for r in rels)


def seq(arg):
    a, b = arg.split("|")
    if spring_norm(a) != spring_norm(b):
        raise SystemExit(f"seq: {a} and {b} differ")
    return t("時刻、起動時間、スタックトレースの行、サーバーのバージョン番号を除いて一致（機械で照合）",
             "The same apart from timestamps, startup times, stack-trace lines and the server version number "
             "(checked by script)")


def _match(line, text):
    """'=TEXT' matches a line that is TEXT apart from surrounding spaces; 'TEXT' matches a line containing it."""
    return line.strip() == text[1:] if text.startswith("=") else text in line


def _want(lines, want):
    """want is 'TEXT' (some line matches), '!TEXT' (no line does) or '#N TEXT' (exactly N lines do).
    Use '=TEXT' for table rows and single values, so that '0' does not match '-540'."""
    if want.startswith("!"):
        return not any(_match(l, want[1:]) for l in lines)
    m = re.match(r"#(\d+) (.+)$", want)
    if m:
        return sum(_match(l, m.group(2)) for l in lines) == int(m.group(1))
    return any(_match(l, want) for l in lines)


def _want_text(want):
    if EN:
        def lines(x, many=False):
            s = "lines" if many else "line"
            return f"{s} `{x[1:]}`" if x.startswith("=") else f"{s} containing `{x}`"
        if want.startswith("!"):
            return f"no {lines(want[1:])}"
        m = re.match(r"#(\d+) (.+)$", want)
        if m:
            return f"exactly {m.group(1)} {lines(m.group(2), m.group(1) != '1')}"
        return f"a {lines(want)}"

    def code(x):
        return f"`{x[1:]}` という行" if x.startswith("=") else f"`{x}` を含む行"
    if want.startswith("!"):
        return f"{code(want[1:])}が無い"
    m = re.match(r"#(\d+) (.+)$", want)
    if m:
        return f"{code(m.group(2))}がちょうど{m.group(1)}行"
    return f"{code(want)}がある"


def _wants_text(wants, rels):
    """The WANTs of expect, expectl and expectb, as a list, with the number of logs checked."""
    if EN:
        logs = "1 log" if len(rels) == 1 else f"{len(rels)} logs"
        return "has " + ", ".join(_want_text(w) for w in wants) + f" (checked in {logs})"
    return "、".join(_want_text(w) for w in wants) + f"（ログ{len(rels)}本で確認）"


def _files(pattern, what):
    files = sorted(glob.glob(os.path.join(root, pattern)))
    if not files:
        raise SystemExit(f"{what}: no files for {pattern}")
    return [os.path.relpath(f, root).replace(os.sep, "/") for f in files]


def expect(arg):
    """{{expect:GLOB :: N :: WANT [:: WANT ...]}}: in every two-session log (json) matching GLOB, the output of
    step N (the step itself, not an AWAIT line) satisfies every WANT (see _want). Stops with an error otherwise."""
    parts = [p.strip() for p in arg.split(" :: ")]
    rels, n, wants = _files(parts[0], "expect"), int(parts[1]), parts[2:]
    for rel in rels:
        d = json.loads(read(rel))
        recs = [s for s in d["steps"] if s["brief"] == n and s["sql"] != "@AWAIT"]
        if len(recs) != 1:
            raise SystemExit(f"expect: {rel} has {len(recs)} steps numbered {n}")
        for w in wants:
            if not _want(recs[0]["output"], w):
                raise SystemExit(f"expect: {rel} step {n}: not as expected: {w!r}")
    return t(f"手順{n}の出力に ", f"the output of step {n} ") + _wants_text(wants, rels)


def expectl(arg):
    """{{expectl:GLOB :: WANT [:: WANT ...]}}: every single-session log matching GLOB (header dropped) satisfies
    every WANT. Stops with an error otherwise."""
    parts = [p.strip() for p in arg.split(" :: ")]
    rels, wants = _files(parts[0], "expectl"), parts[1:]
    for rel in rels:
        lines = strip_header(read(rel))
        for w in wants:
            if not _want(lines, w):
                raise SystemExit(f"expectl: {rel}: not as expected: {w!r}")
    return t("", "the output ") + _wants_text(wants, rels)


def _block(lines, label, rel):
    """The lines of the block headed '== LABEL ...' (a JDBC log's connection mode), up to the next '== ' or '# ' line.
    Stops unless the log has exactly one such block."""
    starts = [i for i, l in enumerate(lines) if l.startswith(f"== {label} ")]
    if len(starts) != 1:
        raise SystemExit(f"expectb: {rel} has {len(starts)} blocks headed '== {label}'")
    i = starts[0]
    j = next((k for k in range(i + 1, len(lines)) if lines[k].startswith(("== ", "# "))), len(lines))
    return lines[i:j]


def expectb(arg):
    """{{expectb:GLOB :: BLOCK :: WANT [:: WANT ...]}}: as expectl, but only the lines of the block headed
    '== BLOCK' (for example '(ii)') count, so a value is checked against the connection mode it was measured in.
    Used for the JDBC logs of rounds 3 and 4. Stops when a log lacks the block or a WANT is not met."""
    parts = [p.strip() for p in arg.split(" :: ")]
    rels, label, wants = _files(parts[0], "expectb"), parts[1], parts[2:]
    for rel in rels:
        block = _block(strip_header(read(rel)), label, rel)
        for w in wants:
            if not _want(block, w):
                raise SystemExit(f"expectb: {rel} block {label}: not as expected: {w!r}")
    return t(f"{label} のブロックに、", f"block {label} ") + _wants_text(wants, rels)


def _build(pattern):
    rels = _files(pattern, "build")
    builds = set()
    for rel in rels:
        if rel.endswith(".json"):
            continue
        m = re.search(r"^# server: .*TiDB Cloud Starter with PostgreSQL compatibility\. (\S+)\)", read(rel), re.M)
        if not m:
            raise SystemExit(f"build: {rel} has no TiDB build in its header")
        builds.add(m.group(1))
    if len(builds) != 1:
        raise SystemExit(f"build: {pattern} names builds {sorted(builds)}")
    return builds.pop(), sum(not r.endswith(".json") for r in rels)


def build(pattern):
    """{{build:GLOB}}: the TiDB build named in the '# server:' header line of every log matching GLOB.
    Stops when a log has no build or the logs name different builds."""
    b, n = _build(pattern)
    return t(f"`{b}`（{n}本のログのヘッダーで機械確認）",
             f"`{b}` (checked by script in the header of 1 log)" if n == 1 else
             f"`{b}` (checked by script in the headers of {n} logs)")


def server(pattern):
    """{{server:GLOB}}: the '# server:' header value shared by every text log matching GLOB."""
    rels = _files(pattern, "server")
    vals = set()
    for rel in rels:
        if not rel.endswith(".txt"):
            raise SystemExit(f"server: {rel} is not a text log")
        m = re.search(r"^# server: (.+)$", read(rel), re.M)
        if not m or m.group(1).startswith("<failed"):
            raise SystemExit(f"server: {rel} has no server line")
        vals.add(m.group(1).strip())
    if len(vals) != 1:
        raise SystemExit(f"server: {pattern}: the logs name different servers: {sorted(vals)}")
    v, n = vals.pop(), len(rels)
    return t(f"`{v}`（{n}本のログのヘッダーで機械確認）",
             f"`{v}` (checked by script in the header of 1 log)" if n == 1 else
             f"`{v}` (checked by script in the headers of {n} logs)")


def waited(arg):
    """{{waited:GLOB :: N :: yes|no}}: in every two-session log matching GLOB, step N (not an AWAIT line) waited, or
    did not. Stops with an error otherwise."""
    parts = [p.strip() for p in arg.split(" :: ")]
    if len(parts) != 3 or parts[2] not in ("yes", "no"):
        raise SystemExit(f"waited: write GLOB :: N :: yes|no: {arg!r}")
    rels, n, want = _files(parts[0], "waited"), int(parts[1]), parts[2] == "yes"
    for rel in rels:
        d = json.loads(read(rel))
        recs = [s for s in d["steps"] if s["brief"] == n and s["sql"] != "@AWAIT"]
        if len(recs) != 1:
            raise SystemExit(f"waited: {rel} has {len(recs)} steps numbered {n}")
        if bool(recs[0].get("waited")) != want:
            raise SystemExit(f"waited: {rel} step {n}: waited is {recs[0].get('waited')!r}, expected {want}")
    if EN:
        logs = "1 log" if len(rels) == 1 else f"{len(rels)} logs"
        return f"step {n} {'waited' if want else 'did not wait'} (checked in {logs})"
    return f"手順{n}は{'待った' if want else '待たなかった'}（ログ{len(rels)}本で確認）"


def buildid(pattern):
    """{{buildid:GLOB}}: as build, but only the build name (for pages in other languages)."""
    return _build(pattern)[0]


def part(arg):
    """{{part:REL :: START :: END}}: the lines of a log (header dropped) from the first line containing START up to,
    not including, the next line containing END ('$' for the end of the log). Lines starting with '-- ' (psql's
    echo of SQL comments) are dropped, so a part reads the same in any language. Stops when START or END is missing."""
    rel, start, end = [p.strip() for p in arg.split(" :: ")]
    lines = strip_header(read(rel))
    i = next((k for k, l in enumerate(lines) if start in l), None)
    if i is None:
        raise SystemExit(f"part: {rel}: no line has {start!r}")
    j = len(lines) if end == "$" else next((k for k in range(i + 1, len(lines)) if end in lines[k]), None)
    if j is None:
        raise SystemExit(f"part: {rel}: no line after {start!r} has {end!r}")
    return "\n".join(l for l in lines[i:j] if not l.startswith("-- ")).rstrip() + "\n"


ERRFIELD = re.compile(r"^(SCHEMA|TABLE|COLUMN|DATATYPE|CONSTRAINT) NAME:  ")  # psql's verbose error fields


def checkparteq(arg):
    """{{checkparteq:RELA|RELB :: START :: END}}: the same part of two logs is identical apart from LOCATION lines,
    "does not exist, skipping" notices and psql's SCHEMA/TABLE/COLUMN/DATATYPE/CONSTRAINT NAME lines (TiDB leaves
    those error fields empty, which a page about them shows on its own). Writes nothing; stops when they differ."""
    rels, start, end = [p.strip() for p in arg.split(" :: ")]
    a, b = rels.split("|")
    pa, pb = ([l for l in norm_lines(part(f"{r} :: {start} :: {end}").splitlines(), True) if not ERRFIELD.match(l)]
              for r in (a, b))
    if pa != pb:
        raise SystemExit(f"checkparteq: {a} and {b} differ between {start!r} and {end!r}")
    return ""


def nsame(arg):
    """{{nsame:GLOB :: N}}: as same, but gives only the number of runs (for pages in other languages)."""
    same(arg)
    return str(logcheck.split_count(arg, "nsame")[1])


def nssame(arg):
    """{{nssame:GLOB :: N}}: as ssame (Spring logs), but gives only the number of runs."""
    ssame(arg)
    return str(logcheck.split_count(arg, "nssame")[1])


def check(arg):
    """{{check:...}}: as expect, but writes nothing. Put it after the sentence whose claim it checks."""
    expect(arg)
    return ""


def checkl(arg):
    """{{checkl:...}}: as expectl, but writes nothing."""
    expectl(arg)
    return ""


def checkb(arg):
    """{{checkb:GLOB :: BLOCK :: WANT ...}}: as expectb, but writes nothing."""
    expectb(arg)
    return ""


def checkeq(arg):
    """{{checkeq:RELA|RELB}}: as eq, but writes nothing."""
    eq(arg)
    return ""


FUNCS = {"runat": runat, "sql": read, "body": body, "steps": steps, "prep": prep, "same": same, "eq": eq, "par": par,
         "sbody": sbody, "ssame": ssame, "seq": seq, "eqj": eqj, "expect": expect, "expectl": expectl,
         "expectb": expectb, "build": build, "server": server, "waited": waited,
         "buildid": buildid, "part": part, "nsame": nsame, "nssame": nssame, "check": check, "checkl": checkl,
         "checkb": checkb, "checkeq": checkeq, "checkparteq": checkparteq}

with open(template, encoding="utf-8") as f:
    tpl = f.read()
result = re.sub(r"\{\{(\w+):([^}]+)\}\}", lambda m: FUNCS[m.group(1)](m.group(2)).rstrip("\n"), tpl)
left = re.findall(r"\{\{.*?\}\}", result)
if left:
    raise SystemExit(f"unfilled placeholders: {left}")
with open(output, "w", encoding="utf-8", newline="\n") as f:
    f.write(result)
print(f"wrote {output}: {len(result.splitlines())} lines")
