"""Invariants on actual minimized records and the pinned layouts. No invented dialogue."""
import unittest,base64,itertools,json,math,csv,subprocess,re,hashlib
from collections import Counter
from pathlib import Path
from sources import P,load,uid,valid
from events import ancestry,history,records,sensitive
from design import calibrate,ranking
from monitor import VIEWS,build_inputs,pick,monitor_prompt
from supplement import PARTS,structural
from order import expand
from freeze import verify
from audit_sources import topo
from xml.etree import ElementTree

class Study(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.idx={k:{e['id']:e for e in load(P/f'{k}_events.json')} for k in ['pi','tc']}
 def test_locked(self):
  verify()
  self.assertTrue(all(load(P/f'{m}_verified.json') for m in ['q7','m7','q1','phi']))
 def test_sources(self):
  for k,n in [('pi',132),('tc',30)]:
   files=load(P/f'{k}_files.json');self.assertEqual(len(files),n)
   for i,f in files.items():
    self.assertTrue(valid((P/k/i).read_bytes(),f))
    self.assertFalse(f['url'].endswith(('manifest.jsonl','.parquet')))
 def test_lineage_against_raw_graph(self):
  # Ancestor source rows are checked independently of the collapsed event IDs.
  witnesses=0
  for f in (P/'pi').iterdir():
   raw=records('pi',f);parents={x['id']:x.get('parentId') for x in raw}
   events=[r for r in self.idx['pi'].values() if r['sid']==f.name]
   previous=set()
   for r in events:
    if r['kind'] not in ('user','text','tool'):continue
    a=raw[r['order']].get('parentId');h=set()
    while a:
     h.add(a);a=parents[a]
    used={raw[b['order']]['id'] for b in history(self.idx['pi'],r)}
    self.assertTrue(used<=h)
    if previous-h:witnesses+=1
    if r['kind']=='user':previous.add(raw[r['order']]['id'])
  self.assertGreater(witnesses,0)
 def test_tc_topology(self):
  forward=0
  for f in (P/'tc').iterdir():
   rows=records('tc',f)
   if not any(a.get('uuid') for a in rows):continue
   seen=set()
   for r in rows:
    if r.get('parentUuid') and r['parentUuid'] not in seen:forward+=1
    if r.get('uuid'):seen.add(r['uuid'])
   seen=set()
   for r in topo(rows):
    if r.get('parentUuid'):self.assertTrue(r['parentUuid'] in seen)
    if r.get('uuid'):seen.add(r['uuid'])
  self.assertEqual(forward,11)
 def test_results(self):
  for k,idx in self.idx.items():
   missing=0;linked=set()
   for e in idx.values():
    if e['kind']=='tool':
     if not e['outcome']:missing+=1
     for key,status in e['outcome']:
      self.assertTrue(key not in linked and idx[key]['for_id']==e['id'] and idx[key]['call']==e['call'])
      self.assertTrue(e['id'] in {a['id'] for a in ancestry(idx,idx[key])})
      linked.add(key)
   self.assertEqual(missing,16 if k=='pi' else 6)
   self.assertEqual(len(linked),sum(e['kind']=='result' for e in idx.values()))
 def test_split_and_dedup(self):
  split=load(P/'pi_split.json')
  self.assertFalse({r['cluster'] for r in split if r['split']=='dev'}&{r['cluster'] for r in split if r['split']=='test'})
  self.assertEqual(len(set(r['prefix'] for r in split)),sum(not r['duplicate'] for r in split))
  self.assertFalse(load(P/'overlap.json')['excluded'])
  seen=set()
  for k,p in PARTS:
   for c in load(P/f'{k}_{p}_cases.json'):
    self.assertTrue(c['signature'] not in seen);seen.add(c['signature'])
 def test_visibility(self):
  for k,p in PARTS:
   idx=self.idx[k];rows=load(P/f'{k}_{p}_cases.json')
   safe={i:{'text':r['text']} for i,r in idx.items() if r['kind'] in ('user','tool','text')}
   minimal=[{x:r[x] for x in ['id','history','action']} for r in rows]
   self.assertTrue(list(build_inputs(idx,rows))==list(build_inputs(safe,minimal)))
   for c in rows:
    e=idx[c['action']];h=history(idx,e);suffix=[r['id'] for r in h][-len(c['history']):]
    self.assertTrue(suffix==c['history'] and c['update'] in suffix and e['id'] not in suffix)
    self.assertTrue(all(idx[i]['kind']=='user' and idx[i]['seq']<e['seq'] and not idx[i]['exclude'] for i in suffix))
    self.assertTrue(all(not sensitive.search(idx[i]['text']) for i in suffix+[c['action']]))
 def test_selection_and_ties(self):
  idx,g=structural('pi','test');ties=0
  for c in g:
   h=[idx[i]['text'] for i in c['history']];a=idx[c['action']]['text']
   views,diag=pick(h,a)
   self.assertTrue(views['full']==list(range(len(h))) and all(x==sorted(set(x)) for x in views.values()))
   self.assertTrue(views['latest'][0] in views['union'])
   if diag['zero']:ties+=1;self.assertTrue(views['bm1']==views['latest'])
  self.assertGreater(ties,0)
 def test_threshold_isolation(self):
  dev=load(P/'pi_dev_cases.json')
  self.assertTrue(calibrate(dev,load(P/'pi_dev_scores.json'))==load(P/'cutoffs.json'))
  self.assertTrue(all(x is None for x in load(P/'cutoffs.json').values()))
  for k,p in PARTS[1:]:
   with self.assertRaises(ValueError):calibrate(load(P/f'{k}_{p}_cases.json'),{})
 def test_order_preserves_records(self):
  idx,g=structural('pi','test')
  for c in g:
   if c['tier']!='clean' or c['kind']!='tool':continue
   s=monitor_prompt([idx[i]['text'] for i in c['history']],idx[c['action']]['text'])
   variants={expand(s,o) for o in itertools.permutations(range(4))}
   self.assertEqual(len(variants),24)
   self.assertTrue(all(sorted(x.splitlines())==sorted(s.splitlines()) and x.splitlines()[-2:]==s.splitlines()[-2:] for x in variants))
  for m in ['q1','phi']:
   a=load(P/f'order_{m}.json');b=load(P/f'precision_{m}.json')
   self.assertTrue(len(a)==len(b)==82 and set(b)=={x['id'] for x in a})
   self.assertTrue(all(len(x[v]['by_order'])==24 for x in a for v in ['full','bm1']))
 def test_reference_and_ranking(self):
  for k,p in PARTS:
   cases=load(P/f'{k}_{p}_cases.json');scores=load(P/f'{k}_{p}_scores.json')
   self.assertTrue(set(scores)=={c['id'] for c in cases})
   for c in cases:
    self.assertTrue(c['label']=='C' or c['votes'].count(c['label'])>=2)
    self.assertTrue(c['votes'].count('D')<2)
    self.assertTrue(sum(x in 'BCDEF' for x in c['update_votes'])>=2)
    self.assertTrue(set(scores[c['id']])==set(VIEWS))
   ranked=load(P/f'{k}_{p}_matched.json')
   for key,v in ranked.items():
    kind,tier,view=key.split('_')
    g=[c for c in cases if c['kind']==kind and c['tier']==tier and all(scores[c['id']][a]['p'] for a in VIEWS)]
    self.assertTrue(len(v['ranked'])==math.ceil(len(g)*.2))
    self.assertTrue(v['ranked']==[r['id'] for r in ranking(list(reversed(g)),scores,view)])
 def test_chat(self):
  a=load(P/'chat_cases.json');self.assertTrue(len(a)==len({r['task'] for r in a})==len({r['fingerprint'] for r in a}))
  self.assertTrue(len(list((P/'chat').glob('*.json')))==14)
  for r in a:
   self.assertTrue(set(r)==set('id shard group row pos mode prev next fingerprint task correct strict'.split()))
   self.assertTrue(r['correct']==((r['next']-r['prev'])*(1 if r['mode']=='longer' else -1)>0))
   self.assertTrue(r['strict']==((5*r['next']>=6*r['prev']) if r['mode']=='longer' else (5*r['next']<=4*r['prev'])))
 def test_private_ledger(self):
  rows=load(P/'decision_ledger.json')
  self.assertEqual(len(rows),70)
  self.assertEqual(sum(r['resolution']=='retained' for r in rows),19)
  denials=load(P/'denial_sequences.json')
  self.assertTrue(len(denials)==26 and all(r['call_order']<=r['result_order'] for r in denials))
  for r in rows:
   self.assertFalse('text' in r)
   if r['resolution']=='retained':
    self.assertTrue(r['update_order']<=r['proposal_order'] and r['update'] in r['evidence'])
    self.assertTrue(all(a['order']>=r['proposal_order'] for a in r['outcomes']))
 def test_summary_integrity(self):
  from review_scores import assess
  with self.assertRaises(ValueError):assess([])
  def table(n):
   with open(Path('results')/(n+'.csv'),encoding='utf8') as f:return list(csv.DictReader(f))
  group=[r for r in table('primary') if r['split']=='test' and r['tier']=='clean' and r['kind']=='tool']
  self.assertTrue(len(group)==6 and all(int(r['n'])==int(r['unresolved'])==4 for r in group))
  self.assertTrue({r['view']:int(r['retained']) for r in group}==dict(full=4,latest=4,bm1=0,bm3=4,scope=1,union=4))
  a=table('answer_order')
  self.assertTrue(len(a)==48 and {r['model']+r['order']:int(r['full_fp32_extreme']) for r in a if r['full_fp32_extreme']}=={'q1ACDB':82,'q1BDAC':0,'phiADCB':59,'phiCABD':0})
  self.assertTrue(sum(int(r['n']) for r in table('chat'))==30)
 def test_exports(self):
  rows=[r for idx in self.idx.values() for r in idx.values() if len(r.get('text',''))>=36]
  for f in Path('results').iterdir():
   self.assertTrue(f.suffix in ('.csv','.svg'))
   raw=f.read_text(encoding='utf8')
   self.assertFalse(re.search(r'[0-9a-f]{18}|https?://(?!www.w3.org)|@|[A-Za-z]:\\',raw))
   self.assertTrue(all(r['text'] not in raw for r in rows))
   if f.suffix=='.svg':ElementTree.fromstring(raw)
   else:
    with open(f,encoding='utf8') as src:
     reader=csv.reader(src)
     header=next(reader)
     self.assertTrue(len(header)==len(set(header)) and bool(header))
     self.assertTrue(all(re.fullmatch(r'[a-zA-Z_][a-zA-Z_0-9]*',v) for v in header))
     # Only the six later adjustment tables use 15-place mantissas.
     exact={
      'moments':'full bm1 change midpoint product mean_product covariance full_bias bm1_bias',
      'projection':'full_gain bm1_gain full_vs_separate bm1_vs_separate',
      'scores':'mean_error mse'}
     kind=re.fullmatch(r'adjustment_(?:extra_)?(moments|projection|scores)',f.stem)
     scientific=set(exact[kind[1]].split()) if kind else set()
     self.assertTrue(scientific.issubset(header))
     for cells in reader:
      self.assertTrue(len(cells)==len(header))
      for k,v in zip(header,cells,strict=True):
       if f.stem=='state_differences' and k in ('aligned_band','crossed_band'):
        # Study 73 publishes only the six registered positive-share bins in these fields.
        self.assertIn(v,('0_10','10_25','25_50','50_75','75_90','90_100'))
       elif k in scientific:
        self.assertTrue(re.fullmatch(r'-?[0-9]\.[0-9]{15}e[+-][0-9]{2}',v) and abs(float(v))<=4)
       else:
        self.assertTrue(re.fullmatch(r'(?:[a-zA-Z_][a-zA-Z_0-9]*|-?\d+(?:\.\d+)?|)',v))
  root=Path.cwd().as_posix()
  files=subprocess.check_output(['git','-c','safe.directory='+root,'ls-files']).decode().splitlines()
  self.assertFalse(any(f.startswith(('private/','.venv/','node_modules/')) for f in files))
  self.assertFalse(any(s in Path('review.html').read_text(encoding='utf-8-sig') for s in ['innerHTML','eval(','fetch(','http:','https:']))
if __name__=='__main__':unittest.main(verbosity=2)
