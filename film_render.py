"""Render an original 1080p motion-graphics talk from the public cue sheet.

Reuse the narration from the film for a new local render. This program has
no synthesis service or inference calls. Use --proof for silent extracts.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import time

import imageio_ffmpeg
import numpy as np
import skia as sk

import film_art as art

W,H,FPS=art.W,art.H,art.FPS
ROOT,WORK=art.ROOT,art.WORK
DATA = ROOT/"data"/"video_cues.json"
TRACK = ROOT/"docs"/"conference.mp4"
BIN = imageio_ffmpeg.get_ffmpeg_exe()


def document():
    v = json.loads(DATA.read_bytes())
    assert v["fps"]==FPS and sum(s["frames"] for s in v["scenes"])==v["frames"]
    return v


def ffmpeg(*args):
    return [BIN,"-hide_banner","-nostdin","-loglevel","error",*map(str,args)]


def cut(scene,quality=17,preset="medium",threads=5):
    out=WORK/"renders"
    out.mkdir(exist_ok=True,parents=True)
    name=scene["id"]
    target=out/(name+".mp4")
    staging=out/(name+".part.mp4")
    data=np.zeros((H,W,4),dtype=np.uint8)
    info=sk.ImageInfo.Make(W,H,sk.ColorType.kBGRA_8888_ColorType,sk.AlphaType.kPremul_AlphaType)
    surface=sk.Surface.MakeRasterDirect(info,data,data.strides[0])
    view=memoryview(data).cast("B")
    c=surface.getCanvas()
    cmd=ffmpeg("-y","-f","rawvideo","-pixel_format","bgra","-video_size",f"{W}x{H}",
               "-framerate",FPS,"-i","pipe:0","-vf",
               "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p",
               "-an","-c:v","libx264","-preset",preset,"-threads",threads,"-pix_fmt","yuv420p",
               "-crf",quality,"-color_range","tv","-colorspace","bt709","-color_primaries","bt709",
               "-color_trc","bt709","-g",FPS*3,"-keyint_min",FPS,"-video_track_timescale",90000,
               "-metadata","title="+scene["title"],"-movflags","+faststart",staging)
    start=time.monotonic()
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,
         creationflags=getattr(subprocess,"BELOW_NORMAL_PRIORITY_CLASS",0)) as p:
        try:
            for f in range(scene["frames"]):
                t=(f-scene["inset"])/FPS
                c.clear(sk.ColorBLACK)
                art.frame(c,scene,t)
                assert c.getSaveCount()==1
                p.stdin.write(view)
        finally:
            p.stdin.close()
            if p.wait():
                raise SystemExit("Encode stopped for "+name)
    staging.replace(target)
    print("Rendered",name,scene["frames"],"frames",round(target.stat().st_size/1e6,2),"MB",
          round(time.monotonic()-start,1),"seconds",flush=True)
    return target


def join(doc,audio=TRACK,output=None):
    """Concatenate only the exact cut durations, then add chapters and captions."""
    import av
    from film_text import ffmetadata, subtitle_text, subtitles, chapters
    if not audio.is_file():raise ValueError("Soundtrack not found")
    if output is None:output=WORK/"conference.mp4"
    if output.resolve()==audio.resolve() or output.resolve()==TRACK.resolve():
        raise ValueError("Do not replace a reference soundtrack")
    parts=WORK/"renders"
    with (parts/"join.txt").open("w",encoding="ascii",newline="\n") as f:
        f.write("ffconcat version 1.0\n")
        for s in doc["scenes"]:
            if not re.fullmatch(r"[a-z0-9_]+",s["id"]):raise ValueError("Unknown section")
            name=s["id"]+".mp4"
            with av.open(str(parts/name)) as container:
                v=container.streams.video[0]
                if (v.frames,v.cctx.width,v.cctx.height,v.average_rate)!=(s["frames"],W,H,FPS):
                    raise ValueError("Cut duration or size changed for "+name)
            f.write("file "+name+"\n")
            at=s["global_start"]
            micros=round((at+s["frames"])*1000000/FPS)-round(at*1000000/FPS)
            f.write(f"duration {micros}us\n")
    chapters_file=WORK/"film_chapters.txt"
    chapters_file.write_bytes(ffmetadata(doc).encode())
    rows=subtitles(doc)
    for ext,body in (("vtt",subtitle_text(rows,place=True)),("srt",subtitle_text(rows,True)),
                     ("chapters.vtt",subtitle_text(chapters(doc)))):
        (WORK/("conference."+ext)).write_bytes(body.encode())
    print("English captions",len(rows),"sections",len(doc["scenes"]),flush=True)
    with av.open(str(audio)) as snd:
        a=snd.streams.audio[0]
        if abs(float(a.duration*a.time_base)-doc["frames"]/FPS)>.025:
            raise ValueError("Audio duration differs from the cue sheet")
        params=["-c:a","copy"] if a.name=="aac" else ["-c:a","aac","-b:a","144k","-ar","44100"]
        if a.name=="aac" and audio.resolve()==TRACK.resolve():
            # Preserve the original encoder's nominal rate in the MP4 descriptors.
            # The demuxer otherwise supplies the measured average on a stream copy.
            params.extend(["-b:a","144k"])
    staging=WORK/"joined.part.mp4"
    cmd=ffmpeg("-y","-f","concat","-safe",1,"-i",parts/"join.txt","-i",audio,
               "-f","srt","-i",WORK/"conference.srt","-f","ffmetadata","-i",chapters_file,
               "-map","0:v:0","-map","1:a:0","-map","2:s:0","-map_metadata","3","-map_chapters","3",
               "-c:v","copy",*params,"-c:s","mov_text","-metadata:s:a:0","language=eng",
               "-metadata:s:s:0","language=eng","-metadata:s:s:0","handler_name=English captions",
               "-disposition:s:0","0","-movie_timescale",90000,"-video_track_timescale",90000,"-movflags","+faststart",staging)
    subprocess.run(cmd,check=True)
    with av.open(str(staging)) as container:
        v=container.streams.video[0]
        a=container.streams.audio[0]
        if not (v.frames==doc["frames"] and abs(v.duration*v.time_base-a.duration*a.time_base)<.025):
            raise ValueError("Final streams do not agree")
    staging.replace(output)
    print("Wrote",output.name,doc["frames"],"frames",round(output.stat().st_size/1e6,2),"MB")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    opts=parser.add_mutually_exclusive_group()
    opts.add_argument("--proof",nargs="+",metavar="SCENE",help="Render only the named scenes without audio")
    opts.add_argument("--join",action="store_true",help="Combine existing silent renders")
    opts.add_argument("--list",action="store_true",help="Show scene ids and durations")
    parser.add_argument("--audio",type=Path,default=TRACK,help="Use the supplied audio track with the same duration")
    parser.add_argument("--quality",type=int,default=17,choices=range(12,29))
    parser.add_argument("--threads",type=int,default=5)
    args=parser.parse_args()
    if not 1<=args.threads<=64:parser.error("Use 1 to 64 threads")
    doc=document()
    keys=[s["id"] for s in doc["scenes"]]
    if any(not re.fullmatch("[a-z0-9_]+",k) for k in keys) or len(keys)!=len(set(keys)):
        raise ValueError("Bad scene keys")
    if args.list:
        for s in doc["scenes"]:print(s["id"],s["frames"],s["title"])
        return
    if args.proof and not set(args.proof)<=set(keys):parser.error("Unknown scene id. Use --list.")
    if not args.join:
        for s in doc["scenes"]:
            if not args.proof or s["id"] in args.proof:
                cut(s,args.quality,threads=args.threads)
    if not args.proof:join(doc,args.audio)


if __name__=="__main__":main()
