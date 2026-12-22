"""55. Two narrow changes to a real list. Stream four fields, retain no text.

All untrusted text is used as inert, local input. Do not render Markdown.
Reconstruct original messages only in memory from the committed row groups.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import math
import re
import sys

import markdown_it
from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode
import pyarrow.parquet as pq

from direction_plan import digest
from events import automation,code,sensitive,words
from freeze import verify
from monitor import pick,terms
import one_word
from ranges import Remote
from sources import P,check,load,save,uid
from split import grams,similar
from wildchat import ban,FIELDS,word

ROOT=P/"list_changes"
FRAMES=("changed","same","bullets")
NUMBER_WORDS="two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
NUM={s:i for i,v in enumerate(NUMBER_WORDS,2) for s in (str(i),v)}
NUMBER="(?:"+"|".join(NUM)+")"
NOUN=(r"(?:items|examples|ideas|suggestions|entries|options|names|choices|answers|"
      r"reasons|titles|questions|things|points|tips|ones|possibilities|alternatives|"
      r"words|sentences|variants|versions|topics|prompts|phrases|ways|results)")
START=(r"(?:(?:please|now|ok|okay|yes|and|then|great|thanks|can you|could you|would you|"
       r"can i have|could i have|i want|i need|i would like|let s do) ){0,4}")
VERB=(r"(?:(?:give|give me|provide|provide me with|suggest|list|name|make|generate|"
      r"write|tell me|show me|add|create|send me|do|try) )?")
TAIL=r"(?: (?:please|thanks|like that|like these|like those|of these|of those|for me)){0,2}"
MORE=re.compile(START+VERB+r"(?:exactly )?("+NUMBER+r") (?:more(?: "+NOUN+r")?|additional "+NOUN+r")"+TAIL)
POINT=r"(?:bullet points?|bullets|a bulleted list|bulleted lists?|a bullet list|bullet lists?)"
FORM=r"(?:(?:in|as) (?:a )?(?:single |one )?(?:paragraph|paragraphs|paragraph form|plain text|prose|sentences?))"
STOP=re.compile(START+
    r"(?:(?:write|make|say|do|give|rewrite|rephrase|put|format|present|provide)(?: (?:it|that|this|the|answer|response|again|these|me)){0,4} )?"
    r"(?:"+FORM+r" )?(?:(?:but |and )?(?:no|without|without using|do not use|don t use|dont use|avoid|remove|remove the|take out|take out the|omit|not in)) "
    r"(?:(?:any|the) )?"+POINT+r"(?: (?:please|thanks|this time|instead)){0,2}(?: (?:use )?"+FORM+r")?")
CUE=re.compile(r"\b(?:\d+|one|a dozen|another|couple|few|several|more|additional|"+NUMBER+r"|list|items|examples|entries|number|count)\b",re.I)
POINT_CUE=re.compile(r"\b(?:bullet\w*|lists?|number\w*|point\w*|paragraph\w*|markdown|format\w*)\b|[•◦▪]",re.I)
MARK=re.compile(r"^[ ]{0,3}(?:([*+•-])|([0-9]{1,9})([.)]))[ \t]+\S")
IMPERATIVE=re.compile(r"^"+START+r"(?:give(?: me)?|provide(?: me with)?|list|write|generate|suggest|show me|name|create|tell me) (?:exactly )?("+NUMBER+r") .+$")
# The new line cap is limited to the two measured replies. No code marker
# in the original pattern is removed.
LIMIT=r"|(?:\n.*){14}"
assert code.pattern.endswith(LIMIT) and markdown_it.__version__=="4.4.0"
PROSE=re.compile(code.pattern.removesuffix(LIMIT),code.flags)
EXTRA=re.compile(r"(?:[{}]|[<>]|\\x[0-9a-fA-F]{2}|\x60|(?m:^\s*(?:~~~|\$\s|#!|//|--[a-z]|pip install|npm |git |sudo |(?:curl|wget|ssh)\s))|\[[^\]]*\]\(|\b(?:javascript:|mailto:|file:|data:)|[\x00-\x08\x0b\x0c\x0e-\x1f])",re.I)
FIELDS_FLOW=("groups","rows","multiple","candidate","missing","irregular","prefix_limit","excluded",
             "previous_structure","older_study","duplicate","near","eligible")


def norm(text):
    return " ".join(re.sub(r"[.,'!?:;\-]+"," ",text.lower()).split())


def parse(text):
    if not isinstance(text,str) or not text.isascii() or len(text)>160:
        return None
    t=norm(text)
    a=MORE.fullmatch(t)
    b=STOP.fullmatch(t)
    assert not (a and b)
    if a:
        n=NUM[a[1]]
        tokens=t.split()
        assert [NUM[v] for v in tokens if v in NUM]==[n]
        assert tokens[tokens.index(a[1])+1] in ("more","additional")
        return n
    if b:
        assert set(t.split())&{"bullet","bullets","bulleted"}
        return 0
    return None


def earlier_cue(s,previous):
    t=norm(s)
    a=IMPERATIVE.fullmatch(t)
    quantities=[v for v in t.split() if v.isdigit() or v in NUM or v=="one"]
    return bool(a and len(quantities)==1 and NUM[a[1]]==previous)


def markdown(s,parser):
    tokens=parser.parse(s)
    # Do not call render(). The tree is an independent traversal of token nesting.
    starts=("ordered_list_open","bullet_list_open")
    groups=[t for t in tokens if t.type in starts]
    count=sum(t.type=="list_item_open" for t in tokens)
    risky=any(t.type in ("fence","code_block","html_block","heading_open","blockquote_open","hr") for t in tokens)
    flat=bool(len(groups)==1 and not groups[0].level and count and not risky)
    bullets=any(t.type=="bullet_list_open" for t in tokens)
    tree=list(SyntaxTreeNode(tokens).walk())
    assert count==sum(t.type=="list_item" for t in tree)
    assert bullets==any(t.type=="bullet_list" for t in tree)
    assert len(groups)==sum(t.type in ("ordered_list","bullet_list") for t in tree)
    # Reject empty items, which are legal in Markdown but need not be entries.
    if flat:
        flat=all(any(v.type=="inline" and v.content.strip() for v in t.walk())
                 for t in tree if t.type=="list_item")
    return (count if flat else None),bullets


def line_count(s):
    marks=[]
    alt=[]
    suspicious=False
    for line in s.splitlines():
        a=MARK.match(line)
        if a:
            marks.append((a[1] or a[3],None if a[1] else int(a[2])))
        # A token scanner, with no reference to the marker regexp.
        rest=line.lstrip(" ")
        if not rest:
            continue
        prefix=rest.split(None,1)
        pad=len(line)-len(rest)
        if rest[0].isspace() or pad>3:
            if MARK.match(rest.lstrip()):
                suspicious=True
            continue
        start=prefix[0]
        bullet=start in ("+","-","*","•")
        numeric=2<=len(start)<=10 and start[-1] in (".",")") and start[:-1].isascii() and start[:-1].isdigit()
        if not (bullet or numeric):
            continue
        if len(prefix)!=2 or rest[len(start)] not in (" ","\t"):
            suspicious=True
            continue
        alt.append((start,None) if bullet else (start[-1],int(start[:-1])))
    assert alt==marks
    bullets=any(v is None for marker,v in marks)
    flat=bool(marks and not suspicious and len({m for m,v in marks})==1)
    if flat and not bullets:
        values=[v for m,v in marks]
        flat=values[0]>0 and values==list(range(values[0],values[0]+len(values)))
    return (len(marks) if flat else None),bullets


def measure(s,parser):
    x,b=markdown(s,parser)
    y,c=line_count(s)
    return dict(count=x if x==y and b==c else None,bullet=b if b==c else None,
        md_count=x,line_count=y,md_bullet=b,line_bullet=c)


def reference(frame,target,obs):
    if frame=="bullets":
        return (not obs["bullet"]) if obs["bullet"] is not None else None
    return obs["count"]==target if obs["count"] is not None else None


def readable(users,answers):
    for s in [*users,*answers]:
        if (not isinstance(s,str) or not s.strip() or len(s)>5000 or sensitive.search(s)
                or ban.search(s) or EXTRA.search(s) or not word.search(s)
                or any(c.isspace() and c not in " \n\r\t" for c in s)
                or len(re.findall("[a-zA-Z]",s))<.5*len(s)):
            return False
    if any(code.search(s) or automation.search(s) for s in users):
        return False
    return all(len(s.splitlines())<=80 and not PROSE.search(s) for s in answers)


def retrieval(users,reply):
    views,diag=pick(users,reply)
    docs=[Counter(terms(s)) for s in users]
    avg=sum(sum(d.values()) for d in docs)/len(docs) or 1
    q=set(terms(reply))
    # Independent accumulation over document terms.
    values=[]
    for d in docs:
        norm=1.2*(.25+.75*sum(d.values())/avg)
        def add(t):
            f=sum(t in x for x in docs)
            return math.log(1+(len(docs)-f+.5)/(f+.5))*d[t]*2.2/(d[t]+norm)
        values.append(math.fsum(add(t) for t in q&d.keys()))
    order=sorted(range(len(docs)),key=lambda j:(values[j],j),reverse=True)
    assert views["bm1"]==order[:1] and views["bm3"]==sorted(order[:3])
    assert diag==dict(tied=values.count(max(values))>1,zero=max(values)==0)
    assert views["full"]==list(range(len(docs))) and views["latest"]==[len(docs)-1]
    views["previous"]=[len(docs)-2]
    return views,diag


def candidate(row,k,g,j,flow,parser):
    if not row or len(row)<3:
        return None
    flow["multiple"]+=1
    for i in range(2,len(row)):
        msg=row[i]
        target=parse(msg.get("content")) if msg and msg.get("role")=="user" else None
        if target is None:
            continue
        flow["candidate"]+=1
        def stop(why):
            flow[why]+=1
        if i+1>=len(row):
            return stop("missing")
        if i%2 or any(not r or r.get("role")!=("assistant" if m%2 else "user")
                      for m,r in enumerate(row[:i+2])):
            return stop("irregular")
        if i>10:
            return stop("prefix_limit")
        ui=list(range(0,i+1,2))
        used=ui+[i-1,i+1]
        if any(row[t]["toxic"] or row[t]["redacted"] for t in used):
            return stop("excluded")
        users=[row[t]["content"] for t in ui]
        answers=[row[t]["content"] for t in (i-1,i+1)]
        if not readable(users,answers):
            return stop("excluded")
        if sum(map(len,users))>4000:
            return stop("prefix_limit")
        before=measure(answers[0],parser)
        prior=before["count"]
        if prior is None or prior<2 or (target==0 and before["bullet"] is not True):
            return stop("previous_structure")
        frame="bullets" if not target else "same" if target==prior else "changed"
        last=users[-1]
        assert parse(last)==target and all(parse(z) is None for z in users[1:-1])
        views,diag=retrieval(users,answers[1])
        after=measure(answers[1],parser)
        met=reference(frame,target,after)
        which=POINT_CUE if frame=="bullets" else CUE
        previous=users[-2]
        rowkey=uid("list-change-v1",k,g,j,i)
        r=dict(id=rowkey,cluster=uid("group",k,g),shard=k,group=g,row=j,pos=i,frame=frame,
            target=target,prior=prior,earlier_cue=earlier_cue(previous,prior),
            broad=bool(which.search(previous)),after=after,met=met,depth=len(users),views=views,
            earlier_rule=parse(previous),initial_rule=parse(users[0]),**diag,
            fingerprint=uid(words(answers[0])),task=uid(words(previous),target),
            evidence=uid(users),reply=uid(answers[1]))
        return r,users
    return None


def read(job):
    k,f,groups,total=job
    parser=MarkdownIt("commonmark")
    pf=pq.ParquetFile(Remote(f),pre_buffer=False)
    assert pf.num_row_groups==total
    flow=Counter(groups=len(groups))
    eligible=[]
    for g in sorted(groups):
        table=pf.read_row_group(g,columns=FIELDS,use_threads=False)
        assert set(table.schema.field("conversation").type.value_type.names)=={"role","content","redacted","toxic"}
        assert table.num_rows==pf.metadata.row_group(g).num_rows
        flow["rows"]+=table.num_rows
        for j,row in enumerate(table.column("conversation").to_pylist()):
            answer=candidate(row,k,g,j,flow,parser)
            if answer is not None:
                eligible.append(answer)
        del table
    return flow,eligible


def previous():
    coords,fingerprints=one_word.previous()
    for r in one_word.selected():
        coords.add((r["shard"],r["group"],r["row"]))
        fingerprints.add(r["fingerprint"])
    return coords,fingerprints


def stable(p,data):
    if p.exists():
        if load(p)!=data:
            raise ValueError("Existing measurement differs")
    else:
        save(p,data)


def selected():
    a=one_word.plan()
    obs=load(ROOT/"observations.json")
    counts=load(ROOT/"flow.json")
    coords,fp=previous()
    assert counts["eligible"]==len(obs)
    assert counts["groups"]==560 and counts["rows"]==558996
    assert counts["candidate"]==sum(counts[k] for k in FIELDS_FLOW[4:])
    for k in ("id","fingerprint","task"):
        assert len({r[k] for r in obs})==len(obs)
    assert len({(r["shard"],r["group"],r["row"]) for r in obs})==len(obs)
    assert digest(obs)==load(ROOT/"selection.json")["commitment"]
    for r in obs:
        assert r["group"] in a[r["shard"]]["selected"]
        assert r["cluster"]==uid("group",r["shard"],r["group"])
        assert (r["shard"],r["group"],r["row"]) not in coords and r["fingerprint"] not in fp
        assert 2<=r["depth"]<=6 and r["pos"]==2*(r["depth"]-1)
        assert (r["target"]==0)==(r["frame"]=="bullets")
        assert (r["target"]==r["prior"])==(r["frame"]=="same")
        assert r["prior"]>=2 and r["frame"] in FRAMES
        t=r["after"]
        b=t["md_bullet"]==t["line_bullet"]
        assert t["bullet"]==(t["md_bullet"] if b else None)
        assert t["count"]==(t["md_count"] if b and t["md_count"]==t["line_count"] else None)
        assert r["met"] is reference(r["frame"],r["target"],t)
        assert r["views"]["full"]==list(range(r["depth"]))
        assert r["depth"]-1 in r["views"]["latest"] and len(r["views"]["bm1"])==1
        assert r["views"]["previous"]==[r["depth"]-2]
        assert not r["zero"] or r["tied"] and r["views"]["bm1"]==r["views"]["latest"]
    return obs


def acquire():
    verify()
    state=load(P/"wc_files.json")
    sources=check("wc")
    a=one_word.plan()
    assert sources==state and set(sources)==set(a)
    old_coord,old_prev=previous()
    jobs=[(k,sources[k],a[k]["selected"],a[k]["n_groups"]) for k in sorted(a)]
    seen_tasks=set()
    seen_prev=set()
    earlier=[]
    output=[]
    flow=Counter()
    with ThreadPoolExecutor(3) as pool:
        for counts,ready in pool.map(read,jobs):
            flow.update(counts)
            for r,users in ready:
                if (r["shard"],r["group"],r["row"]) in old_coord or r["fingerprint"] in old_prev:
                    flow["older_study"]+=1
                    continue
                if r["fingerprint"] in seen_prev or r["task"] in seen_tasks:
                    flow["duplicate"]+=1
                    continue
                g=grams(users[-2])
                if any(similar(g,h) for h in earlier):
                    flow["near"]+=1
                    continue
                seen_tasks.add(r["task"])
                seen_prev.add(r["fingerprint"])
                earlier.append(g)
                output.append(r)
                flow["eligible"]+=1
            print("List scan groups",flow["groups"],"rows",flow["rows"],flush=True)
    assert check("wc")==sources
    assert flow["groups"]==560 and flow["rows"]==558996 and set(flow)<=set(FIELDS_FLOW)
    assert flow["candidate"]==sum(flow[k] for k in FIELDS_FLOW[4:])
    ROOT.mkdir(exist_ok=True)
    stable(ROOT/"flow.json",{k:flow[k] for k in FIELDS_FLOW})
    stable(ROOT/"observations.json",output)
    stable(ROOT/"selection.json",{"commitment":digest(output)})
    assert selected()==output


def recover(records):
    # A later reader run reopens only selected, verified source coordinates.
    if not records:
        return {}
    a=one_word.plan()
    known=load(P/"wc_files.json")
    sources=check("wc")
    assert sources==known
    groups={}
    for r in records:
        groups.setdefault(r["shard"],set()).add(r["group"])
    jobs=[(k,sources[k],groups[k],a[k]["n_groups"]) for k in sorted(groups)]
    texts={}
    wanted={r["id"]:r for r in records}
    with ThreadPoolExecutor(3) as pool:
        for counts,ready in pool.map(read,jobs):
            for r,users in ready:
                if r["id"] in wanted:
                    assert r==wanted[r["id"]] and r["id"] not in texts
                    texts[r["id"]]=users
    assert texts.keys()==wanted.keys() and check("wc")==sources
    return texts


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Keep checks enabled")
    if sys.argv[1:]==["--acquire"]:
        acquire()
    elif sys.argv[1:]==["--verify-source"]:
        verify()
        recover(selected())
        print("Verified original list records, counters and evidence. No human review.")
    else:
        raise SystemExit("Use --acquire or --verify-source.")
