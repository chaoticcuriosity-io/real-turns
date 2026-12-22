"""Public diagram for the first request and possible later queries."""
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
DEST = ROOT/"docs"/"pathsdata.js"


def row(stem, **test):
    with (ROOT/"results"/(stem+".csv")).open(encoding="utf-8-sig", newline="") as source:
        result, = [r for r in csv.DictReader(source) if all(r[k] == v for k, v in test.items())]
    return result


def counts(entry, names):
    result = {k:int(entry[k]) for k in names.split()}
    if min(result.values()) < 0:
        raise ValueError("Expected nonnegative count")
    return result


def limits(stem, project, frame):
    q = row(stem, project=project, frame=frame)
    tag = q["release"]
    if tag not in ("exact", "outward", "withheld"):
        raise ValueError("Unknown protection")
    out = dict(mode=tag)
    if tag != "withheld":
        out.update(counts(q, "lower upper"))
    if tag == "exact":
        out.update(counts(q, "variable"))
        out.update({k:float(q[k]) for k in ("fraction","equal_groups","low95","high95")})
    return out


def project_data(project):
    cohort = counts(row("review_census_frames", frame=project), "n shown censored absent")
    older = row("transfer_scope_screening", source=project, tier="clean")
    judged = row("transfer_scope_primary", source=project, tier="clean", kind="tool", view="full")
    if int(older["n"]) != cohort["n"] or judged["n"] != judged["unresolved"]:
        raise ValueError("Incompatible proxy denominators")
    out = dict(cohort=cohort, updates=int(older["updates"]), nominees=int(judged["n"]),
               latest=int(row("wording_selection", frame=project)["bm_latest"]),
               alarms=counts(row("review_pair_limits", project=project), "changes_low changes_high"))
    for frame in ("all","before_bundle"):
        group = counts(row("sequence_coverage", project=project, frame=frame),
                       "windows sessions groups multiple opportunities")
        group["keep"] = limits("sequence_retention", project, frame)
        a = row("sequence_disagreement", project=project, frame=frame)
        if a["release"] != "outward" or int(a["windows"]) != group["windows"] or any(
                a[k] for k in ("variable","equal_groups","fraction","low95","high95","guaranteed_majority")):
            raise ValueError("Revisit the protected disagreement limits")
        group["disagreement"] = counts(a,"lower upper")
        out[frame] = group
    return out


def audit_panel():
    """Static interval graphics. The CSS switch needs no script or remote assets."""
    def mark(v):
        if not 0<=v<=0.5:
            raise ValueError("Audit plot axis")
        return f"{20+720*v:.4f}"

    def chart(measure, project):
        z = row("occurrence_windows", project=project, measure=measure)
        if z["detail"]!="exact" or z["low"]!=z["high"]:
            raise ValueError("Expected released position on chart")
        n, value, groups = (int(z[k]) for k in ("windows","low","groups"))
        if round(value/n,8)!=float(z["fraction"]):
            raise ValueError("Inconsistent display estimate")
        rate, lo, hi, equal = (float(z[k]) for k in ("fraction","low95","high95","equal_groups"))
        label = "Pi Mono" if project=="mono" else "Pi for Excel"
        a,b,y,d = map(mark,(lo,hi,rate,equal))
        ticks = "".join(f'<path d="M{i} 0v30"/>' for i in range(20,381,72))
        return (f'<div class="op-row" data-project="{project}" data-measure="{measure}">'
                f'<div class="op-name"><b>{label}</b><span class="op-win">{value} of {n} windows</span>'
                f'<span class="op-grp">{groups} linked groups</span></div>'
                '<svg viewBox="0 0 400 30" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
                f'<g stroke="#ccd6d2">{ticks}<path d="M20 15h360"/></g>'
                '<g class="op-win" stroke="#00685c">'
                f'<line x1="{a}" x2="{b}" y1="15" y2="15" stroke-width="4"/>'
                f'<path d="M{a} 6v18M{b} 6v18" stroke-width="2.5"/>'
                f'<circle cx="{y}" cy="15" r="9" fill="#00685c" stroke="white" stroke-width="2"/></g>'
                f'<g class="op-grp"><rect x="{float(d)-8:.4f}" y="7" width="16" height="16" fill="#ad4320" '
                f'transform="rotate(45 {d} 15)"/></g></svg>'
                f'<div class="op-win op-value"><b>{rate:.1%}</b><span>{lo:.1%}–{hi:.1%}</span></div>'
                f'<div class="op-grp op-value"><b>{equal:.1%}</b></div></div>')

    def pair(measure, title):
        scale = "".join(f"<span>{p}%</span>" for p in range(0,51,10))
        return (f'<h3>{title}</h3>\n<div class="op-ticks" aria-hidden="true">{scale}</div>\n'+
                "\n".join(chart(measure,k) for k in ("mono","excel")))

    x = row("occurrence_totals",project="excel")
    if not x["calls"] or row("occurrence_totals",project="mono")["calls"]:
        raise ValueError("Unexpected release of occurrence totals")
    calls,displays = int(x["calls"]),int(x["displays"])
    root = "https://github.com/chaoticcuriosity-io/real-turns/blob/main/"
    return f'''<section class="chapter" id="display-audit">
<div><div class="label">Audit &nbsp; / &nbsp; 74A</div><h2>What could a reviewer see?</h2></div>
<div>
<p>In Pi for Excel, <b>{calls} eligible calls became {displays} distinct displays</b> after removing repeats within each window. An omitted field could distinguish two calls that look the same.</p>
<fieldset class="op-figure">
<legend>Give equal weight to each</legend>
<input type="radio" name="op-weight" id="op-window" checked><label for="op-window">Window</label>
<input type="radio" name="op-weight" id="op-group"><label for="op-group">Linked group</label>
<div class="op-note">
<p class="op-win">The dot is the share of windows. The line spans the middle 95% of 5,000 draws of whole groups. The scale runs from 0 to 50%.</p>
<p class="op-grp">The diamond is the average of the fractions within groups. A group with many windows counts as much as one with few. The scale runs from 0 to 50%.</p>
</div>
{pair("repeated","A display appeared more than once")}
{pair("first_omits","The first display omitted an argument field")}
</fieldset>
<p class="fine">Both figures use the whole windows. A repeated display does not establish a retry. The omitted field may be irrelevant. We did not compare its contents. Mono’s two counts of seven need not refer to the same windows.</p>
<div class="refs"><a href="{root}OCCURRENCES.md">Analysis and correction ↗</a><a href="{root}results/occurrence_windows.csv">Counts and intervals ↗</a><a href="history.html#study-74A">Source history →</a></div>
</div>
</section>'''


def build(check=True):
    path = DEST.with_name("paths.html")
    old = path.read_text(encoding="utf8")
    before,rest = old.split("<!-- display audit -->")
    body,after = rest.split("<!-- end display audit -->")
    replacement = "\n"+audit_panel()+"\n"
    if check and body!=replacement:
        raise ValueError("Stale occurrence audit")
    if not check:
        path.write_text(before+"<!-- display audit -->"+replacement+
                        "<!-- end display audit -->"+after,encoding="utf8",newline="\n")
    projects = {k:project_data(k) for k in ("mono","excel")}
    targets = counts(row("review_census_requires"), "targets n additional")
    earlier = counts(row("sequence_nominations"), "n earlier_additional matched")
    if sum(q["nominees"] for q in projects.values()) != earlier["n"] or earlier["n"] != earlier["matched"]:
        raise ValueError("Earlier path coverage changed")
    data = dict(projects=projects, targets=targets, earlier=earlier)
    asset = "window.pathCounts="+json.dumps(data, sort_keys=True, separators=(",",":"))+";\n"
    if check:
        if DEST.read_text(encoding="utf8") != asset:
            raise ValueError("Stale proposal comparison")
    else:
        DEST.write_text(asset, encoding="utf8", newline="\n")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("Use --check or no arguments")
    build(bool(sys.argv[1:]))
    print("Verified proposal counts in both projects and both frames.")
