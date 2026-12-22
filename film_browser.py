"""Check the portable and hosted film pages in a local Playwright browsers.

Run in a Playwright environment with a Chromium build that decodes H.264
and AAC. All requests are offline or to an ephemeral loopback HTTP server.
"""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import time
from pathlib import Path
import re
from threading import Thread

from playwright.sync_api import sync_playwright

from film_text import ROOT,DATA,subtitles

OLD=ROOT/"docs"
ALLOWED={
    "conference.mp4":"video/mp4",
    "conference.html":"text/html; charset=utf-8",
    "conference.css":"text/css",
    "conference.js":"text/javascript",
    "conference.png":"image/png",
    "conference.srt":"application/x-subrip",
    "conference.vtt":"text/vtt",
    "conference.chapters.vtt":"text/vtt",
    "style.css":"text/css"
}

class TestServer(BaseHTTPRequestHandler):
    """Serve exactly the public assets. Honor single byte ranges for seeking."""
    def do_GET(self):
        name=self.path.partition("?")[0].removeprefix("/")
        if name not in ALLOWED:
            self.send_response(204)
            self.end_headers()
            return
        path=OLD/name
        n=path.stat().st_size
        req=self.headers.get("Range","")
        match=re.fullmatch(r"bytes=(\d+)-(\d*)",req)
        start=int(match[1]) if match else 0
        end=min(n-1,int(match[2])) if match and match[2] else n-1
        self.send_response(206 if match else 200)
        self.send_header("Content-Type",ALLOWED[name])
        self.send_header("Content-Length",str(end-start+1))
        self.send_header("Accept-Ranges","bytes")
        if match:self.send_header("Content-Range",f"bytes {start}-{end}/{n}")
        self.end_headers()
        with path.open("rb") as f:
            f.seek(start)
            try:
                left=end-start+1
                while left>0:
                    buf=f.read(min(131072,left))
                    if not buf:break
                    self.wfile.write(buf)
                    left-=len(buf)
            except (ConnectionResetError,BrokenPipeError,ConnectionAbortedError):
                pass

    def log_message(self,*args):pass



def check_demo(page):
    """Inspect all reachable answer permutations through visible controls."""
    from itertools import permutations
    import csv
    def read(stem):
        with (ROOT/"results"/(stem+".csv")).open(encoding="utf8",newline="") as f:
            return list(csv.DictReader(f))
    prim=read("transfer_primary")
    panel={(r["project"],r["reader"],r["meanings"],r["view"]):int(r["alarms"])
           for r in read("menu_conditions") if r["project"]!="pilot" and r["assignment"]=="ABCD"}
    assert len(panel)==192
    page.locator(".under .try-link").click()
    assert page.url.endswith("#try")
    assert page.evaluate("movie.paused")
    page.locator("#pick-0").click()
    move=page.locator('#arrange [data-letter="B"] [data-step="1"]')
    move.focus()
    page.keyboard.press("Enter")
    assert move.evaluate("b=>document.activeElement===b && b.closest('li').previousElementSibling?.dataset.letter==='D'")
    page.keyboard.press("Space")
    assert page.locator("#run-order").text_content()=="D A B C"
    results=page.evaluate("""() => {
      const by=k=>document.getElementById(k);
      const arr=by("arrange");
      const key=()=>Array.from(arr.children,x=>x.dataset.letter).join("");
      const choose=(id,x)=>{const s=by(id);s.value=x;s.dispatchEvent(new Event('change'));};
      const read=()=>['full','bm1'].map(k=>[+by('count-'+k).textContent,+by('bar-'+k).getAttribute('width')]);
      const output=[];
      for (const project of ['excel','mono']) {
        for (const reader of ['q1','phi']) {
          choose('pick-project',project);
          choose('pick-model',reader);
          const presets=[];
          for(const i of [1,0]) {
            const b=by('pick-'+i);
            b.click();
            if(b.getAttribute('aria-pressed')!=='true') throw new Error("Preset not selected");
            presets.push([key(),b.children[2].textContent]);
          }
          const seen={};
          function visit(){
            const letters=key();
            if (letters in seen) return;
            if(by("run-order").textContent.replaceAll(" ","")!==letters) throw new Error("Error in order");
            if(by("inspect-more").hash!=='#'+project+'-'+reader+'-early-ABCD-'+letters) throw new Error("Explorer link");
            seen[letters]=read();
            for(let i=0;i<4;i++) {
              const li=arr.children[i];
              const up=li.querySelector('[data-step="-1"]');
              const down=li.querySelector('[data-step="1"]');
              if(up.getAttribute("aria-disabled")!==String(i===0) ||
                 down.getAttribute("aria-disabled")!==String(i===3)) throw new Error("Boundary");
              if(i===3) continue;
              down.click();
              const other=letters.substring(0,i)+letters[i+1]+letters[i]+letters.substring(i+2);
              if(key()!==other) throw new Error("Unexpected movement");
              visit();
              up.click();
              if(key()!==letters) throw new Error("Undo");
            }
          }
          visit();
          output.push([project,reader,presets.reverse(),seen]);
        }
      }
      return output;
    }""")
    for project,reader,presets,values in results:
        row,=[q for q in prim if q["project"]==project and q["reader"]==reader]
        assert presets==[[row[k+"_order"],row[k+"_flags"]+" of "+row["n"]+" flagged"] for k in ("low","high")]
        assert set(values)=={"".join(p) for p in permutations("ABCD")}
        for order,counts in values.items():
            for (n,length),view in zip(counts,("full","bm1")):
                assert panel[project,reader,order,view]==n
                assert abs(length-400*n/int(row["n"]))<1e-6
    assert len(results)==len(prim)==4
    print("Checked 8 film counts, 192 bar values and all neighboring moves.")


def until(page,expr,arg=None,limit=10):
    """Use the browser's own page policy, including its restriction on eval."""
    end=time.monotonic()+limit
    while not page.evaluate(expr,arg):
        if time.monotonic()>end:raise TimeoutError("Timeout waiting for "+expr[:90])
        page.wait_for_timeout(45)

def check_player(browser,document,base,portable,js=True):
    ctx=browser.new_context(viewport={"width":1320,"height":904},
                            java_script_enabled=js,offline=portable)
    page=ctx.new_page()
    errors=[]
    net=[]
    page.on("pageerror",lambda error:errors.append(error.name))
    page.on("request",lambda r:net.append((r.url,r.resource_type)))
    page.on("console",lambda msg:errors.append(msg.text[:120]) if msg.type=="error" else None)
    page.set_default_timeout(7000)
    page.goto(base+"conference.html",wait_until="domcontentloaded")
    count=len(document["scenes"])
    assert page.locator(".section").count()==page.locator("#chapters .jump").count()==count
    assert page.locator("details").count()==count
    if not js:
        assert page.locator("#try").is_hidden()
        assert page.locator("#movie[controls]").count()==1
        assert page.locator("#start").is_hidden()
        page.locator("#chapters .jump").nth(1).click()
        assert page.url.endswith("#text-"+document["scenes"][1]["id"])
        assert not errors,errors[:4]
        ctx.close()
        print("Without scripts, chapters reach the transcript and video controls remain.")
        return
    until(page,"() => movie.readyState >= 1")
    page.evaluate("() => {movie.muted=true;}")
    assert not page.evaluate("() => movie.autoplay || !movie.paused || !!movie.error")
    assert abs(page.evaluate("movie.duration")-document["frames"]/30)<.01
    for width in [1460,1320,1100,1001,1000,810,670,564,446,390,358,320]:
        page.set_viewport_size({"width":width,"height":871})
        assert page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
            movie.clientWidth>=315 && Math.abs(movie.clientWidth/movie.clientHeight-16/9)<.02 &&
            chapters.clientHeight>100 && chapters.scrollHeight>chapters.clientHeight &&
            [...document.querySelectorAll('nav a,.list .jump')].every(e => e.getBoundingClientRect().right<=innerWidth+1)"""),width
    page.set_viewport_size({"width":390,"height":862})
    page.locator("#start").focus()
    page.keyboard.press("Enter")
    until(page,"() => !movie.paused && movie.currentTime>0.07 && movie.controls")
    assert page.locator("#start").is_hidden()
    page.evaluate("""() => {movie.pause();for(const q of movie.textTracks)q.mode=q.kind==='captions'?'showing':'hidden';}""")
    n=len(subtitles(document))
    until(page,"n => [...movie.textTracks].some(t=>t.kind==='captions' && t.cues?.length===n)",arg=n)
    if not portable:
        until(page,"n => [...movie.textTracks].some(t=>t.kind==='chapters' && t.cues?.length===n)",arg=count)
    for i in list(range(count-1,-1,-1)):
        d=document["scenes"][i]
        if i==count//2:page.set_viewport_size({"width":1238,"height":844})
        page.locator("#chapters .jump").nth(i).click()
        target=d["global_start"]/30
        # The media clock can update before the text track after seeking.
        first=next(a/30 for a,b,_ in subtitles(document) if a>=d["global_start"])
        until(page,"""([target,first]) => !movie.paused && !movie.seeking &&
                  movie.currentTime>=target+.42 && movie.currentTime<target+3 &&
                  [...movie.textTracks].some(t=>t.kind==='captions' && t.activeCues?.length===1 &&
                      Math.abs(t.activeCues[0].startTime-first)<.004)""",arg=[target,first])
        state=page.evaluate("""() => {
          movie.pause();
          return [document.querySelector('.jump[aria-current]')?.dataset.id,
             document.getElementById('follow').getAttribute('href'),
             [...movie.textTracks].find(t => t.kind==='captions')?.activeCues.length,
             !movie.error && document.getElementById('notice').hidden];
        }""")
        assert state==[d["id"],"#text-"+d["id"],1,True],(d["id"],state)
    page.locator(".section .jump").last.click()
    until(page,"t => !movie.seeking && movie.currentTime>t+.2",arg=document["scenes"][-1]["global_start"]/30)
    page.evaluate("movie.pause()")
    page.locator("#follow").click()
    assert page.url.endswith("#text-close")
    page.locator("#text-close summary").click()
    assert page.locator("#text-close li").first.is_visible()
    check_demo(page)
    page.goto(base+"conference.html?chapter=pairs")
    until(page,"() => movie.paused && movie.controls && !movie.seeking && document.querySelector('.jump[aria-current]')?.dataset.id==='pairs'")
    paired=next(s for s in document["scenes"] if s["id"]=="pairs")
    # The paused decoder in WebKit may stop a frame past the requested time.
    assert abs(page.evaluate("movie.currentTime")-paired["global_start"]/30-.48)<2/30
    assert not errors,errors[:4]
    # WebKit draws native player controls from in-memory image objects.
    blob = "blob:null/" if portable else "blob:"+base
    outside=[kind for url,kind in net if not url.startswith(base) and not (
        kind=="image" and url.startswith(blob) and re.fullmatch("[0-9a-f-]{36}",url[len(blob):]))]
    assert not outside, outside[:4]
    ctx.close()
    print("Offline files" if portable else "Loopback web",
          "passed",count,"seeks,",n,"captions and twelve display widths.")


def check_all(engine="chromium"):
    document=json.loads(DATA.read_bytes())
    server=ThreadingHTTPServer(("127.0.0.1",0),TestServer)
    worker=Thread(target=server.serve_forever,daemon=True)
    worker.start()
    base=f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as p:
            for name in (("chromium","firefox","webkit") if engine=="all" else (engine,)):
                opts={"args":["--disable-gpu","--disable-background-networking","--mute-audio"]} if name=="chromium" else {}
                b=getattr(p,name).launch(headless=True,**opts)
                print(name,b.version,flush=True)
                try:
                    check_player(b,document,OLD.resolve().as_uri()+"/",True)
                    check_player(b,document,base,False)
                    check_player(b,document,base,False,False)
                finally:
                    b.close()
    finally:
        server.shutdown()
        server.server_close()
        worker.join()


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",default="chromium",choices=("chromium","firefox","webkit","all"))
    check_all(parser.parse_args().engine)
