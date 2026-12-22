"""Study 78. A standard-library release boundary for the position audit.

Only project by reader margins, linked releases and banded diagnostics.
Run python -S missing_release.py from the repository to check released data.
"""
import csv
from itertools import product
from pathlib import Path

PROJECTS = {"pi":(65,17), "mono":(19,9), "excel":(103,33)}
READERS = ("q32","ll70")
ORIENTATIONS = ("start","end")
VIEWS = ("full","one","two","retrieved")
DETAILS = "end_only start_only equal_groups min_delete max_delete low9875 high9875".split()
BANDS = "attempts_low attempts_high events_low events_high rate_low rate_high".split()
KEYS = "project reader n groups".split()
HEADERS = dict(
    positions=KEYS+"view always_absent start end net reliability improvement detail".split()+DETAILS,
    diagnostics=KEYS+"view orientation condition detail".split()+BANDS,
    work=KEYS+"attempts invalid missing_cost max_input output service_ns requests_per_second input_tokens".split())
SIZE = 10_000_000


def decimal(value):
    return format(value,".7f") if value is not None else ""


def block(n,x):
    """Last block takes a short remainder. Both ends are included."""
    assert n >= 10 and 0 <= x <= 4*n
    first = min(x//5,(4*n+1)//5-1)*5
    return first, (4*n if first+9 > 4*n else first+4)


def check_blocks():
    for n,g in PROJECTS.values():
        assert n>=10 and g>=5
        blocks = sorted({block(n,x) for x in range(4*n+1)})
        assert [k for a,b in blocks for k in range(a,b+1)] == list(range(4*n+1))
        assert all(5<=b-a+1<=9 and a%5==0 for a,b in blocks)
        assert all(block(n,k)==(a,b) for a,b in blocks for k in range(a,b+1))


def protect(n,good,absent):
    """Link all views before releasing any pairing or cluster statistic."""
    sizes = []
    def compare(a,b):
        # Include both directions, discordance, and the intersection.
        sizes.extend(map(len,(a,b,a-b,b-a,a^b,a&b,a|b)))
    for v in VIEWS:
        compare(good[v,"start"],good[v,"end"])
    for key in (*ORIENTATIONS,"always"):
        lookup = absent if key=="always" else {v:good[v,key] for v in VIEWS}
        assert lookup["retrieved"] == lookup["one"] & lookup["two"]
        compare(lookup["one"],lookup["two"])
        for v in ("one","two"):
            # A single member lost within a successful subset also triggers masking.
            subset = len(lookup[v])
            both = len(lookup["retrieved"])
            assert both <= subset
            sizes.extend((both,subset-both))
    return any(k in (1,n-1) for k in sizes)


def permitted(d):
    if d["proposals"] < 10 or d["groups"] < 5:
        return False
    assert d["groups"] <= d["proposals"] <= d["attempts"]
    for total,key in ((d["events"],"event_support"),
                      (d["attempts"]-d["events"],"complement_support")):
        assert 0 <= d[key] <= min(total,d["proposals"]) and bool(d[key])==bool(total)
        if d[key] == 1:
            return False
    return True


def ratios(a,b,x,y):
    """Outward rounding at seven decimal places, using integers at both ends."""
    assert 0 < a <= b and 0 <= x <= y and x <= b
    return decimal(((SIZE*x)//b)/SIZE), decimal(min(SIZE,(SIZE*y+a-1)//a)/SIZE)


def export(panels):
    result = {key:[] for key in HEADERS}
    for p in panels:
        w = p["work"]
        keys = {k:w[k] for k in KEYS}
        n = keys["n"]
        result["work"].append(w)
        for r in p["positions"]:
            paired = r["view"]=="retrieved"
            show = paired and not p["protect"]
            tag = ("shown" if show else "withheld") if paired else "margin"
            row = {k:r[k] for k in HEADERS["positions"] if k not in DETAILS+["detail"]}
            row.update(detail=tag)
            for k in DETAILS:
                row[k] = (r[k] if k in DETAILS[:2] else decimal(r[k])) if show else ""
            result["positions"].append(row)
        # One decision for all eight rows, including both presence conditions.
        show = all(permitted(d) for d in p["diagnostics"])
        for d in p["diagnostics"]:
            row = dict(**keys,view=d["view"], orientation=d["orientation"], condition=d["condition"],
                       detail="bands" if show else "withheld")
            if show:
                a,b = block(n,d["attempts"])
                x,y = block(n,d["events"])
                lo,hi = ratios(a,b,x,y)
                assert float(lo) <= d["events"]/d["attempts"] <= float(hi)
                row.update(zip(BANDS,(a,b,x,y,lo,hi),strict=True))
            else:
                row.update(dict.fromkeys(BANDS,""))
            result["diagnostics"].append(row)
    return result


def read(base):
    tables = {}
    for name in HEADERS:
        with (base/("missing_"+name+".csv")).open(encoding="utf-8-sig",newline="") as f:
            tables[name] = list(csv.DictReader(f))
    return tables


def check_positions(p,r):
    n,g = PROJECTS[p]
    for v,z in r.items():
        start,end,diff = (int(z[k]) for k in ("start","end","net"))
        assert end-start==diff and min(start,end)>=0 and max(start,end)<=n
        assert 0<=int(z["always_absent"])<=n
        assert z["reliability"]==(str(int(10*end>=9*n)) if p!="pi" and v in ("full","retrieved") else "")
        assert z["improvement"]==(str(int(10*diff>=n)) if p!="pi" and v=="retrieved" else "")
        if v!="retrieved":
            assert z["detail"]=="margin" and all(z[k]=="" for k in DETAILS)
        elif z["detail"]=="shown":
            up,down = (int(z[k]) for k in DETAILS[:2])
            assert 0<=up<=min(n-start,end) and 0<=down<=min(n-end,start)
            assert up-down==diff and not {up,down,up+down,start+up,start-down}&{1,n-1}
            assert -1<=float(z["equal_groups"])<=1
            assert -1<=float(z["min_delete"])<=round(diff/n,7)<=float(z["max_delete"])<=1
            if g>=10:
                assert -1<=float(z["low9875"])<=float(z["high9875"])<=1
            else:
                assert z["low9875"]==z["high9875"]==""
        else:
            assert z["detail"]=="withheld" and all(z[k]=="" for k in DETAILS)
    assert int(r["full"]["always_absent"])==0
    assert r["retrieved"]["always_absent"]==r["two"]["always_absent"]
    if r["retrieved"]["detail"]=="shown":
        assert all(int(z[k]) not in (1,n-1) for z in r.values() for k in ORIENTATIONS)
    for x in (*ORIENTATIONS,"always_absent"):
        one,two,both = (int(r[v][x]) for v in ("one","two","retrieved"))
        assert max(0,one+two-n)<=both<=min(one,two)
        if r["retrieved"]["detail"]=="shown":
            assert not {one,two,both,one-both,two-both,one+two-2*both,one+two-both}&{1,n-1}


def check_diagnostics(p,m,lookup):
    n,g = PROJECTS[p]
    tags = set()
    for v,ori in product(("one","two"),ORIENTATIONS):
        bounds = []
        for c in ("absent","present"):
            d = lookup[p,m,v,ori,c]
            tags.add(d["detail"])
            if d["detail"]=="withheld":
                assert all(d[k]=="" for k in BANDS)
                continue
            assert d["detail"]=="bands"
            a,b,x,y = (int(d[k]) for k in BANDS[:4])
            assert block(n,a)==(a,b) and block(n,x)==(x,y)
            assert ratios(a,b,x,y)==(d["rate_low"],d["rate_high"])
            assert b>=20 and 0<=float(d["rate_low"])<=float(d["rate_high"])<=1
            other = lookup[p,m,v,"start",c]
            assert all(d[k]==other[k] for k in BANDS[:2])
            bounds.append((a,b))
        if bounds:
            assert sum(a for a,b in bounds)<=4*n<=sum(b for a,b in bounds)
    assert len(tags)==1


def audit(raw):
    """Check non-private identities before writing files and on a CSV replay."""
    assert __debug__ and set(raw)==set(HEADERS)
    check_blocks()
    by = {}
    for name,header in HEADERS.items():
        cols = dict(positions=["view"],work=[],diagnostics=["view","orientation","condition"])[name]
        conditions = dict(positions=(VIEWS,),work=(),diagnostics=(("one","two"),ORIENTATIONS,("absent","present")))
        by[name] = {}
        for r in raw[name]:
            assert list(r)==header
            x = {k:"" if v is None else str(v) for k,v in r.items()}
            assert (int(x["n"]),int(x["groups"]))==PROJECTS[x["project"]]
            key = tuple(x[k] for k in ["project","reader"]+cols)
            assert key not in by[name]
            by[name][key] = x
        assert set(by[name])==set(product(PROJECTS,READERS,*conditions[name]))
    for p,m in product(PROJECTS,READERS):
        n,g = PROJECTS[p]
        w = by["work"][p,m]
        assert int(w["attempts"])==24*n
        assert all(0<=int(w[k])<=24*n for k in ("invalid","missing_cost"))
        assert 0<=int(w["input_tokens"])<=int(w["max_input"])*24*n
        if not int(w["missing_cost"]):
            assert all(int(w[k])>0 for k in ("service_ns","input_tokens","output"))
        ns = int(w["service_ns"])
        assert ns>=0 and w["requests_per_second"]==decimal(24*n*1e9/ns if ns else None)
        r = {v:by["positions"][p,m,v] for v in VIEWS}
        for v,z in r.items():
            assert all(z["always_absent"]==by["positions"][p,b,v]["always_absent"] for b in READERS)
        check_positions(p,r)
        check_diagnostics(p,m,by["diagnostics"])


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Use checks enabled")
    audit(read(Path(__file__).resolve().parent/"results"))
    print("Checked all position margins, linked omissions, bands and resource totals.")
