"""Independent structural checks. No raw field values are printed."""
import json,sys
from collections import Counter,defaultdict
from pathlib import Path
from unittest.mock import patch
from itertools import combinations
import events
from events import records,parse,history,words
from sources import P,save,load,uid
from split import grams,similar
def topo(rows):
 idx={r['uuid']:r for r in rows if r.get('uuid')}
 out=[];seen=set();pending=set()
 def put(r):
  i=r.get('uuid')
  if i and i in seen:return
  if i in pending:raise ValueError('cycle')
  pending.add(i)
  if r.get('parentUuid'):put(idx[r['parentUuid']])
  pending.remove(i);out.append(r);seen.add(i)
 for r in rows:put(r)
 return out
def inspect(k):
 files=load(P/(k+'_files.json'));ids={};ses={};stats=Counter();tokens=set();actors=Counter();projects=Counter()
 for i in files:
  rows=records(k,P/k/i)
  ik='uuid' if k=='tc' else 'id';pk='parentUuid' if k=='tc' else 'parentId'
  if not any(ik in r for r in rows):
   stats['unsupported_files']+=1;continue
  ids[i]=set();ses[i]=set()
  first_dir=None
  for r in rows:
   if not r.get(ik):continue
   if r.get(pk) and r[pk] not in ids[i]:stats['nonprior_links']+=1
   ids[i].add(r[ik])
   if k=='pi':
    ses[i].add(uid(rows[0]['id']))
   elif r.get('sessionId'):ses[i].add(uid(r['sessionId']))
   if r.get('cwd'):
    path=r['cwd'].lower().replace('\\','/')
    first_dir=first_dir or uid(path)
    stats['public_project_path_mentions']+=int('pi-extensions' in path)
  if first_dir:projects[first_dir]+=1
  stats['missing_parent']+=sum(bool(r.get(pk)) and r[pk] not in ids[i] for r in rows if r.get(ik))
  if k=='tc':
   with patch.object(events,'records',return_value=topo(rows)):parse(k,P/k/i,stats)
 stats['shared_ids_gt_one']=sum(len(ids[i]&ids[j])>1 for i,j in combinations(ids,2))
 stats['shared_sessions']=sum(bool(ses[i]&ses[j]) for i,j in combinations(ids,2))
 stats['supported_files']=len(ids)
 stats['unique_first_workdirs']=len(projects);stats['largest_workdir_files']=max(projects.values(),default=0)
 print(k,dict(stats));return stats,set.union(*ses.values())
def overlap():
 pools=defaultdict(list)
 for k in ['pi','tc']:
  idx={e['id']:e for e in load(P/(k+'_events.json'))}
  for r in load(P/(k+'_split.json')):
   if r['duplicate']:continue
   t=idx[r['id']]['text'];pools[r['split']].append((r['id'],r['prefix'],grams(t)))
 report={};exclude=set()
 for a,b in [('dev','test'),('dev','external'),('test','external')]:
  exact={p for i,p,g in pools[a]}
  identical=[i for i,p,g in pools[b] if p in exact]
  approx=[i for i,p,g in pools[b] if any(similar(g,h) for _,_,h in pools[a])]
  exclude.update(identical);exclude.update(approx)
  report[a+'_'+b]=[len(identical),len(approx)]
 print('prefix matches and similar updates',report)
 save(P/'overlap.json',dict(excluded=sorted(exclude),counts=report))
if __name__=='__main__':
 pi,a=inspect('pi');tc,b=inspect('tc');print('cross-corpus session ID overlap',len(a&b))
 save(P/'structure.json',dict(pi=pi,tc=tc,intersection=len(a&b)));overlap()
