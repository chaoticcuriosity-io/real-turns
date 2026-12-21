"""34B. Exact distribution under uniform tie resolution. No random draws or private input."""
import csv
from fractions import Fraction as F
from math import comb
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent/"results"


def chosen(source,**where):
    with (ROOT/(source+".csv")).open(encoding="utf-8-sig",newline="") as stream:
        row,=[r for r in csv.DictReader(stream) if all(r[k]==str(v) for k,v in where.items())]
    return row


def rank(reader,channel):
    return chosen("mix_rank",frame="test",percent=5,reader=reader,channel=channel)


def exact(n,m,k):
    """Population n, marked m, select k. Use two equivalent finite counting rules."""
    assert 0<=m<=n and 0<=k<=n
    lo=max(0,k+m-n)
    hi=min(k,m)
    count=comb(n,k)
    denominator=comb(n,m)
    weights={}
    for x in range(lo,hi+1):
        amount=comb(m,x)*comb(n-m,k-x)
        # Count the placement of marked elements relative to the chosen positions.
        assert amount*denominator==count*comb(k,x)*comb(n-k,m-x)
        if x>lo:
            assert weights[x-1]*(m-x+1)*(k-x+1)==amount*x*(n-m-k+x)
        weights[x]=amount
    assert sum(weights.values())==count
    return {x:F(w,count) for x,w in weights.items()}


def decimal(value,places=12):
    return f"{float(value):.{places}f}"


def quantile(dist,q):
    total=F()
    for k in sorted(dist):
        total+=dist[k]
        if total>=q:
            return k
    raise ArithmeticError("Tail outside distribution.")


def layout(reader,channel):
    if reader=="action_only":
        assert channel=="action"
        frame=chosen("mix_frames",frame="test")
        proposal=chosen("mix_offers",frame="test",kind="action")
        positive=rank("ask",channel)
        assert frame["action"]==proposal["n"]=="9065"
        assert positive["above"]==frame["ask"]=="212" and positive["above_pos"]=="0"
        assert positive["positive"]==positive["tied_pos"]=="21"
        # A positive always contains an action block by construction.
        # None is in an approval batch. All therefore occur in this category.
        return 0,int(proposal["n"]),int(positive["positive"]),int(positive["slots"])
    r=rank(reader,channel)
    return tuple(int(r[k]) for k in ("above_pos","tied","tied_pos","open_slots"))


def analysis():
    rows=[]
    masses=[]
    for channel in ("any","action"):
        ref=rank("error",channel)
        history=int(ref["above_pos"])
        assert ref["slots"]=="784" and ref["tied_pos"]=="0" and history==int(ref["low"])==int(ref["high"])
        for reader in ["ask",*(["constant","action_only"] if channel=="action" else [])]:
            fixed,n,m,k=layout(reader,channel)
            dist={x+fixed:z for x,z in exact(n,m,k).items()}
            mean=sum(x*z for x,z in dist.items())
            assert mean==F(m*k,n)+fixed
            if reader!="action_only":
                r=rank(reader,channel)
                assert abs(float(mean)-float(r["mean"]))<.00000051
                assert min(dist)==int(r["low"]) and max(dist)==int(r["high"])
            lt=sum(z for x,z in dist.items() if x<history)
            eq=dist.get(history,F(0))
            gt=sum(z for x,z in dist.items() if x>history)
            assert lt+eq+gt==1
            rows.append(dict(channel=channel,policy=reader,places=784,history=history,fixed=fixed,
                             tied=n,tied_positive=m,remaining=k,mean=decimal(mean),low=min(dist),high=max(dist),
                             lower95=quantile(dist,F(1,40)),upper95=quantile(dist,F(39,40)),
                             fewer=decimal(lt),equal=decimal(eq),more=decimal(gt)))
            for x,y in dist.items():
                # Round for the UI only. Tests above use the exact fraction.
                masses.append(dict(channel=channel,policy=reader,count=x,probability=decimal(y,16)))
    return rows,masses


def weighted():
    def expected(policy,channel):
        f,n,m,k=layout(policy,channel)
        return F(m*k,n)+f
    ask,remainder=layout("ask","action"),layout("ask","remainder")
    assert (ask[0],remainder[0])==(0,16)
    assert (ask[1],ask[3])==(remainder[1],remainder[3])==(15470,572)
    assert (ask[2],remainder[2])==(21,3)
    # All possible pairs of tied successes are feasible since all 24 fit and
    # 572 slots can also be filled entirely by unmarked proposals.
    assert ask[2]+remainder[2]<=min(ask[3],ask[1]-ask[3])
    a=expected("ask","action")
    r=expected("ask","remainder")
    b=expected("error","action")
    s=expected("error","remainder")
    assert b==3 and s==10 and r>a and b>a and r>s
    crossing=(r-s)/(b-a)
    assert crossing>1 and r+crossing*a==s+crossing*b
    rows=[]
    # Normalize the two weights to add to one. This includes the limiting
    # case of counting file/shell signals alone without any infinite numbers.
    for key,w in (("other",F(0)),("equal",F(1,2)),("crossing",crossing/(1+crossing)),("action",F(1))):
        history=w*b+(1-w)*s
        shortcut=w*a+(1-w)*r
        low=(1-w)*remainder[0]
        high=(1-w)*(remainder[0]+remainder[2])+w*ask[2]
        assert low<=shortcut<=high
        ratio=w/(1-w) if w!=1 else None
        rows.append(dict(case=key,action_share=decimal(w),ratio_num=ratio.numerator if ratio is not None else None,
                         ratio_den=ratio.denominator if ratio is not None else None,history=decimal(history),
                         shortcut=decimal(shortcut),shortcut_low=decimal(low),shortcut_high=decimal(high)))
    return rows


def run(check=False):
    effects,masses=analysis()
    for stem,rows in (("controls",effects),("mass",masses),("weights",weighted())):
        path=ROOT/("mix_"+stem+".csv")
        if check:
            with path.open(encoding="utf-8-sig",newline="") as f:
                assert list(csv.DictReader(f))==[{k:"" if v is None else str(v) for k,v in r.items()} for r in rows]
        else:
            with path.open("w",encoding="utf8",newline="") as f:
                w=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
    print("Exact cutoff distributions and category-weight crossing checked.")


if __name__=="__main__":
    if not __debug__ or sys.argv[1:] not in ([],["--check"]):
        raise SystemExit("Enable assertions. Run with --check or no arguments.")
    run(bool(sys.argv[1:]))
