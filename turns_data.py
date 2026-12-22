"""Package the two single-message measurements using only released project totals."""
import csv
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent


def rows(stem):
    path=HERE/"results"/("positions_"+stem+".csv")
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def build(check=True):
    pairs=rows("pairs")
    quotas=rows("quota")
    lists=rows("lists")
    out={}
    for z in lists:
        if z["order"]!="ascending":
            continue
        key="-".join(z[k] for k in ("view","budget","project","reader"))
        if key in out:
            raise ValueError("Repeated chart key")
        p,=[r for r in pairs if r["interface"]=="balanced" and r["first"]==z["view"] and
            r["second"]=="uniform" and all(z[k]==r[k] for k in ("reader","project","n"))]
        q,=[r for r in quotas if all(r[k]==z[k] for k in ("reader","project","n","budget","slots","order"))]
        cell={k:int(z[k]) for k in ("n","slots","replaced","overlap")}
        cell.update({k:int(p[k]) for k in "groups closer tied farther".split()})
        cell.update({k:float(p[k]) for k in ("first_tv","second_tv","change")})
        cell.update({k:float(p[k]) if p[k] else None for k in ("lower","upper")})
        cell.update({k:int(q[k]) for k in ("minimum","maximum")})
        cell.update(uniform=float(q["uniform"]),delta_share=float(z["delta_share"]),direction=z["direction"])
        if abs(cell["first_tv"]-cell["second_tv"]-cell["change"])>1e-9:
            raise ValueError("Position baseline mismatch")
        if abs(cell["replaced"]-cell["uniform"]-cell["delta_share"]*cell["slots"])>1e-8:
            raise ValueError("List baseline mismatch")
        out[key]=cell
    if len(out)!=144:
        raise ValueError("Chart needs four methods, three quotas, three projects and four readers")
    code="window.turnMeasures="+json.dumps(out,sort_keys=True,separators=(",",":"))+";\n"
    path=HERE/"docs"/"turnsdata.js"
    if check:
        if path.read_text(encoding="utf8")!=code:
            raise ValueError("Stale single-message chart")
    else:
        path.write_text(code,encoding="utf8",newline="\n")


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--check"]):
        raise SystemExit("Use --check or no options")
    build(bool(sys.argv[1:]))
    print("Checked 144 single-message chart entries.")
