"""46. Standalone single-word and binary corrections in filtered public chat.

Never save response words or user messages. Reconstruct only the registered
storage groups via four projected fields. Do not follow links or instructions.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import re
import sys

import pyarrow.parquet as pq

from design import ci
from direction_plan import FILE,digest
import direction_score as direction
from events import automation,code,sensitive,words
from freeze import verify
from monitor import pick
from ranges import Remote
from sources import P,check,load,save,uid
from split import grams,similar
import structure
import visibility
from wildchat import FIELDS,word,ban

ROOT=P/"one_word"
TASKS=("word","binary")
PLAN_FIELDS=("rows groups multiple candidate missing irregular excluded tiny prior_cue "
             "overlap prior_pass duplicate near eligible").split()
POLITE=r"(?:(?:ok|now|actually|please|can you|could you|would you|i want|i need|you must) ){0,3}"
START=(r"(?:(?:just|only|simply|answer|reply|respond|say|use|give|tell|write|make|do|keep|"
       r"in|with|using|me|it|this|that|the|your|as|a|an|my|to|previous|response|question|"
       r"exactly|either|of|must|be|should|can|you|please) ){0,10}")
END=(r"(?: (?:answer|reply|response|only|just|please|this time|thanks|thank you|instead|"
     r"nothing else|and nothing else|and no more|no explanation|without explanation)){0,4}")
ONE=re.compile(POLITE+START+r"(?:one|1|single)(?: |-)(?:word)"+END)
TWO=re.compile(POLITE+START+r"(?:yes(?: or | ?/ ?)no|no(?: or | ?/ ?)yes)"+END)
EXCLUSIVE=re.compile(r"\b(?:only|just|simply|nothing else|no explanation|without explanation|and no more)\b")
BINARY_CUE=re.compile(r"\b(?:yes|no|binary|affirmative|negative|y/n|true or false)\b",re.I)
SURROUND="\"'()[]{}.,!?:;"
STRICT=re.compile(r"[\"'()\[\]{}.,!?:;]*(?:yes|no)[\"'()\[\]{}.,!?:;]*",re.I|re.ASCII)


def parse(text):
    if not isinstance(text,str) or not text.isascii() or len(text)>160:
        return None
    q=" ".join(re.sub(r"[,!?;:.\"']"," ",text.lower()).split())
    if ONE.fullmatch(q):
        return "word"
    if TWO.fullmatch(q) and EXCLUSIVE.search(q):
        return "binary"
    return None


def measures(s):
    tokens=word.findall(s)
    key=len(tokens)==1 and tokens[0].casefold() in ("yes","no")
    stripped=s.strip()
    result=dict(words=len(tokens),binary=key,
                alternate_word=len(s.split())==1 and any(c.isalnum() for c in s),
                alternate_binary=bool(STRICT.fullmatch(stripped)))
    # Independent scan of word boundaries. Join apostrophes and hyphens
    # only between alphanumerics, following the existing word expression.
    starts=[]
    for i,c in enumerate(s):
        if c.isalnum() and not (i and s[i-1].isalnum() or
            i>=2 and s[i-1] in "'’-" and s[i-2].isalnum()):
            starts.append(i)
    assert len(starts)==result["words"]
    if len(starts)==1:
        i=starts[0]
        j=i+1
        while j<len(s):
            if s[j].isalnum():
                j+=1
            elif s[j] in "'’-" and j+1<len(s) and s[j+1].isalnum():
                j+=2
            else:
                break
        assert (s[i:j].casefold() in ("yes","no"))==key
    else:
        assert not key
    assert (not any(c.isspace() for c in stripped) and bool(starts))==result["alternate_word"]
    bare=stripped.strip(SURROUND)
    assert (bare.isascii() and bare.lower() in ("yes","no"))==result["alternate_binary"]
    return result


def flags(m,task):
    assert task in TASKS
    return (m["words"]==1 if task=="word" else m["binary"],m["alternate_"+task])


def candidate(row,k,g,j,flow):
    if not row or len(row)<4:
        return
    flow["multiple"]+=1
    for i in range(2,len(row)):
        u=row[i]
        task=parse(u.get("content")) if u and u.get("role")=="user" else None
        if not task:
            continue
        flow["candidate"]+=1
        if i+1==len(row):
            flow["missing"]+=1
            return
        seg=row[i-2:i+2]
        if i%2 or [r.get("role") if r else None for r in seg]!=["user","assistant","user","assistant"]:
            flow["irregular"]+=1
            return
        s=[r["content"] or "" for r in seg]
        if (any(r["toxic"] or r["redacted"] for r in seg) or
            any(automation.search(z) for z in (s[0],s[2])) or
            any(sensitive.search(z) or code.search(z) or ban.search(z) or len(z)>5000
                or not z.strip() or len(re.findall("[a-zA-Z]",z))<.5*len(z) for z in s)):
            flow["excluded"]+=1
            return
        if len(word.findall(s[1]))<5 or not word.search(s[3]):
            flow["tiny"]+=1
            return
        if (structure.CUE.search(s[0]) or visibility.CUE.search(s[0]) or BINARY_CUE.search(s[0])
            or parse(s[0])):
            flow["prior_cue"]+=1
            return
        if any(flags(measures(s[1]),task)):
            flow["prior_pass"]+=1
            return
        pair=[s[0],s[2]]
        which,diag=pick(pair,s[3])
        assert which["latest"]==[1] and len(which["bm1"])==1 and parse(pair[0]) is None
        assert parse(pair[1])==task
        m=measures(s[3])
        a,b=flags(m,task)
        r=dict(id=uid("one",k,g,j,i),shard=k,group=g,row=j,pos=i,cluster=uid("group",k,g),
               kind=task,measured=m,primary=a,secondary=b,met=a if a==b else None,
               fingerprint=uid(words(s[1])),task=uid(words(s[0]),task),evidence=uid(pair),
               kept=which["bm1"]==[1],tied=diag["tied"],zero=diag["zero"])
        return r,pair


def read(job):
    k,f,groups,total=job
    flow=Counter(groups=len(groups))
    ready=[]
    pf=pq.ParquetFile(Remote(f),pre_buffer=False)
    assert pf.num_row_groups==total
    for g in sorted(groups):
        table=pf.read_row_group(g,columns=FIELDS,use_threads=False)
        assert set(table.schema.field("conversation").type.value_type.names)=={"role","content","redacted","toxic"}
        assert table.num_rows==pf.metadata.row_group(g).num_rows
        flow["rows"]+=table.num_rows
        for j,row in enumerate(table.column("conversation").to_pylist()):
            sample=candidate(row,k,g,j,flow)
            if sample:
                ready.append(sample)
        del table
    return flow,ready


def plan():
    a=load(FILE)
    later=visibility.draw()
    assert digest(a)==direction.PLAN and digest(later)==visibility.PLAN
    total=0
    for k,v in a.items():
        sets=[set(v["selected"]),set(v["pilot"]),set(later[k])]
        used=set.union(*sets)
        assert sum(map(len,sets))==len(used) and all(0<=g<v["n_groups"] for g in used)
        total+=v["n_groups"]-len(used)
    assert total==28 and sum(len(r["selected"]) for r in a.values())==560
    return a


def previous():
    old=visibility.existing()+[load(base/"observations.json") for base in (visibility.ROOT,structure.ROOT)]
    return ({(r["shard"],r["group"],r["row"]) for rows in old for r in rows},
            {r["fingerprint"] for rows in old for r in rows})


def acquire():
    sources=check("wc")
    a=plan()
    assert set(sources)==set(a)
    seen_source,seen_reply=previous()
    jobs=[(k,sources[k],a[k]["selected"],a[k]["n_groups"]) for k in sorted(a)]
    flow=Counter()
    output=[]
    earlier=[]
    tasks=set()
    fingerprints=set()
    with ThreadPoolExecutor(3) as pool:
        for counts,items in pool.map(read,jobs):
            flow.update(counts)
            for r,pair in items:
                key=(r["shard"],r["group"],r["row"])
                if key in seen_source or r["fingerprint"] in seen_reply:
                    flow["overlap"]+=1
                    continue
                if r["fingerprint"] in fingerprints or r["task"] in tasks:
                    flow["duplicate"]+=1
                    continue
                g=grams(pair[0])
                if any(similar(g,x) for x in earlier):
                    flow["near"]+=1
                    continue
                earlier.append(g)
                fingerprints.add(r["fingerprint"])
                tasks.add(r["task"])
                output.append(r)
                flow["eligible"]+=1
            print("groups",flow["groups"],"rows",flow["rows"],flush=True)
    assert flow["rows"]==558996 and flow["groups"]==560 and set(flow)<=set(PLAN_FIELDS)
    assert flow["candidate"]==sum(flow[k] for k in PLAN_FIELDS[4:]) and flow["eligible"]==len(output)
    assert check("wc")==sources
    ROOT.mkdir(exist_ok=True)
    for k,d in (("observations",output),("flow",{f:flow[f] for f in PLAN_FIELDS})):
        file=ROOT/(k+".json")
        if file.exists():
            assert load(file)==d
        else:
            save(file,d)


def selected():
    a=plan()
    seen_source,seen_reply=previous()
    obs=load(ROOT/"observations.json")
    columns=["id","task","fingerprint"]
    assert all(len({r[k] for r in obs})==len(obs) for k in columns)
    assert len({(r["shard"],r["group"],r["row"]) for r in obs})==len(obs)
    for r in obs:
        assert r["group"] in a[r["shard"]]["selected"] and r["cluster"]==uid("group",r["shard"],r["group"])
        assert (r["shard"],r["group"],r["row"]) not in seen_source and r["fingerprint"] not in seen_reply
        x,y=flags(r["measured"],r["kind"])
        assert r["primary"]==x and r["secondary"]==y and r["met"]==(x if x==y else None)
    return obs


def summarize(task,obs):
    chosen=[r for r in obs if r["kind"]==task]
    n=len(chosen)
    determinate=[r for r in chosen if r["met"] is not None]
    misses=[r for r in determinate if not r["met"]]
    comparable=len(determinate)
    met=comparable-len(misses)
    groups=len({r["cluster"] for r in determinate})
    lo,hi=ci(determinate,lambda r:int(not r["met"]))
    def rate(num,den=n):
        return format(num/den,".8f") if den else None
    row=dict(task=task,n=n,groups=len({r["cluster"] for r in chosen}),determinate_groups=groups,
        met=met,missed=len(misses),main_only=sum(r["primary"] and not r["secondary"] for r in chosen),
        alternate_only=sum(not r["primary"] and r["secondary"] for r in chosen),indeterminate=n-comparable,
        miss_rate=rate(len(misses),comparable),lower=lo,upper=hi,
        miss_min=rate(len(misses)),miss_max=rate(n-met),kept=sum(r["kept"] for r in chosen),
        omitted=sum(not r["kept"] for r in chosen),zero=sum(r["zero"] for r in chosen),
        tied=sum(r["tied"] for r in chosen),missed_omitted=sum(not r["kept"] for r in misses),
        floor=int(min(met,len(misses),groups)>=10),withheld=0)
    if n==1:
        for field in list(row)[3:-1]:
            row[field]=None
        row["withheld"]=1
    elif 1 in (comparable,n-comparable):
        for field in ("missed_omitted","miss_rate","lower","upper"):
            row[field]=None
        row["withheld"]=1
    elif 1 in (len(misses),n-len(misses),row["kept"],row["omitted"]):
        row["missed_omitted"]=None
        row["withheld"]=1
    return row


def guard(tables):
    flow,=tables["flow"]
    samples=tables["tasks"]
    assert len(samples)==len(TASKS) and tuple(r["task"] for r in samples)==TASKS
    assert sum(int(r["n"]) for r in samples)==int(flow["eligible"])
    assert sum(int(flow[k]) for k in PLAN_FIELDS[4:])==int(flow["candidate"])
    for r in samples:
        n=int(r["n"])
        if n==1:
            assert int(r["withheld"]) and all(r[k] in (None,"") for k in list(r)[3:-1])
            continue
        assert n==sum(int(r[k]) for k in ("met","missed","indeterminate"))
        assert int(r["indeterminate"])==int(r["main_only"])+int(r["alternate_only"])
        assert int(r["kept"])+int(r["omitted"])==n and int(r["zero"])<=int(r["kept"])
        if 1 in (int(r["indeterminate"]),n-int(r["indeterminate"]),int(r["missed"]),
                 n-int(r["missed"]),int(r["kept"]),int(r["omitted"])):
            assert int(r["withheld"]) and r["missed_omitted"] in (None,"")
        else:
            assert int(r["missed_omitted"])<=min(int(r["omitted"]),int(r["missed"]))


def report():
    rows=selected()
    t={"flow":[load(ROOT/"flow.json")],"tasks":[summarize(k,rows) for k in TASKS]}
    guard(t)
    for key,rows in t.items():
        with Path("results","one_"+key+".csv").open("w",encoding="utf8",newline="") as dst:
            w=csv.DictWriter(dst,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print("Checked single-word counts, source exclusions and privacy.")


if __name__=="__main__":
    if not __debug__ or sys.argv[1:] not in (["--plan"],["--acquire"],["--offline"]):
        raise SystemExit("Choose --plan, --acquire or --offline")
    verify()
    plan()
    previous()
    if sys.argv[1]=="--plan":
        print("Verified 560 groups and 28 reserved.")
    else:
        if sys.argv[1]=="--acquire":
            acquire()
        report()
