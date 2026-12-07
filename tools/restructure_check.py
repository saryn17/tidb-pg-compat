"""Check that splitting FINDINGS into FINDINGS + AUDIT-LOG (round 6) kept the content.

For each language, it compares FINDINGS(.ja).md at the commit OLD (before round 6) with the current FINDINGS(.ja).md
and AUDIT-LOG(.ja).md taken together, on five sets:

  code      the text of each inline code span (`\\|` read as `|`)
  number    each run of digits, with dots inside (17.12), in the text outside link targets and anchor tags
  link      each link target
  sqlstate  each 5-character token that starts with a SQLSTATE class (40001, 22P02, 428C9), outside link targets
  no        each "No. n" outside the "### No. n" headings

It also checks that the finding numbers are the same: the rows "| n |" of the table in OLD, and in the current file the
rows "| n |" of the summary and the "### No. n" headings.

Changes made in chapter 1 of round 6 (the official-docs links, the links to unpublished files) are left out: a value
that differs between OLD and CH1 is not compared, in any set. Their number is printed. The links "#no-1" to "#no-46"
to the new sections are counted as one group, and must be exactly those 46. Every other difference is printed. Each
must be listed in EXPECTED with the reason; the check fails (exit 1) on a difference that is not listed, or on a
listed one that does not occur.

Usage: python tools/restructure_check.py [OLD [CH1]]   (defaults: 0d2be65 4a8ac9e)
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINK = re.compile(r"(?<!!)\[((?:[^\[\]]|\[[^\]]*\])*)\]\(([^()\s]+)\)")
ANCHOR = re.compile(r'<a id="[^"]+"></a>')
CLASSES = {"00", "01", "02", "03", "08", "09", "0A", "0B", "0F", "0L", "0P", "0Z", "20", "21", "22", "23", "24", "25",
           "26", "27", "28", "2B", "2D", "2F", "34", "38", "39", "3B", "3D", "3F", "40", "42", "44", "53", "54", "55",
           "57", "58", "72", "F0", "HV", "P0", "XX"}
SETS = ["code", "number", "link", "sqlstate", "no"]

TOP3 = "the ranking \"Top 3 for the article\" was deleted"
MOVE = "the audit responses moved to AUDIT-LOG, which links to FINDINGS and to its other language"
CONF = "round 6 added the configurations measured to No. 2, 6, 7, 45 and 46"
ROUND6 = "the round 6 section of AUDIT-LOG records what round 6 did"
SRC7 = "after round 6, No. 7 got an explanation of connection (ii), read from the pgJDBC and PostgreSQL source"
# (language, set, "+" added or "-" removed, value): reason
EXPECTED = {}
for _lang, _sfx in (("ja", ".ja"), ("en", "")):
    EXPECTED.update({
        (_lang, "code", "-", "CREATE TYPE ... AS ENUM ('low', 'medium', 'high')"): TOP3,
        (_lang, "code", "-", "WHERE p >= 'medium'"): TOP3,
        (_lang, "link", "+", "AUDIT-LOG.md"): MOVE,
        (_lang, "link", "+", "AUDIT-LOG.ja.md"): MOVE,
        (_lang, "link", "+", f"ROUND6-RESULTS{_sfx}.md"): "FINDINGS links to the round 6 page",
        (_lang, "code", "+", "SET TIME ZONE 'UTC'"): CONF,
        (_lang, "code", "+", "2026-12-03 12:00:00+00"): CONF,
        (_lang, "code", "+", "P1Jdbc"): CONF,
        (_lang, "code", "+", "-Duser.timezone=UTC"): ROUND6,
        (_lang, "code", "+", "FACTCHECK.md"): ROUND6,
        (_lang, "code", "+", "PLAN.md"): ROUND6,
        (_lang, "code", "+", "no-1"): ROUND6,
        (_lang, "code", "+", "no-46"): ROUND6,
        (_lang, "number", "+", "4.0"): ROUND6,
        (_lang, "link", "+", "LICENSE"): ROUND6,
        (_lang, "link", "+", "LICENSE-docs"): ROUND6,
        (_lang, "link", "+", "tools/linkcheck.py"): ROUND6,
        (_lang, "link", "+", "tools/restructure_check.py"): ROUND6,
        (_lang, "link", "+", "tools/selftest_gen.py"): ROUND6,
        (_lang, "code", "+", "-c"): SRC7,
        (_lang, "code", "+", "ConnectionFactoryImpl.getParametersForStartup"): SRC7,
        (_lang, "code", "+", "PGC_S_CLIENT"): SRC7,
        (_lang, "code", "+", "ProcessStartupPacket"): SRC7,
        (_lang, "code", "+", "TimeZone"): SRC7,
        (_lang, "code", "+", "process_startup_options"): SRC7,
        (_lang, "number", "+", "42.7.15"): SRC7,
        (_lang, "link", "+", "https://github.com/pgjdbc/pgjdbc/blob/REL42.7.15/pgjdbc/src/main/java/org/postgresql/core/v3/"
                             "ConnectionFactoryImpl.java#L465-L502"): SRC7,
        (_lang, "link", "+", "https://github.com/postgres/postgres/blob/REL_17_12/src/backend/tcop/backend_startup.c"
                             "#L742-L786"): SRC7,
        (_lang, "link", "+", "https://github.com/postgres/postgres/blob/REL_17_12/src/backend/utils/init/postinit.c"
                             "#L1262-L1318"): SRC7,
    })
EXPECTED[("ja", "link", "+", "FINDINGS.ja.md")] = MOVE
EXPECTED[("en", "link", "+", "FINDINGS.md")] = MOVE


def git_show(ref, path):
    out = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, check=True)
    return out.stdout.decode("utf-8")


def extract(text):
    text = text.replace("\\|", "|")
    sets = {name: set() for name in SETS}
    sets["link"] = {m.group(2) for m in LINK.finditer(text)}
    plain = ANCHOR.sub("", LINK.sub(lambda m: m.group(1), text))
    sets["code"] = set(re.findall(r"`([^`\n]+)`", plain))
    sets["number"] = set(re.findall(r"\d+(?:\.\d+)*", plain))
    for tok in re.findall(r"(?<![0-9A-Za-z_.\-])([0-9A-Z]{5})(?![0-9A-Za-z_.\-])", plain):
        if tok[:2] in CLASSES and any(c.isdigit() for c in tok):
            sets["sqlstate"].add(tok)
    body = "\n".join(l for l in plain.split("\n") if not l.startswith("### No. "))
    sets["no"] = set(re.findall(r"No\. (\d+)", body))
    return sets


def defined(text, headings):
    rows = set(re.findall(r"^\| (\d+) \|", text, re.M))
    if not headings:
        return rows, None
    return rows, set(re.findall(r"^### No\. (\d+) ", text, re.M))


def main():
    old_ref = sys.argv[1] if len(sys.argv) > 1 else "0d2be65"
    ch1_ref = sys.argv[2] if len(sys.argv) > 2 else "4a8ac9e"
    failed = 0
    seen = set()
    for lang, sfx in (("ja", ".ja"), ("en", "")):
        old = git_show(old_ref, f"FINDINGS{sfx}.md")
        ch1 = git_show(ch1_ref, f"FINDINGS{sfx}.md")
        cur = open(os.path.join(ROOT, f"FINDINGS{sfx}.md"), encoding="utf-8").read()
        log = open(os.path.join(ROOT, f"AUDIT-LOG{sfx}.md"), encoding="utf-8").read()
        a, c, n = extract(old), extract(ch1), extract(cur + "\n" + log)
        skipped = {name: a[name] ^ c[name] for name in SETS}
        print(f"[{lang}] chapter 1 changes left out: "
              + ", ".join(f"{name} {len(skipped[name])}" for name in SETS))
        rows_old, _ = defined(old, False)
        rows_new, heads_new = defined(cur, True)
        want = {str(i) for i in range(1, 47)}
        for label, got in (("table rows in OLD", rows_old), ("summary rows", rows_new), ("### No. headings", heads_new)):
            if got != want:
                print(f"[{lang}] FAIL {label}: missing {sorted(want - got, key=int)}, extra {sorted(got - want, key=int)}")
                failed += 1
        for name in SETS:
            removed = a[name] - n[name] - skipped[name]
            added = n[name] - a[name] - skipped[name]
            if name == "link":
                anchors = {v for v in added if re.fullmatch(r"#no-\d+", v)}
                added -= anchors
                if anchors == {f"#no-{i}" for i in range(1, 47)}:
                    print(f"[{lang}] link + '#no-1' to '#no-46' (46): links to the new per-No sections")
                else:
                    print(f"[{lang}] FAIL anchor links: {sorted(anchors)}")
                    failed += 1
            for sign, values in (("-", removed), ("+", added)):
                for v in sorted(values):
                    key = (lang, name, sign, v)
                    seen.add(key)
                    reason = EXPECTED.get(key)
                    if reason is None:
                        print(f"[{lang}] UNEXPECTED {name} {sign} {v!r}")
                        failed += 1
                    else:
                        print(f"[{lang}] {name} {sign} {v!r}: {reason}")
    for key in sorted(set(EXPECTED) - seen):
        print(f"[{key[0]}] NOT SEEN {key[1]} {key[2]} {key[3]!r}: {EXPECTED[key]}")
        failed += 1
    print(f"restructure_check: {failed} problem(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
