"""Study 59. Use an adjacent future slot only after reproducing the original prefix.

The reader never sees the future. Retain only opaque references and categorical
measurements in the private cache. Use the published counts without any model.
"""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import random
import re
import sys

import pyarrow.parquet as pq

from events import sensitive,automation,code
from freeze import verify
from matched_chat import identify,stable,earlier
from monitor import pick,bm25
from ranges import Remote
from sources import P,check,load
import direction_score as direction
from wildchat import directive,word,ban,FIELDS

ROOT=P/"next_request.json"
TASKS=("direction","other")
SLOTS=("ended","withheld","same","opposite","nonmatch")
PAPERS=("strong","remaining","other")
KEYS="id group task strong robust slot changed response movement whitespace selected tied zero".split()
FLAGS="robust changed tied zero".split()
OUT=Path("results")


def ok(turn,role):
    if not turn or turn.get("role")!=role or turn["redacted"] or turn["toxic"]:
        return False
    s=turn.get("content")
    return bool(isinstance(s,str) and s.strip() and len(s)<=5000 and
                len(re.findall("[a-zA-Z]",s))>=.5*len(s) and
                not (automation.search(s) or sensitive.search(s) or code.search(s) or ban.search(s)))


def prior(prefix,k,g,j,r,task):
    """Domain check on earlier outcomes. This function cannot receive any later message."""
    assert len(prefix)==r["pos"]+2
    result=direction.candidate(prefix,k,g,j,Counter())
    if result is None:
        raise ValueError("Recheck original observation")
    measured,pair=result
    i=r["pos"]
    assert pair==[prefix[i-2]["content"],prefix[i]["content"]]
    a,b=(len(prefix[h]["content"].split()) for h in (i-1,i+1))
    if task=="other":
        measured.update(kind="direction",ws_prev=a,ws_next=b,
                        small_first=len(pair[0].split())<=8,small_last=len(pair[1].split())<=8)
    assert json.loads(json.dumps(measured))==r
    assert r["mode"]==directive(pair[1]) and directive(pair[0]) is None
    good=5*b<=4*a if r["mode"]=="shorter" else 5*b>=6*a
    return pair,b,good


def compare(previous,n,mode):
    assert mode in ("shorter","longer") and n>=1 and previous>=1
    if previous==n:
        return "flat"
    return "new" if (n<previous)==(mode=="shorter") else "against"


def observe(row,k,g,j,task,r):
    i=r["pos"]+2
    pair,b,good=prior(row[:i],k,g,j,r,task)
    x=dict(id=r["id"],group=r["cluster"],task=task,strong=r["strict"],robust=bool(good and r["strict"]),
           slot="ended",changed=False,response="none",movement=None,whitespace=None,
           selected=None,tied=False,zero=False)
    if len(row)==i:
        return x
    x["slot"]="withheld"
    if not ok(row[i],"user"):
        return x
    text=row[i]["content"]
    mode=directive(text)
    if not mode:
        x["slot"]="nonmatch"
        return x
    x["slot"]="same" if mode==r["mode"] else "opposite"
    x["changed"]=" ".join(text.casefold().split())!=" ".join(pair[-1].casefold().split())
    x["response"]="missing"
    if len(row)==i+1:
        return x
    x["response"]="withheld"
    if not ok(row[i+1],"assistant"):
        return x
    reply=row[i+1]["content"]
    count=len(word.findall(reply))
    if count<1:
        return x
    views,diag=pick(pair+[text],reply)
    values=bm25(pair+[text],reply)
    idx=views["bm1"][0]
    assert max(range(3),key=lambda j:(values[j],j))==idx and views["latest"]==[2]
    assert not diag["zero"] or (diag["tied"] and idx==2)
    x.update(response="observed",movement=compare(r["next"],count,mode),
             whitespace=compare(b,len(reply.split()),mode),
             selected=("context","older","latest")[idx],tied=diag["tied"],zero=diag["zero"])
    return x


def reader(job):
    k,file,groups,n_groups=job
    source=Remote(file)
    p=pq.ParquetFile(source,pre_buffer=False)
    assert p.num_row_groups==n_groups
    observations=[]
    for g,pairs in sorted(groups.items()):
        frame=p.read_row_group(g,columns=FIELDS,use_threads=False)
        assert set(frame.schema.field("conversation").type.value_type.names)=={"role","content","redacted","toxic"}
        assert frame.num_rows==p.metadata.row_group(g).num_rows and pairs
        for task,r in pairs:
            j=r["row"]
            # At most two additional slots. Neither is ever passed to the original parser.
            row=frame.column("conversation")[j].as_py()[:r["pos"]+4]
            observations.append(observe(row,k,g,j,task,r))
            del row
        del frame
    return observations,len(groups)


def acquire():
    source=check("wc")
    saved,lookup=identify()
    assert set(source)==set(saved)
    jobs=[]
    for k,s in sorted(lookup.items()):
        wanted={g:[(t,r) for t,r in z if t in TASKS] for g,z in s.items()}
        wanted={g:z for g,z in wanted.items() if z}
        if wanted:
            jobs.append((k,source[k],wanted,saved[k]["n_groups"]))
    seen=0
    observed=[]
    with ThreadPoolExecutor(3) as pool:
        for records,n in pool.map(reader,jobs):
            observed.extend(records)
            seen+=n
            print("Verified prefix groups",seen,flush=True)
    assert seen==len({r["group"] for r in observed})
    assert source==check("wc")
    selected=sorted(observed,key=lambda x:(x["task"],x["id"]))
    validate(selected)
    stable(ROOT,selected)


def validate(values):
    original=earlier()
    index={r["id"]:(t,r) for t in TASKS for r in original[t]}
    assert len(values)==len(index)==184 and {r["id"] for r in values}==set(index)
    for r in values:
        task,initial=index[r["id"]]
        assert list(r)==KEYS and task==r["task"] and r["group"]==initial["cluster"]
        assert r["strong"]==initial["strict"] and (not r["robust"] or r["strong"])
        assert all(type(r[k]) is bool for k in FLAGS+["strong"])
        assert r["slot"] in SLOTS and r["response"] in ("observed","missing","withheld","none")
        if r["slot"] in ("same","opposite"):
            assert r["response"]!="none" and (r["slot"]!="opposite" or r["changed"])
        else:
            assert r["response"]=="none" and not r["changed"]
        if r["response"]=="observed":
            assert r["selected"] in ("context","older","latest")
            assert all(r[k] in ("new","flat","against") for k in ("movement","whitespace"))
            assert not r["zero"] or (r["tied"] and r["selected"]=="latest")
        else:
            assert r["selected"]==r["movement"]==r["whitespace"]==None and not r["tied"] and not r["zero"]
    assert sum(x["strong"] for x in values if x["task"]=="direction")==151


def count_groups(rows):
    return len({r["group"] for r in rows})


def flow(name,rows):
    freq=Counter(r["slot"] for r in rows)
    same=[x for x in rows if x["slot"]=="same"]
    robust=[x for x in same if x["robust"] and x["changed"]]
    n=len(rows)
    g=count_groups(rows)
    slots=n-freq["ended"]
    readable=slots-freq['withheld']
    base=dict(panel=name,n=n,groups=g)
    margin=dict(ended=freq["ended"],unreadable=freq["withheld"],available=readable)
    details=dict(same=len(same),opposite=freq['opposite'],nonmatch=freq["nonmatch"],upper=len(same)+freq["withheld"],
                 same_groups=count_groups(same),robust_changed=len(robust),robust_groups=count_groups(robust))
    hide=n<10 or g<5
    if hide:
        margin=dict.fromkeys(margin)
    if hide or readable==1:
        details=dict.fromkeys(details)
    return dict(**base,**margin,**details,masked=int(hide or readable==1))


def interval(selected):
    signed=defaultdict(list)
    for r in selected:
        signed[r["group"]].append({"new":1,"flat":0,"against":-1}[r["movement"]])
    pairs=[(sum(signed[k]),len(signed[k])) for k in sorted(signed)]
    rng=random.Random(2106)
    dist=[]
    for _ in range(24000):
        a=b=0
        for _ in pairs:
            x,y=rng.choice(pairs)
            a+=x
            b+=y
        dist.append(a/b)
    dist.sort()
    return format(dist[599],".10f"),format(dist[23399],".10f")

def outcomes(task,direction,rows):
    candidates=[x for x in rows if x['task']==task and x['slot']==direction]
    selected=[x for x in candidates if x["response"]=="observed"]
    n=len(selected)
    g=count_groups(selected)
    base=dict(frame=task,request=direction,opportunities=len(candidates))
    flow=dict(missing=sum(x["response"]=="missing" for x in candidates),
              screened=sum(x["response"]=="withheld" for x in candidates),n=n,groups=g)
    toward=sum(x["movement"]=="new" for x in selected)
    against=sum(x["movement"]=="against" for x in selected)
    target=Counter(x["selected"] for x in selected)
    result=dict(toward=toward,flat=n-toward-against,against=against,
                disagreement=sum(x["movement"]!=x["whitespace"] for x in selected),
                latest=target['latest'],older=target['older'],context=target['context'],
                same_direction=target['latest']+(target['older'] if direction=="same" else 0),
                ties=sum(x["tied"] for x in selected),no_match=sum(x["zero"] for x in selected))
    low=high=None
    if direction=="opposite" and min(toward,against)>=10 and g>=5:
        low,high=interval(selected)
    hide=n<10 or g<5
    if hide:
        result=dict.fromkeys(result)
    return dict(**base,**flow,**result,low=low,high=high,masked=int(hide))


def guard(t):
    assert set(t)=={"flow","outcomes"} and len(t["flow"])==3 and len(t["outcomes"])==4
    assert [r["panel"] for r in t["flow"]]==list(PAPERS)
    assert [r["n"] for r in t["flow"]]==[151,11,22]
    for r in t["flow"]:
        assert 0<r["groups"]<=r["n"]
        if r["masked"]:
            assert all(r[k] is None for k in "same opposite nonmatch upper same_groups robust_changed robust_groups".split())
            continue
        assert r["n"]>=10 and r["groups"]>=5 and r["available"]!=1
        assert r["n"]==r["ended"]+r["unreadable"]+r["available"]
        assert r["available"]==r["same"]+r["opposite"]+r["nonmatch"]
        assert r["upper"]==r["same"]+r["unreadable"]<=r["n"]-r["ended"]
        assert 0<=r["robust_groups"]<=r["same_groups"]<=r["groups"]
        assert r["robust_groups"]<=r["robust_changed"]<=r["same"] and r["same_groups"]<=r["same"]
    for r in t["outcomes"]:
        assert r["frame"] in TASKS and r["request"] in ("same","opposite")
        assert r["opportunities"]==r["missing"]+r["screened"]+r["n"]
        assert r["groups"]<=r["n"] and r["masked"]==int(r["n"]<10 or r["groups"]<5)
        if r["masked"]:
            assert all(v is None for k,v in r.items() if k not in
                       ("frame","request","opportunities","missing","screened","n","groups","masked"))
            continue
        assert r["n"]==r["toward"]+r["against"]+r["flat"]==r["latest"]+r["older"]+r["context"]
        assert r["same_direction"]==r["latest"]+(r["older"] if r["request"]=="same" else 0)
        assert 0<=r["no_match"]<=r["ties"]<=r["n"] and r["no_match"]<=r["latest"]
        assert (r["low"] is not None)==(r["high"] is not None)==(
            r["request"]=="opposite" and min(r["toward"],r["against"])>=10)
    # A public parent count must never supply a complementary hidden user message.
    for source in TASKS:
        sub=t["flow"][:2] if source=="direction" else t["flow"][2:]
        if any(r["masked"] for r in sub):
            raise ValueError("Protect hidden flow outcomes by withholding their parent before release")
        for k in ("same","opposite"):
            child,=[r for r in t["outcomes"] if r["frame"]==source and r["request"]==k]
            assert sum(r[k] for r in sub)==child["opportunities"]


def run(check_only=False):
    selected=load(ROOT)
    validate(selected)
    groups=dict(strong=[],remaining=[],other=[])
    for x in selected:
        label="other" if x["task"]=="other" else "strong" if x["strong"] else "remaining"
        groups[label].append(x)
    output=dict(flow=[flow(label,groups[label]) for label in PAPERS],
                outcomes=[outcomes(t,d,selected) for t in TASKS for d in ("same","opposite")])
    guard(output)
    OUT.mkdir(exist_ok=True)
    for key,rows in output.items():
        dest=OUT/("next_request_"+key+".csv")
        if check_only:
            with dest.open(encoding="utf-8-sig",newline="") as f:
                assert list(csv.DictReader(f))==[{k:'' if v is None else str(v) for k,v in r.items()} for r in rows]
        else:
            with dest.open('w',encoding="utf8",newline="") as f:
                w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
                w.writeheader()
                w.writerows(rows)
    print("Verified prefix measurements and adjacent slot accounting.")


if __name__=="__main__":
    if not __debug__ or sys.argv[1:] not in ([],["--acquire"],["--verify-source"]):
        raise SystemExit("Use --acquire to measure, --verify-source to compare, or no arguments to rebuild offline")
    verify()
    if len(sys.argv)>1:
        acquire()
    run(sys.argv[1:]==["--verify-source"])
