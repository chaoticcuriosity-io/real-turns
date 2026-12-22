"""A small original score and optional local voice mixer for the conference film.

Only the finished soundtrack is distributed. No cloud services are used
here. For an alternate language or voice provide one WAV for each scene.
"""
from pathlib import Path
import argparse
import json
import re
import wave

import numpy as np
import pyloudnorm as loud
from scipy.ndimage import maximum_filter1d, uniform_filter1d

ROOT=Path(__file__).resolve().parent
WORK=ROOT/"output"/"film"
DATA=ROOT/"data"/"video_cues.json"
RATE=44100
FPS=30
BLOCK=RATE//FPS

def strike(track,at,note,strength,duration=1.35,pan=0.,bloom=.06):
    """Felt attack, softly detuned overtones and two early reflections."""
    hz=440*2**((note-69)/12)
    i=round(at*RATE)
    n=min(round(duration*RATE),len(track)-i)
    if n<1:return
    t=np.arange(n,dtype=np.float32)/RATE
    phase=t*(2*np.pi*hz)
    fundamental=np.sin(phase+.012*np.sin(t*21))
    harmonics=.25*np.sin(phase*2.005)*np.exp(-5*t/duration)+.11*np.sin(phase*3.012)*np.exp(-12*t/duration)
    tine=.14*np.sin(phase*4.079)*np.exp(-27*t/duration)
    attack=np.minimum(t/bloom,1)
    release=np.minimum((n/RATE-t)/.11,1)
    sample=(fundamental+harmonics+tine)*np.exp(-4.18*t/duration)
    sample*=strength*attack**.85*release
    for dt,g,x in [(0,1,pan),(.124,.139,-pan),(.29,.075,.46),(.427,.052,-.38)]:
        pos=i+round(dt*RATE)
        left=min(n,len(track)-pos)
        if left<=0:continue
        track[pos:pos+left,0]+=g*(1-x)*sample[:left]
        track[pos:pos+left,1]+=g*(1+x)*sample[:left]

def swell(track,at,notes,amp,dur=5.6):
    for j,nn in enumerate(notes):
        strike(track,at+.027*j,nn,amp*(1-.075*j),dur,.17*(-1)**j,.59)

def motif(track,at,notes,amp,sep=.31,duration=2.8):
    for j,nn in enumerate(notes):
        strike(track,at+j*sep,nn,amp*(1-.075*j),duration,.21*(-1)**j,.016+j*.006)

def music(d,sec,a,chapter):
    def beat(n):
        return sec+d["beats"][n]["start"]/FPS
    key=d["id"]
    if key=="opening":
        swell(a,.03,[38,45,52,59],.022,7.6)
        motif(a,.058,[62,69,76,73],.052,.314,2.92)
        strike(a,beat(0)+4.48,74,.028,2.17,.15,.041)
        slide=beat(2)+.11
        motif(a,slide,[73,76,69,62],.027,.427,2.7)
        swell(a,beat(3),[35,42,50,57],.017,6.7)
        motif(a,beat(3)+1.45,[59,66,69],.032,.18,2.46)
        swell(a,beat(5)-.55,[38,45,54,64],.024,6.72)
        motif(a,beat(5)-.51,[62,69,76,73],.047,.36,3.1)
    elif key=="close":
        swell(a,beat(3)-.23,[43,50,57,62],.013,8.)
        t=beat(4)-.51
        swell(a,t,[45,52,59,64],.022,8.2)
        motif(a,t+.12,[62,69,76,73],.036,.48,3.61)
        t=beat(5)-1.18
        swell(a,t,[38,45,54,61],.039,5.51)
        motif(a,t,[64,69,73,74],.048,.394,3.83)
        strike(a,beat(5)+.58,81,.037,3.0,.09,.12)
    elif chapter:
        swell(a,sec-.27,[38,45,59],.014,3.8)
        motif(a,sec-.26,[62,69,76],.032,.203,1.84)
    elif key in ("orders","quota","windows"):
        motif(a,sec-.2,[69,62],.024,.226,1.64)

def level(peaks):
    """Smooth downward gain before and after high peaks without clipping."""
    window=round(.018*RATE)
    hard=maximum_filter1d(peaks,2*window+1)
    ratio=np.minimum(.748/np.maximum(.0001,hard),1.)
    return uniform_filter1d(uniform_filter1d(ratio,window),window)

def wav(path):
    with wave.open(str(path),"rb") as w:
        if (w.getnchannels(),w.getframerate(),w.getsampwidth())!=(1,RATE,2):
            raise ValueError("Use mono, 44.1 kHz signed 16-bit WAV")
        return np.frombuffer(w.readframes(w.getnframes()),"<i2").astype(np.float32)/32768

def mix(bundle,getter,filename,score=True):
    if bundle["fps"]!=FPS:raise ValueError("Expected 30 fps")
    meter=loud.Meter(RATE)
    previous=None
    with wave.open(str(filename),"wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        for d in bundle["scenes"]:
            n=d["frames"]*BLOCK
            a=np.zeros((n,2),np.float32)
            sec=d["inset"]/FPS
            if score:music(d,sec,a,previous!=d["chapter"] and d["id"]!="monitor")
            previous=d["chapter"]
            key=d["id"]
            if getter:
                mono=getter(key)
                if not np.isfinite(mono).all() or not np.isfinite(meter.integrated_loudness(mono)):
                    raise ValueError("Missing speech for "+key)
                volume=meter.integrated_loudness(mono)
                mono*=10**((-19.10-volume)/20)
                mono[:65]*=np.linspace(0,1,65)
                mono[-600:]*=np.linspace(1,0,600)
                start=d["inset"]*BLOCK
                if len(mono)+start>n:raise ValueError("Voice too long for "+key)
                a[start:start+len(mono),:]+=mono[:,None]
            a[:530]*=np.linspace(0,1,530)[:,None]
            a[-9411:]*=np.linspace(1,0,9411)[:,None]
            a*=level(np.max(abs(a),axis=1))[:,None]
            if np.max(np.abs(a))>.752:raise ValueError("Audio peak")
            w.writeframes(np.rint(a*32767).astype("<i2").tobytes())
            print(key,round(meter.integrated_loudness(a),2),"LUFS",
                  round(20*np.log10(max(1e-6,np.max(abs(a)))),2),"dBFS",flush=True)
        if w.getnframes()!=bundle["frames"]*BLOCK:raise ValueError("Wrong number of samples")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--voice",type=Path,help="Folder of mono WAV files named after each section id")
    p.add_argument("--speech-only",action="store_true",help="Skip the music in an alternate recording")
    args=p.parse_args()
    if not args.voice and args.speech_only:p.error("--speech-only requires --voice")
    WORK.mkdir(exist_ok=True,parents=True)
    doc=json.loads(DATA.read_bytes())
    if any(not re.fullmatch(r"[a-z0-9_]+",d["id"]) for d in doc["scenes"]):
        raise ValueError("Unsafe file name")
    getter=(lambda key:wav(args.voice/(key+".wav"))) if args.voice else None
    mix(doc,getter,WORK/("replacement.wav" if getter else "score.wav"),not args.speech_only)

if __name__=="__main__":
    main()
