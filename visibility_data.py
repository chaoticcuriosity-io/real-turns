"""Make a small offline figure from the published visibility limits."""
import json
from pathlib import Path
import sys
import frame_limits as limits

OUT = Path(__file__).resolve().parent / "docs" / "visibilitydata.js"


def build(check=True):
    limits.build(check=True)
    panels = []
    for r in limits.read("frame_alarm_limits"):
        values = limits.values(r, "shown withheld net_shown lower_net upper_net")
        panels.append([r["project"],r["reader"],int(r["cutoff_pct"]),*values])
    for r in limits.read("frame_latest_limits"):
        values = limits.values(r, "shown withheld retained_shown lower upper")
        panels.append([r["project"],r["view"],0,*values])
    if len(panels) != 16:
        raise ValueError("Wrong number of visibility limits")
    text = "window.visibleResults="+json.dumps(panels, separators=(",",":"))+";\n"
    if check:
        if OUT.read_text(encoding="utf8") != text:
            raise ValueError("Stale visibility comparison")
    else:
        OUT.write_text(text,encoding="utf8", newline="\n")


if __name__ == "__main__":
    if sys.argv[1:] not in ([],["--check"]):
        raise SystemExit("Build with no arguments or verify with --check.")
    build(bool(sys.argv[1:]))
