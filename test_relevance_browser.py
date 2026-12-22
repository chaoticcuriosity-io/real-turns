"""Real offline instrument and blank navigation, with no ratings or screenshots."""
import sys
from playwright.sync_api import sync_playwright
from relevance_paths import PAGE, saved


def main():
    saved()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--disable-background-networking","--disable-gpu"])
        dest = PAGE.resolve().as_uri()
        for w, h in [(1350,1000),(1024,960),(904,850),(768,940),(570,890),(390,1060),(320,1000)]:
            failed = []
            context = browser.new_context(viewport={"width": w, "height": h}, offline=True, accept_downloads=False)
            page = context.new_page()
            page.on("pageerror", lambda err: failed.append(1))
            page.on("request", lambda req: failed.append(1) if req.url != dest else None)
            page.on("console", lambda msg: failed.append(1) if msg.type == "error" else None)
            page.goto(dest)
            state = page.evaluate("""() => {
              const el=id=>document.getElementById(id);
              let blocked=0, violations=0, overflow=0;
              if(el("jump").options.length!==413)return false;
              for(let i=0;i<413;i++){
                el("jump").value=String(i);
                el("jump").dispatchEvent(new Event("change"));
                const gated=el("assessment").hidden;
                if(gated)blocked++;
                const turns=[...document.querySelectorAll("article pre")];
                if(gated!==el("first").hidden || (gated&&el("history").textContent) ||
                   (!gated&&turns.length<2) || el("action").textContent || !el("candidate").hidden ||
                   !el("second").hidden || el("change").value || el("relation").value ||
                   !el("export").disabled || (i<100&&gated) || turns.some(z=>z.children.length) ||
                   document.querySelector("a,img,iframe,object,form,link,article input"))violations++;
                if(document.documentElement.scrollWidth>innerWidth)overflow++;
              }
              return [blocked,violations,overflow];
            }""")
            if state != [307,0,0] or failed:
                print("Navigation or isolation failed at width", w)
                raise RuntimeError("Instrument")
            print(w, "all 413 paths checked, 307 gated, no early proposal or external request")
            context.close()
        browser.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Offline review check stopped", type(exc).__name__)
        sys.exit(1)
