"""Layout, links and public result readers for the Real Turns papers."""
import csv
from pathlib import Path
from xml.sax.saxutils import escape

import reportlab
from reportlab.pdfbase.pdfdoc import XMP
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parent
R = ROOT/"results"
SITE = "https://chaoticcuriosity-io.github.io/real-turns/"
GH = "https://github.com/chaoticcuriosity-io/real-turns"
VERSION = "0.3.0"
REVISION = "v"+VERSION
DATE = "23 December 2026"
TITLE = "Who changed the scope?"
SUBTITLE = "Evidence selection and answer-order sensitivity in pre-action monitors"
W,H = A4
L = 51
BODY = W-2*L
INK="#122C37"
MUTE="#435D66"
TEAL="#00695B"
RUST="#A14423"
LINE="#C2D0CF"
PALE="#EAF4F0"
GREY="#F4F6F5"
WHITE="#FFFFFF"

for role,name in [("Sans","Vera.ttf"),("Bold","VeraBd.ttf"),("Italic","VeraIt.ttf")]:
    pdfmetrics.registerFont(TTFont(role,str(Path(reportlab.__file__).parent/"fonts"/name)))
pdfmetrics.registerFontFamily("Sans",normal="Sans",bold="Bold",italic="Italic",boldItalic="Bold")


def data(name,**kw):
    with (R/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return [r for r in csv.DictReader(f) if all(r[k]==str(v) for k,v in kw.items())]


def one(name,**kw):
    z=data(name,**kw)
    if len(z)!=1:
        raise ValueError((name,kw,len(z)))
    return z[0]


def pct(v):
    return f"{100*float(v):.1f}"


def project(k):
    return {"mono":"Mono","excel":"Excel","pilot":"Extensions","pi":"Extensions"}[k]


def reader(m):
    return {"q1":"Qwen 1.5B","phi":"Phi Mini","q7":"Qwen 7B","m7":"Mistral 7B",
        "q32":"Qwen 32B","ll70":"Llama 70B","constant":"Always A","grammar":"Literal rule"}[m]


def ext(file):
    return GH+"/blob/"+REVISION+"/"+file


def font_notice(_document):
    """Include the required notices in the PDF itself, including for offline distribution."""
    file=Path(reportlab.__file__).parent/"fonts"/"bitstream-vera-license.txt"
    notice=file.read_text(encoding="ascii").split("Copyright FAQ")[0].strip()
    assert "Copyright (c) 2003 by Bitstream, Inc." in notice and "THE FONT SOFTWARE" in notice
    return ("""<x:xmpmeta xmlns:x="adobe:ns:meta/">
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
 <rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/">
  <dc:rights><rdf:Alt><rdf:li xml:lang="x-default">Embedded fonts only. """+
        escape(notice)+"""</rdf:li></rdf:Alt></dc:rights>
 </rdf:Description>
</rdf:RDF></x:xmpmeta>""").encode("utf8")


class Paper:
    def __init__(self,path):
        self.c=Canvas(str(path),pagesize=A4,invariant=1,pageCompression=1,lang="en")
        self.c._doc.Catalog.Metadata=XMP(creator=font_notice)
        self.c.setTitle(TITLE+" "+SUBTITLE)
        self.c.setSubject("A working paper on evidence selection and the reliability of action monitoring")
        self.c.setAuthor("Real Turns project")
        self.c.setCreator("Real Turns project | public aggregate builder")
        self.c.setKeywords("AI safety, oversight, evaluation, instruction changes, monitoring, reproducibility")
        self.page=0
        self.y=0

    def text(self,x,y,s,size=9,font="Sans",color=INK,align="left",width=None,url=None):
        c=self.c
        s=str(s)
        length=pdfmetrics.stringWidth(s,font,size)
        if width and length>width+.4:
            raise ValueError((self.page,"string overflow",s,round(length,1),width))
        x0=x-({"left":0,"center":.5,"right":1}[align])*length
        if x0<L-2 or x0+length>W-L+2:
            raise ValueError((self.page,"margin overflow",s,x0,length))
        c.setFillColor(HexColor(color))
        c.setFont(font,size)
        c.drawString(x0,y,s)
        if url:
            c.linkURL(url,(x0,y-size*.22,x0+length,y+size*.88),relative=0,thickness=0)

    def line(self,x,y,x2,y2,color=LINE,width=.5):
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(width)
        self.c.line(x,y,x2,y2)

    def rect(self,x,y,width,height,color):
        self.c.setFillColor(HexColor(color))
        self.c.rect(x,y,width,height,stroke=0,fill=1)

    def start(self,title,group):
        self.page+=1
        self.c.bookmarkPage("page"+str(self.page))
        level=0 if self.page in (1,self.sections.get("guide"),self.sections.get("large_models"),
                                  self.sections.get("branch_check"),self.sections.get("chat")) else 1
        labels={"large_models":"A. Readers and evidence","branch_check":"B. Observable histories",
                "chat":"C. Chat corrections"}
        for key,label in labels.items():
            if self.page==self.sections.get(key):
                self.c.addOutlineEntry(label,"page"+str(self.page),level=0,closed=True)
                level=1
        self.c.addOutlineEntry(title,"page"+str(self.page),level=level)
        self.text(L,H-36,"REAL TURNS",9,"Bold",TEAL,url=SITE)
        self.text(L+78,H-36,"/   TECHNICAL AI SAFETY",8,"Sans",MUTE)
        self.text(W-L,H-36,group.upper(),8,"Bold",MUTE,"right")
        self.line(L,H-46,W-L,H-46)
        self.y=H-71
        if self.page>1:
            self.text(L,self.y-6,title,23,"Times-Bold",INK,width=BODY)
            self.y-=28

    def end(self):
        if self.y<57:
            raise ValueError(("page content too low",self.page,round(self.y,1)))
        print("page",self.page,"bottom",round(self.y,1))
        self.line(L,46,W-L,46)
        edition=REVISION if REVISION.startswith("v") else "Draft using "+REVISION
        self.text(L,30,"Real Turns project   /   Working paper   /   "+edition,8,"Sans",MUTE,url=GH+"/tree/"+REVISION)
        if "guide" in self.sections:
            codes=getattr(self,"study_pages",{}).get(self.page,[])
            if codes:
                self.text(L+245,30,"Study register",8,"Sans",MUTE)
                for pos,code in enumerate(codes):
                    self.text(L+306+pos*29,30,code,8.4,"Bold",TEAL,url=SITE+"studies.html#study-"+code)
            self.text(W-L-35,30,"Contents",8,"Bold",TEAL,"right")
            self.c.linkRect("Contents","page"+str(self.sections["guide"]),(W-L-92,25,W-L-30,40),thickness=0)
        self.text(W-L,30,str(self.page).zfill(2),9,"Bold",TEAL,"right")
        self.c.showPage()

    def para(self,s,*,size=11.25,leading=14.8,gap=8.5,font="Times-Roman",color=INK,x=None,width=BODY):
        x=L if x is None else x
        style=ParagraphStyle("body",fontName=font,fontSize=size,leading=leading,
            textColor=HexColor(color),splitLongWords=0,allowWidows=0,allowOrphans=0)
        block=Paragraph(s,style)
        _,h=block.wrap(width,1000)
        block.drawOn(self.c,x,self.y-h)
        self.y-=h+gap

    def h(self,s):
        self.y-=6
        self.text(L,self.y-9,s,12,"Bold",TEAL,width=BODY)
        self.y-=19

    def label(self,s):
        self.text(L,self.y-8,s.upper(),8.5,"Bold",TEAL,width=BODY)
        self.y-=18

    def caption(self,s):
        self.para(s,size=8.5,leading=12,gap=12,font="Sans",color=MUTE)

    def box(self,s):
        style=ParagraphStyle("call",fontName="Sans",fontSize=9.55,leading=14,textColor=HexColor(INK))
        block=Paragraph(s,style)
        _,h=block.wrap(BODY-27,1000)
        self.rect(L,self.y-h-21,BODY,h+21,PALE)
        self.rect(L,self.y-h-21,2.5,h+21,TEAL)
        block.drawOn(self.c,L+14,self.y-h-10)
        self.y-=h+33

    def table(self,columns,rows,widths,left=1,height=21,size=9):
        widths=[BODY*v/sum(widths) for v in widths]
        if any(len(r)!=len(widths) for r in [columns,*rows]):
            raise ValueError("Column count")
        top=self.y-2
        self.rect(L,top-height,BODY,height,INK)
        for i,row in enumerate([columns,*rows]):
            if i and i%2==0:
                self.rect(L,top-(i+1)*height,BODY,height,GREY)
            x=L
            for j,(s,width) in enumerate(zip(row,widths)):
                font="Bold" if i==0 else "Sans"
                fs=size-.6 if i==0 else size
                self.text(x+6 if j<left else x+width-6,top-(i+.5)*height-fs*.33,s,
                          fs,font,WHITE if not i else INK,"left" if j<left else "right",width-12)
                x+=width
        bottom=top-(len(rows)+1)*height
        self.line(L,bottom,W-L,bottom)
        self.y=bottom-9

    def sources(self,items):
        x=L
        for label,file in items:
            size=8.4
            w=pdfmetrics.stringWidth(label,"Bold",size)
            if x+w>W-L:
                self.y-=15
                x=L
            self.text(x,self.y-6,label,size,"Bold",TEAL,url=file if file.startswith("https:") else ext(file))
            self.line(x,self.y-8,x+w,self.y-8,TEAL,.4)
            x+=w+18
        self.y-=22

    def close(self):
        self.c.save()
