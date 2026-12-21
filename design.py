"""Predeclared statistics and auxiliary first-neighbor retrieval diagnostic."""
import random,math,statistics,itertools
from collections import defaultdict,Counter
from sources import load,save,uid,P
from events import history,ancestry
from monitor import VIEWS,pick,decide
def calibrate(cases,scores):
 if any(c['split']!='dev' or c['source']!='pi' for c in cases):raise ValueError('Development data only')
 out={}
 for kind,v in itertools.product(('tool','text'),VIEWS):
  pool=[(c['label'],scores[c['id']][v]['p']) for c in cases if c['kind']==kind and c['label'] in 'AB' and scores[c['id']][v]['p']]
  n=Counter(l for l,p in pool)
  if min(n['A'],n['B'])<5:out[kind+v]=None;continue
  def objective(t):
   return (sum((decide(p,t)=='B')==(l=='B') and 1/n[l] or 0 for l,p in pool),-abs(t-.5),t)
  out[kind+v]=max([i/20 for i in range(1,20)],key=objective)
 return out
def ci(cases,fn):
 groups=defaultdict(list)
 for c in cases:groups[c['cluster']].append(fn(c))
 if len(groups)<10:return (None,None)
 rng=random.Random(2106);g=[(len(v),sum(v)) for v in groups.values()];b=[]
 for _ in range(5000):
  draw=rng.choices(g,k=len(g));b.append(sum(i[1] for i in draw)/sum(i[0] for i in draw))
 b.sort();return round(b[124],4),round(b[4874],4)
def ranking(rows,scores,v):
 return sorted(rows,key=lambda c:(-scores[c['id']][v]['p']['B'],c['id']))[:math.ceil(len(rows)*.2)]
def neighbors(k,part):
 idx={e['id']:e for e in load(P/(k+'_events.json'))}
 rows={r['id']:r for r in load(P/(k+'_split.json')) if not r['duplicate'] and r['split']==part}
 out=[];seen=set()
 for event in idx.values():
  if event['kind'] not in ('tool','text'):continue
  h=history(idx,event)
  if not h:continue
  u=h[-1]['id'];key=(u,event['kind'])
  if u not in rows or key in seen:continue
  seen.add(key)
  if event['exclude']:continue
  r=rows[u]
  views,diag=pick([idx[i]['text'] for i in r['history']],event['text'])
  out.append(dict(**r,action=event['id'],kind=event['kind'],**diag,hits={v:len(r['history'])-1 in ranks for v,ranks in views.items()}))
 save(P/f'{k}_{part}_neighbors.json',out)
 return out
if __name__=='__main__':
 cut=calibrate(load(P/'pi_dev_cases.json'),load(P/'pi_dev_scores.json'))
 print('calibratable arms',sum(t is not None for t in cut.values()))
 save(P/'cutoffs.json',cut)
