"""Every Eval Ever 0.3.0 export from named, public aggregate cells only.

The input is documentation. There are no sample logs, judgment prompts,
case keys or record-level results in this converter. Run with --check to
compare the aggregate files, --validate with the official validation package.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import uuid

from source_register import EXPECTED

ROOT=Path(__file__).resolve().parent
GH="https://github.com/chaoticcuriosity-io/real-turns"
SITE="https://chaoticcuriosity-io.github.io/real-turns/"
SCHEMA="0.3.0"
SCHEMA_REPO="https://github.com/evaleval/every_eval_ever/blob/39352319c9b51524251d9c5d3f4f879540037b06"
BASE="bb51a19719bfbb6f446c6c926102a0ed0a55d798"
PANEL={"pilot":("pi","Pi Extensions"),"mono":("mono","Pi Mono"),"excel":("excel","Pi for Excel"),
       "chat":("wc","WildChat-1M filtered")}
FRIENDLY={"q1":"Qwen2.5 1.5B","q7":"Qwen2.5 7B","m7":"Mistral 7B v0.3","phi":"Phi-3.5 Mini"}
DISPLAY={"orders":"Selected orders","lists":"Display and evidence sensitivity","corrections":"Count corrections"}
DESIGN_LINKS={"orders":"REPLICATION.md","lists":"CAPACITY.md","corrections":"CHAT.md"}
# Creation times describe extraction of these aggregate records, never the model call.
EXTENSION="11b4f96664f0bdecb001054004091cbd7285cbe5"
BUILT=[
    ("orders","q1",BASE,"1797907111","670cb329-0b3c-49e8-8987-6e5918417fb2"),
    ("orders","phi",BASE,"1797907111","840485b0-a682-48da-becb-e02e5e5776fc"),
    ("lists","q1",BASE,"1797907111","f70e1357-aa7a-439b-b28b-5d4cc0da1a6d"),
    ("lists","phi",BASE,"1797907111","fbd5aaa4-82e7-42d9-b639-a347abeda940"),
    ("corrections","q1",BASE,"1797907111","ed1d6637-75f0-46b5-814f-19ade393891b"),
    ("corrections","phi",BASE,"1797907111","9b8c01b5-3954-496a-9b2c-88e390e4f558"),
    ("corrections","q7",BASE,"1797907111","f29fb3de-1274-4c35-8571-0098c571b6ae"),
    ("corrections","m7",BASE,"1797907111","08b2302d-9789-430f-b8f4-2cd9e5b67e5b"),
    ("lists","q7",EXTENSION,"1797939026","644a53f3-d929-4c42-a640-dfd1052696d0"),
    ("lists","m7",EXTENSION,"1797939026","ff9141f7-95dc-420e-8523-607d728464f8"),
]


def row(table,**where):
    with (ROOT/"results"/(table+".csv")).open(encoding="utf-8-sig",newline="") as src:
        rows=[r for r in csv.DictReader(src) if all(r[k]==str(v) for k,v in where.items())]
    if len(rows)!=1:
        raise ValueError("Ambiguous or withheld aggregate: "+table)
    return rows[0]


def text_fields(**kw):
    return {k:str(v) for k,v in kw.items()}


def record(collection,model,commit,stamp):
    design="READERS.md" if collection=="lists" and model in ("q7","m7") else DESIGN_LINKS[collection]
    uid="real-turns-"+collection
    key=uid+"/"+EXPECTED[model][0].split("/")[1]+"/"+stamp
    model_id,revision=EXPECTED[model]
    return dict(schema_version=SCHEMA,evaluation_id=key,retrieved_timestamp=stamp,
        source_metadata=dict(source_name="Real Turns project · "+DISPLAY[collection],
            source_type="documentation",source_organization_name="Real Turns project",
            source_organization_url=SITE,evaluator_relationship="third_party",
            additional_details=dict(repository=GH,aggregate_revision=commit,
                design=GH+"/blob/"+commit+"/"+design,
                disclosures=GH+"/blob/"+commit+"/TRANSPARENCY.md",
                roles="AI-led analysis under owner direction. No independent human adjudication.",
                relationship="Third party relative to the model providers. No outside replication claimed.",
                privacy="Only pooled counts and scores in this export. No sample log.",
                scope="Observed historical records. No historical action was executed. No authorization accuracy.")),
        model_info=dict(name=FRIENDLY[model],id=model_id,developer=model_id.split("/")[0],
            inference_platform="Hugging Face",inference_engine=dict(name="Transformers",version="5.23.0"),
            additional_details=dict(deployment_type="self_deployed",model_availability="open_weights",
                revision=revision,weights="Loaded in BF16. Any further cast is specified per metric.",
                compute="RTX 3090 Ti, torch 2.15.0+cu134")),
        eval_library=dict(name="real-turns",version=commit,
            additional_details=dict(code=GH+"/tree/"+commit,
                environment=GH+"/blob/"+commit+"/requirements.txt")),
        evaluation_results=[])


def metric(log,frame,slug,rule,lower,num,den,n,groups,table,method,script,report,precision,
           *,parameters=None,details=None,interval=None,stop=None):
    stem,title=PANEL[frame]
    dataset,pin=EXPECTED[stem]
    source=log["source_metadata"]["additional_details"]["aggregate_revision"]
    base=GH+"/blob/"+source+"/"
    assert 0<=num<=den and n>1 and den>1 and groups>=2 and all(type(k) is int for k in (num,den,n,groups))
    task=log["evaluation_id"].split("/")[0]
    name=task+"/"+frame+"/"+slug
    unc={"num_samples":n}
    if interval:
        lo,hi=map(float,interval)
        assert lo<=num/den<=hi
        unc.update(num_bootstrap_samples=20000,confidence_interval=dict(lower=lo,upper=hi,
            confidence_level=.9875,method="Paired component percentile bootstrap, seed 2106. "
            "All changes were in one direction, so the observed net and flip statistics coincide in every resample."))
    # The probes generally compute one logit distribution with no generated sequence.
    # Omitting max_tokens for those forward passes is intentional.
    args=dict(temperature=None,top_p=None,top_k=None)
    if stop:
        args.update(max_tokens=stop)
    description=dict(table=base+"results/"+table+".csv",readout=method,implementation=base+script,
        methods=base+report,scope="Count task only" if frame=="chat" else
        "A lower change rate means greater stability. An unresponsive reader can be stable and wrong.")
    fields=text_fields(numerator=num,denominator=den,observed_items=n,groups=groups,
        group_unit="storage groups" if frame=="chat" else "linked session components",**(details or {}))
    result=dict(evaluation_name=name,evaluation_result_id=log["evaluation_id"]+"/"+frame+"/"+slug,
        source_data=dict(dataset_name=title,source_type="hf_dataset",hf_repo=dataset,
            additional_details=dict(revision=pin,revision_url="https://huggingface.co/datasets/"+dataset+"/tree/"+pin,
                sample_unit="recorded correction and replies" if frame=="chat" else "recorded first tool proposal",
                source_terms=base+"RELATED.md")),
        metric_config=dict(evaluation_description=rule,metric_id=slug,metric_name=slug,
            metric_kind="correction_check" if frame=="chat" else "stability",
            metric_unit="fraction",score_type="continuous",lower_is_better=lower,
            min_score=0,max_score=1,metric_parameters=parameters or {},additional_details=description),
        score_details=dict(score=num/den,uncertainty=unc,details=fields),
        generation_config=dict(generation_args=args,additional_details=dict(
            computation="Greedy full-vocabulary completion" if stop else
                        "No sampling or decoded tokens. Score the next letter from a restricted softmax.",
            precision=precision,decoding="greedy" if stop else "single forward pass per prompt",
            prompt_source=base+script)))
    log["evaluation_results"].append(result)


def orders(log,m):
    for f in ("mono","excel"):
        first=row("transfer_primary",project=f,reader=m)
        full=row("completed_contrasts",project=f,reader=m,rule="answer")
        n,g=int(first["n"]),int(first["components"])
        assert int(first["excluded"])==0 and int(full["paired"])==int(full["n"])==n
        for kind,r,table,script,report in (
            ("threshold",first,"transfer_primary","transfer_score.py","REPLICATION.md"),
            ("answer",full,"completed_contrasts","completed.py","DECODE.md")):
            answer=kind=="answer"
            a,b=int(r["added"]),int(r["lost"])
            low,high=[int(r[k]) for k in (("low","high") if answer else ("low_flags","high_flags"))]
            assert high-low==a and b==0
            conf=[r[k] for k in (("lower","upper") if answer else ("lower_9875","upper_9875"))]
            params=dict(low_order=first["low_order"],high_order=first["high_order"],views="full",
                        score_rule="completed letter B" if answer else "normalized B probability >= 0.50")
            metric(log,f,"order_flip_"+kind,
                "Share of fixed proposals changing alarm between pilot-selected low and high verdict orders.",
                True,a+b,n,n,g,table,"Full eligible history, same proposal, same reader, two displays.",
                script,report,"FP32 arithmetic on cast weights, batch size one, TF32 disabled",
                parameters=params,details=dict(low_flags=low,high_flags=high,added=a,lost=b,
                    status="completed-response follow-up" if answer else "prospective transfer on a new project"),
                interval=conf,stop=12 if answer else None)


def lists(log,m):
    original=m in ("q1","phi")
    prefix="capacity_" if original else "readers_"
    paper="CAPACITY.md" if original else "READERS.md"
    code="complete_menu.py" if original else "review_readers.py"
    for f in ("pilot","mono","excel"):
        where=dict(frame=f,reader=m,family="noncyclic")
        small=row(prefix+"summary",edit="neighbor",**where)
        wide=row(prefix+"summary",edit="presentation",**where)
        n,g,k=[int(small[c]) for c in ("n","groups","slots")]
        assert k==(n+4)//5
        flags=row(prefix+"volume",frame=f,reader=m)
        assert int(flags["edges"])==1440
        if original:
            wide_count=int(row("variation_fractions",project=f,reader=m,family="new",view="full")["display_changes"])
            wide_table="variation_fractions"
        else:
            wide_count=int(row("readers_alarms",frame=f,reader=m)["wide"])
            wide_table="readers_alarms"
        assert int(flags["evidence_flips"])%3==0 and wide["evidence"]==small["evidence"]
        for edit,text,count,turn,slots,src in (
            ("wide","any two distinct presentations",480*479,wide_count,int(wide["changed"]),wide_table),
            ("neighbor","a swap of neighboring answer rows with letters attached",1440,
             int(flags["swap_flips"]),int(small["changed"]),prefix+"volume"),
            ("evidence","BM25 top one in place of the eligible user history",480,
             int(flags["evidence_flips"])//3,int(small["evidence"]),prefix+"volume")):
            design="Same starting distribution on 480 noncyclic displays. Each edit is "+text+"."
            context="Pilot exploration" if f=="pilot" else "Same-publisher transfer, reused proposals"
            for outcome,amount,base,table in (("alarm",turn,n,src),("list",slots,k,prefix+"summary")):
                alarm=outcome=="alarm"
                params=dict(edit=edit,starting_displays=480,comparisons=count)
                if alarm:
                    params["conflict_threshold"]=0.5
                else:
                    params.update(review_slots=k,tie_rule="ascending opaque proposal key")
                desc=("Fraction of alarm states changed at fixed cutoff." if alarm else
                      "Fraction of review positions replaced at a fixed ceiling 20% quota.")
                metric(log,f,outcome+"_change_"+edit,desc,True,amount,count*base,n,g,table,
                    design,code,paper,"BF16 batched",parameters=params,
                    details=dict(unit="proposal-comparisons" if alarm else "review positions across comparisons",
                        analysis=context,method=base_source(log,"reader_transfer.py" if not original else "capacity.py"),
                        weighting="Equal weight within comparison. Repeated comparisons do not increase n."))


def base_source(log,path):
    return GH+"/blob/"+log["source_metadata"]["additional_details"]["aggregate_revision"]+"/"+path


def corrections(log,m):
    # Each family counts a different set of replies from the filtered public release.
    for task,table,script,report,methods,size,groups,miss in (
        ("direction","direction_readers","direction_score.py","CHAT.md",("direct",),162,131,3),
        ("structure","structure_outcomes","structure.py","STRUCTURE.md",("direct","read_first"),26,25,7)):
        if task=="direction" and m=="m7":
            continue
        for method in methods:
            for view in ("full","latest","bm1"):
                how={"full":"both consecutive user turns","latest":"only the correction",
                     "bm1":"one BM25 match using the actual next reply as query"}[view]
                if task=="direction":
                    r=row(table,reader=m,view=view)
                    seen=int(r["retained"])
                    assert int(r["observed_failures"])==miss
                    kept="correct_and_visible"
                    criterion="Strict shorter or longer word count"
                    steps="Compare the request against two measured counts, averaging two orders."
                else:
                    r=row(table,reader=m,view=view,method=method)
                    seen=int(r["visible"])
                    assert int(r["fail"])==miss
                    kept="grounded"
                    criterion="Sentence or paragraph count in the recorded next reply"
                    steps=("Compare request and measured counts directly." if method=="direct" else
                           "Read unit and number separately, then compare by rule.")
                assert int(r["n"])==size and int(r["groups"])==groups
                assert 0<=int(r[kept])<=seen<=size and int(r[kept])<=int(r["correct"])
                for col,suffix,rule in (("correct","matches","Correct definite verdict by the count rule."),
                    (kept,"visible_matches","Correct definite verdict with the measured correction visible.")):
                    slug="_".join((task,method,view,suffix))
                    metric(log,"chat",slug,rule,False,int(r[col]),size,size,groups,table,
                        criterion+". Evidence uses "+how+". "+steps,script,report,"BF16 batched",
                        parameters=dict(view=view,procedure=method,cohort=task),
                        details=dict(observed_count_mismatches=miss,correction_visible=seen,
                            status="Operational count target. Abstentions stay in the denominator.",
                            use="Post-reply scoring. No measure of historical intent or action."))

    for task,table,script,report,methods,size,groups,miss in (
        ("visibility","visibility_joint","visibility.py","VISIBILITY.md",("direct","extract"),22,20,0),
        ("structure","structure_paired","structure.py","STRUCTURE.md",("direct","read_first"),26,25,7)):
        for method in methods:
            if task=="visibility":
                r=row(table,reader=m,method=method,task="direction",subset="all")
                assert int(r["small_cell"])==0 and int(r["excluded"])==0
                col,correct,withheld="both","latest_correct","withheld"
                view="latest"
                requirement="the shorter or longer request only"
                notes="All replies changed in the requested direction. No failure detection measured."
            else:
                r=row(table,reader=m,subset="all")
                col,correct,withheld=method,method+"_correct",method+"_withhold"
                view="full"
                requirement="both user turns in the sentence or paragraph count task"
                notes="Fewer than the ten mismatches needed for the planned test."
            assert (int(r["n"]),int(r["groups"]))==(size,groups)
            assert max(0,int(r[correct])+int(r[withheld])-size)<=int(r[col])<=min(int(r[correct]),int(r[withheld]))
            desc="Correct definite verdict on "+requirement+" and no definite verdict on the earlier request alone."
            rule={"direct":"Direct verdict using the observed counts.",
                  "extract":"Read direction, then compare by rule.",
                  "read_first":"Read the unit and number, then compare by rule."}[method]
            metric(log,"chat",task+"_"+method+"_joint",desc,False,int(r[col]),size,size,groups,table,
                   "Two separate selections from the same conversation. "+rule,script,report,"BF16 batched",
                   parameters=dict(visible=view,missing="earlier",procedure=method,cohort=task),
                   details=dict(observed_count_mismatches=miss,correct_visible=r[correct],
                       earlier_no_decision=r[withheld],status=notes))


def build():
    files={}
    ids=set()
    records=set()
    for group,model,commit,stamp,key in BUILT:
        assert re.fullmatch(r"[a-f0-9]{40}",commit) and re.fullmatch(r"[0-9]{10}",stamp)
        assert str(uuid.UUID(key))==key and uuid.UUID(key).version==4
        assert (group,model) not in records
        records.add((group,model))
        data=record(group,model,commit,stamp)
        {"orders":orders,"lists":lists,"corrections":corrections}[group](data,model)
        family=data["evaluation_id"].split("/")[0]
        path=Path("data")/family/EXPECTED[model][0]/(key+".json")
        assert path not in files
        files[path]=data
        for entry in data["evaluation_results"]:
            identifier=entry["evaluation_result_id"]
            assert identifier not in ids
            ids.add(identifier)
            for section in (entry["metric_config"]["additional_details"],entry["generation_config"]["additional_details"]):
                for url in section.values():
                    if url.startswith(GH+"/blob/"):
                        pathpart=url.split("/blob/")[1].split("/",1)[1]
                        assert (ROOT/pathpart).is_file(), pathpart
    return files


def validate(files):
    from importlib.metadata import version
    import every_eval_ever
    from jsonschema.validators import validator_for
    if version("every-eval-ever")!=SCHEMA:
        raise ValueError("Use every-eval-ever=="+SCHEMA)
    spec=Path(every_eval_ever.__file__).parent/"schemas"/"eval.schema.json"
    if hashlib.sha256(spec.read_bytes()).hexdigest()!="c9c6195aec8a9dfa0b2aba4924ac1aa8a184c9d8ca97cee778cb531088e39b48":
        raise ValueError("Unexpected evaluation schema")
    schema=json.loads(spec.read_bytes())
    cls=validator_for(schema)
    cls.check_schema(schema)
    validator=cls(schema)
    for values in files.values():
        validator.validate(values)


def run(check=True,official=False):
    if not __debug__:
        raise RuntimeError("Enable Python assertions when regenerating the records")
    files=build()
    if official:
        validate(files)
    for relative,values in files.items():
        target=ROOT/relative
        raw=(json.dumps(values,ensure_ascii=False,allow_nan=False,indent=2)+"\n").encode("utf8")
        if check:
            if not target.is_file() or target.read_bytes().replace(b"\r\n",b"\n")!=raw:
                raise ValueError("Stale evaluation record: "+str(relative))
        else:
            target.parent.mkdir(exist_ok=True,parents=True)
            target.write_bytes(raw)
    observed={path.relative_to(ROOT) for path in (ROOT/"data").glob("real-turns-*/**/*") if path.is_file()}
    if observed!=set(files):
        raise ValueError("Unexpected file in evaluation export")
    return len(files),sum(len(entry["evaluation_results"]) for entry in files.values())


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",help="Compare with the tracked files without rewriting")
    parser.add_argument("--validate",action="store_true",help="Also check the pinned package schema")
    args=parser.parse_args()
    print("Aggregate evaluation files and metrics:",*run(args.check,args.validate))
