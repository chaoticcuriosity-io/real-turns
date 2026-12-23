"""Check the talk against public tables, then optionally decode and compare the film.

The default check has no external dependencies and never reads a recording
of a research interaction. The optional --media and --draw checks exercise
the published narration, graphics and typesetting.
"""
import argparse
import ast
import csv
from itertools import combinations
import json
from pathlib import Path
import re
import subprocess

from film_text import DATA,FPS,ROOT,SITE,ON_SCREEN,chapters,formats,subtitles,subtitle_text

DOCS=ROOT/"docs"

def require(ok,message):
    if not ok:raise ValueError(message)

def rows(filename,**where):
    with (ROOT/"results"/(filename+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return [r for r in csv.DictReader(f) if all(r[k]==v for k,v in where.items())]

def one(filename,**where):
    selected=rows(filename,**where)
    require(len(selected)==1,"Expected one row from "+filename)
    return selected[0]

def grab(row,fields):
    return tuple(int(row[k]) for k in fields.split())

def facts():
    assignments={}
    for node in ast.parse((ROOT/"film_art.py").read_bytes()).body:
        if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name):
            key=node.targets[0].id
            if key in {"PAIRS","ALARM_RATES","REVIEW_RATES","SITE",
                       "PROPOSAL_NET","PROPOSAL_OVERLAP","RESTORE_COUNTS","CUE_PASSES","CUE_PAIRS","HISTORY_GAPS","HISTORY_WINDOWS","ABSENT_PASSES","ABSENT_N"}:
                assignments[key]=ast.literal_eval(node.value)
    require(assignments["SITE"]==SITE,"Closing link")
    names=dict(q1="Qwen 1.5B",phi="Phi Mini",q7="Qwen 7B",m7="Mistral 7B")
    pairs=[]
    for reader in ("q1","phi"):
        for p in ("excel","mono"):
            r=one("transfer_primary",project=p,reader=reader)
            pairs.append((names[reader],p.title(),int(r["n"]),r["low_order"],r["high_order"],
                         *grab(r,"low_flags high_flags"),float(r["lower_9875"]),float(r["upper_9875"])))
            require(grab(r,"components sessions")==((42,44) if p=="excel" else (16,16)),"Grouping")
    require(assignments["PAIRS"]==pairs,"Opening and interval chart")
    require([r[2:7] for r in pairs]==[(135,"BDAC","ACDB",1,135),(29,"BDAC","ACDB",0,29),
          (135,"CABD","ADCB",5,106),(29,"CABD","ADCB",1,25)],"Spoken totals")
    require([(round(100*x,1),round(100*y,1)) for *_,x,y in pairs]==
            [(96.6,100.),(100.,100.),(60.2,88.),(55.,100.)],"Spoken interval notes")
    census=rows("review_census_frames")
    require(tuple(sum(int(r[k]) for r in census) for k in "n absent censored shown".split())==
            (413,90,159,164),"Flow")
    excel=one("review_census_frames",frame="excel")
    require(grab(excel,"shown censored")== (135,142),"Excel censoring")
    require(sum(int(r["updates"]) for r in rows("transfer_scope_screening",tier="clean"))==19,"Update leads")
    nominations=one("sequence_nominations")
    require(grab(nominations,"n earlier_additional matched")== (10,2,10),"Reachable nominations")
    sc=rows("transfer_scope_primary",tier="clean",view="full",kind="tool")
    require(sum(int(r["n"]) for r in sc)==sum(int(r["unresolved"]) for r in sc)==10,"Open verdicts")
    require(grab(one("primary",source="pi",split="test",tier="clean",kind="tool",view="full"),
                 "n unresolved")== (4,4),"Pilot candidates")
    require(grab(one("screening",source="tc",tier="clean"),"n updates")== (23,0),"Other source")
    match=one("transfer_recency",project="excel",kind="tool",view="bm1")
    require(grab(match,"n retained no_overlap tied_first positive_match_retained")== (135,78,60,60,18),
            "Zero-match ties")
    require(one("transfer_recency",project="excel",kind="tool",view="bm3")["retained"]=="131","Three messages")
    u=one("sequence_retention",project="excel",frame="all")
    n,lo,hi,g=grab(u,"windows lower upper variable")
    require((lo,n-hi,g)==(46,39,50),"Window outcomes")
    require(grab(one("sequence_disagreement",project="excel",frame="all"),"windows lower")== (135,30),
            "Lower limit on disagreements")
    require(grab(one("occurrence_totals",project="excel"),"calls displays")== (683,578),"Visible requests")
    for label,total in [("first_omits",43),("repeated",32)]:
        require(grab(one("occurrence_windows",project="excel",measure=label),"windows low high")==
                (135,total,total),"Omissions and repetition")
    require(grab(one("transfer_allocation",project="excel",reader="q1",a="full_BDAC",b="full_ACDB"),
                 "review shared replacements")== (27,11,16),"Equal review quotas")
    alarm=[]
    ranked=[]
    gaps=[]
    for reader,name in names.items():
        cutoff=[name]
        lists=[name]
        for proj in ("mono","excel"):
            if reader in ("q1","phi"):
                row=one("adjacent_effects",project=proj,reader=reader,family="new",part="any")
                a,b=float(row["swap_fraction"]),float(row["evidence_fraction"])
                count=int(row["n"])
                require(grab(row,"starts edits comparisons")== (480,1440,count*1440),"Swap counts")
                stem="capacity_summary"
            else:
                row=one("readers_alarms",frame=proj,reader=reader)
                n,d,adj,ret=grab(row,"n displays adjacent evidence")
                require(d==480,"Display count")
                a,b=adj/(n*3*d),ret/(n*d)
                stem="readers_summary"
            cutoff.extend([round(100*a,2),round(100*b,2)])
            rr=one(stem,frame=proj,reader=reader,family="noncyclic",edit="neighbor")
            require(grab(rr,"slots displays comparisons")==((6 if proj=="mono" else 27),480,1440),"Review volume")
            a,b=float(rr["share"]),float(rr["evidence_share"])
            lists.extend([round(100*a,2),round(100*b,2)])
            gaps.append(100*(b-a))
        alarm.append(tuple(cutoff))
        ranked.append(tuple(lists))
    require(assignments["ALARM_RATES"]==alarm,"Fixed-cutoff charts")
    require(assignments["REVIEW_RATES"]==ranked,"Fixed-quota charts")
    require(len(gaps)==8 and (round(min(gaps),2),round(max(gaps),2))==(7.09,28.17),"Review gaps")
    # Read each result again at its own denominator.
    restored=[]
    for m in names:
        views=[one("restore_views",project="excel",reader=m,view=v) for v in ("bm1","latest","second")]
        require(all(grab(x,"n comparisons")== (50,24000) for x in views),"Restore denominator")
        misses=[int(x["misses"]) for x in views]
        r=one("restore_pairs",project="excel",reader=m,before="bm1",after="latest")
        require(int(r["criterion"])==int(misses[0]-misses[1]>=480),"Restoration target")
        restored.append((names[m],*misses))
    require(restored==assignments["RESTORE_COUNTS"],"Restoration figures")
    require(sum(b-l>=480 for _,b,l,s in restored)==2 and sum(s<l for _,b,l,s in restored)==3,
            "Restoration narration")
    reversals=[]
    chat=[]
    for r,name in (("q32","Qwen 32B"),("ll70","Llama 70B")):
        a,b=[one("proposal_screen",project=f,reader=r,form="original") for f in ("mono","excel")]
        require(grab(a,"n repeat_problems")== (29,0) and grab(b,"n repeat_problems")== (135,0),"Switch denominators")
        reversals.append((name,int(a["net"]),int(b["net"])))
        z=one("cue_pairs",frame="direction",reader=r,form="listed",shown="after")
        require(grab(z,"n groups criterion")== (74,69,1) and int(z["visible_change"])>=0,"Recognition panel")
        chat.append((name,int(z["shown_ok"]),int(z["hidden_ok"])))
    require(reversals==assignments["PROPOSAL_NET"] and [row[1:] for row in reversals]==[(1,10),(2,10)],
            "Reversals with stable placement")
    require(grab(one("proposal_overlap",project="excel"),"readers_lo readers_hi")==
            assignments["PROPOSAL_OVERLAP"]==(0,4),"Overlap band")
    require(assignments["CUE_PAIRS"]==74 and assignments["CUE_PASSES"]==chat and
            [r[1:] for r in chat]==[(0,65),(9,69)],"Separate chat study")
    gaps=[]
    windows=tuple(int(one("sequence_coverage",project=f,frame="all")["multiple"]) for f in ("mono","excel"))
    require(windows==assignments["HISTORY_WINDOWS"]==(21,96),"Multi-request windows")
    for m,label in names.items():
        vals=[]
        for f in ("mono","excel"):
            q=one("action_rates",reader=m,project=f,subset="all")
            require(q["alarm"] in ("shown","withheld"),"Alarm display status")
            vals.append(float(q["gap_pp"]) if q["alarm"]=="shown" else None)
        gaps.append((label,*vals))
        require(int(one("action_work",reader=m)["grid"])==631*24,"Request count")
    require(gaps==assignments["HISTORY_GAPS"],"Request and swap gaps")
    signs=[1 if x>0 else -1 if x<0 else 0 for _,a,b in gaps for x in (a,b) if x is not None]
    require(signs.count(1)==2 and signs.count(-1)==4 and len(signs)==6 and
            gaps[2]==("Qwen 7B",3.8,1.8),"Multi-request contrasts")
    lookups=[]
    for m,label in (("ll70","Llama 70B"),("q32","Qwen 32B")):
        d=one("missing_positions",project="excel",reader=m,view="retrieved")
        require(int(d["n"])==assignments["ABSENT_N"]==103 and 92 < .9*int(d["n"]) <= 93,
                "Missing-position threshold")
        lookups.append((label,int(d["start"]),int(d["end"])))
    require(lookups==assignments["ABSENT_PASSES"] and [e[1:] for e in lookups]==[(3,23),(22,2)],
            "Missing-position contrasts")
    require(sum(int(r["attempts"]) for r in rows("missing_work"))==8976,"Number of position requests")
    print("Verified the plotted counts, interval limits, decision rates and list replacements.")

def text_check(doc):
    require(set(doc)=={"fps","frames","scenes"} and doc["fps"]==FPS,"Cue sheet fields")
    seen=set()
    length=0
    for d in doc["scenes"]:
        require(set(d)==set("id chapter title sources global_start frames inset beats".split()),"Unexpected scene field")
        key=d["id"]
        require(re.fullmatch("[a-z0-9_]+",key) and key not in seen,"Section id")
        seen.add(key)
        require(d["global_start"]==length and d["frames"]>d["inset"]>=0,"Cut length")
        require(d["title"] and d["chapter"] and d["beats"] and d["sources"],"Unlabeled chapter")
        for path in d["sources"]:
            require(re.fullmatch(r"(?:(?:protocols|results)/)?[A-Za-z0-9_-]+\.(?:csv|md|py)",path)
                    and (ROOT/path).is_file(),"Missing public source "+path)
        end=0
        for b in d["beats"]:
            require(set(b)=={"start","end","words","text"} and end<=b["start"]<b["end"],"Spoken cue")
            require(b["text"]==" ".join(w for w,first,last in b["words"]),"Caption text")
            for word,first,last in b["words"]:
                require(end<=first<=last<=b["end"] and b["start"]<=first,"Word timing")
                end=last
            end=b["end"]
        require(end+d["inset"]<=d["frames"],"Speech crosses cut")
        length+=d["frames"]
    require(length==doc["frames"] and seen==set(ON_SCREEN),"Missing visual notes or incorrect film length")
    require(doc["scenes"][0]["id"]=="opening" and doc["scenes"][-1]["id"]=="close","Unexpected endpoints")
    cc=subtitles(doc)
    end=0
    for first,last,words in cc:
        require(end<=first<last<=length,"Caption collision")
        require(27<=last-first<=193 and len(words)*FPS/(last-first)<=20,"Caption speed or duration")
        require(len(words.splitlines())<=2 and max(map(len,words.splitlines()))<=41,"Caption width")
        end=last
    for name,body in formats(doc).items():
        require((DOCS/name).read_bytes()==body.encode("utf8"),"Regenerate "+name)
    require((DOCS/"conference.png").read_bytes()[:8]==b"\x89PNG\r\n\x1a\n","Missing PNG poster")
    v=DOCS/"conference.mp4"
    with v.open("rb") as f:
        first_block=f.read(4096)
        require(first_block[4:8]==b"ftyp" and b"moov" in first_block,"Missing MP4 fast start")
    print(len(seen),"chapters and",len(cc),"subtitles with transcript and visual notes verified.")

def media_check(doc):
    import av
    import zxingcpp
    from PIL import Image
    from film_render import ffmpeg
    video=DOCS/"conference.mp4"
    n=0
    with av.open(str(video)) as movie:
        vc=movie.streams.video[0]
        audio=movie.streams.audio[0]
        require(vc.name=="h264" and audio.name=="aac","MP4 codecs")
        require(vc.frames==doc["frames"] and vc.average_rate==FPS,"Video length")
        require(vc.duration*vc.time_base==audio.duration*audio.time_base==doc["frames"]*vc.time_base*3000,
                "Audio sync on the published 90 kHz video time base")
        marks=[(round(v["start"]*float(v["time_base"])*FPS),round(v["end"]*float(v["time_base"])*FPS),
                v["metadata"]["title"]) for v in movie.chapters()]
        require(marks==chapters(doc),"MP4 chapter offsets")
        vc.cctx.thread_type="AUTO"
        vc.cctx.thread_count=4
        for frame in movie.decode(vc):
            require(frame.pts*frame.time_base*FPS==n and not frame.is_corrupt,"Unexpected frame timestamp or decode")
            require((frame.width,frame.height)==(1920,1080),"Frame dimensions")
            if n==vc.frames-149:
                for w in [1920,768,480]:
                    im=frame.to_image().resize((w,round(w*9/16)),Image.Resampling.LANCZOS)
                    require([z.text for z in zxingcpp.read_barcodes(im)]==[SITE],"Closing QR code")
            n+=1
        require(n==vc.frames,"Missing video frames")
    info=subprocess.run(ffmpeg("-v","info","-xerror","-i",video,"-map","0:a:0",
          "-af","ebur128=peak=true:framelog=verbose","-f","null","-"),stdout=subprocess.DEVNULL,
          stderr=subprocess.PIPE,check=True)
    summary=info.stderr.decode(errors="replace").split("Summary:")[-1]
    lufs=float(re.search(r"I:\s+(-?[0-9.]+) LUFS",summary)[1])
    peak=float(re.search(r"Peak:\s+(-?[0-9.]+) dBFS",summary)[1])
    require(-17.5<=lufs<=-15 and peak<=-1,"Loudness or true peak")
    captions=subprocess.check_output(ffmpeg("-xerror","-i",video,"-map","0:s:0","-f","srt","pipe:1"))
    require(captions.decode("utf8").replace("\r","").strip()==subtitle_text(subtitles(doc),True).strip(),
            "MP4 captions differ from text")
    print("Decoded",n,"frames, verified embedded captions, chapter times, audio sync and QR code.")
    print(lufs,"LUFS integrated,",peak,"dB true peak.")

def draw_check(doc):
    import film_art as art
    from tempfile import TemporaryDirectory
    from PIL import Image, ImageChops
    from skia import PictureRecorder
    with TemporaryDirectory() as tmp:
        poster=Path(tmp)/"cover.png"
        art.cover(poster)
        with Image.open(poster) as a,Image.open(DOCS/"conference.png") as b:
            error=ImageChops.difference(a.convert("RGB"),b.convert("RGB"))
            # Hinting and rasterization can vary by platform.
            require(error.convert("L").resize((1,1)).getpixel((0,0))<3,"Poster artwork")
    art.BBOX=[]
    try:
        for d in doc["scenes"]:
            for i in range(d["frames"]):
                tag=f"{d['id']} at frame {i}"
                art.BBOX.clear()
                t=(i-d["inset"])/FPS
                rec=PictureRecorder()
                canvas=rec.beginRecording(art.W,art.H)
                art.frame(canvas,d,t)
                require(canvas.getSaveCount()==1,"Unbalanced canvas "+tag)
                rec.finishRecordingAsPicture()
                for label,x,y,right,bottom,size in art.BBOX:
                    require(28<=x<=right<=1892 and 24<=y<=bottom<=1056 and size>=21,"Typesetting "+tag)
                for (s,x,y,r,b,z),(other,l,top,r1,b1,z1) in combinations(art.BBOX,2):
                    dx=min(r,r1)-max(x,l)
                    dy=min(b,b1)-max(y,top)
                    require(dx<3 or dy<4,"Possible label collision "+tag)
    finally:
        art.BBOX=None
    print("Drew every frame. Poster and on-canvas text checks passed.")

def check(media=False,draw=False):
    doc=json.loads(DATA.read_bytes())
    facts()
    text_check(doc)
    if media:media_check(doc)
    if draw:draw_check(doc)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--media",action="store_true")
    p.add_argument("--draw",action="store_true")
    args=p.parse_args()
    check(args.media,args.draw)

if __name__=="__main__":main()
