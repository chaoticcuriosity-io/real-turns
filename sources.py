"""Anonymous, revision- and content-checked public data intake. No Hub credentials."""
import concurrent.futures as cf, hashlib, json, os, sys, time, urllib.request, urllib.parse
from pathlib import Path
P=Path("private")
P.mkdir(exist_ok=True)
S={
 'pi':('thomasmustier/pi-extensions-sessions','d72eff68eac647517921989b250bb0b9475e2968','mit'),
 'tc':('trace-commons/agent-traces','112ebd4d03ce852b00e935d523107c3d0c9a65bf','cc-by-4.0'),
 'wc':('allenai/WildChat-1M','f12f35c1a0a6084770f68fa40a6167d36b1984e1','odc-by')}
def uid(*args):return hashlib.sha256(json.dumps(args,sort_keys=True).encode()).hexdigest()[:18]
def save(p,obj):
 p=Path(p);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=1),encoding='utf8');tmp.replace(p)
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def get(url,headers=None):
 for t in range(5):
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers=headers or {}),timeout=75) as h:
    return h.read()
  except Exception as e:
   if t==4:raise RuntimeError('HTTP failure '+str(getattr(e,'code',type(e).__name__))) from None
   time.sleep(2**t)
def check(k):
 d,rev,lic=S[k];api='https://huggingface.co/api/datasets/'+d
 a=json.loads(get(api+'?blobs=true'))
 if (a['sha'],a['cardData']['license'])!=(rev,lic) or a.get('gated') or a.get('disabled'):raise ValueError('Review new revision or terms before use')
 notices=json.loads(get(api+'/discussions?status=open'))
 ids=sorted(i['num'] for i in notices['discussions'])
 if ids!={'pi':[1],'tc':[5,38,39,40,44,45,46,47,48,49],'wc':[1,4,5]}[k]:raise ValueError('Recheck community notices')
 files={}
 for f in a['siblings']:
  n=f['rfilename']
  if not f['size'] or n=='manifest.jsonl':continue
  if not (k=='pi' and n.endswith('.jsonl') or k=='tc' and n.startswith('sessions/') and n.endswith(('.jsonl','.json')) or k=='wc' and n.endswith('.parquet')):continue
  files[uid(k,n)]=dict(url='https://huggingface.co/datasets/'+d+'/resolve/'+rev+'/'+urllib.parse.quote(n),size=f['size'],digest=f.get('lfs',{}).get('sha256',f['blobId']))
 if len(files)!={'pi':132,'tc':30,'wc':14}[k]:raise ValueError('Recheck inventory')
 save(P/(k+'_files.json'),files)
 print(k,rev,lic,len(files),sum(x['size'] for x in files.values()),'open notices',ids,flush=True)
 return files
def valid(data,f):
 h=hashlib.sha256(data) if len(f['digest'])==64 else hashlib.sha1(b'blob %d\0'%len(data)+data)
 return len(data)==f['size'] and h.hexdigest()==f['digest']
def fetch(k,smoke=False):
 if k=='wc':raise ValueError('Use projected sampler')
 if k=='tc':
  from freeze import verify
  verify()
 files=check(k);root=P/k;root.mkdir(exist_ok=True)
 def one(i):
  f=files[i];p=root/i
  if p.exists() and valid(p.read_bytes(),f):return
  data=get(f['url'])
  if not valid(data,f):raise ValueError('File integrity failure')
  tmp=p.with_suffix('.part');tmp.write_bytes(data);tmp.replace(p)
 t=time.perf_counter()
 with cf.ThreadPoolExecutor(4) as pool:
  list(pool.map(one,sorted(files)[:5 if smoke else None]))
 print('verified',k,'seconds',round(time.perf_counter()-t,2))
if __name__=='__main__':
 if len(sys.argv)==1:
  for k in S:check(k)
 else:fetch(sys.argv[1],'smoke' in sys.argv)

