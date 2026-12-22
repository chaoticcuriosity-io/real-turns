"""Build the comparison of reduced aggregate releases on the alarm page."""
from html import escape
from pathlib import Path
import sys

import menu_bounds as mb

ROOT=Path(__file__).resolve().parent
PAGE=ROOT/"docs"/"changes.html"
BEGIN="<!-- public counts -->"
END="<!-- end public counts -->"
LINK="https://github.com/chaoticcuriosity-io/real-turns/blob/main/"
STEPS=[("totals-only","Alarm totals","gap_low","gap_high"),
       ("totals-pairs","Add retrieval flips","paired_low","paired_high"),
       ("totals-observed","Add display flips","gap_paired","gap_paired")]


def number(x):
    return f"{x:+.2f}".replace("-","−")


def limits(row):
    label=({"mono":"Mono","excel":"Excel"}[row["project"]]+" · "+
           {"q1":"Qwen 1.5B","phi":"Phi Mini"}[row["reader"]])
    bars=[]
    values=[]
    for tag,_,lo,hi in STEPS:
        a,b=[100*row[k]/row["display_pairs"] for k in (lo,hi)]
        if not -20<=a<=b<=45:
            raise ValueError("Axis")
        color="observed" if a==b else "fixed" if a>0 or b<0 else "open"
        key=tag+" "+color
        text=number(a) if a==b else number(a)+" to "+number(b)
        values.append(f'<span class="{key}">{text}</span>')
        left,right=[round(5*(v+20),5) for v in (a,b)]
        if a==b:
            bar=f'<line x1="{left}" x2="{left}" y1="4" y2="20"/>'
        else:
            bar=f'<line x1="{left}" x2="{right}" y1="12" y2="12"/>'
        bars.append(f'<g class="{key}">{bar}</g>')
    guides=''.join(f'<line x1="{x}" y1="1" x2="{x}" y2="23"/>' for x in (0,100,200,300))
    return (f'<div class="ma-row"><span>{escape(label)}</span>'
            '<svg viewBox="0 0 325 24" preserveAspectRatio="none" aria-hidden="true">'
            f'<g class="ma-grid">{guides}</g>{"".join(bars)}</svg>'
            f'<strong>{"".join(values)}</strong></div>')


def render():
    mb.build(True)
    rows=mb.compute()
    mb.compare(rows)
    rows=[r for r in rows if r["project"]!="pilot"]
    score=[sum(r[lo]>0 for r in rows) for t,label,lo,hi in STEPS]
    if len(rows)!=8 or score!=[2,7,8]:
        raise ValueError("Check comparisons")
    radio="".join(f'<input type="radio" name="reveal" id="{key}"'+(" checked" if i==0 else "")+
                  f'><label for="{key}">{name}</label>' for i,(key,name,lo,hi) in enumerate(STEPS))
    sections=[]
    for edit,title in [("any","Any other display"),("neighbor","Swap neighboring verdicts")]:
        section=''.join(limits(row) for row in rows if row["edit"]==edit)
        sections.append(f'<h3>{title}</h3><div class="ma-axis" aria-hidden="true">'
                        '<span>−20</span><span>0</span><span>+20</span><span>+40</span></div>'+section)
    return f"""<section id="totals" class="chapter">
<div class="label">Public counts</div>
<div class="content">
<h2>How much must an auditor see?</h2>
<p>This figure always uses the 480 additional displays and the same proposals. Start with the alarm totals on each display, then add one paired change count at a time for each comparison. Watch which ranges still include zero.</p>
<fieldset class="ma-plot">
<legend>Information available</legend>
{radio}
<div class="ma-body">
<div class="ma-lead" aria-live="polite">
<p class="totals-only"><strong>{score[0]} of 8</strong> comparisons already imply more display flips, even without any overlap counts. Both are broad edits on Qwen.</p>
<p class="totals-pairs"><strong>{score[1]} of 8</strong> require more display flips once the retrieval flip count is known. Phi on Excel after a swap could still go either way.</p>
<p class="totals-observed"><strong>{score[2]} of 8</strong> show more display flips on the observed proposals. The smallest gap was just 0.32 points. Uncertainty about other samples remains.</p>
</div>
<p class="ma-explain">Display flips minus retrieval flips in percentage points. Positive values mean more display flips. The dark vertical line marks zero.</p>
{"".join(sections)}
</div>
</fieldset>
<p class="ma-explain">The bars connect the smallest and largest possible gaps. Some intermediate values may be impossible. A range crossing zero leaves the direction open. The earlier sampling intervals answer a separate question. This check trusts that each column uses the same 29 Mono or 135 Excel proposals.</p>
<p>All three steps use aggregate data. The published code runs offline with standard Python. No individual decisions are needed to check the arithmetic.</p>
<div class="links"><a href="{LINK}MARGINS.md">Proof and pilot results ↗</a><a href="{LINK}menu_bounds.py">Reproduce from counts ↗</a><a href="{LINK}results/menu_bounds.csv">Exact integer limits ↗</a></div>
</div></section>"""


def build(check=True):
    text=PAGE.read_text(encoding="utf-8")
    head,tail=text.split(BEGIN)
    _,tail=tail.split(END)
    page=head+BEGIN+"\n"+render()+"\n"+END+tail
    if check:
        if text!=page:
            raise ValueError("Rebuild the public limits on changes.html")
    else:
        PAGE.write_text(page,encoding="utf8",newline="\n")
    print("Checked aggregate disclosure figure.")


if __name__=="__main__":
    if sys.argv[1:] not in (["--build"],["--check"]):
        raise SystemExit("Use --build or --check")
    build(sys.argv[1:]==["--check"])
