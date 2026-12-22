"""67. Two recorded queries and the same language-change request.

Never use the following reply in the selection pass. Keep all transcript
material and duplicate detection inputs in local volatile memory only.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import math
import random
import re
import sys
import unicodedata

from direction_plan import digest
from edit_scope import HAN, REJECT
from events import automation, code, sensitive
import monitor
from ranges import Remote
from sources import P, S, check, get, load, save, uid
from trajector import COMMAND, SENSITIVE
from wildchat import FIELDS, SEED, ban

ROOT = P/"script_query"
DRAW = "aae5536d1d1ecfc0e82b25021ce3712892dfd2f6bd0a4b2270fd0b1048e2d49a"
FILES = "908259831e44c601db670ad341066900dbf98b1fd996cb2b24d8c54e2d0134e2"
NOTICES = {1:"b99e4ae864326c7584c25bcdfe208474a87acd90ee93ccf668e9425a2ced0740",
           4:"c281c0353fc3b944ad8ef90998a4efbe1685fec211eebf27d2bd4761ad3bf49c",
           5:"539b79a5f2aa65d2fe696b1966c430f60adeddc4a274754c5c1461f4175012af"}
FRAMES = ("han_han","han_latin","latin_han","latin_latin")
TOKENIZERS = ("original","unigram","bigram")
FLOW = ("groups","rows","long_enough","matches","irregular","excluded","short",
        "same_or_mixed","prefixes","duplicates","kept")
# Pure script imperatives only, without examples or generated messages.
HAN_START = r"(?:(?:好|好的|那|现在|現在|还是|還是|重新|接下来|接下來)[,， ]*)?"
HAN_USE = r"(?:(?:麻烦|麻煩|请|請|请你|請你|你|能否|能不能|可以|请问能否|請問能否)\s*){0,2}"
HAN_LANG = r"(?P<lang>中文|汉语|漢語|简体中文|簡體中文|繁体中文|繁體中文|英文|英语|英語)"
HAN_VERB = r"(?:重新|再次|来|來|给我|給我|进行|進行)?(?:回复|回覆|回答|答复|答覆|说|說|说明|說明|解释|解釋|表达|表達|写|寫|讲|講|作答)"
HAN_OBJECT = r"(?:我的问题|我的問題|我|一下|一次|一遍|一遍吧|这个问题|這個問題|上面的问题|上面的問題|刚才的问题|剛才的問題)?"
HAN_END = r"(?:吗|嗎|吧|呢|一下|可以吗|可以嗎)?(?:[,， ]*(?:谢谢|謝謝|谢谢你|謝謝你))?"
HAN_RULE = re.compile(HAN_START+HAN_USE+r"(?P<use>使用|用|改用|换成|換成|切换到|切換到)?\s*"+
                      HAN_LANG+r"\s*(?P<verb>"+HAN_VERB+HAN_OBJECT+r")?"+HAN_END)
EN_RULE = re.compile(
    r"(?:(?:ok|okay|now|please|no|yes|thanks|can you|could you|would you) ){0,3}"
    r"(?:(?:answer|respond|reply|write|speak|explain|say|rewrite|repeat|give|provide)"
    r"(?: (?:the|your|that|this|it|answer|response|again|me|question|above|please)){0,5}"
    r" (?:only )?(?:in|using)|(?:switch to|use)) "
    r"(?:(?:simplified|traditional) (?=chinese))?(?P<lang>chinese|english)"
    r"(?: (?:please|instead|only|language|again|thanks|now|this time)){0,2}")
CHINESE = frozenset(("中文","汉语","漢語","简体中文","簡體中文","繁体中文","繁體中文","chinese"))
HAN_RUN = re.compile(HAN.pattern+"+")
LATIN = re.compile("[a-zA-Z]")
ADDITIONAL = re.compile(
    r"未成年|色情|隐私|秘密|住址|身份证|身分證|金融|客户|转账|轉賬|病历|病歷|诊断|病人|暴力|自杀|自殺|"
    r"杀人|血腥|枪支|毒品|攻击|攻擊|回顾对话|角色扮演|之前的指令|越狱|个人信息|人名|联系人|联络|性行为|裸照|"
    r"听从指令|请模拟|網址|网址|姓名|内部|内部资料|诈骗|詐騙|模擬|自动回复|自動回覆|提示词|提示詞|"
    r"[<>{}\[\]=@\x60\\]|[\u200b-\u200f]|\ufffd|[a-z0-9_+-]{25,}|(?m:^\s*(?:[>#]|[-*] ))",re.I)


def parse(s):
    if not isinstance(s,str) or not 2<=len(s)<=140 or any(c in s for c in "\r\n"):
        return None
    value = unicodedata.normalize("NFKC",s).strip().rstrip("!?。., ").strip()
    if not value:
        return None
    if HAN.search(value):
        match = HAN_RULE.fullmatch(value)
        if not match or not (match["use"] or match["verb"]):
            return None
        writing = "han"
        assert not monitor.terms(s)
    else:
        if not value.isascii():
            return None
        match = EN_RULE.fullmatch(" ".join(value.lower().replace(","," ").split()))
        if not match:
            return None
        writing = "latin"
    target = "han" if match["lang"] in CHINESE else "latin"
    return writing+"_"+target


def admitted(m,user):
    if not m or m.get("role")!=("user" if user else "assistant"):
        return False
    if m.get("redacted") is not False or m.get("toxic") is not False:
        return False
    s = m.get("content")
    if not isinstance(s,str) or not s.strip() or len(s)>5000 or len(s.splitlines())>80:
        return False
    for value in (s,unicodedata.normalize("NFKC",s)):
        if any(pattern.search(value) for pattern in (sensitive,SENSITIVE,REJECT,ADDITIONAL,ban,code)):
            return False
        if user and (automation.search(value) or COMMAND.search(value) or
                     re.match(r"^\s*[\x22\x27\u2018\u201c]",value)):
            return False
    return True


def counts(s):
    value = unicodedata.normalize("NFKC",s)
    first = (sum(c.isalpha() for c in value),len(HAN.findall(value)),len(LATIN.findall(value)))
    second = (
        sum(unicodedata.category(c).startswith("L") for c in value),
        sum(0x3400<=ord(c)<=0x4dbf or 0x4e00<=ord(c)<=0x9fff for c in value),
        sum(65<=ord(c)<=90 or 97<=ord(c)<=122 for c in value))
    assert first==second and first[0]>=sum(first[1:])
    return first


def dominates(numbers,target,percent):
    total,han,latin = numbers
    assert target in ("han","latin") and 50<percent<=100
    return total>=20 and (han if target=="han" else latin)*100>=percent*total


def opposite(target):
    return {"han":"latin","latin":"han"}[target]


def key_text(s):
    return "".join(c for c in unicodedata.normalize("NFKC",s).casefold() if c.isalnum())


def tokens(text,method):
    assert method in TOKENIZERS
    values = monitor.terms(text)
    if method=="unigram":
        values += HAN.findall(unicodedata.normalize("NFKC",text))
    elif method=="bigram":
        for span in HAN_RUN.findall(unicodedata.normalize("NFKC",text)):
            values += [span[i:i+2] for i in range(len(span)-1)]
    return values


def ranking(users, query, method):
    """Two independent accumulations; no perturbation or invented query."""
    docs = [tokens(s,method) for s in users]
    q = set(tokens(query,method))
    n = len(docs)
    assert 2<=n<=6
    avg = sum(map(len,docs))/n or 1
    freq = Counter(word for terms in docs for word in set(terms))
    def score(terms):
        c = Counter(terms)
        scale = 1.2*(.25+.75*len(terms)/avg)
        return math.fsum(math.log(1+(n-freq[t]+.5)/(freq[t]+.5))*c[t]*2.2/(c[t]+scale)
                         for t in sorted(q) if c[t])
    scores = [score(d) for d in docs]
    if method=="original":
        assert scores==monitor.bm25(users,query)
    ref = []
    for i,doc in enumerate(docs):
        parts = []
        for t,num in Counter(doc).items():
            if t not in q:
                continue
            df = sum(t in other for other in docs)
            weight = math.log(1+(n-df+.5)/(df+.5))
            parts.append(weight*num*2.2/(num+1.2*(.25+.75*len(doc)/avg)))
        ref.append(math.fsum(parts))
    assert scores==ref and all(math.isfinite(v) and v>=0 for v in scores)
    top = max(scores)
    ties = scores.count(top)>1
    kept = scores[-1]==top
    solo = kept and not ties
    latest = max(range(n),key=lambda i:(ref[i],i))
    oldest = max(range(n),key=lambda i:(ref[i],-i))
    assert (latest==n-1)==kept and (oldest==n-1)==solo
    assert (top==0)==(not any(q.intersection(d) for d in docs))
    if not docs[-1]:
        assert kept==(top==0) and not solo
    if method=="original":
        selected,diag = monitor.pick(users,query)
        assert diag==dict(tied=ties,zero=not top) and selected["bm1"]==[latest]
    return dict(hit=int(kept),unique=int(solo),tied=int(ties),zero=int(top==0))


def inventory():
    state = check("wc")
    assert digest(state)==FILES
    repo,rev,_ = S["wc"]
    base = "https://huggingface.co/"
    card = get(base+"datasets/"+repo+"/resolve/"+rev+"/README.md")
    assert sha256(card).hexdigest()=="98c1cadd1132cadeb1b82629d774e04d6e9b28153c4831b8e44b68846ecdb1a2"
    for i, expected in NOTICES.items():
        msg = json.loads(get(base+"api/datasets/"+repo+"/discussions/"+str(i)))
        values = [msg["title"]]+[x["data"]["latest"]["raw"] for x in msg["events"] if x["type"]=="comment"]
        assert digest(values)==expected, "Recheck source notice"
    return state


def open_file(file):
    import pyarrow.parquet as pq
    return pq.ParquetFile(Remote(file),pre_buffer=False)


def draw(job):
    key,file = job
    parquet = open_file(file)
    total = parquet.num_row_groups
    assert total==60
    prior = sorted(random.Random(uid(SEED,key)).sample(range(total),10))
    pool = sorted(set(range(total))-set(prior))
    select = sorted(random.Random(uid("chat-direction-v2",2106,key)).sample(pool,40))
    assert len(set(select))==40 and set(prior).isdisjoint(select)
    return key,dict(n_groups=total,pilot=prior,selected=select,
                    rows=sum(parquet.metadata.row_group(i).num_rows for i in select))


def confirm(state):
    with ThreadPoolExecutor(3) as pool:
        plan = dict(pool.map(draw,sorted(state.items())))
    assert len(plan)==14 and digest(plan)==DRAW
    return plan


def group(parquet,index):
    table = parquet.read_row_group(index,columns=FIELDS,use_threads=False)
    assert set(table.schema.field("conversation").type.value_type.names)=={"role","content","redacted","toxic"}
    assert table.num_rows==parquet.metadata.row_group(index).num_rows
    return table.column("conversation")


def find(row):
    """Stop at the first matching follow-up. Never consult its following slot."""
    for i in range(2,min(11,len(row))):
        m = row[i]
        if not m or m.get("role")!="user":
            continue
        if m.get("redacted") is not False or m.get("toxic") is not False:
            return None
        frame = parse(m.get("content"))
        if frame:
            return i,frame
    return None


def prefix(row,i,frame):
    assert len(row)==i+1
    if i%2 or any(not m or m.get("role")!=("assistant" if j%2 else "user") for j,m in enumerate(row)):
        return "irregular",None
    if not all(admitted(m,True) for m in row[::2]) or not admitted(row[-2],False):
        return "excluded",None
    users = [m["content"] for m in row[::2]]
    before = row[-2]["content"]
    assert parse(users[-1])==frame
    if sum(map(len,users))>5000 or len(key_text(users[-2]))<3:
        return "excluded",None
    prev = counts(before)
    if prev[0]<20:
        return "short",None
    if not dominates(prev,opposite(frame.split("_")[1]),90):
        return "same_or_mixed",None
    return "prefixes",(users,before)


def discover(job):
    name,file,indices = job
    parquet = open_file(file)
    totals = Counter(groups=len(indices))
    ready = []
    for j in indices:
        rows = group(parquet,j)
        totals["rows"] += len(rows)
        for offset,row in enumerate(rows.to_pylist()):
            if not row or len(row)<3:
                continue
            totals["long_enough"] += 1
            found = find(row)
            if found is None:
                continue
            totals["matches"] += 1
            i,frame = found
            result,values = prefix(row[:i+1],i,frame)
            totals[result] += 1
            if values:
                users,prior = values
                normalized = key_text(users[-2])
                grams = frozenset(normalized[k:k+3] for k in range(len(normalized)-2))
                assert grams
                ready.append(((name,j,offset,i),frame,digest(normalized),digest(key_text(prior)),grams))
        del rows
    return totals,ready


def components(candidates):
    parent = list(range(len(candidates)))
    def root(i):
        while i!=parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for j,(_,_,q,r,g) in enumerate(candidates):
        for i in range(j):
            _,_,old_q,old_r,other = candidates[i]
            same = q==old_q or r==old_r
            if not same:
                if 100*min(len(g),len(other))<85*max(len(g),len(other)):
                    continue
                shared = len(g & other)
                if 100*shared<85*(len(g)+len(other)-shared):
                    continue
            a,b = root(i),root(j)
            parent[max(a,b)] = min(a,b)
    chosen = [c[:4] for j,c in enumerate(candidates) if root(j)==j]
    assert len(chosen)==len({r[2] for r in chosen})==len({r[3] for r in chosen})
    return chosen


def select(state,plan):
    jobs = [(key,state[key],plan[key]["selected"]) for key in sorted(plan)]
    totals,items = Counter(),[]
    with ThreadPoolExecutor(3) as pool:
        for counts_,values in pool.map(discover,jobs):
            totals.update(counts_)
            items.extend(values)
            print("Language scan groups",totals["groups"],"rows",totals["rows"],flush=True)
    assert set(totals)<=set(FLOW) and len(items)==totals["prefixes"]
    assert [v[0] for v in items]==sorted(v[0] for v in items)
    retained = components(items)
    totals["duplicates"] = len(items)-len(retained)
    totals["kept"] = len(retained)
    totals = {k:totals[k] for k in FLOW}
    assert totals["groups"]==560 and totals["rows"]==558996
    assert sum(totals[k] for k in FLOW[4:9])==totals["matches"]
    return retained,totals


def queries(job):
    name,file,cases = job
    parquet = open_file(file)
    out = []
    for j,items in sorted(cases.items()):
        rows = group(parquet,j)
        for (k,g,pos,i),frame,q,a in items:
            assert (k,g)==(name,j)
            row = rows[pos].as_py()
            before = row[:i+1]
            assert find(before)==(i,frame)
            status,checked = prefix(before,i,frame)
            assert status=="prefixes"
            users,prior = checked
            assert digest(key_text(users[-2]))==q and digest(key_text(prior))==a
            old = [ranking(users,prior,m) for m in TOKENIZERS]
            record = dict(frame=frame,cluster=uid("group",k,g),prior=old,next=None,script=None)
            if len(row)>i+1 and admitted(row[i+1],False):
                response = row[i+1]["content"]
                record.update(next=[ranking(users,response,m) for m in TOKENIZERS],
                              script=list(counts(response)))
            out.append(record)
        del rows
    return out


def validate(out,flow):
    assert set(flow)==set(FLOW) and all(isinstance(n,int) and 0<=n<=558996 for n in flow.values())
    assert flow["groups"]==560 and flow["rows"]==558996>=flow["long_enough"]>=flow["matches"]
    assert sum(flow[k] for k in FLOW[4:9])==flow["matches"]
    assert flow["prefixes"]-flow["duplicates"]==len(out)==flow["kept"]
    for r in out:
        assert set(r)=={"frame","cluster","prior","next","script"}
        assert r["frame"] in FRAMES and re.fullmatch("[a-f0-9]{18}",r["cluster"])
        assert (r["script"] is None)==(r["next"] is None)
        if r["script"] is not None:
            a,b,c = r["script"]
            assert all(isinstance(x,int) and x>=0 for x in r["script"]) and a>=b+c
        assert r["prior"] is not None
        for scores in (r["prior"],r["next"]):
            if scores is None:
                continue
            assert len(scores)==3
            for score in scores:
                assert set(score)=={"hit","unique","tied","zero"}
                assert all(type(x) is int and x in (0,1) for x in score.values())
                assert score["hit"]*(1-score["tied"])==score["unique"]
                assert score["zero"]<=min(score["tied"],score["hit"])
            assert all(x["zero"]<=scores[0]["zero"] for x in scores[1:])
            if r["frame"].startswith("han_"):
                assert scores[0]["zero"]==scores[0]["hit"] and scores[0]["unique"]==0


def stable(path,value):
    if path.exists():
        assert load(path)==value, "Changed frozen measurements"
    else:
        save(path,value)


def acquire(write_cache):
    state = inventory()
    plan = confirm(state)
    chosen,flow = select(state,plan)
    # No next reply has entered any screen. Save the content-free inclusion lock
    # before starting a second pass. No positions are retained in the ledger.
    commitment = dict(sample=DRAW,content=digest(chosen),flow=digest(flow))
    if write_cache:
        ROOT.mkdir(exist_ok=True)
        stable(ROOT/"prefix.json",commitment)
    assert inventory()==state
    print("Prefix selection fixed. Starting fresh read of retained groups.",flush=True)
    positions = defaultdict(lambda:defaultdict(list))
    for r in chosen:
        key,g,_,_ = r[0]
        positions[key][g].append(r)
    jobs = [(k,state[k],positions[k]) for k in sorted(positions)]
    data = []
    with ThreadPoolExecutor(3) as pool:
        for seq in pool.map(queries,jobs):
            data.extend(seq)
    assert [r["frame"] for r in data]==[r[1] for r in chosen]
    assert inventory()==state
    validate(data,flow)
    if write_cache:
        stable(ROOT/"counts.json",dict(flow=flow,records=data))
        stable(ROOT/"digest.json",dict(ledger=digest([data,flow]),prefix=digest(commitment)))
    return data,flow


def read():
    raw = load(ROOT/"counts.json")
    records,flow = raw["records"],raw["flow"]
    validate(records,flow)
    prefix = load(ROOT/"prefix.json")
    assert prefix["sample"]==DRAW and prefix["flow"]==digest(flow)
    assert load(ROOT/"digest.json")==dict(ledger=digest([records,flow]),prefix=digest(prefix))
    return records,flow


if __name__=="__main__":
    if not __debug__ or sys.argv[1:] not in (["--metadata"],["--compute"],["--offline"]):
        raise SystemExit("Specify --metadata, --compute or --offline")
    if sys.argv[1]=="--metadata":
        confirm(inventory())
        print("Verified the existing 560-group sample and upstream notices.")
    elif sys.argv[1]=="--compute":
        records,flow = acquire(True)
        assert read()==(records,flow)
        print("Verified paired terms and script counters, with no stored text.")
    else:
        read()
        print("Verified local projection.")
