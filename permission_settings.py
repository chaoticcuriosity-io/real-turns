"""Restricted, post hoc settings test for the wider vocabulary hits in 57A."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path

from permission_links import (P, CONFIRM, DEST, coverage, dictionaries, POLICIES, NAMED, VOCAB,
                              check_inventory, digest, get, load, need, save, valid, validate)

CACHE=P/'permission_settings.json'
PROFILES=set('permission_profile active_permission_profile approvals_reviewer requested_approvals_reviewer'.split())
REFERENCE=set('item_id itemId callId call_id tool_call_id toolCallId tool_use_id toolUseId approval_id approvalId request_id requestId'.split())
KEYS='records wider setting intersection setting_only wider_only configuration unresolved'.split()
OUT=Path('results/permission_settings.csv')


def explained(row):
    payload=row.get('payload')
    if row.get('type')!='turn_context' or not isinstance(payload,dict) or 'approval_policy' not in payload:
        return False
    matches=0
    for envelope in dictionaries(row):
        if (NAMED|REFERENCE).intersection(envelope):
            return False
        if any(isinstance(envelope.get(k),str) and VOCAB.search(envelope[k]) for k in ('type','method')):
            return False
        for k in envelope:
            if k in POLICIES or not VOCAB.search(k):
                continue
            if envelope is not payload or k not in PROFILES:
                return False
            matches+=1
    return matches>0


def read(job):
    f,r,audit=job
    data=get(f['url'])
    need(valid(data,f) and digest(data)==r['fingerprint'] and not r['bad'],'Integrity failure')
    hits=Counter()
    for line in data.split(b'\n'):
        if not line.strip():
            continue
        obj=json.loads(line)
        flags=coverage(obj)
        wide='other' in flags
        setting='setting' in flags
        explain=explained(obj)
        need(not explain or (wide and setting),'Subset failure')
        hits.update(dict(records=1,wider=int(wide),setting=int(setting),intersection=int(wide and setting),
                         setting_only=int(setting and not wide),wider_only=int(wide and not setting),
                         configuration=int(explain),unresolved=int(wide and not explain)))
    need(hits['records']==len(r['rows']) and hits['wider']==audit['other'] and hits['setting']==audit['setting'],
         'Mismatch with per-stream observation')
    return r['sid'],dict(hits)


def study(ss,audit,read_bytes=False):
    fmt={r['sid']:r for r in ss if r['fmt']=='codex'}
    if read_bytes:
        src=check_inventory()
        with ThreadPoolExecutor(max_workers=3) as pool:
            rows=dict(pool.map(read,[(f,fmt[f['sid']],audit[f['sid']]) for f in src if f['fmt']=='codex']))
        need(src==check_inventory(),'Check notice inventory')
        if CACHE.exists():
            need(load(CACHE)==rows,'Settings check changed')
        else:
            save(CACHE,rows)
    rows=load(CACHE)
    need(rows.keys()==fmt.keys(),'Incorrect inventory')
    merged=Counter()
    for key,m in rows.items():
        need(set(m)==set(KEYS) and all(type(v)==int and 0<=v<=len(fmt[key]['rows']) for v in m.values()),
             'Count schema error')
        need(m['records']==len(fmt[key]['rows']) and m['wider']==audit[key]['other'] and m['setting']==audit[key]['setting']
             and m['wider']==m['intersection']+m['wider_only']==m['unresolved']+m['configuration']
             and m['setting']==m['intersection']+m['setting_only'] and m['intersection']>=m['configuration'],
             'Local instrumentation accounting')
        merged.update(m)
    streams=sum(int(m['wider']>0) for m in rows.values())
    unresolved=sum(int(m['unresolved']>0) for m in rows.values())
    result=dict(format='codex',files=len(rows),**{k:merged[k] for k in KEYS},
                hit_streams=streams,unresolved_streams=unresolved)
    # Same lower limits as the main comparison. Never report a breakdown of a single export row.
    need(streams>=5 and result['wider']>=20,'Insufficient stream or row count')
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--confirm',action='store_true')
    parser.add_argument('--verify-source',action='store_true')
    args=parser.parse_args()
    row=study(validate(load(DEST)),load(CONFIRM),args.confirm or args.verify_source)
    if args.verify_source:
        with OUT.open(encoding='utf-8-sig',newline='') as f:
            need(list(csv.DictReader(f))==[{k:str(v) for k,v in row.items()}],'Settings totals differ')
    else:
        OUT.parent.mkdir(exist_ok=True)
        with OUT.open('w',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=row,lineterminator='\n')
            w.writeheader()
            w.writerow(row)
    print('Checked the wider instrumentation vocabulary.')


if __name__=='__main__':
    main()
