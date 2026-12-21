"""Recover Protocol 28's expected counts and sharp paired limits from pooled cutoffs."""
import csv
from pathlib import Path
import sys
from tie_ranges import cut_from,sharp,value


def rows(key):
    with (Path("results")/("first_"+key+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def check():
    split={r["frame"]:r for r in rows("split")}
    fit,test,leave=[split[k] for k in ("fit","test","leave_group")]
    assert [int(fit[k])+int(test[k]) for k in ("sessions","points","positive")]==[1433,41061,85]
    assert int(test["groups"])-int(leave["groups"])==1
    assert int(test["positive"])-int(leave["positive"])==int(test["most_positive"])
    for r in split.values():
        assert int(r["affected_groups"])<=int(r["positive"])<=int(r["sessions"])
        assert int(r["groups"])<=int(r["sessions"])<=int(r["points"])
    estimates={r["reader"]:r for r in rows("fit")}
    models={r["reader"]:r for r in rows("scores")}
    assert len(estimates)==9 and set(estimates)|{"transfer"}==set(models)
    assert len(models)==10
    for name,s in models.items():
        fit_info=estimates[name if name!="transfer" else "error"]
        assert s["features"]==fit_info["features"] and fit_info["train"]==fit["points"]
        assert s["points"]==test["points"] and s["positive"]==test["positive"]
        assert 0<=float(fit_info["gradient_billionths"])<1000 and 0<float(s["log_loss"])<1
    look={}
    ranks=rows("rank")
    for r in ranks:
        key=r["frame"],r["percent"],r["reader"]
        assert key not in look and r["reader"] in models
        look[key]=a=cut_from(r)
        n,positive,slots=(int(r[k]) for k in ("total","positive","slots"))
        frame=split[key[0]]
        assert (n,positive)==(int(frame["points"]),int(frame["positive"]))
        assert slots==n*int(r["percent"])//100==int(r["above"])+a.slots
        assert value(a.mean())==float(r["mean"]) and value(positive-a.mean())==float(r["missed"])
        assert value(100*a.mean()/slots)==float(r["per100"])
        assert value(a.mean()/positive)==float(r["coverage"])
        assert (int(r["low"]),int(r["high"]))==a.bounds()
        if key[2]=="constant":
            assert a.n==n and a.marked==positive and a.slots==slots
    pairs=rows("pairs")
    seen=set()
    for r in pairs:
        key=(r["frame"],r["percent"])
        tag=(*key,r["baseline"])
        assert tag not in seen
        seen.add(tag)
        a,b=look[(*key,"error")],look[tag]
        assert sharp(a,b,int(r["shared"]),int(r["shared_pos"]))==(int(r["low"]),int(r["high"]))
        assert value(a.mean()-b.mean())==float(r["difference"])
        assert int(r["slots"])==int(split[key[0]]["points"])*int(key[1])//100
        assert value(100*(a.mean()-b.mean())/int(r["slots"]))==float(r["per100"])
    assert (len(look),len(seen))==(40,20)
    primary,=[r for r in pairs if (r["frame"],r["percent"],r["baseline"])==("test","5","clock")]
    boot,=rows("bootstrap")
    assert boot["per100"]==primary["per100"] and boot["groups"]==test["groups"]
    assert boot["affected"]==test["affected_groups"] and boot["seed"]=="2106"
    if int(boot["affected"])>=10:
        assert int(boot["draws"])==5000 and float(boot["low95"])<=float(boot["high95"])
        assert (boot["criterion"]=="pass")== (float(boot["low95"])>0)
    else:
        assert boot["criterion"]=="inconclusive"
    assert int(boot["robust"])==int(int(primary["low"])>0)
    print("First-signal ranking at",primary["slots"],"positions. Mean difference",primary["difference"],
          "common tie limits",primary["low"],primary["high"])
    print("Verified all",len(ranks),"first-signal yields and",len(pairs),"paired differences.")


if __name__=="__main__":
    if not __debug__ or sys.argv[1:]:
        raise SystemExit("Use python -S first_check.py with assertions enabled.")
    check()
