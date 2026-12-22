"""Independent aggregate checks for Protocol 44.

Run with python -S reproduce_readers.py in this checkout. All denominators
come from the fixed protocol. No model calls or private inputs are needed.
The bootstrap, sorting and deletion steps themselves need private scores.
"""
from fractions import Fraction

from alarm_volume import read
from reproduce_capacity import SIZE,close,numbers,quota_check,require,unique

REQUESTS={"pilot":(147,29),"mono":(58,16),"excel":(264,44)}
ROWS={"alarms":6,"work":6,"curve":486,"summary":12,"limits":12,"deletion":12,
      "volume":6,"starts":6,"load":24,"rules":12}


def tally(moves,n,offset=None):
    require(int(moves["edges"])==1440,"All directed adjacent pairs")
    for kind in ("swap","evidence"):
        inc,dec,net,both,total=[int(moves[kind+"_"+k]) for k in
                                 ("gained","lost","movement","both_ways","flips")]
        require(0<=net<=total<=1440*n and both>=0 and both%2==0 and
                inc+dec==net+both==total and abs(inc-dec)<=net,"Partition of changes")
        if kind=="swap":
            require(inc==dec and net%2==0,"Reverse edge accounting")
        else:
            require(all(v%3==0 for v in (inc,dec,net,both,total)),"Evidence at three neighbors")
            if offset is not None:
                require(inc-dec==3*offset,"Evidence volume change")


def panel(t,frame,reader):
    n,g=SIZE[frame]
    unique_requests,sessions=REQUESTS[frame]
    key=dict(reader=reader,frame=frame,n=n)
    work=unique(t["work"],**key,complete=n,overflow=0,logical=960*n,distinct=480*unique_requests)
    h=480*unique_requests
    tokens,direct,largest=numbers(work,"logical_tokens distinct_tokens longest")
    require(0<largest<=3072 and h<=direct<=largest*h and
            960*n-h<=tokens-direct<=largest*(960*n-h),"Scored token totals and truncation")
    require(0<=float(work["median_mass"])<=1.00001 and all(0<=v<=960*n for v in
            numbers(work,"tied_choices half_equalities mass_below_half")),"Choice diagnostics")
    alarm=unique(t["alarms"],**key,groups=g,sessions=sessions,displays=480)
    wide,short,ev=numbers(alarm,"wide adjacent evidence")
    require(0<=wide<=2*240*240*n and 0<=short<=1440*n and 0<=ev<=480*n and
            wide%2==short%2==0,"Binary changes")
    dg=Fraction(short-3*ev,1440*n)
    close(alarm["adjacent_gap"],dg)
    close(alarm["wide_gap"],Fraction(wide-479*ev,480*479*n))
    if frame=="pilot":
        require(alarm["lower9875"]==alarm["upper9875"]=="","Pilot is descriptive")
    else:
        require(-1<=float(alarm["lower9875"])<=float(alarm["upper9875"])<=1,"Interval support")
    raw=unique(t["volume"],**key,edges=1440,swap_flips=short,evidence_flips=3*ev)
    tally(raw,n)
    matched=unique(t["starts"],**key,edges=1440)
    zero,all_,active,positions=numbers(matched,"empty_starts full_starts eligible_starts selected_slots")
    require(min(zero,all_,active)>=0 and zero+all_+active==480 and positions%3==0 and
            n*all_+active<=positions//3<=n*all_+(n-1)*active,"Starting sizes")
    for op in ("swap","evidence"):
        a=int(matched[op+"_flips"])
        require(0<=a<=3*active*n and a%2==0 and abs(a-int(raw[op+"_flips"]))<=int(raw[op+"_movement"])
                and 0<=int(matched[op+"_ties"])<=active*3,"Count restoration")
        close(matched[op+"_fraction"],Fraction(a,1440*n))
        if active:
            close(matched[op+"_eligible"],Fraction(a,3*active*n))
        else:
            require(matched[op+"_eligible"]=="","No eligible starts")
    if frame=="pilot":
        return
    k=(n+4)//5
    anchor=unique(t["curve"],frame="pilot",reader=reader,main=1)
    for name in ("half","pilot_full","pilot_each"):
        policy=dict(**key,policy=name,slots=k)
        volumes={}
        for view in ("full","bm1"):
            item=unique(t["load"],**policy,view=view)
            lo,hi,total,err=numbers(item,"minimum maximum total absolute_error")
            over,at,under=numbers(item,"over at_quota under")
            require(0<=lo<=hi<=n and min(over,at,under)>=0 and over+at+under==480 and
                    480*lo<=total<=480*hi and (err+total-480*k)%2==0,"Advance load")
            excess=(err+total-480*k)//2
            require(over<=excess<=over*max(0,hi-k) and under<=err-excess<=under*max(0,k-lo)
                    and 0<=int(item["threshold_equalities"])<=480*n,"Overages and shortfalls")
            if name=="half":
                require(item["pilot_tied_displays"]=="","No fitted threshold")
                if view=="full":
                    require(total*3==positions and (lo==0)==bool(zero) and (hi==n)==bool(all_),
                            "Original workload")
            else:
                tie="retrieved_ties" if view=="bm1" and name=="pilot_each" else "full_ties"
                require(item["pilot_tied_displays"]==anchor[tie],"Pilot ties")
                if view=="full" and name=="pilot_each":
                    previous=unique(t["load"],**key,policy="pilot_full",view=view)
                    require(all(item[c]==previous[c] for c in item if c!="policy"),"Same full-view rule")
            volumes[view]=total
        rule=unique(t["rules"],**policy,groups=g)
        tally(rule,n,volumes["bm1"]-volumes["full"])
        if name=="half":
            require(all(rule[c]==v for c,v in raw.items()),"0.50 cross-check")
        check_deletion(rule,"higher equal lower")
    for edit in ("neighbor","presentation"):
        check_deletion(unique(t["deletion"],**key,edit=edit),"positive same negative")
    slots=unique(t["summary"],**key,edit="neighbor",slots=k)
    tie=unique(t["limits"],**key,edit="neighbor",slots=k)
    drop=unique(t["deletion"],**key,edit="neighbor",slots=k)
    return (dg>0,int(slots["changed"])<3*int(slots["evidence"]),
            int(tie["upper_replaced"])<3*int(tie["lower_evidence"]),int(drop["negative"])==g)


def check_deletion(z,keys):
    lo,hi=map(float,[z["minimum"],z["maximum"]])
    up,eq,down=numbers(z,keys)
    require(min(up,eq,down)>=0 and up+eq+down==int(z["groups"]) and -1<=lo<=hi<=1 and
            (hi>0)==bool(up) and (lo<0)==bool(down) and (not eq or lo<=0<=hi),
            "Deletion range and signs")


def run():
    t={k:read("readers_"+k) for k in ROWS}
    require({k:len(v) for k,v in t.items()}==ROWS,"All ten tables")
    tests=[]
    for model in ("q7","m7"):
        for frame in SIZE:
            quota_check(t,frame,model,"noncyclic")
            res=panel(t,frame,model)
            if frame!="pilot":
                tests.append(res)
    require(len(tests)==4,"Four transfer panels")
    outcomes=tuple(sum(values) for values in zip(*tests,strict=True))
    print("7B panels meeting each condition out of four (cutoff, list, ties, deletion)",outcomes)
    return outcomes


if __name__=="__main__":
    run()
