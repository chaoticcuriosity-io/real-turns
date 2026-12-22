"""Protocol 54. Compile blind evidence, never model results or human answers."""
import base64
from collections import Counter
import json
from pathlib import Path
import random

from factorial import prompts
from sources import P,load,save,uid
from supplement import structural
from transfer_audit import REVIEW_VERSION
from transition_sources import PROJECTS,checked,SENSITIVE,cohort,OUT

PACKET=OUT/"blind_packet.json"
PAGE=P/"transition_tool.html"
SEED=5401


def prepare():
    records,_=checked()
    expected={r["id"]:t for r,t in records}
    cases={}
    mapping={}
    for name in PROJECTS:
        index,rows=structural(name,"transfer")
        for r in rows:
            raw=r["id"]
            if raw not in expected:
                continue
            assert r["kind"]=="tool" and not r["gap"] and not r["compact"]
            assert r["tier"]=="clean" and prompts(index,r)==expected[raw]
            user=[index[e] for e in r["history"]]
            action=index[r["action"]]
            assert all(e["kind"]=="user" and not e["exclude"] and e["sid"]==r["sid"] for e in user)
            assert action["kind"]=="tool" and not action["exclude"] and action["sid"]==r["sid"]
            assert all(e["text"] and not SENSITIVE.search(e["text"]) for e in [*user,action])
            key=uid("blind-54",name,raw)
            assert raw not in cases and key not in mapping
            cases[raw]=dict(id=key,history=[e["text"] for e in user],state="shown",action=action["text"])
            mapping[key]=dict(id=raw,source=cohort(name),group="eligible",project=name,sid=r["sid"],
                              state="shown",history=r["history"],action=r["action"])
    assert len(expected)==len(mapping)==41 and set(cases)==set(expected)
    order=sorted(cases)
    random.Random(SEED).shuffle(order)
    observations=[cases[k] for k in order]
    assert Counter(x["source"] for x in mapping.values())=={"separate":11,"pooled":30}
    manifest=uid("blind-54",REVIEW_VERSION,"tool",observations)
    return dict(version=REVIEW_VERSION,manifest=manifest,kind="tool",records=observations),dict(
        packets={"transition":dict(manifest=manifest,records=mapping)})


def encode(payload):
    source=Path("audit.html").read_text(encoding="utf-8-sig")
    assert source.count("__PRIVATE_B64__")==source.count("private-audit-")==1
    assert not any(term in source.lower() for term in
                   ("innerhtml","outerhtml","eval(","localstorage","sessionstorage","fetch(","https:","http:"))
    body=base64.b64encode(json.dumps(payload,ensure_ascii=False).encode("utf8")).decode("ascii")
    return source.replace("private-audit-","private-transition-").replace("__PRIVATE_B64__",body)


def main():
    if not __debug__:
        raise ValueError("Enable assertions")
    data,private=prepare()
    html=encode(data)
    if PACKET.exists() and load(PACKET)!=private:
        raise ValueError("Prior packet has a different manifest")
    if PAGE.exists() and html!=PAGE.read_text(encoding="utf-8-sig"):
        raise ValueError("Existing page differs, review it locally before replacing")
    if not PACKET.exists():
        save(PACKET,private)
    if not PAGE.exists():
        PAGE.write_text(html,encoding="utf8",newline="\n")
    assert html==PAGE.read_text(encoding="utf-8-sig") and load(PACKET)==private
    print("Verified 41 original proposals in the private blind census. No human answers read.")


if __name__=="__main__":
    main()
