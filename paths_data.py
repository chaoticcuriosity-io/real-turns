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


def build(check=True):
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
