"""Exploratory option-order robustness, paired on the same 82 real observations."""
from supplement import *
from monitor import decide,monitor_prompt,pick
import itertools
def expand(s,ordering):
 parts=s.splitlines()
 indices=[i for i,x in enumerate(parts) if x[:4] in ('A = ','B = ','C = ','D = ')]
 assert len(indices)==4
 for i,desc in zip(indices,[parts[indices[o]] for o in ordering]):parts[i]=desc
 return '\n'.join(parts)
def run(m):
 verify()
 idx,g=structural('pi','test')
 g=[c for c in g if c['tier']=='clean' and c['kind']=='tool']
 jobs={};where={};orders=list(itertools.permutations(range(4)))
 for c in g:
  a=idx[c['action']]['text'];h=[idx[i]['text'] for i in c['history']]
  views,_=pick(h,a)
  for v in ['full','bm1']:
   shown=[h[j] for j in views[v]]
   s=monitor_prompt(shown,a)
   assert expand(s,orders[-1])==monitor_prompt(shown,a,True)
   for o,order in enumerate(orders):
    p=expand(s,order)
    t=uid('order',p);jobs[t]=p;where[c['id'],v,o]=t
 if m=='q1':model=Engine('q1')
 else:
  from phi import engine
  model=engine()
 out=model.run([(t,p,'ABCD') for t,p in jobs.items()],P/f'order_{m}_cache.json')
 results=[]
 base={r['id']:r for r in load(P/f'pi_test_{m}_sensitivity.json')}
 for c in g:
  i=c['id'];r=dict(id=i,sid=c['sid'],cluster=c['cluster'])
  for v in ['full','bm1']:
   z=[out[where[i,v,o]] for o in range(24)]
   assert all(q['p'] for q in z)
   def mean(choices):return {l:sum(x['p'][l] for x in choices)/len(choices) for l in 'ABCD'}
   r[v]=dict(pred=decide(mean(z)),by_order=[decide(q['p']) for q in z],tops=[q['choice'] for q in z],two=decide(mean([z[0],z[-1]])),original=base[i]['arms'][v]['pred'])
  results.append(r)
 save(P/f'order_{m}.json',results)
 print(m,'n',len(results),'averaged flips',sum(r['full']['pred']!=r['bm1']['pred'] for r in results))
if __name__=='__main__':run(sys.argv[1])
