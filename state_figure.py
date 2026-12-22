"""Build a figure of Study 73 means, sign bands and intervals from public numbers."""
import csv
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "docs" / "statedata.js"
MEASURES = ("quarter", "half", "three_quarters", "final", "conflict", "literal_b")
BANDS = ("0_10", "10_25", "25_50", "50_75", "75_90", "90_100")
PANELS = (("q1", "mono"), ("q1", "excel"), ("phi", "mono"), ("phi", "excel"))


def rows(stem):
    with (ROOT/"results"/(stem+".csv")).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def checked(x):
    if not x:
        raise ValueError("Recheck the public monitor state figure")


def pick(records, **key):
    x, = (q for q in records if all(q[k] == v for k, v in key.items()))
    return x


def build(check=False):
    effects, tests, earlier = map(rows, ("state_differences","state_criteria","transfer_primary"))
    checked(len(effects) == 48 and len(tests) == 12)
    orders = {}
    for m, p in PANELS:
        a = pick(earlier, reader=m, project=p)
        pair = [a["low_order"], a["high_order"]]
        checked(all(sorted(x) == list("ABCD") for x in pair))
        checked(orders.setdefault(m, pair) == pair)
    def collect(r, key):
        band = r[key+"_band"]
        vals = [float(r[key+suffix]) for suffix in ("","_low","_high","_equal")]
        checked(all(math.isfinite(v) for v in vals) and vals[1] <= vals[2] and band in BANDS)
        return dict(mean=vals[0], lo=vals[1], hi=vals[2], equal=vals[3], band=band)
    comparisons = {}
    for kind in MEASURES:
        for setting in ("original", "balanced"):
            base = dict(measure=kind, lettering=setting)
            result = pick(tests, **base)
            primary = (kind, setting) == ("half", "original")
            checked(result["role"] == ("primary" if primary else "secondary"))
            values = []
            for m, p in PANELS:
                r = pick(effects, **base, reader=m, project=p)
                x, y = collect(r, "aligned"), collect(r, "crossed")
                checked(abs(x["mean"]+y["mean"]-2*float(r["descriptions"])) < 2.1e-8)
                checked(abs(x["mean"]-y["mean"]-2*float(r["letters"])) < 2.1e-8)
                values.append(dict(reader=m, project=p, n=int(r["n"]), groups=int(r["groups"]),
                                   block=r["block"], aligned=x, crossed=y))
            if any(r["aligned"]["band"] != BANDS[-1] for r in values):
                status = "control_missed"
            elif all(r["crossed"]["band"] in BANDS[-2:] for r in values):
                status = "description"
            elif all(r["crossed"]["band"] in BANDS[:2] for r in values):
                status = "letters"
            else:
                status = "mixed"
            checked(status == result["decision"])
            comparisons[kind+"-"+setting] = dict(primary=primary, decision=status, rows=values)
    content = "window.monitorReadings="+json.dumps({"orders":orders, "data":comparisons},
                                                   separators=(",",":"), allow_nan=False)+";\n"
    if check:
        checked(DEST.read_text(encoding="utf8") == content)
    else:
        DEST.write_text(content, encoding="utf8", newline="\n")
    print("Verified all internal and output contrasts from the two monitors.")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("Use --check or no arguments")
    build(sys.argv[1:] == ["--check"])
