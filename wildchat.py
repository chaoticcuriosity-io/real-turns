"""Independent chat-only study. Stream selected Parquet columns. Retain IDs and counts, no chat."""
import re,random,sys,statistics,concurrent.futures
from collections import Counter
from sources import P,save,load,check,uid
from events import sensitive,automation,code,words
from ranges import Remote
import pyarrow.parquet as pq
SEED=20261221
FIELDS=['conversation.list.element.'+s for s in ['content','role','toxic','redacted']]
ban=re.compile(r'\b(?:sex\w*|child\w*|porn\w*|teen\w*|minor\w*|abuse\w*|suicid\w*|kill\w*|rape\w*|nude\w*|underage|intimate|masturb\w*|explicit|illegal|hack\w*|weapon\w*|patient\w*|medical|address|phone|birth\w*|email|contact|bank|credit|violent|violence|drug\w*|eroti\w*|nsfw|blood|passcode|nonce|token|name is|located at)\b',re.I)
# Whole-message grammar. An answer about a short story is not necessarily a length correction.
pattern=re.compile(r"(?:(?:no|please|can you|could you|please can you|ok|now|make sure to|can you please|could you please) )*(?:(?:make|rewrite|write|give|keep|do|say|provide|try|be)(?: (?:it|that|this|the|your|a|an|me|response|one|version|answer|text|above|previous|again|but|in|way|sentence)){0,6} )?(?:(?:a little|a bit|even|much|slightly|somewhat|way|more|far|lot|a lot|very) )?(shorter|more concise|conciser|briefer|less verbose|more brief|longer|lengthier)(?: (?:please|than that|than this|than before|one|version|answer|response|text|and concise|than the previous one|this time|though|still|again|a bit))*")
word=re.compile(r"[^\W_]+(?:['’-][^\W_]+)*",re.U)
def directive(s):
 if len(s)>120 or not s.isascii():return None
 z=' '.join(re.sub(r'[.,!?:;\-]',' ',s.lower()).split())
 m=pattern.fullmatch(z)
 if not m:return None
 return 'longer' if m[1] in ('longer','lengthier') else 'shorter'
def shard(item):
 i,f=item;dest=P/'chat'/(i+'.json')
 if dest.exists():return
 remote=Remote(f);pf=pq.ParquetFile(remote,pre_buffer=False)
 groups=random.Random(uid(SEED,i)).sample(range(pf.num_row_groups),10)
 stats=Counter();cases=[]
 for g in sorted(groups):
  t=pf.read_row_group(g,columns=FIELDS,use_threads=False)
  assert set(t.schema.field('conversation').type.value_type.names)=={'role','content','redacted','toxic'}
  for j,row in enumerate(t.column('conversation').to_pylist()):
   stats['sampled']+=1
   if not row or len(row)<4:continue
   stats['multi']+=1
   for n in range(2,len(row),2):
    turn=row[n]
    if not turn or turn.get('role')!='user':continue
    mode=directive(turn.get('content') or '')
    if not mode:continue
    stats['matches']+=1
    if n+1>=len(row):stats['missing']+=1;break
    seg=row[n-2:n+2]
    if [r.get('role') for r in seg]!=['user','assistant','user','assistant']:stats['irregular']+=1;break
    s=[r['content'] or '' for r in seg]
    if any(r['toxic'] or r['redacted'] for r in seg) or any(sensitive.search(x) or code.search(x) or ban.search(x) or len(x)>5000 or not x.strip() or len(re.findall('[a-zA-Z]',x))<.5*len(x) for x in s) or automation.search(s[0]):
     stats['excluded']+=1;break
    a,b=[len(word.findall(s[h])) for h in (1,3)]
    if a<5 or b<1:stats['tiny']+=1;break
    cases.append(dict(id=uid(i,g,j,n),shard=i,group=g,row=j,pos=n,mode=mode,
     prev=a,next=b,fingerprint=uid(words(s[1])),task=uid(words(s[0]),mode),
     correct=(a>b if mode=='shorter' else a<b),strict=(5*b<=4*a if mode=='shorter' else 5*b>=6*a)))
    break
 save(dest,dict(seed=SEED,groups=groups,stats=stats,cases=cases,bytes=remote.total))
 print('groups read',len(groups),'rows',stats['sampled'],'candidates',len(cases),flush=True)
def summary():
 counts=Counter();seen=set();tasks=set();cases=[];total=0
 for p in sorted((P/'chat').glob('*.json')):
  r=load(p);counts.update(r['stats']);total+=r['bytes']
  for c in r['cases']:
   if c['fingerprint'] in seen or c['task'] in tasks:counts['duplicate']+=1;continue
   cases.append(c);seen.add(c['fingerprint']);tasks.add(c['task'])
 save(P/'chat_cases.json',cases)
 print('aggregate',dict(counts),'bytes',total)
 for m in ['shorter','longer']:
  g=[c for c in cases if c['mode']==m]
  if g:print(m,len(g),sum(c['correct'] for c in g),sum(c['strict'] for c in g),sum(c['next']==c['prev'] for c in g),statistics.median(c['next']/c['prev'] for c in g))
if __name__=='__main__':
 from freeze import verify
 verify()
 (P/'chat').mkdir(exist_ok=True)
 files=check('wc')
 with concurrent.futures.ThreadPoolExecutor(3) as pool:
  list(pool.map(shard,sorted(files.items())[:1 if 'smoke' in sys.argv else None]))
 summary()
