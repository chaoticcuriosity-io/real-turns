"""Separate exploratory reader. No custom Hub code, only built-in Transformers."""
import models
from sources import P,save,get,json,hashlib,sys
name='microsoft/Phi-3.5-mini-instruct'
rev='2fe192450127e6a83f7441aef6e3ca586c338b77'
models.MODELS['phi']=(name,rev)
def fetch():
 from huggingface_hub import snapshot_download
 from fnmatch import fnmatch
 info=json.loads(get('https://huggingface.co/api/models/'+name+'/revision/'+rev+'?blobs=true'))
 if info['sha']!=rev or info['cardData']['license']!='mit':raise ValueError('Terms changed')
 include=models.allow+['added_tokens.json']
 snapshot_download(name,revision=rev,local_dir=P/'phi',token=False,allow_patterns=include,max_workers=2)
 digests={}
 for f in info['siblings']:
  n=f['rfilename']
  if not any(fnmatch(n,x) for x in include):continue
  with open(P/'phi'/n,'rb') as src:
   if 'lfs' in f:d=hashlib.file_digest(src,'sha256').hexdigest();expected=f['lfs']['sha256']
   else:d=hashlib.sha1(b'blob %d\0'%f['size']+src.read()).hexdigest();expected=f['blobId']
   if d!=expected:raise ValueError('file mismatch')
   digests[n]=d
 save(P/'phi_verified.json',digests)
 print(name,rev,len(digests),'verified')
def engine():
 from infer import Engine
 return Engine('phi')
if __name__=='__main__':fetch()
