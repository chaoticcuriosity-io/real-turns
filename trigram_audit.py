"""Audit the locked split against the written five-trigram rule, without resplitting.

Read only protected ledgers. Do not print text, identifiers, individual
decisions or components. The published transfer table supplies margins.
"""
from collections import Counter,defaultdict
import csv
from pathlib import Path
import re
import unicodedata

import events
from freeze import verify
from replay_branches import limits
from sources import P,load,uid
import split

PROJECTS=("pi","tc","mono","excel")
TOOL_SIZES={"pi":82,"mono":29,"excel":135}
TEST={"pi":"test","tc":"external","mono":"transfer","excel":"transfer"}


def label(least):
    return "dev" if int(uid("scope-v1",least),16)%4==0 else "test"


def lexical(s):
    w=re.findall(r"[a-z0-9]+",unicodedata.normalize("NFKC",s).lower())
    g=frozenset(tuple(w[j:j+3]) for j in range(len(w)-2))
    assert w==events.words(s) and g==split.grams(s)
    return " ".join(w),g


def previous(by_id,entry):
    trace=[]
    prior=entry
    while prior["parent"]:
        nxt=by_id[prior["parent"]]
        assert entry["sid"]==nxt["sid"] and nxt["seq"]<prior["seq"]
        if nxt["kind"]=="compaction":
            break
        if nxt["kind"]=="user":
            trace.append(nxt)
        prior=nxt
    return trace


def ordered(a,b):
    return (a,b) if a<b else (b,a)


def components(nodes,edges):
    """Check membership with both union-find and traversal."""
    roots={k:k for k in nodes}
    def root(k):
        while roots[k]!=k:
            k=roots[k]
        return k
    adj=defaultdict(set)
    for a,b in sorted(edges):
        assert a<b
        u,v=ordered(root(a),root(b))
        roots[v]=u
        adj[a].add(b)
        adj[b].add(a)
    out={k:root(k) for k in nodes}
    left=set(nodes)
    alt={}
    while left:
        head=min(left)
        front=[head]
        while front:
            current=front.pop()
            if current not in left:
                continue
            alt[current]=head
            left.remove(current)
            front.extend(adj[current]-alt.keys())
    assert out==alt
    return out


class Pool:
    def __init__(self):
        self.index=defaultdict(list)
        self.grams={}
        self.prefix=set()

    def matches(self,g):
        if len(g)<5:
            return
        matches=Counter(z for triple in g for z in self.index.get(triple,()))
        for key,n in matches.items():
            prev=self.grams[key]
            assert len(prev)>=5 and n>=1
            together=len(g)+len(prev)-n
            accept=25*n>=18*together
            assert accept==split.similar(g,prev)
            if accept:
                yield key

    def add(self,key,g):
        if len(g)<5:
            return
        assert key not in self.grams
        self.grams[key]=g
        for t in g:
            self.index[t].append(key)


def build(key,prior_follow,prior_all):
    entries=load(P/(key+"_events.json"))
    ledger=load(P/(key+"_split.json"))
    pool=Pool()
    by_id={e["id"]:e for e in entries}
    users={i:e for i,e in by_id.items() if e["kind"]=="user" and not e["exclude"]}
    assert len(by_id)==len(entries) and all(e["text"] and not events.reason(e["text"]) for e in users.values())
    tokens={i:lexical(e["text"]) for i,e in users.items()}
    sessions={e["sid"] for e in entries}
    assert len(ledger)==len({r["id"] for r in ledger})
    existing={r["id"]:r for r in ledger}
    seen={}
    prefix_edges=set()
    new_edges=set()
    old_edges=set()
    included=set()
    missing=set()
    anchors=0
    for key_id,e in users.items():
        history=previous(by_id,e)
        norm,g=tokens[key_id]
        sid=e["sid"]
        if not history:
            anchors+=1
        if not history or len(g)>=6:
            included.add(key_id)
        elif len(g)==5:
            missing.add(key_id)
        for prev in pool.matches(g):
            if users[prev]["sid"]==sid:
                continue
            edge=ordered(users[prev]["sid"],sid)
            new_edges.add(edge)
            if key_id in included and prev in included:
                old_edges.add(edge)
        pool.add(key_id,g)
        tail=[]
        for prior in history:
            if prior["exclude"]:
                break
            tail.append(prior["id"])
        if not tail:
            assert key_id not in existing
            continue
        path=tail[::-1]+[key_id]
        code=uid([tokens[j][0] for j in path])
        other=seen.get(code)
        if other:
            assert [tokens[j][0] for j in existing[other]["history"]]==[tokens[j][0] for j in path]
            if sid!=users[other]["sid"]:
                prefix_edges.add(ordered(sid,users[other]["sid"]))
        else:
            seen[code]=key_id
        r=existing[key_id]
        assert r["id"]==key_id and r["sid"]==sid and r["history"]==path
        assert r["prefix"]==code and r["duplicate"]==other
        assert r["gap"]==(len(tail)<len(history)) and r["compact"]==e["compacted"]
        assert r["tier"]==("partial" if r["gap"] or r["compact"] else "clean")
    assert set(existing)<=set(users)
    # Independent check of every extra eligible pair. Anything longer
    # than six distinct trigrams shares at most 5/7 with a set of five.
    add=set()
    for i in missing:
        g=tokens[i][1]
        for j,e in users.items():
            other=tokens[j][1]
            if e["sid"]!=users[i]["sid"] and 5<=len(other)<=6 and split.similar(g,other):
                add.add(ordered(e["sid"],users[i]["sid"]))
    assert new_edges==old_edges|add
    old=components(sessions,old_edges|prefix_edges)
    new=components(sessions,new_edges|prefix_edges)
    assert old==load(P/(key+"_groups.json"))
    assert all(r["cluster"]==old[r["sid"]] for r in ledger)
    assert len({(x,new[s]) for s,x in old.items()})==len(set(old.values()))
    parts=defaultdict(set)
    for s in sessions:
        parts[new[s]].add(old[s])
    merges={k for k,v in parts.items() if len(v)>1}
    altered={i for i in sessions if new[i] in merges}
    earlier={i for i,(w,g) in tokens.items() if any(True for _ in prior_all.matches(g))}
    direct={i for i in existing if any(True for _ in prior_follow.matches(tokens[i][1]))}
    same={r["id"] for r in ledger if r["prefix"] in prior_follow.prefix}
    for r in ledger:
        if key in ("mono","excel"):
            keep=not r["duplicate"] and r["id"] not in same|direct and r["tier"]=="clean"
            expected="transfer" if keep else "excluded"
        elif key=="tc":
            expected="external"
        else:
            expected=label(old[r["sid"]])
        assert r["split"]==expected
    # Every accepted prior message enters the broad search. Only original
    # split rows are used for the previously applied comparison.
    for i,(_,g) in tokens.items():
        prior_all.add((key,i),g)
        if i in existing:
            prior_follow.add((key,i),g)
            prior_follow.prefix.add(existing[i]["prefix"])
    contaminated={new[users[i]["sid"]] for i in earlier}
    touched={k for k in contaminated if k in parts}
    assert touched==contaminated
    graph=dict(source=key,sessions=len(sessions),users=len(users),openers=anchors,
        eligible=len(pool.grams),five=sum(len(g)==5 for _,g in tokens.values()),omitted=len(missing),
        old_links=len(old_edges),new_links=len(new_edges),added=len(new_edges-old_edges),
        prefix_links=len(prefix_edges),extra_edges=len(new_edges-old_edges-prefix_edges),
        old_groups=len(set(old.values())),new_groups=len(parts),old_largest=max(Counter(old.values()).values()),
        new_largest=max(Counter(new.values()).values()),merged=len(merges),affected=len(altered))
    return graph,ledger,old,new,altered,same,direct,earlier,touched

def rows_for(key,split_name,ledger):
    active=[r for r in ledger if r["split"]==split_name]
    unique=[r for r in active if not r["duplicate"]]
    clean=[r for r in unique if r["tier"]=="clean"]
    stored=load(P/f"{key}_{split_name}_neighbors.json")
    tools=[r for r in stored if r["tier"]=="clean" and r["kind"]=="tool"]
    keep={r["id"] for r in tools}
    assert len(keep)==len(tools)
    picked=[r for r in clean if r["id"] in keep]
    assert len(picked)==len(keep)
    fields=("sid","cluster","history","prefix")
    check={r["id"]:r for r in picked}
    assert all(check[r["id"]][k]==r[k] for k in fields for r in tools)
    if key in TOOL_SIZES and split_name==TEST[key]:
        assert len(picked)==TOOL_SIZES[key]
    return {"assigned":active,"unique":unique,"clean":clean,"tools":picked}


def measure(key,current,source):
    graph,ledger,old,new,altered,same,direct,earlier,touched=source
    parts=defaultdict(set)
    for r in ledger:
        if r["split"] in ("dev","test"):
            parts[new[r["sid"]]].add(r["split"])
    leaks={c for c,s in parts.items() if len(s)>1}
    frames=[]
    overlaps=[]
    for population,rows in rows_for(key,current,ledger).items():
        n=len(rows)
        sids=[r["sid"] for r in rows]
        codes={new[i] for i in sids}
        fields=dict(source=key,partition=current,population=population,n=n,sessions=len(set(sids)),
            old_groups=len({old[i] for i in sids}),new_groups=len(codes),
            affected=sum(i in altered for i in sids))
        if key=="pi":
            switch={i for i in sids if label(new[i])!=current}
            fields.update(mixed_groups=len(codes&leaks),mixed_rows=sum(new[i] in leaks for i in sids),
                reassigned=sum(i in switch for i in sids),
                same_unmixed=sum(i not in switch and new[i] not in leaks for i in sids))
        else:
            fields.update(mixed_groups=None,mixed_rows=None,reassigned=None,same_unmixed=None)
        frames.append(fields)
        if key in ("mono","excel") and population in ("clean","tools"):
            prefix=sum(r["id"] in same for r in rows)
            update=sum(r["id"] in direct for r in rows)
            assert not prefix and not update
            latest=sum(r["id"] in earlier for r in rows)
            any_message=sum(not earlier.isdisjoint(r["history"]) for r in rows)
            flagged=sum(new[i] in touched for i in sids)
            assert latest<=any_message<=flagged
            overlaps.append(dict(source=key,population=population,n=n,prefix=prefix,prior_update=update,
                prior_user=latest,history=any_message,component=flagged,groups=len(codes),
                removed_groups=len(touched&codes),remaining_groups=len(codes-touched),remaining=n-flagged))
    return frames,overlaps


def margins(overlaps):
    with Path("results","transfer_primary.csv").open(encoding="utf-8-sig",newline="") as f:
        known=list(csv.DictReader(f))
    out=[]
    for r in known:
        k=r["project"]
        s,=[z for z in overlaps if z["source"]==k and z["population"]=="tools"]
        n=s["n"]
        assert n==int(r["n"])
        keep=s["remaining"]
        added,lost=int(r["added"]),int(r["lost"])
        low,high=limits(n,added,lost,keep)
        hide=keep<2 or n-keep==1
        out.append(dict(project=k,reader=r["reader"],n=n,remaining=keep,removed=n-keep,
            lower=None if hide else low,upper=None if hide else high,
            positive=None if hide else int(low>0),withheld=int(hide)))
    return out


def guard(d):
    assert set(d)=={"graph","frames","overlap","bounds"}
    assert [len(d[k]) for k in ("graph","frames","overlap","bounds")]==[4,20,4,4]
    for r in d["graph"]:
        assert int(r["old_groups"])>=int(r["new_groups"])>=1
        assert int(r["omitted"])<=int(r["five"])
    for r in d["frames"]:
        assert 0<=int(r["new_groups"])<=int(r["old_groups"])<=int(r["sessions"])<=int(r["n"])
    for r in d["overlap"]:
        assert int(r["n"])==int(r["component"])+int(r["remaining"])
    for r in d["bounds"]:
        hide=int(r["remaining"])<2 or int(r["removed"])==1
        assert hide==bool(int(r["withheld"]))
        assert all((r[k] in ("",None))==hide for k in ("lower","upper","positive"))
    for rows in d.values():
        for r in rows:
            assert all(v in (*PROJECTS,"q1","phi","test","dev","transfer","external",
                       "assigned","unique","clean","tools",None,"") or str(v).lstrip("-").isdigit()
                       for v in r.values())


def main():
    verify()
    result=defaultdict(list)
    follow=Pool()
    all_users=Pool()
    for key in PROJECTS:
        state=build(key,follow,all_users)
        result["graph"].append(state[0])
        for part in (("dev","test") if key=="pi" else [TEST[key]]):
            frames,overlap=measure(key,part,state)
            result["frames"].extend(frames)
            result["overlap"].extend(overlap)
        print("Verified original components",key,flush=True)
    result["bounds"]=margins(result["overlap"])
    guard(result)
    for k,rows in result.items():
        with Path("results","trigram_"+k+".csv").open("w",encoding="utf8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    print("Compared component graphs and direct and history overlap across projects.")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Enable Python checks")
    try:
        main()
    except Exception as exc:
        import traceback
        at=[s.lineno for s in traceback.extract_tb(exc.__traceback__) if Path(s.filename).name=="trigram_audit.py"]
        raise SystemExit(f"Stopped at {at}, {type(exc).__name__}") from None
