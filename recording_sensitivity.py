"""Protocol 24B. Contrast stored index adjacency with parent reachability."""
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime
import json
from pathlib import Path
import sys

import recording as base
from recording_sources import RELEASES, checked, decode, raw
from sources import load, save

ROOT = base.ROOT
INDEXES = ("parent","branch","parentId","parentUuid","parent_id","branchId","parentIndex")
EXTRA = {
    "index": ("files envelopes absent_envelope bad_id bad_turns empty_turns non_object integer_errors "
              "first_zero first_one first_other same_index nonascending contiguous_offset contiguous_origin "
              "increasing_gaps adjacent_steps positive_gaps repeated_steps inversions steps min_missing "
              "unique_array branch_free increasing_complete increasing_unmarked"),
    "syntax": ("files delivered_lines valid_objects nonobjects syntax_errors decode_errors recursion_errors "
               "invalid_end invalid_interior invalid_files single_object single_array other_stream"),
    "graph": ("files invalid_files attempted accepted missing_field no_id_message repeated_id session_error "
              "missing_parent cycle_or_disconnected nodes roots edges later_parent comparable time_negative "
              "time_equal time_later time_absent late_comparable late_negative trimmed"),
}
COUNTS = ("structural_files files_with_followups files_with_call files_with_unique ordinary_user followups "
          "first_assignment next_user boundary fork end first_call first_batch first_no_unique_id first_unique "
          "calls results linked_results calls_with_link extra_links forks")
FRAME = {"tracebench":("runs",),"echo":("ancestry","pruned")}


def projection(rows, nodes, a, fields, target):
    a["files"] += 1
    if not rows or len(rows)!=1 or not isinstance(rows[0].get("sessionDetail"),dict):
        a["absent_envelope"] += 1
        return
    body = rows[0]["sessionDetail"]
    turns = body.get("turns")
    if not base.ident(body.get("id")):
        a["bad_id"] += 1
        return
    if not isinstance(turns,list):
        a["bad_turns"] += 1
        return
    if not turns:
        a["empty_turns"] += 1
        return
    if not all(isinstance(x,dict) for x in turns):
        a["non_object"] += 1
        return
    a["envelopes"] += 1
    vals = [z.get("index") for z in turns]
    previous = set()
    previous_ids = set()
    for z in [body,*turns]:
        for k in INDEXES:
            if k not in z:
                continue
            val = z[k]
            f = fields[k]
            f["envelope" if z is body else "turns"] += 1
            if val is None:
                f["null"] += 1
            elif type(val) is int:
                f["integer"] += 1
                if k=="parentIndex":
                    f["prior_index"] += val in previous
                    f["adjacent_index"] += type(z.get("index")) is int and val==z["index"]-1
            elif isinstance(val,str):
                f["string"] += 1
                if k in ("parent","parent_id","parentUuid","parentId"):
                    f["prior_identifier"] += val in previous_ids
            else:
                f["other"] += 1
        if z is not body:
            if type(z.get("index")) is int:
                previous.add(z["index"])
            for key in ("id","uuid"):
                if base.ident(z.get(key)):
                    previous_ids.add(z[key])
    free = not base.branch(body) and not any(map(base.branch,turns))
    a["branch_free"] += free
    if not all(type(v) is int for v in vals):
        a["integer_errors"] += 1
        return
    a["first_zero" if vals[0]==0 else "first_one" if vals[0]==1 else "first_other"] += 1
    unique = len(set(vals))==len(vals)
    a["unique_array"] += unique
    steps = [y-x for x,y in zip(vals,vals[1:])]
    for d in steps:
        a["steps"] += 1
        label = "positive_gaps" if d>1 else "adjacent_steps" if d==1 else "repeated_steps" if d==0 else "inversions"
        a[label] += 1
        a["min_missing"] += max(0,d-1)
    if any(d<0 for d in steps):
        a["nonascending"] += 1
        return
    if not unique:
        a["same_index"] += 1
        return
    contiguous = all(d==1 for d in steps)
    a["increasing_complete"] += 1
    a["contiguous_origin" if contiguous and vals[0] in (0,1) else
      "contiguous_offset" if contiguous else "increasing_gaps"] += 1
    if not free:
        return
    a["increasing_unmarked"] += 1
    local = Counter()
    framed = []
    for i,row in enumerate(turns):
        node = base.Node(i, i-1 if i and steps[i-1]==1 else None, *base.classify(row,"tracebench",local))
        assert node.kind == nodes[i].kind and node.calls == nodes[i].calls
        framed.append(node)
    base.resolve(framed,True,local)
    target.update(local)


def syntax(data,rows,s):
    s["files"] += 1
    s["invalid_files"] += rows is None
    try:
        whole = json.loads(data)
        s["single_array" if isinstance(whole,list) else "single_object" if isinstance(whole,dict) else "other_stream"] += 1
        del whole
    except (ValueError,RecursionError):
        s["other_stream"] += 1
    lines = [line for line in data.splitlines() if line.strip()]
    for i,line in enumerate(lines):
        s["delivered_lines"] += 1
        try:
            if isinstance(json.loads(line),dict):
                s["valid_objects"] += 1
                continue
            s["nonobjects"] += 1
        except UnicodeError:
            s["decode_errors"] += 1
        except json.JSONDecodeError:
            s["syntax_errors"] += 1
        except RecursionError:
            s["recursion_errors"] += 1
        s["invalid_end" if i==len(lines)-1 else "invalid_interior"] += 1


def clock(a,b,late,s):
    s["edges"] += 1
    s["later_parent"] += late
    try:
        t = (datetime.fromisoformat(b["timestamp"])-datetime.fromisoformat(a["timestamp"])).total_seconds()
    except (KeyError,ValueError,TypeError,OverflowError):
        s["time_absent"] += 1
        return
    s["comparable"] += 1
    s["time_equal" if t==0 else "time_negative" if t<0 else "time_later"] += 1
    if late:
        s["late_comparable"] += 1
        s["late_negative"] += t<0


def graph(rows, g, target):
    g["files"] += 1
    if rows is None:
        g["invalid_files"] += 1
        return
    g["attempted"] += 1
    states = [(i,x) for i,x in enumerate(rows) if base.ident(x.get("uuid"))]
    g["nodes"] += len(states)
    lookup = {x["uuid"]:i for i,x in states}
    sid = {base.ident(x.get("sessionId")) for _,x in states}
    flags = {
        "no_id_message":any("message" in x and not base.ident(x.get("uuid")) for x in rows),
        "session_error":len(sid)!=1 or None in sid,
        "repeated_id":len(lookup)!=len(states),
        "missing_field":any("parentUuid" not in x for _,x in states),
        "missing_parent":any(x.get("parentUuid") is not None and base.ident(x.get("parentUuid")) not in lookup
                             for _,x in states)
    }
    g.update(flags)
    if any(flags.values()):
        return
    todo = deque()
    children = defaultdict(list)
    for i,x in states:
        if x["parentUuid"] is None:
            todo.append(i)
            g["roots"] += 1
        else:
            j = lookup[x["parentUuid"]]
            children[j].append(i)
            clock(rows[j],x,j>i,g)
    ordered = []
    while todo:
        v = todo.popleft()
        ordered.append(v)
        todo.extend(children[v])
    if len(ordered)!=len(states):
        g["cycle_or_disconnected"] += 1
        return
    g["accepted"] += 1
    nodes = []
    pos = {}
    temp = Counter()
    for i in ordered:
        x = rows[i]
        j = len(nodes)
        parent = None if x["parentUuid"] is None else pos[lookup[x["parentUuid"]]]
        nodes.append(base.Node(j,parent,*base.classify(x,"echo",temp)))
        pos[i] = j
    base.resolve(nodes,True,temp)
    target["ancestry"].update(temp)
    keep = {v.pos for v in nodes if v.kind!="pass"}
    for v in reversed(nodes):
        if v.pos in keep and v.parent is not None:
            keep.add(v.parent)
    remap, new = {}, []
    clean = Counter()
    for v in nodes:
        if v.pos in keep:
            j = len(new)
            parent = None if v.parent is None else remap[v.parent]
            x = rows[ordered[v.pos]]
            new.append(base.Node(j,parent,*base.classify(x,"echo",clean)))
            remap[v.pos]=j
        else:
            assert v.kind=="pass" and not v.calls and not v.results
    g["trimmed"] += len(nodes)-len(new)
    base.resolve(new,True,clean)
    for k in ("calls","results","linked_results","ordinary_user","roles","calls_with_link"):
        assert temp[k]==clean[k]
    target["pruned"].update(clean)


def measure(job):
    name, meta = job
    data = raw(meta)
    rows = decode(data)
    s = Counter(files=1,bytes=len(data))
    a = defaultdict(Counter)
    ids, nodes = [], []
    if rows is None:
        s["malformed"] += 1
    else:
        s["records"] += len(rows)
        nodes, ids, ok = (base.native if name=="echo" else base.projected)(rows,s)
        s["nonunique_files"] = int(len(ids)!=1)
        base.resolve(nodes,ok,s)
    if name=="echo":
        syntax(data,rows,a["syntax"])
        graph(rows,a["graph"],a)
    else:
        projection(rows,nodes,a["index"],a,a["runs"])
    return s, ids, a


def transform(name,a):
    def take(key,fields):
        return {k:int(a[key][k]) for k in fields.split()}
    out = defaultdict(list)
    keys = ["syntax","graph"] if name=="echo" else ["index"]
    for key in keys:
        out[key].append(dict(sample=name,**take(key,EXTRA[key])))
    if name=="tracebench":
        for k in INDEXES:
            out["fields"].append(dict(field=k,**take(k, "envelope turns integer string null other prior_index "
                                                      "adjacent_index prior_identifier")))
    for k in FRAME[name]:
        out["alternatives"].append(dict(sample=name,method=k,**take(k,COUNTS)))
    return out


def compare():
    strict = {}
    tables = defaultdict(list)
    for name in RELEASES:
        files = checked(name)
        jobs = [(name,m) for _,m in files]
        seen = set()
        allstats = Counter()
        a = defaultdict(Counter)
        with ThreadPoolExecutor(3 if name=="tracebench" else 1) as pool:
            for s,ids,rows in pool.map(measure,jobs):
                observed = base.combine(name,ids,s,seen)
                assert not observed["duplicate_envelope"]
                allstats.update(observed)
                for key,z in rows.items():
                    a[key].update(z)
                if allstats["files"]%60==0 or allstats["files"]==len(files):
                    print("Files checked",name,allstats["files"],len(files),flush=True)
        base.check(name,allstats)
        strict[name] = allstats
        for table,rows in transform(name,a).items():
            tables[table].extend(rows)
    base.verify_source(strict)
    print("Reproduced original recording counters.",flush=True)
    return dict(tables)


def test(tables):
    a = tables["index"][0]
    assert sum(a[k] for k in ("absent_envelope","bad_id","bad_turns","empty_turns","non_object","envelopes"))==a["files"]
    assert sum(a[k] for k in ("same_index","nonascending","integer_errors","increasing_complete"))==a["envelopes"]
    assert a["increasing_complete"]==sum(a[k] for k in ("contiguous_offset","contiguous_origin","increasing_gaps"))
    assert a["steps"]==sum(a[k] for k in ("inversions","repeated_steps","adjacent_steps","positive_gaps"))
    g = tables["graph"][0]
    assert g["time_absent"]+g["comparable"]==g["edges"]
    assert g["time_equal"]+g["time_later"]+g["time_negative"]==g["comparable"]
    assert g["late_negative"]<=g["late_comparable"]<=g["later_parent"]<=g["edges"]
    e = tables["syntax"][0]
    assert e["valid_objects"]+e["invalid_interior"]+e["invalid_end"]==e["delivered_lines"]
    assert sum(e[k] for k in ("valid_objects","nonobjects","syntax_errors","decode_errors","recursion_errors"))==e["delivered_lines"]
    for r in tables["alternatives"]:
        assert r["followups"]==sum(r[k] for k in ("first_call","boundary","next_user","fork","end"))
        assert r["first_assignment"]+r["followups"]==r["ordinary_user"]
        assert r["first_unique"]+r["first_no_unique_id"]==r["first_call"]
    for r in tables["fields"]:
        assert r["envelope"]+r["turns"]==sum(r[k] for k in ("integer","string","null","other"))


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    if sys.argv[1:] not in ([],["--compute"],["--verify-source"]):
        raise SystemExit("Run --compute, --verify-source or omit the flag for local rebuilding.")
    path = ROOT/"sensitivity.json"
    if len(sys.argv)>1:
        tables = compare()
        test(tables)
        if sys.argv[1]=="--compute":
            ROOT.mkdir(exist_ok=True,parents=True)
            if path.exists():
                assert load(path)==tables
            save(path,tables)
    else:
        tables=load(path)
        test(tables)
    for key,data in tables.items():
        target=Path("results")/("recoding_"+key+".csv")
        if sys.argv[1:]==["--verify-source"]:
            with target.open(encoding="utf-8-sig",newline="") as f:
                assert list(csv.DictReader(f))==[{k:str(x) for k,x in r.items()} for r in data]
        else:
            with target.open("w",newline="",encoding="utf8") as f:
                w=csv.DictWriter(f,fieldnames=data[0],lineterminator="\n")
                w.writeheader()
                w.writerows(data)
    print("Alternative decoders verified",len(tables))
