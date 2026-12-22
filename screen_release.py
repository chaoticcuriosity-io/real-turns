"""Additional release checks for the two-reader nomination screen, 63A.

A single item can contribute many votes. The temporary support fields are
counted on the actual follow-ups during analysis. They never leave this pass.
"""
from copy import deepcopy

VOTE = "minimum maximum ever always varies"
RANGE = "minimum maximum ever always"
EARLIER = "old retained gained lost"
BOUNDS = "fixed missing known radius lower upper"
MOVES = "_gainers _losers"
ACTIVE = "_known _missing"


def unit(n, *values):
    return any(v == 1 or n-v == 1 for v in values)


def exposure(n, a, b):
    assert 0 <= b <= a <= n
    return unit(n, a, b, a-b)


def omit(row, fields, marker="withheld"):
    for k in fields.split():
        row[k] = None
    row[marker] = 1


def index(records, *keys):
    by = {tuple(row[k] for k in keys):row for row in records}
    assert len(by) == len(records)
    return by


def project(t):
    out = deepcopy(t)
    masks = set()
    for r in t["votes"]:
        if exposure(r["n"], r["ever"], r["always"]):
            masks.add((r["project"],r["reader"]))
    for r in out["votes"]:
        r["range_withheld"] = 0
        if (r["project"],r["reader"]) in masks:
            omit(r,VOTE,"range_withheld")
    overlap, previous, third = set(), set(), set()
    nominations = index(t["nominations"],"project","panel","design","policy")
    bounds = index(t["bounds"],"project","panel","design")
    for (p,h,d,y),r in nominations.items():
        if exposure(r["n"], r["ever"], r["always"]):
            overlap.add((p,h))
        if r["withheld"] or 1 in (r["_gainers"],r["_losers"]):
            previous.add((p,h))
        if h == "tools":
            big = nominations[p,"all",d,y]
            if exposure(big["n"]-r["n"],big["ever"]-r["ever"],big["always"]-r["always"]):
                overlap.add((p,h))
            if any(big[k]-r[k] == 1 for k in MOVES.split()):
                previous.add((p,h))
    for (p,h,d),r in bounds.items():
        if r["withheld"] or 1 in (r["_known"],r["_missing"]):
            third.add((p,h))
        if h == "tools":
            big = bounds[p,"all",d]
            if any(big[k]-r[k] == 1 for k in ACTIVE.split()):
                third.add((p,h))
    for r in out["nominations"]:
        cell = (r["project"],r["panel"])
        for k in MOVES.split():
            del r[k]
        r["range_withheld"] = 0
        if cell in overlap:
            omit(r, RANGE, "range_withheld")
        if cell in previous:
            omit(r, EARLIER)
    for r in out["bounds"]:
        for k in ACTIVE.split():
            del r[k]
        if (r["project"],r["panel"]) in third:
            omit(r, BOUNDS)
    guard(out)
    return out


def guard(t):
    def empty(r, fields):
        assert all(r[k] in (None,"") for k in fields.split())
    def withheld(r, field="withheld"):
        assert int(r[field]) in (0,1)
        return int(r[field])
    def validate(r, is_vote):
        n = int(r["n"])
        m = int(r["forms" if is_vote else "pairs"])
        k = int(r["positives" if is_vote else "accepted"])
        assert 0 <= k <= n*m
        if withheld(r, "range_withheld"):
            empty(r,VOTE if is_vote else RANGE)
            return
        a, b = int(r["ever"]),int(r["always"])
        assert not exposure(n,a,b) and b*m <= k <= a*m
        if is_vote:
            assert a-b == int(r["varies"])
        if is_vote or r["policy"] == "shared":
            lo,hi = int(r["minimum"]),int(r["maximum"])
            assert b <= lo <= hi <= a and m*lo <= k <= m*hi
        else:
            empty(r,"minimum maximum")

    for table in t.values():
        assert all(not k.startswith("_") for r in table for k in r)
    votes = index(t["votes"],"project","reader","design")
    nominations = index(t["nominations"],"project","panel","design","policy")
    bounds = index(t["bounds"],"project","panel","design")
    assert (len(votes),len(nominations),len(bounds)) == (18,28,14)
    for (p,m,d),r in votes.items():
        validate(r,True)
        assert withheld(r,"range_withheld") == withheld(votes[p,m,"grid"],"range_withheld")
    for (p,h,d,y),r in nominations.items():
        validate(r,False)
        parent = nominations[p,h,"grid","shared"]
        assert withheld(r,"range_withheld") == withheld(parent,"range_withheld")
        assert withheld(r) == withheld(parent)
        n, m = int(r["n"]),int(r["pairs"])
        if withheld(r):
            empty(r,EARLIER)
        else:
            old, kept, lost, won = [int(r[k]) for k in ("old","retained","lost","gained")]
            assert not unit(n,old) and min(old,kept,lost,won) >= 0
            assert kept + lost == old*m and kept + won == int(r["accepted"])
            assert won <= (n-old)*m and 1 not in (lost,won)
        if h == "tools":
            big = nominations[p,"all",d,y]
            if not withheld(r,"range_withheld") and not withheld(big,"range_withheld"):
                assert not exposure(int(big["n"])-n, int(big["ever"])-int(r["ever"]),
                                    int(big["always"])-int(r["always"]))
            if not withheld(r) and not withheld(big):
                assert not unit(int(big["n"])-n,int(big["old"])-int(r["old"]))
                assert all(int(big[k])-int(r[k]) != 1 for k in ("gained","lost"))
    for (p,h,d),r in bounds.items():
        assert withheld(r) == withheld(bounds[p,h,"grid"])
        if withheld(r):
            empty(r,BOUNDS)
        else:
            n = int(r["n"])
            assert not unit(n,int(r["fixed"])) and int(r["missing"])+int(r["fixed"]) == n
            assert int(r["radius"]) >= abs(int(r["known"])-int(r["shared_minus_independent"]))
    return True


def restore_test(local, out):
    assert out == project(local)
    count = 0
    for k,rows in out.items():
        for old,r in zip(local[k],rows,strict=True):
            for field,value in old.items():
                if field not in r or value in (None,"") or r[field] not in (None,""):
                    continue
                count += 1
                empty = r[field]
                try:
                    r[field] = value
                    try:
                        guard(out)
                    except AssertionError:
                        continue
                    raise AssertionError("Protected screen field passed the release guard")
                finally:
                    r[field] = empty
    guard(out)
    return count
