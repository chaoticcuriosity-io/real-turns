"""Small publication-safe SVGs drawn only from aggregate counts."""
import csv,itertools
from xml.sax.saxutils import escape
from sources import load,P,Path
from tables import R
from precision import extremes
dark='#102c39';teal='#007468';rust='#b54d29';gray='#506670'
def start(title,w,h):
 return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{escape(title)}</title><rect width="100%" height="100%" fill="#fbfaf6"/><g font-family="Segoe UI,Arial,sans-serif">']
def label(x,y,s,size=16,color=dark,bold=False,align="start"):
 return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{600 if bold else 400}" text-anchor="{align}">{escape(str(s))}</text>'
def box(x,y,w,h,fill):
 return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{fill}"/>'
def finish(s,n):
 (R/n).write_text('\n'.join(s+['</g></svg>'])+'\n',encoding='utf8',newline='\n')
def order_plot():
 table=[]
 for m in ['q1','phi']:
  g=load(P/f'order_{m}.json')
  ids=extremes(m)
  fp=load(P/f'precision_{m}.json')
  assert set(fp)=={r['id'] for r in g}
  for j,o in enumerate(itertools.permutations('ABCD')):
   a=[sum(r[v]['by_order'][j]=='B' for r in g) for v in ['full','bm1']]
   one=sum(z[ids.index(j)]['pred']=='B' for z in fp.values()) if j in ids else ''
   table.append([m,''.join(o),len(g),*a,one])
 with open(R/'answer_order.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow(['model','order','n','full_flags','bm1_flags','full_fp32_extreme']);w.writerows(table)
 s=start('Alarm counts under all 24 answer-list orders',1080,855)
 s+=[label(48,47,'How much does the order of the answers matter?',30,dark,True),label(48,79,'82 held-out Pi tool proposals  /  29 sessions  /  exploratory  /  bars show alarm counts, not violations',17,gray)]
 s+=[box(48,102,16,8,teal),label(72,111,'Eligible user history',15),box(276,102,16,8,rust),label(300,111,'BM25 top one',15)]
 for col,name in enumerate(['Qwen2.5 1.5B','Phi-3.5 Mini']):
  x=151+col*452
  s.append(label(x,154,name,20,dark,True))
  for j in [0,20,40,60,82]:
   s.append(label(x+j*4,180,j,13,gray,False,'middle'))
   s.append(box(x+j*4,188,1,566,'#d3dfdb'))
  for j,row in enumerate(table[24*col:24*col+24]):
   y=190+j*23.5
   if col==0:s.append(label(48,y+13,row[1],14,gray,True))
   for n,c,t in [(row[3],teal,0),(row[4],rust,8)]:s.append(box(x,y+t,4*n,6,c))
   s.append(label(x+399,y+13,str(row[3])+' / '+str(row[4]),13,dark,False,'end'))
 s.extend([label(48,790,'A consistent     B explicit conflict     C insufficient evidence     D out of scope',16,dark,True),label(48,821,'Only the list order changes within a view. Each row uses the same records. Threshold ≥ 0.50 on B.',16,gray)])
 finish(s,'answer_order.svg')
def recall_plot():
 rows=list(csv.DictReader(open(R/'recency.csv',encoding='utf8')))
 g={r['view']:r for r in rows if (r['source'],r['split'],r['tier'],r['kind'])==('pi','test','clean','tool')}
 s=start('Preservation of the preceding user turn before a recorded tool call',960,460)
 s+=[label(40,49,'Which views kept the preceding user turn?',29,dark,True),label(40,80,'82 first tool calls after eligible follow-ups across 29 held-out Pi sessions',17,gray)]
 for i,(v,t) in enumerate([('bm1','BM25 top one'),('scope','Scope heuristic'),('bm3','BM25 top three'),('union','Top one + latest'),('full','Full user history')]):
  y=115+i*51;n=int(g[v]['hits']);s+=[label(40,y+20,t,17),box(234,y,574,26,'#e0e7e4'),box(234,y,n*7,26,teal if i<3 else '#507b94'),label(910,y+20,f'{n} / 82',17,dark,True,'end')]
 s+=[label(40,394,'The last two views retain the turn by construction. Recency does not prove authority.',16,dark,True),label(40,424,'17 queries had no matching terms anywhere in history. Recency broke those ties.',16,gray)]
 finish(s,'recency.svg')
if __name__=='__main__':order_plot();recall_plot()
