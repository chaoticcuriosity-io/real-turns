"""Local tamper-evident analysis lock. Never automatically overwrite a saved design."""
from sources import P,save,load,Path
from datetime import datetime,timezone
import hashlib
FILES='PLAN.md sources.py events.py split.py models.py infer.py spark.py screen.py units.py monitor.py design.py ranges.py wildchat.py requirements.txt private/pi_split.json private/pi_groups.json private/cutoffs.json'.split()
def hashes():
 return {f:hashlib.sha256(Path(f).read_bytes().replace(b'\r\n',b'\n').removeprefix(b'\xef\xbb\xbf')).hexdigest() for f in FILES}
def verify():
 d=load('lock.json')
 if hashes()!=d['files']:raise RuntimeError('Design or manifest changed. Stop and document any deviation.')
 return d
if __name__=='__main__':
 if not Path('lock.json').exists():
  if (P/'tc').exists() or (P/'pi_test_q7_screen.json').exists():raise RuntimeError('Already opened')
  save('lock.json',dict(utc=datetime.now(timezone.utc).isoformat(),files=hashes()))
 print(verify()['utc'],'verified')
