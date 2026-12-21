import io,urllib.request,time
from sources import *
class Remote(io.RawIOBase):
 """Read exact byte ranges from the pinned file, without caching a shard."""
 def __init__(self,f):
  self.f=f;self.pos=0;self.total=0
 def readable(self):return True
 def seekable(self):return True
 def seek(self,n,w=0):
  self.pos=[0,self.pos,self.f['size']][w]+n
  if not 0<=self.pos<=self.f['size']:raise ValueError('range')
  return self.pos
 def tell(self):return self.pos
 def read(self,n=-1):
  if n<0:n=self.f['size']-self.pos
  n=min(n,self.f['size']-self.pos)
  if n<=0:return b''
  a=self.pos;b=a+n-1
  for t in range(4):
   try:
    with urllib.request.urlopen(urllib.request.Request(self.f['url'],headers={'Range':f'bytes={a}-{b}'}),timeout=90) as r:
     if r.status!=206 or r.headers.get('Content-Range')!=f"bytes {a}-{b}/{self.f['size']}":raise ValueError('unverified range')
     x=r.read(n)
     if len(x)!=n:raise ValueError('short')
    break
   except Exception:
    if t==3:raise RuntimeError('Range request failed') from None
    time.sleep(2**t)
  self.pos+=n;self.total+=n
  return x
if __name__=='__main__':
 import pyarrow.parquet as pq
 f=next(iter(load(P/'wc_files.json').values()))
 r=Remote(f);pf=pq.ParquetFile(r,pre_buffer=False)
 print(pf.num_row_groups,pf.metadata.num_rows,r.total)
 for i in range(pf.metadata.num_columns):
  c=pf.metadata.row_group(0).column(i)
  if c.path_in_schema.endswith(('role','content','redacted','toxic')):print(c.path_in_schema,c.total_compressed_size)
 print([pf.metadata.row_group(i).num_rows for i in range(min(10,pf.num_row_groups))])
