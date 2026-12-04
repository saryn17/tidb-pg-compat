"""Compare every log label that exists for both pg17 and pg18 (first run of each), and list the ones that differ.
  python -I sweep1718.py <repo root> [--show]
Normalisation as gen_r2.py with LOCATION lines dropped. Two-session logs are compared by their json steps.
Java and Spring logs also drop timestamps, PIDs and timings; parallel-run logs are listed as 'counts' and compared
only on their check lines."""
import difflib, glob, json, os, re, sys

root = sys.argv[1]
show = "--show" in sys.argv
SKIP = re.compile(r'^NOTICE:  00000: .* does not exist, skipping$')
PID = re.compile(r"(server process with PID|[Pp]rocess|PID) \d+")
RESTRICT = re.compile(r"^\\(un)?restrict \S+$")
STAMP = re.compile(r"^\d{4}-\d\d-\d\dT[\d:.]+Z\s+")
TIMING = re.compile(r"(\d+(\.\d+)?) ?(ms|s|seconds)\b")


def strip_header(lines):
    i = 0
    while i < len(lines) and (lines[i].startswith("# ") or not lines[i].strip()):
        i += 1
    return lines[i:]


def norm(lines):
    out = []
    for l in lines:
        if SKIP.match(l) or l.startswith("LOCATION:"):
            continue
        l = RESTRICT.sub(lambda m: "\\" + (m.group(1) or "") + "restrict KEY", l)
        l = STAMP.sub("", l)
        l = PID.sub(r"\1 N", l)
        out.append(l)
    return out


def label_of(name):
    return re.sub(r"(_run\d+)?_\d{8}-\d{6}\.(txt|json)$", "", name)


def first(t, label, ext):
    fs = sorted(f for f in glob.glob(os.path.join(root, "results", t, label + "_*." + ext))
                if label_of(os.path.basename(f)) == label)
    return fs[0] if fs else None


labels = sorted({label_of(n) for n in os.listdir(os.path.join(root, "results", "pg17"))}
                & {label_of(n) for n in os.listdir(os.path.join(root, "results", "pg18"))})
same, differ = [], []
for lab in labels:
    j17, j18 = first("pg17", lab, "json"), first("pg18", lab, "json")
    if j17 and j18:
        def steps(p):
            d = json.load(open(p, encoding="utf-8"))
            return [f"[{s['session']}] {s['sql']}" for s in d["steps"]] and \
                   [x for s in d["steps"] for x in [f"--- [{s['session']}] {s['sql']} waited={s.get('waited')}"] + norm(s["output"])]
        a, b = steps(j17), steps(j18)
        kind = "two"
    else:
        t17, t18 = first("pg17", lab, "txt"), first("pg18", lab, "txt")
        a = norm(strip_header(open(t17, encoding="utf-8").read().splitlines()))
        b = norm(strip_header(open(t18, encoding="utf-8").read().splitlines()))
        kind = "single"
        if lab.startswith("r2_par_"):
            a = [l for l in a if "check" in l.lower()]
            b = [l for l in b if "check" in l.lower()]
            kind = "par(check lines only)"
        if lab.startswith("spring_"):
            a = [TIMING.sub("T", l) for l in a if not re.match(r"^\s+at |^\s+\.\.\. \d+", l)]
            b = [TIMING.sub("T", l) for l in b if not re.match(r"^\s+at |^\s+\.\.\. \d+", l)]
            kind = "spring"
    if a == b:
        same.append(lab)
    else:
        differ.append((lab, kind, a, b))
print(f"{len(labels)} labels: {len(same)} same, {len(differ)} differ")
for lab, kind, a, b in differ:
    d = [l for l in difflib.unified_diff(a, b, "pg17", "pg18", n=0, lineterm="") if not l.startswith(("---", "+++", "@@"))]
    print(f"\n== {lab} ({kind}) {len(d)} changed lines")
    for l in (d if show else d[:12]):
        print("  " + l[:200])
