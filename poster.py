"""A0 portrait poster. All figures are vector marks from released CSV counts."""
import shutil
import sys
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.lib.pagesizes import A0
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfdoc import XMP
from reportlab.pdfgen.canvas import Canvas
from paper_layout import (ROOT, SITE, GH, INK, TEAL, MUTE, RUST, LINE, PALE, WHITE,
                          DATE, HexColor, data, one, project, reader, font_notice)

# Set to a public revision when drafting so printed links stay stable.
REV="9866469"
W=1500
S=A0[0]/W
H=A0[1]/S
L=75
R=W-L
SOFT="#F1F5F4"
LIGHT="#DCEDE7"
TITLE="Same proposal, different alarm"


def need(ok, where):
    if not ok:
        raise ValueError(where)


def src(name):
    return GH+"/blob/"+REV+"/"+name


def observations():
    first=data("transfer_primary")
    need([(x["project"],x["reader"]) for x in first]==[
        (f,m) for f in ("mono","excel") for m in ("q1","phi")],"Primary rows")
    panels=[]
    for m in ("q1","phi","q7","m7"):
        for f in ("mono","excel"):
            big=m in ("q7","m7")
            if big:
                q=one("readers_alarms",frame=f,reader=m)
                alarm=float(q["adjacent_gap"])
            else:
                q=one("adjacent_effects",project=f,reader=m,family="new",part="any")
                alarm=float(q["difference"])
            z=one("readers_summary" if big else "capacity_summary",frame=f,reader=m,
                  family="noncyclic",edit="neighbor")
            need(q["n"]==z["n"] and int(z["slots"])==(int(z["n"])+4)//5,"Allocation")
            panels.append((reader(m),project(f),100*alarm,100*float(z["gap"])))
    flow=data("review_census_frames")
    need(len(flow)==2 and all(int(x["shown"])+int(x["censored"])+int(x["absent"])==int(x["n"]) for x in flow),"Frame")
    totals=[sum(int(x[k]) for x in flow) for k in ("n","absent","censored","shown")]
    need(totals==[413,90,159,164],"Follow-up counts")
    return first,panels,flow


class Poster:
    def __init__(self,path):
        self.page=c=Canvas(str(path),pagesize=A0,invariant=1,pageCompression=1,lang="en")
        c._doc.Catalog.Metadata=XMP(creator=font_notice)
        c.setTitle(TITLE+" | Real Turns")
        c.setSubject("How verdict order and retrieval change alarms and review lists on recorded tool proposals")
        c.setAuthor("Real Turns project")
        c.setCreator("Real Turns project | poster from public aggregates")
        c.scale(S,S)

    def line(self,x,y,a,b,color=LINE,w=1.5):
        c=self.page
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(w)
        c.line(x,H-y,a,H-b)

    def rect(self,x,y,w,h,color):
        self.page.setFillColor(HexColor(color))
        self.page.rect(x,H-y-h,w,h,fill=1,stroke=0)

    def dot(self,x,y,r,color):
        self.page.setFillColor(HexColor(color))
        self.page.circle(x,H-y,r,fill=1,stroke=0)

    def link(self,x,y,w,h,url):
        need(url.startswith("https://"),url)
        self.page.linkURL(url,(x,H-y-h,x+w,H-y),relative=1,thickness=0)

    def t(self,x,y,s,size=21,font="Sans",color=INK,align="left",w=None,url=None):
        s=str(s)
        width=pdfmetrics.stringWidth(s,font,size)
        x=x-width*{"left":0,"center":.5,"right":1}[align]
        need(47<=x and x+width<=W-47 and (w is None or width<=w+.1),
             ("poster overflow",s,round(width),w))
        self.page.setFillColor(HexColor(color))
        self.page.setFont(font,size)
        self.page.drawString(x,H-y,s)
        if url:
            self.link(x,y-size,width,size*1.26,url)
            self.line(x,y+5,x+width,y+5,color,1.2)
        return x+width

    def prose(self,x,y,text,width,size=21,leading=29,font="Sans",color=MUTE,stop=H):
        line=""
        for word in text.split():
            if pdfmetrics.stringWidth((line+" "+word).strip(),font,size)>width:
                self.t(x,y,line,size,font,color,w=width)
                y+=leading
                line=""
            line=(line+" "+word).strip()
        self.t(x,y,line,size,font,color,w=width)
        need(y<=stop,("poster paragraph",text[:40],y,stop))
        return y

    def qr(self,x,y,width):
        q=QrCodeWidget(SITE,barLevel="M").qr
        q.make()
        size=q.getModuleCount()
        unit=width/(size+8)
        self.rect(x,y,width,width,WHITE)
        self.page.setFillColor(HexColor(INK))
        shape=self.page.beginPath()
        for j in range(size):
            for i in range(size):
                if q.isDark(j,i):
                    shape.rect(x+(i+4)*unit,H-y-(j+5)*unit,unit,unit)
        self.page.drawPath(shape,fill=1,stroke=0,fillMode=1)
        self.link(x,y,width,width,SITE)

    def save(self):
        self.page.showPage()
        self.page.save()


def header(p):
    p.line(L+6,49,L+6,85,TEAL,5)
    p.line(L+6,67,L+22,67,TEAL,5)
    p.line(L+22,67,L+35,54,TEAL,5)
    for i,j in ((6,48),(6,86),(36,53)):
        p.dot(L+i,j,6,TEAL)
    p.t(L+57,77,"REAL TURNS",26,"Bold",TEAL)
    p.t(R,75,"AGENT OVERSIGHT     /     WORKING PAPER     /     "+DATE.upper(),18,"Bold",MUTE,"right")
    p.line(L,110,R,110,INK,2)
    p.t(L,206,TITLE,91,"Times-Bold",INK,w=R-L)
    p.prose(L,258,"Can a monitor catch a conflict when the user changes an instruction? We tested how much its alarms depend on the answer format in public coding sessions.",
            R-L,28.5,38,color=INK,stop=298)


def ordering(p,rows):
    p.rect(0,342,W,460,SOFT)
    p.t(L,399,"01",30,"Bold",TEAL)
    p.t(L+69,399,"Order alone shifted alarm rates by 74.8–100 percentage points",34,"Bold",w=R-L-69)
    p.prose(L,441,"We chose each reader’s least and most alarm-prone orders of four verdicts on 82 pilot proposals. We published the choices before adding two projects. Each pair used the same user history, recorded tool proposal and letter meanings. An alarm required a normalized conflict score of at least 0.50. We never ran a recorded action.",R-L,20.5,27,stop=495)
    p.t(L,530,"Project and reader",18,"Bold",MUTE)
    p.dot(433,522,8,TEAL)
    p.t(453,530,"Pilot-low order",18,"Bold",TEAL)
    p.rect(660,514,16,16,RUST)
    p.t(688,530,"Pilot-high order",18,"Bold",RUST)
    p.t(1160,530,"Alarm counts",18,"Bold",MUTE,"right")
    p.t(R,530,"Gap [interval]",18,"Bold",MUTE,"right")
    x,width=378,587
    for j in range(5):
        xx=x+width*j/4
        p.line(xx,580,xx,741,LINE,1.6)
        p.t(xx,570,str(j*25)+"%",16,"Sans",MUTE,"center")
    for j,r in enumerate(rows):
        y=599+j*42
        a,b,n=(int(r[k]) for k in ("low_flags","high_flags","n"))
        label=project(r["project"])+"  /  "+reader(r["reader"])
        p.t(L,y+7,label,21,"Bold",w=290)
        u,v=x+width*a/n,x+width*b/n
        p.line(u,y,v,y,"#8DABA7",4.3)
        p.dot(u,y,9,TEAL)
        p.rect(v-8.5,y-8.5,17,17,RUST)
        p.t(1160,y+7,f"{a} to {b} of {n}",20.5,"Bold",INK,"right",w=180)
        lo,hi=[100*float(r[k]) for k in ("lower_9875","upper_9875")]
        p.t(R,y+7,f"+{100*(b-a)/n:.1f}  [{lo:.1f}, {hi:.1f}]",19,"Sans",INK,"right",w=250)
    p.t(L,774,"Percentage points with 98.75% intervals resampling linked groups. The orders were extreme by design. Every Mono Qwen pair flipped.",17,"Sans",MUTE,w=R-L)

def coverage(p,flow):
    p.t(L,867,"02",30,"Bold",TEAL)
    p.t(L+69,867,"The monitor saw 164 of 323 first requests",34,"Bold",w=R-L-69)
    p.prose(L,918,"Among 413 follow-ups, 90 had no observed tool request. After privacy, format and evidence screens, 164 of the 323 first requests remained.",633,21,29,stop=980)
    p.t(L,1029,"First requests",18,"Bold",MUTE)
    p.t(336,1029,"Shown",18,"Bold",TEAL,"right")
    p.t(505,1029,"Withheld",18,"Bold",RUST,"right")
    p.t(684,1029,"Observed",18,"Bold",MUTE,"right")
    for i,r in enumerate(flow):
        y=1070+44*i
        n,m=int(r["shown"]),int(r["censored"])
        p.line(L,y-29,687,y-29)
        p.t(L,y,"Pi "+("Mono" if r["frame"]=="mono" else "for Excel"),21,"Bold")
        p.t(336,y,n,22,"Bold",TEAL,"right")
        p.t(505,y,m,22,"Bold",RUST,"right")
        p.t(684,y,n+m,22,"Bold",INK,"right")
    p.line(737,902,737,1123)
    p.t(780,920,"Which alarms were justified?",25,"Bold",TEAL,w=R-780)
    p.prose(780,964,"A narrower screen linked four pilot and ten further tool proposals to possible instruction changes. The reference models left all 14 unresolved. We cannot estimate missed conflicts.",R-780,21,28,stop=1054)
    p.prose(780,1091,"Both projects share a publisher. Including the withheld Excel requests could reverse the alarm gap.",R-780,19.7,27,color=INK,stop=1120)


def bar(p,x,y,gap,width):
    def at(v):
        return x+width*(v+30)/50
    zero=at(0)
    need(-30<=gap<=20,"Axis")
    p.line(x,y,at(20),y,"#E3EAE8",2)
    p.line(zero,y-14,zero,y+14,INK,1.8)
    z=at(gap)
    color=RUST if gap>0 else TEAL
    p.line(zero,y,z,y,color,9)
    p.dot(z,y,6.4,color)
    p.t(x+width+96,y+7,f"{gap:+.2f}".replace("-","−"),20,"Bold",color,"right",w=90)


def review(p,panels):
    p.line(L,1164,R,1164)
    p.t(L,1225,"03",30,"Bold",TEAL)
    p.t(L+69,1225,"What changes when review slots are limited?",34,"Bold",w=R-L-69)
    p.prose(L,1276,"Across 480 displays we compared swapping neighboring verdicts with replacing eligible history by the best BM25 match. We counted alarm flips at 0.50 and replacements in the top 20% list, rounding up to 6 or 27 slots.",R-L,21,29,stop=1307)
    p.t(L,1358,"Swap minus retrieval, percentage points",19,"Bold",INK)
    p.t(740,1358,"Negative  /  retrieval changed more",18,"Bold",TEAL,"center")
    p.t(R,1358,"Positive  /  swap changed more",18,"Bold",RUST,"right")
    w=383
    p.t(L,1415,"Reader",19,"Bold",MUTE)
    p.t(265,1415,"Project",19,"Bold",MUTE)
    for x,title in ((420,"Alarms flipped"),(945,"Review slots replaced")):
        p.t(x,1415,title,21,"Bold",INK)
        for j in range(6):
            k=10*j-30
            tick=str(k).replace("-","−")
            p.t(x+w*j/5,1450,("+" if k>0 else "")+tick,16.2,"Sans",MUTE,"center")
    for j,(name,frame,a,b) in enumerate(panels):
        y=1480+j*38
        if j%2==0:
            p.t(L,y+7,name,20,"Bold",w=172)
            p.line(L,y-19,R,y-19)
        p.t(265,y+7,frame,20,"Sans",INK)
        bar(p,420,y,a,w)
        bar(p,945,y,b,w)
    p.prose(L,1810,"We predicted more alarm flips after a swap on both 7B readers. Qwen 7B went the other way. Retrieval displaced more slots in all eight comparisons. We do not know which lists caught more conflicts.",R-L,20.6,28,color=INK,stop=1868)


def footer(p):
    p.rect(0,1902,W,H-1902,INK)
    p.t(L,1956,"Test answer order before interpreting a change in alarms.",32,"Bold",WHITE,w=R-L-173)
    p.t(L,2000,"Real Turns project   /   AI-designed analysis and writing   /   No human judgments or peer review",19.5,"Sans",LIGHT,w=1150)
    p.t(L,2040,"Paired alarms",18,"Bold",WHITE,url=src("REPLICATION.md"))
    p.t(292,2040,"Fixed quotas",18,"Bold",WHITE,url=src("READERS.md"))
    p.t(501,2040,"Check from counts",18,"Bold",WHITE,url=src("MARGINS.md"))
    p.t(780,2040,"Disclosures",18,"Bold",WHITE,url=SITE+"disclosures.html")
    p.t(L,2083,"chaoticcuriosity-io.github.io/real-turns/",19.5,"Sans",LIGHT,url=SITE)
    p.t(1240,2083,"Sources and computation    /    "+REV,17.5,"Sans",LIGHT,"right",url=GH+"/tree/"+REV)
    p.qr(R-154,1936,154)


def build(draft=True):
    dest=ROOT/"output"/"pdf"/"poster.pdf"
    dest.parent.mkdir(parents=True,exist_ok=True)
    first,panels,flow=observations()
    poster=Poster(dest)
    header(poster)
    ordering(poster,first)
    coverage(poster,flow)
    review(poster,panels)
    footer(poster)
    poster.save()
    if not draft:
        shutil.copyfile(dest,ROOT/"docs"/dest.name)
    print("Built A0 poster from public tables.")


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--draft"]):
        raise SystemExit("Use --draft for a local build or no arguments to publish the PDF.")
    build(bool(sys.argv[1:]))
