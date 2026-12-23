"""Exercise and print the public HTML talk using an offline Chromium context.

Run after research_talk.py with the Playwright version in REPRODUCE.md.
The output stays under output/pdf. Never open a private reviewer page here.
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

from research_talk import build, sections

ROOT = Path(__file__).resolve().parent
SOURCE = (ROOT/"docs"/"talk.html").as_uri()
SIZES = [(1440,965),(1280,836),(1000,768),(910,650),(820,580),(781,750),
         (780,760),(658,660),(640,730),(460,920),(390,860),(320,640)]


def inspect(browser, width, height, js=True):
    ctx=browser.new_context(offline=True, java_script_enabled=js, viewport={"width":width,"height":height})
    page=ctx.new_page()
    errors=[]
    page.on("pageerror",lambda e:errors.append(type(e).__name__))
    page.on("request",lambda r:errors.append("Nonlocal request") if not r.url.startswith("file:") else None)
    page.on("requestfailed",lambda r:errors.append("File failed"))
    page.on("console",lambda m:errors.append(m.type) if m.type=="error" else None)
    page.goto(SOURCE+"#alarms")
    if js:
        assert page.locator("article:visible").get_attribute("id")=="alarms"
        page.keyboard.press("n")
        assert page.locator("aside:visible").count()==1
        page.keyboard.press("n")
        page.keyboard.press("ArrowRight")
        assert page.url.endswith("#selection")
        page.keyboard.press("Home")
        assert page.locator("#back").is_disabled()
        page.keyboard.press("End")
        assert page.locator("#forward").is_disabled()
        page.select_option("#jump","cutoff")
        assert page.locator("article:visible").get_attribute("id")=="cutoff"
        page.locator("#all").click()
        page.locator("#notes").click()
    assert page.locator("article:visible").count()==len(sections())
    assert page.locator("aside:visible").count()==len(sections())
    for key,_,_,_,_,notes,sources in sections():
        t = page.locator("#"+key)
        assert t.locator("aside ul").first.locator("li").all_text_contents()==notes
        assert t.locator("aside a").all_text_contents()==[a for a,b in sources]
    failures = page.evaluate("""() => {
        const out=[];
        if(document.documentElement.scrollWidth>innerWidth+1) out.push('Horizontal overflow');
        for(const s of document.querySelectorAll('.slide')){
            const b=s.getBoundingClientRect(),name=s.parentElement.id;
            if(innerWidth>780){
                const h=s.querySelector('h1,h2');
                if(Math.abs(b.height-b.width*9/16)>1) out.push(name+' ratio');
                if(h.getBoundingClientRect().height>1.1*parseFloat(getComputedStyle(h).lineHeight))out.push(name+' title');
            }
            for(const t of s.querySelectorAll('.scroll'))if(t.scrollWidth>t.clientWidth+1)out.push(name+' table');
            const footer=s.querySelector('footer').getBoundingClientRect();
            if(footer.bottom>b.bottom)out.push(name+' footer');
            if(s.querySelector('.main').getBoundingClientRect().bottom>footer.top+1)out.push(name+' overlap');
        }
        return out;
    }""")
    assert not failures, (width,failures)
    if js and width==1280:
        page.locator("#all").click()
        assert page.locator("article:visible").count()==1
        page.emulate_media(media="print")
        assert page.locator("article:visible").count()==len(sections()) and page.locator("aside:visible").count()==0
        pdf=page.pdf(prefer_css_page_size=True,print_background=True,tagged=True,outline=True)
        assert pdf.startswith(b"%PDF-") and b"file:" not in pdf.lower()
        # Date metadata changes every render. A fixed build is compared by
        # content in report_test.py. We do not rewrite the browser's metadata.
        out=ROOT/"output"/"pdf"/"talk.pdf"
        out.parent.mkdir(exist_ok=True,parents=True)
        out.write_bytes(pdf)
    assert not errors, (width,errors)
    ctx.close()


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Use standard Python to keep the tests enabled")
    build(True)
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--disable-gpu","--disable-background-networking"])
        for w,h in SIZES:
            inspect(b,w,h)
        inspect(b,1280,836,False)
        b.close()
    print("Checked seminar navigation, notes and layout at",len(SIZES),"widths plus static mode.")
