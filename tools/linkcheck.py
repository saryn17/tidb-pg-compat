"""Check the relative links of every Markdown document in the repository.

  python -I -X utf8 tools/linkcheck.py [repo root]

For each tracked *.md file (git ls-files; in a folder that is not a git checkout, every file under it), every
Markdown link [text](target) whose target is not a URL must point to a tracked file or to a folder that holds tracked
files. A link with "#anchor" must also find the anchor in the document it points to (or in the same document, for
"#anchor" alone). An anchor is an explicit <a id="..."></a>, or the id GitHub gives a heading (lower case, punctuation
dropped, spaces to hyphens, "-1", "-2" for repeats).
It also checks every bare URL (one written without <...> or [text](...)). GitHub links a bare URL up to the first
space or '<', then drops a trailing ? ! . , : * _ ~, an unmatched ')' and an entity like &amp;. A URL followed by
text with no space, such as "（https://example.com/）の", gets that text in its link. A bare URL whose link would hold
a character that a URL does not use (RFC 3986) is reported. In a table row, a cell ends the URL at '|'. Text made
only of characters a URL may use (ASCII letters, digits, "-", "/" and the like) cannot be told from the URL, and a
run into such text is not reported.
Links inside fenced code blocks and inline code are not links and are skipped. The templates tools/*.tpl.md are
skipped: their links are written for the page generated at the repository root, and that page is checked instead.
Prints each broken link and each such bare URL and exits with 1 when there is one; prints the numbers checked and
exits with 0 otherwise.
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
URL_START = re.compile(r"(?<![A-Za-z0-9])https?://|(?<![A-Za-z0-9/.\-])www\.", re.I)
URL_CHARS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~:/?#[]@!$&'()*+,;=%")
WHOLE_LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\((?:[^()\s]|\([^()\s]*\))*\)")
ANGLE = re.compile(r"<(?:https?://|www\.)[^<>\s]*>", re.I)
ATTR = re.compile(r'\b(?:href|src)="[^"]*"')
REFDEF = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*\S+")
ENTITY = re.compile(r"&[A-Za-z0-9]+;$")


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
            yield n, re.sub(r"`[^`]*`", " ", line)


def bare_urls(line):
    """The bare URLs of a prose line, each as far as GitHub links it. Links and images (text and target), <...>
    autolinks, href and src attributes and link reference definitions are not bare URLs. A link ends the URL before
    it, as inline code does (prose_lines turns inline code into a space)."""
    if REFDEF.match(line):
        return []
    s = ATTR.sub("", ANGLE.sub("<>", WHOLE_LINK.sub(" ", line)))
    row = s.lstrip().startswith("|")
    out = []
    for m in URL_START.finditer(s):
        j = m.start()
        while j < len(s) and not s[j].isspace() and s[j] != "<" and not (row and s[j] == "|" and s[j - 1] != "\\"):
            j += 1
        url = s[m.start():j]
        while url:
            if url[-1] in "?!.,:*_~":
                url = url[:-1]
            elif url[-1] == ")" and url.count("(") < url.count(")"):
                url = url[:-1]
            elif ENTITY.search(url):
                url = ENTITY.sub("", url)
            else:
                break
        out.append(url)
    return out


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

    bad, count, urls, runs = [], 0, 0, 0
    for doc in docs:
        base = os.path.dirname(doc)
        for n, line in prose_lines(text_of(doc)):
            for url in bare_urls(line):
                urls += 1
                if any(c not in URL_CHARS for c in url):
                    runs += 1
                    bad.append(f"{doc}:{n}: bare URL runs into the text after it: {url}")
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
    print(f"linkcheck: {len(docs)} documents, {count} relative links, {len(bad) - runs} broken, "
          f"{urls} bare URLs, {runs} running into the text after them")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
