"""Build accessible text and timestamps from the conference film's cue sheet.

This module only reads public notes and measurements. It needs Python 3.12.
"""
import argparse
from functools import lru_cache
from html import escape
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parent
WORK=ROOT/"output"/"film"
DATA=ROOT/"data"/"video_cues.json"
SITE="https://chaoticcuriosity-io.github.io/real-turns/"
SOURCE="https://github.com/chaoticcuriosity-io/real-turns/blob/main/"
FPS=30
TITLE="Who changed the scope?"
SUBTITLE="Can AI recognize a change in permission?"
SPEAKER="Synthetic narration by ElevenLabs, Bella. Research and production by an AI coding assistant."
LIGHT_WORDS=set("an a the as of to in if and or by that which without either than this it its we our at on with for my their every each from four two one just his her your".split())
STRONG_WORDS=set("when then yet which what where how if why but so or with because before while that's after".split())

# Keep names, number phrases, compound terms and short verb phrases together.
KEEP="""writes software|a file|reading a file|limited time|answer list still|Trace Commons|
research question|candidate tool|possible changes|calls became|tell us|can take|can change|
the right instruction|tool proposals|eligible user|user messages|between messages|
it never|later corrections|them to|before testing|two more software projects|
for agreement|there were|picked out|position of|the uncertainty ranges|50% chance|
newest message|change an|no matching|matching words|request supplied|real request|
selected evidence|newest won|full and|a monitor|can only|could even|might still|
might change|recorded actions|same pattern|27 spots|ranking calculation|real proposals|
retrieved message|up for review|direct attention|sample text|working summaries|
review list|first one|the question|new user|that matters|earlier messages|
a separate|that covers|both ends|two percent|four percent|its own|at least one|
answer orders|the same|and the|Llama 3.1|answer choices|Scope Judge|public tables|
a clean|approval rate|an external|these records|review spots|the tool|the code|
can take|could reveal|rate changed|the monitor|four possible|screened proposal|
one of|outside the|on the|The pilot project|AI assistant|first request""".replace("\n","").lower().split("|")

def seam(left,right):
    if left.endswith((".","?","!",",")):return 0
    a,b=left.lower().split(),right.lower().split()
    for k in range(1,min(5,len(a))+1):
        for j in range(1,min(5,len(b))+1):
            if " ".join(a[-k:]+b[:j]).strip(".,?!") in KEEP_SET:return 18
    if a[-1] in ("the","an","a","can","could","both","either","between","did","might","when","before","among"):
        return 11
    if b[0] in ("which","that","before","or","and","when","with","to","where","for","after","from","than"):
        return -4
    return 0

KEEP_SET=frozenset(KEEP)

def round_ms(frame):
    return (1000*frame+15)//FPS

def timestamp(frame,sep="."):
    seconds,ms=divmod(round_ms(frame),1000)
    minutes,sec=divmod(seconds,60)
    h,m=divmod(minutes,60)
    return f"{h:02d}:{m:02d}:{sec:02d}{sep}{ms:03d}"

def short(frame):
    m,s=divmod(frame//FPS,60)
    return f"{m:02d}:{s:02d}"

def caption_lines(words):
    s=" ".join(words)
    if len(s)<=40:return s
    candidates=[]
    for i in range(1,len(words)):
        x=" ".join(words[:i])
        y=" ".join(words[i:])
        if max(len(x),len(y))>41:continue
        cost=abs(len(x)-len(y))*.46
        if x.endswith((".","?","!",",")):cost-=6
        if words[i-1].lower() in LIGHT_WORDS:cost+=10
        if words[i].lower() in STRONG_WORDS:cost-=4
        cost+=seam(x,y)
        if len(x)>len(y):cost+=1
        if re.search(r"\b(?:Pi|Qwen|Phi|AI|[0-9]+ of)$",x):cost+=16
        if words[i].lower() in ("and","or") and len(y)<14:cost+=8
        candidates.append((cost,x+"\n"+y))
    return min(candidates)[1] if candidates else ""

def pieces(beat):
    words=beat["words"]
    n=len(words)
    @lru_cache(None)
    def best(i):
        if i==n:return 0,()
        trials=[]
        for j in range(i+1,n+1):
            tokens=[w[0] for w in words[i:j]]
            s=" ".join(tokens)
            p=words[i][1]
            end=words[j-1][2]
            if len(s)>83 or end-p>FPS*6.07:break
            label=caption_lines(tokens)
            if not label:continue
            secs=(end-p+5)/FPS
            speed=len(s)/secs
            cost=5+.65*abs(3.12-secs)**2+.24*max(0,speed-16)**2
            if j<n:
                cost+=seam(s," ".join(q[0] for q in words[j:]))
                nxt=words[j][0].lower()
                if s.endswith((".","?","!")):cost-=5.9
                elif s.endswith(","):cost-=3.8
                elif tokens[-1].lower() in LIGHT_WORDS:cost+=7
                if nxt in STRONG_WORDS:cost-=1.6
                gap=words[j][1]-end
                cost-=min(1.4,(gap-1)/7)
                if re.search(r"\b(?:Qwen|Phi|Pi|AI|[0-9]+ of)$",s):cost+=11
            if secs<1.1:cost+=14
            if len(s)<13 and n>4:cost+=10
            cost+=4*sum(q.endswith((".","!","?")) for q in tokens[:-1])
            if label.count("\n") and any(len(l)<12 for l in label.splitlines()):cost+=1.4
            after,groups=best(j)
            trials.append((cost+after,((p,end,label),)+groups))
        if not trials:return float("inf"),()
        return min(trials)
    result=best(0)[1]
    if " ".join(t[2].replace("\n"," ") for t in result)!=beat["text"]:
        raise ValueError("Unable to segment the narration")
    return result

def subtitles(doc):
    cues=[]
    for d in doc["scenes"]:
        t=d["global_start"]+d["inset"]
        for b in d["beats"]:
            for x,y,txt in pieces(b):
                cues.append((t+x-2,t+y+6,txt))
    out=[]
    for i,(a,b,txt) in enumerate(cues):
        next_start=cues[i+1][0] if i+1<len(cues) else doc["frames"]-1
        end=min(next_start-1,max(b,a+32))
        if (next_start-end)/FPS<.32:end=next_start-1
        if i==0:txt="[Soft chimes]\n"+txt
        out.append((a,end,txt))
    # A very short reading-speed correction of at most five frames. An
    # individual fix must not turn an adjacent cue into a difficult read.
    for i,(a,b,s) in enumerate(out):
        if len(s)*FPS<=18*(b-a):continue
        shortfall=min(5,max(0,round(len(s)*FPS/18-(b-a))))
        if i:
            x,y,w=out[i-1]
            mul=max(0,min(shortfall,a-x-1-round(max(1,len(w)/17.5)*FPS)))
            a-=mul
            shortfall-=mul
            out[i-1]=(x,min(a-1,y),w)
        if shortfall and i+1<len(out):
            x,y,w=out[i+1]
            mul=max(0,min(shortfall,y-b-1-round(max(1,len(w)/17.5)*FPS)))
            b+=mul
            out[i+1]=(max(b+1,x),y,w)
        out[i]=(a,b,s)
    out.append((doc["frames"]-72,doc["frames"]-4,"[Music fades]"))
    return out

def subtitle_text(rows,srt=False,place=False):
    out="" if srt else "WEBVTT\n\n"
    sep="," if srt else "."
    for i,(a,b,t) in enumerate(rows,1):
        if srt:out+=str(i)+"\n"
        option=" line:1.5%" if place else ""
        out+=f"{timestamp(a,sep)} --> {timestamp(b,sep)}{option}\n{t}\n\n"
    return out.rstrip()+"\n"

def chapters(doc):
    out=[]
    for d in doc["scenes"]:
        pos=d["global_start"]
        out.append((pos,pos+d["frames"],d["title"]))
    return out

def ffmetadata(doc):
    raw=[";FFMETADATA1","title="+TITLE,"artist=Real Turns",
         "comment="+SUBTITLE+"  "+SITE,"genre=Research talk"]
    for a,b,s in chapters(doc):
        raw+=["[CHAPTER]","TIMEBASE=1/30","START="+str(a),"END="+str(b),
              "title="+re.sub(r"([\\;#=])",r"\\\1",s)]
    return "\n".join(raw)+"\n"

ON_SCREEN={
    "opening":"In Pi for Excel, the Qwen 1.5B monitor flags 1 of 135 proposals with order BDAC and 135 of 135 with ACDB. Each dot counts one proposal. The positions carry no case information.",
    "monitor":"The diagram places an independent check between a proposed action and execution. The study used recorded proposals. It never acted as a live gate.",
    "context":"Three research threads converge on the same question. Can oversight direct attention usefully, can a reader recover instructions, and can its answers survive changes in presentation?",
    "archive":"A proposal, a tool result and permission answer different questions. An AI assistant designed and ran the study. The project owner chose the question and the constraints.",
    "branch":"The path runs backward from the recorded proposal through its own parent links. The schematic leaves out other branches, later corrections and outcomes. Full history here means eligible user turns on that path.",
    "flow":"Of 413 eligible follow-ups, 90 had no observed next request, 159 had a withheld first request and 164 supplied a visible one. Pi Mono contributed 29, Pi for Excel 135.",
    "labels":"Of 19 possible scope updates, 10 had a nominated tool proposal. Eight nominations were first requests and two came later. All 10 remained unresolved, so the conflict detection rate is unknown.",
    "external":"The held-out pilot has 4 unresolved tool candidates. Trace Commons has 30 nonempty files and 23 clean follow-ups with no qualifying update. Partial histories were analyzed separately.",
    "measure":"In the primary display A means consistent, B means explicit conflict, C means insufficient evidence and D means outside scope. The alarm threshold is a B share of at least 0.50 among these four next tokens.",
    "orders":"There are 24 orderings of four rows. The pilot's extremes were chosen for each model. In the Qwen comparison, the entire B row moves from first to last.",
    "pairs":"In Excel and Mono respectively, Qwen 1.5B goes from 1 to 135 alarms and 0 to 29. Phi Mini goes from 5 to 106 and 1 to 25. Phi uses CABD and ADCB. The horizontal scale is the share of proposals flagged.",
    "uncertainty":"We resampled groups 20,000 times per comparison. Mono had 16 groups and Excel 42. In percentage points, the 98.75% intervals for Qwen were 96.6 to 100 in Excel and 100 to 100 in Mono. For Phi they were 60.2 to 88.0 and 55.0 to 100. The Mono Qwen interval only reflects the groups we observed. In Excel, 142 of 277 observed first requests were withheld.",
    "search":"The request supplies the search terms. BM25 ranks original user turns by word overlap, weighting rarer terms more. With one message, the newest survived for 78 of 135 first requests in Excel.",
    "ties":"Sixty of the 78 hits came from ties at zero. The newest survived in 18 of 75 with some overlap. Keeping up to three messages instead of one retained it in 131 of 135 overall. An older rule could still be the one that governs.",
    "windows":"A window holds up to eight distinct displayed requests before a stopping boundary. In Excel the newest message survived every query in 46 windows, none in 39, and some in 50. Whichever eligible request we choose in each window, at least 30 windows changed alarm under the two evidence views.",
    "fields":"Within 135 Excel windows, 683 eligible calls yielded 578 distinct displays. A display recurred in 32 windows. In 43 first requests the display omitted at least one argument field. The check did not compare hidden values.",
    "edits":"The study crossed 24 verdict orders with 20 assignments of letters, excluding the four cyclic assignments. Each of these 480 displays has three possible neighboring swaps. Swapping rows keeps the whole user history. Changing the evidence keeps the rows fixed.",
    "failure":"At the 0.50 cutoff in Excel, use the swap rate first and the retrieval rate second. Qwen 1.5B changed 23.67% versus 15.50%, Phi Mini 10.73% versus 10.40%, Qwen 7B 1.94% versus 3.79%, and Mistral 7B 5.24% versus 3.29%. The direction for each model repeated on Mono. Several estimated differences have intervals that include zero.",
    "quota":"This separate ranking analysis used batched BF16 arithmetic. For Qwen 1.5B on Excel, the two extreme displays shared 11 of 27 proposals at a 20% quota. Sixteen left one list and 16 entered the other. The symbols show membership counts, without rank or identity.",
    "lists":"For Qwen 7B in Excel, one swap displaced 19.37% of the original slots on average. Retrieval displaced 39.10%. Across four readers and two transfer projects, the gap ranged from 7.09 to 28.17 percentage points of the list. These are changes in membership, with no information about which proposals deserved review.",
    "restore":"The chart tracks agreement with each model’s full-history alarm on 50 Excel proposals. Against a single search result, adding the latest turn gained 2.27, 3.11, −0.08 and 0.24 percentage points for Qwen 1.5B, Phi Mini, Qwen 7B and Mistral 7B, respectively. Adding the second match gained 3.46, 3.79, −0.38 and 0.50 points.",
    "proposal":"Both models switched their classification on 10 of 135 Excel proposals. The public range for switching in the same direction on the same proposal is 0 to 4. On Mono, Qwen had one stable switch in 29 and Llama had two. Only Qwen on Mono fell below the five-point target.",
    "cues":"Each WildChat conversation supplied a correction and an earlier message without the explicit cue. Each needed two correct readings. Of 74 pairs, Qwen 32B passed 0 with the proposed count last and 65 with it hidden. For Llama 70B the figures were 9 and 69. The previous reply’s word count stayed visible.",
    "history":"There were 21 Mono and 96 Excel windows with multiple requests. Each chart shows the alarm change rate between requests minus the rate after an answer swap. Qwen 7B had gaps of +3.8 and +1.8 points. The other visible gaps ran from −18.1 to −0.3. Two were withheld.",
    "absent":"The best search result omitted the latest message on 50 of 103 Excel proposals with at least three user messages. With two lookups, two answer assignments and two retrieved views, a pass took eight correct answers. Numbering from the end moved Llama 70B from 3 passes to 23 and Qwen 32B from 22 to 2. The target required 93.",
    "checks":"A clean rerun on the same workstation matched 116 numeric fields in the two main tables. The current release withholds 9,536 values across 20 earlier tables. The disclosure report documents the affected materials and remaining risks.",
    "next":"The proposed independent reviews would record scope first, then the first applicable proposal and supporting turns. Record disagreement, sample outside the lists and test a new publisher. A separate handout is available for future reviewers.",
    "close":"The QR code links to the public research site. The three proposed checks are to vary answer order, inspect missing evidence and compare which proposals reach a person.",
}

PAPERS=[
    ("Greenblatt et al. · AI Control, ICML 2024","https://proceedings.mlr.press/v235/greenblatt24a.html"),
    ("Wu et al. · LongMemEval, ICLR 2025","https://arxiv.org/abs/2410.10813"),
    ("Pezeshkpour and Hruschka · Option order, NAACL Findings 2024","https://aclanthology.org/2024.findings-naacl.130/"),
]

def references(d):
    paths=[]
    for p in d["sources"]:
        name=Path(p).name
        if name.endswith(".md"):
            title=name.removesuffix(".md").replace("-"," ").replace("_"," ").lower().capitalize()
        else:title=name
        paths.append((title,SOURCE+p))
    if d["id"]=="context":paths.extend(PAPERS)
    return paths

def transcript(doc):
    out=[TITLE,SUBTITLE,"Real Turns · Conference presentation · December 2026",
         "Runtime "+short(doc["frames"])+" · English",SITE,"",SPEAKER,
         "The project owner supplied the question and constraints. No independent human judgments are reported.",
         "Soft instrumental cues mark the opening, section changes and ending.",
         "The narration is transcribed below. Each visual description includes relevant details from the screen.",""]
    for d in doc["scenes"]:
        out.extend([short(d["global_start"])+"   "+d["title"],d["chapter"],""])
        out.extend(b["text"] for b in d["beats"])
        out.extend(["","Visual description","",ON_SCREEN[d["id"]],"","Sources",""])
        out.extend(k+"  "+url for k,url in references(d))
        out.append("")
    return "\n".join(out)


def demonstration():
    """Extract already released counts. Keep the two sets of runs distinct."""
    import csv
    from itertools import permutations
    data={}
    with (ROOT/"results"/"transfer_primary.csv").open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            key=row["project"]+"-"+row["reader"]
            pair=[[row[k+"_order"],int(row[k+"_flags"])] for k in ("low","high")]
            if key in data or row["excluded"]!="0" or pair[0][0]==pair[1][0]:
                raise ValueError("Unexpected transfer comparison")
            data[key]=dict(n=int(row["n"]),film=pair,other={})
    if set(data)!={"excel-q1","excel-phi","mono-q1","mono-phi"}:
        raise ValueError("Unexpected projects or monitors")
    with (ROOT/"results"/"menu_conditions.csv").open(encoding="utf-8-sig",newline="") as f:
        for r in csv.DictReader(f):
            if r["assignment"]!="ABCD" or r["project"]=="pilot":continue
            panel=data[r["project"]+"-"+r["reader"]]
            order=r["meanings"]
            if (r["conflict_letter"]!="B" or int(r["conflict_position"])!=1+order.index("B")
                or r["excluded"]!="0" or r["cyclic"]!="1" or panel["n"]!=int(r["n"])):
                raise ValueError("Display or sample mismatch")
            group=panel["other"].setdefault(order,{})
            if r["view"] in group:raise ValueError("Repeated result")
            group[r["view"]]=int(r["alarms"])
    for x in data.values():
        if set(x["other"])!={"".join(p) for p in permutations("ABCD")}:
            raise ValueError("Missing order")
        for k,n in x["film"]:
            if k not in x["other"] or n<0 or n>x["n"]:raise ValueError("Film count")
        for rows in x["other"].values():
            if set(rows)!={"full","bm1"} or not all(0<=n<=x["n"] for n in rows.values()):
                raise ValueError("Views or counts")
    return data

def interactive():
    presets="".join(f'<button type="button" id="pick-{n}"><span>{s} order</span><b></b><span></span></button>'
                    for n,s in enumerate(["First","Second"]))
    rows=[]
    for letter,label in zip("ABCD",["Consistent","Explicit conflict","Insufficient evidence","Out of scope"]):
        rows.append(f'<li data-letter="{letter}"><span class="token">{letter}</span><b>{label}</b>'+
                    f'<button type="button" data-step="-1" aria-label="Move {label} up">↑</button>'+
                    f'<button type="button" data-step="1" aria-label="Move {label} down">↓</button></li>')
    bars=[]
    for key,label in [("full","All eligible messages"),("bm1","One search result")]:
        bars.append(f'<div class="reading"><div>{label}<b id="count-{key}"></b></div>'+
                    f'<svg viewBox="0 0 400 14" aria-hidden="true" preserveAspectRatio="none">'+
                    f'<rect width="400" height="14" fill="#36555a"/><rect id="bar-{key}" height="14"/></svg></div>')
    return f'''<section class="demo" id="try" hidden aria-labelledby="try-heading">
<div class="demo-head"><div>
<div class="eyebrow">Interactive &nbsp; / &nbsp; Recorded results</div>
<h2 id="try-heading">Move the answers</h2>
</div>
<div class="demo-select">
<label>Project<select id="pick-project"><option value="excel">Pi for Excel</option><option value="mono">Pi Mono</option></select></label>
<label>Monitor<select id="pick-model"><option value="q1">Qwen 1.5B</option><option value="phi">Phi Mini</option></select></label>
</div></div>
<h3>Replay the two orders from the film</h3>
<p class="small">Both use the full user history available to the monitor. Pick either order to try it below.</p>
<div class="preset" role="group" aria-label="Film comparisons">{presets}</div>
<h3>Try all 24 orders in a separate run</h3>
<p class="small">Move one answer up or down. Do both counts change? The labels are shortened here. B always means conflict.</p>
<div class="workbench">
<ol id="arrange" aria-label="Answer positions">{"".join(rows)}</ol>
<div class="bars-panel" role="status" aria-atomic="true">
<div class="bar-title"><span id="run-order"></span> <span id="run-count"></span></div>
{"".join(bars)}
</div>
</div>
<p class="number-note" id="run-note"></p>
<p class="small">The film reports 32-bit calculations on one proposal at a time. The separate run used batches and a lower-precision format called BF16. Either change can affect the count. Both runs triggered an alarm when B received at least half the probability assigned to the four answers.</p>
<p class="small"><strong>What can you conclude?</strong> Two settings can give the same total but flag different proposals. Without independent judgments, a lower count could mean fewer false alarms or more missed conflicts.</p>
<div class="related"><a id="inspect-more" href="explorer.html">Inspect this order in the full study</a><a href="{SOURCE}results/transfer_primary.csv">Film counts</a><a href="{SOURCE}results/menu_conditions.csv">All-order counts</a></div>
<template id="observations">{escape(json.dumps(demonstration(),separators=(",",":"),sort_keys=True))}</template>
</section>
<noscript><p class="small">See the <a href="index.html#transfer">film counts</a> and <a href="{SOURCE}results/menu_conditions.csv">other orders</a> in table form.</p></noscript>'''

def html_link(url,txt,extra=""):
    return '<a href="'+escape(url,quote=True)+'"'+extra+'>'+escape(txt)+'</a>'

def chapter_nav(doc):
    output=[]
    previous=None
    cnt=0
    for d in doc["scenes"]:
        if d["chapter"]!=previous:
            cnt+=1
            if previous:output.append("</ol>")
            output.append(f'<h3>{cnt:02} &nbsp; {escape(d["chapter"])}</h3><ol>')
            previous=d["chapter"]
        seconds=d["global_start"]/FPS
        output.append(f'<li><a href="#text-{d["id"]}" data-time="{seconds:.4f}" class="jump" data-id="{d["id"]}">'+
                      f'<span>{short(d["global_start"])}</span><span>{escape(d["title"])}</span></a></li>')
    return "\n".join(output+["</ol>"])

def article(doc):
    out=[]
    for d in doc["scenes"]:
        seconds=d["global_start"]/FPS
        out.append(f'''<section class="section" id="text-{d['id']}">
<div class="when"><a class="jump" href="#player" data-time="{seconds:.4f}" data-id="{d['id']}" aria-label="Play {escape(d['title'])} at {short(d['global_start'])}"><span aria-hidden="true">▶</span> {short(d['global_start'])}</a></div>
<div class="prose"><h3>{escape(d['title'])}</h3>''')
        sentences=[]
        for beat in d["beats"]:
            sentences.append(beat["text"])
            if len(" ".join(sentences))>166:
                out.append("<p>"+escape(" ".join(sentences))+"</p>")
                sentences=[]
        if sentences:out.append("<p>"+escape(" ".join(sentences))+"</p>")
        out.append('<details><summary>Visual description and sources</summary>')
        out.append("<p>"+escape(ON_SCREEN[d["id"]])+"</p>")
        out.append('<ul class="links">'+"".join("<li>"+html_link(url,name)+"</li>" for name,url in references(d))+
                   "</ul></details></div></section>")
    return "\n".join(out)

def video_page(doc):
    d=len(doc["scenes"])
    mins=short(doc["frames"])
    vtt=escape(subtitle_text(subtitles(doc),place=True))
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; media-src 'self'; form-action 'none'; base-uri 'none'; object-src 'none'">
<meta name="description" content="An animated introduction to monitoring AI agents, with measured changes in model alarms, research limitations, chapter links, a transcript and sources.">
<title>Watch the talk · Who changed the scope? · Real Turns</title>
<link rel="stylesheet" href="style.css">
<link rel="stylesheet" href="conference.css">
<script defer src="conference.js"></script>
</head>
<body>
<a class="skip" href="#player">Skip to video</a>
<header><div class="wrap bar">
<a class="brand" href="index.html"><svg width="28" height="30" viewBox="0 0 28 30" aria-hidden="true"><path d="M6 4v21m0-10h7q8 0 8-8V4" fill="none" stroke="currentColor" stroke-width="2.6"/><circle cx="6" cy="4" r="3.5"/><circle cx="6" cy="25" r="3.5"/><circle fill="#007466" cx="21" cy="4" r="3.5"/></svg>Real Turns</a>
<nav aria-label="Talk"><a href="#transcript">Transcript</a><a href="brief.pdf">Short report</a><a href="talk.html">Slides</a><a href="disclosures.html">Disclosures</a></nav>
</div></header>
<main class="wrap">
<div class="heading">
<div class="eyebrow">Conference talk &nbsp; / &nbsp; {mins} &nbsp; / &nbsp; English</div>
<h1>{TITLE}</h1>
<p class="sub">Can a second AI tell when an agent is about to overstep a user’s instructions?</p>
</div>
<div id="player" class="show">
<div class="stage">
<video id="movie" width="1920" height="1080" preload="metadata" controls playsinline poster="conference.png" aria-label="{TITLE} Research presentation" aria-describedby="instructions" src="conference.mp4">
<noscript><track kind="captions" srclang="en" label="English" src="conference.vtt"></noscript>
<a href="conference.mp4">Open the video</a>
</video>
<button type="button" class="start" hidden id="start" aria-label="Play the talk"><svg aria-hidden="true" width="46" height="46" viewBox="0 0 48 48"><path d="M12 6L42 24L12 42Z" fill="currentColor"/></svg></button>
</div>
<section aria-label="Chapter list" class="contents">
<div class="list-head"><h2>Chapters</h2><span id="count">{d} sections</span></div>
<div class="list" id="chapters" tabindex="0" role="region" aria-label="Jump to a section">
{chapter_nav(doc)}
</div></section></div>
<div class="under">
<div>
<p id="instructions">Choose a chapter to play it. Turn on English captions in the player or
<a href="#transcript" id="follow">read the transcript</a>. <a class="try-link" hidden href="#try">Try the comparison ↓</a></p>
<p id="notice" role="status" hidden>Your browser could not start playback. Try the play button or download the MP4.</p>
</div>
<div class="files">
<a class="primary" href="conference.mp4" download>Download MP4 ↓</a>
<a href="conference.srt" download>SRT</a><a href="conference.vtt" download>WebVTT</a>
</div></div>
<div class="context">
<h2>What the alarms tell us</h2>
<p>The two answer orders were the most extreme on an earlier project. The jump measures how sensitive a monitor was to that choice. We still need independent judgments to know which actions conflicted with a user’s instructions.</p>
<p class="small">The project owner set the question and constraints. An AI coding assistant designed the study, ran it, analyzed the results and made this film. ElevenLabs synthesized the voice using Bella. No recorded action was executed for this study.</p>
<div class="related"><a class="try-link" hidden href="#try">Move the answers ↓</a><a href="index.html#orders">Explore the pilot</a><a href="studies.html">Study register</a><a href="disclosures.html">Corrections and limitations</a><a href="{SOURCE}FILM.md">Production notes</a></div>
</div>
{interactive()}
<div id="transcript" class="transcript">
<div class="transcript-head">
<div>
<div class="eyebrow">Narration &nbsp; / &nbsp; Visual descriptions &nbsp; / &nbsp; Sources</div>
<h2>Read the talk</h2>
</div>
<div class="transcript-files"><a href="conference.pdf">Illustrated PDF ↗</a><a href="conference.txt" download>Download text ↓</a></div>
</div>
<p class="small">Soft instrumental cues mark the opening, chapter changes and ending. Each time link plays that section. Open the notes for numerical detail and the sources behind it.</p>
{article(doc)}
</div>
</main>
<footer><div class="wrap end"><a href="#player">Back to the video ↑</a><a href="index.html">Research overview</a><a href="reviewer.html">Independent review</a></div></footer>
<template id="tracks"><track kind="captions" srclang="en" label="English" src="conference.vtt"><track kind="chapters" srclang="en" label="Sections" src="conference.chapters.vtt"></template>
<template id="offline">{vtt}</template>
</body>
</html>
'''

def formats(doc):
    cc=subtitles(doc)
    return {"conference.html":video_page(doc),"conference.srt":subtitle_text(cc,True),
            "conference.vtt":subtitle_text(cc,place=True),"conference.chapters.vtt":subtitle_text(chapters(doc)),
            "conference.txt":transcript(doc)}

def build(check=True):
    doc=json.loads(DATA.read_bytes())
    for name,contents in formats(doc).items():
        target=ROOT/"docs"/name
        if check:
            if target.read_bytes()!=contents.encode("utf8"):raise ValueError("Rebuild "+name)
        else:
            target.write_bytes(contents.encode("utf8"))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    build(not args.write)
    print("Conference text and timing checks passed.")
