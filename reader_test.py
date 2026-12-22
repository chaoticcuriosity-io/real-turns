"""Open the portable edition in an offline Chromium context with Playwright.

Use on an archive you built locally from the reviewed public checkout.
The manifest is a consistency check, not authentication of external files.
"""
from hashlib import sha256
from pathlib import Path
import json
import time
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import sync_playwright


def unpack(folder):
    bundle = Path(__file__).resolve().parent / "output" / "real-turns-reader.zip"
    with ZipFile(bundle) as z:
        entries = z.namelist()
        assert len(entries) == len(set(entries))
        checks = z.read("real-turns/SHA256SUMS").decode("ascii")
        expected = {}
        for line in checks.splitlines():
            digest, name = line.split("  ", 1)
            assert re.fullmatch(r"[a-f0-9]{64}", digest)
            assert re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", name)
            dest = folder / name
            assert dest.resolve().is_relative_to(folder) and "real-turns/"+name not in expected
            expected["real-turns/"+name] = digest
        assert set(entries) == set(expected) | {"real-turns/SHA256SUMS"}
        for k,v in expected.items():
            value = z.read(k)
            assert sha256(value).hexdigest() == v
            path = folder / k.removeprefix("real-turns/")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value)


def deep_links(page, base):
    from reference_paths import audit
    links = audit()
    for path,anchor in links:
        name = Path(path).name
        assert re.fullmatch(r"[a-z]+\.html",name)
        assert re.fullmatch(r"[A-Za-z0-9_+&=.%-]+",anchor)
        page.goto((base/name).as_uri()+"#"+anchor,wait_until="load")
        selected = page.evaluate("""([name,key])=>{
            const id=k=>document.getElementById(k);
            const v=k=>id(k).value;
            const on=k=>id(k).getAttribute("aria-pressed")==="true";
            const pins={bounds:"permalink",capacity:"share",changes:"permalink",
                corrections:"pin",error:"link",explorer:"permalink",feedback:"permalink",
                matching:"stateLink",roles:"permalink",turns:"pin",wording:"permalink"};
            const k=name.split(".")[0];
            if(k in pins) return id(pins[k]).hash.slice(1);
            if(k==="agreement")return ["earlier","latest","full"].find(on)+"-"+v("design");
            if(k==="citations")return v("project")+"-"+(on("counts")?"counts":"rates");
            if(k==="cutoffs"){
                const mode=["advance","hindsight","rotation"].find(on);
                return mode+"-"+v(mode==="hindsight"?"goal":"cut");
            }
            if(k==="evaluations"){
                const q=new URLSearchParams(key);
                return [...q].every(([s,val])=>v(s)===val)&&
                    [...document.querySelectorAll("tbody tr")].some(r=>!r.hidden)?key:"";
            }
            if(k==="paired")return ["frame","reader","calls","fold"].map(v).join("-");
            if(k==="paths")return v("project")+"-"+v("frame");
            if(k==="screening")return v("sample")+"-"+v("forms");
            if(k==="states")return ["measure","lettering","reader","comparison"].map(v).join("-");
            if(k==="timing")return v("policy")+"-"+document.querySelector('[data-cap][aria-pressed="true"]').dataset.cap;
            if(k==="visibility")return v("measure")==="retention"?"retention":"alarm-"+v("cut");
            throw Error("Check new interactive destination "+name);
        }""",[name,anchor])
        assert selected == anchor, (name,anchor,selected)
    for name,dest in [("index.html","EVIDENCE_MAP.csv"),("index.html","REFERENCES.bib"),
                      ("studies.html","FINDINGS.csv")]:
        page.goto((base/name).as_uri())
        assert (base/dest).is_file()
        assert page.locator(f'a[href="{dest}"]').count() >= 1
    print(f"Opened all {len(links)} interactive settings offline and checked three downloads.",flush=True)


def offline_film(page, base):
    """Exercise the actual stream whenever Chromium stops a speculative range read."""
    doc = json.loads((base / "data/video_cues.json").read_bytes())
    duration = doc["frames"]/doc["fps"]
    def reached(expression):
        until = time.monotonic()+12
        while time.monotonic()<until:
            if page.evaluate(expression):
                return
            page.wait_for_timeout(60)
        raise RuntimeError("Film did not advance")
    reached("() => movie.readyState>=1 && !movie.error")
    meta = page.evaluate("() => [movie.currentSrc, movie.videoWidth, movie.videoHeight, movie.duration]")
    assert meta[:3] == [(base / "conference.mp4").as_uri(), 1920, 1080]
    assert abs(meta[3]-duration)<.025
    page.evaluate("async () => {movie.muted=true; await movie.play()}")
    reached("() => !movie.error && movie.currentTime>.25")
    page.evaluate("() => { movie.pause(); movie.currentTime=movie.duration-3 }")
    reached("() => !movie.seeking && !movie.error && movie.readyState>=2 && Math.abs(movie.currentTime-(movie.duration-3))<.1")
    page.evaluate("async () => {await movie.play()}")
    reached("() => movie.currentTime>movie.duration-2.75 && !movie.error")
    page.evaluate("() => movie.pause()")


def examine(browser, base, width, exhaustive):
    ctx = browser.new_context(offline=True, viewport={"width":width,"height":900})
    page = ctx.new_page()
    faults = []
    page.on("request",lambda r: faults.append("Nonlocal request "+r.url[:80])
            if not r.url.startswith("file:") else None)
    def request_failure(r):
        # Chromium can abort a successful range once it has buffered enough.
        # Permit only this exact event. Test decoding at both ends separately.
        if (r.url == (base/"conference.mp4").as_uri() and r.resource_type == "media"
                and r.failure == "net::ERR_ABORTED"
                and re.fullmatch(r"bytes=[0-9]+-[0-9]*",r.headers.get("range",""))):
            return
        faults.append("File load failed "+r.url.split("/")[-1][:80])
    page.on("requestfailed",request_failure)
    page.on("console",lambda m: faults.append(m.text[:150]) if m.type=="error" else None)
    page.on("pageerror",lambda e: faults.append(str(e)[:150]))
    pages = sorted(p.relative_to(base).as_posix() for p in base.rglob("*.html")) if exhaustive else [
        *sorted(p.name for p in base.glob("*.html")),
        "read/README.html","read/STUDIES.html","read/HISTORY.html","read/REPORT.html",
        "read/TRANSPARENCY.html","read/analysis.ipynb.html","read/protocols/65-alarm-error.html",
        "code/alarm_error.py.html","tables/floor_coverage.html","tables/adjacent_edges.html"]
    for name in pages:
        page.goto((base/name).as_uri(),wait_until="load")
        assert page.title() and page.locator("main").count() == 1, name
        if name == "conference.html":
            offline_film(page,base)
        check = page.evaluate("""() => ({
            overflow:Math.max(0,document.documentElement.scrollWidth-innerWidth),
            broken:Array.from(document.images).filter(i=>!i.complete || !i.naturalWidth).length,
            styles:document.styleSheets.length,
            remote:Array.from(document.querySelectorAll("a[href]")).filter(a=>
              a.href.startsWith("https://chaoticcuriosity-io.github.io/real-turns/")).length
        })""")
        if check["overflow"]>1 or check["broken"] or not check["styles"] or check["remote"]:
            faults.append((name,check))
        if len(faults)>15:
            break
    if faults:
        raise RuntimeError((width,faults))
    page.goto((base/"error.html").as_uri()+"#mono-phi-full-80-10")
    assert page.locator("#answer").inner_text()=="6.54%"
    page.locator('button[data-level="100"]').click()
    assert page.locator("#test").text_content()=="Target ruled out"
    href = page.locator("#counts").evaluate("a=>a.href")
    assert href == (base/"results/floor_coverage.csv").as_uri() and (base/"results/floor_coverage.csv").is_file()
    page.locator("header nav a").nth(1).click()
    assert page.url.endswith("studies.html#study-65")
    if width == 1200:
        deep_links(page, base)
    assert not faults, faults
    ctx.close()
    print(f"Checked {len(pages)} documents and local interaction at {width}px",flush=True)


def main():
    if not __debug__ or sys.argv[1:] not in ([],["--all"]):
        raise SystemExit("Run normally for selected files or --all to render each document")
    with TemporaryDirectory(prefix="real-turns-test-") as temp:
        base = Path(temp).resolve()
        unpack(base)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True,args=["--disable-background-networking","--disable-gpu"])
            for width in (1200,390,320):
                examine(browser,base,width,width==1200 and bool(sys.argv[1:]))
            browser.close()


if __name__ == "__main__":
    main()
