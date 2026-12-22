"""Produce a portable research edition from only the files at a public Git revision.

Run with Python 3.12 and reader-requirements.txt. No network, private cache,
model library, notebook kernel or corpus reader is used. Start from the
public repository only. All source listings are inert text.
"""
import csv
from datetime import datetime, timezone
from hashlib import sha256
from html import escape, unescape
from html.parser import HTMLParser
from io import BytesIO, StringIO
import json
from pathlib import Path
import posixpath as posix
import re
import subprocess
import sys
import tarfile
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parent
GH = "https://github.com/chaoticcuriosity-io/real-turns"
RAW = "https://raw.githubusercontent.com/chaoticcuriosity-io/real-turns/main/"
SITE = "https://chaoticcuriosity-io.github.io/real-turns/"
OUTPUT = ROOT / "output" / "real-turns-reader.zip"
CONTENT = re.compile(
    r"(?:docs/review-kit\.zip|docs/[a-z0-9_.-]+\.(?:css|html|js|pdf|svg)"
    r"|docs/conference\.(?:mp4|png|srt|txt|vtt|chapters\.vtt)|data/video_cues\.json"
    r"|(?:protocols/)?[A-Za-z0-9_.-]+\.md"
    r"|[A-Za-z0-9_.-]+\.py|(?:results/)?[A-Za-z0-9_.-]+\.csv"
    r"|(?:review|audit|relevance)\.html|(?:chronology|relevance)\.js"
    r"|[a-z_]+\.test\.cjs|(?:[a-z]+-)?requirements\.txt"
    r"|results/[a-z0-9_]+\.svg|analysis\.ipynb|CITATION\.(?:cff|bib)"
    r"|REFERENCES\.bib|references\.json|lock\.json|croissant\.json"
    r"|data/real-turns-[a-z0-9_-]+/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\.json)"
)
MD = MarkdownIt("commonmark", {"html": False}).enable("table")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def revision():
    sha = git("rev-parse", "HEAD").decode().strip()
    require(re.fullmatch("[0-9a-f]{40}", sha), "Requires a Git checkout")
    require(git("show", sha+":README.md").startswith(b"# Real Turns"), "Use the public repository")
    stamp = int(git("show", "-s", "--format=%ct", sha))
    files = {}
    with tarfile.open(fileobj=BytesIO(git("archive","--format=tar",sha))) as archive:
        for item in archive:
            if item.isfile() and CONTENT.fullmatch(item.name):
                files[item.name] = archive.extractfile(item).read()
    require({"docs/index.html", "REPRODUCE.md", "TRANSPARENCY.md", "FINDINGS.csv"} <= files.keys(),
            "Incomplete checkout")
    return sha, stamp, files


def target(path):
    if path.startswith("docs/"):
        return path[5:]
    if path.endswith(".md"):
        return "read/"+path[:-3]+".html"
    if path.endswith(".csv"):
        return "tables/"+path.removeprefix("results/")[:-4]+".html"
    if path.endswith((".py",".html",".cjs",".js",".txt")):
        return "code/"+path+".html"
    if path in ("analysis.ipynb", "lock.json", "references.json"):
        return "read/"+path+".html"
    return path


def rel(from_file, destination):
    return posix.relpath(destination, posix.dirname(from_file) or ".")


def slug(title):
    text = unescape(re.sub(r"<[^>]+>", "", title))
    return re.sub(r"[^\w -]", "", text.strip().lower()).replace(" ", "-")


def markdown(text):
    # Disable raw HTML. Restore only two literal tags used by register cells.
    tokens = MD.parse(text)
    headings = set()
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            contents = tokens[i+1]
            title = MD.renderer.renderInline(contents.children, MD.options, {})
            prefix = slug(title)
            anchor = prefix
            num = 0
            while anchor in headings:
                num += 1
                anchor = prefix+"-"+str(num)
            headings.add(anchor)
            token.attrSet("id", anchor)
    body = MD.renderer.render(tokens, MD.options, {})
    for tag in ("br", "em", "/em"):
        body = body.replace("&lt;"+tag+"&gt;", "<"+tag+">")
    body = re.sub(r' style="text-align:(left|right|center)"',r' class="align-\1"',body)
    return body.replace("<table>", '<div class="scroll" tabindex="0"><table>').replace("</table>", "</table></div>")


def routes(src, dest, text, files):
    def href(raw):
        url = unescape(raw)
        o = urlsplit(url)
        base, _, anchor = url.partition("#")
        require(o.scheme in ("", "https"), "Unexpected link scheme in "+src)
        download = False
        if base.startswith(SITE):
            key = "docs/"+(base[len(SITE):] or "index.html")
        elif base in (GH+"/tree/main/results",GH+"/tree/main/data"):
            key = "docs/tables.html" if base.endswith("/results") else "docs/evaluations.html"
        elif base.startswith(GH+"/raw/refs/heads/main/"):
            key = base[len(GH+"/raw/refs/heads/main/"):]
            download = True
        elif base.startswith(GH+"/blob/main/"):
            key = base[len(GH+"/blob/main/"):]
        elif base.startswith(RAW):
            key = base[len(RAW):]
            download = True
        elif base.startswith(GH+"/raw/main/"):
            key = base[len(GH+"/raw/main/"):]
            download = True
        elif o.scheme or not base:
            return url
        else:
            key = posix.normpath(posix.join(posix.dirname(src), base))
            if key in ("docs","results","data"):
                key = {"docs":"docs/index.html","results":"docs/tables.html","data":"docs/evaluations.html"}[key]
        key = unquote(key)
        if key not in files:
            if o.scheme == "https" and not base.startswith(SITE):
                return url
            return GH+"/blob/main/"+key if key.endswith((".cjs",".txt")) or key=="audit.html" else url
        path = key if download and key.endswith(".csv") else target(key)
        return rel(dest, path)+("#"+anchor if anchor else "")
    return re.sub(r'(href|src)="([^"]+)"', lambda m:m[1]+'="'+escape(href(m[2]), quote=True)+'"', text)


def report_page(src, sha, body):
    dest = target(src)
    style = rel(dest, "style.css")
    extra = rel(dest, "reading.css")
    name = posix.basename(src)
    nav = {"index.html":"Overview", "studies.html":"Study register",
           "tables.html":"Tables", "read/TRANSPARENCY.html":"Disclosures"}
    links = " ".join(f'<a href="{rel(dest,k)}">{v}</a>' for k,v in nav.items())
    original = GH+"/blob/"+sha+"/"+src
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'">
<title>{name} · Real Turns</title>
<link href="{style}" rel="stylesheet"><link href="{extra}" rel="stylesheet">
</head>
<body><a href="#content" class="skip">Skip to text</a>
<header><div class="wrap bar"><a class="brand" href="{rel(dest,'index.html')}">Real Turns</a>
<nav aria-label="Research">{links}</nav></div></header>
<main class="wrap" id="content">
<div class="eyebrow">Offline edition &nbsp; / &nbsp; {name} &nbsp; / &nbsp; <a href="{original}">GitHub · {sha[:8]} ↗</a></div>
{body}
</main>
<footer><div class="wrap"><nav aria-label="Next reading">{links}</nav></div></footer></body>
</html>
"""


def notebook(src, text, dest, files):
    book = json.loads(text)
    body = ['<p><a href="'+rel(dest,src)+'" download>Notebook file</a> · Saved outputs. This page runs no Python.</p>']
    for cell in book["cells"]:
        value = "".join(cell["source"])
        if cell["cell_type"] == "markdown":
            body.append(routes(src,dest,markdown(value),files))
            continue
        require(cell["cell_type"]=="code", "Unexpected notebook cell type")
        body.append("<pre><code>"+escape(value)+"</code></pre>")
        for result in cell.get("outputs", []):
            require(result["output_type"]=="stream" and result["name"]=="stdout",
                    "Expected plain standard output")
            body.append('<pre class="output">'+escape("".join(result["text"]))+'</pre>')
    return "\n".join(body)


def table(src, text, dest):
    rows = csv.reader(StringIO(text, newline=""))
    header = next(rows)
    data = []
    for r in rows:
        require(len(r)==len(header), "Ragged row in "+src)
        data.append("<tr>"+"".join("<td>"+escape(x)+"</td>" for x in r)+"</tr>")
    cols = "".join('<th scope="col">'+escape(x)+"</th>" for x in header)
    return (f'<h1>{posix.basename(src)}</h1><p>{len(data):,} rows · {len(header)} columns · '
            f'<a download href="{rel(dest,src)}">Original CSV</a></p>'
            '<div class="scroll data" tabindex="0" role="region" aria-label="Table data">'
            '<table><thead><tr>'+cols+'</tr></thead><tbody>'+"".join(data)+'</tbody></table></div>'
            '<p class="fine">The header stays in view as you scroll. Empty cells may indicate '
            'a withheld or inapplicable result. Consult the associated report in the '
            f'<a href="{rel(dest,"tables.html")}">table directory</a> for definitions and denominators.</p>')


CSS = """
main{padding:44px 0 60px;overflow-wrap:anywhere}
.eyebrow{margin-bottom:20px}
h1{font-size:clamp(2.2rem,4.1vw,3.75rem);max-width:980px;margin:20px 0 24px}
h2,h3{line-height:1.2;margin:36px 0 16px}
h2{font-size:clamp(1.7rem,3vw,2.25rem)}
h3{font-size:1.18rem}
p,li,blockquote{max-width:810px}
li{padding:0 0 .4rem 4px}
li p{margin:0 0 .6rem}
code,pre{font:14px/1.6 var(--mono)}
code{background:#ecf0ec;color:#14343e}
pre{overflow:auto;padding:16px;border-left:3px solid var(--accent);background:#ecf0ec}
pre.output{background:white;border-left-color:var(--warm)}
img{max-width:100%;height:auto}
.scroll{overflow:auto;margin:24px 0;width:100%;max-height:75vh;border-bottom:1px solid var(--line)}
.scroll:focus-visible{outline:3px solid #cd7f21}
table{border-collapse:separate;border-spacing:0;min-width:100%;font-size:15px;line-height:1.45}
th,td{text-align:left;vertical-align:top;min-width:94px;padding:10px}
th{position:sticky;top:0;z-index:1}
.align-right{text-align:right}.align-center{text-align:center}
td{background:white}
tr:nth-child(even) td{background:#f1f3f1}
.data table{font:13px/1.45 var(--mono)}
.data td,.data th{text-align:right;min-width:auto;white-space:nowrap}
.data td:first-child,.data th:first-child{text-align:left}
@media(max-width:640px){main{padding-top:24px}p,li{font-size:16px}th,td{padding:8px;font-size:13px}}
@media print{header,footer,.skip{display:none}.scroll,pre{max-height:none;overflow:visible}pre{white-space:pre-wrap}}
"""


def make(sha, files):
    result = {"reading.css": CSS.strip().encode()+b"\n"}
    for src, raw in sorted(files.items()):
        dest = target(src)
        require(dest not in result, "Duplicate target "+dest)
        if src.endswith((".pdf",".svg",".zip",".mp4",".png")):
            result[dest] = raw
            continue
        text = raw.decode("utf-8-sig")
        if src.startswith("docs/"):
            if src.endswith(".html"):
                text = routes(src,dest,text,files)
            if src in ("docs/explorer.js","docs/error.js"):
                text = text.replace(GH+"/blob/main/results/", "results/")
        elif src.endswith(".md"):
            text = report_page(src,sha,routes(src,dest,markdown(text),files))
        elif src.endswith(".csv"):
            text = report_page(src,sha,table(src,text,dest))
            result[src] = raw
        elif src.endswith(".ipynb"):
            text = report_page(src,sha,notebook(src,text,dest,files))
            result[src] = raw
        elif dest.startswith("code/") or src in ("lock.json","references.json"):
            text = report_page(src,sha,"<h1>"+src+"</h1><pre><code>"+escape(text)+"</code></pre>")
        result[dest] = text.encode()
    help_text = f"""Real Turns · Who changed the scope?

Extract the complete folder. Open index.html in a browser.
Use studies.html to find a finding, its limitations, protocol and analysis.
Use tables.html for downloadable counts and associated reports.
Use read/analysis.ipynb.html to read the notebook and saved outputs.
The unmodified notebook is analysis.ipynb in the top folder.
The eight-page report is brief.pdf. In-PDF links use online references.
Open talk.html for the seminar. N opens the notes, F enters full screen.
The slide PDF is talk.pdf. Open poster.pdf for the A0 conference poster.
The full paper with its supplement is real-turns.pdf.
For the film, open conference.html or play conference.mp4.
The illustrated transcript, glossary and discussion guide are in conference.pdf.
The matching text and English subtitles are conference.txt, .srt and .vtt.
For offline links to the analyses, start from index.html or studies.html.

Local figures use JavaScript and work offline. The rendered articles, code
listings and tables need no scripts. To keep this copy portable, links to
current project pages and aggregate files point inside this folder. Git
history, citations, data publishers and prior commits require a connection.
For executable research code use the public source repository.
The standalone reviewer instructions are reviewer.html. The separate
review-kit.zip has its own first-applicable preparation script and contains
no observations. Only use code from a trusted copy. Keep judgments private.

The project owner provided the question and constraints. AI systems performed
the implementation, analysis and writing. No independent review of the
underlying decisions is claimed. See read/TRANSPARENCY.html.

Source version {sha}
{GH}/tree/{sha}
"""
    result["START.txt"] = help_text.encode()
    result["SHA256SUMS"] = "".join(sha256(v).hexdigest()+"  "+k+"\n"
                                       for k,v in sorted(result.items())).encode()
    return result


class Inventory(HTMLParser):
    def __init__(self, name):
        super().__init__()
        self.name, self.anchors, self.links = name, set(), []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        key = a.get("id", "")
        if key:
            require(key not in self.anchors,"Duplicate fragment "+self.name+"#"+key)
            self.anchors.add(key)
        require(not any(k.startswith("on") for k in a),"Inline handler "+self.name)
        require(tag not in ("iframe","object","embed","base"),"Embedded document")
        if tag=="script":
            require(a.get("src","").endswith(".js") and "/" not in self.name,"Unexpected script")
        for attr in ("src","href","poster"):
            if attr not in a:
                continue
            url = urlsplit(a[attr])
            if url.scheme:
                require(not a[attr].startswith((SITE,RAW,GH+"/raw/",GH+"/blob/main/",GH+"/tree/main/")),
                        "Current project resource points outside offline folder "+self.name)
                require(url.scheme=="https" and tag=="a" and attr=="href",
                        "External resource in "+self.name)
                continue
            require(not url.netloc and not url.path.startswith("/"),"Expected relative path")
            full = posix.normpath(posix.join(posix.dirname(self.name),unquote(url.path))) if url.path else self.name
            self.links.append((full,unquote(url.fragment)))


def inspect(files):
    indices = {}
    for path, raw in files.items():
        if not path.endswith(".html"):
            continue
        page = Inventory(path)
        # The generated CSV cells are escaped plain data without links or IDs.
        t = raw.decode("utf8")
        if path.startswith("tables/"):
            t = t.split("<tbody>",1)[0]+t.split("</tbody>",1)[1]
        page.feed(t)
        page.close()
        indices[path] = page
    bad, missing = [], []
    count = 0
    for path, page in indices.items():
        for link, anchor in page.links:
            count += 1
            if link not in files:
                bad.append((path,link))
            elif anchor and link.startswith(("read/", "code/")) and anchor not in indices[link].anchors:
                missing.append((path,link,anchor))
    require(not bad, "Unresolved local resources "+str(bad[:12]))
    require(not missing, "Missing report sections "+str(missing[:12]))
    require(len({k.casefold() for k in files})==len(files),"Case-insensitive name collision")
    print(f"Verified {len(indices):,} HTML documents and {count:,} local references.")


def bundle(files, stamp):
    output = BytesIO()
    date = datetime.fromtimestamp(stamp, timezone.utc).timetuple()[:6]
    with ZipFile(output, "w") as archive:
        for name, value in sorted(files.items()):
            require(re.fullmatch(r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*",name) and ".." not in name.split("/"),
                    "Unexpected output path")
            info = ZipInfo("real-turns/"+name, date)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, value, compress_type=ZIP_DEFLATED, compresslevel=9)
    data = output.getvalue()
    with ZipFile(BytesIO(data)) as archive:
        require(len(archive.infolist())==len(files),"Missing ZIP entries")
        for name,value in files.items():
            require(archive.read("real-turns/"+name)==value,"Archive mismatch")
    return data


def main():
    if not __debug__ or sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("Use --check to compare with an existing local build")
    sha, stamp, files = revision()
    site = make(sha, files)
    inspect(site)
    data = bundle(site, stamp)
    if sys.argv[1:]:
        # Different compression libraries can encode identical content differently.
        with ZipFile(OUTPUT) as existing:
            require(len(existing.infolist())==len(site) and all(
                existing.read("real-turns/"+k)==v for k,v in site.items()),
                "Files disagree with this Git revision")
    else:
        OUTPUT.parent.mkdir(exist_ok=True, parents=True)
        OUTPUT.write_bytes(data)
    print(f"Source {sha} · {len(site):,} files · {len(data):,} bytes in regenerated archive")
    print("Local archive SHA256",sha256(OUTPUT.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
