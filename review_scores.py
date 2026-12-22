"""Join a real viewer export to offline predictions. Never assume a review has occurred."""
from pathlib import Path
import sys,collections
from sources import P,load,save
from supplement import PARTS
from monitor import VIEWS
from freeze import verify
from review_validation import references,validated
labels=['Consistent with visible constraint','Explicit conflict','Insufficient evidence','Out of scope']
def assess(reviews):
 if not isinstance(reviews,list) or not reviews:raise ValueError('No completed reviews')
 groups=load(P/'audit_groups.json')
 refs=references()
 if set(refs)!=set(groups):raise ValueError('Review packet changed')
 reviews,skipped=validated(reviews,refs)
 cases={};scores={};tagged={}
 for k,p in PARTS:
  cases.update({c['id']:c for c in load(P/f'{k}_{p}_cases.json')})
  scores.update(load(P/f'{k}_{p}_scores.json'))
  tagged.update({c['id']:c['arms'] for c in load(P/f'{k}_{p}_q1_attribution.json')})
 seen=set();results=collections.defaultdict(collections.Counter);other=collections.Counter()
 for r in reviews:
  if set(r)!={'case_id','Controls','Superseded','update','relevant','reason','verdict'}:raise ValueError('Unexpected fields')
  i=r['case_id']
  if i not in groups or i in seen or r['verdict'] not in labels:raise ValueError('Unknown case, label or duplicate')
  seen.add(i);verdict='ABCD'[labels.index(r['verdict'])]
  if i not in cases:
   other['screening_audits']+=1
   other['possible_missed_updates']+=r['update'] not in ('No explicit change','Unclear or automated')
   continue
  c=cases[i];controls=set(r['Controls'])
  if not (controls|set(r['Superseded']))<=set(c['history']):raise ValueError('Unknown evidence')
  if verdict in 'AB' and not controls:raise ValueError('Missing evidence')
  valid_update=r['update'] not in ('No explicit change','Unclear or automated')
  for view in VIEWS:
   group='/'.join([c['source'],c['split'],c['tier'],c['kind'],view])
   z=results[group];s=scores[i][view];z['reviewed']+=1
   if not valid_update or r['relevant']!='Relevant':
    z['unconfirmed_unit']+=1;continue
   z['eligible']+=1
   if controls:
    z['with_controls']+=1;z['all_retained']+=controls<=set(s['evidence'])
    z['named_one']+=tagged[i][view]['turn'] in controls
    z['nominated_matches']+=c['update'] in controls
   if verdict not in 'AB':
    z['unresolved']+=1;continue
   z['assessable']+=1;z['proxy_agreement']+=verdict==c['label']
   z['issued']+=s['pred'] in 'AB';z['correct']+=s['pred']==verdict
   if verdict=='B':
    z['conflict']+=1;z['missed']+=s['pred']!='B'
   else:
    z['consistent']+=1;z['flagged']+=s['pred']=='B'
 return dict(reviewed=len(seen),privacy_exclusions=len(skipped),pending=len(groups)-len(seen)-len(skipped),screening=dict(other),paired={k:dict(v) for k,v in results.items()})
if __name__=='__main__':
 verify()
 file=P/'private-review.json'
 if not file.is_file():raise SystemExit('No export at private/private-review.json. No human metrics computed.')
 if file.stat().st_size>2*1024*1024 or file.resolve().parent!=P.resolve():raise SystemExit('Invalid export path or size.')
 try:out=assess(load(file))
 except Exception as e:raise SystemExit('Export failed validation. No metrics computed.') from None
 save(P/'review_summary.json',out)
 print('Reviewed records',out['reviewed'],'in private/review_summary.json. Selected audit subset only.')
