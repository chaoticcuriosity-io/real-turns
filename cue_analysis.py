"""76. Paired recognition of the visible instruction and its absence.

The automatic targets concern the screened correction only. Neither the
screen nor the filter adjudicates an actual action or any human intent.
"""
import sys

import cue_visibility as s
from freeze import verify
import govern as g
from mask_jobs import PLACEMENTS,REPEATS,export,intervals,points,protect,work
from request_analysis import assess

RANKS=(63,4938)
BLANK=dict(boot_lo="",boot_hi="",drop_lo="",drop_hi="")


def earlier(m,rows):
    # Only previously public margins are used to set disclosure minima.
    old=s.old.load_finished(m,rows)
    primary=[r for r in rows if r["frame"]=="direction"]
    available={}
    totals=[]
    for w in s.old.REQUESTS:
        checked={}
        for r in primary:
            ans=[old[s.old.make_tag(m,r["id"],w,"enum",v)]["answer"] for v in s.old.VIEWS]
            checked[r["id"]]=assess(r,ans)
            if w=="explicit":
                for v,a in zip(s.VIEWS,ans[:2],strict=True):
                    available[r["id"],v]=a in ("A","B")
        totals.append(checked)
    t,u=totals
    assert len(available)==148 and sum(v["strict"] for v in u.values())==12
    assert sum(v["unsupported"] for v in u.values())==62
    net=sum(u[i]["visible"]-t[i]["visible"] for i in t)
    assert net=={"q32":53,"ll70":0}[m]
    minimum=max(sum(v["generous"] for v in u.values()),net+sum(v["generous"] for v in t.values()))
    assert minimum=={"q32":72,"ll70":12}[m]
    assert minimum<=sum(available[r["id"],"latest"] for r in primary)
    intervals([(r["cluster"],u[r["id"]]["strict"]-t[r["id"]]["strict"]) for r in primary],RANKS)
    return available,minimum


def panel(m,rows):
    stored=s.finished(m,rows)
    lookup={cell:stored[k]["answer"] for k,cell,r in s.cells(m,rows)}
    assert len(stored)==len(lookup)==s.CALLS
    return lookup,work(m,stored,s.CALLS)


def joint(lookup,record,ref,form,pos):
    i=record["id"]
    options=list(s.choices(record["frame"]))
    present=tuple(lookup[i,"latest",form,pos,t] for t in REPEATS)
    prior=tuple(lookup[i,"earlier",form,pos,t] for t in REPEATS)
    assert len(present)==len(prior)==2 and ref in options[:2]
    assert all(v in (*options,g.INVALID) for v in (*present,*prior))
    right=present==(ref,ref)
    absent=prior==("absent","absent")
    joint=right and absent
    potential=(set(present)<={ref,g.INVALID} and set(prior)<={"absent",g.INVALID})
    assert int(joint)<=int(potential)
    release=lambda z:z[0]==z[1] and z[0] in options[:2]
    return dict(passed=int(joint),possible=int(potential),right=int(right),absent=int(absent),
                latest=int(release(present)),earlier=int(release(prior)))


def audit(lookup,r,ref,form,pos,result):
    # Derive the reference-independent filter and all success indicators
    # a second way. Invalid answers leave unknown components only.
    eligible={}
    hits={}
    wrong=0
    for v,rule in (("latest",ref),("earlier","absent")):
        seq={lookup[r["id"],v,form,pos,k] for k in (1,2)}
        hits[v]=seq=={rule}
        wrong+=len(seq-{rule,g.INVALID})
        eligible[v]=int(len(seq)==1 and seq.isdisjoint({"absent","unclear",g.INVALID}))
    assert result==dict(passed=int(all(hits.values())),possible=int(not wrong),
                        right=int(hits["latest"]),absent=int(hits["earlier"]),**eligible)


def compare(frame,m,rows,form,pos,hidden,shown):
    n,groups=s.FRAMES[frame]
    assert n==len(rows)==len(hidden)==len(shown) and set(hidden)==set(shown)
    assert groups==len({r["cluster"] for r in rows})
    def total(d,k):
        return sum(j[k] for j in d.values())
    a,b=total(hidden,"passed"),total(shown,"passed")
    diff=a-b
    low=a-total(shown,"possible")
    high=total(hidden,"possible")-b
    correct=total(hidden,"right")-total(shown,"right")
    assert -n<=low<=diff<=high<=n
    assert a-n<=correct<=n-b
    pairs=[]
    for r in rows:
        i=r["id"]
        pairs.append((r["cluster"],hidden[i]["passed"]-shown[i]["passed"]))
    assert sum(x for k,x in pairs)==diff
    primary=(frame,form,pos)==("direction","listed","after")
    uncertain=intervals(pairs,RANKS) if primary else BLANK
    return dict(frame=frame,reader=m,form=form,shown=pos,n=n,groups=groups,
                hidden_ok=a,shown_ok=b,net=diff,net_low=low,net_high=high,
                points=points(diff,n),visible_change=correct,
                criterion=int(20*low>=n and correct>=0) if primary else "",**uncertain)


def removals(m,hidden,available,minimum):
    n=len(hidden)
    assert n==74 and set(available)=={(i,v) for i in hidden for v in s.VIEWS}
    changes={}
    for v in s.VIEWS:
        old={i for i in hidden if available[i,v]}
        keep={i for i in hidden if hidden[i][v]}
        changes[v]=len(old-keep)
        assert changes[v]==sum(int(available[i,v] and not cell[v]) for i,cell in hidden.items())
    assert sum(available[i,"earlier"] for i in hidden)==62
    guarded=protect(changes,n)
    # Do not add a stronger lower bound to the protected 47 definite
    # margin on latest. The public lower bound uses only 47's generous
    # counts and net change in correct judgments.
    withheld=guarded["latest_lo"]>minimum
    if withheld:
        guarded={k:"" for k in guarded}
    return dict(reader=m,n=n,withheld=int(withheld),**guarded)


def compute(rows,raw,previous):
    out={"cue_work":[],"cue_pairs":[],"cue_diagnostics":[],"cue_filter":[]}
    panels={m:panel(m,rows) for m in g.MODELS}
    for m,(lookup,counts) in panels.items():
        out["cue_work"].append(counts)
        for frame,(n,groups) in s.FRAMES.items():
            selected=[r for r in rows if r["frame"]==frame]
            assert len(selected)==n
            for form in s.FORMS:
                answers={}
                for pos in PLACEMENTS:
                    d={}
                    for r in selected:
                        ref=s.target(frame,raw[r["id"]])
                        result=joint(lookup,r,ref,form,pos)
                        audit(lookup,r,ref,form,pos,result)
                        d[r["id"]]=result
                    answers[pos]=d
                    totals={key:sum(q[key] for q in d.values()) for key in ("absent","earlier")}
                    assert sum(totals.values())<=n
                    out["cue_diagnostics"].append(dict(frame=frame,reader=m,form=form,placement=pos,n=n,
                                                       **protect(totals,n)))
                for pos in ("after","before"):
                    out["cue_pairs"].append(compare(frame,m,selected,form,pos,answers["hidden"],answers[pos]))
                if frame=="direction" and form=="listed":
                    out["cue_filter"].append(removals(m,answers["hidden"],*previous[m]))
    assert list(map(len,out.values()))==[2,24,36,2]
    assert sum(r["calls"] for r in out["cue_work"])==5856
    assert sum(r["criterion"]!="" for r in out["cue_pairs"])==2
    return out


def main(args):
    if not __debug__ or args not in ([],["--earlier"]):
        raise SystemExit("Use --earlier for 47 only or no flag for the final analysis")
    verify()
    rows,raw=s.selected()
    previous={m:earlier(m,rows) for m in g.MODELS}
    if args:
        print("Checked 47 pairs, public lower bounds and earlier resampling inputs. No new scores.")
        return
    export(compute(rows,raw,previous))


if __name__=="__main__":
    main(sys.argv[1:])
