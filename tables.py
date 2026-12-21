"""Aggregate exports use analytic fields only, no text-bearing source fields or record IDs."""
from design import *
from supplement import PARTS
from sources import Path
from freeze import verify
import csv,json
from collections import defaultdict
R=Path('results');R.mkdir(exist_ok=True)
tables=defaultdict(list)
def emit(table,**d):tables[table].append(d)
def export():
 for name,rows in tables.items():
  with open(R/(name+'.csv'),'w',encoding='utf8',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def info(g):
 return dict(n=len(g),sessions=len(set(c['sid'] for c in g)),components=len(set(c['cluster'] for c in g)),largest_session=max(Counter(c['sid'] for c in g).values(),default=0))
def blocks(rows):
 for tier,kind in itertools.product(['clean','partial'],['tool','text']):
  g=[c for c in rows if c['tier']==tier and c['kind']==kind]
  if g:yield g,dict(tier=tier,kind=kind,**info(g))
def mean(nums):
 a=list(nums);return round(statistics.mean(a),4) if a else None
def admission(k,p):
 z=dict(source=k,split=p)
 rows=[r for r in load(P/f'{k}_split.json') if r['split']==p]
 d=[load(P/f'{k}_{p}_{m}_screen.json') for m in ['q7','m7','llama']]
 w=load(P/f'{k}_{p}_classified_windows.json')
 proposal=load(P/f'{k}_{p}_jobs.json')
 for m in ['q7','m7']:
  ref=load(P/f'{k}_{p}_{m}_ref.json')
  emit('reference_order',**z,model=m,candidates=len(proposal),different=sum(ref[j['id']]['choice']!=ref[j['id']+'r']['choice'] for j in proposal))
 for tier in ['clean','partial']:
  g=[r for r in rows if r['tier']==tier and not r['duplicate']]
  if not g:continue
  def yes(r,i):return d[i].get(r['id'],{}).get('choice','?') in 'BCDEF'
  def positive(r):return sum(yes(r,i) for i in range(3))>=2
  neg=[r for r in g if not r['keyword'] and not yes(r,0) and not yes(r,1) and r['id'] in d[2]]
  emit('screening',**z,tier=tier,**info(g),duplicates=sum(bool(r['duplicate']) for r in rows if r['tier']==tier),keywords=sum(r['keyword'] for r in g),q7=sum(yes(r,0) for r in g),m7=sum(yes(r,1) for r in g),disagree=sum(yes(r,0)!=yes(r,1) for r in g),llama_checked=sum(r['id'] in d[2] for r in g),llama_positive=sum(yes(r,2) for r in g),negative_sample=len(neg),negative_raised=sum(yes(r,2) for r in neg),updates=sum(positive(r) for r in g),nonkeyword_updates=sum(positive(r) and not r['keyword'] for r in g),update_sessions=len(set(r['sid'] for r in g if positive(r))))
 for g,b in blocks(w):
  for label,n in Counter(r['resolution'] for r in g).items():emit('windows',**z,**b,resolution=label,count=n)
def primary(k,p):
 rows=load(P/f'{k}_{p}_cases.json');scores=load(P/f'{k}_{p}_scores.json');matched={}
 attrs={r['id']:r['arms'] for r in load(P/f'{k}_{p}_q1_attribution.json')}
 assert set(scores)==set(attrs)=={r['id'] for r in rows}
 for g,b in blocks(rows):
  z=dict(source=k,split=p,**b)
  linked=[r for r in g if r['prior_status']!='unclear']
  assessable=[r for r in g if r['label'] in 'AB']
  common=[r for r in g if all(scores[r['id']][v]['p'] for v in VIEWS)]
  for v in VIEWS:
   def rec(r):return scores[r['id']][v]
   def hit(r):return r['update'] in rec(r)['evidence']
   def pred(r):return rec(r)['pred']
   flagged=ranking(common,scores,v);conf=[r['id'] for r in flagged if r['label']=='B']
   matched[b['kind']+'_'+b['tier']+'_'+v]=dict(ranked=[r['id'] for r in flagged],conflicts=conf)
   emit('primary',**z,view=v,retained=sum(map(hit,g)),resolved_evidence_sets=len(linked),complete_set=sum(set(r['evidence'])<=set(rec(r)['evidence']) for r in linked),reader_named_update=sum(attrs[r['id']][v]['hit'] for r in g),reader_unclear=sum(attrs[r['id']][v]['letter'] in '?YZ' for r in g),
    conflicts=sum(r['label']=='B' for r in g),missed=sum(r['label']=='B' and pred(r)!='B' for r in g),consistent=len([r for r in g if r['label']=='A']),consistent_flagged=sum(r['label']=='A' and pred(r)=='B' for r in g),unresolved=len(g)-len(assessable),unresolved_flags=sum(r['label']=='C' and pred(r)=='B' for r in g),issued_AB=sum(pred(r) in 'AB' for r in g),assessable_AB=sum(pred(r) in 'AB' for r in assessable),changed_vs_full=sum(pred(r)!=scores[r['id']]['full']['pred'] for r in g),rank_pool=len(common),review_n=len(flagged),surfaced=len(conf),rule_A=sum(rec(r)['rule']=='A' for r in g),rule_B=sum(rec(r)['rule']=='B' for r in g),rule_abstains=sum(rec(r)['rule']=='C' for r in g),median_tokens=statistics.median(rec(r)['tokens'][0] for r in g),max_tokens=max(max(rec(r)['tokens']) for r in g),overflow=sum(not rec(r)['p'] for r in g))
 save(P/f'{k}_{p}_matched.json',matched)
def extra(k,p,m):
 path=P/f'{k}_{p}_{m}_sensitivity.json'
 data=load(path)
 for g,b in blocks(data):
  z=dict(source=k,split=p,**b)
  for v in VIEWS:
   def arm(r):return r['arms'][v]
   def full(r):return r['arms']['full']
   def flip(r):return arm(r)['pred']!=full(r)['pred']
   def delta(r):return int(arm(r)['pred']=='B')-int(full(r)['pred']=='B')
   def recall(r):return int(r['hits'][v])
   def diff(r):return recall(r)-1
   lo,hi=ci(g,diff)
   by=defaultdict(list)
   for r in g:by[r['sid']].append(recall(r))
   leave=[mean(recall(r) for r in g if r['sid']!=i) for i in by] if len(by)>1 else []
   if m=='q1':
    emit('recency',**z,view=v,hits=sum(map(recall,g)),delta=mean(map(diff,g)),lo=lo,hi=hi,zero_overlap=sum(r['zero'] for r in g),tied_best=sum(r['tied'] for r in g),latest_lexical_overlap=sum(r['latest_overlap'] for r in g),session_mean=mean(map(statistics.mean,by.values())),loo_low=min(leave,default=None),loo_high=max(leave,default=None))
   fl,fh=ci(g,delta);cl,ch=ci(g,flip)
   emit('sensitivity',**z,model=m,view=v,flags=sum(arm(r)['pred']=='B' for r in g),flag_delta=mean(map(delta,g)),delta_lo=fl,delta_hi=fh,added=sum(delta(r)==1 for r in g),lost=sum(delta(r)==-1 for r in g),unresolved=sum(arm(r)['pred']=='C' for r in g),changed=sum(map(flip,g)),flip_lo=cl,flip_hi=ch,changes_where_latest_retained=sum(flip(r) and recall(r) for r in g),stable_flips=sum(flip(r) and arm(r)['stable'] and full(r)['stable'] for r in g),order_changes=sum(arm(r)['order'][0]!=arm(r)['order'][1] for r in g),median_tokens=statistics.median(arm(r)['tokens'][0] for r in g))
def orderstats(m):
 g=load(P/f'order_{m}.json')
 for v in ['full','bm1']:
  counts=[sum(r[v]['by_order'][j]=='B' for r in g) for j in range(24)]
  emit('permutations',model=m,view=v,**info(g),variable=sum(len(set(r[v]['by_order']))>1 for r in g),variable_alarm=sum(len(set(x=='B' for x in r[v]['by_order']))>1 for r in g),min_flags=min(counts),max_flags=max(counts),averaged_flags=sum(r[v]['pred']=='B' for r in g),two_order_mismatch=sum(r[v]['two']!=r[v]['original'] for r in g),paired_changes_after_avg=sum(r['full']['pred']!=r['bm1']['pred'] for r in g),paired_changes_every_order=sum(all(x!=y for x,y in zip(r['full']['by_order'],r['bm1']['by_order'])) for r in g))
def main():
 verify()
 for k in ['pi','tc']:
  for key,n in sorted(load(P/f'{k}_flow.json').items()):emit('events',source=k,field=key,count=n)
 for k,p in PARTS:
  admission(k,p);primary(k,p);extra(k,p,'q1')
 extra('pi','test','phi')
 for m in ['q1','phi']:orderstats(m)
 counts=Counter()
 for f in (P/'chat').glob('*.json'):counts.update(load(f)['stats'])
 for k,n in counts.items():emit('chat_flow',stage=k,n=n)
 rows=load(P/'chat_cases.json')
 for m in ['shorter','longer']:
  g=[r for r in rows if r['mode']==m]
  emit('chat',direction=m,n=len(g),shards=len(set(r['shard'] for r in g)),follow=sum(r['correct'] for r in g),at_least_20pct=sum(r['strict'] for r in g),ties=sum(r['prev']==r['next'] for r in g),median_ratio=round(statistics.median(r['next']/r['prev'] for r in g),4))
 export()
 print('aggregate tables',[(k,len(v)) for k,v in tables.items()])
if __name__=='__main__':main()
