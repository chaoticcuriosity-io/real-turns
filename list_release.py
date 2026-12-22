"""55C. Test supporting margins and omit the linked fields together.

Apply after list_readers.guard on the full locally assembled data. Several
conditions use counts that are then removed from the public copy. Public
checks verify the visible implications, not the hidden denominators.
"""
from copy import deepcopy

ANSWERS="A B C D definite raw kept grounded definite_omitted flags_missed flags_met withheld_missed wrong_number right_despite_wrong"
COUNTS="A B C D definite"
LABELS="flags_missed flags_met withheld_missed"
JOINT="gained lost common_right common_wrong"
PAIRS="changed gained lost common_right common_wrong loss lower upper grounded_loss correct_omitted changed_kept positive supported"
PREVIOUS="visible earlier_d earlier_withheld strict generous"
QUOTA="slots full_yield full_low full_high bm1_yield bm1_low bm1_high bm1_grounded shared"


def unit(n,*values):
    return any(v not in (None,"") and 1 in (int(v),n-int(v)) for v in values)


def key(z):
    return z["frame"],z["reader"],z["method"]


def omit(r,fields):
    for k in fields.split():
        r[k]=None


def ready(r):
    return int(r["withheld"])==0


def present(r,field):
    return r[field] not in ("",None)


def project(original):
    t=deepcopy(original)
    a={(key(r),r["view"]):r for r in t["answers"]}
    for r in t["missing"]:
        if not ready(r):
            continue
        n,clean=int(r["n"]),int(r["clean"])
        keep=a[key(r),"latest"]
        old=a[key(r),"previous"]
        if (unit(clean,*(r[k] for k in PREVIOUS.split())) or
            unit(n,keep["raw"],old["D"],int(old["C"])+int(old["D"]))):
            omit(r,PREVIOUS)
            r["withheld"]=1
    for r in t["pairs"]:
        if not ready(r):
            continue
        n=int(r["n"])
        full,top=a[key(r),"full"],a[key(r),"bm1"]
        delta=int(r["gained"])+int(r["lost"])
        if unit(n,full["raw"],top["raw"],delta):
            omit(r,JOINT)
        if unit(n,delta):
            omit(r,"lower upper supported")
        if unit(n,top["kept"],top["raw"]):
            omit(r,"grounded_loss correct_omitted")
        if unit(n,top["kept"],r["changed"]):
            omit(r,"changed_kept")
    for r in t["answers"]:
        if not ready(r):
            continue
        n=int(r["n"])
        if unit(n,r["kept"],r["raw"]):
            omit(r,"grounded")
        if unit(n,r["raw"],r["wrong_number"]):
            omit(r,"right_despite_wrong")
        if unit(n,*(r[k] for k in COUNTS.split()),r["raw"]):
            # The flag count can otherwise be reconstructed as the two
            # compliance strata. Blank the category vector and its sum.
            omit(r,COUNTS+" "+LABELS+" definite_omitted")
        elif unit(n,r["kept"]):
            omit(r,"definite_omitted")
    # This is a partial-row marker. An original whole-row suppression
    # remains recognizable even when a metric was not defined.
    for stem in ("answers","pairs"):
        for row,old in zip(t[stem],original[stem],strict=True):
            row["partial"]=int(any(present(old,k) and not present(row,k) for k in old))
    guard(t)
    return t


def guard(t):
    assert [len(t[k]) for k in ("work","frames","answers","pairs","missing","quota")]==[4,3,96,24,24,12]
    def empty(z,fields):
        assert all(not present(z,k) for k in fields.split())
    def total(z,fields):
        return sum(int(z[k]) for k in fields.split())
    base={z["frame"]:z for z in t["frames"]}
    assert set(base)=={"changed","same","bullets"}
    assert not ready(base["same"]) and not ready(base["bullets"])
    for z in base.values():
        assert int(z["detection"])==0
        if not ready(z):
            empty(z,"n groups met missed always_a literal_latest")
        else:
            assert total(z,"met missed")==int(z["n"])>=5 and int(z["groups"])>=3
            assert not unit(int(z["n"]),z["met"]) and int(z["submitted"])-int(z["n"])!=1
    for r in t["work"]:
        assert int(r["logical"])==total(r,"distinct reused")
        assert int(r["distinct"])==total(r,"scored overflow")
    a={(key(r),r["view"]):r for r in t["answers"]}
    assert len(a)==96
    for stem,fields in (("answers",ANSWERS),("pairs",PAIRS),("missing",PREVIOUS),("quota",QUOTA)):
        for r in t[stem]:
            main=base[r["frame"]]
            if not ready(r):
                empty(r,fields)
                continue
            assert ready(main) and stem!="quota"
            n=int(r["n"])
            assert n==int(main["n"])
            if stem=="answers":
                assert 0<=int(r["raw"])<=n and 0<=int(r["kept"])<=n
                if not present(r,"A"):
                    empty(r,COUNTS+" "+LABELS+" definite_omitted")
                    assert int(r["partial"])==1
                else:
                    assert total(r,"A B C D")==n and total(r,"A B")==int(r["definite"])
                    assert total(r,"flags_missed flags_met")==int(r["B"])
                    assert not unit(n,r["raw"],*(r[k] for k in COUNTS.split()))
                if unit(n,r["kept"],r["raw"]):
                    empty(r,"grounded")
                if unit(n,r["kept"]):
                    empty(r,"definite_omitted")
                if unit(n,r["wrong_number"],r["raw"]):
                    empty(r,"right_despite_wrong")
                if present(r,"grounded"):
                    assert 0<=int(r["grounded"])<=min(int(r["raw"]),int(r["kept"]))
            elif stem=="pairs":
                u,v=a[key(r),"full"],a[key(r),"bm1"]
                assert ready(u) and ready(v) and int(r["changed"])!=1
                assert abs(float(r["loss"])-(int(u["raw"])-int(v["raw"]))/n)<=1e-9
                if not present(r,"gained"):
                    empty(r,JOINT)
                    assert int(r["partial"])==1
                else:
                    assert n==total(r,JOINT)
                    assert total(r,"common_right lost")==int(u["raw"])
                    assert total(r,"common_right gained")==int(v["raw"])
                    assert not unit(n,u["raw"],v["raw"],total(r,"gained lost"))
                if unit(n,v["kept"],v["raw"]):
                    empty(r,"grounded_loss correct_omitted")
                if unit(n,v["kept"],r["changed"]):
                    empty(r,"changed_kept")
                if present(r,"correct_omitted"):
                    assert int(v["grounded"])+int(r["correct_omitted"])==int(v["raw"])
                assert present(r,"lower")==present(r,"upper")
                if r["method"]=="direct" and r["frame"]=="changed":
                    if not present(r,"lower") and int(main["groups"])>=10:
                        empty(r,"supported")
                    elif present(r,"supported"):
                        assert int(r["supported"])==0
                else:
                    empty(r,"supported")
            else:
                size=int(r["clean"])
                assert 5<=size<=n and n-size!=1 and not unit(size,*(r[k] for k in PREVIOUS.split()))
                assert 0<=int(r["strict"])<=int(r["generous"])<=int(r["visible"])<=size
                assert int(r["strict"])<=int(r["earlier_d"])<=int(r["earlier_withheld"])<=size
    return True


def restore_test(original,public):
    """Recompute and compare every field and check all one-cell restorations."""
    expected=project(original)
    assert public==expected
    probes=0
    for tab,rows in original.items():
        for old,z,e in zip(rows,public[tab],expected[tab],strict=True):
            for field in old:
                if not present(old,field) or present(z,field):
                    continue
                probes+=1
                prior=z[field]
                try:
                    z[field]=old[field]
                    assert z!=e
                    try:
                        guard(public)
                    except (AssertionError,ValueError,TypeError):
                        continue
                    raise ValueError("A protected list field was recovered")
                finally:
                    z[field]=prior
    guard(public)
    return probes
