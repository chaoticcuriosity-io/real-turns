"""49. Check the public reconstruction in isolation and audit first tools from child links.

No model calls, new session downloads or tool execution. Online commands
recheck the public metadata and verify *existing* file bytes. All working
directories are private. Only aggregate counts can leave this module.
"""
from collections import Counter,defaultdict
from contextlib import chdir,redirect_stdout
import argparse
import csv
from datetime import datetime
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile


HERE=Path(__file__).resolve().parent
PARTS={"pi":"test","tc":"external","mono":"transfer","excel":"transfer"}
EXPECTED=dict(pi=(196,82,19,0),mono=(83,29,9,0),excel=(330,135,50,2))
SUMMARY=HERE/"private"/"branch_replay.json"
REBUILD_FILES=("files","events","split","groups")
STAGE="initialization"


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n",b"\n").removeprefix(b"\xef\xbb\xbf")).digest()


def stage(name):
    global STAGE
    STAGE=name


def validated_input(root,key):
    if Path(key).is_absolute() or ".." in Path(key).parts:
        raise ValueError("Unexpected location")
    candidate=(root/key).resolve(strict=True)
    if not candidate.is_relative_to(root) or not candidate.is_file():
        raise ValueError("Expected a local source file")
    return candidate


def source_files(cache,source,out,smoke=False):
    """Recheck public metadata and validate all permitted bytes from the private cache."""
    from sources import check,load,P,valid
    from transfer import inventory
    stage("public release check "+source)
    files=check(source) if source in ("pi","tc") else inventory(source)
    assert files==load(validated_input(cache,source+"_files.json"))
    stage("manifest and blob checks "+source)
    directory=P/source
    directory.mkdir()
    byte_count=0
    inputs=0
    for sid,f in sorted(files.items()):
        if f.get("amp") or not f["size"]:
            continue
        assert re.fullmatch("[a-f0-9]{18}",sid)
        old=validated_input(cache,Path(source)/sid)
        assert old.stat().st_size==f["size"] and valid(old.read_bytes(),f)
        # A transient copy cannot modify the checked original.
        shutil.copyfile(old,directory/sid)
        byte_count+=f["size"]
        inputs+=1
        if smoke and inputs==5:
            break
    out.append(dict(source=source,inventory=len(files),verified=inputs,bytes=byte_count))


def check_files(cache,source,facts):
    from sources import P,load
    files=[source+"_"+suffix+".json" for suffix in REBUILD_FILES]
    files.extend([source+"_"+PARTS[source]+"_neighbors.json",
                  ("phase2/" if source in ("mono","excel") else "")+source+"_flow.json"])
    if source=="pi":
        files.append("pi_smoke_flow.json")
    same=0
    for name in files:
        stage("replay file "+name)
        a=validated_input(cache,name)
        b=validated_input(P.resolve(),name)
        if digest(a)==digest(b):
            same+=1
        else:
            assert load(a)==load(b)
    facts.update(checks=len(files),same_bytes=same,same_fields=len(files))


def reconstruct(cache):
    from sources import P,load
    # Imported modules can create their own subdirectory at import time.
    P.mkdir(exist_ok=True)
    import events
    from split import split
    import transfer
    from design import neighbors
    import freeze

    stage("load released lock")
    lock=load(HERE/"lock.json")
    assert set(freeze.FILES)==set(lock["files"])
    shutil.copyfile(HERE/"lock.json","lock.json")
    for name in freeze.FILES:
        if not name.startswith("private/"):
            shutil.copyfile(validated_input(HERE,name),name)
    transfer.WORK.mkdir(exist_ok=True)
    results=[]
    for key in PARTS:
        source_files(cache,key,results)
    stage("development split and calibration input")
    events.build("pi",smoke=True)
    events.build("pi")
    split("pi")
    cut=validated_input(cache,"cutoffs.json")
    assert digest(cut).hex()==lock["files"]["private/cutoffs.json"]
    shutil.copyfile(cut,P/"cutoffs.json")
    freeze.verify()
    neighbors("pi","test")
    stage("secondary source reconstruction")
    events.build("tc")
    split("tc")
    neighbors("tc","external")
    stage("project replication")
    transfer.run(False)
    for record in results:
        check_files(cache,record["source"],record)
    return results


def message(r):
    value=r.get("message")
    return value if type(value) is dict else {}


def boundary(r):
    return r.get("type")=="compaction" or r.get("subtype")=="compact_boundary"


def blocks(r):
    m=message(r)
    content=m.get("content")
    if m.get("role")!="assistant" or type(content) is not list:
        return []
    return [v for v in content if isinstance(v,dict) and v.get("type") in ("toolCall","tool_use")]


def clock_order(user,event):
    try:
        times=[datetime.fromisoformat(row["timestamp"]) for row in (user,event)]
        if any(d.utcoffset() is None for d in times):
            return "unknown"
    except (KeyError,TypeError,ValueError):
        return "unknown"
    t,u=times
    return "later" if u>t else "same_time" if u==t else "inversion"


def branch_users(rows,parents,last):
    # The analysis frame requires complete user histories. Reject even
    # a structurally possible history which crosses a compaction boundary.
    seen=set()
    chain=[]
    while last is not None:
        assert last not in seen
        seen.add(last)
        record=rows[last]
        assert not boundary(record)
        if message(record).get("role")=="user":
            chain.append(last)
        last=parents[last]
    return tuple(reversed(chain))


def paths(rows,children,start):
    # Traverse *outward*. Stop each sibling on its own first event.
    frontier=[(child,False,len(children[start])>1) for child in children[start]]
    hits=[]
    visited={start}
    while frontier:
        j,another,forked=frontier.pop()
        assert j not in visited
        visited.add(j)
        r=rows[j]
        role=message(r).get("role")
        if role=="user" or boundary(r):
            continue
        calls=blocks(r)
        if calls:
            hits.append((j,another,forked,len(calls)))
        else:
            for child in children[j]:
                frontier.append((child,another or role=="assistant",forked or len(children[j])>1))
    return hits


def raw_graph(rows):
    indices={r["id"]:i for i,r in enumerate(rows)}
    assert len(indices)==len(rows) and None not in indices
    parents={}
    children=defaultdict(list)
    for i,record in enumerate(rows):
        parent=record.get("parentId")
        parents[i]=None if parent is None else indices[parent]
        if parent is not None:
            children[parents[i]].append(i)
    return parents,children

COUNTS="""followups sessions groups tool_absent first_excluded first_retained rows_competing
    first_bundle record_order_diff multiple_selected bundled_selected intervening_assistant
    fork_on_path later same_time inversion unknown linked_result unique strict
    text_stratum extra_nominations""".split()


def audit(cache,key):
    from sources import load,uid,P
    from events import records
    stage("eligibility "+key)
    stem=key+"_"+PARTS[key]
    grouped=defaultdict(list)
    for r in load(P/(key+"_split.json")):
        if r["split"]==PARTS[key] and r["tier"]=="clean" and not r["duplicate"]:
            grouped[r["sid"]].append(r)
    events=defaultdict(list)
    for e in load(P/(key+"_events.json")):
        if e["sid"] in grouped:
            events[e["sid"]].append(e)
    prior=[r for r in load(P/(stem+"_neighbors.json")) if r["tier"]=="clean"]
    tools={r["id"]:r for r in prior if r["kind"]=="tool"}
    texts=[r for r in prior if r["kind"]=="text"]
    assert len(tools)+len(texts)==len(prior)
    extras={r["action"] for r in load(validated_input(cache,stem+"_cases.json")) if r["tier"]=="clean"}
    extras-={r["action"] for r in prior}
    eligible={r["id"] for g in grouped.values() for r in g}
    assert (len(eligible),len(tools),len(texts),len(extras))==EXPECTED[key]
    clusters={r["cluster"] for g in grouped.values() for r in g}
    assert len(eligible)==sum(map(len,grouped.values()))
    assert all(r["id"] in eligible for r in prior)
    assert extras<={e["id"] for rows in events.values() for e in rows if e["kind"]=="tool" and not e["exclude"]}
    stats=Counter(followups=len(eligible),sessions=len(grouped),groups=len(clusters),
                  text_stratum=len(texts),extra_nominations=len(extras))
    compared=set()
    for sid,cohort in grouped.items():
        stage("raw ancestry "+key)
        rows=records(key,P/key/sid)
        parents,children=raw_graph(rows)
        users={e["id"]:e["order"] for e in events[sid] if e["kind"]=="user"}
        tool_rows=defaultdict(list)
        for e in events[sid]:
            if e["kind"]=="tool":
                tool_rows[e["order"]].append(e)
        stage("original tool blocks "+key)
        assert set(tool_rows)=={i for i,r in enumerate(rows) if blocks(r)}
        for j,items in tool_rows.items():
            raw=[uid(sid,b.get("id")) for b in blocks(rows[j])]
            assert raw==[row["call"] for row in items]
        for u in cohort:
            stage("raw user path "+key)
            start=users[u["id"]]
            hist=tuple(users[i] for i in u["history"])
            assert branch_users(rows,parents,start)==hist
            stage("first proposals "+key)
            hits=paths(rows,children,start)
            if not hits:
                assert u["id"] not in tools
                stats["tool_absent"]+=1
                continue
            c,another,forked,n=min(hits,key=lambda item:tool_rows[item[0]][0]["seq"])
            # Verify exclusivity against the raw parent path for every
            # competing continuation, not just the winning branch.
            for child,between,split,size in hits:
                p=parents[child]
                upstream=[]
                while p is not None and p!=start:
                    assert not blocks(rows[p]) and not boundary(rows[p]) and message(rows[p]).get("role")!="user"
                    upstream.append(p)
                    p=parents[p]
                assert start==p and size==len(tool_rows[child])
                assert between==any(message(rows[j]).get("role")=="assistant" for j in upstream)
                assert split==any(len(children[j])>1 for j in [start,*upstream])
                assert branch_users(rows,parents,child)==hist
            multiple=len(hits)>1
            by_file=c==min(j for j,*unused in hits)
            stats["record_order_diff"]+=int(not by_file)
            stats["rows_competing"]+=int(multiple)
            stats["first_bundle"]+=int(n>1)
            first=tool_rows[c][0]
            if first["exclude"]:
                stats["first_excluded"]+=1
                assert u["id"] not in tools
                continue
            stage("chosen action "+key)
            item=tools[u["id"]]
            assert item["action"]==first["id"] and item["history"]==u["history"] and item["sid"]==sid
            compared.add(u["id"])
            stats["first_retained"]+=1
            stats["multiple_selected"]+=int(multiple)
            stats["bundled_selected"]+=int(n>1)
            stats["intervening_assistant"]+=int(another)
            stats["fork_on_path"]+=int(forked)
            timing=clock_order(rows[start],rows[c])
            stats[timing]+=1
            stats["linked_result"]+=int(bool(first["outcome"]))
            unique=not multiple and n==1 and by_file
            strict=unique and not another and not forked and timing=="later"
            stats["unique"]+=int(unique)
            stats["strict"]+=int(strict)
    assert compared==set(tools)
    stage("frame counts "+key)
    assert set(stats)<=set(COUNTS)
    z=dict(source=key,**{field:int(stats[field]) for field in COUNTS})
    assert z["tool_absent"]+z["first_excluded"]+z["first_retained"]==z["followups"]
    assert z["later"]+z["same_time"]+z["inversion"]+z["unknown"]==z["first_retained"]
    assert 0<=z["strict"]<=z["unique"]<=z["first_retained"]
    return z


def limits(n,added,lost,kept):
    assert 0<=kept<=n and added>=0 and lost>=0 and added+lost<=n
    # Fill with negative contributions first for the lower bound,
    # positive contributions first for the upper.
    lower=max(0,kept-(n-added))-min(kept,lost)
    upper=min(kept,added)-max(0,kept-(n-lost))
    # Independently enumerate integer counts compatible with the margins.
    possibilities=[a-b for a in range(added+1) for b in range(lost+1)
                   if 0<=kept-a-b<=n-added-lost]
    assert (lower,upper)==(min(possibilities),max(possibilities))
    return lower,upper


def bounds(flows):
    rows=[]
    with (HERE/"results"/"transfer_primary.csv").open(encoding="utf-8-sig",newline="") as src:
        for original in csv.DictReader(src):
            key=original["project"]
            flow,=[z for z in flows if z["source"]==key]
            n=int(original["n"])
            assert n==flow["first_retained"]
            a,b=int(original["added"]),int(original["lost"])
            for rule in ("unique","strict"):
                k=flow[rule]
                hidden=1 in (k,n-k) or not k
                low,high=limits(n,a,b,k)
                rows.append(dict(project=key,reader=original["reader"],rule=rule,n=n,kept=k,removed=n-k,
                    added=a,lost=b,lower=None if hidden else low,upper=None if hidden else high,
                    guaranteed=None if hidden else int(low>0),withheld=int(hidden)))
    assert len(rows)==8
    return rows


def guard(tables):
    assert set(tables)=={"reload","paths","bounds"}
    assert [r["source"] for r in tables["paths"]]==list(EXPECTED)
    assert [r["source"] for r in tables["reload"]]==list(PARTS)
    for r in tables["reload"]:
        assert int(r["same_fields"])==int(r["checks"])
    for r in tables["paths"]:
        f,n,txt,extra=EXPECTED[r["source"]]
        assert (int(r["followups"]),int(r["first_retained"]),int(r["text_stratum"]),int(r["extra_nominations"]))==(f,n,txt,extra)
        assert f==n+int(r["tool_absent"])+int(r["first_excluded"])
        assert 0<=int(r["strict"])<=int(r["unique"])<=n
    for r in tables["bounds"]:
        k=int(r["kept"])
        if k<2 or int(r["removed"])==1:
            assert int(r["withheld"])==1 and all(r[z] in (None,"") for z in ("lower","upper","guaranteed"))
        else:
            assert int(r["withheld"])==0 and int(r["lower"])<=int(r["upper"])
    for values in tables.values():
        for row in values:
            assert all(v is None or isinstance(v,int) or
                isinstance(v,str) and (v in (*PARTS,"unique","strict","q1","phi","") or v.lstrip("-").isdigit())
                for v in row.values())


def verify_source(cache):
    global STAGE
    from sources import P
    stage("private workspace")
    assert cache.is_dir()
    where=(HERE/P).resolve(strict=True)
    assert where.parent==HERE and where.name=="private"
    with tempfile.TemporaryDirectory(dir=where,prefix="branch-replay-") as name:
        stage("temporary reconstruction")
        root=Path(name).resolve(strict=True)
        assert root.parent==where and root.name.startswith("branch-replay-")
        with chdir(root),redirect_stdout(io.StringIO()):
            files=reconstruct(cache)
            results=[audit(cache,key) for key in EXPECTED]
            stage("count bounds")
            t=dict(reload=files,paths=results,bounds=bounds(results))
            guard(t)
    return t


def run():
    if not __debug__ or Path.cwd().resolve()!=HERE:
        raise SystemExit("Use the repository root and enable assertions.")
    cli=argparse.ArgumentParser(description=__doc__)
    job=cli.add_mutually_exclusive_group(required=True)
    job.add_argument("--verify-source",action="store_true")
    job.add_argument("--offline",action="store_true")
    cli.add_argument("--cache",type=Path,default=HERE/"private")
    opts=cli.parse_args()
    if opts.verify_source:
        t=verify_source(opts.cache.resolve(strict=True))
        stage("safe aggregate ledger")
        encoded=json.dumps(t,indent=1)+"\n"
        if SUMMARY.exists():
            assert json.loads(SUMMARY.read_text(encoding="utf8"))==t
        else:
            SUMMARY.write_text(encoded,encoding="utf8",newline="\n")
    else:
        t=json.loads(SUMMARY.read_text(encoding="utf8"))
        assert t["bounds"]==bounds(t["paths"])
    guard(t)
    stage("summary export")
    for k,values in t.items():
        with (HERE/"results"/("branch_"+k+".csv")).open("w",encoding="utf8",newline="") as out:
            w=csv.DictWriter(out,fieldnames=list(values[0]),lineterminator="\n")
            w.writeheader()
            w.writerows(values)
    print("Checked reconstruction, branch counts and aggregate contrast bounds.")


if __name__=="__main__":
    try:
        run()
    except Exception as err:
        # Never print a parsed record, assertion value or system path.
        import traceback
        locations=traceback.extract_tb(err.__traceback__)
        code=[x.lineno for x in locations if Path(x.filename).name=="replay_branches.py"]
        raise SystemExit(f"Stopped at {STAGE}, {type(err).__name__}, lines {code}") from None
