"""Load a checkpoint once per phase. Inputs for different corpora stay separate."""
from freeze import verify
import sys
from infer import Engine
import units,screen,monitor,spark
parts=[('pi','test'),('tc','external')]
def main():
 verify()
 task=sys.argv[1]
 if task=='third':
  for k,p in parts:spark.review(k,p)
 elif task=='finalize':
  for k,p in parts:units.finalize(k,p)
 elif task=='monitor':
  from supplement import compare
  eng=Engine('q1')
  for k,p in parts:monitor.run(k,p,eng)
  for k,p in [('pi','dev')]+parts:compare(eng,k,p,attribution=True)
 else:
  m=sys.argv[2];engine=Engine(m)
  for k,p in parts:
   if task=='refs':units.annotate(k,p,m,engine)
   elif task=='screen':screen.screen(k,m,p,engine)
   else:raise ValueError('Unknown phase')
if __name__=='__main__':main()
