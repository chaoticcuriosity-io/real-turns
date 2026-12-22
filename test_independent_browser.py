"""Optional offline Chromium test of real source reconstruction. No answers or screenshots."""
import sys

from playwright.sync_api import sync_playwright
from independent_review import PAGE, prepare_directory, verify_saved


def main():
    prepare_directory()
    verify_saved()
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=['--disable-background-networking','--disable-gpu'])
        dest=PAGE.resolve().as_uri()
        for w,h in [(1350,1000),(1024,960),(765,850),(621,844),(390,1060),(320,1000)]:
            failed=[]
            context=browser.new_context(viewport={"width":w,"height":h},offline=True,accept_downloads=False)
            page=context.new_page()
            page.on("pageerror",lambda err:failed.append(1))
            page.on("request",lambda req:failed.append(1) if req.url!=dest else None)
            page.on("console",lambda msg:failed.append(1) if msg.type=='error' else None)
            page.goto(dest)
            state=page.evaluate("""() => {
              const field=id=>document.getElementById(id);
              let unavailable=0,issues=0,width=0;
              if(field("jump").options.length!==413) return false;
              for(let i=0;i<413;i++) {
                field("jump").value=String(i);
                field("jump").dispatchEvent(new Event("change"));
                const blocked=field("change").disabled;
                if(blocked)unavailable++;
                const turns=[...document.querySelectorAll("article pre")];
                if((blocked && !!field("history").textContent) || (!blocked && turns.length<2) ||
                  field("proposal").textContent || !field("inspect").hidden || !field("stage").hidden ||
                  !field("export").disabled || field("reveal").hidden!==blocked || (i<100&&blocked) ||
                  turns.some(z=>z.children.length) || document.querySelector("a,img,iframe,object,form,link,article input"))issues++;
                if(document.documentElement.scrollWidth>innerWidth)width++;
              }
              return [unavailable,issues,width];
            }""")
            if state!=[307,0,0] or failed:
                print("Navigation or isolation failed at viewport",w)
                raise RuntimeError("Structure")
            print(w,"413 navigation checks passed, 307 gated, zero external requests or layout overflow")
            context.close()
        browser.close()


if __name__=="__main__":
    try:
        main()
    except Exception as err:
        print("Offline interface check failed",type(err).__name__)
        sys.exit(1)
