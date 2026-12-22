"""Protocols 54 and 54A. Check future context across individual review items.

The public report contains structural counts. All evidence, keys, dependency
relations and human decisions stay on the reviewing machine.
"""
from collections import defaultdict
import csv
import itertools
from pathlib import Path

from events import ancestry,history
from sources import P,load,save,uid
from transition_audit import prepare,encode
from transition_sources import OUT,PROJECTS,FRAMES

PAGE=P/"chronology_tool.html"
INDEX=OUT/"chronology.json"


def descendants(source):
    graph={key:set() for key in source}
    clusters={}
    for project in PROJECTS:
        group=load(P/(project+"_groups.json"))
        index={e["id"]:e for e in load(P/(project+"_events.json"))}
        cases={k:r for k,r in source.items() if r["project"]==project}
        for k,r in cases.items():
            clusters[k]=group[r["sid"]]
            assert [t["id"] for t in history(index,index[r["action"]])]==r["history"]
            prior={t["id"] for t in ancestry(index,index[r["history"][-1]]) if t["kind"]=="tool"}
            graph[k]={key for key,a in cases.items() if a["action"] in prior}
        # A second test walks forward in parent-first order, excluding the
        # current proposal and only considering ancestors of the last user.
        actions={r["action"]:k for k,r in cases.items()}
        targets={r["history"][-1]:k for k,r in cases.items()}
        assert len(targets)==len(actions)==len(cases)
        seen={}
        for t in index.values():
            path=seen[t["parent"]] if t["parent"] else frozenset()
            if t["id"] in targets:
                assert graph[targets[t["id"]]]==path
            if t["id"] in actions:
                path=path|{actions[t["id"]]}
            seen[t["id"]]=path
    assert clusters.keys()==source.keys()
    for later,previous in graph.items():
        r=source[later]
        for key in previous:
            other=source[key]
            assert r["project"]==other["project"] and clusters[key]==clusters[later]
            assert len(other["history"])<len(r["history"])
            assert other["history"]==r["history"][:len(other["history"])]
    return graph,clusters


def ordered(ids,source,clusters):
    rank={k:i for i,k in enumerate(ids)}
    groups=defaultdict(list)
    for k in ids:
        groups[clusters[k]].append(k)
    for items in groups.values():
        items.sort(key=lambda k:(len(source[k]["history"]),rank[k]))
    result=[]
    for p in range(max(map(len,groups.values()))):
        current=sorted((items[p] for items in groups.values() if len(items)>p),key=rank.get)
        result.extend(current)
        if p==0:
            assert len(current)==23==len({clusters[k] for k in current})
    assert len(result)==len(ids)==len(set(result))
    return result


def count_pairs(mapping,clusters,graph,shuffle,order):
    output=[]
    for name in FRAMES:
        keys={k for k,r in mapping.items() if r["source"]==name}
        pairs=list(itertools.permutations(keys,2))
        def prefix(a,b):
            x,y=mapping[a]["history"],mapping[b]["history"]
            return len(x)<len(y) and x==y[:len(x)]
        exposure=[(a,b) for a,b in pairs if a in graph[b]]
        before=[a for a,b in exposure if shuffle.index(a)>shuffle.index(b)]
        after=[a for a,b in exposure if order.index(a)>order.index(b)]
        assert not after
        shared=sum(mapping[a]["sid"]==mapping[b]["sid"] for a,b in pairs)
        matched=sum(clusters[a]==clusters[b] for a,b in pairs)
        prefixes=sum(prefix(a,b) for a,b in pairs)
        assert len(exposure)<=prefixes<=shared//2<=matched//2
        output.append(dict(frame=name,n=len(keys),sessions=len({mapping[k]["sid"] for k in keys}),
            groups=len({clusters[k] for k in keys}),ordered_pairs=len(pairs),same_group=matched,
            same_session=shared,prefix=prefixes,earlier_action=len(exposure),
            earlier_items=len({a for a,b in exposure}),shuffled_inversions=len(before),
            shuffled_items=len(set(before)),revised_inversions=len(after),revised_items=len(set(after))))
    return output


def build():
    original,manifest=prepare()
    rows=manifest["packets"]["transition"]["records"]
    old={r["id"]:r for r in original["records"]}
    assert rows.keys()==old.keys()
    shuffled=list(old)
    requires,groups=descendants(rows)
    order=ordered(shuffled,rows,groups)
    counts=count_pairs(rows,groups,requires,shuffled,order)
    rank={key:i for i,key in enumerate(order)}
    previous=[sorted(rank[j] for j in requires[i]) for i in order]
    assert all(all(j<i for j in need) for i,need in enumerate(previous))
    # Privacy exclusion by shared historical message ID or identical message.
    # A privacy exclusion affects summary eligibility, never a fabricated rating.
    overlaps=[]
    for i in order:
        ident=set(rows[i]["history"])
        text=set(old[i]["history"])
        overlaps.append([rank[j] for j in order if ident.intersection(rows[j]["history"]) or
                         text.intersection(old[j]["history"])])
    assert all(i in group and set(previous[i])<=set(group) and
               all(i in overlaps[j] for j in group) for i,group in enumerate(overlaps))
    # Every earlier required record has a user history prefix. If a privacy
    # exclusion also covers it, it must cover every such descendant.
    assert all(set(overlaps[j])<=set(overlaps[i]) for i,need in enumerate(previous) for j in need)
    packet=dict(original,records=[old[i] for i in order],requires=previous,overlaps=overlaps)
    packet["manifest"]=uid("54a",packet)
    local=dict(manifest=packet["manifest"],records=rows,keys=order,requires=previous,overlaps=overlaps)
    return packet,local,counts


def main():
    if not __debug__:
        raise RuntimeError("Enable structural checks")
    packet,local,counts=build()
    target=Path("results")/"census_context.csv"
    with target.open("w",encoding="utf8",newline="") as stream:
        output=csv.DictWriter(stream,fieldnames=list(counts[0]),lineterminator="\n")
        output.writeheader()
        output.writerows(counts)
    html=encode(packet).replace("private-transition-","private-chronology-")
    hook=Path("chronology.js").read_text(encoding="utf-8-sig")
    marker="if(records.length){"
    assert html.count(marker)==1
    html=html.replace(marker,hook+"\n"+marker)
    if INDEX.exists() and load(INDEX)!=local:
        raise ValueError("Different blind census order")
    if PAGE.exists() and PAGE.read_text(encoding="utf-8-sig")!=html:
        raise ValueError("Existing chronological page differs")
    if not INDEX.exists():
        save(INDEX,local)
    if not PAGE.exists():
        PAGE.write_text(html,encoding="utf8",newline="\n")
    print("Chronological census verified. No human exports opened.")


if __name__=="__main__":
    main()
