"""Check every released budget, and independently rebuild the 0.50 decomposition.

Run with python -S reproduce_capacity.py from the public repository.
No models, network, identifiers or private files are used.
"""
from collections import Counter
from fractions import Fraction

from alarm_volume import CYCLIC,check,read

SIZE={"pilot":(82,28),"mono":(29,16),"excel":(135,42)}
FAMILIES={"noncyclic":480,"cyclic":96,"balanced":576}
MODELS=("q1","phi")


def require(condition,description):
    if not condition:
        raise ValueError(description)


def close(value,expected):
    require(abs(float(value)-float(expected))<1e-12,"Published rounding or denominator")


def matches(r,key):
    return all(r[k]==str(v) for k,v in key.items())


def unique(table,**kw):
    rows=[r for r in table if matches(r,kw)]
    require(len(rows)==1,"Expected one row")
    return rows[0]


def numbers(row,fields):
    return [int(row[k]) for k in fields.split()]


def quota_check(t,frame,reader,family):
    n,g=SIZE[frame]
    k=(n+4)//5
    d=FAMILIES[family]
    fields=dict(frame=frame,reader=reader,family=family,n=n,groups=g,displays=d)
    series=[r for r in t["curve"] if matches(r,fields)]
    require([int(r["slots"]) for r in series]==list(range(1,n)),"Continuous quota range")
    main=unique(series,main=1)
    require(main["slots"]==str(k),"20 percent budget")
    for row in series:
        size,display,ev,ta,tb,m=numbers(row,"slots presentation evidence full_ties retrieved_ties active")
        limit=min(size,n-size)
        require(0<=display<=d*(d-1)*limit and display%2==0 and 0<=ev<=d*limit,"Replacement counts")
        require(0<=ta<=d and 0<=tb<=d and 0<=m<=n and m!=1 and
                row["withheld"] in ("0","1") and (m!=2 or row["withheld"]=="1"),"Selection accounting")
        if family=="balanced":
            require(row["neighbor"]=="","No single swap for a schedule")
        else:
            count=int(row["neighbor"])
            require(0<=count<=3*d*limit and count%2==0,"Directed swap total")
        if row["withheld"]=="1":
            require(not row["positive_mass"],"Inclusion mass suppression")
        else:
            lim=int(row["positive_mass"])
            require(0<=lim<=ev and m<=2*lim and (m==0)==(lim==0),"Inclusion bound")
    for edit in (("presentation",) if family=="balanced" else ("presentation","neighbor")):
        factor=(d-1 if edit=="presentation" else 3)
        key=dict(**fields,slots=k,edit=edit)
        s=unique(t["summary"],**key)
        comparisons=d*factor
        require(int(s["comparisons"])==comparisons and main[edit]==s["changed"] and
                main["evidence"]==s["evidence"] and main["active"]==s["active"],"Summary identity")
        hits,lost=numbers(s,"changed evidence")
        close(s["share"],Fraction(hits,k*comparisons))
        close(s["evidence_share"],Fraction(lost,k*d))
        change=Fraction(hits-factor*lost,k*comparisons)
        close(s["gap"],change)
        if main["positive_mass"]:
            close(s["bound"],Fraction(int(main["positive_mass"]),d))
        else:
            require(not s["bound"],"Missing mass")
        signs=Counter()
        for r in series:
            delta=int(r[edit])-factor*int(r["evidence"])
            signs["positive" if delta>0 else "negative" if delta<0 else "same"]+=1
        require(all(int(s[f])==signs[f] for f in ("positive","same","negative")),"All budget signs")
        require(int(s["footrule"])==2*sum(int(r[edit]) for r in series) and
                int(s["evidence_footrule"])==2*sum(int(r["evidence"]) for r in series),"Rank distance sums")
        lim=unique(t["limits"],**key)
        a,b,c,v=numbers(lim,"lower_replaced upper_replaced lower_evidence upper_evidence")
        require(0<=a<=hits<=b<=comparisons*k and 0<=c<=lost<=v<=k*d,"Pairwise tie envelope")
        close(lim["lower_gap"],Fraction(a-v*factor,k*comparisons))
        close(lim["upper_gap"],Fraction(b-c*factor,k*comparisons))
        if not sum(numbers(main,"full_ties retrieved_ties")):
            require(a==b and c==v,"No interval when there are no ties")
        delete=unique(t["deletion"],**key)
        require(sum(numbers(delete,"positive same negative"))==g and
                0<int(delete["min_slots"])<=int(delete["max_slots"])<=k and
                -1<=float(delete["minimum"])<=float(delete["maximum"])<=1,"Deletion counts")
        if family=="noncyclic" and frame!="pilot" and reader in MODELS:
            direction=1 if edit=="presentation" and reader=="q1" else -1
            require(direction*change>0 and all(direction*float(row[field])>0 for row,field in
                    ((lim,"lower_gap"),(lim,"upper_gap"),(delete,"minimum"),(delete,"maximum"))),
                    "Reported directions and sensitivity limits")
        if family=="balanced" and frame!="pilot":
            require(change<0,"Balanced transfer comparisons")


def check_rules(t,edges,frame,reader):
    n,g=SIZE[frame]
    k=(n+4)//5
    origin=dict(frame=frame,reader=reader,n=n)
    raw=unique(t["volume"],**origin)
    outcome=unique(t["starts"],**origin)
    active=int(outcome["eligible_starts"])
    selected=[r for r in edges if r["project"]==frame and r["reader"]==reader and r["assignment"] not in CYCLIC]
    require(len(selected)==1440 and int(outcome["edges"])==1440,"Number of starting edges")
    for step,tag in [(0,"empty_starts"),(n,"full_starts")]:
        require(3*int(outcome[tag])==sum(int(r["before"])==step for r in selected),"Saturated displays")
    require(sum(numbers(outcome,"empty_starts full_starts eligible_starts"))==480 and
            int(outcome["selected_slots"])==sum(int(r["before"]) for r in selected),"Matched volume")
    for op in ("swap","evidence"):
        flips=int(outcome[op+"_flips"])
        require(flips%2==0 and 0<=flips<=active*3*n,"Start replacement accounting")
        require(abs(flips-int(raw[op+"_flips"]))<=int(raw[op+"_movement"]),"Set-size bound")
        close(outcome[op+"_fraction"],Fraction(flips,1440*n))
        close(outcome[op+"_eligible"],Fraction(flips,active*3*n))
        require(0<=int(outcome[op+"_ties"])<=3*active,"Edited boundary ties")
    if frame=="pilot":
        return
    require(int(raw["swap_movement"])>int(raw["evidence_movement"]) and
            int(raw["swap_both_ways"])<int(raw["evidence_both_ways"]) and
            int(outcome["swap_flips"])<int(outcome["evidence_flips"]),"All four directions")
    full_errors=[]
    for policy in ("half","pilot_full","pilot_each"):
        where=dict(**origin,policy=policy,slots=k)
        records={view:unique(t["load"],**where,view=view) for view in ("full","bm1")}
        for view,z in records.items():
            left,center,right=numbers(z,"under at_quota over")
            lo,hi,total,err=numbers(z,"minimum maximum total absolute_error")
            require(left+center+right==480 and 0<=lo<=hi<=n and 480*lo<=total<=480*hi,
                    "Review load distribution")
            require(abs(total-480*k)<=err<=480*max(abs(hi-k),abs(lo-k)) and (err+total-480*k)%2==0,
                    "Load error bounds and parity")
            excess=(err+total-480*k)//2
            deficit=err-excess
            require(right<=excess<=right*max(0,hi-k) and left<=deficit<=left*max(0,k-lo),
                    "Budget misses")
            require(0<=int(z["threshold_equalities"])<=480*n,"Boundary equalities")
            if policy=="half":
                field="before" if view=="full" else "top"
                counts=[int(r[field]) for r in selected]
                require([min(counts),max(counts),sum(counts),sum(abs(c-k) for c in counts)]==
                        [lo,hi,3*total,3*err],"Original volumes by display")
                require([sum(c<k for c in counts),counts.count(k),sum(c>k for c in counts)]==
                        [3*left,3*center,3*right],"Original quota balance")
                require(z["pilot_tied_displays"]=="","Original rule has no fitted boundary")
            else:
                pilot=unique(t["curve"],frame="pilot",family="noncyclic",reader=reader,main=1)
                field="retrieved_ties" if view=="bm1" and policy=="pilot_each" else "full_ties"
                require(z["pilot_tied_displays"]==pilot[field],"Pilot boundary cross-check")
        full_errors.append(int(records["full"]["absolute_error"]))
        rule=unique(t["rules"],**where)
        require(sum(numbers(rule,"higher equal lower"))==int(rule["groups"])==g and
                -1<=float(rule["minimum"])<=float(rule["maximum"])<=1,"Advance deletion")
        require(int(rule["edges"])==1440,"Directed edges")
        if policy=="half":
            require(all(rule[key]==value for key,value in raw.items()),"Preexisting flips")
        else:
            require(int(rule["swap_flips"])<int(rule["evidence_flips"]) and int(rule["lower"])==g,
                    "Operational directional result")
        for op in ("swap","evidence"):
            a,b,c,u,v=(int(rule[op+"_"+name]) for name in ("gained","lost","movement","both_ways","flips"))
            expected=0 if op=="swap" else 3*(int(records["bm1"]["total"])-int(records["full"]["total"]))
            require(a-b==expected and abs(expected)<=c and a+b==c+u==v and u%2==0,"Flip accounting")
    require(full_errors[1]==full_errors[2]<full_errors[0],"Pilot load deviation")


def run():
    require(__debug__,"Run Python without -O to retain arithmetic assertions")
    check()
    expected={"curve":1458,"summary":30,"limits":30,"deletion":30,
              "volume":6,"rules":12,"load":24,"starts":6}
    t={k:read("capacity_"+k) for k in expected}
    require({k:len(v) for k,v in t.items()}==expected,"Table lengths")
    edges=read("adjacent_edges")
    for frame in SIZE:
        for reader in MODELS:
            for family in FAMILIES:
                quota_check(t,frame,reader,family)
            check_rules(t,edges,frame,reader)
    print("All 1458 quotas, 30 tie envelopes, geometry checks and advance-threshold summaries agree.")


if __name__=="__main__":
    run()
