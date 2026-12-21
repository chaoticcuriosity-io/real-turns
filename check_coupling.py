"""A second path through Protocol 41, using exhaustive crossed displays.

Uses the existing unrounded private scores. No new data acquisition.
Run with --design for an outcomes-free comparison to the published schedules.
"""
import csv
from itertools import permutations
from pathlib import Path
import sys

import numpy as np

import matched_chat as mc
from matched_chat_analysis import guard,STEMS
from paired_schedule import DESIGN
from sources import load


def table(s):
    with Path("results",s+".csv").open(encoding="utf8",newline="") as src:
        return list(csv.DictReader(src))


def design():
    perm=list(map("".join,permutations("ABCD")))
    original=table("paired_fit")
    schedules=[]
    for j,r in enumerate(original):
        serial=[r["order"+str(i)] for i in range(1,5)]
        assert int(r["index"])==j and all(len(set(row))==4 for row in zip(*serial,strict=True))
        schedules.append([24*k+perm.index(s) for k,s in enumerate(serial)])
    assert np.array_equal(np.array(schedules),DESIGN)
    assert len(schedules)==len(set(map(tuple,schedules)))==576
    assert len([z for z in original if int(z["selected"])])==1
    assert original[154]["selected"]=="1"
    cyclic=["ABCD","BCDA","CDAB","DABC"]
    assert [(m,v) for m in cyclic for v in perm]==list(mc.DISPLAYS[:96])
    for r in mc.READERS:
        assert r in mc.MODELS
    return np.array(schedules)


def result(tables,name,**kw):
    row,=[r for r in tables[name] if all(r[k]==v for k,v in kw.items())]
    return row


def tally(left,right,labels,second,ref_delta,block,tables):
    # Arrays are schedules x replies x 4. This includes every ordered pair, even
    # schedules that are identical in the independent comparison.
    x=left[:96]
    y=right[:96]
    for mode in ("single","balanced"):
        if mode=="balanced":
            x=(left[block[:,0]]+left[block[:,1]]+left[block[:,2]]+left[block[:,3]])*.25
            y=(right[block[:,0]]+right[block[:,1]]+right[block[:,2]]+right[block[:,3]])*.25
        def choice(scores,goal):
            a,b,c,d=np.moveaxis(scores,-1,0)
            picks=np.full_like(a,2,dtype=np.int64)
            picks[d>=.5]=3
            picks[a>=.5]=0
            picks[b>=.5]=1
            return (picks==goal),((picks==goal)|((goal==3)&(picks==2)))
        a,_=choice(x,labels)
        b,wide=choice(y,second)
        sums=dict(independent=0.,paired=0.,cross=0,both=0,extra=0,extra_diag=0,
                  product_matched=0.,product_independent=0.)
        for i in range(len(labels)):
            loss=(y[:,i,1][None,:]-x[:,i,1][:,None]-ref_delta[i])**2
            sums["independent"]+=float(loss.mean())
            sums["paired"]+=float(np.diagonal(loss).mean())
            product=np.outer(x[:,i,labels[i]],y[:,i,second[i]])
            sums["product_matched"]+=float(np.diagonal(product).mean())
            sums["product_independent"]+=float(product.mean())
            event=np.logical_and.outer(a[:,i],b[:,i])
            counts=np.logical_and.outer(a[:,i],wide[:,i])
            sums["both"]+=int(np.diagonal(event).sum())
            sums["cross"]+=int(event.sum())
            sums["extra"]+=int(counts.sum())
            sums["extra_diag"]+=int(np.diagonal(counts).sum())
        e=sums.pop("cross"),sums.pop("both")
        g=sums.pop("extra"),sums.pop("extra_diag")
        for rule,v in zip(("strict","generous"),(e,g),strict=True):
            r=result(tables["all"],"joint",**tables["key"],design=mode,rule=rule)
            assert v==(int(r["cross"]),int(r["both"]))
        r=result(tables["all"],"error",**tables["key"],design=mode)
        for k,v in sums.items():
            assert abs(float(r[k])-v/len(labels))<=1e-12


def check():
    schedules=design()
    all_tables={name:table("coupling_"+name) for name in STEMS}
    guard(all_tables)
    records=mc.confirm()
    arrays={}
    for model in mc.READERS:
        serial=[]
        for j,(assignment,_) in enumerate(mc.DISPLAYS):
            data,_,_=mc.recover(model,j,records)
            p=np.array([[[z["p"].get(k,np.nan) for k in "ABCD"] for z in row] for row in data])
            serial.append(p[:,:,[ord(letter)-65 for letter in assignment]])
        arrays[model]=np.stack(serial)
    common=np.logical_and.reduce([np.isfinite(a).all(axis=(0,2,3)) for a in arrays.values()])
    for r in all_tables["frames"]:
        scores=arrays[r["reader"]]
        included=np.isfinite(scores).all(axis=(0,2,3)) if r["panel"]=="own" else common
        ix=[i for i,v in enumerate(records) if v["frame"]==r["frame"] and included[i]]
        assert len(ix)==int(r["n"])
        visible=np.array([0 if records[i]["met"] else 1 for i in ix])
        for pair in ("primary","retrieval"):
            first=scores[:,ix,0 if pair=="primary" else 2,:]
            indices=[1 if pair=="primary" or not records[i]["kept"] else 0 for i in ix]
            other=scores[:,ix,indices,:]
            assert first.shape==other.shape==(576,len(ix),4)
            goal=np.where(indices,3,visible)
            target=(other[96:,:,1]-first[96:,:,1]).mean(axis=0)
            key={k:r[k] for k in ("frame","reader","panel")}
            key["pair"]=pair
            tally(first,other,visible,goal,target,schedules,dict(key=key,all=all_tables))
    print("Verified all crossed chat designs by enumeration.",flush=True)


if __name__=="__main__":
    if sys.argv[1:]==["--design"]:
        design()
        print("Verified 576 chat schedules against earlier public choices.")
    else:
        assert not sys.argv[1:]
        check()
