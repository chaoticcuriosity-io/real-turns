"""Second, post-measurement disclosure pass for Study 47 (amendment 47B).

Input is the already checked output of the original frame and retention
filter. No records, source text or model outputs are used in this module.
"""
from collections import defaultdict
from copy import deepcopy

from release_cells import hide

PAIRED="visible missing_D unknown unsupported invalid strict generous possible full_lexical full_gentle complete_triplet"
SUPPORT="visible missing_D unknown unsupported invalid generous full_lexical full_gentle complete_triplet"
VIEWS="visible hidden met_visible miss_visible detected false_alarm missed_as_met met_correct withheld_visible invalid_visible unsupported absent_D unsure invalid_hidden"
TRANSITIONS="gains losses same equal_group minimum maximum"
WANT=("original","explicit")


def unit(n,*values):
    return any(x not in (None,"") and 1 in (int(x),n-int(x)) for x in values)


def sensitive(z):
    return unit(int(z["n"]),*(z[k] for k in PAIRED.split()))


def view_sensitive(r):
    if not all(r[k] not in (None,"") for k in VIEWS.split()):
        return True
    v,h,a,b=[int(r[k]) for k in ("visible","hidden","met_visible","miss_visible")]
    def test(n,keys):
        items=[int(r[k]) for k in keys.split()]
        return unit(n,*items,sum(items))
    return (unit(int(r["n"]),v,h) or unit(v,a,b) or
            test(a,"met_correct false_alarm") or test(b,"detected missed_as_met") or
            test(v,"withheld_visible invalid_visible") or
            test(h,"unsupported absent_D unsure invalid_hidden"))


def key(r):
    return r["frame"],r["reader"],r["mode"]


def groups(t):
    body=defaultdict(list)
    views=defaultdict(list)
    for r in t["joint"]:
        body[key(r)].append(r)
    for r in t["views"]:
        views[key(r)].append(r)
    return body,views


def project(data):
    """Compute the allowed projection after the full private checks have passed."""
    t=deepcopy(data)
    base={r["frame"]:r for r in t["frames"]}
    body,views=groups(t)
    for z in t["effects"]:
        z["visible_net"]=None
        q=key(z)
        if q[2]=="interaction":
            hide(z,TRANSITIONS)
            continue
        n=int(z["n"])
        parent=base[q[0]]
        if n<2:
            raise ValueError("Repeat the parent disclosure review for any new small frame")
        rows=body[q]
        total={r["request"]:r for r in rows if r["subset"]=="all"}
        assert tuple(total)==WANT and len(views[q])==8
        a,b=[total[w] for w in WANT]
        one_class=unit(n,parent["met"],parent["missed"])
        thin=any(sensitive(r) for r in (a,b))
        thin_class=thin or one_class or any(
            sensitive(r) or int(r["n"])==1 for r in rows if r["subset"]!="all")
        thin_view=thin_class or any(map(view_sensitive,views[q]))
        if not thin or (q[0]=="direction" and q[2]=="enum"):
            z["visible_net"]=int(b["visible"])-int(a["visible"])
        else:
            z["withheld"]=1
        strict_risk=unit(n,a["strict"],b["strict"],int(z["gains"])+int(z["losses"]))
        if strict_risk:
            hide(z,TRANSITIONS)
        if thin_view:
            for r in views[q]:
                hide(r,VIEWS)
        for r in rows:
            if r["subset"]!="all" and thin_class:
                hide(r,PAIRED)
            elif thin:
                hide(r,SUPPORT)
            elif one_class:
                hide(r,"visible")
    guard(t)
    for r,s in zip(data["effects"],t["effects"],strict=True):
        assert all(r[k]==s[k] for k in ("delta","low_net","high_net","lower","upper","groups"))
    for r,s in zip(data["joint"],t["joint"],strict=True):
        if r["subset"]=="all":
            assert all(r[k]==s[k] for k in ("strict","possible"))
    return t


def guard(t):
    """Validate linked suppression and visible arithmetic on the public copy."""
    def blank(r,keys):
        assert int(r["withheld"])==1 and all(r[k] in (None,"") for k in keys.split())
    frames={r["frame"]:r for r in t["frames"]}
    body,views=groups(t)
    assert len(body)==len(views)==12
    assert all(int(r["n"])>=2 for r in t["work"])
    for row in t["effects"]:
        f,m,k=q=key(row)
        n=int(row["n"])
        if k=="interaction":
            blank(row,TRANSITIONS)
            assert row["visible_net"] in ("",None)
            continue
        parent=frames[f]
        assert int(parent["n"])==n>=2
        single=unit(n,parent["met"],parent["missed"])
        total={z["request"]:z for z in body[q] if z["subset"]=="all"}
        assert tuple(total)==WANT and len(views[q])==8
        a,b=total.values()
        for r in (a,b):
            assert 0<=int(r["strict"])<=int(r["possible"])<=n
        net=int(b["strict"])-int(a["strict"])
        assert abs(float(row["delta"])-net/n)<6e-10
        assert int(row["low_net"])==int(b["strict"])-int(a["possible"])
        assert int(row["high_net"])==int(b["possible"])-int(a["strict"])
        if row["gains"] in ("",None):
            blank(row,TRANSITIONS)
        else:
            x,y=int(row["gains"]),int(row["losses"])
            assert x-y==net and x+y+int(row["same"])==n
            assert not unit(n,a["strict"],b["strict"],x+y)
        if f=="direction" and k=="enum":
            assert -n<=int(row["visible_net"])<=n
        absent=any(r["missing_D"] in (None,"") for r in (a,b))
        if absent and not (f=="direction" and k=="enum"):
            blank(row,"visible_net")
        for r in (a,b):
            if absent:
                blank(r,SUPPORT)
            else:
                assert not sensitive(r)
                present=[c for c in SUPPORT.split()
                         if not (c=="visible" and single) and
                            not (c in ("full_lexical","full_gentle") and int(parent["withheld"]))]
                assert all(r[c] not in (None,"") for c in present)
            if single:
                blank(r,"visible")
            if int(parent["withheld"]):
                blank(r,"full_lexical full_gentle")
        if not single and not absent:
            assert int(row["visible_net"])==int(b["visible"])-int(a["visible"])
        sub=[r for r in body[q] if r["subset"]!="all"]
        omit=single or absent or any(r["strict"] in (None,"") for r in sub)
        for r in sub:
            if omit:
                blank(r,PAIRED)
            else:
                assert int(r["n"])>=2 and not sensitive(r)
        masked=omit or any(r["visible"] in (None,"") for r in views[q])
        for r in views[q]:
            if masked:
                blank(r,VIEWS)
            else:
                assert not view_sensitive(r)


def restored_fields(original,public):
    """Try restoring every newly hidden number, one at a time, on real data."""
    protected=0
    missed=0
    for name,rows in public.items():
        for before,after in zip(original[name],rows,strict=True):
            for field,old in before.items():
                if old in (None,"") or after[field] not in (None,""):
                    continue
                protected+=1
                prior=after[field]
                try:
                    after[field]=old
                    guard(public)
                    missed+=1
                except (AssertionError,TypeError,ValueError):
                    pass
                finally:
                    after[field]=prior
    assert protected and missed==0
    guard(public)
    return protected
