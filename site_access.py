"""Check default states of public research pages on disk without opening any review evidence.

Optional local developer tool. Read REPRODUCE.md for the isolated setup.
The automated checks cannot replace keyboard and screen-reader testing.
"""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
AXE = "880970c081707360e64f34cea25ff91892f5bc95675b0776925b9709dd8a68bb"
WIDTHS = (360, 1380)
SCAN = """async () => {
  const results=await axe.run(document,{
    runOnly:{type:"tag",values:["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa","best-practice"]},
    resultTypes:["violations","incomplete"]
  });
  const issues=results.violations.map(r=>[r.id,r.nodes.length,r.nodes[0].target[0]]);
  const manual=results.incomplete.map(r=>r.id);
  return {issues,manual,overflow:document.documentElement.scrollWidth-innerWidth};
}"""


def scan(path):
    from playwright.sync_api import sync_playwright

    script = path.read_bytes()
    if sha256(script).hexdigest() != AXE:
        raise ValueError("Expected axe-core 4.10.3, unmodified axe.min.js")
    root = (ROOT/"docs").resolve()
    pages = sorted(root.glob("*.html"))
    if not pages:
        raise ValueError("Missing research site")
    failures = 0
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, args=[
            "--disable-gpu", "--disable-background-networking", "--mute-audio"])
        print("Chromium", b.version, "and axe-core 4.10.3")
        try:
            for width in WIDTHS:
                ctx = b.new_context(offline=True, viewport={"width":width, "height":925})
                ctx.add_init_script(script=script.decode("utf-8"))
                review = Counter()
                for item in pages:
                    if item.resolve().parent != root or not re.fullmatch("[a-z0-9_-]+", item.stem):
                        raise ValueError("Unexpected file in docs")
                    page = ctx.new_page()
                    errors = []
                    page.on("pageerror", lambda error: errors.append(error.name))
                    page.goto(item.as_uri(), wait_until="load")
                    page.evaluate("() => document.fonts.ready.then(() => true)")
                    page.wait_for_timeout(120)
                    findings = page.evaluate(SCAN)
                    for rule, nodes, first in findings["issues"]:
                        print(item.name, width, rule, nodes, first)
                        failures += 1
                    if errors or findings["overflow"] > 1:
                        print(item.name, width, "Script errors", errors, "page overflow", findings["overflow"])
                        failures += 1
                    review.update(findings["manual"])
                    page.close()
                print(width, "pixels,", len(pages), "default pages.")
                print("Inconclusive checks and numbers of pages to inspect manually", dict(sorted(review.items())))
                ctx.close()
        finally:
            b.close()
    if failures:
        raise ValueError(f"{failures} automated findings to investigate")
    print("No findings on these automated checks. Other interactions and user experience still need review.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("axe", type=Path, help="Local axe-core 4.10.3 axe.min.js")
    scan(parser.parse_args().axe)
