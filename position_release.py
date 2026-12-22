"""48C. Protect alarm margins, changes and corresponding proposal support."""
from copy import deepcopy
from collections import defaultdict

MARGINS = "alarms added lost"
EPS = 1e-12


def risk(values):
    assert values and all(-EPS <= x <= 1+EPS for x in values)
    return 1 in (sum(x>EPS for x in values),sum(x<1-EPS for x in values))


def flags(spans, views):
    """Called within a display condition, using unrounded per-proposal averages."""
    hidden = risk([r["full_alarms"] for r in spans])
    same = False
    for name in views[0]:
        a = [r[name] for r in views]
        same |= risk([z["agreement"] for z in a])
        hidden |= any(risk([z[k] for z in a]) for k in MARGINS.split())
        hidden |= risk([z["alarms"]-z["added"] for z in a])
        hidden |= risk([1-r["full_alarms"]-z["added"] for r,z in zip(spans,a,strict=True)])
    return dict(alarm_hidden=int(hidden or same),agreement_hidden=int(same))


def key(r):
    return r["project"],r["reader"]


def empty(r,k):
    return r[k] in ("",None)


def rare(z,k):
    return 1 in (int(z[k]),int(z["n"])-int(z[k]))


def project(t):
    out = deepcopy(t)
    if "views" in out:
        base = {(key(z),z["interface"]):z for z in out["limits"]}
        for z in out["views"]:
            h = base[key(z),z["interface"]]
            if h["alarm_hidden"]:
                for k in MARGINS.split():
                    z[k] = ""
            if h["agreement_hidden"]:
                z["agreement"] = ""
        for z in base.values():
            if z["alarm_hidden"]:
                z["full_alarms"] = ""
        rows,k = out["replay"],"flag_changes"
    else:
        rows,k = out["effects"],"mismatches"
    protected = {key(z) for z in rows if not empty(z,k) and rare(z,k)}
    for z in rows:
        if key(z) in protected:
            z[k] = ""
    guard(out)
    return out


def guard(t):
    if "views" in t:
        base = {(key(z),z["interface"]):z for z in t["limits"]}
        assert len(base)==48 and len(t["views"])==336
        for h in base.values():
            assert 0 <= int(h["agreement_hidden"]) <= int(h["alarm_hidden"]) <= 1
            assert empty(h,"full_alarms")==bool(int(h["alarm_hidden"]))
        for z in t["views"]:
            h = base[key(z),z["interface"]]
            assert all(empty(z,k)==bool(int(h["alarm_hidden"])) for k in MARGINS.split())
            assert empty(z,"agreement")==bool(int(h["agreement_hidden"]))
            if not empty(z,"alarms"):
                assert abs(float(z["alarms"])-float(h["full_alarms"])-float(z["added"])+float(z["lost"])) < 3e-10
                assert abs(sum(float(z[k]) for k in ("agreement","added","lost"))-1) < 3e-10
            if not empty(z,"agreement"):
                assert 0 <= float(z["agreement"]) <= 1
        rows,k = t["replay"],"flag_changes"
    else:
        rows,k = t["effects"],"mismatches"
    marked = defaultdict(set)
    for z in rows:
        if not int(z.get("admitted",1)):
            assert empty(z,k)
            continue
        marked[key(z)].add(empty(z,k))
        if not empty(z,k):
            assert 0 <= int(z[k]) <= int(z["n"]) and not rare(z,k)
    assert all(len(v)==1 for v in marked.values())
    return True


def restore_test(local,out):
    assert project(local)==out
    probes = 0
    for stem,rows in out.items():
        for a,r in zip(local[stem],rows,strict=True):
            for k in r:
                if empty(a,k) or not empty(r,k):
                    continue
                probes += 1
                old = r[k]
                try:
                    r[k] = a[k]
                    try:
                        guard(out)
                    except AssertionError:
                        continue
                    raise ValueError("Position protection failure")
                finally:
                    r[k] = old
    guard(out)
    return probes


def checked_copy(tables):
    result = project(tables)
    print("Protected additional alarm fields",restore_test(tables,result))
    return result
