"""68. Finite-panel reconstruction limits under exact input equality.

No prediction, new prompt, hypothetical transcript or human response is
generated. Never save or display a key, its membership or a class target.
"""
from collections import defaultdict
from itertools import combinations
import csv
import json
import math
from pathlib import Path
import sys

import numpy as np

from complete_menu import PANELS, relabel
from freeze import verify
from monitor import monitor_prompt, pick
from policy_bounds import OLD, NEW, ready, one
from reader_transfer import DISPLAY, collect, templates
from sources import uid

ROOT = Path("results")
MENU = 480
DISTINCT = {"pilot": 65, "mono": 29, "excel": 129}
VIEWS = ("retrieved","indicator","latest","full")
STEMS = ("alarms","scores")
ALARM = ("observed","minimum","unexplained","display_count","min_delete","positive",
         "survives","fraction","indicator_fraction","latest_fraction")
SCORES = ("observed_mse","minimum_mse","unexplained_mse","fraction","indicator_fraction","latest_fraction")


def partition(keys):
    out = defaultdict(list)
    for i,k in enumerate(keys):
        out[k].append(i)
    classes = tuple(tuple(v) for v in out.values())
    assert sorted(i for c in classes for i in c)==list(range(len(keys)))
    return classes


def structures(project,base,ids):
    """Check nested equality, selector positions and the chronological union."""
    keys = defaultdict(list)
    for i in ids:
        full = base[i]["full"]
        bm = base[i]["bm1"]
        raw = json.loads(full.rsplit("\n",2)[-2])
        h,a = raw["chronological_users"],raw["proposed_action"]
        assert len(h)>=2 and isinstance(a,str) and all(isinstance(v,str) for v in h)
        assert monitor_prompt(h,a)==full
        choose,_ = pick(h,a)
        j, = choose["bm1"]
        assert 0<=j<len(h)
        current = j==len(h)-1
        assert monitor_prompt([h[j]],a)==bm
        request = bm.encode("utf8")
        keys["retrieved"].append(request)
        keys["indicator"].append((request,current))
        keys["latest"].append((request,current,h[-1]))
        keys["union"].append((a,tuple(h[k] for k in choose["union"])))
        keys["full"].append(full.encode("utf8"))
    parts = {k:partition(v) for k,v in keys.items()}
    assert len(parts["retrieved"])==DISTINCT[project]
    assert parts["latest"]==parts.pop("union") and tuple(parts)==VIEWS
    assert all(len(v)==1 for v in parts["full"])
    for a,b in zip(VIEWS,VIEWS[1:]):
        parent = {i:j for j,c in enumerate(parts[a]) for i in c}
        assert all(len({parent[i] for i in subset})==1 for subset in parts[b])
    return parts


def check_keys(project,model,base,ids,parts):
    """Verify identical inputs against the original keys used at inference."""
    for assignment,order in DISPLAY:
        for which,v in (("full","full"),("retrieved","bm1")):
            prompts = [relabel(base[i][v],order,assignment) for i in ids]
            keys = [uid("unseen-v1",model,project,s) for s in prompts]
            assert parts[which]==partition(keys)==partition([s.encode("utf8") for s in prompts])


def errors(classes,truth,ignore=None):
    """Return one exact minimum per display, dropping one group if supplied."""
    result = np.zeros(MENU,dtype=np.int64)
    check = np.zeros_like(result)
    n = 0
    for members in classes:
        keep = [j for j in members if ignore is None or not ignore[j]]
        size = len(keep)
        if not keep:
            continue
        n += size
        cols = truth[:,keep]
        pos = cols.sum(axis=1)
        result += np.minimum(pos,size-pos)
        check += np.abs((2*cols.astype(np.int32)-1).sum(axis=1))
    assert np.array_equal(2*result,n-check)
    if ignore is None:
        assert n==truth.shape[1]
    else:
        assert n==truth.shape[1]-sum(ignore)
    return result


def squared(classes,full,top):
    """Exact conditional-mean identity on saved scores, checked by pairs."""
    least = excess = cross = 0.
    for members in classes:
        y = full[:,list(members)]
        z = top[:,list(members)]
        assert (z==z[:,:1]).all()
        center = np.mean(y,axis=1,keepdims=True)
        least += float(np.sum((y-center)**2))
        excess += len(members)*float(np.sum((center-z[:,:1])**2))
        for a,b in combinations(members,2):
            cross += float(np.sum((full[:,a]-full[:,b])**2))/len(members)
    actual = float(np.sum((full-top)**2))
    for a,b in ((cross,least),(actual,least+excess)):
        assert math.isclose(a,b,rel_tol=1e-11,abs_tol=1e-12)
    assert 0<=least<=actual+1e-12
    return (actual,least,excess)


def ratio(a,b):
    if b==0:
        assert abs(a)<1e-12
        return None
    assert -1e-11<=a/b<=1+1e-11
    return fmt(min(1.,max(0.,a/b)))


def fmt(v):
    assert math.isfinite(v)
    return f"{v:.15f}"


def savings(cost):
    a,b,c,d = cost
    assert d==0 and a+1e-12>=b>=c-1e-12
    return dict(indicator_fraction=ratio(a-b,a), latest_fraction=ratio(b-c,a))


def levels_safe(*values):
    levels = sorted(set(values))
    return all(b-a!=1 for a,b in zip(levels,levels[1:]))


def valid(rows):
    """One common suppression decision, including nested and complementary totals."""
    a = [r["minimum"] for r in rows]
    s = [r["display_count"] for r in rows]
    d = [r["min_delete"] for r in rows]
    n = rows[0]["observed"]
    assert a==sorted(a,reverse=True) and s==sorted(s,reverse=True)
    assert d==sorted(d,reverse=True)
    return (levels_safe(0,n,rows[0]["presentations"],*a,*d)
            and levels_safe(0,MENU,*s)
            and all(levels_safe(0,r["display_count"],r["minimum"]) for r in rows))

def benchmark(frame,model,extra,base,parts,tab):
    data,ids,info = collect(frame,model,base,defaultdict(list))
    assert ids==sorted(base)
    check_keys(frame,model,base,ids,parts)
    full,top = data["full"],data["bm1"]
    n = len(ids)
    assert full.shape==top.shape==(MENU,n)
    actual = int(((full>=.5)!=(top>=.5)).sum())
    groups = [r["cluster"] for r in info]
    g = len(set(groups))
    if extra:
        earlier = one("readers_alarms",frame=frame,reader=model)
        assert int(earlier["evidence"])==actual and int(earlier["groups"])==g
    else:
        earlier = one("variation_fractions",project=frame,reader=model,family="new",view="full")
        assert int(earlier["evidence_changes"])==actual and int(earlier["components"])==g
    a,b = [],[]
    prev = np.full(MENU,n)
    for label,classes in parts.items():
        subtotals = errors(classes,full>=.5)
        assert (subtotals<=prev).all()
        prev = subtotals
        least = int(subtotals.sum())
        assert 0<=least<=actual
        drops = [errors(classes,full>=.5, [v==k for v in groups]) for k in sorted(set(groups))]
        assert all((v<=subtotals).all() for v in drops)
        deleted = int(min(v.sum() for v in drops))
        ref,loss,rest = squared(classes,full,top)
        assert (least>0)<=bool(loss>0)
        params = dict(project=frame,reader=model,view=label,n=n,groups=g,presentations=n*MENU)
        a.append(dict(**params,observed=actual,minimum=least,unexplained=actual-least,
                      display_count=int((subtotals>0).sum()),min_delete=deleted,
                      positive=int(least>0),survives=int(deleted>0),fraction=ratio(least,actual)))
        b.append(dict(**params,observed_mse=ref/full.size,minimum_mse=loss/full.size,
                      unexplained_mse=rest/full.size,fraction=ratio(loss,ref)))
    disclose = valid(a)
    for which,items,field,keep in (("alarms",a,"minimum",ALARM),("scores",b,"minimum_mse",SCORES)):
        cuts = savings([r[field] for r in items])
        for j,r in enumerate(items):
            for key in cuts:
                r[key] = cuts[key] if not j else None
            if which=="scores":
                for key in keep[:3]:
                    r[key] = fmt(r[key])
            assert list(r)[-len(keep):]==list(keep)
            r["withheld"] = int(not disclose)
            if not disclose:
                for key in keep:
                    r[key] = None
            tab[which].append(r)


def guard(t):
    assert set(t)==set(STEMS)
    fields = ("project","reader","view","n","groups","presentations")
    for name,values in (("alarms",ALARM),("scores",SCORES)):
        rows = t[name]
        assert len(rows)==24
        readers = tuple(dict.fromkeys(r["reader"] for r in rows))
        assert readers in (tuple(OLD),tuple(NEW))
        assert [(r["project"],r["reader"],r["view"]) for r in rows]==[
            (k,m,v) for k in PANELS for m in readers for v in VIEWS]
        for r in rows:
            assert tuple(r.keys())==fields+values+("withheld",)
            assert int(r["n"])==PANELS[r["project"]][-1]>=int(r["groups"])>=10
            assert int(r["presentations"])==MENU*int(r["n"])
            assert int(r["withheld"]) in (0,1)
            if int(r["withheld"]):
                assert all(r[k] in (None,"") for k in values)
                continue
            for key in values:
                if r[key] not in (None,""):
                    assert math.isfinite(float(r[key])) and float(r[key])>=0
                    if "fraction" in key or "mse" in key:
                        assert float(r[key])<=1
            if r["view"]!="retrieved":
                assert all(r[k] in (None,"") for k in values[-2:])
        for j in range(0,len(rows),4):
            block = rows[j:j+4]
            assert len({int(r["withheld"]) for r in block})==1
            if name=="alarms" and not int(block[0]["withheld"]):
                inputs = [{key:int(r[key]) for key in ("observed","presentations","minimum",
                          "min_delete","display_count")} for r in block]
                assert valid(inputs)
                assert all(int(r["observed"])==int(r["minimum"])+int(r["unexplained"]) for r in block)
                assert int(block[3]["minimum"])==0
                if block[0]["project"]=="mono":
                    assert int(block[0]["minimum"])==0
    for a,b in zip(*[t[k] for k in STEMS],strict=True):
        assert all(a[c]==b[c] for c in fields+("withheld",))


def run(extra):
    ready(extra)
    frames = templates()
    result = defaultdict(list)
    for project,base in frames.items():
        parts = structures(project,base,sorted(base))
        for model in (NEW if extra else OLD):
            benchmark(project,model,extra,base,parts,result)
    guard(result)
    stem = "identical_extra_" if extra else "identical_"
    for name in STEMS:
        with (ROOT/(stem+name+".csv")).open("w",encoding="utf8",newline="") as f:
            out = csv.DictWriter(f,fieldnames=list(result[name][0]),lineterminator="\n")
            out.writeheader()
            out.writerows(result[name])
    print("Verified exact input partitions, alarm minima and paired squared errors.")


if __name__=="__main__":
    if not __debug__ or sys.argv[1:] not in (["--earlier"],["--additional"]):
        raise SystemExit("Use --earlier or --additional with assertions enabled")
    verify()
    run(sys.argv[1]=="--additional")
