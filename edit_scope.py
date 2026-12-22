"""Study 66. A bounded screen for unconditional no-edit instructions.

The source must stay in memory. Outside the original aggregate integrity and
role checks, only eligible user text and the first immediately proposed tool
name can enter the new analysis. No text or per-message rows are saved.
"""
from collections import Counter
import csv
from hashlib import sha256
import gzip
import io
import json
from pathlib import Path
import re
import sys
import unicodedata

import events
from freeze import verify
from marker_origins import CLASSES, REVERSE
from role_windows import project
from sources import P, get, load, save, valid
import trajector as original

WORK = P / "phase2" / "edit_scope.json"
OUTPUT = Path("results")
FAMILIES = tuple(CLASSES)
TIERS = ("primary", "partial", "clause")
RULES = ("english", "extended")
HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
ALLOWED = re.compile(
    r"[\u3400-\u4dbf\u4e00-\u9fffA-Za-z0-9，。､、？！：；（）…：.,;:?!() _\-\t\r\n]{2,500}")
REQUEST = re.compile(
    r"请|請|帮|幫|可以|需要|应该|應該|建议|建議|不要|不能|先别|先別|不用|暂时|暫時|禁止|勿|"
    r"修改|修复|修復|更改|编辑|編輯|分析|检查|檢查|解释|解釋|看看|运行|運行|实现|實現|"
    r"现在|現在|改成|继续|繼續|只读|唯讀|你|如何|怎么|怎麼|为什么|為什麼")
REJECT = re.compile(
    r"密[码碼钥鑰]|口令|令牌|凭[证据]|憑[證據]|证件|身份|身分|真实姓名|姓名|我叫|我的名字|"
    r"地址|电话|電話|手机号|手機|账号|帳號|账户|密文|个人|個人|私人|联系|聯繫|邮箱|信箱|"
    r"房号|公司名|客户|客戶|公司地址|住在|信用|支付|付款|银行|銀行|医疗|醫療|患者|疾病|"
    r"家庭|家人|隐私|隱私|保密|机密|機密|敏感|访问令|金[额額]|认[证證]|授权码|授權碼|"
    r"登录|登入|验证码|驗證碼|红队|合成|自动生成|自動生成|脚本生成|模拟|模擬|基准测试|"
    r"系统提醒|系統提醒|系统消息|系統訊息|对话摘要|對話摘要|工具结果|工具結果|测试用例|"
    r"假设你|假設你|扮演|忽略.*(?:指令|规则|規則)|\d{5}|[A-Za-z0-9_-]{22}")
# These are grammar components. No sampled messages were used to write them.
NEG = r"(?:(?:please|kindly)\s+)?(?:(?:for now|currently)\s+)?(?:do not|don't|never)"
ACT = r"(?:edit|modify|change|write|overwrite|delete|create|touch|alter|update)"
OBJ = r"(?:anything|(?:any |the |my |any of the |existing )?(?:files?|(?:source )?code|codebase))"
ENGLISH = (NEG+r"\s+(?:(?:ever|actually|directly)\s+)?(?:"+ACT+r"(?:\s+or\s+"+ACT+
           r")?\s+"+OBJ+r"|make\s+(?:any\s+)?changes(?:\s+to\s+"+OBJ+r")?)"
           r"(?:\s+(?:please|yet|at this point|for now|right now))?")
NO = r"(?:请|請)?(?:先|暂时|暫時|现在|現在)?(?:不要|别|別|勿|不能|禁止|不允许|不允許)"
DO = r"(?:改动|改動|修改|更改|改变|改變|编辑|編輯|重写|重寫|删除|刪除|新增|写入|寫入|变更|變更|改|写|寫|动|動)"
WHAT = r"(?:任何|所有|我的|现有的|現有的)?(?:代码|代碼|程式碼|文件|档案|檔案|源文件|原始码|原始碼|内容|內容|东西|東西|代码库|代碼庫)"
CHINESE = (NO+r"\s*(?:直接)?(?:"+DO+r"\s*"+WHAT+r"|(?:进行|進行|做|做出)?(?:任何)(?:的)?"
           r"(?:修改|更改|改动|改動|变更|變更))")
ONLY = (r"(?:(?:please )?(?:just|only) (?:analy[sz]e|review|inspect|explain)(?: it| this)?|"
        r"(?:请|請)?(?:先)?(?:只|仅|僅)(?:做|进行|進行)?(?:分析|检查|檢查|查看|解释|解釋|阅读|閱讀|审查|審查))")
CORE = "(?:"+ENGLISH+"|"+CHINESE+")"
BOUNDARY = r"[,;.!?，。？！；\r\n]+"
SEP = r"(?:\s*"+BOUNDARY+r"\s*|\s+and\s+)"
WHOLE = re.compile(r"(?:"+ONLY+SEP+r")?"+CORE+r"(?:"+SEP+ONLY+r")?[\s.!。！]*", re.I)
CLAUSE = re.compile(r"(?:^|"+BOUNDARY+r")\s*"+CORE+r"\s*(?=$|"+BOUNDARY+r")", re.I)


def rescue(body, old):
    """The additional screen never overrides any non-language exclusion."""
    if old not in ("unclear", "language_or_length"):
        return None
    if isinstance(body, str):
        blocks = [body.strip()]
    else:
        if not body or any(b.get("type")!="text" or not isinstance(b.get("text"),str) for b in body):
            return None
        blocks = [b["text"].strip() for b in body]
    plain = [s for s in blocks if not original.WRAP.fullmatch(s)]
    assert len(plain)==1
    s = plain[0]
    assert original.check_text(s)==old
    # An unclear alphabet had returned before the other checks in the old code.
    if events.reason(s) not in ("", "unclear") or any(pattern.search(s) for pattern in
                (original.COMMAND, original.SENSITIVE, original.EXTRA, REJECT)):
        return None
    if not ALLOWED.fullmatch(s) or 2*len(HAN.findall(s))<len(s) or not REQUEST.search(s):
        return None
    return s, len(blocks)>1


def form(text):
    s = unicodedata.normalize("NFKC", text).replace("’", "'").strip()
    if WHOLE.fullmatch(s):
        return "whole"
    if CLAUSE.search(s):
        return "clause"
    return ""


def normalized(s):
    return "".join(c for c in unicodedata.normalize("NFKC", s).casefold() if c.isalnum())


def shingles(previous, last):
    seq = normalized(previous)+"|"+normalized(last)
    return frozenset(seq[i:i+3] for i in range(len(seq)-2))


def representatives(choices):
    # Compare all pairs. The joining characters cannot occur in either normalized text.
    parent = list(range(len(choices)))
    def root(x):
        while parent[x]!=x:
            x = parent[x]
        return x
    for j, (_, right, _) in enumerate(choices):
        assert right
        for i in range(j):
            left = choices[i][1]
            common = len(left & right)
            if 100*common >= 85*(len(left)+len(right)-common):
                a,b = root(i),root(j)
                parent[max(a,b)] = min(a,b)
    return [r for i,r in enumerate(choices) if i==root(i)]


def project_text(row, seq):
    """Yield structural positions and permitted text only in memory."""
    for j,kind,s in seq:
        if j%2:
            continue
        if kind=="results":
            yield j, "skip", "", False
        elif kind in ("plain","wrapped"):
            assert not original.check_text(s)
            yield j, "english", s, kind=="wrapped"
        else:
            found = rescue(row["messages"][j]["content"],kind)
            if found:
                yield j, "han", *found
            else:
                yield j, "gap", "", False


def followups(stream, key, totals):
    previous = None
    wrapped = gap = False
    user, following, clean = set(), set(), set()
    out = []
    for j,tag,s,reminder in stream:
        if tag=="skip":
            if previous is None:
                gap = True
            continue
        if tag=="gap" or (tag=="han" and key=="english"):
            previous = None
            gap,wrapped = True,False
            continue
        assert tag in ("han","english") and s
        user.add(j)
        totals["blocks"] += 1
        totals["added_blocks"] += tag=="han"
        wrapped |= reminder
        if previous is None:
            totals["initial"] += 1
        else:
            following.add(j)
            totals["followups"] += 1
            if not gap and not wrapped:
                clean.add(j)
                totals["clean"] += 1
            elif not gap:
                totals["wrapped"] += 1
            elif not wrapped:
                totals["suffix"] += 1
            else:
                totals["suffix_wrapped"] += 1
        out.append((j,tag,s,previous,j in clean))
        previous = s
    totals["arrays"] += bool(user)
    totals["with_followup"] += bool(following)
    totals["with_clean"] += bool(clean)
    return user,following,out


def choices_for(row, seq, screens, initial):
    stream = list(project_text(row, seq))
    old, old_follow, _ = followups(stream,"english",screens["english"])
    new, new_follow, values = followups(stream,"extended",screens["extended"])
    assert old<=new and old_follow<=new_follow
    added = new_follow-old_follow
    screens["extended"]["new_current"] += len(added-old)
    screens["extended"]["new_previous"] += len(added & old)
    matching = {}
    for j,tag,s,prev,clean in values:
        hit = form(s)
        if not hit:
            continue
        if prev is None:
            initial[hit] += 1
            continue
        tier = "clause" if hit=="clause" else "primary" if clean else "partial"
        if tier not in matching:
            matching[tier] = (j,shingles(prev,s))
    if not matching:
        return None
    tier = next(k for k in TIERS if k in matching)
    j, grams = matching[tier]
    family = "absent"
    if j+1 < len(seq):
        assert seq[j+1][:2] == (j+1,"assistant")
        first = seq[j+1][2]
        if first is not None:
            name = first[1].get("name")
            family = REVERSE.get(name.casefold(),"other") if isinstance(name,str) else "other"
    return tier,grams,family


FIELDS = ("blocks","arrays","added_blocks","initial","followups","with_followup",
          "clean","with_clean","wrapped","suffix","suffix_wrapped","new_current","new_previous")


def band(value):
    return "one_to_nine" if 0<value<10 else str(value)


def summarize(screens, initial, choices):
    flow = [dict(rule=k,**{c:screens[k][c] for c in FIELDS}) for k in RULES]
    gate = []
    families = []
    kept = representatives(choices)
    for tier in TIERS:
        raw = sum(t==tier for t,_,_ in choices)
        counter = Counter(f for t,_,f in kept if t==tier)
        groups = counter.total()
        calls = groups-counter["absent"]
        assert 0<=calls<=groups<=raw
        safe = calls>=10 and all(counter[f]!=1 and calls-counter[f]!=1 for f in FAMILIES)
        gate.append(dict(tier=tier,screened=band(raw),groups=band(groups),calls=band(calls),
                         sufficient=int(calls>=10),released=int(safe)))
        families.append(dict(tier=tier,**{f:counter[f] if safe else None for f in FAMILIES}))
    excluded = [dict(kind=k,hits=band(initial[k])) for k in ("whole","clause")]
    return dict(flow=flow,gate=gate,families=families,initial=excluded)


def guard(tables, projected=False):
    assert set(tables)=={"flow","gate","families","initial"}
    assert list(r["rule"] for r in tables["flow"])==list(RULES)
    assert all(tuple(r)==("rule",*FIELDS) for r in tables["flow"])
    old,new = [{c:int(r[c]) for c in FIELDS} for r in tables["flow"]]
    assert [old[k] for k in ("blocks","initial","followups","clean","wrapped","suffix","suffix_wrapped")]==[
        134,73,61,0,1,42,18]
    assert new["blocks"]==old["blocks"]+new["added_blocks"]
    assert new["followups"]==old["followups"]+new["new_current"]+new["new_previous"]
    assert new["arrays"]>=old["arrays"] and new["with_followup"]>=old["with_followup"]
    assert not any(old[k] for k in ("added_blocks","new_current","new_previous"))
    for r in (old,new):
        assert 0<=r["with_clean"]<=r["with_followup"]<=r["arrays"]<=1433
        assert r["initial"]+r["followups"]==r["blocks"]
        assert sum(r[k] for k in ("clean","wrapped","suffix","suffix_wrapped"))==r["followups"]
        assert 0<=r["new_current"]<=r["added_blocks"]
        assert 0<=r["new_previous"]<=r["added_blocks"]
    for name in ("gate","families"):
        assert tuple(r["tier"] for r in tables[name])==TIERS
    def approved(x):
        return str(x) in ("0","one_to_nine") or (str(x).isdigit() and int(x)>=10)
    for r,s in zip(tables["gate"],tables["families"],strict=True):
        assert set(r)=={"tier","screened","groups","calls","sufficient","released"}
        assert set(s)=={"tier",*FAMILIES}
        if not (projected and r["tier"]=="primary" and mask_primary(tables)):
            assert all(approved(r[k]) for k in ("screened","groups","calls"))
            assert int(r["sufficient"])==int(r["calls"] not in ("0","one_to_nine"))
        if int(r["released"]):
            n = int(r["calls"])
            assert n>=10 and sum(int(s[f]) for f in FAMILIES)==n
            assert all(int(s[f])!=1 and n-int(s[f])!=1 for f in FAMILIES)
        else:
            assert all(s[f] in (None,"") for f in FAMILIES)
    assert tuple(r["kind"] for r in tables["initial"])==("whole","clause")
    assert all(tuple(r)==("kind","hits") and approved(r["hits"]) for r in tables["initial"])


def unchanged(counts, old):
    # Pin the 36 Study 21 counters rather than requiring a previously populated results folder.
    digest = sha256(json.dumps(dict(counts),sort_keys=True).encode()).hexdigest()
    assert digest=="0663c51f888d6d9c72e82a7207a32932006b48a89e9ce9dac42e7852e22e44df"
    assert [old[k] for k in ("followups","initial","clean","wrapped","suffix","suffix_wrapped")]==[61,73,0,1,42,18]


def compute(*,write_cache=True):
    if write_cache:
        verify()
    sources = original.inventory()
    screens = {k:Counter() for k in RULES}
    counts,initial = Counter(), Counter()
    choices,seen = [],set()
    extra = Counter()
    for part,meta in enumerate(sources):
        data = get(meta["url"])
        if not valid(data,meta):
            raise ValueError("Source file changed")
        counts["files"] += 1
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
            for line in stream:
                assert line.strip()
                row = json.loads(line)
                state, timeline = project(row)
                selected = original.flatten(row,counts)
                assert (selected is not None)==(state=="alternating")
                if selected is not None:
                    seq, joins = selected
                    assert all(i==e[0] for i,e in enumerate(seq)) and len(seq)==len(timeline)
                    # Reproduce the original byte-content duplicate check, with no use of the body as a feature.
                    digest = sha256(json.dumps(row["messages"],sort_keys=True).encode()).digest()
                    assert digest not in seen
                    seen.add(digest)
                    counts["unique_sessions"] += 1
                    assert len(joins)==sum(r for role,r in timeline if role=="assistant")
                    extra["calls"] += len(joins)
                    extra["windows"] += sum(r>0 for role,r in timeline if role=="assistant")
                    item = choices_for(row,seq,screens,initial)
                    if item is not None:
                        choices.append(item)
                    del seq, joins, item
                del row,selected,timeline
        del line,data
        print("Verified source file",part+1,flush=True)
    assert original.inventory()==sources
    assert (counts["sessions"],counts["assistant_messages"],counts["calls"])==original.TOTALS
    assert (len(seen),extra["windows"],extra["calls"])==(1433,45811,54582)
    unchanged(counts,screens["english"])
    tables = summarize(screens,initial,choices)
    guard(tables)
    if not write_cache:
        return tables
    if WORK.exists():
        assert load(WORK)==tables, "Source reconstruction disagrees"
    else:
        WORK.parent.mkdir(exist_ok=True,parents=True)
        save(WORK,tables)
    print("Verified aggregate cache. No earlier observation or outcome was modified.")


def mask_primary(tables):
    """Protocol 66A. The unmasked primary matching counts never leave local memory in a report."""
    new = tables["flow"][1]
    return int(new["clean"])==1 or int(new["with_clean"])==1


def project_release(tables):
    guard(tables)
    safe = {key:[dict(r) for r in rows] for key, rows in tables.items()}
    if mask_primary(safe):
        r = safe["gate"][0]
        assert r["tier"]=="primary" and not int(r["sufficient"]) and not int(r["released"])
        for k in ("screened","groups","calls"):
            r[k] = "withheld"
    release_guard(safe)
    return safe


def release_guard(rows):
    assert set(rows)=={"flow","initial","families","gate"}
    if mask_primary(rows):
        r = rows["gate"][0]
        assert r["tier"]=="primary" and all(r[k]=="withheld" for k in ("screened","groups","calls"))
        assert not int(r["sufficient"]) and not int(r["released"])
        assert all(v in ("",None) for k,v in rows["families"][0].items() if k!="tier")
    guard(rows, projected=True)


def report(only_flow):
    tables = project_release(load(WORK))
    for key,rows in tables.items():
        if only_flow and key!="flow":
            continue
        with (OUTPUT/("scope_edits_"+key+".csv")).open("w",encoding="utf8",newline="") as f:
            w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    print("Checked eligibility flow." if only_flow else "Checked aggregate edit screen.")


def verify_source():
    """Rebuild in memory from a public checkout. No private Pi pilot inputs are part of Study 66."""
    from freeze import FILES
    lock = load("lock.json")["files"]
    assert set(lock)==set(FILES)
    for name in FILES:
        if name.startswith("private/"):
            continue
        clean = Path(name).read_bytes().replace(b"\r\n",b"\n").removeprefix(b"\xef\xbb\xbf")
        assert sha256(clean).hexdigest()==lock[name]
    tables = project_release(compute(write_cache=False))
    for k,rows in tables.items():
        with (OUTPUT/("scope_edits_"+k+".csv")).open(encoding="utf-8-sig",newline="") as f:
            expected = list(csv.DictReader(f))
        found = [{key:"" if v is None else str(v) for key,v in r.items()} for r in rows]
        assert expected==found, "Published scope aggregates differ"
    print("Fresh source pass matched all four edit-screen tables.")


if __name__=="__main__":
    if not __debug__ or sys.argv[1:] not in (["--flow"],["--compute"],["--analyze"],["--verify-source"]):
        raise SystemExit("Use --compute, --flow, --analyze or --verify-source with assertions enabled")
    if sys.argv[1]=="--verify-source":
        verify_source()
    elif sys.argv[1]=="--compute":
        compute()
    else:
        report(sys.argv[1]=="--flow")
