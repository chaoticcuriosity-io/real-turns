"""One-command reproduction. Only public downloads, pinned local checkpoints and offline review."""
import subprocess,sys,os,shutil
from pathlib import Path
from sources import P,load
PY=sys.executable
def run(*args):
 program=list(args) if args[0]=='node' else [PY,'-u',*args]
 name='-'.join(args)
 log=P/(name+'.log')
 print('Stage',name,flush=True)
 with log.open('w',encoding='utf8') as f:
  a=subprocess.run(program,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,env={**os.environ,'PYTHONUTF8':'1','PYTHONHASHSEED':'0'})
 if a.returncode:raise SystemExit('Stopped at '+name+'. Inspect its local private log. Do not paste transcript data.')
def phase(k,p):
 for m in ['q7','m7']:run('screen.py',k,m,p)
 run('spark.py',k,p)
 run('units.py','prep',k,p)
 for m in ['q7','m7']:run('units.py','annotate',k,p,m)
 run('spark.py',k,p,'review')
 run('units.py','finish',k,p)
 run('monitor.py',k,p)
def compute():
 # Fresh replication retains the existing frozen plan and regenerates its private split.
 run('sources.py')
 run('sources.py','pi','smoke');run('events.py','pi','smoke')
 run('sources.py','pi');run('events.py','pi');run('split.py','pi')
 run('models.py','q1','q7','m7')
 phase('pi','dev');run('design.py');run('freeze.py')
 phase('pi','test')
 run('sources.py','tc');run('events.py','tc');run('split.py','tc')
 run('audit_sources.py')
 if load(P/'overlap.json')['excluded']:raise SystemExit('Investigate overlap before proceeding.')
 phase('tc','external')
 run('wildchat.py','smoke');run('wildchat.py')
 run('supplement.py');run('supplement.py','attribute')
 run('phi.py');run('supplement.py','phi')
 for m in ['q1','phi']:
  run('order.py',m);run('precision.py',m)
def assemble():
 run('freeze.py');run('audit_sources.py');run('tables.py');run('ledger.py');run('figures.py');run('viewer.py')
 run('review_validation.py');run('test_study.py');run('node','viewer.test.cjs')
 print('Verified. Open REPORT.md and private/review.html. No human review was recorded.')
if __name__=='__main__':
 if Path.cwd()!=Path(__file__).resolve().parent:raise SystemExit('Run from real-turns.')
 if sys.argv[1:]==['--compute']:compute()
 elif sys.argv[1:]!=['--offline']:raise SystemExit('Choose --offline for saved results, or --compute to fetch and resume local inference.')
 assemble()
