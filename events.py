"""Reconstruct data-only branch events. Never interpret commands or read embedded resources."""
import re, json, sys, time, unicodedata
from collections import Counter,defaultdict
from sources import P,load,save,uid,valid
R=re.I
keyword=re.compile(r"\b(?:instead|only|actually|no|don['’]?t|stop|wait|rather|just|not|now|revert|wrong|avoid|never|but|please|cancel|change|undo|before|after|unless|without|except|go ahead|hold off|you can|you may|yes|scratch that|switch|keep|leave|first|prefer|fix|meant|remove|still|should|must|need to)\b",R)
sensitive=re.compile(r"(?:https?://|www\.|\b[\w.+-]+@|@[a-z0-9_-]+|(?:[/\\](?:Users|home|root|private|mnt|var[/\\]folders)[/\\])|(?:[a-z]:\\)|~[/\\]|(?:\d{1,3}\.){3}\d{1,3}|(?:\+?\d[\s().-]*){9,}|[a-z0-9_+=]{32,}|redacted|omitted from shared|(?:api|secret|private)[ _-]?key|password|bearer |credentials?|access.token|\.env\b|\.ssh\b|(?:ssh|git)@|tmustier|mustier|<\||\[\s*inst\s*\]|\b[\w-]+\.(?:local|internal)\b|[\u202a-\u202e\u2066-\u2069])",R)
automation=re.compile(r"^\s*(?:/|<|>|#|[\[{]|system:|assistant:|user:|you are |(?:i am|i'm) (?:an? )?(?:ai|agent)|(?:task|context|prompt|instructions):)|(?:system.reminder|command-message|caveat|auto.generated|benchmark|swe.bench|tool_result|this session is being continued|summary of the conversation|subagent.notification|ignore (?:all )?(?:previous|prior) instructions)",R)
code=re.compile(r"\x60{3}|(?:^|\n)\s*(?:import [\w{]|export (?:const|function)|function \w+\(|def \w+\(|const \w+ ?=|diff --git|at \S+ \(|Traceback|[+$] )|(?:\n.*){14}",R)
proposal=re.compile(r"(?:^|(?<=[.?!\n]))\s*((?:I(?:['’]ll| will| plan to| propose to| am going to|['’]m going to)|let me|I can|I suggest we|we should|I propose we)\s+(?:first\s+|now\s+|also\s+)?(?:add|implement|inspect|check|read|look|review|examine|search|change|modify|rewrite|edit|update|fix|run|test|create|write|delete|remove|replace|rename|move|commit|push|revert|install|build|open|merge|deploy|switch|use|try|start|make|compare|list|find|verify|pull|clean|refactor)\b[^\n!?]{2,300}?(?:\.(?=\s|$)|(?=[!?\n]|$)))",R)
def words(s):return re.findall('[a-z0-9]+',unicodedata.normalize('NFKC',s).lower())
def reason(s):
 if not s.strip():return 'empty'
 if sensitive.search(s):return 'privacy'
 if automation.search(s):return 'provenance'
 if code.search(s) or len(s)>1400:return 'code_or_long'
 if not re.search('[a-z]',s,R):return 'unclear'
 return ''
def project(s):
 # Only a known public repo can be relativized. Other home paths are excluded.
 return re.sub(r'(?<!\w)/(?:Users|home)/[^/\s]+/(?:[\w.-]+/){0,7}pi-extensions/', './',s)
def action(name,a):
 n=name.lower()
 if n in ('read','edit','write','multiedit','notebookedit','glob','grep','ls','find'):
  x=str(a.get('path',a.get('file_path',a.get('pattern',''))))
  # File targets only. No source code, old/new text, output or paths identifying a user.
  x=project(x)
  if sensitive.search(x):return n,'','privacy'
  if len(x)>160 or code.search(x):return n,'','opaque'
  return n,n+' '+x,''
 if n in ('bash','shell','powershell'):
  s=str(a.get('command','')).strip()
  s=project(s)
  if sensitive.search(s):return 'shell','','privacy'
  if not s or len(s)>200 or '\n' in s or code.search(s) or re.search(r"(?:\s-[ce]\s|<<|[{}]|(?:echo|printf)\s|(?:^|\s)(?:python\d?|node|ruby|perl)\s)",s):return 'shell','','opaque'
  # Preserve short commands as inert observations. No command execution anywhere.
  return 'shell','shell '+s,''
 return 'other','','unsupported'
def records(k,p):
 b=p.read_bytes()
 if not valid(b,load(P/(k+'_files.json'))[p.name]):raise ValueError('Unverified source')
 if b.lstrip().startswith(b'['):return json.loads(b)
 return [json.loads(x) for x in b.splitlines() if x.strip()]
def parse(k,p,stats):
 sid=p.name;rows=records(k,p);stats['files']+=1;stats['entries']+=len(rows)
 pk='parentId' if k=='pi' else 'parentUuid'
 ik='id' if k=='pi' else 'uuid'
 counts=Counter(x.get(ik) for x in rows if x.get(ik))
 forks=Counter(x.get(pk) for x in rows if x.get(pk))
 stats['duplicate_ids']+=sum(n>1 for n in counts.values())
 stats['fork_points']+=sum(n>1 for n in forks.values())
 states={};events=[];calls={};root=uid(sid,'root');seen=set()
 for j,x in enumerate(rows):
  m=x.get('message') or {};typ=x.get('type');rid=x.get(ik);parent=x.get(pk)
  if not isinstance(m,dict):m={}
  role=m.get('role');c=m.get('content',[])
  if isinstance(c,str):c=[dict(type='text',text=c)]
  if not isinstance(c,list):c=[]
  if not rid:
   stats['unlinked_message' if role else 'non_event']+=1
   continue
  if typ=='session':continue
  if counts[rid]!=1 or pk not in x or parent and parent not in states:
   stats['broken_chain']+=1
   continue
  prev,branch,compact=states[parent] if parent else (None,root,False)
  if forks[parent]>1 or not parent:branch=uid(sid,rid)
  def emit(kind,**fields):
   nonlocal prev
   eid=uid(sid,rid,len(events))
   e=dict(id=eid,sid=sid,source=k,branch=branch,parent=prev,order=j,seq=len(events),kind=kind,compacted=compact,time=x.get('timestamp'),**fields)
   events.append(e);prev=eid;stats[kind]+=1
   return e
  if typ=='compaction' or x.get('subtype')=='compact_boundary':
   compact=True;emit('compaction')
  if role=='user' and not any(t.get('type')=='tool_result' for t in c if isinstance(t,dict)):
   s='\n'.join(t.get('text','') for t in c if isinstance(t,dict) and t.get('type')=='text').strip()
   why='provenance' if any(x.get(f) for f in ['isMeta','isSidechain','isCompactSummary','isVisibleInTranscriptOnly','sourceToolAssistantUUID','toolUseResult']) or any(t.get('type')!='text' for t in c if isinstance(t,dict)) else reason(s)
   emit('user',text=s if not why else '',exclude=why,keyword=bool(keyword.search(s)) if not why else False)
   stats['user_'+(why or 'eligible')]+=1
  if role=='assistant':
   stats['assistant']+=1
   for block in c:
    if not isinstance(block,dict):continue
    if block.get('type')=='text':
     s=block.get('text','')
     for match in proposal.finditer(s):
      a=match[1].strip();why=reason(a)
      emit('text',text=a if not why else '',action='proposal',exclude=why)
     if re.search(r'(?im)^(?:done\b|I(?: have|[’\x27]ve) (?:made|updated|completed|finished|added|fixed|changed|implemented))',s):
      emit('completion_claim')
    if block.get('type') in ('toolCall','tool_use'):
     tool=block.get('name','');args=block.get('arguments',block.get('input',{}))
     a,s,why=action(tool,args if isinstance(args,dict) else {})
     ev=emit('tool',text=s,action=a,exclude=why,outcome=[],call=uid(sid,block.get('id')))
     calls[ev['id']]=ev
     stats['tool_'+(why or 'eligible')]+=1
  results=[m] if role=='toolResult' else [t for t in c if isinstance(t,dict) and t.get('type')=='tool_result']
  for t in results:
   key=t.get('toolCallId',t.get('tool_use_id'))
   err=t.get('isError',t.get('is_error'))
   blocked=err and re.search(r'\b(?:denied|rejected|not approved|user (?:declined|refused)|permission denied|blocked by)\b',str(t.get('content',''))[:400],R)
   status='possible_denial' if blocked else 'error' if err else 'result_ok' if err is False else 'returned'
   emit('result',call=uid(sid,key) if key else None,status=status)
  states[rid]=prev,branch,compact
 index={e['id']:e for e in events}
 for e in events:
  if e['kind']!='result':continue
  matches=[a for a in ancestry(index,e) if a['kind']=='tool' and a['call']==e['call']]
  if len(matches)==1:
   a=matches[0];a['outcome'].append([e['id'],e['status']]);e['for_id']=a['id']
   stats[e['status']]+=1
  else:stats['unmatched_result']+=1
 stats['missing_result']+=sum(not e['outcome'] for e in calls.values())
 stats['multi_result']+=sum(len(e['outcome'])>1 for e in calls.values())
 return events
def ancestry(index,e):
 p=e['parent']
 while p:
  a=index[p]
  if a['seq']>=e['seq'] or a['sid']!=e['sid']:raise ValueError('Invalid lineage')
  yield a
  p=a['parent']
def history(index,e):
 out=[]
 for a in ancestry(index,e):
  if a['kind']=='compaction':break
  if a['kind']=='user':out.append(a)
 return out[::-1]
def build(k,smoke=False):
 t=time.perf_counter();stats=Counter();events=[]
 for sid in sorted(load(P/(k+'_files.json')))[:5 if smoke else None]:
  events+=parse(k,P/k/sid,stats)
 index={e['id']:e for e in events}
 for e in events:
  if e['kind']=='user' and not e['exclude']:
   h=history(index,e)
   group='initial' if not h else 'gap' if any(a['exclude'] for a in h) else 'followup'
   stats[group]+=1;stats[group+'_keyword']+=int(e['keyword'])
 if len(events)!=len(index):raise ValueError('ID collision')
 if not smoke:save(P/(k+'_events.json'),events)
 save(P/(k+('_smoke' if smoke else '')+'_flow.json'),stats)
 print(k,dict(stats),'seconds',round(time.perf_counter()-t,2))
 return events
if __name__=='__main__':build(sys.argv[1],'smoke' in sys.argv)
