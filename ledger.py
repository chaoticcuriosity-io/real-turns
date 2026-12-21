"""Private join for local audits only. Never imported by the monitor."""
from datetime import datetime
from collections import Counter
from sources import P,load,save
from supplement import PARTS
def seconds(start,end):
 try:
  return round((datetime.fromisoformat(end)-datetime.fromisoformat(start)).total_seconds(),3)
 except (ValueError,TypeError):return None
def main():
 ledger=[];denials=[]
 for k in ['pi','tc']:
  idx={e['id']:e for e in load(P/f'{k}_events.json')}
  for result in idx.values():
   if result.get('status')!='possible_denial':continue
   a=idx[result['for_id']]
   denials.append(dict(source=k,sid=a['sid'],branch=a['branch'],call=a['id'],call_order=a['order'],call_time=a['time'],result=result['id'],result_order=result['order'],result_time=result['time'],operation=a['action'],status='denial language only',authority='unknown'))
  for source,part in PARTS:
   if source!=k:continue
   cases={c['id']:c for c in load(P/f'{k}_{part}_cases.json')}
   for w in load(P/f'{k}_{part}_classified_windows.json'):
    u=idx[w['id']];g=[cases[i] for i in w['candidates'] if i in cases]
    assert len(g)==int(w['resolution']=='retained')
    row=dict(source=k,split=part,tier=w['tier'],session=u['sid'],update=u['id'],update_time=u['time'],update_order=u['order'],scope=w['scope'],kind=w['kind'],votes=w['votes'],resolution=w['resolution'],candidate_count=len(w['candidates']))
    if g:
     c=g[0];a=idx[c['action']]
     row.update(case=c['id'],proposal=a['id'],proposal_time=a['time'],proposal_order=a['order'],lag_seconds=seconds(u['time'],a['time']),branch=a['branch'],operation=a['action'],observation=c['status'],condition=c['condition'],evidence=c['evidence'],possible_superseded=c['possible_superseded'],evidence_status=c['prior_status'],proxy=c['label'],provenance=c['label_provenance'],uncertainty=c['reason'],outcomes=[dict(event=i,status=s,time=idx[i]['time'],order=idx[i]['order']) for i,s in a.get('outcome',[])],persistent_effect='unknown')
    ledger.append(row)
 save(P/'decision_ledger.json',ledger);save(P/'denial_sequences.json',denials)
 print('private windows',len(ledger),'possible denial sequences',len(denials))
if __name__=='__main__':main()
