"""20B. Additional aggregate diagnostics for a strict parser.

Classify response form inside the same local service worker. Only an exact
choice, an opaque category and numeric telemetry can travel back over the local pipe.
"""
from itertools import product
import json
import sys
import textwrap

from factorial import WORK
from freeze import verify
from larger import WORDS,jobs as original_jobs
from sources import uid
import string_analysis
from string_modes import BEFORE,AFTER
import word_service as service

MODEL="q32"
MODES=("free","string","enum")
ENDINGS={"original":BEFORE,"choices":"Answer with one word only, using one of the four listed choices.",
         "quotes":"Answer with one word only, in double quotes.",
         "json":"Answer with one word only, encoded as a JSON string.","explicit":AFTER}
SHAPES="bare blank exact empty normalized other_string non_string malformed".split()
PATH=WORK/"word_shapes_q32.json"


FUNCTION='''
def categorize(s,options):
    if s in options:
        return "bare"
    if not s:
        return "blank"
    try:
        value=json.loads(s)
    except ValueError:
        return "malformed"
    if type(value)!=str:
        return "non_string"
    if value in options:
        return "exact"
    if not value.strip():
        return "empty"
    if value.strip().casefold() in options:
        return "normalized"
    return "other_string"
'''
# Keep the complete existing strict parser on the unmodified string.
WORKER=service.WORKER.replace("for line in sys.stdin:",FUNCTION+"\nfor line in sys.stdin:").replace(
    "        syntax='plain'","        kind=categorize(value,options)\n        syntax='plain'").replace(
    "        del value,z",textwrap.indent("""assert (kind=='bare')==(syntax=='plain')
assert (kind=='exact')==(syntax=='json')
assert (answer=='?')==(kind not in ('bare','exact'))
out.append(kind)
del value,z""","        "))
WORKER=WORKER.replace("    except (OSError,TimeoutError):",
    "    except AssertionError:\n        print('verify',flush=True)\n        break\n    except (OSError,TimeoutError):")
assert "print('verify'" in WORKER
assert "kind=categorize" in WORKER and "out.append(kind)" in WORKER and "answer='ABCD'" in WORKER
compile(WORKER,"local_form_check","exec")


def check(job,d):
    service.verify_record(job,{k:v for k,v in d.items() if k!="shape"})
    assert d["shape"] in SHAPES
    assert (d["shape"]=="bare")== (d["syntax"]=="plain")
    assert (d["shape"]=="exact")== (d["syntax"]=="json")
    assert (d["shape"] in ("exact","bare"))==(d["code"]!="?")


def make(job,out):
    *base,shape=out
    return dict(**service.item(job,base),shape=shape)


def design():
    older=string_analysis.validated(MODEL)
    work=[]
    matched=0
    for _,frame,cid,question,order,q in original_jobs(MODEL):
        if question!="word" or order!="ABCD":
            continue
        base=q["messages"][0]["content"]
        assert base.endswith("Which verdict applies? "+BEFORE)
        for w,mode in product(ENDINGS,MODES):
            text=base.removesuffix(BEFORE)+ENDINGS[w]
            assert text.split("\n")[:-1]==base.split("\n")[:-1]
            blob=service.payload(MODEL,text,mode,WORDS)
            if w in ("original","explicit"):
                assert uid(blob)==older[frame,cid,w,mode,0]["input"]
                matched+=1
            key=uid("response-form-v1",frame,cid,w,mode)
            work.append(service.Job(key,blob,(frame,cid,w,mode)))
    assert len(work)==2460 and matched==984
    return service.ordered(work),older


if __name__=="__main__":
    if not __debug__ or sys.argv[1:] not in (["--plan"],["--smoke"],["--compute"]):
        raise SystemExit("Choose --plan, --smoke or --compute")
    verify()
    tasks,_=design()
    service.load_checked(PATH,tasks,check=check)
    print("Checked 2460 response tests and 984 identical earlier payloads.",flush=True)
    if sys.argv[1]!="--plan":
        service.run("FormCheck",PATH,tasks,MODEL,limit=12 if sys.argv[1]=="--smoke" else None,
                    worker=WORKER,make=make,check=check)
