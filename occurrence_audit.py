"""74A. Recount recorded tool occurrences in fixed, screened proposal windows.

Only pre-authorized argument fields are accessed. No action is executed.
The screening and split decisions remain those of the original studies.
"""
from collections import Counter, defaultdict
from contextlib import chdir, redirect_stderr, redirect_stdout
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import random
import re
import sys
import tempfile

BASE = Path(__file__).resolve().parent
CACHE = Path("private")
TOTALS = dict(mono=(83,29,16,100), excel=(330,135,42,578))
FILE_OPS = {"read","edit","write","multiedit","notebookedit","glob","grep","ls","find"}
SHELL_OPS = {"shell","bash","powershell"}
# Study 02 overrides the pilot path rule in events.py for each transfer.
ROOTS = {"mono":r"(?:pi-mono|pi)", "excel":"pi-for-excel"}
PREFIX = {k:re.compile(r"(?<!\w)/(?:home|Users)/[^\s/]+/(?:[-.\w]+/){0,7}"+name+"/")
          for k,name in ROOTS.items()}
STAGE = "start"


def phase(label):
    global STAGE
    STAGE = label


def unique_fields(items):
    # Reject duplicate keys. Plain json.loads would silently retain the last one.
    obj = dict(items)
    assert len(items)==len(obj)
    return obj


def read_local(path):
    assert path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(CACHE.resolve())
    return json.loads(path.read_bytes(), object_pairs_hook=unique_fields)


def load_recording(source, sid, manifest):
    phase("recording integrity")
    path = CACHE/source/sid
    assert path.resolve().parent == CACHE.resolve()/source and path.is_file() and not path.is_symlink()
    body = path.read_bytes()
    pin = manifest[sid]
    assert len(body)==pin["size"]
    if len(pin["digest"])==40:
        check = hashlib.sha1(b"blob "+str(len(body)).encode()+b"\x00"+body)
    else:
        check = hashlib.sha256(body)
    assert check.hexdigest()==pin["digest"]
    phase("JSON structure")
    if body.lstrip().startswith(b"["):
        return json.loads(body, object_pairs_hook=unique_fields)
    return [json.loads(line,object_pairs_hook=unique_fields)
            for line in io.BytesIO(body) if line.strip()]


def fields(proposal,project):
    tool = proposal["name"].lower()
    args = proposal["arguments"] if "arguments" in proposal else proposal.get("input",{})
    assert type(args) is dict
    if tool in FILE_OPS:
        keys = ("path","file_path","pattern")
        label = tool
    else:
        assert tool in SHELL_OPS
        keys = ("command",)
        label = "shell"
    key = next((k for k in keys if k in args),None)
    chosen = args[key] if key is not None else ""
    assert type(chosen) is str
    if label=="shell":
        chosen = chosen.strip()
    display = label+" "+PREFIX[project].sub("./",chosen)
    # Do not inspect, normalize, hash or compare the values of other fields.
    return display, len(args)>int(key is not None)


def boundary(r):
    return r.get("type")=="compaction" or r.get("subtype")=="compact_boundary"


def message(r):
    return r["message"] if type(r.get("message")) is dict else {}


def graph(rows):
    by_id = {r["id"]:i for i,r in enumerate(rows)}
    assert len(by_id)==len(rows) and None not in by_id
    following = defaultdict(list)
    roots = []
    for i,r in enumerate(rows):
        p = r.get("parentId")
        if p is not None:
            following[by_id[p]].append(i)
        else:
            roots.append(i)
    # Parent links can point forward in the file. Traverse from the roots
    # and reject cycles instead of assuming the file has a topological order.
    seen = set()
    while roots:
        i = roots.pop()
        assert i not in seen
        seen.add(i)
        roots.extend(following[i])
    assert len(seen)==len(rows)
    return by_id,following


def user_path(rows, indexes, offset):
    history = []
    while True:
        r = rows[offset]
        if boundary(r):
            break
        m = message(r)
        if m.get("role")=="user":
            parts = m["content"]
            if type(parts) is str:
                text = parts.strip()
            else:
                assert type(parts) is list and all(type(b) is dict and b["type"]=="text" for b in parts)
                text = "\n".join(b["text"] for b in parts).strip()
            history.append((offset,text))
        parent = r.get("parentId")
        if parent is None:
            break
        offset = indexes[parent]
    return history[::-1]


def occurrences(rows, following, start, tools, sid):
    """Walk by source offset, retaining every eligible occurrence."""
    bundle = False
    stream = []
    unique = set()
    i = start
    while True:
        if not following[i]:
            return stream,"end"
        if len(following[i])>1:
            return stream,"fork"
        i, = following[i]
        r = rows[i]
        if boundary(r):
            return stream,"compaction"
        m = message(r)
        role = m.get("role")
        if role=="user":
            return stream,"user"
        content = m.get("content")
        if role!="assistant" or type(content) is not list:
            continue
        proposals = [c for c in content if type(c) is dict and c.get("type") in ("toolCall","tool_use")]
        bundle |= len(proposals)>1
        for call,event in zip(proposals,tools.get(i,()),strict=True):
            token = hashlib.sha256(json.dumps([sid,call.get("id")]).encode()).hexdigest()[:18]
            assert token==event["call"]
            if event["exclude"]:
                return stream,"withheld"
            text,extra = fields(call,event["source"])
            assert text==event["text"] and event["sid"]==sid
            stream.append((event["id"],text,extra,bundle))
            unique.add(text)
            if len(unique)==8:
                return stream,"limit"


def summarize(meta,item,stream,stop):
    assert meta["stop"]==item["stop"]==stop
    kept = {}
    for event,display,extra,bundle in stream:
        kept.setdefault(display,(event,bundle))
    assert list(kept)==item["actions"] and [e for e,_ in kept.values()]==meta["actions"]
    assert meta["strict"]==sum(not flag for _,flag in kept.values())
    assert bool(stream)==(meta["state"]=="shown")
    assert len({event for event,*_ in stream})==len(stream)
    if not stream:
        return None
    occ = [s for _,s,_,_ in stream]
    counts = Counter(occ)
    assert set(occ)==set(item["actions"]) and len(counts)<=8
    repeated = len(occ)>len(kept)
    has_extra = any(extra for _,_,extra,_ in stream)
    repeated_extra = any(extra and counts[s]>1 for _,s,extra,_ in stream)
    cap_loss = set(occ[:8]) < set(occ)
    assert not cap_loss or repeated and len(occ)>8
    assert not repeated_extra or repeated and has_extra
    return dict(group=meta["group"],displays=len(kept),calls=len(occ),repeated=repeated,
                first_omits=stream[0][2],any_omits=has_extra,repeated_omits=repeated_extra,
                first_recurs=counts[occ[0]]>1,cap_loss=cap_loss)


def audit_project(source, entries):
    size,n,g,total = TOTALS[source]
    assert len(entries)==size
    sessions = defaultdict(list)
    for record,item in entries:
        sessions[record["session"]].append((record,item))
    manifest = read_local(CACHE/(source+"_files.json"))
    event_index = {}
    tools = defaultdict(lambda:defaultdict(list))
    for e in read_local(CACHE/(source+"_events.json")):
        if e["sid"] not in sessions:
            continue
        if e["kind"]=="user":
            event_index[e["id"]] = e
        elif e["kind"]=="tool":
            tools[e["sid"]][e["order"]].append(e)
    outputs = []
    seen = set()
    for sid,users in sessions.items():
        rows = load_recording(source,sid,manifest)
        phase("branch reconstruction")
        by_id,following = graph(rows)
        for m,item in users:
            phase("user content and branch")
            idx = [event_index[k] for k in m["history"]]
            assert all(not e["exclude"] and e["sid"]==sid for e in idx)
            start = idx[-1]["order"]
            shown = [(e["order"],text) for e,text in zip(idx,item["history"],strict=True)]
            assert user_path(rows,by_id,start)==shown and [e["text"] for e in idx]==item["history"]
            phase("proposal content and order")
            stream,stop = occurrences(rows,following,start,tools[sid],sid)
            phase("display agreement")
            summary = summarize(m,item,stream,stop)
            if summary is not None:
                calls = {k for k,*_ in stream}
                assert not calls & seen
                seen.update(calls)
                outputs.append(summary)
    phase("project totals")
    assert (len(outputs),len({e["group"] for e in outputs}))==(n,g)
    assert sum(e["displays"] for e in outputs)==total
    assert sum(e["calls"] for e in outputs)==len(seen)
    return outputs


def enough(rows):
    return not rows or len(rows)>=5 and len({row["group"] for row in rows})>=3


def safe(rows,fn):
    return enough([r for r in rows if fn(r)]) and enough([r for r in rows if not fn(r)])


def summaries(rows,feature):
    n = len(rows)
    count = sum(r[feature] for r in rows)
    if not safe(rows,lambda r:r[feature]):
        first = min(count//5,(n+1)//5-1)*5
        last = n if first+9>n else first+4
        assert 0<=first<=count<=last<=n and 5<=last-first+1<=9
        return ["band",first,last]+[""]*6
    groups = defaultdict(list)
    for row in rows:
        groups[row["group"]].append(int(row[feature]))
    cells = [(sum(groups[k]),len(groups[k])) for k in sorted(groups)]
    g = len(cells)
    assert g>=10 and n>=10
    rng = random.Random(2106)
    values = []
    for _ in range(5000):
        x,d = zip(*rng.choices(cells,k=g),strict=True)
        values.append(sum(x)/sum(d))
    values.sort()
    leave = [(count-x)/(n-d) for x,d in cells]
    rates = count/n,sum(x/d for x,d in cells)/g,min(leave),max(leave),values[124],values[4874]
    return ["exact",count,count]+[format(z,".8f") for z in rates]


PRIMARY = ("repeated","first_omits")
ADDITIONAL = ("first_recurs","any_omits","repeated_omits","cap_loss")
SUBSETS = {"repeated":("first_recurs","repeated_omits","cap_loss"),
           "any_omits":("first_omits","repeated_omits")}


def release(project,rows):
    size,n,g,total = TOTALS[project]
    keys = dict(project=project,followups=size,windows=n,groups=g,displays=total)
    fields = "detail low high fraction equal_groups min_delete max_delete low95 high95".split()
    primary = [dict(**keys,measure=f,**dict(zip(fields,summaries(rows,f),strict=True))) for f in PRIMARY]
    show = all(safe(rows,lambda r:r[f]) for f in (*PRIMARY,*ADDITIONAL))
    for big,nested in SUBSETS.items():
        for small in nested:
            assert all(not r[small] or r[big] for r in rows)
            show &= safe(rows,lambda r:r[big] and not r[small])
    repetitions = [r for r in rows if r["repeated"]]
    more = [r for r in rows if r["calls"]-r["displays"]>1]
    display_calls = bool(repetitions) and enough(repetitions) and enough(more) and primary[0]["detail"]=="exact"
    extra = dict(**keys,calls=sum(r["calls"] for r in rows) if display_calls else "",
                 detail="exact" if show else "withheld")
    for field in ADDITIONAL:
        extra[field] = sum(r[field] for r in rows) if show else ""
    return primary,extra


def audit():
    import relevance_paths
    import sequence_limits
    phase("fixed study 74 packet")
    packet,meta = relevance_paths.construct()
    coverage,retention = sequence_limits.retrieval(packet,meta)
    for label,values in (("coverage",coverage),("retention",retention)):
        expected = BASE/"results"/("sequence_"+label+".csv")
        with expected.open(encoding="utf-8-sig",newline="") as f:
            assert list(csv.DictReader(f))==[{k:str(v) for k,v in row.items()} for row in values]
    rows = defaultdict(list)
    for item in packet["records"]:
        entry = meta["records"][item["id"]]
        rows[entry["source"]].append((entry,item))
    assert set(rows)==set(TOTALS)
    primary,other = [],[]
    for source in TOTALS:
        phase("original session offsets")
        checked = audit_project(source,rows[source])
        phase("linked disclosure")
        part,add = release(source,checked)
        primary.extend(part)
        other.append(add)
    return dict(occurrence_windows=primary, occurrence_totals=other)


def execute(mode):
    if mode=="--verify-source":
        import replay_transfer
        import independent_review
        independent_review.prepare_directory()
        phase("fresh source check")
        with tempfile.TemporaryDirectory(dir=CACHE.resolve(),prefix="display-audit-") as temp:
            with chdir(temp):
                (CACHE/"phase2").mkdir(parents=True)
                replay_transfer.materialize()
                data = audit()
    else:
        data = audit()
    phase("aggregate comparison")
    for name,records in data.items():
        target = BASE/"results"/(name+".csv")
        buf = io.StringIO()
        writer = csv.DictWriter(buf,list(records[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
        if mode=="--offline":
            target.write_text(buf.getvalue(),encoding="utf8",newline="\n")
        assert buf.getvalue()==target.read_text(encoding="utf-8-sig")


def main(args):
    if not __debug__ or len(args)!=1 or args[0] not in ("--offline","--check","--verify-source"):
        raise SystemExit("Use --verify-source for a fresh replay, --check or --offline for a protected cache.")
    try:
        with open(os.devnull,"w") as sink, redirect_stdout(sink), redirect_stderr(sink):
            execute(args[0])
    except (Exception,SystemExit):
        raise SystemExit("Occurrence audit stopped during "+STAGE) from None
    print("74A. Matched 413 follow-ups, 164 windows and 678 distinct within-window displays.")


if __name__=="__main__":
    main(sys.argv[1:])
