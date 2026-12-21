"""Protocol 20. No free text enters the aggregate tables."""
from collections import Counter,defaultdict
import csv
from itertools import product
from pathlib import Path

from constraint import CODES
from constraint_analysis import checked as previous, compare
from design import ci
from factorial import WORK
from freeze import verify
from larger import MODELS
from sources import load, uid
from string_modes import plan, check_design, REQUESTS, FORMATS
from supplement import structural
from transfer import PROJECTS


def validated(model):
    check_design(model)
    cache=load(WORK/f"strings_{model}.json")
    out={}
    for key,k,i,w,m,t,payload in plan(model):
        z=cache[key]
        assert z["input"]==uid(payload)
        assert (k,i,w,m,t)==tuple(z[x] for x in ("project","case","interface","mode","repeat"))
        assert z["answer"] in CODES and z["syntax"] in ("plain","json","invalid")
        valid=z["syntax"]!="invalid" and z["done"] and z["tokens"] and 0<z["tokens"]<4084
        assert bool(valid)==(z["answer"]!="?")
        out[k,i,w,m,t]=z
    assert len(cache)==len(out)==2624
    for k,i,w,m,t in out:
        assert out[k,i,w,m,t]["input"]==out[k,i,w,m,1-t]["input"]
    return out


def counts(group):
    n=len(group)
    by_code=Counter(z["answer"] for z in group)
    return dict(n=n,**{x:by_code[x] for x in "ABCD"},invalid=by_code["?"],
        plain=sum(z["syntax"]=="plain" for z in group),json=sum(z["syntax"]=="json" for z in group),
        json_valid=sum(z["syntax"]=="json" and z["answer"]!="?" for z in group),
        unparsed=sum(z["syntax"]=="invalid" for z in group),
        incomplete=sum(not z["done"] for z in group),
        length_invalid=sum(not z["tokens"] or z["tokens"]>=4084 for z in group))


def path(a,b,c):
    """Three parseable choices on the same input. Preserve a switch to another category."""
    eligible=[(x,y,z) for x,y,z in zip(a,b,c,strict=True) if "?" not in (x,y,z)]
    sw=[(x,y,z) for x,y,z in eligible if x!=z]
    return dict(n=len(a),complete=len(eligible),invalid=len(a)-len(eligible),
                stable_endpoints=len(eligible)-len(sw),
                middle_changes_only=sum(x==z!=y for x,y,z in eligible),switch=len(sw),
                matches_enum=sum(y==z for x,y,z in sw),matches_free=sum(x==y for x,y,z in sw),
                third=sum(y!=z and y!=x for x,y,z in sw),
                C_free=sum(x=="C" for x,y,z in eligible),C_string=sum(y=="C" for x,y,z in eligible),
                C_enum=sum(z=="C" for x,y,z in eligible))


def interaction(cases,orig_free,orig_enum,explicit_free,explicit_enum):
    """The contrast is explicit enum - explicit free - original enum + original free."""
    signs=(1,-1,-1,1)
    complete=[]
    lower=upper=0
    for c,*z in zip(cases,orig_free,orig_enum,explicit_free,explicit_enum,strict=True):
        observed=sum(s*(x=="C") for s,x in zip(signs,z))
        lower+=observed+sum(min(0,s) for s,x in zip(signs,z) if x=="?")
        upper+=observed+sum(max(0,s) for s,x in zip(signs,z) if x=="?")
        if "?" not in z:
            complete.append(dict(cluster=c["cluster"],delta=observed,values=z))
    lo,hi=ci(complete,lambda r:r["delta"])
    n=len(cases)
    k=len(complete)
    margins=[sum(row["values"][j]=="C" for row in complete) for j in range(4)]
    assert sum(x["delta"] for x in complete)==sum(s*y for s,y in zip(signs,margins))
    return dict(n=n,complete=k,invalid=n-k,components=len({r["cluster"] for r in complete}),
         orig_free=margins[0],orig_enum=margins[1],explicit_free=margins[2],explicit_enum=margins[3],
         delta=round(sum(r["delta"] for r in complete)/k,7) if k else None,lower_95=lo,upper_95=hi,
         bound_low=round(lower/n,7),bound_high=round(upper/n,7))


def panel(out,tags,cases,q,old):
    values={}
    for w,m,t in product(REQUESTS,FORMATS,(0,1)):
        group=[q[c["id"],w,m,t] for c in cases]
        out["returns"].append(dict(**tags,request=w,mode=m,repeat=t,**counts(group)))
        values[w,m,t]=[r["answer"] for r in group]

    def pair(kind,w,a,b,x,y):
        out["paired"].append(dict(**tags,contrast=kind,fixed=w,first=a,second=b,**compare(cases,x,y)))

    for w in REQUESTS:
        for m in FORMATS:
            pair("repeat",w,m,m,values[w,m,0],values[w,m,1])
        for a,b in (("free","string"),("string","enum"),("free","enum"),("enum","reverse")):
            pair("format",w,a,b,values[w,a,0],values[w,b,0])
        totals=path(*(values[w,m,0] for m in ("free","string","enum")))
        out["paths"].append(dict(**tags,request=w,**totals))
    for m in FORMATS:
        pair("request",m,"original","explicit",values["original",m,0],values["explicit",m,0])
    for m in ("enum","free"):
        previous_scores=[old[tags["project"],c["id"],"word",m,0]["answer"] for c in cases]
        pair("earlier",m,"study07","study20",previous_scores,values["original",m,0])
    z=interaction(cases,*(values[w,m,0] for w in REQUESTS for m in ("free","enum")))
    out["interaction"].append(dict(**tags,**z))


def main():
    verify()
    out=defaultdict(list)
    for model in MODELS:
        earlier=previous(model)
        new=validated(model)
        for k in PROJECTS:
            _,rows=structural(k,"transfer")
            cases=[z for z in rows if z["kind"]=="tool"]
            cells={(i,w,m,t):z for (proj,i,w,m,t),z in new.items() if proj==k}
            assert len(cells)==len(cases)*16
            panel(out,dict(project=k,reader=model),cases,cells,earlier)
    assert {k:len(v) for k,v in out.items()}==dict(returns=64,paired=88,paths=8,interaction=4)
    from release_cells import release
    out=release("strings",out)
    for name,rows in out.items():
        with Path("results",f"strings_{name}.csv").open("w",encoding="utf8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    print("Checked string comparison",{k:len(v) for k,v in out.items()})


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled.")
    main()
