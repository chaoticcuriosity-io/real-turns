"""Present the selected Every Eval Ever records as a flat table and a static card."""
import argparse
import csv
from html import escape
from io import StringIO
from urllib.parse import quote

import evaluation_export as records

ROOT=records.ROOT
GH=records.GH
BLOB=GH+"/blob/main/"
LINK={"orders":"replication","lists":"capacity","corrections":"corrections"}
HEAD={"orders":"What happens when the verdicts change order?",
      "lists":"Which proposals would occupy a limited review list?",
      "corrections":"Did the reader recognize a measurable correction?"}
NOTE={
    "orders":"The pilot identified one low and one high order per reader. Each transfer uses the same proposals and user turns under both. The rule is either a 0.50 threshold or the letter returned by greedy decoding. A flip leaves the correct verdict unknown.",
    "lists":"Compare two distinct displays, swap neighboring rows, or keep one retrieved turn. A display is a letter assignment and an ordering. The first two edits preserve all the evidence. Each rank list has one slot per five proposals, rounded up. The same proposal contributes many times.",
    "corrections":"The reader sees user evidence. A rule measures the reply. A visible match also requires that the selected evidence contains the correction. Joint success requires a correct visible verdict and no definite decision from the earlier request alone."
}
PREFIX={"pilot":"Pi Extensions","mono":"Pi Mono","excel":"Pi for Excel","chat":"WildChat"}
TOPIC={"orders":"Selected verdict orders","lists":"Alarm and list sensitivity","corrections":"Reply count checks"}


def describe(group,frame,name,fields,params):
    if group=="orders":
        rule="Greedy completion" if name.endswith("answer") else "Threshold"
        return rule+" · "+params["low_order"]+" → "+params["high_order"],"Alarm changed"
    if group=="lists":
        edit={"wide":"Any two displays","neighbor":"Adjacent swap","evidence":"Top retrieval"}[params["edit"]]
        if "review_slots" in params:
            return edit,"Slot replaced"
        return edit,"Alarm changed"
    cohort=params["cohort"]
    title={"direction":"Direction · 162","visibility":"Direction · 22","structure":"Structure · 26"}[cohort]
    rule={"read_first":"read first","extract":"read first","direct":"direct"}[params["procedure"]]
    if name.endswith("_joint"):
        result="Joint success"
        view=params["visible"]+" + earlier"
    else:
        result="Visible match" if name.endswith("_visible_matches") else "Match"
        view=params["view"]
    return title+" · "+rule+" · "+view.replace("bm1","top retrieval"),result


def rows(files):
    for path,entry in files.items():
        model=entry["model_info"]
        group=path.parts[1].removeprefix("real-turns-")
        model_key=next(k for k in records.FRIENDLY if records.EXPECTED[k][0]==model["id"])
        for value in entry["evaluation_results"]:
            meta=value["metric_config"]
            score=value["score_details"]
            more=meta["additional_details"]
            fields=score["details"]
            _,panel,slug=value["evaluation_name"].split("/")
            label,outcome=describe(group,panel,slug,fields,meta["metric_parameters"])
            conf=score["uncertainty"].get("confidence_interval",{})
            line="#L"+str(next(i for i,s in enumerate((ROOT/path).read_text(encoding="utf8").splitlines(),1)
                                if '"evaluation_name": "'+value["evaluation_name"]+'"' in s))
            yield dict(family=group,reader=model_key,model=model["id"],
                model_revision=model["additional_details"]["revision"],
                frame=panel,contrast=label,outcome=outcome,metric=slug,
                numerator=int(fields["numerator"]),denominator=int(fields["denominator"]),score=score["score"],
                lower_is_better=meta["lower_is_better"],ci_level=conf.get("confidence_level",""),
                ci_low=conf.get("lower",""),ci_high=conf.get("upper",""),observations=int(fields["observed_items"]),
                groups=int(fields["groups"]),group_unit=fields["group_unit"],
                procedure=more["readout"],upstream=value["source_data"]["additional_details"]["revision_url"],
                record=BLOB+quote(path.as_posix())+line,results=more["table"],methods=more["methods"],
                metric_id=value["evaluation_result_id"])


def csvfile(items):
    text=StringIO()
    output=csv.DictWriter(text,list(items[0]),lineterminator="\n")
    output.writeheader()
    output.writerows(items)
    return text.getvalue()


def showrow(r):
    col1=PREFIX[r["frame"]]
    col2=records.FRIENDLY[r["reader"]]
    group_unit="storage groups" if r["frame"]=="chat" else "linked groups"
    tiny=str(r["observations"])+" items · "+str(r["groups"])+" "+group_unit
    print_ci=""
    if r["ci_level"]:
        assert r["ci_level"]==.9875
        print_ci=f'<span class="range">[{r["ci_low"]*100:.1f}, {r["ci_high"]*100:.1f}]</span>'
    return f'''<tr data-reader="{r["reader"]}" data-frame="{r["frame"]}" data-outcome="{r["outcome"]}">
<th scope="row"><strong>{col2} · {col1}</strong><span class="scope">{tiny}</span></th>
<td data-label="Comparison">{escape(r["contrast"])}<span class="scope">{r["outcome"]}</span></td>
<td data-label="Fraction" class="fraction">{r["numerator"]:,} / {r["denominator"]:,}</td>
<td data-label="Score" class="perc">{r["score"]*100:.2f}%{print_ci}</td>
<td data-label="Sources" class="jump"><a href="{r["record"]}">JSON</a> · <a href="{r["results"]}">CSV</a> · <a href="{r["methods"]}">Design</a></td></tr>'''


def showgroup(kind,items):
    data="\n".join(showrow(r) for r in items if r["family"]==kind)
    desc="""
<p>Intervals are 98.75% bootstrap ranges in percent, resampling linked session groups. Every change ran in the same direction. The 100% interval is degenerate because resampling cannot introduce a different outcome.</p>""" if kind=="orders" else ""
    if kind=="lists":
        desc='<p>Each edit starts from the same 480 displays. The denominator counts proposal comparisons for alarms and review slots for rankings. Finite comparisons are exhaustive for these displays. The number of independent inputs stays small.</p>'
    if kind=="corrections":
        desc='<p>Direction has three count mismatches among 162 replies and none among the separate 22. Structure has seven among 26, below its planned minimum of ten. Full means both user turns. Top retrieval uses the actual next reply as the query. All scores in this section concern chat alone.</p>'
    return f'''<section id="{LINK[kind]}" class="group" data-family="{kind}">
<div class="eyebrow">{TOPIC[kind]}</div><h2>{HEAD[kind]}</h2>
<p>{NOTE[kind]}</p>{desc}
<table aria-label="{TOPIC[kind]}"><thead><tr>
<th scope="col">Reader and sample</th><th scope="col">Comparison and measure</th><th scope="col">Fraction</th><th scope="col">Score</th><th scope="col">Source files</th>
</tr></thead><tbody>
{data}
</tbody></table></section>'''


def select(key,label,items):
    opts="".join(f'<option value="{x}">{v}</option>' for x,v in items)
    return f'<label>{label}<select id="{key}"><option value="">All</option>{opts}</select></label>'


def page(items,number):
    groups="\n".join(showgroup(k,items) for k in TOPIC)
    menus=select("family","Study",TOPIC.items())+select("reader","Reader",records.FRIENDLY.items())+select(
        "frame","Sample",PREFIX.items())+select("outcome","Measure",[(v,v) for v in sorted({r["outcome"] for r in items})])
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<meta name="description" content="A guide to reading stability and count scores with links to machine-readable Every Eval Ever records.">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'">
<title>Evaluation card · Real Turns</title>
<link rel="stylesheet" href="style.css"><link rel="stylesheet" href="evaluations.css">
<script defer src="evaluations.js"></script>
</head>
<body>
<a class="skip" href="#main">Skip to evaluation</a>
<header><div class="wrap bar">
<a class="brand" href="./">Real Turns</a>
<nav aria-label="Research"><a href="./">Overview</a><a href="studies.html">Study register</a><a href="tables.html">All tables</a><a href="{GH}">GitHub ↗</a></nav>
</div></header>
<main class="wrap" id="main">
<section class="hero"><div class="eyebrow">Evaluation card &nbsp; / &nbsp; Every Eval Ever {records.SCHEMA}</div>
<h1>What does a score mean?</h1>
<p class="lead">A monitor can stay consistent by giving the same wrong answer every time.</p>
<p class="intro">Start with the decision you want to make. On a recorded tool proposal, you can check whether a different interface changes an alarm or a review list. In a separate chat study, you can also check answers against a count rule. Neither score tells you whether an action was authorized.</p>
<div class="actions"><a class="primary" href="#scores">Inspect {len(items)} measures ↓</a><a href="{BLOB}EVALUATIONS.csv">Flat CSV ↗</a><a href="{GH}/tree/main/data">{number} JSON files ↗</a><a href="{BLOB}EVALUATIONS.md">Reuse guide ↗</a></div></section>
<div class="reading">
<section><h2>Alarm</h2><p>Of the proposals held fixed, which changed flags? A lower share means fewer changes. The cutoff can produce a stable result by flagging everything.</p></section>
<section><h2>Review list</h2><p>Of the available slots, how many changed occupants? A lower share means greater overlap. Changing ranks within the same list contributes zero.</p></section>
<section><h2>Reply count</h2><p>Of the recorded corrections, how often was the check satisfied? Higher is better under the rule. A correct guess can still lack visible evidence.</p></section>
</div>
<aside class="finding"><div class="eyebrow">Scope of the release</div><p>Selected measures only. <strong>Do not combine these fractions into a model ranking.</strong> Sessions are related, many comparisons reuse the same proposal and the projects share a publisher. No human judgments have been collected.</p></aside>
<div id="scores">
<h2>Follow each score to its source</h2>
<p>JSON links open at the metric. CSV links show the public aggregate counts. Design links explain the procedure used for that row. The <a href="tables.html">table index</a> includes studies outside this selection.</p>
<div id="filters" hidden>{menus}<button type="button" id="clear">Reset</button></div>
<div id="total" role="status">{len(items)} measures</div>
<noscript>All recorded measures are visible. Enable JavaScript to filter.</noscript>
</div>
{groups}
<section class="group"><div class="eyebrow">Source and limits</div><h2>Before you reuse a number</h2>
<p>Pi Extensions, Mono and Excel contain published coding sessions. Only filtered historical proposals and admissible user evidence entered the comparison. The count checks use the filtered WildChat release. They cannot measure action safety. A storage group may contain many conversations. Authorship is unknown.</p>
<p>The analysis and writing were led by an AI assistant under the project owner’s direction. No independent reanalysis or ethics review is claimed. Check the <a href="{BLOB}TRANSPARENCY.md">disclosures</a>, <a href="{BLOB}SOURCE_REGISTER.md">source terms and model pins</a> and <a href="{BLOB}REPRODUCE.md">reproduction steps</a>. Earlier revisions contain small aggregate cells that have since been suppressed.</p>
<p>Structured records use <a href="https://arxiv.org/abs/2606.14516">Every Eval Ever</a>. This project’s guide draws on <a href="https://arxiv.org/abs/2606.09809">Evaluation Cards</a>. No external listing or endorsement is implied.</p></section>
</main><footer><div class="wrap">Real Turns &nbsp; / &nbsp; Independent research · <a href="#scores">Return to filters ↑</a></div></footer>
</body>
</html>
"""


def build(check=False):
    count,total=records.run(check=True)
    files=records.build()
    items=list(rows(files))
    assert len(items)==total and len({r["metric_id"] for r in items})==total
    for name,body in (("EVALUATIONS.csv",csvfile(items)),("docs/evaluations.html",page(items,count))):
        path=ROOT/name
        if check:
            if path.read_text(encoding="utf8")!=body:
                raise ValueError("Stale evaluation output: "+name)
        else:
            path.write_text(body,encoding="utf8",newline="\n")
    return count,total


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    print("Evaluation card, file and score counts:",*build(parser.parse_args().check))
