"""Freeze the disjoint filtered-WildChat draw from footer metadata alone."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import random

import pyarrow.parquet as pq

from freeze import verify
from ranges import Remote
from sources import P, check, load, save, uid

ROOT = P / "direction"
ROOT.mkdir(exist_ok=True)
FILE = ROOT / "group_plan.json"


def draw(entry):
    k, f = entry
    pf = pq.ParquetFile(Remote(f), pre_buffer=False)
    old = sorted(load(P / "chat" / f"{k}.json")["groups"])
    assert len(old) == len(set(old)) == 10
    pool = sorted(set(range(pf.num_row_groups)) - set(old))
    selected = sorted(random.Random(uid("chat-direction-v2", 2106, k)).sample(pool, min(40,len(pool))))
    assert not set(old) & set(selected)
    return k, dict(n_groups=pf.num_row_groups, selected=selected, pilot=old,
                   rows=sum(pf.metadata.row_group(j).num_rows for j in selected))


def digest(plan):
    return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def create():
    verify()
    data = check("wc")
    with ThreadPoolExecutor(max_workers=3) as pool:
        plan = dict(pool.map(draw, sorted(data.items())))
    if FILE.exists() and plan != load(FILE):
        raise ValueError("Stop to review selection mismatch")
    save(FILE, plan)
    print("New groups",sum(len(v["selected"]) for v in plan.values()),
          "new rows",sum(v["rows"] for v in plan.values()),"sha256",digest(plan))


if __name__ == "__main__":
    create()
