"""Protocol 30. Account for outcome flags without exposing individual proposals.

Only aggregation uses response categories. Neither scoring procedure nor the
rule for first-marker eligibility changes. Feature comparisons use the exact
encoded inputs passed to the fitted reader.
"""
from collections import Counter
import csv
from fractions import Fraction as F
from pathlib import Path
import sys
from unittest.mock import patch

import forecast as f
import first_signal as g
from error_expiry import verify_data
from outside_panel import save_csv
from sources import P, load, save
from tie_ranges import Cut, gains_losses, sharp, value

DEST = P/"phase2"/"flag_composition.json"
KINDS = ("marked", "other", "clear", "unknown")
PARTS = ("above", "tied", "below")


def decimal(x):
    return None if x is None else f"{float(x):.9f}"


def previous(name):
    with Path("results",name+".csv").open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def category(group):
    assert group and all(status in ("flagged","clear","unknown") for _,status,_ in group)
    if any(mark for _,_,mark in group):
        return "marked"
    if any(flag=="flagged" for _,flag,_ in group):
        return "other"
    return "clear" if all(flag=="clear" for _,flag,_ in group) else "unknown"


def observe():
    """One download, same alternating rows. The original outcome join still runs."""
    original = f.session
    all_points, tags, first = [], [], []

    def append(row,number,stats):
        points = original(row,number,stats)
        grouped = f.responses(row["messages"],Counter())
        assert len(grouped)==len(points)
        for p,i in zip(points,sorted(grouped),strict=True):
            group = grouped[i]
            assert all(j==i+1 for j,_,_ in group)
            y = category(group)
            assert (y=="marked")==p.positive
            all_points.append(p)
            tags.append(y)
            if p.score("full")==0:
                first.append(y)
        return points

    with patch.object(f,"session",append):
        examples,sessions = g.source()
    assert len(all_points)==len(tags)==45811 and len(examples)==len(first)==41061
    assert all((y=="marked")==x.observed for x,y in zip(examples,first,strict=True))
    assert tags.count("marked")==142 and tags.count("other")+142==1568
    fit = [x for x in examples if g.fit_side(x.group)]
    ix = [i for i,x in enumerate(examples) if not g.fit_side(x.group)]
    test = [examples[i] for i in ix]
    labels = [first[i] for i in ix]
    assert len(test)==15682 and labels.count("marked")==40
    assert not {r.group for r in fit}&{r.group for r in test}
    split = g.split_summary("test",sessions,test)
    assert {a:str(v) for a,v in split.items()}==next(r for r in previous("first_split") if r["frame"]=="test")
    return all_points,tags,fit,test,labels,split


def predictions(train,test):
    by_reader, weights, fits, levels = {}, {}, [], []
    for name in g.READERS:
        if name=="transfer":
            weights[name] = weights["error"]
        else:
            weights[name],detail = g.fit(train,name)
            fits.append(detail)
        by_reader[name],checks = g.predict(weights[name],test,name)
        levels.append(checks)
    verify_data("first_fit",fits)
    verify_data("first_scores",levels)
    assert weights["transfer"] is weights["error"]
    return by_reader


def signature(score,limit):
    return "above" if score>limit else "tied" if score==limit else "below"


def composition(tables,frame,labels,scores,rank_name):
    totals = Counter(labels)
    tables["frame"].append(dict(frame=frame,n=len(labels),**{m:totals[m] for m in KINDS}))
    expected = {(int(x["percent"]),x.get("reader",x.get("policy"))):x
                for x in previous(rank_name) if x["frame"]==frame}
    assert len(expected)==len(scores)*len(f.BUDGETS)
    cuts = {}
    for pct in f.BUDGETS:
        k = len(labels)*pct//100
        for name,series in scores.items():
            target = expected[pct,name]
            lim = sorted(series,reverse=True)[k-1]
            counts = Counter((signature(x,lim),y) for x,y in zip(series,labels,strict=True))
            above,tied = [sum(counts[part,c] for c in KINDS) for part in PARTS[:2]]
            u = k-above
            assert (k,above,tied,u)==tuple(int(target[q]) for q in ("slots","above","tied","open_slots"))
            cut = Cut(counts["above","marked"],tied,counts["tied","marked"],u)
            assert cut.fixed==int(target["above_pos"]) and cut.marked==int(target["tied_pos"])
            assert value(cut.mean())==float(target["mean"]) and cut.bounds()==(int(target["low"]),int(target["high"]))
            means = {c:counts["above",c]+F(u*counts["tied",c],tied) for c in KINDS}
            assert sum(means.values())==k and means["marked"]==cut.mean()
            flags = means["marked"]+means["other"]
            shares = F(flags,k), means["marked"]/flags if flags else None
            if flags:
                assert shares[0]*shares[1]==cut.mean()/k
            tables["rank"].append(dict(frame=frame,percent=pct,reader=name,slots=k,above=above,tied=tied,
                open_slots=u,**{p+"_"+c:counts[p,c] for p in PARTS[:2] for c in KINDS},
                **{c:decimal(means[c]) for c in KINDS},flag_share=decimal(shares[0]),
                marked_given_flag=decimal(shares[1]),yield_per100=decimal(100*cut.mean()/k)))
            cuts[pct,name]=(lim,cut,shares)
    return cuts


def exposure_bound(hist,margin):
    """Any point of a specified type can contribute at most its positive weight."""
    possible = sum(n*w for w,n in hist.items())
    left,used = margin,0
    if left<=0:
        return decimal(possible),0
    for weight,n in sorted(hist.items(),reverse=True):
        assert weight>0 and n>=0
        if left<=weight*n:
            return decimal(possible),used+int(-(-left//weight))
        left-=weight*n
        used+=n
    return decimal(possible),None


def contrast(tables,frame,labels,scores,cuts,pct,other,prior):
    k = len(labels)*pct//100
    xa,a,(fa,ma) = cuts[pct,"error"]
    xb,b,(fb,mb) = cuts[pct,other]
    joint = Counter((signature(x,xa),signature(y,xb),c)
                    for x,y,c in zip(scores["error"],scores[other],labels,strict=True))
    matrix = Counter()
    weights,missing = Counter(),Counter()
    pa,pb = (dict(above=F(1),tied=F(d.slots,d.n),below=F(0)) for d in (a,b))
    for i in PARTS:
        for j in PARTS:
            groups = {c:joint[i,j,c] for c in KINDS}
            matrix[i,j] = sum(groups.values())
            tables["joint"].append(dict(frame=frame,percent=pct,baseline=other,
                                         error_part=i,control_part=j,**groups))
            w = pb[j]-pa[i]
            if w>0:
                weights[w]+=matrix[i,j]-groups["marked"]
                missing[w]+=groups["unknown"]
    assert sum(matrix.values())==len(labels)
    c,p = matrix["tied","tied"],joint["tied","tied","marked"]
    margin = a.mean()-b.mean()
    assert int(prior["shared"])==c and int(prior["shared_pos"])==p
    assert sharp(a,b,c,p)==(int(prior["low"]),int(prior["high"]))
    assert value(margin)==float(prior.get("net",prior.get("difference")))
    by_error=by_marker=None
    if ma is not None and mb is not None:
        by_error=(fa-fb)*(ma+mb)/2
        by_marker=(ma-mb)*(fa+fb)/2
        assert by_error+by_marker==margin/k
    weighted,threshold=exposure_bound(weights,margin)
    unknown,minimum=exposure_bound(missing,margin)
    tables["comparison"].append(dict(frame=frame,percent=pct,baseline=other,slots=k,margin=decimal(margin),
        per100=decimal(100*margin/k),flag_component=decimal(100*by_error if by_error is not None else None),
        marker_component=decimal(100*by_marker if by_marker is not None else None),
        unmarked_limit=weighted,unmarked_needed=threshold,unknown_limit=unknown,unknown_needed=minimum))
    return a,b,joint,matrix


def fixed(tables,test,scores,split,old,stats):
    a,b,joint,matrix = stats
    slots = len(test)*5//100
    c = matrix["tied","tied"]
    terms = [("tied","tied"),("above","above"),("above","tied"),("tied","above")]
    gained,lost = gains_losses(a,b,c,*(joint[x,y,"marked"] for x,y in terms))
    assert gained-lost == a.mean()-b.mean()
    all_a,all_b = [Cut(slots-cut.slots,cut.n,cut.n,cut.slots) for cut in (a,b)]
    added,removed = gains_losses(all_a,all_b,c,*(matrix[x,y] for x,y in terms))
    assert added==removed and gained<=added and lost<=removed
    features = [r.features("error")!=r.features("transfer") for r in test]
    logits = [x!=y for x,y in zip(scores["error"],scores["transfer"],strict=True)]
    assert all(not d or v for d,v in zip(logits,features,strict=True))
    # Use the same 5,000 group draws. The second channel receives the fixed
    # weights on the Recent view, instead of the original Clock baseline.
    ref = dict(low=int(old["low"]),per100=float(old["per100"]))
    boot = g.bootstrap(test,dict(error=scores["error"],clock=scores["transfer"]),split,ref)
    tables["fixed"].append(dict(n=len(test),slots=slots,changed_inputs=sum(features),
        changed_scores=sum(logits),changed_inputs_positive=sum(r.observed for r,v in zip(test,features) if v),
        changed_scores_positive=sum(r.observed for r,v in zip(test,logits) if v),
        gained=decimal(gained),lost=decimal(lost),replacements=decimal(added),
        difference=decimal(gained-lost),**{k:v for k,v in boot.items() if k!="criterion"}))


def scan():
    all_points,all_y,train,test,test_y,split = observe()
    ranks = {k:[p.score(k) for p in all_points] for k in f.POLICIES}
    fitted = predictions(train,test)
    tables = dict(frame=[],rank=[],joint=[],comparison=[],fixed=[])
    for frame,labels,scores,tab,baselines,pct in (
            ("all",all_y,ranks,"forecast",["recent"],1),
            ("test",test_y,fitted,"first",["clock","transfer"],5)):
        cuts = composition(tables,frame,labels,scores,tab+"_rank")
        for name in baselines:
            old, = [r for r in previous(tab+"_pairs") if r["frame"]==frame and
                    r.get("policy","error")=="error" and int(r["percent"])==pct and r["baseline"]==name]
            stats=contrast(tables,frame,labels,scores,cuts,pct,name,old)
            if name=="transfer":
                fixed(tables,test,scores,split,old,stats)
    assert [len(t) for t in tables.values()]==[2,54,27,3,1]
    return tables


if __name__=="__main__":
    args=sys.argv[1:]
    if not __debug__ or args not in ([],["--compute"],["--verify-source"]):
        raise SystemExit("Use --compute, --verify-source or no arguments with checks enabled.")
    tables=scan() if args else load(DEST)
    if args==["--compute"]:
        DEST.parent.mkdir(exist_ok=True,parents=True)
        if DEST.exists():
            assert load(DEST)==tables
        save(DEST,tables)
    for key,rows in tables.items():
        if args==["--verify-source"]:
            verify_data("flags_"+key,rows)
        else:
            save_csv("flags_"+key,rows)
    print("Flag composition checked",sum(map(len,tables.values())))
