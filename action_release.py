"""Study 77. Disclosure checks on aggregates. Never open or write a case."""
import re

READERS=("q1","phi","q7","m7")
PROJECTS=("mono","excel")
FRAMES=("all","prefix","different")
ALIASES=("windows","groups")
RATES=("request_pp","swap_pp","gap_pp")
STABILITY=("group_mean_pp","delete_min_pp","delete_max_pp","lo99375_pp","hi99375_pp")
RULES=("positive","strong")
SCORES=("request_score_pp","swap_score_pp","score_gap_pp")
PRIORITY=("strict_flip_pp","ties_pp","possible_flip_pp")
BLOCKS=(("alarm",RATES),("score",SCORES),("priority",PRIORITY))
WORK=("reader","grid","repeat","n","tokens","longest","mean_mass","elapsed_ns",
      "top_tie","repeat_alarm","repeat_priority")
FIELDS=("project","reader","subset","frame")+ALIASES+("alarm",)+RATES+STABILITY+RULES+(
        "score",)+SCORES+("priority",)+PRIORITY


def need(ok):
    if not ok:
        raise ValueError("Check action-order release")


def available(groups):
    return not groups or len(groups)>=3 and len(set(groups))>=2


def safe(items, fields):
    """Require support from distinct windows and groups, even in a complement."""
    for name in fields:
        complement=(lambda x:x==0) if "gap" in name else (lambda x:x!=1)
        for test in (lambda x:x!=0,complement):
            if not available([v["group"] for v in items if test(v[name])]):
                return False
    return True


def check_rates(r):
    need(set(r)==set(FIELDS))
    active=r["frame"]=="shown"
    main=r["subset"]=="all"
    cap={"mono":21,"excel":96}[r["project"]]
    if active:
        n,g=(int(r[k]) for k in ALIASES)
        need(cap>=n>=g>=10 and (not main or cap==n))
        need(not 0<cap-n<3)
    else:
        need(r["frame"]=="withheld" and all(r[k]=="" for k in ALIASES))
    for name,fields in BLOCKS:
        view=r[name]=="shown"
        need(view and active or r[name]=="withheld")
        extra=STABILITY+RULES if name=="alarm" else ()
        if not view:
            need(all(r[k]=="" for k in fields+extra))
            continue
        for k in fields+(STABILITY if name=="alarm" and main else ()):
            need(bool(re.fullmatch(r"-?\d+\.\d",r[k])) and abs(float(r[k]))<=100)
        a,b,c=(round(10*float(r[k])) for k in fields)
        need(min(a,b)>=0)
        if name=="priority":
            need(c>=max(a,b) and abs(a+b-c)<=1)
        else:
            need(abs(a-b-c)<=1)
        if name=="alarm":
            if main:
                group,low,high,l,u=(float(r[k]) for k in STABILITY)
                need(low<=high and l<=u and low<=float(r["gap_pp"])<=high)
                need(all(r[k] in ("yes","no") for k in RULES))
                need((c<=0 or r["positive"]=="yes") and (c>=0 or r["positive"]=="no"))
                if r["strong"]=="yes":
                    need(r["positive"]=="yes" and low>=0 and l>=0)
                else:
                    need(c<=0 or min(low,l)<=0)
            else:
                need(all(r[k]=="" for k in extra))

def guard(tables):
    import itertools
    need(set(tables)=={"rates","work"})
    data=tables["rates"]
    need(len(data)==24 and len(tables["work"])==4)
    need(set((v["project"],v["reader"],v["subset"]) for v in data)==
         set(itertools.product(PROJECTS,READERS,FRAMES)))
    sizes={}
    for r in data:
        check_rates(r)
        key=r["project"],r["subset"]
        values=r["frame"],r["windows"],r["groups"]
        need(sizes.setdefault(key,values)==values)
    need(set(z["reader"] for z in tables["work"])==set(READERS))
    for z in tables["work"]:
        need(tuple(z)==WORK and (z["grid"],z["repeat"],z["n"])==("15144","1262","16406"))
        need(int(z["elapsed_ns"])>0 and 0<int(z["tokens"])<=16406*int(z["longest"])<=16406*3072)
        need(re.fullmatch(r"[01]\.\d{6}",z["mean_mass"]) and 0<=float(z["mean_mass"])<=1.00002)
        need(all(z[k] in ("present","absent") for k in WORK[-3:]))
    return True
