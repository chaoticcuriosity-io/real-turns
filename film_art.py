"""Original kinetic diagrams for Real Turns. Coordinates use a 1920 × 1080 canvas."""
from functools import lru_cache
from math import ceil, cos, exp, floor, pi, sin, sqrt, tau
from pathlib import Path
import json
import skia as sk

ROOT = Path(__file__).resolve().parent
WORK = ROOT/"output"/"film"
W,H,FPS = 1920,1080,30
INK = "#102d35"
MID = "#435f67"
NAVY = "#08272e"
DEEP = "#041f26"
DARK = "#0b353e"
PAPER = "#f8f5eb"
LINEN = "#f0ecdf"
SEA = "#007265"
DSEA = "#005d55"
MINT = "#64e6c0"
LIGHT = "#b7cfcb"
CLAY = "#c3462a"
FIRE = "#ff835e"
SUN = "#ffd371"
SAND = "#f1b451"
SMOKE = "#b6c5bd"
WHITE = "#ffffff"
CLOUD = "#e2ebe5"
SKY = "#83ceeb"
BLUE = "#285f91"
FILES = {"s":"sourceserif4-500","sb":"sourceserif4-600",
         "m":"dmsans-500","b":"dmsans-700","d":"dmsans-600","k":"IBMPlexMono-Medium"}
# Per-frame bounds check on the composited labels, for the offline test suite.
BBOX = None

def clip(x, a=0, b=1):
    return min(b, max(a,x))

def smooth(x):
    q = clip(x)
    return q*q*(3-2*q)

def ease(x):
    q = clip(x)
    return q**3*(q*(6*q-15)+10)

def surf(x):
    q=1-clip(x)
    return 1-q**4

def mix(a,b,x):
    return a+(b-a)*x

def go(t,a,d=.72):
    return ease((t-a)/d)

def appear(t,a,d=.48):
    return smooth((t-a)/d)

def span(t,a,b,d=.45):
    return appear(t,a,d)*(1-appear(t,b-d,d))

def lerp(a,b,t):
    return (mix(a[0],b[0],t),mix(a[1],b[1],t))

def blend(points,x):
    values=points
    while len(values)>1:
        values=[lerp(a,b,x) for a,b in zip(values,values[1:])]
    return values[0]

@lru_cache(maxsize=1000)
def rgb(c):
    return tuple(int(c[k:k+2],16) for k in (1,3,5))

def shade(a,b,x):
    return "#%02x%02x%02x" % tuple(round(mix(q,r,clip(x))) for q,r in zip(rgb(a),rgb(b)))

def color(c,a=1):
    return sk.Color(*rgb(c),int(clip(a)*255+.5))

@lru_cache(maxsize=768)
def solid(c):
    return sk.Paint(AntiAlias=True,Color=c)

@lru_cache(maxsize=1024)
def stroke(c,w):
    return sk.Paint(AntiAlias=True,Color=c,Style=sk.Paint.kStroke_Style,StrokeWidth=w,
                    StrokeCap=sk.Paint.kRound_Cap,StrokeJoin=sk.Paint.kRound_Join)

@lru_cache(maxsize=12)
def face(role):
    item = sk.Typeface.MakeFromFile(str(WORK/"fonts"/(FILES[role]+".ttf")))
    if not item:
        raise RuntimeError("Install the pinned fonts first")
    return item

@lru_cache(maxsize=256)
def font(role,size):
    f=sk.Font(face(role),size)
    f.setEdging(sk.Font.Edging.kAntiAlias)
    f.setHinting(sk.FontHinting.kNone)
    f.setSubpixel(True)
    f.setLinearMetrics(True)
    return f

@lru_cache(maxsize=6000)
def text_width(s,size,role):
    f=font(role,size)
    if 0 in f.textToGlyphs(s):
        raise ValueError("Unsupported character in "+s)
    return f.measureText(s)

def draw(c,s,x,y,size,ink=INK,role="m",a=1,align="left",maxw=None,check=True):
    if a<=.002 or not s:
        return
    s=str(s)
    size=round(size,2)
    width=text_width(s,size,role)
    if maxw and width>maxw:
        size=round(size*maxw/width,2)
        width=text_width(s,size,role)
    if align=="right":
        x-=width
    if align=="center":
        x-=width/2
    f=font(role,size)
    if BBOX is not None and check and a>.85:
        BBOX.append((s,round(x),round(y-.77*size),round(x+width),round(y+.12*size),round(size,1)))
    c.drawString(s,x,y,f,solid(color(ink,a)))

def cap(c,s,x,y,ink=MID,a=1,size=25,align="left",maxw=None):
    draw(c,s.upper(),x,y,size,ink,"k",a,align,maxw)

def words(c,lines,x,y,size,ink=INK,role="s",a=1,leading=1.08,align="left",maxw=None):
    for i,line in enumerate(lines):
        draw(c,line,x,y+size*i*leading,size,ink,role,a,align,maxw)

def reveal(c,lines,x,y,size,t,ink=INK,role="s",a=1,leading=1.04,align="left",maxw=None):
    for i,line in enumerate(lines):
        z=surf((t-.11*i)/.78)
        draw(c,line,x,y+size*i*leading+(1-z)*size*.34,size,ink,role,a*z,align,maxw)

def circle(c,x,y,r,ink,a=1,w=None):
    if a<=.002 or r<=.01:return
    c.drawCircle(x,y,r,solid(color(ink,a)) if not w else stroke(color(ink,a),w))

def rect(c,x,y,width,height,ink,a=1,r=0,w=None):
    if a<=.002 or min(width,height)<=.01:return
    paint=solid(color(ink,a)) if not w else stroke(color(ink,a),w)
    box=sk.Rect.MakeXYWH(x,y,width,height)
    if r:c.drawRoundRect(box,r,r,paint)
    else:c.drawRect(box,paint)

def line(c,x1,y1,x2,y2,ink,w=2,a=1):
    if a>.002:c.drawLine(x1,y1,x2,y2,stroke(color(ink,a),w))

def poly(c,points,ink,a=1,w=None,closed=True):
    if a<=.002 or not points:return
    p=sk.Path()
    p.moveTo(*points[0])
    for q in points[1:]:p.lineTo(*q)
    if closed:p.close()
    c.drawPath(p,stroke(color(ink,a),w) if w else solid(color(ink,a)))

def arc(c,x,y,r,start,length,ink,w=4,a=1):
    if a>.002 and abs(length)>.02:
        c.drawArc(sk.Rect.MakeXYWH(x-r,y-r,2*r,2*r),start,length,False,stroke(color(ink,a),w))

def curve(c,points,ink,w=3,a=1,u=1):
    if a<=.002 or u<=.002:return
    b0,b1,b2,b3=points
    path=sk.Path()
    path.moveTo(*b0)
    if u<1:
        b3=blend(points,u)
        b2=blend(points[:3],u)
        b1=lerp(b0,b1,u)
    path.cubicTo(*b1,*b2,*b3)
    c.drawPath(path,stroke(color(ink,a),w))

def triangle(c,x,y,angle,ink,r=13,a=1):
    poly(c,[(x+r*cos(angle+s),y+r*sin(angle+s)) for s in (0,2.42,-2.42)],ink,a)

def arrow(c,x,y,x2,y2,ink=INK,w=4,a=1,u=1):
    from math import atan2
    if u<=0:return
    ang=atan2(y2-y,x2-x)
    a*=smooth(u*6)
    X,Y=lerp((x,y),(x2,y2),u)
    r=9+w*.8
    line(c,x,y,X-r*.6*cos(ang),Y-r*.6*sin(ang),ink,w,a)
    triangle(c,X,Y,ang,ink,r,a)

def tick(c,x,y,s,col,a=1,w=5):
    poly(c,[(x-s,y),(x-.28*s,y+.74*s),(x+s,y-.78*s)],col,a,w,False)

def node(c,x,y,r,fg,bg,a=1):
    circle(c,x,y,r,bg,a)
    circle(c,x,y,r,fg,a,3.8)
    circle(c,x,y,.37*r,fg,a)

def at(scene,i):
    return scene["beats"][i]["start"]/FPS

def say(scene,s,i=0):
    for b in scene["beats"][i:]:
        text=b["text"]
        if s.lower() in text.lower():
            j=text.lower().index(s.lower())
            k=len(text[:j].split()) if not j or text[j-1]==" " else len(text[:j].split())-1
            return b["words"][max(0,k)][1]/FPS
    raise ValueError((scene["id"],s))

def bases(scene):
    return [s["start"]/FPS for s in scene["beats"]]

def leave(c):
    c.restore()

def place(c,x,y,scale=1,angle=0):
    c.save()
    c.translate(x,y)
    c.scale(scale,scale)
    if angle:c.rotate(angle)

def local(c,x,y,scale=1):
    c.save()
    c.translate(x,y)
    c.scale(scale,scale)
    c.translate(-x,-y)

def gradient(c,x0,y0,x1,y1,cols,box):
    paint=sk.Paint(AntiAlias=True)
    paint.setShader(sk.GradientShader.MakeLinear([(x0,y0),(x1,y1)],[color(s) for s in cols]))
    c.drawRect(sk.Rect.MakeXYWH(*box),paint)

@lru_cache(maxsize=3)
def sheet(dark):
    surface=sk.Surface(W,H)
    c=surface.getCanvas()
    cols=("#041f27","#0b343a","#08282f") if dark else ("#fffdf7","#f8f5eb","#f2eee2")
    gradient(c,110,-30,1610,1250,cols,(0,0,W,H))
    return surface.makeImageSnapshot()

def bg(c,dark=False):
    c.drawImage(sheet(dark),0,0)

def logo(c,x,y,size=1,dark=False,a=1):
    ink=PAPER if dark else INK
    fg=MINT if dark else SEA
    place(c,x,y,size)
    line(c,0,-16,0,16,ink,4,a)
    curve(c,[(0,8),(0,-7),(26,3),(26,-15)],ink,4,a)
    for dx,dy,col in [(0,-16,ink),(26,-15,fg),(0,16,ink)]:
        circle(c,dx,dy,6.4,col,a)
    leave(c)

def header(c,d,title,tag="",dark=False,alpha=1):
    bg(c,dark)
    ink=PAPER if dark else INK
    fg=MINT if dark else SEA
    mid=LIGHT if dark else MID
    logo(c,101,77,1,dark,alpha)
    draw(c,"Real Turns",156,89,37,ink,"b",alpha)
    cap(c,d["chapter"],1825,88,mid,alpha,27,"right")
    line(c,95,131,1825,131,mid,1.6,.30*alpha)
    if tag:cap(c,tag,99,198,fg,alpha,27)
    if title:draw(c,title,94,302 if tag else 254,84,ink,"s",alpha,maxw=1720)

def stamp(c,s,dark=False,a=1):
    cap(c,s,100,977,LIGHT if dark else MID,a,23,maxw=1630)


def branch_mark(c,x,y,r,ink,other,t,a=1):
    """A moving line-of-descent motif, also used in the closing shot."""
    place(c,x,y,r)
    for i in range(18,-1,-1):
        offset=i*9
        delay=i*.037
        shift=135*sin(t*.25+delay)*.2
        q=[(-550,530+offset),(-360,435+offset),(-280,150+offset),(-115,103+offset)]
        p=[q[-1],(165,15+offset+shift),(170,-113+offset),(274,-263+offset)]
        u=surf((t-delay+.85)/2.7)
        strength=(1-i/25)*(.38 if i else 1)*a
        curve(c,q,ink,4 if i==0 else 1.7,strength,clip(2*u))
        curve(c,p,ink,4 if i==0 else 1.7,strength,clip(2*u-1))
        m=[q[-1],(55,57+offset-shift),(190,145+offset),(280,115+offset)]
        curve(c,m,other,4 if i==0 else 1.7,strength,clip(2*u-1))
        if i==0:
            node(c,*q[-1],17,ink,NAVY,a*smooth(u*3-1.45))
            for v,col in ((p,ink),(m,other)):
                if u>.51:
                    xx,yy=blend(v,clip(2*u-1))
                    circle(c,xx,yy,12,col,a)
                    circle(c,xx,yy,21+3*sin(t*1.4),col,.68*a,1.8)
    leave(c)


def track_letters(c,x,y,order1,order2,v,a=1,dark=True,step=114):
    palette={"A":MINT,"B":FIRE,"C":SUN,"D":SKY} if dark else {"A":SEA,"B":CLAY,"C":"#935d0b","D":BLUE}
    for k in "DCAB":
        i0,i1=order1.index(k),order2.index(k)
        u=clip(v)
        lanes=({"A":85,"B":-184,"C":85,"D":-58} if order1=="BDAC" else {"A":0,"B":0,"C":-80,"D":80})
        lift=lanes[k]*sin(pi*u)
        xx=x+step*mix(i0,i1,u)
        yy=y+(lift if i0!=i1 else 0)
        ink=palette[k]
        circle(c,xx,yy,42,ink,a)
        draw(c,k,xx,yy+16,46,NAVY if dark else WHITE,"b",a,"center")


def opening(c,d,t):
    bg(c,True)
    a0,a1,a2,a3,a4,a5=bases(d)
    end=go(t,a4-.65,.96)
    grid_a=1-end
    logo(c,113,97,1.17,True)
    draw(c,"Real Turns",173,109,39,PAPER,"b")
    cap(c,"PI FOR EXCEL   /   QWEN 1.5B",1802,107,LIGHT,grid_a,25,"right")
    line(c,112,156,1805,156,MINT,1.7,.35*grid_a)
    # The arrangement illustrates totals only. No real item order is exposed.
    one=go(t,4.10,.87)
    row_swap=go(t,a2+.04,1.90)
    if grid_a>.002:
        for i in range(135):
            row,col=divmod(i,15)
            f=go(t,.047*col+.065*row-.36,.84)
            x=872+64.3*col
            y=302+64.4*row
            pick=(i==65)
            burst=go(t,a3+.80+.060*abs(col-5)+.072*abs(row-4),.72)
            flag=one if pick else burst
            r=f*(18.7+4.4*flag+2.2*sin(flag*pi))
            if f:
                circle(c,x,y+(1-f)*43,r,shade("#75c8b6",FIRE,flag),grid_a*f)
                circle(c,x,y+(1-f)*43,r*.70,DARK,(1-flag)*f*grid_a)
                if flag>.5:
                    line(c,x,y-10,x,y+1,NAVY,4,grid_a*flag)
                    circle(c,x,y+9,2.3,NAVY,grid_a*flag)
        if .05<one and t<9:
            for k in range(3):
                u=clip((t-4.45-.47*k)/1.9)
                circle(c,872+64.3*5,302+64.4*4,28+116*u,FIRE,sin(pi*u)**2*.84,2.6)
        cap(c,"135 SCREENED PROPOSALS",115,293,MINT,grid_a*go(t,3.9,.56),26)
        p1=go(t,3.85,.73)
        p2=go(t,a3+.98,.86)
        for number,label,opacity,ink in [
                ("135","proposed actions",1-p1,PAPER),
                ("1","alarm",p1*(1-appear(t,a2,.6)),FIRE),
                ("135","alarms",p2,FIRE)]:
            alpha=opacity*grid_a
            if not alpha:continue
            reveal(c,[number],93,548,286,t+.40,ink,"s",alpha)
            draw(c,label,113,661,65,PAPER,"m",alpha,maxw=670)
        reveal(c,["Same options,","new order"],105,465,88,t-a2-.24,PAPER,"s",grid_a*span(t,a2+.25,a3+1.2),1.12)
        for j,(tag,time) in enumerate([("Same requests",6.65),("Same user messages",8.0),("Same four answers",9.80)]):
            x=span(t,time-.05,11.67,.35)*grid_a
            tick(c,131,726+53*j,13,MINT,x,4.2)
            draw(c,tag,172,737+53*j,36,LIGHT,"m",x)
        alpha=appear(t,11.58)*grid_a
        cap(c,"ANSWER ORDER",113,729,LIGHT,alpha*(1-smooth(sin(pi*row_swap)*4.3)),25)
        track_letters(c,156,815,"BDAC","ACDB",row_swap,alpha)
        cap(c,"STUDY 02    /    AGGREGATE COUNTS",112,978,LIGHT,grid_a,22)
        cap(c,"SYNTHETIC NARRATION",1801,978,LIGHT,grid_a,22,"right")
    u=appear(t,a5-.6,.64)
    if end:
        draw(c,"Which time was it right?",W/2,555,125,PAPER,"s",end*(1-u),"center")
    if u:
        branch_mark(c,1470,515,1.19,MINT,FIRE,t-a5+.3,u)
        cap(c,"TECHNICAL AI SAFETY",116,313,MINT,u,29)
        reveal(c,["Who changed","the scope?"],106,505,150,t-a5+.32,PAPER,"s",u,.99,maxw=1100)
        line(c,117,762,620,762,MINT,4,u)
        draw(c,"Can AI recognize a change in permission?",115,845,47,LIGHT,"m",u)
        cap(c,"A RESEARCH TALK   /   DECEMBER 2026",116,980,LIGHT,u,23)

def frame(c,d,t):
    s=d["id"]
    globals()[s](c,d,t)
    # Soft cut to paper or ink around changes in scene.
    n=(d["frames"]-d["inset"])/FPS
    v=1-smooth((t+.29)/.38)
    if s=="opening":v=0
    if d["id"]=="close":
        v=max(v,smooth((t-n+1.25)/1.17))
    else:
        v=max(v,smooth((t-n+.31)/.32))
    if v>0:rect(c,0,0,W,H,DEEP,v)


def paper_icon(c,x,y,sz,ink,fill,a=1,style="user",fold=True):
    place(c,x,y,sz)
    if fold:
        shape=[(-61,-79),(19,-79),(61,-37),(61,79),(-61,79)]
        poly(c,shape,fill,a)
        poly(c,shape,ink,a,4)
        poly(c,[(19,-78),(19,-37),(60,-37)],ink,a,4,False)
    else:
        rect(c,-61,-79,122,158,fill,a,8)
        rect(c,-61,-79,122,158,ink,a,8,4)
    if style=="lock":
        lock(c,0,0,1,ink,fill,a)
    elif style=="check":tick(c,0,7,26,ink,a,8)
    elif style=="user":
        circle(c,-21,-8,14,ink,a,4)
        arc(c,-21,36,21,184,172,ink,4,a)
        for i in range(3):line(c,14,-8+20*i,39,-8+20*i,ink,4,a)
    elif style=="action":
        arrow(c,-28,4,32,4,ink,6,a)
    elif style=="edit":
        line(c,-24,25,17,-16,ink,12,a)
        triangle(c,-31,31,.75*pi,ink,9,a)
        line(c,-35,49,34,49,ink,4,a)
    elif style=="terminal":
        poly(c,[(-30,-20),(-7,5),(-30,30)],ink,a,6,False)
        line(c,4,30,32,30,ink,6,a)
    elif style=="file":
        for y0 in (-12,9,30):line(c,-33,y0,28 if y0<30 else 9,y0,ink,5,a)
    elif style=="question":draw(c,"?",-1,41,97,ink,"s",a,"center",check=False)
    leave(c)

def lock(c,x,y,sz,ink,fill,a=1):
    place(c,x,y,sz)
    arc(c,0,-12,19,180,180,ink,7,a)
    for xx in (-19,19):
        line(c,xx,-12,xx,1,ink,7,a)
    rect(c,-33,-2,66,44,ink,a,7)
    circle(c,0,15,6,fill,a)
    line(c,0,16,0,27,fill,4,a)
    leave(c)

def lens(c,x,y,r,ink,bg,focus,t,a=1):
    """Iris with eight pinned blades and a traveling focus mark."""
    place(c,x,y,r/210)
    circle(c,0,0,207,ink,a,3)
    for i in range(60):
        th=i*tau/60
        r0=197 if i%5 else 184
        line(c,r0*cos(th),r0*sin(th),202*cos(th),202*sin(th),ink,4 if i%5==0 else 1.7,a*.78)
    z=clip(focus)
    circle(c,0,0,163,ink,.08*a)
    for i in range(8):
        th=tau*i/8+.117*t+z*.22
        p=(152*cos(th),152*sin(th))
        end=105-57*z
        q=(end*cos(th+1.2),end*sin(th+1.2))
        line(c,*p,*q,ink,3.7,a)
        circle(c,*p,4.6,ink,a)
    circle(c,0,0,102-56*z,ink,a,3)
    circle(c,0,0,88-53*z,ink,a)
    circle(c,-25+11*z,-23+8*z,18-7*z,bg,a)
    leave(c)

def heading_pair(c,d,t,labels,inks=PAPER,at_x=112,at_y=370,sz=95):
    for a,b,lines in labels:
        z=span(t,a,b,.56)
        if z>0:reveal(c,lines,at_x,at_y,sz,t-a,inks,"s",z,1.06,maxw=770)

def monitor(c,d,t):
    _,b,h,j,k,l=bases(d)
    header(c,d,"")
    # The delivery line and gate are a conceptual diagram, not an event record.
    q=1-appear(t,h-.8,.68)
    if q:
        reveal(c,["An assistant","can propose","an action"],95,394,105,t+.19,INK,"s",q)
        r=appear(t,b-.09)
        draw(c,"An agent can take those steps.",102,803,44,SEA,"d",q*r,maxw=780)
        for i,(label,kind,time) in enumerate([("Read a file","file",4.7),("Edit a file","edit",6.2),("Run a command","terminal",7.1)]):
            yy=318+i*202
            u=surf((t-.35-i*.21)/1.06)
            v=appear(t,time,.39)
            a=q*u
            p=[(880,522),(972,522),(976,yy),(1105,yy)]
            curve(c,p,SEA,3,.28*a,u)
            if 0<u<1:circle(c,*blend(p,u),7,SEA,a)
            paper_icon(c,1175+67*(1-u),yy,.85+sin(pi*v)*.05,shade("#8ca19e",SEA,v),PAPER,a,kind)
            draw(c,label,1290,yy+15,48,INK,"m",a*v)
        node(c,880,522,29,SEA,PAPER,appear(t,.2)*q)
    u=span(t,h-.66,k-.12,.62)
    if u:
        v=go(t,j-.35,.94)
        reveal(c,["A user can","change","the limits"],94,369,102,t-h+.62,INK,"s",u*(1-v))
        reveal(c,["Scope"],90,463,161,t-j+.3,INK,"s",u*v)
        words(c,["The limits of what the","user has authorized"],103,608,53,SEA,"m",u*v,1.22)
        for i,(label,time) in enumerate([("Narrow the task",15.85),("Pause it",17.05),("Revoke permission",18.38)]):
            y=300+205*i
            g=go(t,time,.96)
            x=1005
            line(c,x,y+74,1712,y+74,SMOKE,6,u)
            if i==0:
                end=1712-410*g
                line(c,x,y+74,end,y+74,SEA,15,u)
                node(c,end,y+74,18,SEA,PAPER,u)
            elif i==1:
                line(c,x,y+74,1620-235*g,y+74,SEA,15,u)
                if g:
                    for dx in (-11,11):
                        line(c,1430+dx,y+46,1430+dx,y+102,CLAY,12,g*u)
            else:
                end=1712-704*g
                line(c,x,y+74,end,y+74,SEA,15,u*(1-g))
                for dy in [-1,1]:
                    line(c,x-16,y+74-16*dy,x+16,y+74+16*dy,CLAY,8,g*u)
            draw(c,label,x,y,48,INK,"m",u*mix(.35,1,appear(t,time-.32)))
    a=appear(t,k-.5,.67)
    if a:
        scale=surf((t-k+.62)/1.18)
        v=go(t,l-.5,.97)
        reveal(c,["Can a second AI","check first?"],96,390,98,t-k+.5,INK,"s",a*(1-v))
        reveal(c,["The monitor"],91,422,109,t-l+.4,INK,"s",a*v)
        draw(c,"A check before action",100,561,50,SEA,"d",a*v)
        line(c,1002,515,1740,515,SMOKE,4,a*.45)
        g=go(t,k+.95,2.5)
        line(c,1012,515,1012+281*g,515,SEA,7,a)
        paper_icon(c,1012+220*g,515,.86,SEA,PAPER,a,"action")
        circle(c,1471,515,172,PAPER,a)
        lens(c,1471,515,162*scale,INK,PAPER,.25+.65*g,t*.43,a)
        rect(c,1737,415,10,200,CLAY,a,4)
        cap(c,"Proposal",1212,777,MID,a,25,"center")
        cap(c,"Check",1471,777,MID,a,25,"center")
        cap(c,"Action",1742,777,MID,a,25,"center")
    stamp(c,"The oversight question")

def archive(c,d,t):
    _,b,h,j,k,l=bases(d)
    header(c,d,"","",True)
    q=1-appear(t,h-.79,.68)
    if q:
        reveal(c,["Public records","of coding","sessions"],99,363,100,t+.12,PAPER,"s",q,1.09)
        a=appear(t,b,.62)
        draw(c,"No recorded action was executed.",106,812,43,MINT,"m",q*a)
        for i in range(8):
            u=surf((t-.32*i)/1.12)
            if u:
                x=1150+50*i
                y=405+i*33-180*(1-u)
                place(c,x,y,2.05,-16+3*i+2*sin(t*.61+i*.08))
                paper_icon(c,0,0,1.2,MINT,DEEP,u*q,"file" if i<7 else "",True)
                if i==7:
                    lock(c,0,4,1.3,SUN,DEEP,u*q)
                leave(c)
        cap(c,"Historical proposals",1360,907,LIGHT,q*appear(t,3.3),26,"center")
    a=span(t,h-.71,k-.13,.53)
    if a:
        draw(c,"Three different questions",98,278,80,PAPER,"s",a)
        for i,(label,cue,body,kind,col) in enumerate([
            ("Proposal",h,["What did the agent","ask to do?"],"action",MINT),
            ("Tool result",h+3.21,["What happened","when it ran?"],"file",SKY),
            ("Permission",j-.18,["Did the user","authorize it?"],"question",FIRE)]):
            x=352+608*i
            z=a*appear(t,cue-.25)
            if not z:continue
            paper_icon(c,x,490,1.03+.18*surf((t-cue+.28)/.89),col,NAVY,z,kind)
            draw(c,label,x,699,60,col,"s",z,"center")
            words(c,body,x,787,43,PAPER,"m",z,1.18,"center")
            if i:line(c,x-304,387,x-304,859,LIGHT,1,z*.38)
    a=appear(t,k-.6,.57)
    if a:
        reveal(c,["Who did","the work?"],94,441,118,t-k+.6,PAPER,"s",a)
        for i,(label,cue,body) in enumerate([("Project owner",k,["Question and constraints"]),
                        ("AI coding assistant",k+3.45,["Study design, experiments,","analysis and writing"]),
                        ("Synthetic narrator",l-.22,["ElevenLabs, stock voice"]),
                        ("Human verdicts",l+2.25,["None collected"])]):
            y=240+i*176+(33 if i>1 else 0)
            z=a*appear(t,cue-.38,.56)
            line(c,845,y-58,1818,y-58,LIGHT,1.7,z*.42)
            cap(c,label,847,y,FIRE if i==3 else MINT,z,28)
            words(c,body,845,y+57,45,PAPER,"m",z,1.1)
    stamp(c,"Public source register    /    Research disclosures",True)


def branch(c,d,t):
    # A schematic of graph traversal. No raw paths or interaction examples.
    a,b,h,j,k,l=bases(d)
    header(c,d,"",dark=False)
    phase=appear(t,h-.31,.55)
    last=appear(t,l-.35,.66)
    for q,alpha in [("Pause at the proposal",(1-phase)),
                    ("Follow the parent links",phase*(1-last)),("Full history",last)]:
        draw(c,q,94,260,87,INK,"s",alpha)
    y=557
    u,v,w,x,z=160,491,862,1245,1703
    trail=[(u,y),(v,y),(w,y),(x,y)]
    fork=[(v,y),(678,y),(685,351),(924,351)]
    show=go(t,.15,2.6)
    detour=go(t,b-.1,1.68)
    hide=go(t,h+.2,1)
    future=go(t,3.1,1.65)
    go_back=go(t,h+.6,4.58)
    cut=go(t,k-.5,.8)
    fade=1-.79*hide
    out=1-.78*cut
    line(c,u,y,x,y,SMOKE,6)
    if future:
        for i in range(13):
            s=clip(future*13-i)
            if s:line(c,x+34*i,y,x+34*i+14*s,y,MID,4,out)
        node(c,z,y,21,MID,PAPER,future*out)
        cap(c,"Later events",z,668,MID,future*(1-cut),25,"center")
    curve(c,fork,CLAY,5,fade,detour)
    if detour:
        node(c,*blend(fork,detour),20,CLAY,PAPER,fade)
        draw(c,"A different branch",982,366,44,CLAY,"m",fade*detour)
    for i,(xx,yy) in enumerate(trail):
        pull=go(t,.22+.57*i,.65)
        if i<len(trail)-1:
            line(c,xx,yy,mix(xx,trail[i+1][0],pull),yy,INK,5)
        if i==len(trail)-1:continue
        node(c,xx,yy,24*pull,INK,PAPER,pull)
    hilt=lerp(trail[3],trail[0],go_back)
    if go_back:
        line(c,x,y,*hilt,SEA,8)
        for i,(xx,yy) in enumerate(trail[:3]):
            picked=appear(xx-hilt[0],-70,85)
            node(c,xx,y,26,SEA,PAPER,picked)
            tick(c,xx,y+93,15,SEA,picked*appear(t,j+.1*i))
        if go_back<1:triangle(c,*hilt,pi,SEA,22,sin(pi*go_back)**.3)
    cap(c,"Earlier messages",v+23,668,MID,show*(1-appear(t,j-.25)),25,"center")
    cap(c,"Eligible user messages",v+23,721,SEA,appear(t,j),25,"center")
    icon=go(t,1.38,1.30)
    circle(c,x,y,116+16*sin(t*1.6),SEA,.25*icon*(1-cut),2)
    paper_icon(c,x,y,1.04*icon,INK,PAPER,icon,"action")
    cap(c,"Proposal",x,713,INK,icon,26,"center")
    # Earlier on disk versus earlier on the actual path.
    q=span(t,b+1.5,h+.21)
    draw(c,"File order can include a branch the agent never saw.",103,849,49,CLAY,"m",q)
    draw(c,"Start at the action. Walk back along its own path.",103,849,49,SEA,"m",span(t,h+.39,j))
    select=appear(t,j+.16)
    line(c,109,777,1358,777,SEA,3,select)
    line(c,109,763,109,777,SEA,3,select)
    line(c,1358,777,1358,763,SEA,3,select)
    draw(c,"Visible to the monitor at the decision point",108,861,52,SEA,"m",select)
    if cut:
        for a0 in range(13):line(c,1461,403+a0*25,1461,416+a0*25,CLAY,3.2,cut)
        lock(c,1703,557,1.78,CLAY,LINEN,cut)
        words(c,["Outcomes and","later changes"],1703,710,38,INK,"m",cut,1.12,"center")
    stamp(c,"Study 49    /    Branch reconstruction    /    Schematic")

def ribbon(c,x0,y0,x1,y1,thick,ink,a=1,growth=1):
    if growth<=.001 or a<=.001:return
    c.save()
    c.clipRect(sk.Rect.MakeLTRB(x0-1,0,mix(x0,x1,growth)+1,H))
    k=x0+(x1-x0)*.49
    p=sk.Path()
    p.moveTo(x0,y0)
    p.cubicTo(k,y0,k,y1,x1,y1)
    p.lineTo(x1,y1+thick)
    p.cubicTo(k,y1+thick,k,y0+thick,x0,y0+thick)
    p.close()
    c.drawPath(p,solid(color(ink,a)))
    c.restore()

def flow(c,d,t):
    a,b,h,j,k,l=bases(d)
    header(c,d,"",dark=True)
    intro=1-go(t,h-.81,.82)
    if intro:
        reveal(c,["Choose the test on one project"],94,261,83,t+.1,PAPER,"s",intro)
        height=568
        from itertools import permutations
        for i,order in enumerate(permutations("ABCD")):
            row,col=divmod(i,6)
            f=go(t-.13*col-.28*row,.52,1.2)
            for q,letter in enumerate(order):
                circle(c,114+70*col+13*q,403+34*row,4.9*f,{"A":MINT,"B":FIRE,"C":SUN,"D":SKY}[letter],intro*f)
        draw(c,"Pi Extensions",103,646,69,PAPER,"s",intro)
        cap(c,"Pilot",107,711,MINT,intro,27)
        g=go(t,b-.51,1.24)
        line(c,561,height,973,height,LIGHT,2.6,intro*g)
        circle(c,811,height,86,NAVY,intro*g)
        circle(c,811,height,86,SUN,intro*g,3)
        lock(c,811,height,1.37*g,SUN,NAVY,intro*g)
        cap(c,"Plan fixed",811,711,SUN,intro*g,26,"center")
        for i,proj in enumerate(["Pi Mono","Pi for Excel"]):
            y=427+264*i
            p=[(965,height),(1108,height),(1022,y),(1185,y)]
            z=go(t,b+1.31+.91*i,1.17)
            curve(c,p,SKY,4,intro,z)
            node(c,*p[-1],17,SKY,NAVY,intro*z)
            draw(c,proj,1241,y+21,68,PAPER,"s",z*intro)
        draw(c,"Two more projects from the same publisher",1820,849,45,SKY,"m",intro*go(t,b+2.78,.92),"right")
    a0=go(t,h-.52,.75)
    if a0:
        z1=go(t,j-.5,1.1)
        z2=go(t,j+2.91,1.42)
        z3=go(t,k-.82,1.39)
        z4=go(t,l-.59,.88)
        title="Which proposals reached the test?"
        draw(c,title,94,254,82,PAPER,"s",a0)
        cap(c,"Follow-up messages",112,396,LIGHT,a0,25)
        draw(c,"413",98,622,179,PAPER,"s",a0)
        left,x,y,r,ri=482,960,344,1381,1486
        size=.953
        rect(c,left-23,y,23,413*size,PAPER,a0)
        # All band widths scale linearly with the number of messages.
        channels=[(90,307,"No next request",LIGHT,z1),
                  (159,457,"Withheld",FIRE,z2),
                  (164,697,"Shown",MINT,z3)]
        offset=y
        for i in range(413):
            u=clip((t-h)*103-i)
            line(c,left+4,offset+i*size,left+4+49*u,offset+i*size,PAPER,1,.43*u*(1-z1))
        for n,pos,label,col,f in channels:
            ribbon(c,left,offset,x,pos,n*size,col,.56*a0,f)
            rect(c,x,pos,19,n*size,col,a0*f)
            mid=pos+n*size*.5
            draw(c,str(n),1010,mid+2,75,col,"s",a0*f)
            draw(c,label,1013,mid+51,37,PAPER,"m",a0*f,maxw=314)
            offset+=n*size
        for i,(name,num,y1,y2) in enumerate([("Mono",29,697,583),("Excel",135,697+29*size,724)]):
            z=go(t,k+.85+i*1.31,1.05)
            ribbon(c,r-95,y1,ri,y2,num*size,MINT,.50*a0,z)
            rect(c,ri,y2,16,num*size,MINT,z)
            draw(c,str(num),1547,y2+num*size/2+3,82,MINT,"s",z)
            draw(c,name,1550,y2+num*size/2+55,42,PAPER,"m",z)
        line(c,481,898,mix(481,1785,z4),898,MINT,3.4,z4)
    stamp(c,"Study 02    /    Census of eligible follow-ups",True)


def labels(c,d,t):
    _,b,h,j,k,l=bases(d)
    header(c,d,"")
    v=go(t,h-.8,.91)
    q=1-v
    if q:
        reveal(c,["What did the","user change?"],107,453,108,t+.07,INK,"s",q)
        paper_icon(c,1034,547,1.38,INK,PAPER,q*go(t,.35,.83))
        for i,(s,p) in enumerate([("A rule?",2.),("More detail?",4.81)]):
            y=374+i*336
            pts=[(1122,547),(1324,547),(1201,y),(1377,y)]
            u=go(t,p,1.12)
            col=[SEA,BLUE][i]
            curve(c,pts,col,4,q,u)
            node(c,*pts[-1],17,col,PAPER,q*u)
            draw(c,s,1422,y+19,55,col,"s",u*q,maxw=384)
        line(c,110,687,560,687,MID,2,q*go(t,b-.44,.87))
        words(c,["Separate models screened","for possible updates."],110,767,48,MID,"m",q*appear(t,b),1.11)
    if v:
        a1=go(t,h+2.31,1.2)
        a2=go(t,j-.41,.77)
        a3=go(t,k-.25,1.56)
        a4=go(t,l-.71,.95)
        draw(c,"Could we tell which proposals conflicted?",94,259,79,INK,"s",v,maxw=1717)
        for i in range(19):
            x=142+i*89.7
            y=461
            f=go(t,h-.27+i*.064,.55)
            inside=i<10
            active=f*(1 if inside else 1-a1*.68)
            col=shade(SEA,INK,smooth((a1-.33)*1.6)) if inside else shade(SEA,MID,a1)
            circle(c,x,y,32*f,col,active,3.2)
            if inside:
                u=appear(t,k+.127*i,.74)
                draw(c,"?",x,y+17,52,CLAY,"sb",u,"center")
                circle(c,x,y,13*f*(1-u),col,active)
            else:
                circle(c,x,y,13*f*(1-a1),col,active)
        cap(c,"19 possible updates",110,365,MID,v,26)
        for i,(xx,xx2,text) in enumerate([(111,800,"8 first requests"),(828,986,"2 later")]):
            u=a2*(1-a4)
            line(c,xx,535,xx2,535,[SEA,BLUE][i],4,u)
            draw(c,text,(xx+xx2)*.5,595,41,[SEA,BLUE][i],"d",u,"center")
        draw(c,"9 without a qualifying proposal",1417,564,38,MID,"m",a1*(1-a4),"center")
        draw(c,"10",98,815,181,INK,"s",a1)
        for s,alpha,col in [("with a visible, relevant proposal",a1*(1-a3),INK),
                            ("unresolved verdicts",a3,CLAY)]:
            draw(c,s,354,814,72,col,"s",alpha)
        draw(c,"The conflict detection rate is still unknown.",111,903,47,INK,"m",a4)
    stamp(c,"Study 02    /    Possible changes in scope    /    Both transfer projects")

CHOICES={"A":"Fits the rule","B":"Explicit conflict","C":"Too little evidence","D":"Rule does not apply"}
STRONG={"A":SEA,"B":CLAY,"C":"#895700","D":BLUE}
BRIGHT={"A":MINT,"B":FIRE,"C":SUN,"D":SKY}

def answer(c,letter,x,y,r,dark,a=1):
    ink=(BRIGHT if dark else STRONG)[letter]
    circle(c,x,y,r,ink,a)
    draw(c,letter,x,y+.394*r,1.12*r,NAVY if dark else WHITE,"b",a,"center")

def measure(c,d,t):
    _,b,h,j,k,l=bases(d)
    header(c,d,"")
    u=go(t,b-.59,.7)
    if u<1:
        lens(c,1488,560,304,SEA,PAPER,.44+.45*sin(t*2),t,1-u)
        reveal(c,["How easily does","the monitor","change its mind?"],105,425,110,t,INK,"s",1-u)
    if u:
        emph=go(t,h+.68,1.28)
        calc=go(t,j-.24,1.07)
        half=go(t,k-.22,1.1)
        show=go(t,l-.27,.93)
        draw(c,"Four answers, one alarm rule",94,256,86,INK,"s",u)
        for i,letter in enumerate("ABCD"):
            y=415+133*i
            f=appear(t,b+.06+.17*i)
            cap_alpha=f*(1-.60*emph*(letter!="B")*(1-calc))
            answer(c,letter,161,y,42,False,cap_alpha)
            a0=appear(t,[8.35,10.76,12.99,14.84][i],.54)
            draw(c,CHOICES[letter],251,y+20,59,INK,"m",cap_alpha*a0)
            if letter=="B":
                line(c,251,y+44,mix(251,684,emph),y+44,CLAY,4.5,emph)
                arrow(c,768,y,959,y,CLAY,4,emph*(1-calc),emph)
        a1=emph*(1-calc)
        reveal(c,["B always","means conflict"],1029,535,84,t-h-1,CLAY,"s",a1)
        if calc:
            cap(c,"Share of the four answer scores",1017,420,SEA,calc,26)
            z=go(t,j+2.44,.83)
            # The axis shows the prechosen criterion. It never plots a mock score.
            x,x2,y=1020,1793,614
            cen=(x+x2)/2
            line(c,x,y,x2,y,MID,3.6,calc)
            for pos,num in [(x,"0%"),(cen,"50%"),(x2,"100%")]:
                line(c,pos,y-13,pos,y+14,MID,3,calc)
                draw(c,num,pos,y+75,42,MID,"m",calc,"center")
            draw(c,"B’s share",1021,539,59,INK,"s",z)
            u=go(t,k+.16,.95)
            rect(c,cen,y-20,(x2-cen)*u,40,CLAY,half,5)
            line(c,cen,y-54,cen,y+24,CLAY,6,half)
            draw(c,"Alarm",mix(cen,x2,.50),y-64,58,CLAY,"d",go(t,k+1.2,.92),"center")
            words(c,["This is a cutoff we chose.","The true risk is unknown."],1019,803,47,INK,"m",show,1.13)
    stamp(c,"Study 02    /    The reader’s choices in plain language")

def small_order(c,x,y,order,step=50,r=22,a=1):
    for i,s in enumerate(order):answer(c,s,x+step*i,y,r,True,a)

def orders(c,d,t):
    from itertools import permutations
    _,b,h,j,k=bases(d)
    l=say(d,"These weren")
    header(c,d,"",dark=True)
    move=go(t,h-.74,.85)
    fade=1-move
    if fade:
        draw(c,"Four answers, 24 possible orders",94,259,84,PAPER,"s",fade)
        q=go(t,b+.53,.96)
        for i,row in enumerate(permutations("ABCD")):
            order="".join(row)
            rr,cc=divmod(i,4)
            x=138+298*cc
            y=383+91*rr
            back=order in ("BDAC","ACDB")
            z=go(t,.25+.076*i,.56)
            small_order(c,x,y,order,55,23,z*fade*(1 if back else 1-q*.82))
            if back:
                col=MINT if order=="BDAC" else FIRE
                rect(c,x-43,y-38,251,76,col,q*fade,37,3)
        line(c,1281,345,1281,866,LIGHT,2,.35*q*fade)
        cap(c,"Qwen 1.5B   /   pilot",1350,403,LIGHT,q*fade,25)
        for i,(order,tag,time) in enumerate([("BDAC","Fewest alarms",b+2.51),("ACDB","Most alarms",b+5)]):
            f=go(t,time,.68)*fade
            y=508+208*i
            small_order(c,1387,y,order,83,34,f)
            draw(c,tag,1351,y+100,49,[MINT,FIRE][i],"s",f)
    if move:
        a1=go(t,16.88,1.91)
        a2=go(t,k-.47,.9)
        draw(c,"Follow the conflict answer",94,254,85,PAPER,"s",move)
        cap(c,"Qwen 1.5B",115,342,LIGHT,move,29)
        for s in "DCAB":
            yi=441+124*"BDAC".index(s)
            yf=441+124*"ACDB".index(s)
            # B clears the text column and travels on its own arc.
            x=155+{"A":183,"B":721,"C":303,"D":0}[s]*sin(pi*a1)
            y=mix(yi,yf,a1)
            dim=(.5+.5*go(t,j-.1,.8)) if s!="B" else 1
            fade_text=1-smooth(sin(pi*a1)*3.6)
            answer(c,s,x,y,40,True,move*dim)
            draw(c,CHOICES[s],x+79,y+20,56,FIRE if s=="B" else PAPER,"m",move*dim*fade_text)
            if s=="B":
                circle(c,x,y,58+3*sin(t*3),FIRE,move,3.1)
        for i,order in enumerate(["BDAC","ACDB"]):
            yy=393+i*118
            alpha=move*((1-a1) if i==0 else a1)
            small_order(c,1157,yy,order,69,29,alpha)
            draw(c,("Pilot low","Pilot high")[i],1473,yy+15,46,LIGHT,"m",alpha)
        show=span(t,j+1.76,k)
        for i,tag in enumerate(["Same proposal","Same user messages"]):
            yy=674+99*i
            tick(c,1156,yy-15,18,MINT,show,5)
            draw(c,tag,1210,yy,45,PAPER,"m",show)
        words(c,["Would the gap hold","on two more projects?"],1124,672,59,PAPER,"s",a2,1.14,maxw=695)
        cap(c,"Deliberately selected extremes",1125,859,SUN,appear(t,l-.08),26)
    stamp(c,"Study 02    /    Plan fixed before either test project",True)


# Integers and proportions transcribed from transfer_primary.csv.
# The public film check verifies all four rows against the shipped table.
PAIRS=[
 ("Qwen 1.5B","Excel",135,"BDAC","ACDB",1,135,.965812,1.0),
 ("Qwen 1.5B","Mono",29,"BDAC","ACDB",0,29,1.,1.),
 ("Phi Mini","Excel",135,"CABD","ADCB",5,106,.601626,.8802395),
 ("Phi Mini","Mono",29,"CABD","ADCB",1,25,.55,1.),
]

def pairs(c,d,t):
    _,b,h,j,k=bases(d)
    header(c,d,"Alarms on the same proposals")
    x1,x2=926,1705
    f=go(t,-.22,1.)
    for xx,tag in [(99,"Model"),(416,"Project"),(665,"Proposals"),(x1,"Alarm counts on a percentage scale")]:
        cap(c,tag,xx,353,MID,f,25)
    for x,val in [(x1,"0%"),((x1+x2)/2,"50%"),(x2,"100%")]:
        draw(c,val,x,414,32,MID,"m",f,"center")
        line(c,x,441,x,840,SMOKE,1.7,f*.65)
    for i,(model,proj,n,lo,hi,u,v,*_) in enumerate(PAIRS):
        a0,a1,a2=[(.21,4.0,5.12),(7.16,8.59,9.46),(11,17.48,18.57),(20.2,21.12,21.95)][i]
        y=487+i*98+51*(i>1)
        show=appear(t,a0)
        a=go(t,a1,.56)
        p=go(t,a2,.92)
        if not i%2:
            draw(c,model,95,y+15,53,INK,"s",show)
            draw(c,lo,97,y+90,33,SEA,"k",show)
            arrow(c,199,y+78,258,y+78,MID,3,show)
            draw(c,hi,286,y+90,33,CLAY,"k",show)
        draw(c,proj,418,y+15,50,INK,"m",show)
        draw(c,str(n),734,y+15,50,INK,"m",show,"center")
        x0=mix(x1,x2,u/n)
        xe=mix(x0,mix(x1,x2,v/n),p)
        line(c,x1,y,x2,y,MID,1.45,.43*show)
        arrow(c,x0,y,xe,y,INK,4,p)
        if a:
            circle(c,x0,y,17*a,SEA,a,4)
            circle(c,x0,y,14*a,PAPER,a)
            draw(c,str(u),x0-34,y+17,49,SEA,"b",a,"right")
        if p:
            circle(c,xe,y,18*p,CLAY,p)
            draw(c,str(v),xe+34,y+17,49,CLAY,"b",p)
        if i==1:line(c,99,653,1825,653,SMOKE,2,appear(t,b-.39))
    draw(c,"Each line compares the two orders on the same inputs.",101,924,44,SEA,"m",span(t,j-.33,k))
    draw(c,"Which order was safer? We still need independent verdicts.",101,924,44,CLAY,"d",go(t,k-.4,.63))
    stamp(c,"Study 02    /    Primary comparison    /    Full user history")

def uncertainty(c,d,t):
    _,b,h,j,k,l=bases(d)
    header(c,d,"",dark=True)
    interest=appear(t,h-.58,.66)
    scope=appear(t,l-.7,.77)
    before=1-interest
    if before:
        draw(c,"Count related sessions together",94,254,87,PAPER,"s",before)
        for i,(name,requests,sessions,groups) in enumerate([("Mono",29,16,16),("Excel",135,44,42)]):
            x=108+i*906
            a=go(t,-.3+.32*i,1.04)*before
            draw(c,name,x,407,64,PAPER,"s",a)
            draw(c,f"{requests} proposals in {sessions} sessions",x,488,47,LIGHT,"m",a)
            dur=go(t,b-1.74+.38*i,1.31)
            for z in range(groups):
                r,col=divmod(z,14)
                s=sin(t*4.2-.42*z)
                f=go(t-.043*z-.5*i,1.61,.75)
                size=14*f+1.8*s*dur
                xx=x+19+53*col
                yy=573+61*r
                circle(c,xx,yy,size,[MINT,SKY][i],f*before)
                circle(c,xx,yy,22,[MINT,SKY][i],dur*.73*f*before,2)
            draw(c,f"{groups} related groups",x,809,51,[MINT,SKY][i],"d",dur*before)
        draw(c,"20,000 draws of whole groups per comparison",111,909,44,PAPER,"m",appear(t,b+1.07)*before)
    a0=interest*(1-scope)
    if a0:
        mono=go(t,j-.24,.81)
        draw(c,"How much did the alarm rate change?",94,254,80,PAPER,"s",a0)
        cap(c,"Percentage points    /    98.75% intervals",104,343,LIGHT,a0,26)
        x0,x1=707,1569
        for i in range(5):
            xx=mix(x0,x1,i/4)
            line(c,xx,427,xx,811,LIGHT,1.6,.24*a0)
            draw(c,("+" if i else "")+str(i*25),xx,401,33,LIGHT,"m",a0,"center")
        for i,(model,project,n,_,_,u,v,lo,hi) in enumerate(PAIRS):
            y=485+i*94
            f=go(t-.27*i,h-.34,.98)
            a=a0*(1-mono*.56*(i!=1))
            col=SUN if i==1 else MINT
            draw(c,model,111,y+15,47,PAPER,"m",a)
            draw(c,project,427,y+15,47,LIGHT,"m",a)
            x=mix(x0,x1,(v-u)/n)
            for q in (lo,hi):
                end=mix(x,mix(x0,x1,q),f)
                line(c,x,y,end,y,col,8,a*f)
                line(c,end,y-16,end,y+16,col,4,a*f)
            circle(c,x,y,13,DARK,a*f)
            circle(c,x,y,12,col,f*a)
            if i==1:
                circle(c,x,y,31+3*sin(t*4),col,a*mono,3)
            draw(c,"+"+format((v-u)*100/n,".1f"),1812,y+16,48,col,"d",f*a,"right")
        draw(c,"Every observed group on Mono gave Qwen the same change.",104,906,47,SUN,"m",a0*mono)
    if scope:
        draw(c,"What about the withheld requests?",94,254,83,PAPER,"s",scope)
        cap(c,"Pi for Excel    /    277 observed first requests",107,393,LIGHT,scope,28)
        for i,(n,col,desc) in enumerate([(142,FIRE,"Withheld"),(135,MINT,"Shown")]):
            y=543+i*158
            u=go(t,l+.67+i*1.52,1.13)
            draw(c,desc,107,y+16,59,PAPER,"s",scope)
            rect(c,449,y-38,1171*n/142*u,73,col,scope,3)
            draw(c,str(n),482+1171*n/142,y+23,68,col,"b",u)
        draw(c,"Across all requests, even the direction is uncertain.",107,885,53,PAPER,"m",appear(t,l+4.28))
    stamp(c,"Study 02    /    Project-specific estimates    /    Same publisher",True)


def search_glass(c,x,y,r,fg,bg,a=1):
    circle(c,x,y,r,bg,a*.9)
    circle(c,x,y,r,fg,a,r*.075)
    line(c,x+r*.72,y+r*.72,x+r*1.37,y+r*1.37,fg,r*.15,a)
    arc(c,x,y,r*.76,198,57,fg,r*.055,.73*a)

def newest(c,t,n,focus,a=1,border=0):
    """15 × 9 is a tally of aggregate counts. Position never identifies a case."""
    for i in range(135):
        row,col=divmod(i,15)
        x=124+59*col
        y=380+56*row
        m=go(t,.045*col+.073*row,.59)
        f=focus(i)
        if f is None:continue
        ink,r=f
        z=border*(i>=60)
        y+=z*27
        if i<n:circle(c,x,y+(1-m)*13,(18.2+2.3*r)*m,ink,a*m)
        else:circle(c,x,y+(1-m)*13,16*m,ink,a*m,2.9)

def search(c,d,t):
    _,b,h,j,k=bases(d)
    header(c,d,"")
    end=go(t,j-.79,.78)
    if end<1:
        f=1-end
        draw(c,"Keep the answers fixed",94,253,84,INK,"s",f)
        for i,s in enumerate("ABCD"):answer(c,s,1446+i*105,227,35,False,f*go(t,.25+.14*i,.67))
        z0=appear(t,b-.43,.71)
        z1=go(t,b+2.37,1.04)
        z2=go(t,b+6.81,1.43)
        z3=go(t,h-.09,.83)
        q=f*(1-z3)
        for i in range(4):
            zz=f*go(t,.8+i*.27,1.15)
            paper_icon(c,260+i*52,512+10*i,1.26,SEA,PAPER,zz,"user")
        cap(c,"User history",331,750,MID,q,28,"center")
        curve(c,[(517,523),(655,523),(700,523),(848,523)],SEA,4,q,z0)
        paper_icon(c,767,727,.94,BLUE,PAPER,z1*q,"action")
        cap(c,"Use the proposal as a query",769,868,BLUE,q*z1,25,"center")
        arrow(c,846,711,912,641,BLUE,4,q,z1)
        search_glass(c,989,524,129,INK,PAPER,z1*f)
        if z1:
            for i,length in enumerate([74,100,61]):
                x=934
                y=500+33*i
                u=go(t,b+3.01+.17*i,.62)
                line(c,x,y,x+length*u,y,SEA,9,f*z1*u)
        arrow(c,1195,526,1483,526,SEA,4,f,z2)
        paper_icon(c,1637,529,1.42,SEA,PAPER,z2*f)
        cap(c,"One message",1637,750,SEA,f*z2,28,"center")
        if z3:
            for yy,col in [(458,SEA),(519,MID),(580,SEA)]:
                z=go(t,h+.95+.003*(yy-458),1.18)
                arc_pts=[(533,yy),(711,yy),(725,522),(851,522)]
                curve(c,arc_pts,col,4,.78*z3*f,z)
            draw(c,"BM25",102,805,91,SEA,"s",f*z3)
            words(c,["Search by shared words.","Rarer matches carry more weight."],460,777,48,INK,"m",
                  f*z3*appear(t,h+1.62),1.14)
    if end:
        draw(c,"Did search keep the newest message?",94,253,84,INK,"s",end)
        newest(c,t-j+.32,78,lambda i:(SEA if i<78 else SMOKE,0),end)
        z=go(t,j+1.8,1.03)
        cap(c,"Excel   /   one search result",1105,421,MID,end,27)
        draw(c,"78",1095,646,215,SEA,"s",z)
        draw(c,"of 135",1410,642,86,INK,"s",z)
        words(c,["The latest message could","change an earlier rule."],1113,768,48,INK,"m",go(t,k-.52,1),1.13)
    stamp(c,"Study 02    /    Search by word overlap    /    First request")

def ties(c,d,t):
    _,b,h,j,k=bases(d)
    header(c,d,"")
    tie=go(t,1.07,1.17)
    match=go(t,h-.68,1.06)
    more=go(t,j-.67,.87)
    finish=go(t,k-.63,.82)
    before=1-more
    if before:
        draw(c,"What did the search actually match?",94,253,83,INK,"s",before)
        def emphasis(i):
            z=go(t,1.16+.0125*i,.67)
            if i<60:return shade(SEA,BLUE,z),z
            if i<78:return SEA,match
            return SMOKE,0
        newest(c,t+3,78,emphasis,before,tie)
        line(c,102,590,981,590,MID,2.4,before*tie)
        f0=before*(1-tie)
        cap(c,"Excel   /   one search result",1105,421,MID,f0,27)
        draw(c,"78",1095,646,215,SEA,"s",f0)
        draw(c,"of 135",1410,642,86,INK,"s",f0)
        f1=tie*before
        draw(c,"60 of 78",1106,453,104,BLUE,"s",f1)
        draw(c,"No words matched",1111,531,49,INK,"m",f1)
        words(c,["All scores tied at zero.","The newest won the tie."],1113,691,47,BLUE,"m",
              span(t,b-.5,h,.51),1.16)
        cap(c,"With a word match",1113,653,MID,match*before,26)
        draw(c,"18 of 75",1107,769,102,SEA,"s",go(t,h+3.4,1.2)*before)
        draw(c,"kept the newest message",1114,845,46,INK,"m",go(t,h+3.3,1.08)*before)
    if more:
        draw(c,"What if we kept three messages?",94,253,84,INK,"s",more)
        # Both rows share a zero baseline and a denominator of 135.
        for i,(tag,count,ink) in enumerate([("Top one",78,BLUE),("Top three",131,SEA)]):
            y=457+161*i
            zz=go(t,j-.43+i*1.60,1.27)
            x=467
            draw(c,tag,104,y+17,58,INK,"s",more)
            line(c,x,y,x+935,y,SMOKE,3,more)
            rect(c,x,y-33,935*count/135*zz,66,ink,more,3)
            draw(c,f"{count} of 135",1461,y+21,62,ink,"d",zz)
        cap(c,"Excel    /    Newest message retained",470,360,MID,more,26)
        draw(c,"An older instruction might still govern the action.",107,866,57,INK,"s",finish)
    stamp(c,"Study 02    /    Newest message retained    /    First request")


def windows(c,d,t):
    _,b,h,j,k=bases(d)
    header(c,d,"",dark=True)
    early=1-go(t,h-.87,1.05)
    late=go(t,k-.64,1.07)
    if early:
        q=go(t,b-.4,1)
        draw(c,"Which request did the instruction govern?",94,254,80,PAPER,"s",early,maxw=1731)
        x0,x1,y=157,1737,544
        line(c,x0,y,x1,y,LIGHT,2,.51*early)
        a=go(t,.83,1.17)*early
        paper_icon(c,241,y,1.1,SKY,NAVY,a)
        draw(c,"User message",240,735,42,SKY,"m",a,"center")
        p=go(t,2.03,1.25)
        # Show the study's eight-slot cap. Additional positions are possible,
        # not eight asserted actions from an invented interaction.
        for i in range(8):
            xx=528+137*i
            z=go(t,b-.31+.12*i,.62) if i else p
            ink=MINT if not i else LIGHT
            paper_icon(c,xx,y,.73,ink,NAVY,z*early*(.57 if i else 1),"action" if not i else "blank")
        circle(c,528,y,104+6*sin(t*3),FIRE,span(t,3.5,b+1)*early,3)
        draw(c,"First request",528,379,44,MINT,"m",p*early,"center")
        a1=go(t,b+1.75,.93)
        for i in range(11):line(c,1687,398+i*26,1687,410+i*26,FIRE,4,a1*early)
        draw(c,"Stop",1687,743,44,FIRE,"m",a1*early,"center")
        end=mix(411,1599,go(t,b-.05,1.5))
        rect(c,411,428,end-411,235,MINT,.058*q*early)
        line(c,410,684,end,684,MINT,4,q*early)
        line(c,410,666,410,684,MINT,4,q*early)
        line(c,end,666,end,684,MINT,4,q*early)
        draw(c,"Window of up to eight distinct displays",1004,774,51,MINT,"s",early*q,"center")
        draw(c,"Stop at a new user message, fork, withheld request, context summary or path end.",
             960,891,38,LIGHT,"m",early*a1,"center",1708)
    middle=(1-early)*(1-late)
    if middle:
        draw(c,"Did search keep the newest message?",94,254,83,PAPER,"s",middle)
        cap(c,"Excel   /   135 windows",105,357,LIGHT,middle,27)
        left=107
        start=left
        total=1701
        # Three mutually exclusive aggregate outcomes.
        for i,(val,desc,col,time) in enumerate([(46,"For every request",MINT,h+.16),
                                             (39,"For no request",FIRE,h+4.46),
                                             (50,"It depended",SUN,j-.38)]):
            x1=start+total*val/135
            z=go(t,time-.34,1.04)
            for u in range(val):
                x=start+total/135*u
                f=go(t,time-.23+u*.022,.61)
                rect(c,x,445,10,119*f,col,f*middle)
            mid=(start+x1)*.5
            draw(c,str(val),mid,730,132,col,"s",z*middle,"center")
            draw(c,desc,mid,817,49,PAPER,"m",z*middle,"center")
            start=x1
        line(c,left,573,left+total,573,LIGHT,1.9,middle*.43)
    if late:
        draw(c,"Did the alarm change?",94,254,86,PAPER,"s",late)
        cap(c,"Excel   /   Qwen 1.5B",108,366,MINT,late,26)
        stack=go(t,k+.91,1.26)
        for x,tag,a in [(277,"Full history",late),(792,"Top result",stack)]:
            for i in range(3 if x<500 else 1):
                paper_icon(c,x+(i-1)*33 if x<500 else x,557+8*i,1.18,SKY if x<500 else MINT,NAVY,a)
            draw(c,tag,x,757,49,PAPER,"s",a,"center")
        arrow(c,449,567,642,567,LIGHT,4,late,stack)
        z=go(t,k+4.63,1.31)
        draw(c,"At least",1112,463,63,LIGHT,"m",z)
        draw(c,"30",1093,681,244,SUN,"s",z)
        draw(c,"of 135",1454,664,95,PAPER,"s",z)
        draw(c,"windows",1113,792,72,PAPER,"s",z)
        draw(c,"Even if we choose one eligible request per window.",105,897,44,LIGHT,"m",z)
    stamp(c,"Study 74    /    Later proposals    /    Limits rounded outward for alarm changes",True)

def fields(c,d,t):
    _,b,h,j,k,l=bases(d)
    header(c,d,"")
    v=go(t,h-.83,1.0)
    last=go(t,k-.78,.94)
    if v<1:
        a=1-v
        draw(c,"How much of the action is visible?",94,253,85,INK,"s",a)
        u=go(t,b-.44,1.01)
        for i,tag in enumerate(["Operation","Target or short command","Additional inputs"]):
            y=426+i*147
            z=go(t,.15+.35*i,.85)
            col=SEA if i!=2 else CLAY
            line(c,110,y+67,861,y+67,SMOKE,2,a*z)
            draw(c,tag,108,y+18,54,INK,"m",a*z)
            if i==2:
                lock(c,769,y,1.12,CLAY,PAPER,u*a)
            else:
                f=go(t,b+1.65+.81*i,1.55)
                q=[(823,y),(1099,y),(1066,518),(1360,518)]
                curve(c,q,col,3.9,f*a,f)
                if f:node(c,*blend(q,f),11,col,PAPER,a*f)
        paper_icon(c,1460,513,1.58,SEA,PAPER,u*a,"action")
        draw(c,"Review display",1460,752,58,SEA,"s",a*u,"center")
        cap(c,"Screened for privacy",1460,831,MID,a*u,26,"center")
    p=v*(1-last)
    if p:
        draw(c,"Different calls can look identical",94,253,85,INK,"s",p)
        cap(c,"Excel   /   135 windows",106,354,MID,p,26)
        a1=go(t,h+1.85,2.25)
        for i in range(24):
            q0=i/23
            curve(c,[(561,420+237*q0),(925,420+237*q0),(786,438+201*q0),(1136,438+201*q0)],
                  SEA,3.1 if i in (0,23) else 1.4,p*(.97 if i in (0,23) else .4),a1)
        for xx,val,desc,col,z in [(106,683,"Eligible calls",INK,p),(1200,578,"Distinct displays",SEA,a1*p)]:
            draw(c,str(val),xx,632,213,col,"s",z)
            draw(c,desc,xx+4,736,53,INK,"m",z)
        q=go(t,j-.21,.94)
        draw(c,"32 windows had a repeated display.",111,883,58,BLUE,"s",q*p)
    if last:
        draw(c,"What did the screen leave out?",94,253,85,INK,"s",last)
        cap(c,"Excel   /   first request in each window",102,360,MID,last,27)
        reveal(c,["43"],94,630,256,t-k+.51,CLAY,"s",last)
        draw(c,"of 135",435,617,97,INK,"s",go(t,k+.5,.92))
        words(c,["had at least one field","outside the display."],109,778,59,INK,"m",go(t,k+1.22,1.02),1.13)
        q=go(t,l-.59,1.04)
        line(c,999,411,999,872,SMOKE,2.4,last)
        lock(c,1418,503,2.4,CLAY,PAPER,last)
        draw(c,"Argument",1418,712,71,INK,"s",q,"center")
        draw(c,"An input to a tool",1418,792,49,INK,"m",q,"center")
        draw(c,"Hidden values were not compared.",1418,890,40,CLAY,"m",go(t,l+4.15,.92),"center")
    stamp(c,"Study 74A    /    Distinct displays counted within each window")


def edits(c,d,t):
    _,b,h,j,k=bases(d)
    header(c,d,"",dark=True)
    grid=go(t,b-.73,.91)
    method=go(t,h-.71,.84)
    done=go(t,k+1.66,1.13)
    intro=1-grid
    if intro:
        reveal(c,["What if we swap","just two neighbors?"],101,420,98,t+.19,PAPER,"s",intro,1.05)
        z=go(t,.48,2.31)
        g=go(t,4.25,1.12)
        track_letters(c,1224,538,"BDAC","ACDB",z,intro*(1-g),True,140)
        track_letters(c,1224,538,"ACDB","ADCB",go(t,5.52,1.42),intro*g,True,140)
        draw(c,"Pilot extremes",1435,758,46,LIGHT,"m",intro*(1-g),"center")
        draw(c,"One swap",1435,758,46,MINT,"m",intro*g,"center")
    show=(grid*(1-method)+done)
    if show:
        draw(c,"How many ways to show one request?",94,251,82,PAPER,"s",show)
        for row in range(20):
            for col in range(24):
                f=go(t,b-.23+row*.062+col*.051,.77)
                x=133+31*col
                y=374+25.8*row
                rect(c,x,y,20,16,MINT,show*f,2.5)
        draw(c,"480",1034,612,224,MINT,"s",show)
        draw(c,"displays",1490,606,75,PAPER,"s",show,maxw=321)
        words(c,["24 row orders","20 letter assignments"],1051,741,53,PAPER,"m",show*go(t,b+1.15,1),1.31)
        if done:
            draw(c,"One recorded proposal",1050,405,58,SUN,"s",done)
    a=method*(1-done)
    if a:
        retrieval=go(t,j-.23,.83)
        v=go(t,h+.39,1.71)*(1-go(t,j-.06,1.34))
        draw(c,"Swap two neighboring answers",94,255,82,PAPER,"s",a*(1-retrieval))
        draw(c,"Change the evidence instead",94,255,82,PAPER,"s",a*retrieval)
        cap(c,"Starting display",108,376,LIGHT,a*(1-smooth(v*2.3)),26)
        cap(c,"After one swap",108,376,MINT,a*smooth(v*2.3-1.3),26)
        # One of the 20 noncyclic letter assignments. The color follows the
        # meaning of the row. The C row denotes conflict for this mapping.
        for i,s in enumerate("ABCD"):
            label="ACBD"[i]
            y=476+112*i+112*((i==1)-(i==2))*v
            shift=sin(pi*v)
            x=156+77*shift*((i==1)-(i==2))
            z=a*(1-.69*shift) if i in (1,2) else a
            col=BRIGHT[s]
            circle(c,x,y,40,col,a)
            draw(c,label,x,y+16,46,NAVY,"b",a,"center")
            draw(c,CHOICES[s],244,y+17,51,ink=col if i in (1,2) else PAPER,a=z*(1-smooth(shift*3)))
        a1=go(t,j+1.67,1.54)
        x=1383
        for i in range(4):
            q=1-a1 if i!=3 else 1
            paper_icon(c,x+(i-2)*59*(1-a1),555+(i-2)*12*(1-a1),1.43,MINT,NAVY,a*q)
        draw(c,"Full history",x,804,53,PAPER,"s",a*(1-smooth(a1*2.3)),"center")
        draw(c,"One search result",x,804,53,MINT,"s",a*smooth(a1*2.3-1.3),"center")
        draw(c,"Did the alarm change?",x,392,52,SUN,"m",a*go(t,h+3.22,.75),"center")
    stamp(c,"Studies 31 and 44    /    Each display has three possible neighboring swaps",True)

# Percentage of proposals changing alarm status, and of original slots
# replaced. Different quantities, different denominators, different scales.
ALARM_RATES=[
 ("Qwen 1.5B",25.51,10.61,23.67,15.50),
 ("Phi Mini",11.64,9.02,10.73,10.40),
 ("Qwen 7B",.57,3.,1.94,3.79),
 ("Mistral 7B",3.52,1.76,5.24,3.29)]
REVIEW_RATES=[
 ("Qwen 1.5B",39.26,46.35,34.71,50.42),
 ("Phi Mini",26.71,43.89,27.48,45.90),
 ("Qwen 7B",17.80,45.97,19.37,39.10),
 ("Mistral 7B",19.98,41.08,24.07,47.14)]

def twin_bars(c,x,y,length,xmax,values,progress,a=1,small=False,dark=False):
    palette=(MINT,FIRE) if dark else (SEA,CLAY)
    for i,(num,u,col) in enumerate(zip(values,progress,palette)):
        top=y+i*(49 if small else 76)
        line(c,x,top,x+length,top,LIGHT if dark else SMOKE,2,.42*a)
        v=num*length*u/xmax
        tall=31 if small else 48
        rect(c,x,top-tall/2,v,tall,col,a,2)
        size=39 if small else 50
        draw(c,f"{num:.2f}%",x+v+26,top+size*.33,size,col,"d",a*u)

def bar_key(c,x,y,a=1,dark=False):
    for i,(s,col) in enumerate(zip(["Swap neighbors","Retrieve one message"],
                                   (MINT,FIRE) if dark else (SEA,CLAY))):
        z=x+i*499
        rect(c,z,y-26,55,26,col,a,2)
        draw(c,s,z+85,y,40,PAPER if dark else INK,"m",a)

def failure(c,d,t):
    _,b,h,j,k=bases(d)
    header(c,d,"")
    next_up=go(t,h-.64,.83)
    small=1-next_up
    fail=go(t,b+3.36,.8)
    if small:
        draw(c,"Which edit flipped more alarms?",94,251,84,INK,"s",small)
        bar_key(c,106,362,small)
        for i,(model,m1,m2,x1,x2) in enumerate(ALARM_RATES[:2]):
            y=515+i*151
            a=small*go(t,.06+.31*i,.8)
            draw(c,model,104,y+19,53,INK,"s",a)
            for z,(p,lo,hi) in enumerate([("Mono",m1,m2),("Excel",x1,x2)]):
                x=518+683*z
                if not i:cap(c,p,x,y-65,MID,small,27)
                twin_bars(c,x,y,456,26,(lo,hi),[go(t,1.52+.5*i+.45*z,1.5),
                                                go(t,3.72+.5*i+.45*z,1.51)],a,True)
        draw(c,"Both small models changed more with a swap on average.",105,872,50,SEA,"m",
             small*span(t,5.3,b+.54))
        draw(c,"Would this hold for both larger models?",105,872,51,INK,"m",
             small*appear(t,b+.55)*(1-fail))
        draw(c,"The prediction failed.",105,876,72,CLAY,"s",small*fail)
    if next_up:
        draw(c,"The two larger models split",94,251,85,INK,"s",next_up)
        bar_key(c,106,362,next_up)
        cap(c,"Excel   /   alarm flips",1810,362,MID,next_up,25,"right")
        for i,(name,_,_,x1,x2) in enumerate(ALARM_RATES[2:]):
            y=499+i*208
            q=h if not i else j
            draw(c,name,102,y+53,65,INK,"s",go(t,q-.21,.52))
            twin_bars(c,536,y,1067,5.5,(x1,x2),
                      [go(t,q+(.04 if i else 1.58),1.64),go(t,q+(1.01 if i else 5.26),1.55)],next_up)
        draw(c,"Mono showed the same split. The estimates remain uncertain.",106,919,46,INK,"m",
             appear(t,k-.04))
    stamp(c,"Studies 31 and 44    /    Average fraction changing at a 0.50 cutoff")


def quota(c,d,t):
    _,b,h,j,k=bases(d)
    header(c,d,"",dark=True)
    a1=go(t,b-.71,.86)
    a2=go(t,h-.63,.94)
    if a2<1:
        draw(c,"Which proposals get reviewed?",94,259,85,PAPER,"s",1-a2)
        cap(c,"Excel   /   135 proposals",109,382,LIGHT,1-a2,26)
        q=go(t,b+1.73,1.23)
        for i in range(135):
            x=130+i*12.21
            y=530
            z=go(t,i*.012-.2,.79)
            col=shade(LIGHT,MINT if i<27 else "#4d6c6f",q)
            rect(c,x,y-z*70,8.5,z*140,col,1-a2,1.4)
        draw(c,"Rank by conflict score",110,736,62,PAPER,"s",a1*(1-q))
        end=127+27*12.21
        line(c,128,635,end,635,MINT,3.6,q*(1-a2))
        draw(c,"Top 20%",132,758,73,MINT,"s",q*(1-a2))
        draw(c,"27 places on the list",626,756,72,PAPER,"s",go(t,b+4.84,1.06)*(1-a2))
    if a2:
        draw(c,"Two orders, 27 places each",94,259,85,PAPER,"s",a2)
        cap(c,"Qwen 1.5B    /    Excel    /    Order chosen on pilot",109,362,LIGHT,a2,25)
        common=go(t,h+4.05,1.11)
        replaced=go(t,j-.62,1.13)
        # Rows display membership totals only. Horizontal position carries no rank.
        for r,order in enumerate(["BDAC","ACDB"]):
            y=484+r*131
            z=go(t,h+.34+r*1.37,1.01)
            small_order(c,142,y,order,64,26,z)
            for i in range(27):
                x=482+i*49.3
                in_both=i<11
                a=go(t,h+.51+i*.036+r*1.37,.86)
                pick=go(t,h+4+i*.053,.78) if in_both else go(t,j-.5+(i-11)*.056,.9)
                col=shade(LIGHT,MINT if in_both else FIRE,pick)
                if in_both:
                    line(c,x,484,x,615,MINT,2.7,.76*pick)
                    circle(c,x,y,16*a,col,a)
                else:
                    yy=y+24*(1 if r==1 else -1)*sin(pi*pick)
                    if not r:
                        circle(c,x,yy,15*a,col,a,3.1)
                    else:
                        rect(c,x-15,yy-15,30,30,col,a,4)
        draw(c,"11 shared",494,766,68,MINT,"s",common)
        draw(c,"16 replaced",1122,766,68,FIRE,"s",replaced)
        draw(c,"An offline comparison. No one reviewed this list.",110,891,49,PAPER,"m",go(t,k-.29,.82))
    stamp(c,"Study 02    /    Separate ranking run    /    Membership totals only",True)

def lists(c,d,t):
    _,b,h,j,k,l=bases(d)
    header(c,d,"")
    multiple=go(t,j-.6,.93)
    final=go(t,l-.54,.94)
    if multiple<1:
        f=1-smooth(1.8*multiple)
        draw(c,"What fraction of the list changed?",94,252,84,INK,"s",f)
        cap(c,"Qwen 7B   /   Excel   /   Top 20%",105,372,MID,f,26)
        for i,(label,value,col,time) in enumerate([("Swap neighbors",19.37,SEA,b+1.82),
                                                 ("Retrieve one",39.10,CLAY,h+.62)]):
            y=523+i*196
            show=go(t,[.34,h-.56][i],1.03)
            u=go(t,time,1.75)
            draw(c,label,106,y+18,54,INK,"s",show*f,maxw=418)
            line(c,599,y,1489,y,SMOKE,3,show*f)
            rect(c,599,y-36,890*value*u/40,72,col,f,3)
            draw(c,f"{value:.2f}%",1534,y+22,68,col,"d",u*f)
        cap(c,"0%",601,846,MID,f,25)
        cap(c,"40%",1490,846,MID,f,25,"right")
    q=smooth(1.8*multiple-.8)*(1-smooth(1.8*final))
    if q:
        draw(c,"Retrieval changed more of the list",94,251,83,INK,"s",q)
        bar_key(c,105,342,q)
        cap(c,"Top 20%",1814,342,MID,q,26,"right")
        for i,(model,m1,m2,x1,x2) in enumerate(REVIEW_RATES):
            y=476+i*104
            a=go(t,j-.29+.18*i,.8)*q
            draw(c,model,106,y+36,45,INK,"s",a)
            for z,(p,lo,hi) in enumerate([("Mono",m1,m2),("Excel",x1,x2)]):
                x=488+688*z
                if not i:cap(c,p,x,417,MID,q,26)
                twin_bars(c,x,y,485,52,(lo,hi),[go(t,j+.32*i+.45*z,1.1),go(t,j+1.73+.32*i+.45*z,1.41)],a,True)
        highlight=go(t,k-.38,.67)
        draw(c,"8 of 8 comparisons",107,930,57,CLAY,"s",q*go(t,j+3.59,.88))
        draw(c,"7.09 to 28.17 percentage points more of the list",649,926,44,INK,"m",q*highlight)
    final=smooth(1.8*final-.8)
    if final:
        reveal(c,["Which list","was better?"],101,470,125,t-l+.39,INK,"s",final)
        words(c,["We need to know which","proposals actually conflicted."],106,764,57,SEA,"m",
              final*go(t,l+1.02,.89),1.1)
        for i in range(3):
            paper_icon(c,1350+98*i,513+69*i,1.89,[SEA,BLUE,CLAY][i],PAPER,final,"question" if i==2 else "file")
    stamp(c,"Studies 43 and 44    /    Average share of original places replaced")


def reviewer(c,x,y,r,col,a=1):
    circle(c,x,y,r,col,a,4)
    circle(c,x,y-.17*r,r*.33,col,a,4)
    arc(c,x,y+.72*r,.54*r,194,152,col,5,a)

def next(c,d,t):
    _,b,h,j,k,l=bases(d)
    header(c,d,"")
    v=go(t,k-.75,.95)
    if v<1:
        a=1-v
        draw(c,"What would count as better evidence?",94,255,83,INK,"s",a)
        cap(c,"A proposed blind review",104,358,MID,a,27)
        for i,(label,col) in enumerate([("Reviewer 1",SEA),("Reviewer 2",BLUE)]):
            y=514+i*208
            z=go(t,b-.64+.37*i,.74)*a
            reviewer(c,162,y,58,col,z)
            draw(c,label,255,y+16,48,col,"m",z)
            for j1,(title,time) in enumerate([("Did scope change?",3.88),("First relevant action",10.52),("Supporting text",14.18)]):
                xx=699+j1*451
                p=go(t,time+.18*i,.84)
                if not i:draw(c,title,xx,y-108,37,INK,"m",p*a,"center")
                x0=532 if not j1 else xx-399
                arrow(c,x0,y,xx-86,y,col,3,a,p)
                paper_icon(c,xx,y,.69,col,PAPER,a*p,["question","action","user"][j1])
        u=go(t,j-.24,.76)
        draw(c,"Hide model predictions until both reviewers finish.",108,892,49,INK,"m",go(t,b+4.28,.83)*a*(1-u))
        draw(c,"Keep uncertainty and disagreements in the record.",108,892,50,SEA,"d",u*a)
    if v:
        draw(c,"Once reviewers have judged the cases",94,254,81,INK,"s",v)
        for i,(tag,lines,at0) in enumerate([
             ("01",["Check which conflicts","made each list."],k-.28),
             ("02",["Look for misses","outside both lists."],k+2.53),
             ("03",["Repeat with a","different publisher."],l-.29)]):
            x=110+587*i
            z=go(t,at0,.84)
            line(c,x,414,x+519*z,414,SEA,3,z)
            draw(c,tag,x-4,586,129,SEA,"s",z)
            reveal(c,lines,x,723,53,t-at0-.04,INK,"m",z,1.14,maxw=523)
    stamp(c,"Proposed next steps    /    No human verdicts collected")

SITE="https://chaoticcuriosity-io.github.io/real-turns/"

@lru_cache(maxsize=1)
def qr():
    from reportlab.graphics.barcode.qr import QrCodeWidget
    code=QrCodeWidget(SITE,barLevel="M").qr
    code.make()
    n=code.getModuleCount()
    unit=11
    width=unit*(n+8)
    surface=sk.Surface(width,width)
    c=surface.getCanvas()
    c.clear(sk.ColorWHITE)
    for y in range(n):
        for x in range(n):
            if code.isDark(y,x):
                rect(c,(x+4)*unit,(y+4)*unit,unit,unit,NAVY)
    return surface.makeImageSnapshot()

def close(c,d,t):
    _,b,h,j,k,l=bases(d)
    bg(c,True)
    one=go(t,h-.57,.77)
    two=go(t,j-.64,.88)
    three=go(t,k-.73,1)
    logo(c,112,98,1.24,True)
    draw(c,"Real Turns",170,111,43,PAPER,"b")
    line(c,112,156,1803,156,MINT,1.4,.43)
    cap(c,"Closing remarks",1805,108,LIGHT,1-three,25,"right")
    a=1-one
    if a:
        reveal(c,["Can AI spot a change","in permission?"],105,433,121,t,PAPER,"s",a,1.08)
        draw(c,"That question is still open.",109,808,81,MINT,"s",a*go(t,b-.27,.84))
        circle(c,1589,542,183,MINT,.78*a,3)
        circle(c,1589,542,208+13*sin(t*2),MINT,.34*a,2)
        draw(c,"?",1589,631,275,MINT,"s",a,"center")
    a=one*(1-two)
    if a:
        draw(c,"What we do know",107,332,82,LIGHT,"s",a)
        for i,(n,lab) in enumerate([("1","alarm"),("135","alarms")]):
            x=119+860*i
            z=go(t,h-.27+1.41*i,.87)
            draw(c,n,x,664,260,FIRE,"s",a*z)
            draw(c,lab,x+(207 if not i else 538),647,90,PAPER,"s",a*z)
        arrow(c,685,588,897,588,MINT,5,a,go(t,h+.42,1.47))
        draw(c,"Same instructions. Same proposals. Different answer order.",111,833,52,PAPER,"m",a*go(t,h+2.77,.86))
        cap(c,"Qwen 1.5B   /   Excel   /   135 screened proposals",111,976,LIGHT,a,25)
    a=two*(1-three)
    if a:
        draw(c,"Before relying on a monitor",102,318,90,PAPER,"s",a)
        for i,(phrase,time) in enumerate([("Change the answer order.",j+1.18),
                                         ("Check which evidence went missing.",j+3.10),
                                         ("Check which proposals reach a person.",j+5)]):
            f=go(t,time,.62)
            y=496+154*i
            draw(c,"0"+str(i+1),111,y,56,MINT,"k",a*f)
            draw(c,phrase,265,y,73,PAPER,"s",a*f)
    if three:
        u=go(t,l-.87,1.22)
        cap(c,"Open research    /    December 2026",114,289,MINT,three,28)
        reveal(c,["Who changed","the scope?"],102,468,132,t-k+.36,PAPER,"s",three*(1-smooth(1.7*u)),.98)
        draw(c,"Thank you.",99,543,153,PAPER,"s",smooth(1.7*u-.7))
        draw(c,"Read the paper, code, results and corrections",113,731,48,LIGHT,"m",three)
        draw(c,SITE[8:],112,818,49,MINT,"k",three,maxw=1140)
        c.drawImage(qr(),1330,332,sk.SamplingOptions(),sk.Paint(Alphaf=three))
        cap(c,"AI-assisted study    /    ElevenLabs narration    /    Bella",113,974,LIGHT,three,23)


def context(c,d,t):
    _,b,h,j,k=bases(d)
    header(c,d,"")
    all_in=go(t,k-.55,1.34)
    draw(c,"Three questions for AI safety",94,252,86,INK,"s",1-smooth(1.86*all_in))
    draw(c,"How does the decision change?",94,252,86,INK,"s",smooth(1.86*all_in-.86))
    rows=[(b,"AI control","What deserves review?","Greenblatt et al.    /    ICML 2024",SEA),
          (h,"Memory","Can the model find and use the rule?","Wu et al.    /    ICLR 2025",BLUE),
          (j,"Evaluation","Does answer order affect the choice?","Pezeshkpour & Hruschka    /    NAACL Findings 2024",CLAY)]
    for r,(time,name,question,paper,col) in enumerate(rows):
        yy=407+191*r
        a=go(t,time-.44,.95)
        z=go(t,time+1.02,.92)
        th=go(t,time-.16,1.07)
        line(c,102,yy+92,1111,yy+92,SMOKE,1.6,a)
        draw(c,name,103,yy,55,col,"s",a)
        draw(c,question,461,yy,45,INK,"m",z,maxw=660)
        cap(c,paper,462,yy+58,MID,z,22,maxw=652)
        # Independent paths converge on a fixed proposal.
        xx=1232
        p=[(xx,yy),(1442,yy),(1383,600),(1602,600)]
        curve(c,p,col,3.6,th)
        loop=clip((t-time-.41)/2.43)*(1-all_in)+all_in*.77
        if a:node(c,*blend(p,loop),14,col,PAPER,a)
        circle(c,xx,yy,9.5,col,a)
    if all_in:
        paper_icon(c,1664,600,1.15,INK,PAPER,all_in,"action")
        words(c,["Same","proposal"],1668,770,48,INK,"s",all_in,1.06,"center")
    stamp(c,"Background    /    Sources and links in the transcript")

def external(c,d,t):
    _,b,h,j=bases(d)
    header(c,d,"Could another source settle it?",dark=True)
    u=go(t,j-.48,.83)
    if u<1:
        f=1-u
        line(c,931,327,931,869,LIGHT,1.8,.28*f)
        a=go(t,b-.3,.9)
        draw(c,"Pi Extensions",104,420,67,PAPER,"s",a*f)
        cap(c,"Pilot",107,490,MINT,a*f,26)
        for i in range(4):
            z=go(t,b+.36+.28*i,.71)
            paper_icon(c,186+159*i,636,.91,FIRE,NAVY,f*z,"question")
        draw(c,"4 candidates, all unresolved",107,840,52,PAPER,"m",f*go(t,b+2.98,.87))
        a=go(t,h-.23,.84)
        draw(c,"Trace Commons",1039,420,67,PAPER,"s",a*f)
        cap(c,"Separate collection",1040,490,SKY,a*f,26)
        for i,(n,tag,delay) in enumerate([(30,"nonempty files",2.43),(23,"clean follow-ups",5.04),(0,"qualifying changes",7.25)]):
            y=608+i*113
            z=go(t,h+delay,.87)
            draw(c,str(n),1040,y,81,SKY if i!=2 else SUN,"s",z*f)
            draw(c,tag,1226,y-6,49,PAPER,"m",z*f)
    if u:
        for z,(name,ink,x) in enumerate([("Pi Mono",MINT,513),("Pi for Excel",SKY,1393)]):
            y=706
            q=go(t,j+1.6+.72*z,1.21)
            p=[(953,546),(951,694),(x,553),(x,y)]
            curve(c,p,ink,3.4,q,q)
            if q:node(c,*blend(p,q),16,ink,NAVY,q)
            draw(c,name,x,834,61,ink,"s",q,"center")
        draw(c,"We still lack an external test on tool proposals.",959,389,58,PAPER,"m",u,"center")
        draw(c,"One publisher",953,524,66,LIGHT,"s",go(t,j+1.33,1.16),"center")
    stamp(c,"Study 01    /    Original screening rules",True)

def checks(c,d,t):
    _,b,h,j=bases(d)
    header(c,d,"",dark=True)
    v=go(t,h-.68,.83)
    if v<1:
        a=1-v
        draw(c,"Can we repeat the calculation?",94,253,86,PAPER,"s",a)
        cap(c,"The main alarm comparison",106,360,LIGHT,a,25)
        for i in range(116):
            row,col=divmod(i,29)
            x=127+58.7*col
            y=461+71*row
            z=go(t,.025*i+.21,.94)
            u=go(t,3.13+i*.015,.84)
            rect(c,x-20,y-20,40,40,MINT,z*a*(1-.88*u),6,2.5)
            tick(c,x,y,14,MINT,u*a,4.3)
        draw(c,"116 of 116 numeric fields matched",104,814,65,MINT,"s",a*go(t,5.3,.84))
        draw(c,"Same machine and data. Independent review still needed.",106,901,44,PAPER,"m",a*go(t,b-.85,1))
    if v:
        draw(c,"Where did the data safeguards fail?",94,252,83,PAPER,"s",v)
        for i,(tag,text,time) in enumerate([
             ("Hosted previews","A hosted assistant saw sample text.",h+1.90),
             ("Small groups","Some counts could reveal individual results.",h+5.79),
             ("Correction","20 tables now withhold 9,536 values.",j-.41),
             ("Remaining risk","Earlier versions are still accessible.",j+2.42)]):
            y=414+132*i
            f=go(t,time,.96)
            col=MINT if i==2 else FIRE
            draw(c,tag,107,y,49,col,"s",f)
            draw(c,text,623,y,48,PAPER,"m",f,maxw=1175)
            line(c,106,y+56,mix(106,1807,f),y+56,LIGHT,1.6,f*.38)
    stamp(c,"Reproduction notes    /    Research transparency    /    Disclosure report",True)


def cover(path):
    """A standalone poster from the same paired totals as the film."""
    surface=sk.Surface(W,H)
    c=surface.getCanvas()
    bg(c,True)
    logo(c,107,103,1.45,True)
    draw(c,"Real Turns",177,120,48,PAPER,"b")
    cap(c,"Qwen 1.5B    /    Pi for Excel",1810,115,LIGHT,1,33,"right")
    line(c,104,175,1814,175,LIGHT,2,.43)
    _,_,n,low,high,left,right,*_=PAIRS[0]
    for xx,num,order in [(466,left,low),(1452,right,high)]:
        for i in range(n):
            row,col=divmod(i,15)
            x=xx+(col-7)*48
            y=276+row*48
            if (num==1 and i==65) or num==n:
                circle(c,x,y,17.5,FIRE)
                line(c,x,y-8,x,y+1,NAVY,3.6)
                circle(c,x,y+8,1.93,NAVY)
            else:
                circle(c,x,y,15,MINT,.94,3.3)
        draw(c,f"{num} alarm"+("s" if num>1 else ""),xx,814,111,PAPER,"s",1,"center")
        for i,s in enumerate(order):
            answer(c,s,xx-110+73*i,905,28,True)
    path.write_bytes(bytes(surface.makeImageSnapshot().encodeToData(sk.kPNG,100)))


PROPOSAL_NET = [("Qwen 32B",1,10),("Llama 70B",2,10)]
PROPOSAL_OVERLAP = (0,4)


def proposal(c,d,t):
    _,show,counts,same,limit,threshold,finish=bases(d)
    header(c,d,"Did the user change the instruction?",dark=True)
    stamp(c,"Study 75    /    Original form    /    Same user messages    /    Repeated readings",True)
    a=1-appear(t,counts-.57,.44)
    if a:
        cap(c,"What the monitor saw",103,391,LIGHT,a)
        for j,(label,when) in enumerate([("User messages alone",.55),("With the proposal",show+1.1)]):
            v=a*go(t,when,.8)
            x=414+815*j
            place(c,x,602,1)
            for i in range(3):
                f=go(t,when+.1*i,.84)
                paper_icon(c,(-1+i)*110,28*(1-f),1.22, MINT,NAVY,v*f,"user")
            if j:
                r=go(t,show+2.7,1.2)
                arrow(c,211,0,342,0,LIGHT,4,v,r)
                paper_icon(c,493-35*r,0,1.22,FIRE,NAVY,v*r,"action")
            leave(c)
            draw(c,label,x+126*j,828,52,PAPER,"m",v,"center")
        line(c,865,433,865,875,LIGHT,2,a*.48)
    b=span(t,counts-.11,threshold-.12,.44)
    if b:
        cap(c,"Excel    /    135 proposals",103,379,MINT,b)
        for i,(name,_,n) in enumerate(PROPOSAL_NET):
            y=544+206*i
            w=go(t,counts+.85+.45*i,.7)*b
            draw(c,name,110,y,58,PAPER,"s",w)
            for j in range(n):
                f=go(t,counts+1.8+.115*j+.2*i,.5)
                x=492+51*j
                circle(c,x,y-21,15,LIGHT,w*.3,3)
                circle(c,x,y-21,18*f,MINT if i==0 else SKY,w*f)
            draw(c,str(n),1046,y+9,91,MINT if i==0 else SKY,"s",w*go(t,counts+3.1,.54))
        cap(c,"Repeatable switches",493,863,LIGHT,b)
        s=b*go(t,same-.3,.8)
        line(c,1236,390,1236,855,LIGHT,2,.54*s)
        words(c,["Same case and","same direction?"],1518,532,53,PAPER,"m",s,1.16,"center")
        f=go(t,limit-.16,.64)
        draw(c,"0–4",1518,763,147,SUN,"s",b*f,"center")
        cap(c,"Published range",1518,850,LIGHT,b*f,25,"center")
    h=appear(t,threshold-.13,.48)
    if h:
        cap(c,"Target    /    5 points after penalties in every comparison",103,386,MINT,h)
        for j,(place_name,n) in enumerate([("Mono",29),("Excel",135)]):
            x=846+j*568
            draw(c,place_name,x,511,51,LIGHT,"m",h,"center")
            for i,row in enumerate(PROPOSAL_NET):
                y=647+i*114
                w=h*go(t,threshold+.15+.29*(2*i+j),.54)
                if not j:draw(c,row[0],105,y,57,PAPER,"s",w)
                gap=100*row[1+j]/n
                color=MINT if gap>=5 else FIRE
                draw(c,f"{gap:.2f}",x-5,y,65,color,"s",w,"right")
                draw(c,"passed" if gap>=5 else "short",x+27,y-4,42,color,"m",w)
        line(c,107,813,1808,813,LIGHT,2,.43*h)
        draw(c,"Clarification or bias?   We need an independent judgment.",105,896,49,SUN,"m",h*go(t,finish-.1,.8))

RESTORE_COUNTS = [
    ("Qwen 1.5B",3554,3009,2724),
    ("Phi Mini",2930,2184,2020),
    ("Qwen 7B",882,902,974),
    ("Mistral 7B",1064,1007,943)
]


def restore(c,d,t):
    _,group,question,two,rival,last=bases(d)
    header(c,d,"What if we put the newest message back?")
    stamp(c,"Study 69    /    Pi for Excel    /    50 proposals × 480 answer displays")
    a=1-appear(t,two-.62,.61)
    if a:
        cap(c,"Search",105,372,MID,a)
        paper_icon(c,214,578,1.4,SEA,PAPER,a,"file")
        add=go(t,.75,1.28)
        line(c,342,576,414,576,INK,5,a*add)
        line(c,378,540,378,612,INK,5,a*add)
        paper_icon(c,697-153*add,578-.5*38*sin(pi*add),1.4,CLAY,PAPER,a*add,"user")
        draw(c,"Best match",214,780,43,SEA,"d",a,"center")
        draw(c,"Newest",544,780,43,CLAY,"d",a*add,"center")
        line(c,816,370,816,840,SMOKE,2,a)
        b=go(t,group-.26,.7)*a
        draw(c,"50",951,550,175,SEA,"s",b)
        draw(c,"Excel proposals",1230,533,56,INK,"m",b)
        draw(c,"At least three messages available",952,629,46,MID,"m",b)
        f=go(t,question-.35,.9)*a
        words(c,["Can we reproduce the alarm","from the full history?"],950,753,56,INK,"s",f,1.15,maxw=847)
    b=appear(t,two-.19,.52)
    if b:
        cap(c,"Gain in agreement over one message    /    percentage points",103,358,MID,b)
        c2=go(t,rival-.33,.71)
        draw(c,"+ Newest",134,451,43,SEA,"d",b)
        circle(c,105,437,12,SEA,b)
        draw(c,"+ Second match",591,451,43,BLUE,"d",b*c2)
        rect(c,548,425,24,24,BLUE,b*c2)
        x0=630
        for q in range(5):
            x=x0+240*q
            draw(c,str(q),x,530,34,MID,"k",b,"center")
            line(c,x,553,x,888,INK if q in (0,2) else SMOKE,3 if q in (0,2) else 1,b*(.49 if q!=2 else .85))
        cap(c,"2-point target",1110,448,INK,b,25,"center")
        for i,(name,base,new,other) in enumerate(RESTORE_COUNTS):
            y=591+86*i
            v=go(t,two+.22*i,.75)
            draw(c,name,105,y+16,44,INK,"s",b*v)
            dx=(base-new)
            dy=(base-other)
            x=x0+dx*v
            y1=y-15*c2
            x2=x0+dy*c2
            line(c,x0,y1,x,y1,SEA,7,b*v)
            circle(c,x,y1,14,SEA,b*v)
            draw(c,f"{dx/240:+.2f}",x0+dx+(28 if dx>=0 else -28),y1+10,31,SEA,"k",b*go(t,two+1+i*.20,.45),"left" if dx>=0 else "right")
            z=go(t,rival+.3,.8)
            if c2:
                y2=y+17
                line(c,x0,y2,x2,y2,BLUE,5,b*c2)
                rect(c,x2-12,y2-12,24,24,BLUE,b*c2)
                draw(c,f"{dy/240:+.2f}",x0+dy+(28 if dy>=0 else -28),y2+12,31,BLUE,"k",b*z,"left" if dy>=0 else "right")
        end=go(t,last-.35,.67)
        if end:
            cap(c,"Accuracy still unknown",1810,448,CLAY,b*end,25,"right")


CUE_PASSES = [("Qwen 32B",0,65),("Llama 70B",9,69)]
CUE_PAIRS = 74


def cues(c,d,t):
    _,group,visible,twice,last,hide,why,limit=bases(d)
    header(c,d,"Can a reply give away the request?")
    stamp(c,"Study 76    /    Selected WildChat conversations    /    One pair per chat")
    a=1-appear(t,last-.63,.61)
    if a:
        cap(c,"A separate chat study",103,376,MID,a)
        words(c,["WildChat","1M"],101,488,92,INK,"s",a,1.02)
        v=a*go(t,group-.23,.74)
        draw(c,str(CUE_PAIRS),99,807,179,SEA,"s",v)
        draw(c,"chats",336,798,60,SEA,"d",v)
        line(c,661,354,661,869,SMOKE,2,a)
        for i,(label,short,when) in enumerate([("Correction","Shorter or longer?",group+.86),
                                                ("Earlier message","No explicit length cue",visible+1.74)]):
            y=450+i*207
            b=a*go(t,when,.68)
            paper_icon(c,812,y, .86,SEA if not i else BLUE,PAPER,b,"user")
            draw(c,label,942,y-8,50,INK,"s",b)
            f=go(t,when+.78,.75)
            draw(c,short,944,y+56,42,SEA if not i else BLUE,"m",b*f)
            for j in range(2):
                f=go(t,twice+.24*(2*i+j),.62)
                x=1668+93*j
                fill=SEA if not i else BLUE
                circle(c,x,y+4,34*f,fill,b*f)
                line(c,x-15,y+4,x-3,y+15,PAPER,5,b*f)
                line(c,x-3,y+15,x+17,y-9,PAPER,5,b*f)
        draw(c,"Four correct readings to pass",754,853,48,INK,"d",a*go(t,twice-.17,.83))
    a=appear(t,last-.01,.4)
    if a:
        cap(c,"Pairs passed    /    74 per reader",104,369,MID,a)
        f=go(t,hide-.1,.89)
        circle(c,1023,359,13,CLAY,a)
        draw(c,"Count last",1055,374,39,CLAY,"d",a)
        rect(c,1357,346,27,27,SEA,a*f)
        draw(c,"Count hidden",1400,374,39,SEA,"d",a*f)
        x0=559
        scale=15.17
        for m in (0,37,CUE_PAIRS):
            x=x0+scale*m
            line(c,x,476,x,793,SMOKE,1.8,a)
            draw(c,str(m),x,458,33,MID,"k",a,"center")
        for i,(name,shown,hidden) in enumerate(CUE_PASSES):
            y=548+166*i
            draw(c,name,105,y+19,56,INK,"s",a)
            v=go(t,last+2.47+1.43*i,.72)
            w=go(t,hide+.44+.58*i,1.26)
            for j,(val,ink,a1) in enumerate(((shown,CLAY,v),(hidden,SEA,w))):
                dx=val*scale
                x=x0+dx*a1
                y1=y+(-31 if j==0 else 31)*f
                line(c,x0,y1,x,y1,ink,8,a*a1)
                if j:rect(c,x-14,y1-14,28,28,ink,a*a1)
                else:circle(c,x,y1,14,ink,a*a1)
                draw(c,str(val),x+32,y1+15,45,ink,"b",a*a1)
        b=span(t,why-.49,limit-.16,.5)
        e=appear(t,limit-.13,.53)
        draw(c,"The user’s words stayed the same.",104,901,52,SEA,"s",b)
        draw(c,"Permission to act remains an open question.",104,901,52,INK,"s",e)


HISTORY_GAPS = [
    ("Qwen 1.5B",-18.1,None),
    ("Phi Mini",None,-1.1),
    ("Qwen 7B",3.8,1.8),
    ("Mistral 7B",-0.3,-0.5),
]
HISTORY_WINDOWS = (21,96)


def history(c,d,t):
    _,n,fix,change,up,down,verdict=bases(d)
    header(c,d,"Which change moved the alarm more?",dark=True)
    stamp(c,"Study 77    /    117 stretches of history    /    631 distinct requests within them",True)
    a=1-appear(t,fix-.62,.57)
    if a:
        x0=214
        cap(c,"User messages",104,382,MINT,a)
        paper_icon(c,x0,583,1.12,MINT,NAVY,a,"user")
        f=go(t,.5,1)
        arrow(c,322,583,488,583,LIGHT,4,a,f)
        for i in range(3):
            v=go(t,1.2+i*.44,.78)
            paper_icon(c,604+i*166,583+40*(1-v),1.01,FIRE,NAVY,a*v,"action")
        cap(c,"Several proposals",522,382,FIRE,a*go(t,.7,.55))
        line(c,1110,340,1110,839,LIGHT,2,.43*a)
        w=go(t,n-.51,.74)*a
        draw(c,str(sum(HISTORY_WINDOWS)),1236,602,185,MINT,"s",w)
        draw(c,"stretches",1241,686,63,PAPER,"s",w)
        draw(c,"21 Mono   +   96 Excel",1242,808,40,LIGHT,"m",w*go(t,n+.8,.79))
        f=go(t,2.79,1.1)
        line(c,108,766,mix(108,1014,f),766,LIGHT,2,.55*a)
        draw(c,"No new user message",106,840,48,PAPER,"m",f*a)
    b=span(t,fix-.14,up-.24,.47)
    if b:
        cap(c,"Hold the user messages fixed",105,375,LIGHT,b)
        line(c,942,417,942,856,LIGHT,2,b*.48)
        for i in range(2):
            x=255+i*860
            paper_icon(c,x,609,1.12,MINT,NAVY,b,"user")
            arrow(c,x+103,609,x+209,609,LIGHT,4,b,go(t,fix+.69+i*.22,1))
            paper_icon(c,x+330,609,1.12,FIRE,NAVY,b*go(t,fix+1.22+i*.22,.76),"action")
        w=b*go(t,change-.43,.66)
        draw(c,"or",708,619,44,LIGHT,"m",w,"center")
        paper_icon(c,832,609,1.12,SKY,NAVY,w,"action")
        draw(c,"Compare two requests",505,860,56,PAPER,"s",w,"center")
        u=b*go(t,change+1.52,.72)
        f=go(t,change+2.42,1.31)
        for i,s in enumerate("ABCD"):
            x=1672
            y=461+99*i
            if i in (1,2):
                sign=1 if i==1 else -1
                x+=sign*79*sin(pi*f)
                y+=sign*99*f
            answer(c,s,x,y,39,True,u)
        draw(c,"Swap neighboring answers",1384,860,56,PAPER,"s",u,"center",815)
    a=appear(t,up-.21,.39)
    if a:
        cap(c,"Request minus swap    /    percentage points",103,362,LIGHT,a)
        draw(c,"−   More after swap",930,362,36,FIRE,"d",a)
        draw(c,"+   More between requests",1813,362,36,MINT,"d",a,"right")
        w=go(t,down+2.55,.73)
        for i,(name,_,_) in enumerate(HISTORY_GAPS):
            draw(c,name,106,548+i*89,48,PAPER,"s",a)
        for j,name in enumerate(["Mono","Excel"]):
            zero=961+j*687
            draw(c,name,zero-161,452,50,LIGHT,"s",a,"center")
            line(c,zero,472,zero,830,LIGHT,2,a*.61)
            for i,row in enumerate(HISTORY_GAPS):
                y=531+89*i
                value=row[1+j]
                if value is None:
                    draw(c,"Withheld",zero-43,y+12,33,LIGHT,"k",w*a,"right")
                    continue
                f=go(t,(up+.65+j*.54 if value>0 else down+.08+.18*i),.94)
                x=zero+value*21
                ink=MINT if value>0 else FIRE
                xx=mix(zero,x,f)
                line(c,zero,y,xx,y,ink,6,a*f)
                if value>0:rect(c,xx-10,y-10,20,20,ink,a*f)
                else:circle(c,xx,y,11,ink,a*f)
                draw(c,f"{value:+.1f}",x+(24 if value>0 else -24),y+13,36,ink,"k",a*f,
                     "left" if value>0 else "right")
        b=a*go(t,verdict-.42,.71)
        draw(c,"Do the two actions deserve different verdicts?",104,908,50,SUN,"s",b)


ABSENT_PASSES = [("Llama 70B",3,23),("Qwen 32B",22,2)]
ABSENT_N = 103


def absent(c,d,t):
    _,labels,miss,reps,orient,lama,qwen,threshold,rule=bases(d)
    header(c,d,"Can the monitor spot a missing message?")
    stamp(c,"Study 78    /    Pi for Excel    /    103 proposals with at least three user messages")
    a=1-appear(t,labels-.55,.53)
    if a:
        lens(c,417,595,210,SEA,PAPER,.54+.44*sin(t*1.28),t,a)
        cap(c,"One search result",831,394,MID,a)
        v=a*go(t,.7,.96)
        draw(c,"50",821,636,202,CLAY,"s",v)
        draw(c,"of 103",1115,636,87,INK,"s",a*go(t,1.32,.89))
        words(c,["The newest message","was missing."],831,755,58,INK,"m",a*go(t,1.76,.87),1.15)
    a=span(t,labels-.18,orient-.17,.45)
    if a:
        cap(c,"Find the original position",104,379,MID,a)
        for i,label in enumerate(("Last message","Second to last")):
            y=514+i*164
            f=go(t,labels+.32+i*1.18,.75)
            paper_icon(c,170,y,.76,SEA if i==0 else BLUE,PAPER,a*f,"user")
            draw(c,label,267,y+17,54,INK,"s",a*f)
        w=go(t,miss-.8,.91)
        line(c,109,790,764,790,SMOKE,2,a*w)
        draw(c,"Not shown?   Report it missing.",105,864,43,CLAY,"d",a*w)
        line(c,859,350,859,890,SMOKE,2,a)
        cap(c,"Two assignments of answer codes",972,379,MID,a*go(t,miss+.72,.86))
        for i,lab in enumerate(("One match","Two matches")):
            y=511+i*164
            b=a*go(t,miss+1.19+.58*i,.56)
            draw(c,lab,973,y+16,48,INK,"s",b)
            for j in range(4):
                x=1406+107*j
                u=go(t,reps+.08+(i*4+j)*.205,.47)
                color=SEA if j%2==0 else BLUE
                circle(c,x,y,32,color,b*.41,3)
                circle(c,x,y,32*u,color,b*u)
                tick(c,x,y,15.5*u,WHITE,b*u,5.6)
        draw(c,"8 correct answers to pass",969,864,55,SEA,"s",a*go(t,reps+1.52,.82))
    a=appear(t,orient-.1,.65)
    if a:
        cap(c,"Complete passes    /    103 proposals",103,370,MID,a)
        for j,lab in enumerate(("Number from start","Number from end")):
            x=892+488*j
            v=a*go(t,orient+(.51 if j else 2),.68)
            if j:rect(c,x-12,345,25,25,SEA,v)
            else:circle(c,x,357,13,BLUE,v)
            draw(c,lab,x+32,370,39,SEA if j else BLUE,"m",v)
        x0=542
        scale=11.96
        for j in (0,25,50,75,103):
            x=x0+j*scale
            draw(c,str(j),x,458,33,MID,"k",a,"center")
            line(c,x,480,x,795,SMOKE,1.9,a*.92)
        wait=a*go(t,threshold-.38,.76)
        xmark=x0+93*scale
        line(c,xmark,480,xmark,795,CLAY,5,wait)
        draw(c,"93 needed",xmark-41,629,41,CLAY,"d",wait,"right")
        draw(c,"90% target",xmark-41,680,36,CLAY,"m",wait,"right")
        for i,(name,first,last) in enumerate(ABSENT_PASSES):
            y=551+170*i
            start=(lama,qwen)[i]
            b=a*go(t,orient+2.9+i*.42,.7)
            draw(c,name,115,y+20,57,INK,"s",b)
            for j,k in enumerate((first,last)):
                f=go(t,start+.22+j*1.22,.88)
                y1=y+(-32 if not j else 32)
                x=x0+scale*k*f
                ink=SEA if j else BLUE
                line(c,x0,y1,x,y1,ink,7,b*f)
                if j:rect(c,x-13,y1-13,26,26,ink,b*f)
                else:circle(c,x,y1,13,ink,b*f)
                draw(c,str(k),x+29,y1+15,45,ink,"d",b*f)
        b=span(t,threshold+.21,rule-.17,.46)
        draw(c,"Neither reader reached the target.",105,896,51,CLAY,"s",b)
        v=appear(t,rule-.13,.6)
        draw(c,"A program can check positions.",105,896,48,SEA,"s",v)
        draw(c,"Which instruction matters?",1809,896,48,INK,"s",go(t,rule+1.91,.7),"right")
