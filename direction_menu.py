"""Share one minimized in-memory pass for Protocol 05 and Protocol 06B.
No transcript text is stored after the local inference pass.
"""
import gc
import sys

from complete_menu import relabel, CYCLIC, mapped
from direction_score import READERS, VIEWS, ROOT, acquire, prompt, score
from factorial import ALL, MEANINGS, reader
from sources import save, uid


def evaluate(model, cases, original):
    engine = reader(model)
    outputs = {i:{} for i in original}
    base = {}
    for c in cases:
        if c["multiple_directives"]:
            continue
        i=c["id"]
        earlier,update=original[i]
        views=dict(full=[earlier,update],latest=[update],bm1=[update if c["bm1_hit"] else earlier])
        base[i]={v:prompt(texts,c["prev"],c["next"],"ABCD") for v,texts in views.items()}
        for v, texts in views.items():
            assert relabel(base[i][v],"DCBA","ABCD")==prompt(texts,c["prev"],c["next"],"DCBA")
    for r, assignment in enumerate(CYCLIC):
        for order in ALL:
            jobs, links = {}, {}
            for i, item in base.items():
                for v in VIEWS:
                    q = relabel(item[v],order,assignment)
                    key = uid("direction-menu",model,q)
                    jobs[key] = q
                    links[i,v] = key
            cache=ROOT / f"menu_{model}_{r}_{order}.json"
            z=engine.run([(key,q,MEANINGS) for key,q in jobs.items()],cache)
            for (i,v),k in links.items():
                outputs[i][f"{v}_{r}_{order}"]=mapped(z[k],assignment)
        print("chat menu complete",model,"assignment",r+1,"of 4",flush=True)
    save(ROOT/f"menu_{model}.json",outputs)
    t = engine.torch
    del engine
    gc.collect()
    t.cuda.empty_cache()


def run():
    cases, original = acquire()
    try:
        for model in READERS:
            score(model,cases,original)
        for model in ("q1","phi"):
            evaluate(model,cases,original)
    finally:
        original.clear()
    print("Separate correction-direction study and extended panels completed.",flush=True)


if __name__=="__main__":
    if sys.argv[1:]!=["--compute"]:
        raise SystemExit("Use --compute after the plan digest has been fixed.")
    run()
