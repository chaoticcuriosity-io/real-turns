"""Study 60A. Preserve the specified decision. Check related supporting fields together."""
from copy import deepcopy

DETAIL = "missing_original missing_swap first second changes stable_wrong stable_other stable_nonmessage"
MARGINS = "gains losses minimum maximum robust lower95 upper95"
AXES = ("project", "reader", "frame", "question")


def singleton(n, *xs):
    return any(x not in ("", None) and 1 in (int(x), n-int(x)) for x in xs)


def key(r):
    return tuple(r[k] for k in AXES)


def linked(r):
    if r["first"] == "interaction":
        return ("both", "original", "wording", "labels")
    return r["first"], r["second"]


def sensitive_panel(r):
    n, ok, f = int(r["n"]), int(r["success"]), int(r["incomplete"])
    if int(r["masked"]) or singleton(n, ok, f):
        return True
    complete = n-f
    a, b = int(r["missing_original"]), int(r["missing_swap"])
    if singleton(n, a, b, a+b-f, f-a, f-b):
        return True
    first, second = int(r["first"]), int(r["second"])
    return (singleton(n, first, second) or singleton(n-a, first) or singleton(n-b, second)
            or singleton(complete, ok, r["stable_wrong"], r["stable_nonmessage"], r["changes"])
            or (r["question"] != "governing" and singleton(n, first-ok, second-ok)))


def omit(r, names):
    for field in names.split():
        r[field] = None


def project(local):
    """This copy will be checked against all original counts before export."""
    t = deepcopy(local)
    panels = {(key(r), r["layout"]):r for r in t["panels"]}
    blocked = set()
    for r in t["switches"]:
        n, f = int(r["n"]), int(r["incomplete"])
        if int(r["masked"]) or singleton(n-f, r["changes"]):
            r.update(masked=1, changes=None)
            blocked.add((key(r), "original"))
            if r["comparison"] == "labels":
                blocked.add((key(r), "labels"))
    for r in t["effects"]:
        n = int(r["n"])
        sparse = any(singleton(n, panels[key(r), k]["success"], panels[key(r), k]["incomplete"])
                     for k in linked(r))
        contributors = int(r.pop("_contributors"))
        if sparse or int(r["masked"]) or singleton(n, contributors):
            omit(r, MARGINS)
            r["masked"] = 1
    for k, r in panels.items():
        if k in blocked or sensitive_panel(r):
            omit(r, DETAIL)
            r["masked"] = 1
    guard(t)
    return t


def guard(t):
    """Also callable on the publication CSV files using standard Python only."""
    def absent(r, names):
        assert all(r[k] in ("", None) for k in names.split())

    def equal(x, y):
        return abs(float(x)-float(y)) < 5.1e-8

    assert {k:len(v) for k,v in t.items()} == dict(panels=120, effects=156, switches=60, work=12)
    counts = {"pi":(65,17), "mono":(19,10), "excel":(103,32)}
    def base(r):
        return tuple(r[k] for k in AXES[:-1])
    work = {base(r):r for r in t["work"]}
    assert len(work) == 12
    assert sum(int(r["n"]) for r in work.values()) == 9840
    for k,r in work.items():
        assert k[0] in counts and k[1] in ("q32", "ll70") and k[2] in ("long","two")
        assert int(r["n"]) == 20*counts[k[0]][int(k[2]=="two")]
        assert 5 <= int(r["groups"]) <= int(r["n"])//20
        assert 0 <= int(r["invalid"]) <= int(r["n"])
    for stem in ("panels", "effects", "switches"):
        for r in t[stem]:
            ref = work[base(r)]
            assert int(r["n"])*20 == int(ref["n"]) and int(r["groups"]) == int(ref["groups"])
            assert r["question"] in ("latest","previous","governing")
            assert int(r["masked"]) in (0,1)
    panels = {(key(r),r["layout"]):r for r in t["panels"]}
    assert len(panels) == 120
    for r in panels.values():
        n, f, ok = int(r["n"]), int(r["incomplete"]), int(r["success"])
        assert 0 <= ok <= n-f <= n and int(r["attempts"]) == 2*n
        if int(r["masked"]):
            absent(r, DETAIL)
            continue
        assert not sensitive_panel(r)
        a, b, switch = int(r["missing_original"]), int(r["missing_swap"]), int(r["changes"])
        assert 0 <= max(a,b) <= f <= min(a+b,n) and min(a,b) >= 0
        assert ok <= int(r["first"]) <= n-a and ok <= int(r["second"]) <= n-b
        rest = n-f-ok-switch
        assert min(rest,switch) >= 0
        if r["question"] == "governing":
            assert int(r["stable_nonmessage"]) == rest
            absent(r,"stable_wrong stable_other")
        else:
            assert int(r["stable_wrong"]) == rest
            assert 0 <= int(r["stable_other"]) <= rest
            absent(r,"stable_nonmessage")
    for k, r in work.items():
        rows = [x for x in panels.values() if base(x)==k]
        assert len(rows)==10
        known = sum(int(x["missing_original"])+int(x["missing_swap"]) for x in rows if not int(x["masked"]))
        uncertain = sum(int(x["incomplete"]) for x in rows if int(x["masked"]))
        assert known+uncertain <= int(r["invalid"]) <= known+2*uncertain
    for r in t["switches"]:
        n, f = int(r["n"]), int(r["incomplete"])
        assert 0 <= f <= n
        if int(r["masked"]):
            absent(r, "changes")
            assert int(panels[key(r),"original"]["masked"]) == 1
            if r["comparison"] == "labels":
                assert int(panels[key(r),"labels"]["masked"]) == 1
        else:
            assert not singleton(n,f) and not singleton(n-f,r["changes"])
            assert 0 <= int(r["changes"]) <= n-f
    for r in t["effects"]:
        assert "_contributors" not in r
        n, d = int(r["n"]), int(r["net"])
        xs = [panels[key(r),k] for k in linked(r)]
        assert d == sum((1 if i < len(xs)//2 else -1)*int(x["success"]) for i,x in enumerate(xs))
        assert equal(r["effect"], d/n)
        if r["rule"] == "descriptive":
            absent(r, "passed robust")
        else:
            def test(total):
                return dict(positive=total>0, gain=10*total>=n, preserve=20*total>=-n)[r["rule"]]
            assert int(r["passed"]) == int(test(d))
        if int(r["masked"]):
            absent(r, MARGINS)
            continue
        assert not any(singleton(n,x["success"],x["incomplete"]) for x in xs)
        assert float(r["minimum"]) <= float(r["effect"]) <= float(r["maximum"])
        if all(int(x["incomplete"]) == 0 for x in xs):
            assert equal(r["minimum"], d/n) and equal(r["maximum"], d/n)
        if r["rule"] != "descriptive":
            assert int(r["robust"]) == test(round(n*float(r["minimum"])))
        assert (r["lower95"] not in ("",None)) == (r["upper95"] not in ("",None)) == (int(r["groups"])>=10)
        if int(r["groups"])>=10:
            assert float(r["lower95"]) <= float(r["upper95"])
        if len(xs) == 2:
            g, l = int(r["gains"]), int(r["losses"])
            common = int(xs[0]["success"]) - g
            assert 0 <= g+l <= n and d == g-l and min(g,l,common,n-g-l-common) >= 0
            assert not singleton(n,g+l) and common == int(xs[1]["success"])-l
        else:
            absent(r,"gains losses")
    return True


def restore_test(local, output):
    """Fail if any one of the additional suppressions is ineffective."""
    assert output == project(local)
    probes = 0
    for k in output:
        for old,r in zip(local[k], output[k], strict=True):
            for field in r:
                if old[field] in (None,"") or r[field] not in (None,""):
                    continue
                probes += 1
                empty = r[field]
                try:
                    r[field] = old[field]
                    try:
                        guard(output)
                    except AssertionError:
                        continue
                    raise ValueError("Protected position field passed verification")
                finally:
                    r[field] = empty
    guard(output)
    return probes
