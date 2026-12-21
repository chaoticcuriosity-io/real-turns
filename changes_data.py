"""Two aggregate figures. CSV counts only, no network or case information."""
import json
from pathlib import Path
from feedback_data import read

DOCS=Path(__file__).resolve().parent/"docs"


def chart():
    out={}
    for table in ("variation_fractions","adjacent_effects"):
        wide=table.startswith("variation")
        rows=read(table,**({"view":"full"} if wide else {}))
        for r in rows:
            family=r["family"]
            mode="wide" if wide else r["part"]
            key=r["project"]+"_"+r["reader"]
            z=out.setdefault(family+"-"+mode,{})
            assert key not in z
            z[key]=dict(n=int(r["n"]),groups=int(r["components"]),
                display=int(r["display_changes" if wide else "swap_changes"]),
                displayTotal=int(r["display_pairs" if wide else "comparisons"]),
                evidence=int(r["evidence_changes"]),evidenceTotal=int(r["evidence_pairs" if wide else "comparisons"]),
                higher=int(r["display_higher" if wide else "point_higher"]),
                equal=int(r["same" if wide else "point_same"]),
                low=float(r["lower9875"]) if r["lower9875"] else None,
                high=float(r["upper9875"]) if r["upper9875"] else None)
            t=z[key]
            assert abs(t["display"]/t["displayTotal"]-t["evidence"]/t["evidenceTotal"]-float(r["difference"]))<1e-8
    assert len(out)==20 and all(len(rows)==6 for rows in out.values())
    return out


def neighbors():
    out={}
    for r in read("adjacent_edges"):
        panel=r["project"]+"_"+r["reader"]
        key=r["assignment"]+r["meanings"]
        turn=out.setdefault(panel,{}).setdefault(key,[])
        assert len(turn)+1==int(r["row"])
        turn.append([int(r["gained"]),int(r["lost"])])
    assert len(out)==6 and all(len(d)==576 and all(len(a)==3 for a in d.values()) for d in out.values())
    return out


def build(check=False):
    for file,variable,content in [("changegraph","changeData",chart()),("orderlinks","orderEdges",neighbors())]:
        path=DOCS/(file+".js")
        s='"use strict";\nwindow.'+variable+"="+json.dumps(content,separators=(",",":"))+";\n"
        if check:
            if path.read_text(encoding="utf-8-sig")!=s:
                raise ValueError("Rebuild "+file)
        else:
            path.write_text(s,encoding="utf8",newline="\n")


if __name__=="__main__":
    build()
