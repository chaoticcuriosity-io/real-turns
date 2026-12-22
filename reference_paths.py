"""Audit research links against this checkout and its local Git history.

Only public, tracked documents and path names at earlier revisions are examined.
No network or access to historical table contents, models or individual records.
"""
from collections import Counter,defaultdict
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import posixpath
import re
import subprocess
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
OWNER = "chaoticcuriosity-io"
REPO = "/" + OWNER + "/real-turns"
SHA = re.compile(r"[a-f0-9]{7,40}")
VER = re.compile(r"v[0-9.]+(?:-preview\.[0-9]+)?")
MD = re.compile(r"!?\[[^\n]*?\]\(([^\s)]+)\)")
REF = re.compile(r"(?:https://github\.com"+REPO+r"/|https://"+OWNER+
                 r"\.github\.io/real-turns/|https://raw\.githubusercontent\.com"+
                 REPO+r"/)[-a-zA-Z0-9._~:/?#=&%+]+")


class Document(HTMLParser):
    def __init__(self, raw):
        super().__init__()
        self.refs, self.ids = set(), set()
        self.feed(raw)
        self.close()

    def handle_starttag(self, tag, attrs):
        for k,v in attrs:
            if not v:
                continue
            if k in ("href", "src"):
                self.refs.add(v)
            if k == "id" or (tag == "a" and k == "name"):
                self.ids.add(v)


def git(*args, feed=None):
    return subprocess.check_output(["git","-C",str(ROOT),*args],input=feed)


def read(path):
    return (ROOT/path).read_text(encoding="utf-8-sig")


def references(files):
    links = defaultdict(set)
    pages = {}
    for path in sorted(files):
        if path.endswith(".md"):
            raw = read(path)
            links[path].update(MD.findall(raw))
        elif path.endswith(".html") and path.startswith("docs/"):
            doc = pages[path] = Document(read(path))
            links[path].update(doc.refs)
        elif path == "analysis.ipynb":
            for cell in json.loads(read(path))["cells"]:
                if cell["cell_type"] == "markdown":
                    links[path].update(MD.findall("".join(cell["source"])))
        elif path in ("CITATION.cff","CITATION.bib","HISTORY.csv","EVIDENCE_MAP.csv","FINDINGS.csv"):
            links[path].update(REF.findall(read(path)))
    return links, pages


def internal(raw, source):
    url = urlsplit(unescape(raw))
    path, anchor = unquote(url.path), unquote(url.fragment)
    if url.hostname == OWNER + ".github.io" and path.startswith("/real-turns/"):
        return "current", "docs/"+(path.removeprefix("/real-turns/") or "index.html"), anchor
    path = path.replace(REPO+"/raw/refs/heads/main/",REPO+"/raw/main/",1)
    if url.hostname == "raw.githubusercontent.com" and path.startswith(REPO + "/"):
        rev, target = path[len(REPO)+1:].split("/",1)
        return rev,target,anchor
    if url.hostname == "github.com" and path.startswith(REPO+"/"):
        segments = path[len(REPO)+1:].split("/",2)
        if segments[0] == "commit":
            return segments[1],"",anchor
        if segments[0] in ("tree","blob","raw"):
            return segments[1],segments[2] if len(segments)>2 else "",anchor
        if segments[0] == "releases":
            return "release",path,anchor
        return "other",path,anchor
    if url.scheme or url.netloc:
        return None,None,None
    target = posixpath.normpath(posixpath.join(posixpath.dirname(source),path)) if path else source
    return "current",target,anchor


def audit():
    """Resolve file and revision names. Return settings that require a real browser."""
    files = set(git("ls-files","-z").decode().rstrip("\0").split("\0"))
    dirs = {str(p.as_posix()) for f in files for p in Path(f).parents}
    links, pages = references(files)
    errors, dynamic = [], set()
    keys = defaultdict(list)
    counts = Counter()
    for src, refs in links.items():
        for raw in sorted(refs):
            rev, target, anchor = internal(raw,src)
            if rev is None:
                continue
            if rev in {"release","other"}:
                counts["external"] += 1
            elif rev in {"current","main"}:
                counts["current"] += 1
                if target and target not in files and target not in dirs:
                    errors.append((src,"current",target))
                if anchor and target in pages and anchor not in pages[target].ids:
                    dynamic.add((target,anchor))
            elif SHA.fullmatch(rev) or VER.fullmatch(rev):
                checkkey = rev + (":"+target if target else "^{commit}")
                if not re.fullmatch(r"[-A-Za-z0-9_./:]+",checkkey) and target:
                    raise ValueError((src,target))
                keys[checkkey].append(src)
                counts["history"] += 1
            else:
                errors.append((src,"ref",rev))
    order = sorted(keys)
    answer = git("cat-file","--batch-check=%(objecttype)",feed=("\n".join(order)+"\n").encode())
    for q,r in zip(order,answer.decode().splitlines(),strict=True):
        if r not in ("commit","blob","tree"):
            errors.append((keys[q][0],"git",q))
    if errors:
        raise ValueError(("Unknown project destination", errors[:10]))
    if not keys or not counts["current"] or not dynamic:
        raise ValueError("Expected a full project checkout including history")
    print(f"Checked {counts['current']:,} local project links and {counts['history']:,} "
          f"historical links in {len(links)} documents and indexes.")
    print(f"{len(order)} distinct historical objects resolved using Git. "
          f"Use reader_test.py to exercise {len(dynamic)} distinct interactive links.")
    return sorted(dynamic)


if __name__ == "__main__":
    audit()
