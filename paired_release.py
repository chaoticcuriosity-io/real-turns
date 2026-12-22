"""Prevent release of selected conditional outcomes in older paired tables.

These checks precede public distribution. They never edit a scoring cache.
Use public_counts.py on a separate copy of the aggregate outputs.
"""
from collections import defaultdict
from pathlib import Path
import csv

CODES="ABCD"
GRID=tuple(a+b for a in CODES for b in CODES)
# Related subgroups are handled together to avoid direct subtraction.
FAMILY={
    "larger_transitions":"project reader interface",
    "constraint_paired":"project reader interface",
    "constraint_repeat":"project reader interface",
    "prior_changes":"project model first last panel",
    "fidelity_primary":"project reader display",
    "fidelity_selection":"project reader first second",
    "fidelity_coverage":"project reader target first second",
}
RELEASE=set(FAMILY)|{"fidelity_views","adjacent_edges","adjacent_effects"}


def read(path):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def take(r,*names):
    return sum(int(r[k]) for k in names)


def small(n,*values):
    return any(1 in (v,n-v) for v in values)


def vulnerable(row):
    if all(not row[x] for x in GRID):
        return True
    if not all(row[x].isdigit() for x in GRID):
        raise ValueError("Incomplete pairing grid")
    n=take(row,*GRID)
    # Examine every directional margin and the set of changed decisions.
    margins=[take(row,*(a+b for b in CODES)) for a in CODES]
    margins.extend(take(row,*(b+a for b in CODES)) for a in CODES)
    margins.append(take(row,*(a+a for a in CODES)))
    return small(n,*margins)


def eligible(r):
    return all(r[k]!="" for k in GRID)


def protected(name,rows):
    """Return suppressed column sets. An existing blank matrix stays blank."""
    omit=[set() for _ in rows]
    families=defaultdict(list)
    for j,r in enumerate(rows):
        if name in FAMILY:
            key=tuple(r[c] for c in FAMILY[name].split())
            families[key].append(j)
            if name=="larger_transitions" and small(int(r["pairs"]),int(r["changed"])):
                omit[j].update(("added","lost"))
            if name.startswith("constraint_") and small(int(r["paired"]),int(r["changes"]),
                                                        int(r["first_C"]),int(r["second_C"])):
                omit[j].update(("enter_C","leave_C"))
            if name=="prior_changes" and r["changes"] and small(int(r["paired"]),int(r["changes"])):
                omit[j].update(("add_alarm","drop_alarm"))
        elif name=="fidelity_views":
            if r["changes"] and small(int(r["n"]),int(r["changes"])):
                omit[j].update(("added","lost"))
                omit[j].update(f"{x}_{k}" for x in ("full","view") for k in CODES)
            elif r["full_B"] and small(int(r["n"]),int(r["full_B"]),int(r["view_B"])):
                omit[j].update(("added","lost"))
        elif name=="adjacent_edges":
            if small(int(r["n"]),take(r,"gained","lost"),take(r,"evidence_gained","evidence_lost")):
                omit[j].add("both_changed")
        elif name=="adjacent_effects":
            # Single-display aggregates can give back an omitted value.
            if r["family"]=="canonical":
                omit[j].update(("swap_only","both","evidence_only","neither"))
        else:
            raise ValueError("Unexpected paired table")
    for entries in families.values():
        if any(rows[i].get("n")!="0" and vulnerable(rows[i]) for i in entries):
            for i in entries:
                omit[i].update(GRID)
                if name=="prior_changes":
                    omit[i].update(("add_alarm","drop_alarm"))
    return omit


def policy(name,rows):
    result=[]
    for r,fields in zip(rows,protected(name,rows),strict=True):
        out=r.copy()
        for k in fields:
            if k not in out:
                raise ValueError("Missing paired column in "+name)
            out[k]=""
        result.append(out)
    return result


def validate(name,before,after):
    if not before or len(before)!=len(after) or policy(name,after)!=after:
        raise ValueError("Unstable paired suppression in "+name)
    if name in FAMILY:
        if any(vulnerable(r) for r in after if eligible(r)):
            raise ValueError("Exposed conditioning margin in "+name)
        if any(any(r[k] for k in GRID) and not eligible(r) for r in after):
            raise ValueError("Incomplete public matrix")
    for a,b in zip(before,after,strict=True):
        if any(b[k] and b[k]!=a[k] for k in a):
            raise ValueError("Changed an observed value")


def run(folder,apply=False):
    affected={}
    for name in sorted(RELEASE):
        path=folder/(name+".csv")
        rows=read(path)
        clean=policy(name,rows)
        validate(name,rows,clean)
        affected[name]=sum(bool(fields) for fields in protected(name,clean))
        if not apply and rows!=clean:
            raise ValueError("Exposed conditional detail in "+name)
        if apply and rows!=clean:
            dest=path.with_suffix(".partial")
            with dest.open("w",encoding="utf8",newline="") as stream:
                out=csv.DictWriter(stream,fieldnames=rows[0],lineterminator="\n")
                out.writeheader()
                out.writerows(clean)
            dest.replace(path)
    print("Checked paired-table controls in",len(affected),"files.")
    return affected
