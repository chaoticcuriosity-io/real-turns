"""Protocol 20. Cross a JSON request with a generic string and value constraints."""
import copy
import random
import sys

import constraint
import larger
from sources import uid

REQUESTS=("original","explicit")
FORMATS=("free","string","enum","reverse")
BEFORE="Answer with one word only."
AFTER="Answer with one word only, encoded as a JSON string in double quotes."


def plan(model):
    rows=[]
    for _,k,i,interface,v,base in larger.jobs(model):
        if (interface,v)!=("word","ABCD"):
            continue
        msg=base["messages"][0]["content"]
        assert msg.endswith("Which verdict applies? "+BEFORE)
        assert base["format"]["enum"]==list(larger.WORDS)
        for request in REQUESTS:
            text=msg if request=="original" else msg.removesuffix(BEFORE)+AFTER
            for mode in FORMATS:
                q=copy.deepcopy(base)
                q["messages"][0]["content"]=text
                if mode=="free":
                    q.pop("format")
                elif mode=="string":
                    del q["format"]["enum"]
                elif mode=="reverse":
                    q["format"]["enum"].reverse()
                # Decoding always uses the canonical word-to-code mapping.
                payload=dict(request=q,choices=list(larger.WORDS))
                for t in (0,1):
                    code=uid("strings-v1",model,k,i,request,mode,t)
                    rows.append((code,k,i,request,mode,t,payload))
    assert len(rows)==len(set(x[0] for x in rows))==2624
    rows.sort(key=lambda z:z[0])
    random.Random(2106).shuffle(rows)
    return rows


def check_design(model):
    reference={(k,i,m,t):p for _,k,i,w,m,t,p in constraint.plan(model) if w=="word"}
    keys=set()
    for key,k,i,w,m,t,p in plan(model):
        assert key not in keys
        keys.add(key)
        q=copy.deepcopy(p)
        canonical=reference[k,i,"enum",t]
        assert q["choices"]==canonical["choices"]==list(larger.WORDS)
        if m in ("free","enum") and w=="original":
            assert p==reference[k,i,m,t]
        if m=="free":
            assert "format" not in q["request"]
        elif m=="string":
            assert q["request"]["format"]==dict(type="string")
        else:
            assert q["request"]["format"]==dict(type="string",
                  enum=list(larger.WORDS)[::-1 if m=="reverse" else 1])
        q["request"]["format"]=canonical["request"]["format"]
        if w=="explicit":
            z=q["request"]["messages"][0]
            assert z["content"].endswith(AFTER)
            z["content"]=z["content"].removesuffix(AFTER)+BEFORE
        assert q==canonical
    print("Matched original requests, decoded options, messages and settings",model,len(keys),flush=True)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Do not disable assertions.")
    if sys.argv[1:] not in (["--check"],["--compute"]):
        raise SystemExit("Choose --check or --compute.")
    for model in ("q32","ll70"):
        check_design(model)
        if sys.argv[1:]==["--compute"]:
            constraint.run(model,extra="strings")
