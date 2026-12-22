"""Build aggregate figure data for Study 64, without importing the private scorers."""
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "docs" / "agreementdata.js"
PANELS = ("direction", "other", "structure")
VIEWS = ("earlier", "latest", "full")
DESIGNS = ("single", "alphabetical", "cyclic", "balanced")


def rows(which):
    with (ROOT / "results" / ("unsupported_"+which+".csv")).open(encoding="utf-8-sig", newline="") as src:
        return list(csv.DictReader(src))


def values():
    counts, effects, stay = (rows(k) for k in ("counts", "contrasts", "persistence"))
    def select(table, **where):
        item, = [r for r in table if all(r[k] == v for k,v in where.items())]
        return item
    out = {}
    for view in VIEWS:
        for design in DESIGNS:
            records = []
            for name in PANELS:
                keys = dict(view=view, design=design, frame=name)
                z = select(effects, **keys)
                rec = dict(name=name, n=int(z["n"]), groups=int(z["groups"]), forms=int(z["forms"]))
                rec["gap"] = int(z["numerator"])*100/int(z["denominator"])
                if z["lower"]:
                    rec["interval"] = [float(z["lower"]), float(z["upper"])]
                if view == "earlier":
                    t = select(stay, **keys)
                    rec["always"] = int(t["always_same"])
                for key in ("shared", "independent"):
                    a = select(counts, policy=key, **keys)
                    rec[key] = {k:int(a[k]) for k in ("same_definite", "opposite", "both_withhold", "both_absent", "total")}
                    block = rec[key]
                    block["one"] = block["total"] - sum(block[k] for k in ("same_definite", "opposite", "both_withhold"))
                    assert all(0 <= x <= block["total"] for x in block.values())
                    assert block["total"] == rec["n"] * rec["forms"] ** (1 if key == "shared" else 2)
                    assert abs(block["same_definite"] * 100 / block["total"] - float(z[key + "_pct"])) < 1e-8
                records.append(rec)
            out[view+"-"+design] = records
    return out


def build():
    return "window.agreementFigure="+json.dumps(values(), sort_keys=True, separators=(",", ":"))+";\n"


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("Use --check to validate without writing")
    text = build()
    if sys.argv[1:]:
        assert DEST.read_text(encoding="utf-8-sig") == text
    else:
        DEST.write_text(text, encoding="utf8", newline="\n")
    print("Verified 36 joint judgment comparisons on the earlier and visible requests.")
