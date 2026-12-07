"""Check the relative links of every Markdown document in the repository.

  python -I -X utf8 tools/linkcheck.py [repo root]

For each tracked *.md file (git ls-files; in a folder that is not a git checkout, every file under it), every
Markdown link [text](target) whose target is not a URL must point to a tracked file or to a folder that holds tracked
files. A link with "#anchor" must also find the anchor in the document it points to (or in the same document, for
"#anchor" alone). An anchor is an explicit <a id="..."></a>, or the id GitHub gives a heading (lower case, punctuation
dropped, spaces to hyphens, "-1", "-2" for repeats).
Links inside fenced code blocks and inline code are not links and are skipped. The templates tools/*.tpl.md are
skipped: their links are written for the page generated at the repository root, and that page is checked instead.
Prints each broken link and exits with 1 when there is one; prints the number of links checked and exits with 0
otherwise.
"""
import os
import re
import subprocess
import sys
from urllib.parse import unquote

LINK = re.compile(r"(?<!!)\[(?:[^\[\]]|\[[^\]]*\])*\]\(([^()\s]+)\)")
ANCHOR = re.compile(r'<a id="([^"]+)"></a>')
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")


def tracked(root):
    """Paths of the tracked files, relative to root, with '/'."""
    p = subprocess.run(["git", "-C", root, "ls-files", "-z"], capture_output=True)
    if p.returncode == 0 and os.path.isdir(os.path.join(root, ".git")):
        return [f for f in p.stdout.decode("utf-8").split("\0") if f]
    out = []
    for d, _dirs, files in os.walk(root):
        for f in files:
            out.append(os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/"))
    return out


def prose_lines(text):
    """(line number, line) for lines outside fenced code blocks, with inline code removed."""
    inside = False
    for n, line in enumerate(text.split("\n"), 1):
        if FENCE.match(line):
            inside = not inside
            continue
        if not inside:
            yield n, re.sub(r"`[^`]*`", "", line)


def slug(heading):
    """The id GitHub gives a heading: links and inline code reduced to their text, lower case, characters other than
    letters, digits, '_', '-' and spaces dropped, each space a hyphen."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = re.sub(r"<[^>]+>", "", text).replace("`", "").lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors(text):
    found = set(ANCHOR.findall(text))
    seen = {}
    inside = False
    for line in text.split("\n"):
        if FENCE.match(line):
            inside = not inside
            continue
        m = None if inside else HEADING.match(line)
        if m:
            s = slug(m.group(2))
            k = seen.get(s, 0)
            found.add(s if k == 0 else f"{s}-{k}")
            seen[s] = k + 1
    return found


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), ".."))
    files = tracked(root)
    fileset = set(files)
    dirs = {"/".join(f.split("/")[:i]) for f in files for i in range(1, f.count("/") + 1)}
    docs = [f for f in files if f.endswith(".md") and not f.endswith(".tpl.md")]
    cache = {}

    def text_of(rel):
        if rel not in cache:
            with open(os.path.join(root, rel), encoding="utf-8") as fh:
                cache[rel] = fh.read()
        return cache[rel]

    bad, count = [], 0
    for doc in docs:
        base = os.path.dirname(doc)
        for n, line in prose_lines(text_of(doc)):
            for target in LINK.findall(line):
                if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                    continue  # a URL or mailto:
                count += 1
                path, _, frag = target.partition("#")
                rel = os.path.normpath(os.path.join(base, unquote(path))).replace(os.sep, "/") if path else doc
                if rel.endswith("/") or rel == ".":
                    rel = rel.rstrip("/") or "."
                if rel not in fileset and rel not in dirs:
                    bad.append(f"{doc}:{n}: {target}: no tracked file or folder {rel}")
                    continue
                if frag:
                    if rel not in fileset or not rel.endswith(".md"):
                        bad.append(f"{doc}:{n}: {target}: an anchor in something that is not a Markdown file")
                    elif unquote(frag) not in anchors(text_of(rel)):
                        bad.append(f"{doc}:{n}: {target}: {rel} has no anchor {frag}")
    for b in bad:
        print(b)
    print(f"linkcheck: {len(docs)} documents, {count} relative links, {len(bad)} broken")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
