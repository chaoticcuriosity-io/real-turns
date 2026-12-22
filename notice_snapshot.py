"""Release-day source check using public repository metadata only.

Compare revision and public status, the discussion inventory, and the current
visible comments in open threads. Do not request patches, print discussion
contents, carry author identities into the digest, or fetch session files.
Grouped fingerprints intentionally do not support a per-message lookup.

Use --review in the reviewer kit. --all needs the full research repository.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import chdir, redirect_stderr, redirect_stdout
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

REVIEW = ("pi", "tc", "mono", "excel")
# Recorded on 22 December 2026 UTC, after substantial analysis. These
# fingerprints cannot certify the contents of any earlier inventory.
REVIEW_PIN = "ea6dad9eaafa0f4cabfe4061b492a546b8148770cecc77696faec43757cabc08"
OTHER_PIN = "25907819fba2307512cc9003ece1fe1a13bb66afdf8de3c58350e6fdf63081bc"


def need(condition):
    if not condition:
        raise ValueError("Review the source and its notices")


def public(url):
    from sources import get
    return json.loads(get(url))


def hub(item):
    key, (repo, revision) = item
    need(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo))
    base = "https://huggingface.co/api/datasets/" + repo
    m = public(base)
    need(m["sha"] == revision and not m.get("private") and
         not m.get("disabled") and not m.get("gated"))
    license_id = m["cardData"]["license"]
    need(isinstance(license_id, str) and license_id)
    listing = public(base+"/discussions?status=all")
    # Require one complete page. Fail instead of silently losing a new thread.
    discussions = listing["discussions"]
    need(listing["start"] == 0 and listing["count"] == len(discussions))
    need(len(discussions) == len({r["num"] for r in discussions}))
    board = []
    for r in sorted(discussions, key=lambda x: x["num"]):
        number, state, total = r["num"], r["status"], r["numComments"]
        need(type(number) is int and number > 0 and type(total) is int and total >= 0)
        need(type(r["isPullRequest"]) is bool and isinstance(r["title"], str))
        visible = []
        if state == "open":
            # Do not request a pull request diff or open any links in a post.
            d = public(base + "/discussions/" + str(number))
            need(not d.get("diff") and d["status"] == state and d["title"] == r["title"])
            need(d["num"] == number)
            for e in d["events"]:
                if e["type"] != "comment":
                    continue
                info = e["data"]
                if info.get("hidden"):
                    visible.append(None)
                    continue
                raw = info["latest"]["raw"]
                need(isinstance(raw, str))
                visible.append(raw)
            need(len(visible) == total)
        board.append((number, state, r["title"], total, r["isPullRequest"], visible))
    return key, repo, revision, license_id, board


def compare(pairs, expected):
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(hub, sorted(pairs.items())))
    # A single change anywhere stops the comparison. Persist only the
    # predeclared group fingerprint in this program, never individual messages.
    token = sha256(json.dumps(records, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    need(token == expected)
    rows = [r for data in records for r in data[-1]]
    return len(records), len(rows), sum(r[1] == "open" for r in rows), sum(len(r[-1]) for r in rows)


def review_pairs():
    from sources import S
    from transfer import PROJECTS
    return {k: tuple((S if k in S else PROJECTS)[k][:2]) for k in REVIEW}


def review_check():
    return compare(review_pairs(), REVIEW_PIN)


def others():
    import source_register as register
    import observability
    pairs, _, linked = register.audit()
    need(len(linked) == 29 and set(REVIEW) <= set(linked))
    need({k:pairs[k] for k in REVIEW} == review_pairs())
    need(pairs["annotations"] == (observability.REPO, observability.REV))
    # Use the original pinned GitHub check for the separate annotation
    # package. It verifies the notice summary, license and schema documents.
    # It reads no observation files or discussion replies.
    observability.check()
    rest = {k:pairs[k] for k in linked if k not in (*REVIEW, "annotations")}
    need(len(rest) == 24)
    return compare(rest, OTHER_PIN)


def main(args):
    if args not in (["--review"], ["--all"]) or not __debug__ or sys.version_info < (3,12):
        raise SystemExit("Use --review or --all with Python 3.12+ and checks enabled.")
    with TemporaryDirectory() as folder, chdir(folder), open(os.devnull, "w") as out, \
            redirect_stdout(out), redirect_stderr(out):
        counts = review_check()
        if args == ["--all"]:
            n = others()
            counts = tuple(x+y for x,y in zip(counts,n, strict=True))
    print("Verified %d Hub repositories, %d discussions, %d open, %d open-thread comments." % counts)
    if args == ["--all"]:
        print("The separate GitHub annotation release passed its original check.")
    print("This comparison cannot certify consent or rule out a removal request.")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as exc:
        print("Notice check stopped.", type(exc).__name__, "Recheck access, terms and notices.", file=sys.stderr)
        raise SystemExit(1) from None
