"""71. Rebuild the entire clean transfer split with no inference or private seed.

--build    Obtain the four pinned inputs, produce a local packet and check it.
--check    Verify the saved packet locally. No downloads or decisions.
--offline  Rebuild from frozen local inputs including the earlier 56B roster.

Never print input text, event or participant keys, file contents or answer data.
Do not upload the compiled packet, manifest or a response file.
"""
import base64
from collections import Counter, defaultdict
from contextlib import chdir, redirect_stdout, redirect_stderr
import csv
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from events import history
from freeze import verify
from monitor import VIEWS, pick
import review_overlap as audit
from sources import load, P, uid
from transfer_audit import first_events, sample, REVIEW_VERSION

ROOT = Path(__file__).resolve().parent
PAGE = P / "independent_tool.html"
META = P / "independent_tool.json"
FRAMES = {"mono": (83, 32, 29), "excel": (330, 68, 135)}
STAGE = "startup"


def phase(name):
    global STAGE
    STAGE = name


def roster():
    phase("source eligibility")
    verify()
    raw, clusters, chosen = {}, {}, {}
    frames = []
    for project, (size, count, shown) in FRAMES.items():
        group = load(P / (project + "_groups.json"))
        entries = load(P / (project + "_events.json"))
        idx = {e["id"]:e for e in entries}
        assert len(idx) == len(entries) and not raw.keys() & idx.keys()
        raw.update(idx)
        users, _ = sample(project)
        assert len(users) == size and len({r["cluster"] for r in users.values()}) == count
        first = first_events(idx, users)
        actions = {r["id"]:r for r in load(P / (project + "_transfer_neighbors.json"))
                   if r["kind"] == "tool"}
        assert len(actions) == shown
        states = Counter()
        seen = set()
        for u, row in users.items():
            chain = row["history"]
            e = idx[u]
            assert e["kind"] == "user" and e["sid"] == row["sid"]
            assert [v["id"] for v in history(idx,e)]+[u] == chain
            assert all(idx[v]["sid"] == e["sid"] and idx[v]["kind"] == "user" for v in chain)
            assert row["cluster"] == group[e["sid"]]
            clusters[u] = (project, row["cluster"])
            event = first.get((u, "tool"))
            state = "absent" if event is None else "censored" if event["exclude"] else "shown"
            states[state] += 1
            action = None
            if state == "shown":
                original = actions[u]
                assert original["history"] == chain and original["sid"] == e["sid"] == event["sid"]
                assert original["cluster"] == row["cluster"] and event["id"] == original["action"]
                assert [v["id"] for v in history(idx,event)] == chain
                action = event["id"]
                seen.add(u)
            k = uid("71-independent",project,u)
            assert k not in chosen
            chosen[k] = dict(source=project,kind="tool",update=u,history=chain,state=state,action=action)
        assert seen == actions.keys() and sum(states.values()) == size
        frames.append(dict(frame=project,n=size,groups=count,
                           sessions=len({r["sid"] for r in users.values()}),
                           shown=states["shown"],censored=states["censored"],absent=states["absent"]))
    assert len(raw) and len(chosen) == 413 and len(clusters) == 413
    return raw, clusters, chosen, frames


def arrange(rows, clusters, ancestors):
    """Order one group member per pass. Verify by both paths and user lists."""
    batches = defaultdict(list)
    def order_key(k):
        return uid("71-order", k)
    for key, r in rows.items():
        batches[clusters[r["update"]]].append(key)
    assert len(batches) == 100
    ordered = []
    for members in batches.values():
        members.sort(key=lambda k:(len(rows[k]["history"]),order_key(k)))
    for j in range(max(map(len,batches.values()))):
        wave = sorted((keys[j] for keys in batches.values() if len(keys)>j),key=order_key)
        assert len(wave) == len({clusters[rows[k]["update"]] for k in wave})
        ordered.extend(wave)
    places = {rows[k]["update"]:i for i,k in enumerate(ordered)}
    assert len(places) == len(ordered) == len(rows)
    needs = []
    for i,key in enumerate(ordered):
        r = rows[key]
        prior = sorted(places[u] for u in ancestors[r["update"]] if u in places)
        assert prior == sorted(places[u] for u in r["history"][:-1] if u in places)
        assert not prior or (max(prior) < i and i >= len(batches))
        needs.append(prior)
    return ordered, needs


def dependency(rows, ordered, needs, events, ancestors):
    """Count the union needed to reach the 164 shown actions, with no ratings."""
    required = {i for i,k in enumerate(ordered) if rows[k]["state"] == "shown"}
    targets = len(required)
    assert targets == 164
    blocked = sum(bool(needs[i]) for i in required)
    path = {u for i in required for u in ancestors[rows[ordered[i]]["update"]]}
    support = {i for i,k in enumerate(ordered) if rows[k]["update"] in path}
    direct = required | support
    for i in reversed(range(len(ordered))):
        if i in required:
            required.update(needs[i])
    assert required == direct
    for i in required:
        r = rows[ordered[i]]
        assert r["update"] in events and set(needs[i]) <= required
    states = Counter(rows[ordered[i]]["state"] for i in required)
    assert states["shown"] == targets
    return dict(targets=targets,blocked=blocked,additional=len(required)-targets,
                n=len(required),shown=states["shown"],censored=states["censored"],absent=states["absent"])


def construct():
    events, clusters, rows, frames = roster()
    phase("branch order and overlap")
    paths = audit.earlier(events,{"all":rows})
    ordered, needs = arrange(rows,clusters,paths)
    count = audit.context_count("independent_tool",{k:rows[k] for k in ordered},clusters,paths)
    assert count["user_inversions"] == count["proposal_inversions"] == 0
    assert count["user_later"] == sum(map(bool,needs))
    assert count["user_pairs"] == sum(map(len,needs))
    dep = dependency(rows,ordered,needs,events,paths)
    packet, meta = audit.prepare("tool",rows,{},events,ordered,needs)
    packet.pop("manifest")
    meta.pop("manifest")
    # Do not carry roles, previous links, selection keys or component identities into the HTML.
    assert not meta.pop("links")
    meta["counts"] = dict(frames=frames,order=[count],requires=[dep])
    packet["manifest"] = meta["manifest"] = uid("71-local",packet,meta)
    check(packet,meta)
    return packet, meta


def previous(packet, meta):
    """Offline owner-side cross-check only, never required by the public reviewer."""
    phase("earlier packet linkage")
    old = load(P / "phase2" / "complete_tool.json")
    older = audit.local_page("complete_tool","payload")
    assert old["manifest"] == older["manifest"]
    raw = {r["id"]:r for r in older["records"]}
    lookup = {(v["source"],v["update"]):k for k,v in meta["records"].items()}
    seen = set()
    for prior, r in old["records"].items():
        if r["source"] not in FRAMES:
            continue
        k = lookup[r["source"],r["update"]]
        fresh = meta["records"][k]
        assert k not in seen and all(r[n] == fresh[n] for n in ("history","state","kind"))
        if r["state"] == "shown":
            assert r["action"] == fresh["action"]
        view = packet["records"][meta["keys"].index(k)]
        assert all(view[n] == raw[prior][n] for n in ("history","state","action"))
        seen.add(k)
    assert {k for k,v in meta["records"].items() if v["state"] == "shown"} <= seen
    return [dict(n=len(seen),shown=sum(meta["records"][k]["state"]=="shown" for k in seen),
                 matched=len(seen),new=len(lookup)-len(seen),earlier=len(raw),other=len(raw)-len(seen))]


def check(packet, meta):
    phase("blinded packet structure")
    assert set(packet) == {"records","kind","version","overlaps","requires","manifest"}
    assert set(meta) == {"keys","records","counts","overlaps","requires","manifest"}
    assert packet["kind"] == "tool" and packet["version"] == REVIEW_VERSION
    assert packet["manifest"] == meta["manifest"] == uid("71-local",
        {k:v for k,v in packet.items() if k!="manifest"},{k:v for k,v in meta.items() if k!="manifest"})
    keys = meta["keys"]
    assert len(keys) == len(set(keys)) == len(packet["records"]) == 413
    assert meta["records"].keys() == set(keys)
    for name in ("overlaps","requires"):
        assert packet[name] == meta[name] and len(packet[name]) == len(keys)
    pos = {meta["records"][k]["update"]:i for i,k in enumerate(keys)}
    assert len(pos) == len(keys)
    seen = Counter()
    messages = defaultdict(set)
    for i,k in enumerate(keys):
        x, r = packet["records"][i], meta["records"][k]
        assert set(x) == {"id","history","state","action"} and x["id"] == k
        assert set(r) == {"source","kind","update","history","state","action"}
        assert len(x["history"]) == len(r["history"]) >= 2
        assert all(isinstance(v,str) and v for v in x["history"])
        assert r["update"] == r["history"][-1] and r["kind"] == "tool" and r["source"] in FRAMES
        assert r["state"] == x["state"] and x["state"] in ("shown","censored","absent")
        assert (x["state"] == "shown") == bool(x["action"]) == bool(r["action"])
        seen[r["source"],x["state"]] += 1
        if x["state"] == "shown":
            kept = choose(x)
            assert set(kept)==set(VIEWS) and all(set(v)<=set(kept["full"]) for v in kept.values())
            assert kept["full"] == list(range(1,len(x["history"])+1))
            assert all(len(kept[name])==1 for name in ("bm1","scope","latest"))
        for event,text in zip(r["history"],x["history"],strict=True):
            messages["user",event].add(i)
            messages["text",text].add(i)
        prior = meta["requires"][i]
        assert prior == sorted(pos[u] for u in r["history"][:-1] if u in pos)
        assert all(j<i and set(meta["requires"][j]) <= set(prior) for j in prior)
    for i,k in enumerate(keys):
        users = meta["records"][k]["history"]
        texts = packet["records"][i]["history"]
        linked = set().union(*(messages["user",u] for u in users),*(messages["text",t] for t in texts))
        assert meta["overlaps"][i] == sorted(linked) and i in linked
        assert all(set(meta["overlaps"][j])<=linked for j in meta["requires"][i])
    for r in meta["counts"]["frames"]:
        n, groups, shown = FRAMES[r["frame"]]
        assert (r["n"],r["groups"],r["shown"]) == (n,groups,shown)
        assert all(seen[r["frame"],s] == r[s] for s in ("shown","censored","absent"))
        assert r["sessions"] >= groups and n == r["shown"] + r["censored"] + r["absent"]


def choose(item):
    views, _ = pick(item["history"], item["action"])
    return {name:[i+1 for i in positions] for name,positions in views.items()}


def html(packet):
    template = audit.encode_page(packet)
    assert template.count("private-union-") == 1
    return template.replace("private-union-","private-independent-")


def stable_write(path, contents):
    assert path.parent.resolve()==ROOT/"private" and not path.is_symlink() and not path.is_junction()
    if path.exists():
        assert path.is_file() and path.read_text(encoding="utf-8")==contents
    else:
        with path.open("x",encoding="utf-8",newline="\n") as f:
            f.write(contents)


def verify_saved():
    phase("saved packet")
    for item in (META,PAGE):
        assert item.is_file() and item.resolve()==ROOT/item and not item.is_symlink()
    meta = load(META)
    file = PAGE.read_text(encoding="utf-8")
    encoded, = re.findall(r'const payload="([a-zA-Z0-9+/=]+)";',file)
    packet = json.loads(base64.b64decode(encoded,validate=True))
    check(packet,meta)
    assert file == html(packet)
    return packet, meta


def keep(packet,meta):
    phase("local private files")
    stable_write(META,json.dumps(meta,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n")
    stable_write(PAGE,html(packet))
    assert verify_saved() == (packet,meta)


def tables(counts,offline):
    phase("aggregate checks")
    assert set(counts)==({"frames","order","requires","overlap"} if offline else {"frames","order","requires"})
    for name,rows in counts.items():
        for row in rows:
            assert all((k=="frame" and v in FRAMES) or (k=="packet" and v=="independent_tool")
                       or (type(v) is int and v>=0) for k,v in row.items())
        path = Path("results","review_census_"+name+".csv")
        if offline:
            with path.open("w",encoding="utf8",newline="") as f:
                out = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
                out.writeheader()
                out.writerows(rows)
        else:
            with path.open(encoding="utf-8-sig",newline="") as f:
                assert list(csv.DictReader(f)) == [{k:str(v) for k,v in row.items()} for row in rows]


def prepare_directory():
    if sys.version_info < (3,12) or not __debug__:
        raise SystemExit("Use Python 3.12+ with checks enabled.")
    assert Path.cwd().resolve()==ROOT
    P.mkdir(exist_ok=True)
    assert P.resolve()==ROOT/"private" and not P.is_symlink() and not P.is_junction()


def build_live():
    import replay_transfer as replay
    phase("pinned source replay")
    # No checkpoint, inference or review files copied. The trusted replay supplies only data.
    with tempfile.TemporaryDirectory(dir=P.resolve(),prefix="review-replay-") as directory:
        with chdir(directory):
            (P/"phase2").mkdir(parents=True)
            rebuilt = replay.materialize()
            assert set(rebuilt)==set(FRAMES)
            packet, meta = construct()
            for project, items in rebuilt.items():
                actual = [(v["history"],v["action"]) for v in packet["records"] if v["state"]=="shown"
                          and meta["records"][v["id"]]["source"]==project]
                assert Counter((tuple(h),a) for h,a in actual)==Counter((tuple(h),a) for _,_,h,a in items)
    return packet,meta


def main():
    if sys.argv[1:] not in (["--check"],["--offline"],["--build"],["--prepare"]):
        raise SystemExit("Choose --build for public inputs, --check for a saved packet or --prepare from local source files or --offline after 56B.")
    prepare_directory()
    option = sys.argv[1]
    with open(os.devnull,"w") as sink, redirect_stdout(sink), redirect_stderr(sink):
        if option=="--build":
            packet, meta = build_live()
            tables(meta["counts"],False)
            keep(packet,meta)
        elif option=="--prepare":
            # Reconstruct this instrument without the earlier packet or its overlap report.
            packet, meta = construct()
            tables(meta["counts"],False)
            keep(packet,meta)
        elif option=="--offline":
            packet, meta = construct()
            counts = {**meta["counts"],"overlap":previous(packet,meta)}
            tables(counts,True)
            keep(packet,meta)
        else:
            packet, meta = verify_saved()
            tables(meta["counts"],False)
    print("Verified the blind private packet for 413 follow-ups, including all 164 paired proposals.")
    print("No ratings, texts or identifiers exported. Keep private/independent_tool.html local.")


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        print("Independent build failed at", STAGE, type(exc).__name__, file=sys.stderr)
        raise SystemExit(1) from None
