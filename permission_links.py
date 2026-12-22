"""57A. Structural measurements only. Run permission_shapes.py --acquire first.

--confirm rechecks sources, reads verified bytes a second time, and saves a private
audit of canonical events and instrumentation coverage. Default is fully offline.
"""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import re

from sources import P, get, load, save, valid
from permission_shapes import (DEST, FORMATS, check_inventory, digest, ident, need,
                               validate)

CONFIRM=P/'permission_audit.json'
TABLES=('streams','pairs','coverage')
VOCAB=re.compile('approv|permiss|decisi|consent|confirm|grant|deni|deny|review|reject|allow',re.I)
# Kept independently from the projection's vocab. Any unanticipated hits count against coverage.
POLICIES=set("""approval_policy approvalPolicy permissions permissionMode permission_mode
    permission_mode_source permissionPromptToolName permissionPrompts permissionDenials
    approval_request approvalRequest requested_permissions""".split())
NAMED=set("""decision review_decision reviewDecision approval_decision approvalDecision approved
    approval_status approvalStatus permissionDecision permission_decision behavior
    permission_response approval_response isApproved is_approved""".split())


def dictionaries(row):
    """Inspect the envelope only. Never handle a tool input or any command."""
    yield row
    for name in ('payload','message','event','request','response','params','data'):
        sub=row.get(name)
        if not isinstance(sub,dict):
            continue
        if sub.get('type') in ('reasoning','analysis','thinking','encrypted_reasoning','redacted_thinking'):
            continue
        yield sub
        if name=='message' and sub.get('role') not in ('tool','function'):
            for field in ('toolCalls','tool_calls','content'):
                if isinstance(sub.get(field),list):
                    for x in sub[field]:
                        if isinstance(x,dict) and x.get('type') in ('tool_use','tool_result','tool_call',None):
                            yield x


def coverage(row):
    seen=set()
    for event in dictionaries(row):
        for k in event:
            if k in POLICIES:
                seen.add('setting')
            elif k in NAMED:
                seen.add('named')
            elif VOCAB.search(k):
                seen.add('other')
        for key in ('method','type'):
            if isinstance(event.get(key),str) and VOCAB.search(event[key]):
                seen.add('other')
    return seen


def raw_id(value):
    if type(value) not in (int,str) or value=='':
        return None
    return ident(['identifier',value])


def independent(row,fmt):
    """A separate direct decoder on the pinned bytes. No tree projection."""
    kind=row.get('type')
    if fmt=='codex' and kind=='response_item':
        p=row.get('payload')
        if isinstance(p,dict):
            t=p.get('type')
            if t in ('function_call','custom_tool_call','function_call_output','custom_tool_call_output'):
                yield ('result' if t.endswith('_output') else 'call',t.removesuffix('_output'),raw_id(p.get('call_id')))
    elif fmt=='export' and kind=='message':
        p=row.get('message')
        if isinstance(p,dict) and p.get('role')=='assistant' and isinstance(p.get('toolCalls'),list):
            for call in p['toolCalls']:
                if isinstance(call,dict):
                    yield ('call','tool',raw_id(call.get('id')))
        elif isinstance(p,dict) and p.get('role')=='tool':
            yield ('result','tool',raw_id(p.get('toolCallId')))
    elif fmt=='claude' and kind in ('assistant','user'):
        p=row.get('message')
        if isinstance(p,dict) and p.get('role')==kind and isinstance(p.get('content'),list):
            for item in p['content']:
                if not isinstance(item,dict):
                    continue
                if item.get('type')=='tool_use' and kind=='assistant':
                    yield ('call','tool',raw_id(item.get('id')))
                if item.get('type')=='tool_result' and kind=='user':
                    yield ('result','tool',raw_id(item.get('tool_use_id')))


def reread(job):
    f,r=job
    data=get(f['url'])
    need(valid(data,f) and digest(data)==r['fingerprint'],'Byte audit')
    events=[]
    counts=Counter()
    rownum=0
    if not r['bad']:
        for line in data.split(b'\n'):
            if not line.strip():
                continue
            obj=json.loads(line)
            counts.update(coverage(obj))
            events.extend((rownum,kind,fam,key) for kind,fam,key in independent(obj,r['fmt']))
            rownum+=1
    need(rownum==len(r['rows']),'Event inventory audit')
    return r['sid'],dict(sequence=ident(events),**{x:counts[x] for x in ('setting','named','other')})


def confirm(streams):
    ss={r['sid']:r for r in streams}
    inventory=check_inventory()
    with ThreadPoolExecutor(max_workers=3) as pool:
        check=dict(pool.map(reread,[(f,ss[f['sid']]) for f in inventory]))
    need(inventory==check_inventory(),'Check changed notices or source')
    need(check.keys()==ss.keys(),'Missing stream in independent parser')
    for r in streams:
        need(ident(events(r))==check[r['sid']]['sequence'],'Event sequence discrepancy')
    if CONFIRM.exists():
        need(load(CONFIRM)==check,'Second pass changed')
    else:
        save(CONFIRM,check)


def children(n,slot):
    return [x for x in n.get('children',[]) if x['slot']==slot]


def value(n,k):
    return n.get('ids',{}).get(k)


def events(r):
    out=[]
    for i,row in enumerate(r['rows']):
        fmt=r['fmt']
        t=row.get('type')
        if fmt=='codex' and t=='response_item':
            for payload in children(row,'payload'):
                for family in ('function_call','custom_tool_call'):
                    if payload.get('type') in (family,family+'_output'):
                        out.append((i,'call' if payload['type']==family else 'result',family,value(payload,'call_id')))
        if fmt=='export' and t=='message':
            for message in children(row,'message'):
                if message.get('role')=='assistant':
                    out.extend((i,'call','tool',value(c,'id')) for c in children(message,'toolCalls'))
                elif message.get('role')=='tool':
                    out.append((i,'result','tool',value(message,'toolCallId')))
        if fmt=='claude' and t in ('assistant','user'):
            for message in children(row,'message'):
                if message.get('role')!=t:
                    continue
                for content in children(message,'content'):
                    if t=='assistant' and content.get('type')=='tool_use':
                        out.append((i,'call','tool',value(content,'id')))
                    if t=='user' and content.get('type')=='tool_result':
                        out.append((i,'result','tool',value(content,'tool_use_id')))
    return out


def linked_record(n):
    # Restrict direct references to explicit, singular structured identifiers, not a generic event ID.
    return {value(n,k) for k in ('callId','call_id','itemId','item_id','tool_use_id','toolUseId',
                                  'toolCallId','tool_call_id') if value(n,k)}


def decisions(r,seq):
    by_line=defaultdict(list)
    for i,kind,_,key in seq:
        if kind=='result':
            by_line[i].append(key)
    linked=defaultdict(list)
    for i,row in enumerate(r['rows']):
        env=[row]+[ch for ch in row.get('children',[]) if ch['slot'] in
                   ('message','payload','event','request','response','params','result')]
        if not any(n.get('judgment') for n in env):
            continue
        direct=set().union(*(linked_record(n) for n in env))
        targets=direct.union(by_line[i])
        if len(targets)==1 and None not in targets and len(by_line[i])<=1:
            linked[targets.pop()].append(i)
    return linked


def path_test(r):
    """Return a join predicate. Absence of a parent chain cannot be repaired by physical proximity."""
    rows=r['rows']
    if r['fmt'] in ('export','codex'):
        header='session' if r['fmt']=='export' else 'session_meta'
        positions=[i for i,n in enumerate(rows) if n.get('type')==header]
        def safe(i,j):
            return len(positions)==1 and positions[0]<i<j
        return safe
    index=defaultdict(list)
    for i,n in enumerate(rows):
        if value(n,'uuid'):
            index[value(n,'uuid')].append(i)
    def earlier(i,j):
        if not (i<j and value(rows[i],'sessionId') and value(rows[i],'sessionId')==value(rows[j],'sessionId')):
            return False
        while j>i:
            match=index.get(value(rows[j],'parentUuid'),[])
            if len(match)!=1 or match[0]>=j:
                return False
            j=match[0]
            if value(rows[j],'sessionId')!=value(rows[i],'sessionId'):
                return False
        return i==j
    return earlier

def measure(r,check):
    seq=events(r)
    need(check.keys()=={'sequence','setting','named','other'} and check['sequence']==ident(seq),
         'Canonical event sequence mismatch')
    decisions_by_key=decisions(r,seq)
    safe=path_test(r)
    ret=defaultdict(list)
    keys=[]
    for i,kind,family,key in seq:
        if kind=='call':
            keys.append(key)
        else:
            ret[key].append((i,family))
    counts=Counter(keys)
    m=Counter(records=len(r['rows']),calls=len(keys),returns=len(seq)-len(keys))
    for name in ('setting','named','other'):
        need(type(check[name])==int and 0<=check[name]<=m['records'],'Bad coverage count')
        m[name]=check[name]
    for i,kind,family,key in seq:
        if kind!='call':
            continue
        result=decision=False
        if key is None:
            why='no_key'
        elif counts[key]!=1:
            why='repeat_key'
        else:
            ds=decisions_by_key.get(key,[])
            decision=len(ds)==1 and safe(i,ds[0])
            group=ret.get(key,[])
            if not group:
                why='no_return'
            elif len(group)>1:
                why='multiple'
            elif group[0][1]!=family:
                why='wrong_family'
            elif group[0][0]<=i:
                why='reversed'
            elif not safe(i,group[0][0]):
                why='path'
            else:
                result=True
                why='linked'
        m[why]+=1
        m['both' if result and decision else 'result_only' if result else 'decision_only' if decision else 'neither']+=1
    m['eligible']=int(bool(keys))
    m['unlinked']=m['returns']-m['linked']
    need(m['unlinked']>=0 and m['linked']==m['both']+m['result_only'] and
         m['calls']==m['linked']+m['decision_only']+m['neither'],'Check link accounting')
    return tuple(keys),m


PAIRS='both result_only decision_only neither'.split()
ATTRITION='returns linked unlinked no_key repeat_key no_return multiple wrong_family reversed path'.split()
COVERAGE='records setting named other'.split()


def adequate(items):
    return sum(m['eligible'] for _,m in items)>=5 and sum(m['calls'] for _,m in items)>=20


def report(tag,group,checks,out):
    distinct=[]
    byte_ids=set()
    for r in sorted(group,key=lambda x:x['sid']):
        if r['bad'] or r['fingerprint'] in byte_ids:
            continue
        byte_ids.add(r['fingerprint'])
        distinct.append(measure(r,checks[r['sid']]))
    out['streams'].append(dict(format=tag,files=len(group),records=sum(r['records'] for r in group),
                                omitted=sum(int(r['bad']>0) for r in group),distinct=len(distinct)))
    sequences=Counter(keys for keys,m in distinct if m['eligible'] and None not in keys)
    freq=Counter(key for keys,_ in distinct for key in set(keys) if key)
    solo=[item for item in distinct if not any(freq[k]>1 for k in item[0] if k)]
    removed=[item for item in distinct if any(freq[k]>1 for k in item[0] if k)]
    need(len(removed)+len(solo)==len(distinct),'Collision accounting')
    for name,items in [('main',distinct),('no_shared_keys',solo)]:
        common=dict(format=tag,panel=name)
        if not adequate(items) or (name!='main' and removed and not adequate(removed)):
            out['pairs'].append(dict(**common,**{k:None for k in ['streams','calls',*PAIRS,'min_delete','repeated_sequences']},withheld=1))
            out['coverage'].append(dict(**common,**{k:None for k in [*ATTRITION,*COVERAGE]},withheld=1))
            continue
        joined=Counter()
        delta=[]
        for _,m in items:
            joined.update(m)
            if m['eligible']:
                delta.append(m['result_only']-m['decision_only'])
        need(sum(delta)==joined['result_only']-joined['decision_only'],'Stream check')
        # Count excess copies of a complete sequence, even a single keyed proposal.
        copies=sum(n-1 for n in sequences.values()) if name=='main' else 0
        out['pairs'].append(dict(**common,streams=len(delta),calls=joined['calls'],
                                  **{k:joined[k] for k in PAIRS},min_delete=sum(delta)-max(delta),
                                  repeated_sequences=copies,withheld=0))
        out['coverage'].append(dict(**common,**{k:joined[k] for k in ATTRITION+COVERAGE},withheld=0))


def guard(out):
    need(set(out)==set(TABLES) and all(len(out[k])==(3 if k=='streams' else 6) for k in TABLES),
         'Output shape')
    for a,b in zip(out['pairs'],out['coverage']):
        need(all(a[x]==b[x] for x in ('format','panel','withheld')),'Panel mismatch')
        for r in (a,b):
            need(r['format'] in FORMATS and r['panel'] in ('main','no_shared_keys') and
                 r['withheld'] in (0,1),'Invalid labels')
            nums=[v for k,v in r.items() if k not in ('format','panel','withheld')]
            need(all((v is None) if r['withheld'] else type(v)==int for v in nums),'Mask failure')
        if not a['withheld']:
            need(a['streams']>=5 and a['calls']>=20 and a['format']!='claude','Reporting floor')
            need(a['calls']==sum(a[k] for k in PAIRS)==sum(b[k] for k in ATTRITION[3:])+b['linked']
                 and a['result_only']+a['both']==b['linked'] and b['returns']==b['linked']+b['unlinked'],
                 'Link margins')
    for main,sensitivity in zip(out['pairs'][::2],out['pairs'][1::2]):
        if not sensitivity['withheld']:
            need(not main['withheld'] and (main['calls']==sensitivity['calls'] or
                 (main['calls']-sensitivity['calls']>=20 and main['streams']-sensitivity['streams']>=5)),
                 'Collision subtraction')


def compute(streams):
    checks=load(CONFIRM)
    need(set(checks)=={r['sid'] for r in streams},'Missing audit')
    out={k:[] for k in TABLES}
    for tag in FORMATS:
        report(tag,[r for r in streams if r['fmt']==tag],checks,out)
    guard(out)
    return out


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--confirm',action='store_true')
    parser.add_argument('--verify-source',action='store_true')
    args=parser.parse_args()
    streams=validate(load(DEST))
    if args.confirm or args.verify_source:
        confirm(streams)
    out=compute(streams)
    root=Path('results')
    root.mkdir(exist_ok=True)
    for key,rows in out.items():
        path=root/('permission_'+key+'.csv')
        if args.verify_source:
            with path.open(encoding='utf-8-sig',newline='') as fh:
                obs=list(csv.DictReader(fh))
            need(obs==[{k:'' if v is None else str(v) for k,v in r.items()} for r in rows],
                 'Rebuilt counts differ')
        else:
            with path.open('w',encoding='utf8',newline='') as fh:
                writer=csv.DictWriter(fh,fieldnames=list(rows[0]),lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)
    print('Verified a second event parser and checked panel disclosure thresholds.')


if __name__=='__main__':
    main()
