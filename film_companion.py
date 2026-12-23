"""Produce the illustrated transcript and discussion guide from published film frames."""
from io import BytesIO
from itertools import groupby
import json
from xml.sax.saxutils import escape

import av
from PIL import Image
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfdoc import XMP
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from film_text import DATA,FPS,ROOT,SITE,ON_SCREEN,WORK,TITLE,short,references,SOURCE

PAPER="#fbfaf4"
INK="#102d35"
OCEAN="#08272e"
MUTE="#435e64"
ACCENT="#006759"
RUST="#a43f25"
LIGHT="#b7cfcb"
MINT="#64e6c0"
FIRE="#ff835e"
LINE="#c0cdc7"
W,H=A4
LEFT=40
RIGHT=W-LEFT
AREA=RIGHT-LEFT
DOCS=ROOT/"docs"
URL=SITE+"conference.html"
FRAMES={"opening":18.2,"monitor":31.6,"context":28.8,"archive":20.2,
        "branch":31.1,"flow":38.5,"labels":32.1,"external":17.5,"measure":35.6,
        "orders":23.7,"pairs":26.1,"uncertainty":16.9,"search":20.7,"ties":18.9,
        "windows":26.3,"fields":22.6,"edits":19.8,"failure":28.7,
        "quota":23.8,"lists":25.63,"restore":24.2,"proposal":21.4,"cues":31.1,"history":32.1,"absent":34.1,
        "checks":34.3,"next":22.9,"close":20.7}
FAMILIES={"Text":"dmsans-500","Strong":"dmsans-700","Heading":"sourceserif4-500",
          "Medium":"sourceserif4-600","Code":"IBMPlexMono-Medium"}

def notice(document):
    txt="".join((WORK/"fonts"/(name+"-OFL.txt")).read_text(encoding="utf8")+"\n"
                for name in ["dmsans","sourceserif4","ibmplexmono"])
    return ("""<x:xmpmeta xmlns:x="adobe:ns:meta/">
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
 <rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/">
  <dc:rights><rdf:Alt><rdf:li xml:lang="x-default">Embedded typefaces only. """+
        escape(txt)+"""</rdf:li></rdf:Alt></dc:rights>
 </rdf:Description>
</rdf:RDF></x:xmpmeta>""").encode("utf8")

def width(text,sz=12,role="Text"):
    return pdfmetrics.stringWidth(text,role,sz)

def lines(text,span,sz,role):
    rows=[]
    for word in text.split():
        if rows and width(rows[-1]+" "+word,sz,role)<=span:rows[-1]+=" "+word
        else:rows.append(word)
    if len(rows)>1 and len(rows[-1].split())==1:
        words=rows[-2].split()
        new=words[-1]+" "+rows[-1]
        if len(words)>=4 and width(new,sz,role)<=span:
            rows[-2]=" ".join(words[:-1])
            rows[-1]=new
    return rows


class Companion:
    def __init__(self,path,doc):
        for role,file in FAMILIES.items():
            pdfmetrics.registerFont(TTFont(role,str(WORK/"fonts"/(file+".ttf"))))
        self.c=Canvas(str(path),pagesize=A4,invariant=1,pageCompression=1,lang="en")
        self.c._doc.Catalog.Metadata=XMP(creator=notice)
        self.c.setTitle(TITLE+" · Illustrated transcript")
        self.c.setCreator("Real Turns project | illustrated film transcript")
        self.c.setSubject("A beginner’s guide to evaluating a monitor before action")
        self.c.setAuthor("Real Turns project")
        self.d=doc
        self.page=0
        self.total=len(doc["scenes"])+4
        self.y=0

    def rect(self,x,y,w,h,col):
        self.c.setFillColor(HexColor(col))
        self.c.rect(x,H-y-h,w,h,stroke=0,fill=1)

    def line(self,x,y,x1,y1,col=LINE,weight=.65):
        self.c.setStrokeColor(HexColor(col))
        self.c.setLineWidth(weight)
        self.c.line(x,H-y,x1,H-y1)

    def dot(self,x,y,r,col):
        self.c.setFillColor(HexColor(col))
        self.c.circle(x,H-y,r,stroke=0,fill=1)

    def link(self,x,y,w,h,target):
        box=(x,H-y-h,x+w,H-y)
        if target.startswith("https://"):
            self.c.linkURL(target,box,relative=0,thickness=0)
        else:self.c.linkRect("",target,box,relative=0,thickness=0)

    def text(self,x,y,s,sz=12,role="Text",ink=INK,side="left",maxw=None,target=None):
        span=width(s,sz,role)
        if maxw and span>maxw:
            sz*=maxw/span
            span=width(s,sz,role)
        if side=="right":x-=span
        if side=="center":x-=span*.5
        if x<25 or x+span>W-25 or y>H-21 or sz<8:
            raise ValueError(("Text bounds",self.page,s[:30],x,y,sz,span))
        self.c.setFillColor(HexColor(ink))
        self.c.setFont(role,sz)
        self.c.drawString(x,H-y,s)
        if target:self.link(x-1,y-sz,span+2,sz*1.32,target)
        return span

    def para(self,x,y,text,span,sz,lead,ink=INK,role="Text"):
        for s in lines(text,span,sz,role):
            self.text(x,y,s,sz,role,ink)
            y+=lead
        return y

    def logo(self,x,y,ink,col):
        self.line(x,y-7,x,y+7,ink,1.7)
        self.c.bezier(x,H-y-2.5,x,H-y+2,x+11,H-y-2,x+11,H-y+6)
        self.dot(x,y-7,2.4,ink)
        self.dot(x,y+7,2.4,ink)
        self.dot(x+11,y-6,2.6,col)
        self.text(x+23,y+4.4,"Real Turns",15,"Strong",ink,target=SITE)

    def start(self,key,label,category,dark=False):
        self.page+=1
        c=self.c
        c.bookmarkPage(key)
        c.addOutlineEntry(label,key,0,False)
        self.rect(0,0,W,H,OCEAN if dark else PAPER)
        self.logo(LEFT+2,36,PAPER if dark else INK,MINT if dark else ACCENT)
        self.text(RIGHT,40,category.upper(),9.3,"Code",LIGHT if dark else MUTE,"right",349)
        self.line(LEFT,57,RIGHT,57,"#426268" if dark else LINE)

    def end(self,dark=False):
        ink=LIGHT if dark else MUTE
        self.line(LEFT,H-51,RIGHT,H-51,"#426268" if dark else LINE)
        self.text(LEFT,H-28,"ILLUSTRATED TRANSCRIPT     /     DECEMBER 2026",8.6,"Code",ink)
        self.text(RIGHT-100,H-28,"Contents",9.6,"Strong",MINT if dark else ACCENT,"right",target="index")
        self.text(RIGHT,H-28,f"{self.page:02}   /   {self.total:02}",9.2,"Code",ink,"right")
        self.c.showPage()

    def code(self,x,y,size):
        q=QrCodeWidget(URL,barLevel="M").qr
        q.make()
        n=q.getModuleCount()
        unit=size/(n+8)
        self.rect(x,y,size,size,"#ffffff")
        shape=self.c.beginPath()
        for i in range(n):
            for j in range(n):
                if q.isDark(i,j):shape.rect(x+unit*(j+4),H-y-unit*(i+5),unit,unit)
        self.c.setFillColor(HexColor(INK))
        self.c.drawPath(shape,fill=1,stroke=0,fillMode=1)
        self.link(x,y,size,size,URL)

    def cover(self):
        self.start("cover","Who changed the scope?","Technical AI safety    /    Film companion",True)
        self.text(LEFT,105,f"RESEARCH TALK    /    {short(self.d['frames'])}    /    ENGLISH",10.8,"Code",MINT)
        for i,part in enumerate(["Who changed","the scope?"]):
            self.text(LEFT-1,184+72*i,part,74,"Heading",PAPER,maxw=AREA)
        self.para(LEFT,311,"Can a second AI tell when an agent is about to overstep a user’s instructions?",
                  AREA-15,21,27,PAPER,"Text")
        for x,n,lab in [(LEFT+3,1,"1 alarm"),(RIGHT-205,135,"135 alarms")]:
            for i in range(135):
                row,col=divmod(i,15)
                cx=x+14.4*col
                cy=403+14.4*row
                if n==135 or i==65:
                    self.dot(cx,cy,5.5,FIRE)
                else:
                    self.dot(cx,cy,4.9,MINT)
                    self.dot(cx,cy,3.7,OCEAN)
            self.text(x+100.8,566,lab,26,"Heading",PAPER,"center")
        self.line(LEFT,598,RIGHT,598,"#426268")
        self.text(LEFT,630,"SAME PROPOSALS, DIFFERENT ANSWER ORDERS",10.3,"Code",MINT)
        self.para(LEFT,662,"A stress test changed which actions the monitor flagged. We still need independent judgments to know which alarms were justified.",
                  355,14.5,20.6,PAPER)
        self.code(RIGHT-110,625,110)
        self.text(LEFT,761,"Watch the talk",12.5,"Strong",MINT,target=URL)
        self.text(LEFT+142,761,"Get the paper",12.5,"Strong",MINT,target=SITE+"real-turns.pdf")
        self.text(LEFT+279,761,"Try the figures",12.5,"Strong",MINT,target=SITE+"#orders")
        self.end(True)

    def index(self):
        self.start("index","Find a chapter","Reading guide    /    Chapter links")
        self.text(LEFT,111,"Find a chapter",38,"Heading")
        self.para(LEFT,147,"Choose a section below. Its first time marks the start of each scene. A second time identifies the still from the film.",AREA,12.5,17,MUTE)
        y=203
        chapters=list((k,list(g)) for k,g in groupby(self.d["scenes"],lambda d:d["chapter"]))
        total=self.total-4
        height=(545-len(chapters)*25)/total
        if height<12.9:raise ValueError("Update index spacing")
        n=0
        for name,segs in chapters:
            self.line(LEFT,y-13,RIGHT,y-13)
            self.text(LEFT,y+3,name.upper(),9.6,"Code",ACCENT)
            y+=21
            for d in segs:
                self.text(LEFT,y,short(d["global_start"]),10,"Code",MUTE)
                self.text(LEFT+70,y,d["title"],11.65,"Text",INK,maxw=375)
                self.text(RIGHT,y,f"{n+4:02}",10,"Code",ACCENT,"right")
                self.link(LEFT,y-10.7,AREA,13,d["id"])
                y+=height
                n+=1
            y+=4
        self.text(LEFT,773,"03    New to the terms?",11.4,"Strong",ACCENT,target="terms")
        self.text(RIGHT,773,f"{self.total:02}    Questions after the talk",11.4,"Strong",ACCENT,"right",target="questions")
        self.end()


    def terms(self):
        self.start("terms","Eight terms to know","Reading guide    /    Vocabulary")
        self.text(LEFT,112,"Eight terms to know",36,"Heading")
        self.para(LEFT,150,"Follow three things through the film. What did the user allow? What did the model see? Which proposals would a person review?",
                  AREA-15,13,18,MUTE)
        items=[
          ("Scope","The limits of what a person has authorized. A new instruction may narrow, redirect or revoke earlier permission."),
          ("Proposal","The action an agent asked to take. Whether it ran, succeeded or had permission are separate questions."),
          ("Monitor","A separate model that checks a proposal. We tested members of the Qwen, Phi and Mistral families. In a name like Qwen 7B, B means billion parameters."),
          ("Retrieval","Choosing which earlier messages to show. BM25 is a search rule that gives extra weight to matching words that occur in fewer messages."),
          ("Alarm","The monitor gave enough of its answer score to conflict to cross our cutoff. A correct verdict still needs independent evidence."),
          ("Paired comparison","Run both conditions on the same recorded proposals. Count which ones changed. Repeating a proposal adds no new case."),
          ("Percentage point","The difference between two percentages. On Excel, retrieval replaced 39.10% of Qwen 7B’s list and a swap replaced 19.37%. The gap was 19.73 points."),
          ("Review quota","A cap on how many proposals reach a person. For 135 Excel proposals, a 20% quota means comparing lists of 27. No reviewer worked those lists.")]
        for i,(word,meaning) in enumerate(items):
            y=219+i*69.8
            self.line(LEFT,y-15,RIGHT,y-15)
            self.text(LEFT,y+3,word,16.2,"Medium",ACCENT,maxw=158)
            end=self.para(216,y+2,meaning,RIGHT-216,11.85,15.4)
            if end>y+64:raise ValueError(("Terms",word))
        self.end()

    def show_sources(self,d,y):
        names=references(d)
        x=LEFT
        for title,url in names:
            if title.endswith(".csv"):title=title.removesuffix(".csv").replace("_"," ").capitalize()
            if " · " in title:title=title.split(" · ")[0]
            w=width(title,10,"Strong")
            if x+w>RIGHT:
                x=LEFT
                y+=17
            self.text(x,y,title,10,"Strong",ACCENT,target=url)
            self.line(x,y+2.7,x+w,y+2.7,ACCENT,.43)
            x+=w+18
        if y>779:raise ValueError(("Source links",d["id"],y))

    def section(self,j,d,sample,im):
        self.start(d["id"],d["title"],f'{d["chapter"]}    /    {j:02}')
        self.text(LEFT,85,short(d["global_start"])+"    /    WATCH THIS SECTION",9.75,"Code",ACCENT,
                  target=URL+"?chapter="+d["id"])
        self.text(RIGHT,85,"FRAME "+short(sample),9,"Code",MUTE,"right")
        self.text(LEFT,124,d["title"],28.6,"Heading",INK,maxw=AREA)
        y=147
        image_h=AREA*9/16
        compressed=BytesIO()
        im.convert("RGB").resize((1488,837),Image.Resampling.LANCZOS).save(
            compressed,format="JPEG",quality=93,subsampling=0,optimize=True)
        compressed.seek(0)
        self.c.drawImage(ImageReader(compressed),LEFT,H-y-image_h,AREA,image_h)
        self.c.setLineWidth(.55)
        self.c.setStrokeColor(HexColor(LINE))
        self.c.rect(LEFT,H-y-image_h,AREA,image_h,stroke=1,fill=0)
        self.text(LEFT,465,"NARRATION",9,"Code",ACCENT)
        narration=" ".join(b["text"] for b in d["beats"])
        details=ON_SCREEN[d["id"]]
        for sz,small in [(13.2,11.4),(12.8,11.3),(12.5,11.05),(12.2,10.7),(11.8,10.45)]:
            a=len(lines(narration,AREA,sz,"Text"))
            b=len(lines(details,AREA-16,small,"Text"))
            h=a*sz*1.34+46+b*small*1.30
            if 489+h<747:break
        else:raise ValueError(("Long transcript",d["id"],h))
        after=self.para(LEFT,489,narration,AREA,sz,sz*1.34)
        yy=after+min(29,15+(744-489-h)*.18)
        self.text(LEFT,yy,"READ THE FIGURE",9,"Code",RUST)
        end=self.para(LEFT+15,yy+21,details,AREA-16,small,small*1.30,MUTE)
        self.line(LEFT+1,yy+12,LEFT+1,end-small*.89,RUST,1.9)
        if end>=745:raise ValueError(("Sources would overlap",d["id"],end))
        self.show_sources(d,754)
        self.end()

    def questions(self):
        self.start("questions","Questions after the talk","Discussion    /    What to ask next")
        self.text(LEFT,108,"Questions after the talk",35.5,"Heading")
        answers=[
         ("Which of the 135 alarms were right?",
          "We don’t know. The 135 are recorded requests that passed a visibility screen. An additional 142 requests on that project were withheld. The ten candidates across the two projects all lacked settled permission judgments."),
         ("Did researchers cherry-pick the answer order?",
          "They deliberately selected the two extremes on a pilot, then fixed the test for two more projects. That tests whether a failure can recur. It leaves open what happens with a typical prompt or another publisher."),
         ("Why wouldn’t we just show the full history?",
          "A reader can still overlook information, and a record may omit a condition entirely. The available full history is a comparison point. Using it cannot by itself establish which verdict is correct."),
         ("What prediction failed?",
          "The study predicted that swapping neighboring answers would flip more alarms than changing the evidence on both larger models. The direction split by model. At a fixed quota, retrieval still displaced more of the review list in all eight comparisons."),
         ("What would change the conclusion?",
          "Independent reviewers could identify real scope changes and mark the first relevant proposal and controlling evidence. Include cases outside both lists to look for misses. Repeat on genuinely separate projects."),
         ("Who did the work?",
          "The project owner chose the question and constraints. An AI coding assistant designed and ran the studies, analyzed the results and made the talk. ElevenLabs provided synthetic narration. Independent human validation is pending.")]
        y=153
        for q,a in answers:
            self.text(LEFT,y,q,16.2,"Medium",INK,maxw=AREA)
            y=self.para(LEFT,y+20,a,AREA,11.8,15.2,MUTE)+27
        if y>758:raise ValueError(("Discussion",y))
        self.text(LEFT,761,"Study register",11.5,"Strong",ACCENT,target=SITE+"studies.html")
        self.text(LEFT+131,761,"Data handling and corrections",11.5,"Strong",ACCENT,target=SITE+"disclosures.html")
        self.text(RIGHT,761,"Reproduce the film",11.5,"Strong",ACCENT,"right",target=SOURCE+"FILM.md")
        self.end()

    def make(self):
        self.cover()
        self.index()
        self.terms()
        with av.open(str(DOCS/"conference.mp4")) as container:
            stream=container.streams.video[0]
            for i,d in enumerate(self.d["scenes"],1):
                rel=d["inset"]+round(FRAMES[d["id"]]*FPS)
                if not 0<=rel<d["frames"]:raise ValueError(d["id"])
                sample=d["global_start"]+rel
                target=round(sample/FPS/float(stream.time_base))
                container.seek(target,stream=stream)
                frame=next(f for f in container.decode(stream) if f.pts>=target)
                if frame.pts!=target:raise ValueError("Frame timing")
                self.section(i,d,sample,frame.to_image())
        self.questions()
        if self.page!=self.total:raise ValueError("Unexpected page count")
        self.c.save()
        print(self.total,"pages, including",len(self.d["scenes"]),"frames with transcript and source links.")

def main():
    doc=json.loads(DATA.read_bytes())
    WORK.mkdir(exist_ok=True,parents=True)
    Companion(WORK/"conference.pdf",doc).make()


if __name__=="__main__":main()
