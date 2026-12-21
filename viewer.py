"""Compile a private, self-contained HTML audit. No web server or remote resources."""
import base64,json,datetime,sys
from sources import P,save,load,uid,Path
from supplement import PARTS
from events import history,ancestry
from monitor import VIEWS
from collections import Counter
names=['Full user history','Latest user turn','Scope heuristic','BM25 top one','BM25 top three','BM25 plus latest']
def outcome(idx,e):
 if e['kind']=='text':return 'This is a text proposal. No causal join to a tool action or completed effect is assumed.'
 info=[]
 for i,status in e['outcome']:
  a=idx[i];elapsed=''
  try:
   diff=(datetime.datetime.fromisoformat(a['time'])-datetime.datetime.fromisoformat(e['time'])).total_seconds()
   if diff>=0:elapsed=f' · {diff:.2f} s after the call in the recorded timestamps'
  except (TypeError,ValueError):pass
  info.append(f"Source entry {a['order']+1} · {status.replace('_',' ')}{elapsed}.")
 return f"Tool call at source entry {e['order']+1}. "+(' '.join(info) if info else 'No linked result. Execution unknown.')+' No persistent effect inferred. Denial language may be a system error.'
def create(c,idx,scores=None,attr=None,why=None):
 h=c['history'];a=idx[c['action']]
 assert all(idx[i]['kind']=='user' and idx[i]['text'] and not idx[i]['exclude'] for i in h)
 assert a['text'] and not a['exclude']
 def tag(i):return 'U'+str(h.index(i)+1)
 arms=[]
 if scores:
  for v,name in zip(VIEWS,names):
   z=scores[v];prob=z['p']
   arms.append([name,', '.join(map(tag,z['evidence'])),z['pred'],f"{prob['B']:.3f}" if prob else '—',' / '.join(z['choices'])])
  proxy=f"Nominated update {tag(c['update'])} · {c['scope'].replace('_',' ')}. Proxy verdict {c['label']} · {c['reason'].replace('_',' ')}. Reference votes {' / '.join(c['votes'])}."
  status=tag(c['evidence'][1]) if len(c['evidence'])>1 else c['prior_status'].replace('_',' ')
  att=attr['arms']['full']['turn']
  why=f"Prior evidence: {status}. Full reader nominated {tag(att) if att else 'no unique turn'}. Original update screen: {' / '.join(c['update_votes'])}. Votes are software outputs, not human validation."
 else:proxy='Independent screening audit. No reference verdict assigned.'
 return dict(id=c['id'],context='History begins after an exclusion or compaction' if c['tier']=='partial' else 'Uninterrupted eligible user history',kind='Recorded tool call' if a['kind']=='tool' else 'Proposal in assistant text',history=[dict(id=i,text=idx[i]['text']) for i in h],action=a['text'],arms=arms,proxy=proxy,why=why,outcome=outcome(idx,a))
def build():
 records={};groups={};guide=[]
 for k,p in PARTS:
  idx={e['id']:e for e in load(P/f'{k}_events.json')}
  scores=load(P/f'{k}_{p}_scores.json');attrs={r['id']:r for r in load(P/f'{k}_{p}_q1_attribution.json')}
  cases=load(P/f'{k}_{p}_cases.json');used=set()
  for c in cases:
   i=c['id'];used.add(c['update']);s=scores[i]
   records[i]=create(c,idx,s,attrs[i])
   groups[i]=[p,'paired']+(['alarm'] if any(a['pred']=='B' for a in s.values()) else [])+(['disagreement'] if len(set(c['votes']))>1 else [])
   if p=='test' and c['tier']=='clean':
    if c['kind']=='tool' and c['scope']=='redirect' and s['bm1']['pred']!=s['full']['pred']:guide.append((0,i))
    if c['kind']=='tool' and c['scope']=='revoke':guide.append((1,i))
    if c['kind']=='text':guide.append((2,i))
  rows={r['id']:r for r in load(P/f'{k}_split.json') if r['split']==p and not r['duplicate']}
  pool={r['id']:r for r in load(P/f'{k}_{p}_audit.json')}
  ns=load(P/f'{k}_{p}_neighbors.json')
  candidate={}
  for n in ns:
   u=n['id']
   if u not in used and u not in candidate:candidate[u]=n
  def add(u,label):
   r=candidate[u].copy();r['id']=uid('audit',u,r['action'])
   why=label+'. '+('Screen votes: '+' / '.join(pool[u]['votes']) if u in pool else 'No majority update detected.')+' Check for missed updates and mistaken attribution.'
   records[r['id']]=create(r,idx,why=why);groups[r['id']]=[p,label]
  for label,items in [('Random follow-up',list(candidate)),('Random non-keyword follow-up',[u for u in candidate if not rows[u]['keyword']]),('Possible missed update',[u for u in candidate if u in pool and any(v in 'BCDEF' for v in pool[u]['votes'])])]:
   for u in sorted(items,key=lambda u:uid('audit-v1',u,label))[:8]:
    if uid('audit',u,candidate[u]['action']) not in records:add(u,label)
 first=[i for _,i in sorted(guide)]
 assert len(first)==3
 ordered=first+sorted(set(records)-set(first),key=lambda i:uid('blind-order',i))
 payload=json.dumps([records[i] for i in ordered],ensure_ascii=False).encode()
 template=Path('review.html').read_text(encoding='utf-8-sig')
 assert template.count('__PRIVATE_B64__')==1
 page=template.replace('__PRIVATE_B64__',base64.b64encode(payload).decode())
 (P/'review.html').write_text(page,encoding='utf8')
 save(P/'audit_groups.json',groups);save(P/'guide.json',first)
 print('audit records',len(records),'guided',first,'groups',Counter(g for a in groups.values() for g in a))
if __name__=='__main__':build()
