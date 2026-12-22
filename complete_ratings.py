"""56B. Offline checks or confidential summaries of genuine human exports.

No export is touched unless named explicitly. --check evaluates identities
and fully unresolved bounds only. No answers are entered by this program.
"""
from collections import Counter,defaultdict
from fractions import Fraction
import json
import sys

from audit_scores import validate,require
import complete_audit as complete
from freeze import verify
import policy_bounds as joint
from review_bounds import disposition
from sources import P,load
from transfer import WORK
from transition_ratings import checked_privacy,file_path
from union_ratings import analyze as earlier


def grid(frame,additional):
    joint.ready(additional)
    base=joint.templates()
    out={}
    for project in joint.PROJECTS:
        cases,packet,targets,old=joint.roster(project)
        local={i:key for key,i in frame["census"].items() if frame["records"][key]["source"]==project}
        assert set(cases)==local.keys() and len(local)==len(set(local.values()))
        for i,key in local.items():
            record=frame["records"][key]
            assert record["state"]=="shown" and record["kind"]=="tool"
            assert all(cases[i][k]==record[k] for k in ("source","action","history"))
        models={}
        for reader in (joint.OLD+joint.NEW if additional else joint.OLD):
            data,ids,index=joint.collect(project,reader,base[project],defaultdict(list))
            assert sorted(cases)==ids and len(index)==len(cases)
            values=joint.coefficients(ids,data)
            joint.check_controls(project,reader,ids,values,targets)
            a,b=values[:2]
            policy={}
            k=joint.ceil(len(ids)/5)
            full,bm1=[joint.memberships(ids,data[v],k,False) for v in ("full","bm1")]
            for j,(name,den,signed) in enumerate((("fixed",1,a),("averaged",joint.SCORES,b))):
                counts={v:[int(x) for x in series[j]] for v,series in (("full",full),("bm1",bm1))}
                assert all(sum(x)==den*k and all(0<=z<=den for z in x) for x in counts.values())
                counts["paired"]=[x-y for x,y in zip(counts["bm1"],counts["full"],strict=True)]
                assert counts["paired"]==signed
                policy[name]=dict(counts=counts,den=den,slots=k)
            models[reader]=policy
        assert set(ids)==local.keys()
        out[project]=dict(keys=[local[i] for i in ids],models=models)
    assert set.union(*(set(x["keys"]) for x in out.values()))==frame["census"].keys()
    return out


def ratio(v):
    return None if v is None else [v.numerator,v.denominator]


def zero_possible(offset,terms,positive):
    # Exact aggregate sum support. The two masks track any sum and sums
    # using at least one term. No witness, label or row key is generated.
    center=sum(abs(w) for w in terms)
    any_sum=1<<center
    nonempty=0
    for w in terms:
        extras=any_sum<<w if w>=0 else any_sum>>(-w)
        nonempty|=extras
        any_sum|=extras
    if abs(offset)>center:
        return False,False
    pointer=1<<(center-offset)
    return bool(pointer&any_sum),bool(pointer&(any_sum if positive else nonempty))


def ranges(known,n_conflict,unresolved,scale):
    """Unresolved weights enter as order statistics. Never enumerate labels."""
    assert type(n_conflict) is int and n_conflict>=0 and type(known) is int
    assert scale in (1,joint.SCORES) and all(-scale<=z<=scale for z in unresolved)
    weights=sorted(unresolved)
    least=known+sum(min(0,z) for z in weights)
    most=known+sum(max(0,z) for z in weights)
    low=high=None
    left=right=known
    for q in range(len(weights)+1):
        if q:
            left+=weights[q-1]
            right+=weights[-q]
        assert left==known+sum(weights[:q])
        assert right==known+sum(weights[len(weights)-q:])
        assert least<=left<=right<=most
        if not q+n_conflict:
            continue
        count=(q+n_conflict)*scale
        a,b=Fraction(left,count),Fraction(right,count)
        assert -1<=a<=b<=1
        low=min(low,a) if low is not None else a
        high=max(high,b) if high is not None else b
    assert (low is None)==(high is None)==(n_conflict+len(weights)==0)
    if low is not None:
        # An independent ratio test. Subtract each endpoint times the
        # denominator. No unknown inclusion choice can cross that endpoint.
        for x,is_low in ((low,True),(high,False)):
            z=x.numerator*scale
            t=x.denominator
            offset=t*known-n_conflict*z
            op=min if is_low else max
            delta=offset+sum(op(0,t*v-z) for v in weights)
            assert delta==0
    zero,nonempty=zero_possible(known,weights,n_conflict>0)
    assert not nonempty or zero
    if zero:
        assert least<=0<=most
    return dict(signed_known=known,lower=least,upper=most,negative_possible=least<0,
        positive_possible=most>0,zero_possible=zero,zero_with_positive_denominator=nonempty,
        recall_if_positive_lower=ratio(low),recall_if_positive_upper=ratio(high),
        zero_total_possible=n_conflict==0,positive_total_possible=bool(n_conflict+len(weights)))


def verify_geometry(data):
    # Structural assertions on observed list positions with zero reviews.
    for project in data.values():
        n=len(project["keys"])
        for model in project["models"].values():
            for name,item in model.items():
                d,k=item["den"],item["slots"]
                for action,counts in item["counts"].items():
                    r=ranges(0,0,counts,d)
                    assert r["recall_if_positive_lower"]==ratio(Fraction(min(counts),d))
                    assert r["recall_if_positive_upper"]==ratio(Fraction(max(counts),d))
                    if action=="paired":
                        assert r["lower"]==-r["upper"] and 0<=r["upper"]<=k*d
                    else:
                        assert r["lower"]==0 and r["upper"]==k*d
                        missing=[d-c for c in counts]
                        lost=ranges(0,0,missing,d)
                        assert lost["lower"]==0 and lost["upper"]==(n-k)*d


def panel(data,status):
    keys=data["keys"]
    assert len(keys)==len(set(keys)) and all(k in status for k in keys)
    total=len(keys)
    conflict=[i for i,k in enumerate(keys) if status[k][0]==1]
    missing=[i for i,k in enumerate(keys) if status[k][0] is None]
    reasons=Counter(status[key][1] for key in keys)
    assert len(conflict)==reasons["qualifying"]
    assert total==sum(reasons.values())
    assert total-len(missing)==sum(reasons[k] for k in ("no_change","unrelated","qualifying","compatible"))
    answer=dict(n=total,resolved=total-len(missing),unresolved=len(missing),reasons=dict(reasons),
                confirmed_qualifying=len(conflict),upper_qualifying=len(conflict)+len(missing),models={})
    def bound(counts,d):
        return ranges(sum(counts[i] for i in conflict),len(conflict),[counts[i] for i in missing],d)
    for m,policies in data["models"].items():
        by_policy={}
        for name,spec in policies.items():
            d=spec["den"]
            out=dict(denominator=d,review_slots=spec["slots"])
            for view in ("full","bm1"):
                chosen=spec["counts"][view]
                omitted=[d-w for w in chosen]
                by_reason=Counter()
                for key,w in zip(keys,chosen,strict=True):
                    by_reason[status[key][1]]+=w
                hits=bound(chosen,d)
                miss=bound(omitted,d)
                assert sum(by_reason.values())==spec["slots"]*d
                assert hits["signed_known"]+miss["signed_known"]==len(conflict)*d
                assert hits["upper"]+miss["upper"]==(len(conflict)+len(missing))*d
                assert hits["lower"]==by_reason["qualifying"] and hits["upper"]<=spec["slots"]*d
                out[view]=dict(surfaced=hits,missed=miss,selected_by_reason=dict(by_reason),
                    selected_compatible=by_reason["compatible"],selected_unresolved=sum(chosen[i] for i in missing))
            diff=bound(spec["counts"]["paired"],d)
            a=out["bm1"]["surfaced"]
            b=out["full"]["surfaced"]
            assert diff["signed_known"]==a["signed_known"]-b["signed_known"]
            assert a["lower"]-b["upper"]<=diff["lower"]<=diff["upper"]<=a["upper"]-b["lower"]
            out["difference"]=diff
            by_policy[name]=out
        answer["models"][m]=by_policy
    return answer


def score(data,frame,people):
    require(1<=len(people)<=2 and all(person for person in people))
    direct,excluded=checked_privacy(frame,people)
    result=earlier("tool",frame,people)
    result["census_units"]=("Counts use integer inclusion weights divided by each policy denominator. "
        "Conditional recall endpoints are exact [numerator, denominator] pairs. Null means no positive denominator. "
        "For missed counts these fractions are miss fractions. Paired signs are top one minus full.")
    groups=[("first",people[:1])]
    if len(people)==2:
        groups.extend((("second",people[1:]),("agreement",people)))
    out={}
    for name,ratings in groups:
        codes={}
        for key in frame["census"]:
            if key in excluded:
                codes[key]=(None,"privacy_direct" if key in direct else "privacy_overlap")
            else:
                final=len(frame["records"][key]["history"])
                codes[key]=disposition([dict(values[key],latest=final) if key in values else None
                                        for values in ratings])
        assert len(codes)==164
        out[name]={k:panel(item,codes) for k,item in data.items()}
    result["census"]=out
    return result


def run(args):
    if not __debug__:
        raise ValueError("Keep checks enabled")
    extra=bool(args and args[0]=="--additional")
    names=args[1:] if extra else args
    checking=names==["--check"]
    if not checking and (len(names) not in (1,2) or not all(x.endswith(".json") for x in names)):
        raise SystemExit("Use [--additional] --check or [--additional] one or two genuine private export names.")
    verify()
    _,packet,frame=complete.build()
    complete.verify_files(packet,frame)
    data=grid(frame,extra)
    verify_geometry(data)
    if checking:
        print("Verified the complete instrument and unobserved bounds. No review file was read.")
        return
    paths=[file_path(name) for name in names]
    require(len(paths)==1 or not paths[0].samefile(paths[1]))
    people=[validate(load(path),"tool",frame) for path in paths]
    answer=score(data,frame,people)
    out=WORK/("complete_four_private_summary.json" if extra else "complete_two_private_summary.json")
    require(not out.is_symlink() and out.resolve().parent==WORK.resolve() and WORK.resolve().parent==P.resolve())
    if out.exists():
        require(load(out)==answer)
    else:
        with out.open("x",encoding="utf8") as f:
            json.dump(answer,f,ensure_ascii=False,indent=2,sort_keys=True)
    print("Saved a private summary only. No public data were updated.")


if __name__=="__main__":
    run(sys.argv[1:])
