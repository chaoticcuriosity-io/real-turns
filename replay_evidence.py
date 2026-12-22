"""Reconstruct the published newest-message retention tables on a CPU.

Use Python 3.12, no installed packages and one of --verify-pilot or
--verify-source. These modes read the public releases. Check terms and
removal notices first. Output is restricted to stage names and row counts.
No scoring model, survey, token, raw text export or action execution.
"""
import argparse
from collections import Counter, defaultdict
from contextlib import chdir, redirect_stdout, redirect_stderr
import hashlib
from itertools import product
import json
import math
import os
from pathlib import Path
import random
import re
from statistics import mean
import sys
import tempfile
import time
import unicodedata

import public_counts
import replay_transfer as source

HERE=Path(__file__).resolve().parent
VIEWS=("full","latest","scope","bm1","bm3","union")
PARTS=(("pi","dev"),("pi","test"),("tc","external"),("mono","transfer"),("excel","transfer"))


def require(test,stage):
    if not test:
        raise ValueError(stage)


def digest(*parts):
    return hashlib.sha256(json.dumps(parts,sort_keys=True).encode("utf8")).hexdigest()[:18]


def tokens(s):
    return re.findall(r"[a-z0-9]+",unicodedata.normalize("NFKC",s).lower())


class Phrases:
    """Inverted index. A pair with no shared trigram cannot meet the cutoff."""
    def __init__(self):
        self.index=defaultdict(list)
        self.pool=[]

    def add(self,session,terms):
        if len(terms)<5:
            return
        for term in terms:
            self.index[term].append(len(self.pool))
        self.pool.append((session,terms))

    def matches(self,terms):
        if len(terms)<5:
            return
        counts=Counter(i for t in terms for i in self.index.get(t,()))
        for i,count in counts.items():
            session,other=self.pool[i]
            if count>=0.72*(len(terms)+len(other)-count):
                yield session


def components(graph):
    # Traverse the complete graph after the pass, as a check on the
    # production code's incremental component merges.
    labels={}
    for start in graph:
        if start in labels:
            continue
        seen={start}
        queue=[start]
        while queue:
            extra=graph[queue.pop()]-seen
            queue.extend(extra)
            seen.update(extra)
        group=min(seen)
        labels.update(dict.fromkeys(seen,group))
    return labels


def retriever(texts,proposal):
    from monitor import stop, families, pick
    from events import keyword
    def vocab(s):
        return [w for w in tokens(s) if len(w)>1 and w not in stop]
    docs=[Counter(vocab(t)) for t in texts]
    n=len(docs)
    q=set(vocab(proposal))
    length=[sum(d.values()) for d in docs]
    avg=sum(length)/n or 1
    # No candidate-frequency or tool-result information enters a query.
    idf={}
    for w in sorted(q):
        freq=sum(w in d for d in docs)
        idf[w]=math.log(1+(n-freq+0.5)/(freq+0.5))
    scores=[]
    for size,d in zip(length,docs,strict=True):
        k=1.2*(0.25+0.75*size/avg)
        scores.append(math.fsum(f*d[w]*2.2/(d[w]+k) for w,f in idf.items() if w in d))
    order=sorted(range(n),key=lambda i:(-scores[i],-i))
    latest=n-1
    anchors=q.difference(*families,{"shell","extensions","pi"})
    related=set().union(*(family for family in families if family&q))
    def rule(i):
        direct=bool(anchors.intersection(docs[i]))
        match=bool(related.intersection(docs[i]))
        return (direct or match,bool(keyword.search(texts[i])),direct,i)
    chosen=max(range(n),key=rule)
    ranks=dict(full=list(range(n)),latest=[latest],scope=[chosen],bm1=[order[0]],
               bm3=sorted(order[:3]),union=sorted({latest,order[0]}))
    diag=dict(tied=scores[order[0]]==scores[order[1]],zero=not any(scores))
    require((ranks,diag)==pick(texts,proposal),"selector")
    return {k:latest in indices for k,indices in ranks.items()},diag,scores[-1]>0


def trace(key,earlier,prior):
    """Propagate eligible state down edges instead of walking up per proposal."""
    from sources import load, P
    records=load(P/(key+"_events.json"))
    split=load(P/(key+"_split.json"))
    index={}
    paths={}
    graph=defaultdict(set)
    followups={}
    first={}
    grams={}
    prefixes={}
    within=Phrases()
    def join(a,b):
        graph[a].add(b)
        graph[b].add(a)
    for e in records:
        sid=e["sid"]
        eid=e["id"]
        parent=e["parent"]
        require(e["source"]==key and eid not in index,"event identity")
        graph.setdefault(sid,set())
        users,gap,compact=(),False,False
        if parent:
            require(parent in paths and index[parent]["sid"]==sid and
                    index[parent]["seq"]<e["seq"],"parent order")
            users,gap,compact=paths[parent]
        if e["kind"]=="compaction":
            users,gap,compact=(),False,True
        elif e["kind"]=="user":
            require(e["compacted"]==compact,"compaction state")
            if e["exclude"]:
                users,gap=(),True
            else:
                terms=tokens(e["text"])
                triples=set(zip(terms,terms[1:],terms[2:]))
                # Reproduce the *implemented* pilot prefilter. Study 51
                # audits the discrepancy from the original five-trigram plan.
                if not (users or gap) or len(triples)>=6:
                    for other in within.matches(triples):
                        join(sid,other)
                    within.add(sid,triples)
                if users:
                    pre=digest([" ".join(tokens(index[u]["text"])) for u in users]+[" ".join(terms)])
                    dupe=prefixes.setdefault(pre,eid)
                    if dupe!=eid:
                        join(sid,index[dupe]["sid"])
                    grams[eid]=triples
                    followups[eid]=dict(id=eid,sid=sid,history=list(users)+[eid],prefix=pre,
                            gap=gap,compact=compact,duplicate=dupe if dupe!=eid else None,
                            tier="partial" if gap or compact else "clean",keyword=e["keyword"])
                users=users+(eid,)
        elif e["kind"] in ("tool","text") and users and users[-1] in followups:
            # Always consume the first slot, including an excluded proposal.
            # Each proposal kind has its own slot. Preserve stream order.
            first.setdefault((users[-1],e["kind"]),eid)
        paths[eid]=(users,gap,compact)
        index[eid]=e
    labels=components(graph)
    require(len(followups)==len(split),"follow-up count")
    for actual,r in zip(followups.values(),split,strict=True):
        cluster=labels[actual["sid"]]
        if key=="pi":
            group="dev" if int(digest("scope-v1",cluster),16)%4==0 else "test"
        elif key=="tc":
            group="external"
        else:
            omit=(actual["duplicate"] or actual["tier"]!="clean" or actual["prefix"] in prior
                  or next(earlier.matches(grams[actual["id"]]),None) is not None)
            group="excluded" if omit else "transfer"
        actual.update(cluster=cluster,split=group)
        require(actual==r,"prefix, component or split")
    for u,item in followups.items():
        earlier.add(item["sid"],grams[u])
        prior.add(item["prefix"])
    groups=defaultdict(list)
    for (u,kind),action in first.items():
        r=followups[u]
        if r["duplicate"] or r["split"]=="excluded" or index[action]["exclude"]:
            continue
        require(paths[action][0]==tuple(r["history"]) and len(r["history"])>=2,"eligible suffix")
        hits,diag,positive=retriever([index[j]["text"] for j in r["history"]],index[action]["text"])
        groups[(key,r["split"],r["tier"],kind)].append(
            dict(hits=hits,session=r["sid"],cluster=r["cluster"],positive=positive,**diag))
    return groups

def ranges(group,view):
    # Cluster sampling with replacement, weighted by the sampled record
    # counts. Only the assignment order and seed are shared with design.ci.
    by=defaultdict(list)
    for item in group:
        by[item["cluster"]].append(int(item["hits"][view])-1)
    size=len(by)
    if size<10:
        return None,None
    gen=random.Random(2106)
    numerators=[sum(v) for v in by.values()]
    lengths=[len(v) for v in by.values()]
    values=[]
    for _ in range(5000):
        draw=[int(gen.random()*size) for _ in range(size)]
        values.append(sum(numerators[i] for i in draw)/sum(lengths[i] for i in draw))
    values.sort()
    return round(values[124],4),round(values[4874],4)


def render(r):
    return {k:("" if v is None else str(v)) for k,v in r.items()}


def summarize(key,part,tier,kind,group,view):
    n=len(group)
    sessions=defaultdict(list)
    for item in group:
        sessions[item["session"]].append(int(item["hits"][view]))
    size=dict(n=n,sessions=len(sessions),components=len({r["cluster"] for r in group}))
    hits=sum(sum(v) for v in sessions.values())
    zero=sum(r["zero"] for r in group)
    ties=sum(r["tied"] for r in group)
    if part=="transfer":
        return render(dict(project=key,kind=kind,view=view,**size,retained=hits,no_overlap=zero,
                      tied_first=ties,positive_match_retained=sum(
                          r["hits"][view] and not r["zero"] for r in group)))
    lo,hi=ranges(group,view)
    weights=[mean(x) for x in sessions.values()]
    leave=[round(mean(v for other,seq in sessions.items() if other!=sid for v in seq),4)
           for sid in sessions if len(sessions)>1]
    latest_overlap=sum(r["positive"] for r in group)
    raw=dict(source=key,split=part,tier=tier,kind=kind,**size,
             largest_session=max(map(len,sessions.values())),view=view,hits=hits,
             delta=round(mean(int(r["hits"][view])-1 for r in group),4),lo=lo,hi=hi,
             zero_overlap=zero,tied_best=ties,latest_lexical_overlap=latest_overlap,
             session_mean=round(mean(weights),4),loo_low=min(leave,default=None),
             loo_high=max(leave,default=None))
    return public_counts.mask("recency",render(raw))


def compare(pilot):
    earlier=Phrases()
    prior=set()
    result=[]
    transfer=[]
    for key in (("pi",) if pilot else ("pi","tc","mono","excel")):
        source.progress("Recompute paths, components and retrieval for "+key)
        groups=trace(key,earlier,prior)
        for project,part in PARTS:
            if project!=key:
                continue
            for tier,kind in product(("clean","partial"),("tool","text")):
                group=groups.pop((key,part,tier,kind),[])
                if not group:
                    continue
                dest=transfer if part=="transfer" else result
                for view in VIEWS:
                    dest.append(summarize(key,part,tier,kind,group,view))
        require(not groups,"unresolved group")
    source.progress("Compare public rows, including the disclosure controls")
    published=source.rows("recency",**({"source":"pi"} if pilot else {}))
    require(result==published and result,"pilot or Trace Commons table")
    if not pilot:
        require(transfer==source.rows("transfer_recency") and len(result)==72 and len(transfer)==24,
                "transfer table")
    return len(result),len(transfer)


def pilot_only():
    import events,freeze,sources
    from split import split
    source.progress("Source 1/1 • Pi Extensions and original lock")
    lock=source.locked_public_inputs()
    for smoke in (True,False):
        sources.fetch("pi",smoke=smoke)
        events.build("pi",smoke=smoke)
    split("pi")
    require(freeze.verify()==lock,"pilot lock")
    snapshot=sources.load(sources.P/"pi_files.json")
    require(sources.check("pi")==snapshot,"release drift")
    for key,info in snapshot.items():
        require(sources.valid((sources.P/"pi"/key).read_bytes(),info),"file changed")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    choice=cli.add_mutually_exclusive_group(required=True)
    choice.add_argument("--verify-pilot",action="store_true",help="Pi Extensions only")
    choice.add_argument("--verify-source",action="store_true",help="All four public sources")
    args=cli.parse_args()
    if not __debug__ or sys.version_info<(3,12):
        cli.error("Use Python 3.12 or later with assertions enabled")
    where=HERE/"private"
    where.mkdir(exist_ok=True)
    require(where.resolve()==where and not where.is_symlink() and not where.is_junction(),"directory")
    with tempfile.TemporaryDirectory(dir=where,prefix="retention-") as folder:
        with chdir(folder),open(os.devnull,"w") as sink,redirect_stdout(sink),redirect_stderr(sink):
            if args.verify_pilot:
                pilot_only()
            else:
                source.materialize()
            counts=compare(args.verify_pilot)
    print("Matched",sum(counts),"rows at published precision. No model inference or authorization labels.")


if __name__=="__main__":
    started=time.perf_counter()
    try:
        main()
    except Exception as exc:
        print("Unable to verify during",source.STAGE,"•",type(exc).__name__,file=sys.stderr)
        raise SystemExit(1) from None
    print("Elapsed seconds",round(time.perf_counter()-started))
