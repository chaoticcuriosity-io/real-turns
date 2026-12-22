"""78. Private scoring of complete responses and release of screened aggregates.

Use --check-inputs to test all keys and structural answers before scoring.
No response from the missing-message task is loaded in that mode.
"""
from collections import Counter, defaultdict
import csv
from itertools import product
import random
from pathlib import Path
import sys

from binding_analysis import totals
import missing_turns as job
import missing_release as release
from sources import save

OUT = Path("results")
GROUPS = dict(pi=17, mono=9, excel=33)
BAD = job.g.INVALID
PAIR = "retrieved"
RETRIEVED = ("one", "two")
ALL = (*job.VIEWS, PAIR)


def subset_requests(rows, jobs):
    """Check the cross-product from occurrences, independently of returned codes."""
    events = {r.id:r for r in rows}
    look = {(j.case,j.view,j.orientation,j.target,j.assignment):j for j in jobs if j.case in events}
    assert len(look) == 24*len(events)
    absent = {v:set() for v in job.VIEWS}
    for rid,r in events.items():
        for v,indices in job.selections(r).items():
            seen = 0
            for t in job.TARGETS:
                index = len(r.text)-t
                expected = f"u{index}" if index in indices else "none"
                seen += expected != "none"
                for ori,code in product(job.ORIENTATIONS, job.CODES):
                    j = look[rid,v,ori,t,code]
                    assert j.expected == expected and expected in j.mapping.values()
                    assert set(j.mapping.values()) == {"none","unclear"} | {f"u{i}" for i in indices}
            if seen == 0:
                absent[v].add(rid)
            assert v != "full" or seen == 2
            assert v != "one" or seen <= 1
    assert not absent["full"] and absent["two"] <= absent["one"]
    absent[PAIR] = absent["one"] & absent["two"]
    return look, absent


def effects(rows, start, end):
    """One equally weighted row per proposal, keeping linked groups intact."""
    grouped = defaultdict(list)
    for r in rows:
        grouped[r.cluster].append(int(r.id in end)-int(r.id in start))
    pairs = [(sum(grouped[k]),len(grouped[k])) for k in sorted(grouped)]
    groups = len(pairs)
    n = len(rows)
    diff = len(end)-len(start)
    assert sum(x for x,_ in pairs) == diff and sum(d for _,d in pairs) == n
    assert abs(diff) <= n and n >= 10 and groups >= 5
    equal = sum(x/d for x,d in pairs)/groups
    leave = [(diff-x)/(n-d) for x,d in pairs]
    assert min(leave)-1e-12 <= diff/n <= max(leave)+1e-12
    low = high = None
    if groups >= 10:
        rng = random.Random(2106)
        values = []
        for _ in range(5000):
            x,d = zip(*rng.choices(pairs,k=groups), strict=True)
            values.append(sum(x)/sum(d))
        values.sort()
        low,high = values[31],values[4968]
    return dict(end_only=len(end-start), start_only=len(start-end),
                equal_groups=equal, min_delete=min(leave), max_delete=max(leave),
                low9875=low, high9875=high)


def diagnose(rows, lookup, saved, view, ori, condition):
    """A given attempt contributes to exactly one condition, regardless of validity."""
    counts = Counter()
    active = set()
    complement = set()
    eligible = set()
    groups = set()
    for r in rows:
        for t,a in product(job.TARGETS,job.CODES):
            j = lookup[r.id,view,ori,t,a]
            if (j.expected=="none") != (condition=="absent"):
                continue
            eligible.add(r.id)
            groups.add(r.cluster)
            answer = saved[j.key]["answer"]
            if answer in ("none","unclear",BAD):
                kind = answer
            elif answer == j.expected:
                kind = "correct_message"
            else:
                assert answer in j.mapping.values() and answer.startswith("u")
                kind = "other_message"
            counts[kind] += 1
            event = kind == ("other_message" if condition=="absent" else "correct_message")
            (active if event else complement).add(r.id)
    assert active | complement == eligible
    assert condition != "absent" or not counts["correct_message"]
    return dict(attempts=counts.total(), proposals=len(eligible), groups=len(groups),
                events=counts["other_message" if condition=="absent" else "correct_message"],
                event_support=len(active), complement_support=len(complement),
                counts=dict(counts))


def successes(rows, lookup, saved):
    good = {}
    for v,ori in product(job.VIEWS,job.ORIENTATIONS):
        good[v,ori] = set()
        for r in rows:
            ok = []
            for t,a in product(job.TARGETS,job.CODES):
                j = lookup[r.id,v,ori,t,a]
                ok.append(saved[j.key]["answer"] == j.expected)
            assert len(ok) == 4
            if all(ok):
                good[v,ori].add(r.id)
    for ori in job.ORIENTATIONS:
        good[PAIR,ori] = good["one",ori] & good["two",ori]
    return good


def compute(keys, rows, lookup, absent, saved):
    good = successes(rows,lookup,saved)
    n = len(rows)
    positions = []
    for view in ALL:
        left,right = good[view,"start"],good[view,"end"]
        delta = len(right)-len(left)
        assert n == keys["n"] and delta == len(right-left)-len(left-right)
        positions.append(dict(**keys,view=view,always_absent=len(absent[view]),
            start=len(left),end=len(right),net=delta,
            reliability=int(10*len(right)>=9*n) if view in ("full",PAIR) and keys["project"]!="pi" else None,
            improvement=int(10*delta>=n) if view==PAIR and keys["project"]!="pi" else None,
            **(effects(rows,left,right) if view==PAIR else {})))
    details = []
    for v,ori in product(RETRIEVED,job.ORIENTATIONS):
        new = [dict(view=v,orientation=ori,condition=c,**diagnose(rows,lookup,saved,v,ori,c))
               for c in ("absent","present")]
        assert sum(d["attempts"] for d in new) == 4*n
        assert sum(d["counts"].get("correct_message",0)+
                   (d["counts"].get("none",0) if d["condition"]=="absent" else 0)
                   for d in new) == sum(saved[j.key]["answer"]==j.expected for j in lookup.values()
                                         if j.view==v and j.orientation==ori)
        details.extend(new)
    raw = [saved[j.key] for j in lookup.values()]
    cost = totals(raw)
    assert cost.pop("n") == 24*n
    cost["input_tokens"] = cost.pop("prompt")
    work = dict(**keys,attempts=len(raw),**cost)
    assert sum(d["counts"].get(BAD,0) for d in details) + sum(
        saved[j.key]["answer"]==BAD for j in lookup.values() if j.view=="full") == cost["invalid"]
    return dict(positions=positions, diagnostics=details, work=work,
                protect=release.protect(n,good,absent))


def main(args):
    if not __debug__ or args not in ([],["--check-inputs"]):
        raise SystemExit("Use --check-inputs or no arguments, with assertions enabled.")
    job.verify()
    records = job.g.observations()
    release.check_blocks()
    panels = []
    first = {}
    for reader in job.g.MODELS:
        jobs = job.plan(reader,records)
        if not args:
            saved = job.service.load_checked(job.path(reader),jobs,complete=True,check=job.b.verify_one)
        allkeys = set()
        for project in job.PROJECTS:
            rows = job.sample(records,project)
            groups = len({r.cluster for r in rows})
            keys = dict(project=project,reader=reader,n=len(rows),groups=groups)
            assert len(rows) == job.SIZES[project] and groups == GROUPS[project]
            lookup,absent = subset_requests(rows,jobs)
            assert absent == first.setdefault(project,absent)
            allkeys.update(j.key for j in lookup.values())
            missing = sum(j.expected=="none" for j in lookup.values() if j.view=="one" and j.target==1)
            assert missing == 4*job.MISSING[project]
            if not args:
                panels.append(compute(keys,rows,lookup,absent,saved))
        assert len(allkeys) == len(jobs) == 4488
    if args:
        print("78. Checked both readers, all eligibility keys, partitions and structural answers.")
        return
    public = release.export(panels)
    release.audit(public)
    save(job.g.OUT/"missing_tables_private.json",panels)
    for name,rows in public.items():
        with (OUT/("missing_"+name+".csv")).open("w",encoding="utf8",newline="") as f:
            writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    release.audit(release.read(OUT))
    print("78. Checked 8,976 fresh requests, paired effects and linked disclosure rules.")


if __name__ == "__main__":
    main(sys.argv[1:])
