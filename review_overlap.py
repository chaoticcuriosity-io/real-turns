"""Protocol 54B. Cross-packet exposure by historical keys, never by ratings.

Read only locally constructed input rosters. The generated index, links,
prerequisites, original messages and HTML pages must stay in private/.
"""
from collections import Counter,defaultdict
import base64
import csv
import itertools
import json
from pathlib import Path
import re
import sys

from events import ancestry,history,sensitive
from freeze import verify
from sources import load,P,save,uid
from supplement import PARTS
from transfer import PROJECTS,WORK
from transfer_audit import first_events,KINDS,REVIEW_VERSION,sample
from transition_audit import encode

EARLY=("transfer_tool","transfer_text","priority","addendum","evidence")
GUIDES=("review","transfer_review")
COMBINED=("union_tool","union_text")
FILES=dict(transfer_tool="audit_tool",transfer_text="audit_text",
           priority="priority_tool",addendum="addendum_tool",evidence="evidence_tool")
STEMS=("order","pairs","membership","walkthrough")
SUBJECTS=tuple(PARTS)+tuple((k,"transfer") for k in PROJECTS)


def filename(kind):
    return WORK/("union_"+kind+".json")


def local_page(stem,marker):
    raw=(P/(stem+".html")).read_text(encoding="utf-8-sig")
    m=re.search(r'const '+marker+r'="([a-zA-Z0-9+/=]+)";',raw)
    assert m and raw.count(m[0])==1
    return json.loads(base64.b64decode(m[1],validate=True))


def guides():
    # Only keys from the walkthrough pages. Recover event identities from
    # historical candidate rosters rather than inferring a match from words.
    available={k:[] for k in GUIDES}
    for project,part in SUBJECTS:
        who="transfer_review" if part=="transfer" else "review"
        for c in load(P/f"{project}_{part}_cases.json"):
            available[who].append((c["id"],c["history"],c["action"]))
        if who=="review":
            for c in load(P/f"{project}_{part}_neighbors.json"):
                key=uid("audit",c["id"],c["action"])
                available[who].append((key,c["history"],c["action"]))
    result={}
    for name in GUIDES:
        found={i:(h,a) for i,h,a in available[name]}
        ids={}
        for item in local_page(name,"data"):
            k=item["id"]
            h=[x["id"] for x in item["history"]]
            assert k not in ids and found[k][0]==h
            ids[k]=dict(history=h,action=found[k][1],state="shown")
        assert ids
        result[name]=ids
    return result


def index_all():
    events,clusters,project={},{},{}
    for name in dict.fromkeys(k for k,s in SUBJECTS):
        group=load(P/(name+"_groups.json"))
        for e in load(P/(name+"_events.json")):
            i=e["id"]
            assert i not in events
            events[i]=e
            project[i]=name
            if e["sid"] in group:
                clusters[i]=(name,group[e["sid"]])
    return events,clusters,project


def hypotheses():
    from evidence_audit import MANIFEST
    lists=load(WORK/"review_lists.json")
    evidence=load(MANIFEST)
    rosters={"transfer_"+kind:load(WORK/f"audit_{kind}.json") for kind in KINDS}
    rosters.update(lists["packets"])
    rosters.update(evidence["packets"])
    assert set(rosters)==set(EARLY)
    return rosters,lists,evidence


def visible(e):
    assert e["text"] and not e["exclude"] and not sensitive.search(e["text"])
    return e["text"]


def originals(events,clusters,projects):
    rosters,lists,evidence=hypotheses()
    next_action={}
    for name in PROJECTS:
        fragment={k:v for k,v in events.items() if projects[k]==name}
        data,_=sample(name)
        next_action.update({k:v["id"] for k,v in first_events(fragment,data).items()})
    # The 17 roster stores only the private neighbor key and history. The keys
    # below reproduce its exact join without inspecting any rankings.
    acts={}
    for name in PROJECTS:
        for c in load(P/(name+"_transfer_neighbors.json")):
            k=uid("neighbor",c["id"],c["action"])
            assert k not in acts or acts[k]==c["action"]
            acts[k]=c["action"]
    original={}
    for pack in EARLY:
        src=rosters[pack]
        payload=local_page(FILES[pack],"payload")
        kind="text" if pack=="transfer_text" else "tool"
        items=payload["records"]
        assert payload["kind"]==kind and payload["version"]==REVIEW_VERSION
        assert payload["manifest"]==src["manifest"] and len(items)==len(src["records"])
        if pack.startswith("transfer"):
            assert uid(REVIEW_VERSION,kind,items)==src["manifest"]
            assert items==sorted(items,key=lambda r:uid("blind-order",kind,r["id"]))
        else:
            assert uid(REVIEW_VERSION,pack,items)==src["manifest"]
            assert items==sorted(items,key=lambda r:uid("order-17",pack,r["id"]))
        rows={}
        for item in items:
            i=item["id"]
            r=src["records"][i]
            h=r["history"]
            u=h[-1]
            name=projects[u]
            if pack.startswith("transfer"):
                assert r["kind"]==kind and r["source"]==name and u==r["update"]
                a=r["action"]
            elif pack=="evidence":
                meta=evidence["meta"][r["item"]]
                assert meta["history"]==h and meta["source"]==name
                a=meta["action"]
            else:
                a=acts[r["item"]]
            if name in PROJECTS:
                assert a==next_action.get((u,kind))
            assert all(events[j]["kind"]=="user" and projects[j]==name for j in h)
            assert [z["id"] for z in history(events,events[u])]+[u]==h
            state="absent" if a is None else ("censored" if events[a]["exclude"] else "shown")
            assert state==r["state"]
            if a is not None:
                assert events[a]["kind"]==kind
                assert [z["id"] for z in history(events,events[a])]==h
            assert item==dict(id=i,history=[visible(events[j]) for j in h],state=state,
                    action=visible(events[a]) if state=="shown" else None)
            assert u in clusters and i not in rows
            rows[i]=dict(source=name,kind=kind,history=h,update=u,state=state,action=a)
        assert len(rows)==len({r["update"] for r in rows.values()})
        assert rows.keys()==src["records"].keys()
        original[pack]=rows
    def endings(p):
        return {r["update"] for r in original[p].values()}
    assert endings("transfer_tool")==endings("transfer_text")
    assert endings("addendum")==endings("priority")-endings("transfer_tool")
    assert len(lists["old"])==len(endings("priority")&endings("transfer_tool"))
    # Check the immediate proposal for pilot contributions, too.
    rest=[r for pack in original.values() for r in pack.values() if r["source"] not in PROJECTS]
    for name in {r["source"] for r in rest}:
        idx={k:v for k,v in events.items() if projects[k]==name}
        by_user={r["update"]:r for r in rest if r["source"]==name}
        selected=first_events(idx,by_user)
        assert all(selected[u,r["kind"]]["id"]==r["action"] for u,r in by_user.items())
    return original


def merge(original,kind):
    rows,links={},{}
    for pack in EARLY:
        if (pack=="transfer_text")!=(kind=="text"):
            continue
        links[pack]={}
        for i,r in original[pack].items():
            key=uid("54b",r["source"],r["update"],kind)
            if key in rows:
                assert rows[key]==r
            else:
                rows[key]=r
            assert key not in links[pack]
            links[pack][key]=i
        assert [rows[k] for k in links[pack]]==list(original[pack].values())
    assert len({r["update"] for r in rows.values()})==len(rows)
    return rows,links


def earlier(events,rosters):
    ids={row["history"][-1] for roster in rosters.values() for row in roster.values()}
    targets={r["action"] for roster in rosters.values() for r in roster.values() if r["state"]=="shown"}
    assert not ids&targets
    keep=ids|targets
    # First use ancestry. Independently propagate selected keys forward.
    prior={u:{e["id"] for e in ancestry(events,events[u]) if e["id"] in keep} for u in ids}
    paths={}
    for i,e in events.items():
        trail=paths[e["parent"]] if e["parent"] else frozenset()
        if i in ids:
            assert prior[i]==trail
        paths[i]=trail|{i} if i in keep else trail
    return prior


def first_pass(rows,clusters,previous):
    groups=defaultdict(list)
    def priority(k):
        return uid("54b-order",k)
    for k,row in rows.items():
        groups[clusters[row["update"]]].append(k)
    for members in groups.values():
        members.sort(key=lambda k:(len(rows[k]["history"]),priority(k)))
    order=[]
    for j in range(max(map(len,groups.values()))):
        order.extend(sorted((v[j] for v in groups.values() if len(v)>j),key=priority))
    assert len(order)==len(set(order))==len(rows)
    assert len({clusters[rows[k]["update"]] for k in order[:len(groups)]})==len(groups)
    rank={rows[k]["update"]:j for j,k in enumerate(order)}
    dependencies=[]
    for i,k in enumerate(order):
        u=rows[k]["update"]
        deps=sorted(rank[a] for a in previous[u] if a in rank)
        assert all(j<i for j in deps)
        for j in deps:
            other=rows[order[j]]
            assert clusters[u]==clusters[other["update"]]
            assert other["history"]==rows[k]["history"][:len(other["history"])]
        dependencies.append(deps)
    return order,dependencies


def context_count(pack,rows,clusters,prior):
    user=[]
    action=[]
    items=list(rows.values())
    for i,r in enumerate(items):
        for j,t in enumerate(items):
            if i==j:
                continue
            path=prior[t["update"]]
            if r["update"] in path:
                user.append((i,j))
            if r["state"]=="shown" and r["action"] in path:
                action.append((i,j))
                assert r["update"] in path
    out=dict(packet=pack,n=len(rows),groups=len({clusters[r["update"]] for r in items}),
        shown=sum(r["state"]=="shown" for r in items),censored=sum(r["state"]=="censored" for r in items),
        absent=sum(r["state"]=="absent" for r in items))
    for k,links in (("user",user),("proposal",action)):
        ordered=[(i,j) for i,j in links if i>j]
        out.update({k+"_pairs":len(links),k+"_earlier":len({i for i,j in links}),
                    k+"_later":len({j for i,j in links}),k+"_inversions":len(ordered),
                    k+"_affected":len({i for i,j in ordered})})
    return out


def pair_counts(a,b,rosters,prior):
    left,right=[list(rosters[t].values()) for t in (a,b)]
    def shared(group,field):
        vals=[r[field] for r in group if field!="action" or r["state"]=="shown"]
        return set(vals)
    end=lambda r:r["history"][-1]
    same_user=sum(end(r)==end(s) for r in left for s in right)
    same_action=len(shared(left,"action")&shared(right,"action"))
    def before(first,later):
        return sum(end(x) in prior[end(y)] for x in first for y in later)
    return dict(first=a,second=b,left=len(left),right=len(right),same_user=same_user,
                same_proposal=same_action,left_earlier=before(left,right),right_earlier=before(right,left))


def membership(name,rows,links):
    original=Counter(k for pack in links.values() for k in pack)
    assert rows.keys()==original.keys()
    # The addendum is a different route through 17, not a fourth endpoint.
    unique=Counter(k for tag,pack in links.items() if tag!="addendum" for k in pack)
    assert unique.keys()==original.keys() and max(unique.values())<=3
    counts=Counter(unique.values())
    return dict(packet=name,n=len(rows),packets=len(links),appearances=sum(original.values()),
        repeated=sum(original.values())-len(rows),without_addendum=sum(unique.values()),
        single=counts[1],double=counts[2],triple=counts[3],shared=counts[2]+counts[3])


def prepare(kind,rows,links,events,order,deps):
    current=[rows[k] for k in order]
    items=[dict(id=k,state=r["state"],history=[visible(events[u]) for u in r["history"]],
                action=visible(events[r["action"]]) if r["state"]=="shown" else None)
           for k,r in zip(order,current,strict=True)]
    # Any shared user message is enough to hide that item if an explicit
    # privacy exclusion is recorded. Keep dependencies and links local.
    places=defaultdict(set)
    for i,(r,obs) in enumerate(zip(current,items,strict=True)):
        for j,t in zip(r["history"],obs["history"],strict=True):
            places[("event",j)].add(i)
            places[("text",t)].add(i)
    overlaps=[{i} for i in range(len(items))]
    for group in places.values():
        for i in group:
            overlaps[i].update(group)
    for i,old in enumerate(deps):
        assert all(overlaps[j]<=overlaps[i] for j in old)
        assert all(i in overlaps[j] for j in overlaps[i])
        assert all(set(deps[j])<=set(old) for j in old)
    packet=dict(version=REVIEW_VERSION,kind=kind,records=items,requires=deps,
                overlaps=[sorted(g) for g in overlaps])
    packet["manifest"]=uid("54b-packet",packet)
    local=dict(manifest=packet["manifest"],records=rows,keys=order,requires=deps,
               overlaps=packet["overlaps"],links=links)
    return packet,local


def build():
    verify()
    events,clusters,projects=index_all()
    rosters=originals(events,clusters,projects)
    outcomes=guides()
    prior=earlier(events,{**rosters,**outcomes})
    tabs={stem:[] for stem in STEMS}
    packets={}
    for kind,name in zip(KINDS,COMBINED,strict=True):
        rows,links=merge(rosters,kind)
        order,deps=first_pass(rows,clusters,prior)
        rosters[name]={k:rows[k] for k in order}
        packets[kind]=prepare(kind,rows,links,events,order,deps)
        tabs["membership"].append(membership(name,rows,links))
    for name,rows in rosters.items():
        tabs["order"].append(context_count(name,rows,clusters,prior))
    for a,b in itertools.combinations(EARLY,2):
        tabs["pairs"].append(pair_counts(a,b,rosters,prior))
    tabs["pairs"].append(pair_counts(*COMBINED,rosters,prior))
    for tag,guide in outcomes.items():
        for name in (*EARLY,*COMBINED):
            report=pair_counts(name,tag,{**rosters,**outcomes},prior)
            report["early_items"]=sum(any(r["update"] in prior[t["history"][-1]] for t in guide.values())
                                      for r in rosters[name].values())
            tabs["walkthrough"].append(report)
    guard(tabs)
    return tabs,packets


def guard(tabs):
    assert set(tabs)==set(STEMS)
    assert tuple(len(tabs[s]) for s in STEMS)==(7,11,2,14)
    for item in tabs["order"]:
        n=int(item["n"])
        assert n>=5 and n==sum(int(item[v]) for v in ("shown","absent","censored"))
        for k in ("user","proposal"):
            p,e,l,i,a=[int(item[k+"_"+v]) for v in ("pairs","earlier","later","inversions","affected")]
            assert 0<=a<=e<=min(p,n) and a<=i<=p<=n*(n-1)//2 and l<=min(n,p)
            if item["packet"] in COMBINED:
                assert i==a==0
    for item in tabs["pairs"]+tabs["walkthrough"]:
        n,m=int(item["left"]),int(item["right"])
        assert min(n,m)>=5
        assert int(item["same_proposal"])<=int(item["same_user"])<=min(n,m)
    for item in tabs["membership"]:
        assert sum(int(item[k]) for k in ("single","double","triple"))==int(item["n"])
        assert int(item["appearances"])==int(item["n"])+int(item["repeated"])


def encode_page(data):
    html=encode(data).replace("private-transition-","private-union-")
    guide=Path("chronology.js").read_text(encoding="utf-8-sig")
    marker="if(records.length){"
    assert html.count(marker)==1
    return html.replace(marker,guide+"\n"+marker)


def validate_links(local,kind):
    originals,lists,evidence=hypotheses()
    used=set()
    for pack,links in local["links"].items():
        src=originals[pack]["records"]
        assert len(links)==len(src) and set(links.values())==src.keys()
        assert (pack=="transfer_text")==(kind=="text")
        for key,i in links.items():
            r=local["records"][key]
            x=src[i]
            assert r["history"]==x["history"] and r["state"]==x["state"]
            if pack.startswith("transfer"):
                assert r["action"]==x["action"] and r["source"]==x["source"]
            if pack=="evidence":
                z=evidence["meta"][x["item"]]
                assert r["action"]==z["action"] and r["source"]==z["source"]
            if pack in ("priority","addendum"):
                assert uid("neighbor",r["update"],r["action"])==x["item"]
            used.add(key)
    assert used==local["records"].keys()
    if kind=="tool":
        a,b,c=(local["links"][k] for k in ("transfer_tool","priority","addendum"))
        assert c.keys()==b.keys()-a.keys()
        assert {a[key]:originals["priority"]["records"][b[key]]["item"] for key in a.keys()&b.keys()}==lists["old"]


def main():
    if not __debug__ or sys.argv[1:]:
        raise SystemExit("Use without arguments with assertions enabled.")
    tables,packets=build()
    for kind,(data,meta) in packets.items():
        validate_links(meta,kind)
        file=filename(kind)
        page=P/("union_"+kind+".html")
        html=encode_page(data)
        if file.exists() and load(file)!=meta:
            raise ValueError("Different existing packet")
        if page.exists() and page.read_text(encoding="utf-8-sig")!=html:
            raise ValueError("Existing page differs")
        if not file.exists():
            save(file,meta)
        if not page.exists():
            page.write_text(html,encoding="utf8",newline="\n")
        assert load(file)==meta and page.read_text(encoding="utf-8-sig")==html
    for name,rows in tables.items():
        with Path("results/packets_"+name+".csv").open("w",newline="",encoding="utf8") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    print("Reconciled earlier packets and chronological access. No ratings opened.")


if __name__=="__main__":
    main()
