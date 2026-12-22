"""20B. Strict validity before choices. Rejected attempts never acquire a label."""
from collections import Counter,defaultdict
import csv
from itertools import product
from pathlib import Path

from design import ci
from freeze import verify
from release_cells import omit
import response_shapes as exp
from supplement import structural
from transfer import PROJECTS
from word_service import load_checked


def frac(a,b):
    return format(a/b,".9f") if b else None


def display(x):
    return None if x is None else format(x,".4f")


def single(n,c):
    return 1 in (c,n-c)


def counts(tags,z):
    n=len(z)
    invalid=[a for a in z if a["answer"]=="?"]
    counts=Counter(q["shape"] for q in z)
    categories=Counter(q["answer"] for q in z)
    json_word=sum(a["shape"] in ("empty","normalized","other_string") for a in invalid)
    assert json_word==counts["empty"]+counts["normalized"]+counts["other_string"]
    row=dict(**tags,n=n,valid=n-len(invalid),invalid=len(invalid),
             unfinished=sum(not a["done"] for a in z),length=sum(not a["tokens"] or a["tokens"]>=4084 for a in z),
             tokens=sum(a["tokens"] for a in z),generated=sum(a["generated"] for a in z),
             **{k:counts[k] for k in exp.SHAPES},unmatched_string=json_word,
             **{k:categories[k] for k in "ABCD"},withheld=0)
    if single(n,len(invalid)):
        omit(row,"bare")
    return row


def pair(tags,obs,a,b):
    values=[(x["answer"],y["answer"]) for x,y in zip(a,b,strict=True)]
    n=len(values)
    valid=[(x,y) for x,y in values if x!="?" and y!="?"]
    p=len(valid)
    gains=sum(x=="?" and y!="?" for x,y in values)
    lost=sum(x!="?" and y=="?" for x,y in values)
    est=[dict(cluster=c["cluster"],value=int(y!="?")-int(x!="?"))
         for c,(x,y) in zip(obs,values,strict=True)]
    lower,upper=(None,None)
    if tags["contrast"]=="validity":
        lower,upper=ci(est,lambda z:z["value"])
    assert gains-lost==sum(r["value"] for r in est)
    lo=sum(int(y=="C")-int(x in ("C","?")) for x,y in values)
    hi=sum(int(y in ("C","?"))-int(x=="C") for x,y in values)
    c0=sum(x=="C" for x,y in valid)
    c1=sum(y=="C" for x,y in valid)
    assert lo<=c1-c0<=hi and hi-lo==sum((x=="?")+(y=="?") for x,y in values)
    row=dict(**tags,n=n,groups=len({r["cluster"] for r in obs}),
             paired=p,both_invalid=n-p-gains-lost,gain_valid=gains,lose_valid=lost,
             validity=frac(gains-lost,n),lower=display(lower),upper=display(upper),
             changed=sum(x!=y for x,y in valid),first_C=c0,second_C=c1,
             into_C=sum(x!="C" and y=="C" for x,y in valid),
             from_C=sum(x=="C" and y!="C" for x,y in valid),delta_C=frac(c1-c0,p),
             C_min=frac(lo,n),C_max=frac(hi,n),withheld=0)
    # 20C. One valid answer dropping out on either side is a protected split.
    if (single(n,p) or any(single(n,sum(x[i]=="?" for x in values)) for i in (0,1))
            or 1 in (gains,lost) or single(p,row["changed"])):
        omit(row,"changed")
    return row


def build(jobs,older,cache):
    out=defaultdict(list)
    current={j.cell:cache[j.key] for j in jobs}
    assert len(current)==2460
    for f in PROJECTS:
        _,all_obs=structural(f,"transfer")
        obs=[c for c in all_obs if c["kind"]=="tool" and c["tier"]=="clean"]
        assert len(obs)=={"mono":29,"excel":135}[f]

        def read(w,m):
            return [current[f,r["id"],w,m] for r in obs]

        def compare(kind,fixed,a,b,x,y):
            out["paired"].append(pair(dict(frame=f,contrast=kind,fixed=fixed,first=a,second=b),obs,x,y))

        for w,mode in product(exp.ENDINGS,exp.MODES):
            out["returns"].append(counts(dict(frame=f,wording=w,mode=mode),read(w,mode)))
        compare("validity","string","choices","quotes",read("choices","string"),read("quotes","string"))
        for w in exp.ENDINGS:
            for mode in ("string","enum"):
                compare("mode",w,"free",mode,read(w,"free"),read(w,mode))
        for mode in exp.MODES:
            for w in list(exp.ENDINGS)[1:]:
                compare("request",mode,"original",w,read("original",mode),read(w,mode))
            for w in ("original","explicit"):
                previous=[older[f,c["id"],w,mode,0] for c in obs]
                compare("earlier",mode,w,w,previous,read(w,mode))
    return out


def guard(t):
    assert len(t["returns"])==30 and len(t["paired"])==58
    assert sum(int(r["n"]) for r in t["returns"])==2460
    for name,items in t.items():
        for r in items:
            n=int(r["n"])
            assert n=={"mono":29,"excel":135}[r["frame"]]
            def empty(fields):
                assert int(r["withheld"])==1 and all(r[f] in (None,"") for f in fields)
            if name=="returns":
                assert int(r["valid"])+int(r["invalid"])==n
                if single(n,int(r["valid"])):
                    empty([*exp.SHAPES,"unmatched_string",*"ABCD"])
                else:
                    assert sum(int(r[k]) for k in exp.SHAPES)==n
                    assert sum(int(r[k]) for k in "ABCD")==int(r["valid"])
                    assert sum(int(r[k]) for k in ("empty","normalized","other_string"))==int(r["unmatched_string"])
            else:
                p=int(r["paired"])
                assert sum(int(r[k]) for k in ("paired","both_invalid","gain_valid","lose_valid"))==n
                if int(r["withheld"]):
                    empty(list(r)[list(r).index("changed"):-1])
                else:
                    gain,loss=int(r["gain_valid"]),int(r["lose_valid"])
                    assert 1 not in (gain,loss)
                    assert not any(single(n,q) for q in (p,p+gain,p+loss))
                    assert not single(p,int(r["changed"]))


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    verify()
    jobs,old=exp.design()
    cache=load_checked(exp.PATH,jobs,complete=True,check=exp.check)
    tables=build(jobs,old,cache)
    guard(tables)
    for name,rows in tables.items():
        with Path("results","forms_"+name+".csv").open("w",encoding="utf8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print("Checked response forms and conditional disclosures.")


if __name__=="__main__":
    main()
