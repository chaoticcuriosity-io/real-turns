"""Batched, offline single-token choice probabilities with content-addressed resume."""
import os,sys,time,json,math
from models import path,MODELS
from sources import uid,load,save,P
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',HF_HUB_DISABLE_PROGRESS_BARS='1')
class Engine:
 def __init__(self,k):
  import torch
  from transformers import AutoTokenizer,AutoModelForCausalLM
  assert (P/(k+'_verified.json')).exists()
  torch.manual_seed(2106)
  torch.set_num_threads(3)
  self.k=k;self.torch=torch;self.token=AutoTokenizer.from_pretrained(path(k),local_files_only=True,trust_remote_code=False)
  self.token.padding_side='left'
  if self.token.pad_token_id is None:self.token.pad_token=self.token.eos_token
  self.model=AutoModelForCausalLM.from_pretrained(path(k),dtype=torch.bfloat16,attn_implementation='sdpa',device_map={'':'cuda:0'},local_files_only=True,trust_remote_code=False,use_safetensors=True).eval()
  self.letters={}
  for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
   v=self.token.encode((' ' if k=='m7' else '')+c,add_special_tokens=False)
   if len(v)>1 and k=='m7':v=self.token.encode(c,add_special_tokens=False)
   assert len(v)==1
   self.letters[c]=v[0]
  print('ready',k,'BF16 GPU MiB',torch.cuda.memory_allocated()//2**20,flush=True)
 def encode(self,prompt):
  return self.token.apply_chat_template([{'role':'user','content':prompt}],tokenize=True,add_generation_prompt=True,return_dict=False)
 def run(self,jobs,file,budget=3072):
  # Each request is (opaque key, prompt, allowed answer letters). Never save prompts to logs.
  t=self.torch;cache=load(file) if file.exists() else {}
  new=[];output={};start=time.perf_counter();n=0;count=0
  for key,prompt,letters in jobs:
   keyhash=uid('v1',MODELS[self.k],prompt,letters,budget)
   if key in cache and cache[key]['hash']==keyhash:
    output[key]=cache[key];continue
   ids=self.encode(prompt)
   if len(ids)>budget:
    output[key]=cache[key]=dict(hash=keyhash,tokens=len(ids),choice='?',p={},abstain='over_budget')
    continue
   new.append((len(ids),key,ids,letters,keyhash))
  new.sort(key=lambda r:(r[0],r[1]))
  pos=0
  while pos<len(new):
   end=pos+1
   while end<len(new) and (end-pos+1)*new[end][0]<=2304 and end-pos<10:end+=1
   batch=new[pos:end];mx=batch[-1][0];b=len(batch)
   with t.inference_mode():
    inp=t.full((b,mx),self.token.pad_token_id,dtype=t.long,device='cuda')
    mask=t.zeros_like(inp)
    for i,(l,key,ids,letters,h) in enumerate(batch):
     inp[i,-l:]=t.tensor(ids,device='cuda');mask[i,-l:]=1
    scores=self.model(input_ids=inp,attention_mask=mask,position_ids=(mask.cumsum(-1)-1).clamp(min=0),use_cache=False,logits_to_keep=1).logits[:,-1].float().cpu()
    for i,(l,key,ids,letters,h) in enumerate(batch):
     z=scores[i,[self.letters[a] for a in letters]]
     p=dict(zip(letters,z.softmax(0).tolist()))
     if not all(map(math.isfinite,p.values())):raise ArithmeticError('Invalid logits')
     winner=max(p,key=p.get);tie=sum(v==p[winner] for v in p.values())>1
     rec=dict(hash=h,tokens=l,choice='?' if tie else winner,p=p,abstain='tie' if tie else '',mass=float(t.exp(z.logsumexp(0)-scores[i].logsumexp(0))))
     cache[key]=output[key]=rec;n+=l;count+=1
   pos=end
   if pos//32!=(pos-b)//32 or pos==len(new):
    save(file,cache)
    print(file.name,pos,len(new),'tokens/s',round(n/(time.perf_counter()-start)),'peak MiB',t.cuda.max_memory_allocated()//2**20,flush=True)
  save(file,cache)
  return output

