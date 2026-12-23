"""Build a publication history for current protocols, associated amendments and CSVs.

--refresh requires a full *public* Git clone. The default verifies a distributed
snapshot offline. --check-git tests the snapshot against the complete commit chain.
No case files, notes, local working history or event values are read.
"""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import hashlib
from html import escape
import io
from pathlib import Path
import re
import subprocess

import registry

ROOT=Path(__file__).resolve().parent
LEDGER=ROOT/"HISTORY.csv"
# This project-wide inventory has no protocol and must never enter a plan comparison.
COMPUTE="results/compute_ledger.csv"
COMPUTE_COMMIT="3d51d9299fa435740f55ed9b5e64c854cb1d1a7a"
COMPUTE_BLOB="d526aa42654d4d53b8aacf308f0c0abe8c4d11d2"
REPO=registry.REPO
GIT=REPO+"/blob/"
MAIN=registry.MAIN
WEB="https://chaoticcuriosity-io.github.io/real-turns/"
HEAD="study role file sequence commit utc action blob".split()
LABELS={"plan":"Plan","amendment":"Supplement","table":"Table"}


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def git(*args):
    p=subprocess.run(["git","--no-replace-objects",*args],cwd=ROOT,
                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
    return p.stdout.decode("utf8")


def inventory():
    files=defaultdict(dict)
    questions={}
    pins={}
    for _,_,group in registry.GROUPS:
        for key,sha,name,code,report,example,scope,title in group:
            questions[key]=(title,scope)
            pins[key]=sha
            path=("" if name.isupper() else "protocols/")+name+".md"
            files[path][key]="plan"
            for label,supplement in registry.ADDITIONS.get(key,()):
                files["protocols/"+supplement+".md"][key]="amendment"
    program=[]
    with (ROOT/"CATALOG.csv").open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            path=row["table"]
            if path==COMPUTE:
                require(row["study"]=="All" and not row["plan"] and not row["first_commit"],
                        "Compute inventory assigned a plan")
                program.append(path)
                continue
            require(path not in files and re.fullmatch("results/[a-zA-Z0-9_]+[.]csv",path)
                    and row["study"] in pins,"Unexpected catalog entry")
            files[path][row["study"]]="table"
    require(program==[COMPUTE],"Missing or repeated compute inventory")
    data=(ROOT/COMPUTE).read_bytes().replace(b"\r\n",b"\n")
    require(hashlib.sha1(b"blob %d\0"%len(data)+data).hexdigest()==COMPUTE_BLOB,
            "Compute ledger differs from recorded Git object")
    return dict(files),questions,pins


def snapshot(files):
    require(git("rev-parse","--is-shallow-repository").strip()=="false","Use a full public clone")
    require(git("rev-list","--count","--merges","HEAD").strip()=="0","Review merge interpretation")
    require(git("log","--format=%H","--no-renames","--",COMPUTE).splitlines()==[COMPUTE_COMMIT]
            and git("rev-parse",COMPUTE_COMMIT+":"+COMPUTE).strip()==COMPUTE_BLOB,
            "Check the separate project-wide compute history")
    # No rename inference. Each literal path has its own history. Do not read contents of older CSVs.
    log=git("log","--reverse","--raw","--no-abbrev","--no-renames","--format=@@ %H %ct")
    seq=0
    rows=[]
    for line in log.splitlines():
        if line.startswith("@@ "):
            _,h,t=line.split()
            seq+=1
            utc=datetime.fromtimestamp(int(t),timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        elif line.startswith(":"):
            left,path=line.split("\t",1)
            if path not in files:
                continue
            _,_,_,blob,action=left.split()
            for key,role in files[path].items():
                rows.append(dict(study=key,role=role,file=path,sequence=str(seq),commit=h,
                                 utc=utc,action=action,blob=blob))
    return sorted(rows,key=order)


def order(row):
    return int(row["sequence"]),row["study"],row["role"],row["file"]


def encode(rows):
    stream=io.StringIO(newline="")
    w=csv.DictWriter(stream,fieldnames=HEAD,lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return stream.getvalue()


def validate(rows,files,pins):
    require(rows==sorted(rows,key=order) and len(set(order(r) for r in rows))==len(rows),
            "Publication events out of order")
    per_path=defaultdict(list)
    of_study=defaultdict(list)
    seen={}
    rank={}
    latest={}
    for r in rows:
        key,role,path,seq,commit,utc,op,blob=(r[x] for x in HEAD)
        require(files.get(path,{}).get(key)==role and role in LABELS and
                0<int(seq) and re.fullmatch("[0-9a-f]{40}",commit) and re.fullmatch("[0-9a-f]{40}",blob),
                "Unknown role or commit identifier")
        datetime.strptime(utc,"%Y-%m-%dT%H:%M:%SZ")
        require(seen.setdefault(seq,(commit,utc))==(commit,utc) and rank.setdefault(commit,seq)==seq,
                "Commit metadata disagree")
        events=per_path[key,path]
        require(op==("M" if events else "A"),"Review addition, deletion or rename")
        if not events and role=="plan":
            require(commit.startswith(pins[key]),"Plan differs from registered first version")
        events.append(r)
        of_study[key].append(r)
        latest[path]=blob
    require(set(of_study)==set(pins) and set(per_path)=={(k,p) for p,ks in files.items() for k in ks},
            "Unrecorded question or file. Run --refresh after committing the source materials.")
    for path,blob in latest.items():
        # Current public materials have LF in Git. Accept Windows CRLF checkouts.
        data=(ROOT/path).read_bytes().replace(b"\r\n",b"\n")
        require(hashlib.sha1(b"blob %d\0"%len(data)+data).hexdigest()==blob,
                "Current file differs from recorded Git object "+path)
    for path,studies in files.items():
        signatures={tuple(tuple(e[c] for c in HEAD[3:]) for e in per_path[k,path]) for k in studies}
        require(len(signatures)==1,"Shared protocol histories differ")
    return of_study


def summary(events):
    first=next(r for r in events if r["role"]=="plan")
    tables=[r for r in events if r["role"]=="table" and r["action"]=="A"]
    source=tables[0] if tables else None
    plan=int(first["sequence"])
    require(not source or int(source["sequence"])>=plan,"An assigned CSV predates the linked plan. Review.")
    group="pending" if not source else "together" if source["commit"]==first["commit"] else "before"
    changes={r["role"] for r in events if r["action"]=="M"}
    updates=[r for r in events if r["role"]=="amendment" or r["action"]=="M"]
    late=[r for r in updates if source and int(r["sequence"])>int(source["sequence"])]
    exact=[r for r in updates if source and r["sequence"]==source["sequence"]]
    return dict(first=first,data=source,tables=tables,group=group,changes=changes,late=late,same=exact)


def dates(x):
    return x["utc"][5:10].replace("-","/")+" · "+x["utc"][11:16]


def natural(x):
    return datetime.strptime(x["utc"],"%Y-%m-%dT%H:%M:%SZ").strftime("%d %b %Y, %H:%M UTC")


def stats(studies):
    status=Counter()
    changed=defaultdict(set)
    for events in studies.values():
        s=summary(events)
        status[s["group"]]+=1
        for r in events:
            if r["action"]=="M":
                changed[r["role"]].add(r["file"])
    return status,changed


NOTES={
    "03": "A later disclosure correction suppressed some four-way transition grids.",
    "07": "A later disclosure correction withheld selected transition and repeat details.",
    "22": "Paired grids with small margins and related subgroups are withheld.",
    "31": "Certain single-display overlaps are withheld. Paired flag totals remain available.",
    "70": "One small on-marker set allowed a nested timing split. The two conditional counts are now withheld.",
    "10": "A counting error was corrected before inference. The target fell from 327 to 326 proposals.",
    "16": "The primary frame excluded one malformed stream after a decoding error. An earlier prefix remains a separate check.",
    "18": "Later privacy checks masked additional cells in two published tables.",
    "19": "An added note identifies the project below the group minimum. Some transition detail was later withheld.",
    "21": "A privacy correction masked cells in the sample table.",
    "35": "The plan’s link to source restrictions was fixed.",
    "42": "Two releases had already been used. Claims of first use were withdrawn and two tables were corrected. The Pi results were preserved.",
    "55": "A test of the role of list numbering was proposed after seeing retrieval results.",
    "57": "The schema inspection exposed the limitation before counting links. The test of 47 further matches came after seeing the count.",
    "58": "The joint estimate was specified after observing the smaller readers’ score errors. Both sets of tables were published together.",
    "01": "The pilot plan and results entered this repository together. Two subsequent corrections withheld fields in small groups, including some recoverable from other totals.",
    "01A": "The initial display screen and its plan entered this repository together.",
    "02": "The first commit also includes earlier pilot results. The project transfer had a separate measurement schedule. A subsequent disclosure correction withheld some conditional results.",
    "04A": "The OpenHands adapter changed after a zero-yield screen. Both unsuccessful screens remain visible."
}
DESCR={"before":"Plan earlier","together":"Same commit","pending":"No assigned table"}


def md(studies,files):
    status,changed=stats(studies)
    counts=Counter(next(iter(x.values())) for x in files.values())
    first=next(iter(studies.values()))[0]
    last=max((r for events in studies.values() for r in events),key=order)
    lines=["# When did the public record change?","",
           f"[Explore the chronology]({WEB}history.html) · [Download events](HISTORY.csv) · [Study register](STUDIES.md) · [Full disclosures](TRANSPARENCY.md)","",
           f"**{len(studies)} registered questions** share {counts['plan']} primary plan files, {counts['amendment']} supplemental protocols and {counts['table']} result tables. "
           f"The covered changes span {natural(first)} through {natural(last)}. This scope excludes edits to prose reports, software, graphics and other materials.","",
           f"The [catalog](CATALOG.csv) also lists a [project-wide compute inventory](COMPUTE.md), "
           f"published in [its own commit]({REPO}/commit/{COMPUTE_COMMIT}). "
           "It has no study plan. We check its file and Git history separately and exclude it from the question counts and HISTORY.csv.","",
           "| Initial plan compared with the first currently assigned CSV | Questions |","|---|---:|"]
    lines.extend(f"| {label} | {status[k]} |" for k,label in DESCR.items())
    lines.extend(["","A commit describes a version of a file. It cannot establish when analysis began, who had observed the data, when a commit was pushed, or whether a plan was independent of earlier evidence. Committer timestamps are supplied by the local clock. The order here comes from ancestry. The [pilot lock](lock.json) was local. No independent registration is claimed.","",
                  f"## {len(changed['plan'])} edited plans, {len(changed['amendment'])} edited supplements and {len(changed['table'])} edited tables","",
                  "The following rows show changed files and supplements first recorded with or after an assigned table. Read the disclosure log for details of what the researchers already knew. A new supplemental question can follow an earlier result without changing that result.","",
                  "| Question | First table | Change or addition | Context |","|---|---|---|---|"])
    for key,events in sorted(studies.items()):
        s=summary(events)
        rows=[r for r in events if r["action"]=="M" or r in s["late"] or r in s["same"]]
        if not rows:
            continue
        files_text=", ".join("[" + Path(r["file"]).name + "](" + r["file"] + ") ("+
                ("edit" if r["action"]=="M" else "added")+" "+r["commit"][:7]+")" for r in rows)
        stamp=natural(s["data"]) if s["data"] else "No table"
        lines.append(f"| [{key}]({WEB}history.html#study-{key}) | {stamp} | {files_text} | {NOTES.get(key,'Check the disclosure log.')} |")
    lines.extend(["","## How to check this history","",
        "1. The [register](registry.py) assigns each question a plan and any standalone supplements. The [table inventory](CATALOG.csv) assigns each CSV to a question. Shared plans appear under every associated question. Reuse of records, models and prior knowledge crosses these boundaries.",
        "2. Each row in [HISTORY.csv](HISTORY.csv) is one question, literal path and addition or modification. Sequence counts every commit starting at the root of this public history, including commits with no covered edits. The UTC field uses the committer time to the second. Commit and blob are full Git object names. The role separates plans, supplements and tables. Actions A and M mark addition and modification.",
        "3. The builder checks each plan against its first linked revision and every current file against its last recorded blob. It stops on missing paths, unexpected deletions, renames away from a tracked path or merges that would require a new interpretation. It reads file history metadata without restoring superseded table contents. Published small-cell corrections are documented in [the disclosure log](TRANSPARENCY.md).",
        "4. Run `python -S research_history.py` to check the distributed snapshot against current files offline. In a full clone of the matching release, run `python -S research_history.py --check-git` to compare every row with Git. After committing new plans and tables, maintainers can rebuild the record with `python -S research_history.py --refresh`.","",
        "The first CSV here means the first addition under the **current** table assignment. Earlier reports, shared pilot data or different aggregates may already have informed a plan. A blank result field is not evidence that an analysis never ran."])
    return "\n".join(lines)+"\n"


def row_html(key,events,q):
    title,scope=q
    s=summary(events)
    first=s["first"]
    data=s["data"]
    steps=[]
    for r in events:
        role=r["role"]
        label=LABELS[role]+(" added" if r["action"]=="A" else " edited")
        if r in s["late"] and role!="table":
            label+=" after first table"
        if r in s["same"]:
            label+=" with first table"
        target=MAIN if role=="table" else GIT+r["commit"]+"/"
        name=Path(r["file"]).name
        steps.append(f'<li data-role="{role}" data-sha="{r["commit"]}"><span class="stamp">'
                     f'<time datetime="{r["utc"]}" title="{natural(r)}">{dates(r)}</time> '
                     f'<code>{r["commit"][:7]}</code></span><span>{label}</span>'
                     f'<a href="{target}{r["file"]}">{name}</a></li>')
    verdict=DESCR[s["group"]]
    labels=[]
    if "plan" in s["changes"]:
        labels.append("Plan edited")
    if "table" in s["changes"]:
        labels.append("Table edited")
    if s["late"]:
        labels.append("Change after first table")
    if s["same"]:
        labels.append("Update with first table")
    amendments=any(r["role"]=="amendment" for r in events)
    flags=[s["group"]]+[k+"-edit" for k in sorted(s["changes"])]
    if amendments:
        flags.append("supplement")
    if s["late"]:
        flags.append("later")
    if s["same"]:
        flags.append("coincides")
    badges="".join(f'<span>{x}</span>' for x in labels)
    note=f'<p class="reason">{escape(NOTES[key])}</p>' if key in NOTES else ""
    start=f'<a href="{GIT}{first["commit"]}/{first["file"]}">{dates(first)}</a>'
    if data:
        end=f'<a href="tables.html#study-{key}">{dates(data)}</a>'
        n=len(s["tables"])
        suffix=f' · {n} table'+('s' if n!=1 else '')
    else:
        end="—"
        suffix=""
    return (f'<article id="study-{key}" data-status="{" ".join(flags)}">'
            f'<div class="heading"><a class="study" href="#study-{key}">{key}</a><div>'
            f'<h2><a href="studies.html#study-{key}">{escape(title)}</a></h2>'
            f'<p class="context">{escape(scope)}</p></div>'
            f'<div class="group">{verdict}{badges}</div></div>'
            f'<div class="entry">{note}<p class="dates"><span>Plan {start}</span>'
            f'<span>First CSV {end}{suffix}</span></p>'
            f'<details><summary>File history ({len(events)})</summary><ol>{"".join(steps)}</ol>'
            '<p class="help">Plan and supplement links open that revision. Table links open the latest public version.</p>'
            '</details></div></article>')


def html(studies,questions):
    s,modified=stats(studies)
    src=(ROOT/"docs/evidence.html").read_text(encoding="utf8")
    pre=src.split('<meta name="description"')[0]
    meta=src[src.index('<meta name="referrer"'):src.index('<title>')]
    header=src[src.index('<body>'):src.index('<nav aria-label="Research">')]
    choices=[("","Every question"),("plan-edit","Plan edited"),("table-edit","Result table edited"),
             ("later","Change after first CSV"),("coincides","Update with first CSV"),("supplement","Has a supplement"),*DESCR.items()]
    selections="".join(f'<option value="{k}">{label}</option>' for k,label in choices)
    rows="\n".join(row_html(k,v,questions[k]) for k,v in studies.items())
    return f"""{pre}<meta name="description" content="Check which plans predated their first public tables, see revisions and follow disclosed corrections.">
{meta}<title>Publication history · Real Turns</title>
<link rel="stylesheet" href="style.css"><link rel="stylesheet" href="history.css">
<script defer src="history.js"></script></head>
{header}<nav aria-label="Research"><a href="index.html">← Main study</a>
<a href="studies.html">Study register</a><a href="tables.html">Find a table</a>
<a href="{MAIN}TRANSPARENCY.md">Disclosures ↗</a></nav></div></header>
<main id="main" class="wrap">
<div class="eyebrow">Research record &nbsp; / &nbsp; Public Git history</div>
<h1>What changed after the plan?</h1>
<p class="intro">Compare the first public plan for each question with its first assigned result table. Expand a study to see when files were added and revised.</p>
<dl class="totals">
<div><dt>Plan committed first</dt><dd>{s["before"]}</dd></div>
<div><dt>Same commit</dt><dd>{s["together"]}</dd></div>
<div><dt>No assigned table</dt><dd>{s["pending"]}</dd></div>
</dl>
<div class="caution"><p><strong>Git shows the order of commits.</strong> It cannot verify when someone first saw a result, uploaded a file or changed a hypothesis. The pilot plan and its first results entered the public repository together. Several plans share earlier observations.</p>
<p>{len(modified["plan"])} edited plans · {len(modified["amendment"])} edited supplements · {len(modified["table"])} edited tables.
<a href="{MAIN}HISTORY.md">Read the changes ↗</a> &nbsp; <a href="{MAIN}HISTORY.csv">Event CSV ↗</a></p></div>
<div id="filters" hidden>
<label>Search across files and questions<input id="query" type="search" autocomplete="off" placeholder="Study, file, topic or commit" maxlength="180"></label>
<label>Publication record<select id="status">{selections}</select></label>
<button id="clear" type="button">Clear</button></div>
<div class="sub"><p id="matches" aria-live="polite" role="status">{len(studies)} questions</p>
<p>First plans appear in commit order. All dates use month/day and UTC in 2026.</p></div>
<div id="events">{rows}</div>
<footer><p>Counts use the current study assignments. Additional tables can appear after the first release. The snapshot covers plans, supplements and study tables. The <a href="{MAIN}COMPUTE.md">project-wide compute inventory</a> has a <a href="{REPO}/commit/{COMPUTE_COMMIT}">separate history</a>. <a href="{MAIN}HISTORY.md">Audit the snapshot ↗</a></p>
<a href="#main">Back to top ↑</a></footer>
</main></body></html>
"""


def run(refresh=False,compare=False):
    files,questions,pins=inventory()
    if refresh:
        rows=snapshot(files)
    else:
        with LEDGER.open(encoding="utf-8-sig",newline="") as f:
            rows=list(csv.DictReader(f))
        if compare:
            require(rows==snapshot(files),"Distributed ledger and Git differ")
    base=validate(rows,files,pins)
    outputs={LEDGER:encode(rows),ROOT/"HISTORY.md":md(base,files),ROOT/"docs/history.html":html(base,questions)}
    for path,content in outputs.items():
        if refresh:
            path.write_text(content,encoding="utf8",newline="\n")
        else:
            require(path.read_text(encoding="utf8")==content,"Refresh history outputs")
    print("History checked",len(base),"questions,",len(files),"distinct paths,",len(rows),"file events by question.")


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    op=cli.add_mutually_exclusive_group()
    op.add_argument("--refresh",action="store_true")
    op.add_argument("--check-git",action="store_true")
    args=cli.parse_args()
    run(args.refresh,args.check_git)
