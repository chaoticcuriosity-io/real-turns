"""Exploratory numerical replication of the two most extreme full-history answer orders."""
from order import *
import math
def extremes(m):
 rows=load(P/f'order_{m}.json')
 y=[sum(r['full']['by_order'][j]=='B' for r in rows) for j in range(24)]
 return y.index(min(y)),y.index(max(y))
def run_fp32(m):
 verify()
 idx,g=structural('pi','test')
 g=[c for c in g if c['tier']=='clean' and c['kind']=='tool']
 which=extremes(m);orders=list(itertools.permutations(range(4)))
 if m=='q1':model=Engine(m)
 else:
  from phi import engine
  model=engine()
 t=model.torch
 t.backends.cuda.matmul.allow_tf32=False
 t.backends.cudnn.allow_tf32=False
 model.model.float()
 t.cuda.empty_cache()
 dst=P/f'precision_{m}.json'
 vals=load(dst) if dst.exists() else {}
 for i,c in enumerate(g):
  a=idx[c['action']]['text'];h=[idx[j]['text'] for j in c['history']]
  s=monitor_prompt(h,a);pair=[]
  if c['id'] in vals:continue
  for o in which:
   ids=model.encode(expand(s,orders[o]))
   with t.inference_mode():
    x=t.tensor([ids],device='cuda')
    logits=model.model(input_ids=x,attention_mask=t.ones_like(x),use_cache=False,logits_to_keep=1).logits[0,-1].float().cpu()
    z=logits[[model.letters[letter] for letter in 'ABCD']]
    p=dict(zip('ABCD',z.softmax(0).tolist()))
    if not all(map(math.isfinite,p.values())):raise ArithmeticError
    pair.append(dict(order=o,prob=p,pred=decide(p),tokens=len(ids),mass=float(t.exp(z.logsumexp(0)-logits.logsumexp(0)))))
  vals[c['id']]=pair;save(dst,vals)
  if i%20==0:print(m,i+1,'peak MiB',t.cuda.max_memory_allocated()//2**20,flush=True)
 print(m,which,[sum(pair[j]['pred']=='B' for pair in vals.values()) for j in [0,1]])
if __name__=='__main__':run_fp32(sys.argv[1])
