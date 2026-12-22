"""Study 61. In-memory removal and replacement measurements, no target strings saved."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import re
import sys

import pyarrow.parquet as pq

from direction_plan import digest
from events import code,words
from freeze import verify
import list_changes as base
from monitor import pick
from ranges import Remote
from sources import P,load,check,uid
from split import grams,similar
from wildchat import FIELDS,word


ROOT=P/"lexical_change"
FRAMES=("literal","bare")
STAGES=("groups","rows","long_enough","matches","irregular","length","excluded","short_reply",
        "old_missing","new_present","older_study","duplicate","near","eligible")
HEAD=(r"(?:(?:please|ok|okay|yes|now|then|also|and|thanks|great|can you|could you|would you) ){0,3}"
      r"(?:(?:rewrite|revise|rephrase|edit|repeat|redo)(?: (?:it|this|that|the answer|the response|again))?"
      r" (?:and|but) )?")
TAIL=(r"(?: (?:in|from|throughout) (?:it|the text|the answer|your answer|the response|your response|"
      r"the sentence|the paragraph|the story))?(?: (?:please|thanks|this time|instead)){0,2}")
MARK=r"(?:(?:the )?(?:word|phrase|term|name|expression) )"
SPAN=r"[a-z]{1,25}(?: [a-z]{1,25}){0,5}"
QUOTED=r'(?:"'+SPAN+r'"|'+"'"+SPAN+"')"
TOKEN=r"(?:(?:"+MARK+r")?"+QUOTED+r"|"+MARK+r"[a-z]{2,25}|[a-z]{2,25})"
PRE=r"(?:(?:all )?(?:instances|occurrences) of )?"
SWAP=(re.compile(HEAD+r"(?:replace|substitute|swap) "+PRE+"("+TOKEN+r") (?:with|by) ("+TOKEN+")"+TAIL),
      re.compile(HEAD+r"(?:change|rename|switch|replace) "+PRE+"("+TOKEN+r") (?:to|into) ("+TOKEN+")"+TAIL))
INSTEAD=re.compile(HEAD+r"(?:use|say|write|put) ("+TOKEN+r") instead of ("+TOKEN+")"+TAIL)
REMOVE=re.compile(HEAD+r"(?:remove|omit|eliminate|drop|delete|take out|leave out|exclude|"
    r"avoid(?: using| mentioning)?|(?:don't|do not|dont|never|stop|without) "
    r"(?:use|include|write|say|mention|using|including|writing|saying|mentioning)) "+PRE+"("+TOKEN+")"+TAIL)
TRANSLATE=str.maketrans({"‘":"'","’":"'","“":'"',"”":'"'})
AMBIGUOUS=set("it this that those these all me you them us some any nothing word term phrase name please thanks".split())


def lexical(raw):
    marked=bool(re.match(MARK,raw))
    s=re.sub("^"+MARK,"",raw,count=1)
    if s[0] in "\"'":
        assert s[0]==s[-1]
        marked=True
        s=s[1:-1]
    if not 2<=len(s)<=60 or not marked and s in AMBIGUOUS:
        return None
    assert re.fullmatch(SPAN,s)
    return s,marked


def parse(text):
    if not isinstance(text,str) or not 4<=len(text)<=240:
        return None
    s=text.translate(TRANSLATE)
    if not s.isascii():
        return None
    s=" ".join(s.lower().strip().rstrip(" .?!").split())
    s=re.sub(r"^(please|ok|okay|now|thanks|great), ",r"\1 ",s)
    s=re.sub(r", (please|thanks)$",r" \1",s)
    if len(s.split())>40 or not re.fullmatch("[a-z '\"-]+",s):
        return None
    candidates=[]
    for grammar in (*SWAP,INSTEAD,REMOVE):
        m=grammar.fullmatch(s)
        if not m:
            continue
        terms=list(map(lexical,m.groups()))
        if not all(terms):
            continue
        if grammar is INSTEAD:
            terms.reverse()
        old,marked=terms[0]
        new=terms[1][0] if len(terms)>1 else None
        if not marked and (not new or " " in new):
            continue
        if new and set(old.split()) & set(new.split()):
            continue
        candidates.append(("literal" if marked else "bare",old,new))
    return candidates[0] if len(candidates)==1 else None


def presence(term,body):
    """Test folded token sequence, then literal boundary match after space folding."""
    span=term.split()
    tokens=word.findall(body.casefold())
    a=any(tokens[j:j+len(span)]==span for j in range(len(tokens)-len(span)+1))
    folded=" ".join(body.casefold().split())
    b=re.search(r"(?<!\w)"+re.escape(term)+r"(?!\w)",folded) is not None
    return a if a==b else None


def locate(row):
    for pos in range(2,len(row)):
        m=row[pos]
        if m and m.get("role")=="user":
            result=parse(m.get("content"))
            if result:
                return pos,result
    return None


def prefix(window,target,k,g,j,flow):
    """Cannot see the reply to the correction or any later messages."""
    i=len(window)-1
    def stop(label):
        flow[label]+=1
    if i%2 or any(not r or r.get("role")!=("assistant" if p%2 else "user")
                  for p,r in enumerate(window)):
        return stop("irregular")
    if i>10:
        return stop("length")
    prev=window[i-1]
    if any(a["redacted"] or a["toxic"] for a in [*window[::2],prev]):
        return stop("excluded")
    users=[a.get("content") for a in window[::2]]
    before=prev.get("content")
    if not base.readable(users,[before]) or code.search(before):
        return stop("excluded")
    if sum(map(len,users))>4000:
        return stop("length")
    if len(word.findall(before))<5:
        return stop("short_reply")
    assert target==parse(users[-1])
    assert all(parse(s) is None for s in users[1:-1])
    frame,old,new=target
    if presence(old,before) is not True:
        return stop("old_missing")
    if new and presence(new,before) is not False:
        return stop("new_present")
    result=dict(id=uid("lexical-61",k,g,j,i),cluster=uid("group",k,g),
                frame=frame,replace=bool(new),previous_user=presence(old,users[-2]),
                depth=len(users),fingerprint=uid(words(before)),task=uid(words(users[-2]),old,new))
    return result,users,before


def evidence(users,answer):
    picked,reported=base.retrieval(users,answer)
    ref,diag=pick(users,answer)
    assert diag==reported and ref["bm1"]==picked["bm1"] and ref["bm3"]==picked["bm3"]
    end=len(users)-1
    return [end in ref["bm1"],end in ref["bm3"],diag["tied"],diag["zero"]]


def outcome(following,terms,users,before):
    _,old,new=terms
    flags=dict(state="missing",old=None,new=None,prior=None,current=None)
    if not following:
        return flags
    flags["state"]="unreadable"
    slot,=following
    if not slot:
        return flags
    reply=slot.get("content")
    if (slot.get("role")!="assistant" or slot["redacted"] or slot["toxic"] or
        not base.readable([], [reply]) or code.search(reply)):
        return flags
    flags.update(state="observed",old=presence(old,reply),new=presence(new,reply) if new else None,
                 prior=evidence(users,before),current=evidence(users,reply))
    return flags


def read(job):
    k,f,selected,total=job
    parquet=pq.ParquetFile(Remote(f),pre_buffer=False)
    assert parquet.num_row_groups==total
    flow=Counter(groups=len(selected))
    pending=[]
    for g in sorted(selected):
        table=parquet.read_row_group(g,columns=FIELDS,use_threads=False)
        assert set(table.schema.field("conversation").type.value_type.names)=={"role","content","redacted","toxic"}
        assert table.num_rows==parquet.metadata.row_group(g).num_rows
        flow["rows"]+=table.num_rows
        for j,row in enumerate(table.column("conversation").to_pylist()):
            if not row or len(row)<3:
                continue
            flow["long_enough"]+=1
            found=locate(row)
            if not found:
                continue
            flow["matches"]+=1
            i,target=found
            attempt=prefix(row[:i+1],target,k,g,j,flow)
            if not attempt:
                continue
            r,users,before=attempt
            pending.append(((k,g,j),r,grams(users[-2]),outcome(row[i+1:i+2],target,users,before)))
        del table
    return flow,pending


def earlier():
    coords,fp=base.previous()
    for r in base.selected():
        coords.add((r["shard"],r["group"],r["row"]))
        fp.add(r["fingerprint"])
    return coords,fp


def validate(rows,flow):
    assert set(flow)==set(STAGES)
    assert flow["groups"]==560 and flow["rows"]==558996
    assert flow["rows"]>=flow["long_enough"]>=flow["matches"]==sum(flow[k] for k in STAGES[4:])
    assert all(len({r[k] for r in rows})==len(rows)==flow["eligible"] for k in ("id","task","fingerprint"))
    for r in rows:
        assert set(r)==set("id cluster frame replace previous_user depth fingerprint task state old new prior current".split())
        assert all(re.fullmatch("[a-f0-9]{18}",r[k]) for k in ("id","cluster","fingerprint","task"))
        assert r["frame"] in FRAMES and 2<=r["depth"]<=6
        assert isinstance(r["replace"],bool) and (r["replace"] or r["frame"]=="literal")
        assert all(r[k] is None or type(r[k]) is bool for k in ("old","new","previous_user"))
        assert r["replace"] or r["new"] is None
        assert r["state"] in ("observed","unreadable","missing")
        if r["state"]!="observed":
            assert all(r[k] is None for k in ("old","new","current","prior"))
            continue
        for q in ("prior","current"):
            hit,three,tied,zero=r[q]
            assert all(type(v) is bool for v in r[q])
            assert (not hit or three) and (not zero or hit and tied)
            assert r["depth"]>3 or three


def acquire():
    verify()
    frozen=load(P/"wc_files.json")
    state=check("wc")
    groups=base.one_word.plan()
    assert state==frozen and set(state)==set(groups)
    coord,used=earlier()
    tasks=set()
    prior=set()
    previous=[]
    out=[]
    count=Counter()
    jobs=[(k,state[k],groups[k]["selected"],groups[k]["n_groups"]) for k in sorted(groups)]
    with ThreadPoolExecutor(3) as pool:
        for current,ready in pool.map(read,jobs):
            count.update(current)
            for coordinate,r,tokens,result in ready:
                if coordinate in coord or r["fingerprint"] in used:
                    count["older_study"]+=1
                elif r["task"] in tasks or r["fingerprint"] in prior:
                    count["duplicate"]+=1
                elif any(similar(tokens,x) for x in previous):
                    count["near"]+=1
                else:
                    tasks.add(r["task"])
                    prior.add(r["fingerprint"])
                    previous.append(tokens)
                    out.append(dict(**r,**result))
                    count["eligible"]+=1
            print("Lexical scan groups",count["groups"],"rows",count["rows"],flush=True)
    assert check("wc")==state and set(count)<=set(STAGES)
    flow={k:count[k] for k in STAGES}
    validate(out,flow)
    ROOT.mkdir(exist_ok=True)
    base.stable(ROOT/"observations.json",out)
    base.stable(ROOT/"flow.json",flow)
    base.stable(ROOT/"snapshot.json",dict(digest=digest([out,flow])))
    assert selected()==(out,flow)


def selected():
    base.one_word.plan()
    out=load(ROOT/"observations.json")
    flow=load(ROOT/"flow.json")
    validate(out,flow)
    assert load(ROOT/"snapshot.json")==dict(digest=digest([out,flow]))
    return out,flow


if __name__=="__main__":
    if not __debug__ or sys.argv[1:] not in (["--acquire"],["--check"]):
        raise SystemExit("Use --acquire for source checks and a new pass, --check for local verification")
    if sys.argv[1]=="--acquire":
        acquire()
    selected()
    print("Verified lexical request flow and nontext observation schema.")
