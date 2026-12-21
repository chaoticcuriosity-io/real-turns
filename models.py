"""Fetch published non-executable weights only, verify hashes. No auth."""
import os,hashlib,json,sys
from sources import P, get, save
os.environ.update(HF_HUB_DISABLE_XET='1',HF_HUB_DISABLE_TELEMETRY='1',HF_HUB_DISABLE_IMPLICIT_TOKEN='1',HF_HUB_DOWNLOAD_TIMEOUT='180')
MODELS={'q7':('Qwen/Qwen2.5-7B-Instruct','a09a35458c702b33eeacc393d103063234e8bc28'),
 'm7':('mistralai/Mistral-7B-Instruct-v0.3','c170c708c41dac9275d15a8fff4eca08d52bab71'),
 'q1':('Qwen/Qwen2.5-1.5B-Instruct','989aa7980e4cf806f80c7fef2b1adb7bc71aa306')}
allow=['config.json','generation_config.json','model*.safetensors','model.safetensors.index.json','merges.txt','vocab.json','LICENSE','tokenizer.json','tokenizer_config.json','special_tokens_map.json']
def path(k):
 name,rev=MODELS[k]
 cached=__import__('pathlib').Path.home()/'.cache/huggingface/hub'/('models--'+name.replace('/','--'))/'snapshots'/rev
 return cached if k=='q1' and (cached/'model.safetensors').exists() else P/k
def fetch(k):
 from huggingface_hub import snapshot_download
 from fnmatch import fnmatch
 name,rev=MODELS[k]
 info=json.loads(get('https://huggingface.co/api/models/'+name+'/revision/'+rev+'?blobs=true'))
 if info['sha']!=rev or info['cardData']['license']!='apache-2.0':raise ValueError('Review terms')
 if path(k)==P/k:snapshot_download(name,revision=rev,local_dir=P/k,token=False,allow_patterns=allow,max_workers=2)
 digests={}
 for f in info['siblings']:
  n=f['rfilename']
  if not any(fnmatch(n,x) for x in allow) or n=='LICENSE' and not (path(k)/n).exists():continue
  with open(path(k)/n,'rb') as infile:
   if 'lfs' in f:
    dig=hashlib.file_digest(infile,'sha256').hexdigest();expected=f['lfs']['sha256']
   else:
    dig=hashlib.sha1(b'blob %d\0'%f['size']+infile.read()).hexdigest();expected=f['blobId']
   if dig!=expected:raise ValueError('Bad model file integrity')
   digests[n]=dig
 save(P/(k+'_verified.json'),digests);print(k,rev,len(digests),'checked')
if __name__=='__main__':
 for k in sys.argv[1:]:fetch(k)
