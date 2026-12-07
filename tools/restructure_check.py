"""Check that a rewrite of the documents kept what was measured.

  python -I -X utf8 tools/restructure_check.py [OLD]      (default OLD: 657655c)

It compares the documents at the commit OLD with the current ones, one family at a time and for each language:
README, FINDINGS, PRACTICAL-SCENARIOS, RESULTS, ROUND2 (ROUND2-RESULTS and, when they exist, ROUND2-RESULTS-1 to
ROUND2-RESULTS-7 taken together), ROUND3, ROUND4, ROUND5 and ROUND6. A document of OLD that no longer exists is
compared with all current documents of its language taken together. Each family is compared on five sets:

  code      the text of each inline code span (`\\|` read as `|`)
  number    each run of digits, with dots inside (17.12), in the text outside link targets and anchor tags
  link      each link target
  sqlstate  each 5-character token that starts with a SQLSTATE class (40001, 22P02, 428C9), outside link targets
  no        each "No. n" outside the "### No. n" headings

It also checks that FINDINGS has the rows "| n |" and the headings "### No. n" for n = 1 to 46.

A value of OLD that is missing now is printed as removed, and a new value as added. Each must be listed in EXPECTED
with the reason; the check fails (exit 1) on a difference that is not listed, or on a listed one that does not occur.
Three kinds are accepted by rule instead, and printed with their rule: a removed link to a document that existed at
OLD and does not exist now; an added link to a document that did not exist at OLD; and a value added to FINDINGS that
occurs in its section "Time zone summary" ("タイムゾーンのまとめ"), which did not exist at OLD.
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
FAMILIES = ["README", "FINDINGS", "PRACTICAL-SCENARIOS", "RESULTS", "ROUND2-RESULTS", "ROUND3-RESULTS",
            "ROUND4-RESULTS", "ROUND5-RESULTS", "ROUND6-RESULTS"]

TZ_HEADINGS = {"ja": "## タイムゾーンのまとめ\n", "en": "## Time zone summary\n"}

# (language, family, set, "+" added or "-" removed, value): reason. "(deleted)" is the family of a document of OLD
# that no longer exists.
WORKLOG = ("only in the deleted record of how the work went (corrections, changes to the tools, how the repository "
           "was published); its notes on the method are in README (Method) and FINDINGS (How to read)")
DELETED_ONLY = {
    "code": ["(1 row)", "*.env", "+", "--all", "--mirror", ".gitignore", ".md", ".vscode/", ".work/", "FACTCHECK.md",
             "GLOB :: 3", "Java", "PGCOMPAT_CA_BUNDLE", "PLAN.md", "Temurin-", "TzJdbc.java", "build",
             "c_local DEFAULT LOCALTIMESTAMP", "checkb", "docs/", "expectb", "gen_r2.py", "git push origin main",
             "harness/run_single.py", "harness/run_two.py", "harness/selftest.py", "inputs/", "java/R3TzJdbc.java",
             "java/R4TzDefaults.java", "ldt", "llms.txt", "no-1", "no-46", "nsame", "nssame", "private/",
             "r2_par_stock", "r4_tz_jdbc", "ready", "refs/heads/main", "refs/original/", "reports/", "roundedMinute",
             "same", "spring_all_2*", "ssame", "status", "tools/gen_r2.py", "tools/logcheck.py",
             "tools/mutate_harness.py", "tools/reports/", "tools/run_reports.sh", "tools/selftest_gen.py", 'version "'],
    "link": ["tools/", "tools/linkcheck.py", "tools/restructure_check.py", "tools/selftest_gen.py"],
    "no": ["22", "29", "37", "41", "42"],
    "number": ["1215", "1343", "160", "415", "62", "655", "658", "7141"],
}
METHOD = "README gained the section on the method (runs, checks at generation, expected exit codes)"
FIX_RECORD = "the record of corrections at the end of the page was removed"
INTRO = "the sentences on how the round came about were removed from the introduction (dates and item numbers)"
AREA = ("the area labels of the plan (P0-1, 3.2, ②, P1 and others) were removed from the headings, the text and the "
        "contents table")
TZ_FIX = ("the workaround of extra 3 now uses the round 6 results: it sends SET TIME ZONE after connecting and no "
          "longer gives the URL options; it cites No. 7, the round 6 page and its logs")
EXPECTED = {}
for _lang, _sfx in (("ja", ".ja"), ("en", "")):
    for _set, _values in DELETED_ONLY.items():
        EXPECTED.update({(_lang, "(deleted)", _set, "-", v): WORKLOG for v in _values})
    EXPECTED.update({
        (_lang, "README", "code", "+", "ok"): METHOD,
        (_lang, "README", "code", "+", "r2_p1_session"): METHOD,
        (_lang, "README", "code", "+", "spring_all"): METHOD,
        (_lang, "README", "code", "-", "reports/"): "the note on files kept outside the repository was removed",
        (_lang, "FINDINGS", "link", "+", "README.ja.md#検証の方法" if _lang == "ja" else "README.md#method"):
            "FINDINGS points to the method section of README",
        (_lang, "FINDINGS", "no", "-", "8"): "the remark on how the ranking of the five findings changed was removed",
        (_lang, "FINDINGS", "no", "-", "10"): "the remark on findings whose severity changed was removed",
        (_lang, "FINDINGS", "no", "-", "41"): "the remark on findings whose severity changed was removed",
        (_lang, "FINDINGS", "no", "-", "22"): ("the section that grouped findings by priority was removed; that the "
                                               "docs say GiST is not supported is in No. 22"),
        (_lang, "FINDINGS", "no", "-", "29"): ("the section that grouped findings by priority was removed; the Limits "
                                               "and Constraints page is cited in No. 29"),
        (_lang, "FINDINGS", "no", "-", "30"): ("the section that grouped findings by priority was removed; the "
                                               "documented defaults and the per-instance setting are in No. 30"),
        (_lang, "FINDINGS", "number", "-", "5.9"): "the items not done no longer cite the item numbers of the plan",
        (_lang, "FINDINGS", "number", "-", "5.10"): "the items not done no longer cite the item numbers of the plan",
        (_lang, "FINDINGS", "number", "+", "04"): "How to read gives 2026-12-04, the day the docs pages were fetched",
        (_lang, "PRACTICAL-SCENARIOS", "code", "-", "options=-c%20TimeZone=Asia/Tokyo"): TZ_FIX,
        (_lang, "PRACTICAL-SCENARIOS", "number", "-", "20"): TZ_FIX + " (the 20 of %20)",
        (_lang, "PRACTICAL-SCENARIOS", "no", "+", "7"): TZ_FIX,
        (_lang, "PRACTICAL-SCENARIOS", "link", "+", f"ROUND6-RESULTS{_sfx}.md"): TZ_FIX,
        (_lang, "PRACTICAL-SCENARIOS", "link", "+", "results/pg17/r6_r4_tz_jdbc_utc_20261207-125432.txt"): TZ_FIX,
        (_lang, "PRACTICAL-SCENARIOS", "link", "+", "results/tidb/r6_r4_tz_jdbc_utc_20261207-125753.txt"): TZ_FIX,
        (_lang, "PRACTICAL-SCENARIOS", "number", "-", "04"): INTRO,
        (_lang, "RESULTS", "code", "-", "<psql exited>"): FIX_RECORD,
        (_lang, "RESULTS", "code", "-", "FACTCHECK.md"): FIX_RECORD + ", with the name of an unpublished note",
        (_lang, "RESULTS", "code", "-", "case6_detail"): FIX_RECORD,
        (_lang, "RESULTS", "number", "-", "62"): FIX_RECORD,
        (_lang, "ROUND2-RESULTS", "code", "-", "r2_p1_session"): FIX_RECORD,
        (_lang, "ROUND2-RESULTS", "code", "-", "r2_tz_jdbc"): FIX_RECORD,
        (_lang, "ROUND2-RESULTS", "number", "-", "4.2"): "the item numbers of the plan were removed",
        (_lang, "ROUND2-RESULTS", "number", "-", "4.3"): "the item numbers of the plan were removed",
        (_lang, "ROUND2-RESULTS", "number", "-", "3.2"): AREA,
        (_lang, "ROUND2-RESULTS", "number", "-", "5.1"): AREA,
        (_lang, "ROUND2-RESULTS", "number", "-", "5.2"): AREA,
        (_lang, "ROUND2-RESULTS", "link", "+", f"ROUND2-RESULTS{_sfx}.md"): "the split pages link to the contents page",
        **{(_lang, "ROUND2-RESULTS", "link", "+", f"PRACTICAL-SCENARIOS{_sfx}.md#scenario-{_n}"): (
            "page 4 links scenarios 2, 5, 6 and 8 to their sections and rows in PRACTICAL-SCENARIOS")
           for _n in (2, 5, 6, 8)},
        (_lang, "ROUND3-RESULTS", "code", "-", "M-07"): ("an expected-value check names the output line by its text "
                                                        "instead of its label; both match the same lines of the logs"),
        (_lang, "ROUND3-RESULTS", "code", "+", "timestamp (without time zone) column"): (
            "an expected-value check names the output line by its text instead of its label; both match the same "
            "lines of the logs"),
        (_lang, "ROUND3-RESULTS", "number", "-", "04"): INTRO,
        (_lang, "ROUND3-RESULTS", "number", "-", "30"): INTRO,
    })
    for _n in ("01", "02", "04", "06", "07"):
        EXPECTED[(_lang, "ROUND4-RESULTS", "number", "-", _n)] = INTRO
EXPECTED[("en", "FINDINGS", "no", "+", "44")] = "How to read writes \"No. 1 to No. 44\""


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")


def docs_at(ref):
    """{path: text} of the Markdown documents at the repository root, at ref (None: the working tree)."""
    if ref is None:
        names = [n for n in git("ls-files", "*.md").split("\n") if n and "/" not in n]
        return {n: open(os.path.join(ROOT, n), encoding="utf-8").read() for n in names if os.path.exists(os.path.join(ROOT, n))}
    names = [n for n in git("ls-tree", "--name-only", ref).split("\n") if n.endswith(".md")]
    return {n: git("show", f"{ref}:{n}") for n in names}


def lang_of(name):
    return "ja" if name.endswith(".ja.md") else "en"


def family_of(name):
    base = name[:-6] if name.endswith(".ja.md") else name[:-3]
    if re.fullmatch(r"ROUND2-RESULTS(-[1-7])?", base):
        return "ROUND2-RESULTS"
    return base if base in FAMILIES else None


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


def union(texts):
    out = {name: set() for name in SETS}
    for t in texts:
        for name, values in extract(t).items():
            out[name] |= values
    return out


def findings_numbers(text):
    want = {str(i) for i in range(1, 47)}
    rows = set(re.findall(r"^\| (\d+) \|", text, re.M))
    heads = set(re.findall(r"^### No\. (\d+) ", text, re.M))
    return [(label, got, want) for label, got in (("summary rows", rows), ("### No. headings", heads)) if got != want]


def section(text, heading):
    """The text of the section that starts with heading, up to the next "## " heading; empty when there is none."""
    if heading not in text:
        return ""
    rest = text.split(heading, 1)[1]
    return rest.split("\n## ", 1)[0]


def by_rule(key, old, cur, tz):
    lang, fam, name, sign, v = key
    target = v.split("#", 1)[0]
    if name == "link" and sign == "-" and target in old and target not in cur:
        return "rule: a link to a document that no longer exists"
    if name == "link" and sign == "+" and target in cur and target not in old:
        return "rule: a link to a document that did not exist at OLD"
    if fam == "FINDINGS" and sign == "+" and v in tz[lang][name]:
        return "rule: a value of the new section \"Time zone summary\""
    return None


def main():
    old_ref = sys.argv[1] if len(sys.argv) > 1 else "657655c"
    old, cur = docs_at(old_ref), docs_at(None)
    failed = 0
    seen = set()
    diffs = []
    tz = {}
    for lang in ("ja", "en"):
        findings = cur[f"FINDINGS{'.ja' if lang == 'ja' else ''}.md"]
        tz[lang] = extract(section(findings, TZ_HEADINGS[lang]))
        cur_all = union(t for n, t in cur.items() if lang_of(n) == lang)
        for fam in FAMILIES:
            a = union(t for n, t in old.items() if lang_of(n) == lang and family_of(n) == fam)
            b = union(t for n, t in cur.items() if lang_of(n) == lang and family_of(n) == fam)
            for name in SETS:
                diffs += [(lang, fam, name, "-", v) for v in a[name] - b[name]]
                diffs += [(lang, fam, name, "+", v) for v in b[name] - a[name]]
        for n in sorted(n for n in old if lang_of(n) == lang and n not in cur):
            a = extract(old[n])
            for name in SETS:
                diffs += [(lang, "(deleted)", name, "-", v) for v in a[name] - cur_all[name]]
            print(f"[{lang}] {n} is not in the working tree; its values are compared with all {lang} documents "
                  f"and listed under (deleted)")
        for label, got, want in findings_numbers(findings):
            print(f"[{lang}] FAIL FINDINGS {label}: missing {sorted(want - got, key=int)}, "
                  f"extra {sorted(got - want, key=int)}")
            failed += 1
    diffs = sorted(set(diffs))
    for key in diffs:
        lang, fam, name, sign, v = key
        reason = EXPECTED.get(key)
        if reason is not None:
            seen.add(key)
        else:
            reason = by_rule(key, old, cur, tz)
        if reason is None:
            print(f"[{lang}] UNEXPECTED {fam} {name} {sign} {v!r}")
            failed += 1
        else:
            print(f"[{lang}] {fam} {name} {sign} {v!r}: {reason}")
    for key in sorted(set(EXPECTED) - seen):
        print(f"[{key[0]}] NOT SEEN {key[1]} {key[2]} {key[3]} {key[4]!r}: {EXPECTED[key]}")
        failed += 1
    print(f"restructure_check: {len(diffs)} difference(s), {failed} problem(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
