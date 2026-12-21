"""Outcome-free component split. Stable salt, no RNG state shared with inference."""
from events import *
def grams(s):
 w=words(s);return set(zip(w,w[1:],w[2:]))
def similar(a,b):
 return len(a)>=5 and len(b)>=5 and len(a&b)>=.72*len(a|b)
def split(k):
 ev=load(P/(k+'_events.json'));idx={e['id']:e for e in ev}
 roots={e['sid']:e['sid'] for e in ev}
 def root(i):
  while roots[i]!=i:i=roots[i]
  return i
 def merge(i,j):
  a,b=sorted([root(i),root(j)]);roots[b]=a
 prev=[];seen={};rows=[]
 for e in ev:
  if e['kind']!='user' or e['exclude']:continue
  sid=e['sid'];h=history(idx,e)
  s=e['text'];g=grams(s)
  if not h or len(g)>=6:
   for a,b in prev:
    if similar(g,b):merge(sid,a)
   prev.append((sid,g))
  if not h:continue
  clean=[]
  for a in reversed(h):
   if a['exclude']:break
   clean.append(a['id'])
  if not clean:continue
  hist=clean[::-1]+[e['id']]
  prefix=uid([' '.join(words(idx[i]['text'])) for i in hist])
  duplicate=seen.get(prefix)
  if duplicate:merge(sid,idx[duplicate]['sid'])
  else:seen[prefix]=e['id']
  rows.append(dict(id=e['id'],sid=sid,history=hist,keyword=e['keyword'],duplicate=duplicate,
                   gap=len(h)>len(clean),compact=e['compacted'],prefix=prefix))
 for r in rows:
  r['cluster']=root(r['sid'])
  r['split']='external' if k=='tc' else 'dev' if int(uid('scope-v1',r['cluster']),16)%4==0 else 'test'
  r['tier']='partial' if r['gap'] or r['compact'] else 'clean'
 save(P/(k+'_split.json'),rows)
 save(P/(k+'_groups.json'),{i:root(i) for i in roots})
 print(k,'clusters',len(set(map(root,roots))),'duplicates',sum(bool(r['duplicate']) for r in rows),Counter((r['split'],r['tier'],r['keyword']) for r in rows))
 return rows
if __name__=='__main__':split(sys.argv[1])
