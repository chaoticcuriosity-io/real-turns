"""55C. Fixed positional features on the 55 changed quantities.

No stored words, answers, passages or search strings. On intake, read exactly
the prior coordinates and verify the same counters and selector assignments.
"""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import math
import random
import re
import sys
import unicodedata

import pyarrow.parquet as pq
from markdown_it import MarkdownIt

from events import words
from freeze import verify
import list_changes as locked
from list_counts import groups,reportable,write
from monitor import bm25,stop,terms
from ranges import Remote
from sources import check,load,uid,P


CACHE=locked.ROOT/"marker_positions.json"
WHICH=("next","previous")
SCHEMES=("default","digits")
FIELDS=("all","body")
STEMS=("coverage","flips","effects")
MARKER_TEST=re.compile(r"^ {0,3}([0-9]{1,9})[.)](?=[\t ]+\S)")
MEASURES="one three low1 low3 tie zero strict marker shared".split()
CHANGES="kept gained lost neither switched switched3".split()


def features(text,digits):
    # A positional token filter. No revised version of a message is made.
    def good(s):
        return s not in stop and (len(s)>1 or digits and s.isdigit())
    tokens=[]
    markers=Counter()
    for line in text.splitlines():
        marker=locked.MARK.match(line)
        number=marker[2] if marker else None
        alt=MARKER_TEST.match(line)
        assert (alt[1] if alt else None)==number
        for v in re.finditer("[a-z0-9]+",unicodedata.normalize("NFKC",line).lower()):
            s=v[0]
            if number is not None and v.start()==marker.start(2):
                assert s==number and marker.end(2)==v.end()
                markers[s]+=1
            if good(s):
                tokens.append(s)
    assert tokens==[s for s in words(text) if good(s)]
    full=set(tokens)
    # A separate count-based implementation. Only numeric line prefixes
    # contribute to this subtraction. No change to the user documents.
    special=Counter()
    for line in text.splitlines():
        m=MARKER_TEST.search(line)
        if m:
            special[m[1]]+=1
    assert markers==special
    body={s for s,n in Counter(tokens).items() if n>markers[s]}
    count=Counter(words(text))
    assert all(count[k]>=v for k,v in special.items())
    assert {k for k in (count-special) if good(k)}==body
    return full,body


def documents(users,digits):
    docs=[]
    for text in users:
        a=[s for s in words(text) if (len(s)>1 or digits and s.isdigit()) and s not in stop]
        b=Counter(terms(text))
        if digits:
            b.update(s for s in words(text) if s.isdigit() and len(s)==1)
        assert Counter(a)==b
        docs.append(b)
    return docs


def lexical(docs,q):
    n=len(docs)
    avg=sum(sum(d.values()) for d in docs)/n or 1
    byword=defaultdict(dict)
    for j,d in enumerate(docs):
        for s,t in d.items():
            byword[s][j]=t
    rows=[[] for d in docs]
    for s in sorted(q):
        data=byword.get(s,{})
        weight=math.log(1+(n-len(data)+.5)/(len(data)+.5))
        for j,t in data.items():
            norm=1.2*(.25+.75*sum(docs[j].values())/avg)
            rows[j].append(weight*t*2.2/(t+norm))
    result=[math.fsum(v) for v in rows]
    # Recompute independently over user messages with algebraic equivalents.
    lengths=[sum(d.values()) for d in docs]
    scale=(sum(lengths) or n)/n
    for j,d in enumerate(docs):
        alt=0
        for s,t in d.items():
            if s in q:
                idf=math.log((n+1)/(sum(s in doc for doc in docs)+.5))
                alt+=idf*2.2*t/(t+.3+.9*lengths[j]/scale)
        assert math.isclose(result[j],alt,rel_tol=1e-12,abs_tol=1e-13)
    return result


def position(scores):
    newest=len(scores)-1
    desc=sorted(range(len(scores)),key=lambda i:(scores[i],i),reverse=True)
    ahead=sum(t>scores[-1] for t in scores)
    worst=sum(t>=scores[-1] for t in scores)
    assert desc.index(newest)==ahead and not any(t<0 for t in scores)
    # Newest wins ties. The observed value equals the upper inclusion bound.
    return dict(top=desc[0],three=sorted(desc[:3]),low1=worst<=1,low3=worst<=3,
                tie=scores.count(max(scores))>1,zero=max(scores)==0,strict=worst==1)


def record(r,users,replies):
    data={}
    for which in WHICH:
        text=replies[which]
        qmode={}
        for scheme in SCHEMES:
            digits=scheme=="digits"
            a,b=features(text,digits)
            docs=documents(users,digits)
            possible=(a-b)&set.union(*(set(v) for v in docs))
            first=lexical(docs,a)
            second=lexical(docs,b)
            assert all(p>=q for p,q in zip(first,second,strict=True))
            assert bool(possible)==(first!=second)
            if not digits:
                assert set(terms(text))==a and bm25(users,text)==first
            full=position(first)
            body=position(second)
            if not possible:
                assert full==body
            qmode[scheme]=dict(all=full,body=body,marker=bool(a-b),shared=bool(possible))
        data[which]=qmode
    common=data["next"]["default"]["all"]
    assert [common["top"]]==r["views"]["bm1"] and common["three"]==r["views"]["bm3"]
    return dict(id=r["id"],cluster=r["cluster"],depth=len(users),data=data)


def collect(job):
    k,src,total,records=job
    group=defaultdict(list)
    for r in records:
        group[r["group"]].append(r)
    parser=MarkdownIt("commonmark")
    pf=pq.ParquetFile(Remote(src),pre_buffer=False)
    assert pf.num_row_groups==total
    output={}
    for g,rows in sorted(group.items()):
        t=pf.read_row_group(g,columns=locked.FIELDS,use_threads=False)
        assert set(t.schema.field("conversation").type.value_type.names)=={"role","content","redacted","toxic"}
        assert t.num_rows==pf.metadata.row_group(g).num_rows
        for r in rows:
            j=r["row"]
            row=t.column("conversation")[j].as_py()
            observed,users=locked.candidate(row,k,g,j,Counter(),parser)
            assert observed==r and r["frame"]=="changed" and uid(users)==r["evidence"]
            i=r["pos"]
            replies=dict(previous=row[i-1]["content"],next=row[i+1]["content"])
            assert uid(replies["next"])==r["reply"] and uid(words(replies["previous"]))==r["fingerprint"]
            output[r["id"]]=record(r,users,replies)
        del t
    return output


def acquire(rows):
    sample=locked.one_word.plan()
    sources=load(P/"wc_files.json")
    assert check("wc")==sources
    shard=defaultdict(list)
    for r in rows:
        k=r["shard"]
        assert r["group"] in sample[k]["selected"]
        shard[k].append(r)
    jobs=[(k,sources[k],sample[k]["n_groups"],v) for k,v in sorted(shard.items())]
    pooled={}
    with ThreadPoolExecutor(3) as pool:
        for data in pool.map(collect,jobs):
            assert not (pooled.keys()&data.keys())
            pooled.update(data)
    assert len(pooled)==len(rows) and check("wc")==sources
    out=[pooled[r["id"]] for r in rows]
    packet=dict(rows=out,digest=locked.digest(out),source=locked.digest(rows))
    locked.stable(CACHE,packet)


def recover(rows):
    packet=load(CACHE)
    obs=packet["rows"]
    assert packet["digest"]==locked.digest(obs) and packet["source"]==locked.digest(rows)
    for r,v in zip(rows,obs,strict=True):
        assert all(r[k]==v[k] for k in ("id","cluster","depth"))
        for which in WHICH:
            for scheme in SCHEMES:
                x=v["data"][which][scheme]
                if x["shared"]:
                    assert x["marker"]
                else:
                    assert x["all"]==x["body"]
                for f in FIELDS:
                    t=x[f]
                    assert (0<=t["top"]<r["depth"] and t["top"] in t["three"]
                            and len(t["three"])==min(3,r["depth"]) and min(t["three"])>=0
                            and max(t["three"])<r["depth"] and sorted(set(t["three"]))==t["three"])
                    assert t["strict"]==t["low1"] and (not t["zero"] or t["tie"])
                    assert not t["low1"] or t["top"]==r["depth"]-1
                    assert not t["low3"] or r["depth"]-1 in t["three"]
        a=v["data"]["next"]["default"]["all"]
        assert r["views"]["bm1"]==[a["top"]] and r["views"]["bm3"]==a["three"]
        assert a["tie"]==r["tied"] and a["zero"]==r["zero"]
    return obs


def at(r,which,scheme,field):
    position=r["data"][which][scheme][field]
    return position["top"]==r["depth"]-1


def coverage(obs):
    out=[]
    for g,items in (("all",obs),("long",[v for v in obs if v["depth"]>3])):
        safe=reportable(items) and len(obs)-len(items)!=1
        for t in WHICH:
            for s in SCHEMES:
                for f in FIELDS:
                    tag=dict(frame=g,query=t,scheme=s,field=f,n=len(items),
                             groups=groups(items) if safe else None,withheld=int(not safe))
                    if not safe:
                        out.append(dict(**tag,**{k:None for k in MEASURES}))
                        continue
                    vals=Counter()
                    for v in items:
                        tagset=v["data"][t][s]
                        x=tagset[f]
                        vals["one"]+=at(v,t,s,f)
                        vals["three"]+=v["depth"]-1 in x["three"]
                        for k in ("low1","low3","tie","zero","strict"):
                            vals[k]+=x[k]
                        vals["marker"]+=tagset["marker"]
                        vals["shared"]+=tagset["shared"]
                    out.append(dict(**tag,**{k:vals[k] for k in MEASURES}))
    return out


def paired(obs):
    contrasts=[("markers",t,s,(t,s,"body"),(t,s,"all")) for s in SCHEMES for t in WHICH]
    contrasts.extend(("timing",f,s,("previous",s,f),("next",s,f)) for s in SCHEMES for f in FIELDS)
    contrasts.extend(("digits",t,f,(t,"default",f),(t,"digits",f)) for t in WHICH for f in FIELDS)
    out=[]
    for name,slot,mode,before,after in contrasts:
        counts=Counter()
        for r in obs:
            a=at(r,*before)
            b=at(r,*after)
            counts[{(0,0):"neither",(0,1):"gained",(1,0):"lost",(1,1):"kept"}[a,b]]+=1
            first,last=[r["data"][t][s][f] for t,s,f in (before,after)]
            counts["switched"]+=first["top"]!=last["top"]
            counts["switched3"]+=first["three"]!=last["three"]
        out.append(dict(test=name,slot=slot,mode=mode,n=len(obs),**{k:counts[k] for k in CHANGES}))
    return out


def points(v):
    return format(v,".10f")


def effects(rows,obs):
    by=defaultdict(list)
    for r,o in zip(rows,obs,strict=True):
        delta=[int(at(o,"next",s,"all"))-int(at(o,"next",s,"body")) for s in SCHEMES]
        by[r["shard"],r["group"]].append((delta[0],delta[1]-delta[0]))
    blocks=[by[k] for k in sorted(by)]
    G=len(blocks)
    assert G==43 and len(obs)==55 and G==groups(obs)
    cells=[(len(b),sum(x for x,y in b),sum(y for x,y in b)) for b in blocks]
    rng=random.Random(2106)
    boot=[[],[]]
    for draw in range(20000):
        sample=rng.choices(range(G),k=G)
        n=sum(cells[i][0] for i in sample)
        for arm in (0,1):
            mean=sum(cells[i][arm+1] for i in sample)/n
            boot[arm].append(mean)
        if draw<128:
            # Independently recompute on expanded observations, both contrasts.
            triplets=[x for i in sample for x in blocks[i]]
            for arm in (0,1):
                assert boot[arm][-1]==sum(x[arm] for x in triplets)/len(triplets)
    out=[]
    for i,name in enumerate(("default","interaction")):
        total=sum(b[i+1] for b in cells)
        means=[(total-b[i+1])/(len(obs)-b[0]) for b in cells]
        equal=math.fsum(x[i+1]/x[0] for x in cells)/G
        boot[i].sort()
        lo,hi=boot[i][249],boot[i][19749]
        out.append(dict(test=name,n=len(obs),groups=G,net=total,delta=points(total/len(obs)),
                 lower=points(lo),upper=points(hi),supported=int(lo>0),
                 equal_groups=points(equal),omit_min=points(min(means)),omit_max=points(max(means)),draws=len(boot[i])))
    return out


def guard(tabs):
    assert set(tabs)==set(STEMS)
    assert tuple(len(tabs[k]) for k in STEMS)==(16,12,2)
    for r in tabs["coverage"]:
        n=int(r["n"])
        if int(r["withheld"]):
            assert r["frame"]=="long" and all(r[k] in (None,"") for k in MEASURES+["groups"])
            continue
        g=int(r["groups"])
        assert n>=5 and 3<=g<=n and n!=54 and all(0<=int(r[k])<=n for k in MEASURES)
        assert int(r["low1"])==int(r["strict"])<=int(r["one"])<=int(r["three"])
        assert int(r["low1"])<=int(r["low3"])<=int(r["three"])
        assert int(r["zero"])<=int(r["tie"]) and int(r["shared"])<=int(r["marker"])
        if r["frame"]=="all":
            assert n==55 and g==43
            if (r["query"],r["scheme"],r["field"])==("next","default","all"):
                assert [int(r[k]) for k in ("one","three","zero","tie")]==[20,53,4,5]
    for r in tabs["flips"]:
        assert int(r["n"])==55==sum(int(r[k]) for k in CHANGES[:4])
        assert int(r["gained"])+int(r["lost"])<=int(r["switched"])<=55
        assert 0<=int(r["switched3"])<=55
    for r in tabs["effects"]:
        assert int(r["n"])==55 and int(r["groups"])==43 and int(r["draws"])==20000
        assert int(r["supported"])==int(float(r["lower"])>0)
        assert abs(int(r["net"])/55-float(r["delta"]))<1e-9
        assert float(r["omit_min"])<=float(r["delta"])<=float(r["omit_max"])


def main():
    if not __debug__ or sys.argv[1:] not in (["--acquire"],["--offline"]):
        raise SystemExit("Pass --acquire or --offline with assertions enabled")
    verify()
    rows=[r for r in locked.selected() if r["frame"]=="changed"]
    assert len(rows)==55 and groups(rows)==43
    if sys.argv[1]=="--acquire":
        acquire(rows)
    obs=recover(rows)
    data=dict(coverage=coverage(obs),flips=paired(obs),effects=effects(rows,obs))
    guard(data)
    write("list_marker_",data)
    print("Verified reply query positions, eight index settings and paired contrasts.")


if __name__=="__main__":
    main()
