"""Public two-reader pairing figure. Consult only Study 63 released counts."""
from pathlib import Path
import csv
import json
import sys

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "docs" / "screeningdata.js"
STATUSES = ("both", "only_q", "only_m", "neither")


def checked(condition):
    if not condition:
        raise ValueError("Check the released screen pairing tables")


def build(check=False):
    tables = {}
    for stem in ("contrasts", "counts", "nominations", "bounds"):
        with (ROOT / "results" / ("joint_screen_" + stem + ".csv")).open(encoding="utf8", newline="") as f:
            tables[stem] = list(csv.DictReader(f))

    def cell(stem, **where):
        r, = [v for v in tables[stem] if all(v[k] == str(x) for k, x in where.items())]
        return r

    out = {}
    for project, n in (("pi", 196), ("mono", 83), ("excel", 330)):
        for design, forms in (("grid", 144), ("alpha", 12)):
            base = dict(project=project, n=n, design=design, forms=forms)
            z = cell("contrasts", **base, population="all")
            checked(z["withheld"] == "0")
            values = []
            for policy, pairs in (("shared", forms), ("independent", forms**2)):
                r = cell("counts", **base, population="all", policy=policy, pairs=pairs)
                votes = [int(r[k]) for k in STATUSES]
                checked(min(votes) >= 0 and sum(votes) == int(r["total"]) == pairs*n)
                checked(votes[0] + votes[3] == int(r["agree"]))
                w = cell("nominations", **base, panel="all", policy=policy, pairs=pairs)
                accepted = int(w["accepted"])
                checked(votes[0] <= accepted <= pairs*n-votes[3])
                checked(abs(float(w["mean"]) - accepted/pairs) < 1e-9)
                values.append([*votes, accepted])
            a, b = values
            d = [a[i]*forms-b[i] for i in range(5)]
            checked(d[0] == -d[1] == -d[2] == d[3])
            checked(2*d[0] == int(z["numerator"]) and int(z["denominator"]) == n*forms**2)
            checked(abs(float(z["gap_pp"]) - 200*d[0]/(n*forms**2)) < 1e-9)
            bounds = cell("bounds", **base, panel="all")
            checked(d[4] == int(bounds["shared_minus_independent"]))
            checked(abs(float(bounds["net"]) - d[4]/forms**2) < 1e-9)
            interval = []
            if int(z["groups"]) >= 10:
                interval = [float(z[k]) for k in ("lower", "upper")]
                checked(-100 <= interval[0] <= interval[1] <= 100)
            else:
                checked(not z["lower"] and not z["upper"])
            out[project + "-" + design] = dict(n=n, g=int(z["groups"]), f=forms, ci=interval,
                                                shared=a, independent=b)
    content = "window.screenPairs=" + json.dumps(out, separators=(",", ":"), allow_nan=False) + ";\n"
    if check:
        checked(DEST.read_text(encoding="utf8") == content)
    else:
        DEST.write_text(content, encoding="utf8", newline="\n")
    print("Verified all six pairing comparisons, vote margins and mean nominations.")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("Use --check or no arguments")
    build(sys.argv[1:] == ["--check"])
