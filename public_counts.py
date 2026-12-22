"""Additional disclosure controls for legacy public aggregate tables.

Run on a separate copy of the completed results directory intended for release.
This does not change any scoring, selection, or the pilot lock.
"""
import argparse
import csv
from pathlib import Path

LEGACY={
    "primary":"retained",
    "windows":"resolution",
    "mentions_coverage":"any_hit",
    "mentions_pairs":"both",
    "trajector_sample":"full"
}


def hidden(stem,r):
    if r["n"]=="1":
        return True
    if stem=="mentions_coverage":
        # Four name matches and three path matches are nested in the pilot.
        # The six older Excel comparisons are nested within seven matches.
        return r["n"]!="0" and (r["project"]=="pi" or r["subset"]=="earlier_only_three")
    if stem=="mentions_pairs":
        return r["n"]!="0"
    return False


# Extra release rules are structural. Never use a suppressed outcome to
# decide whether it should have been hidden. The same checks can then run
# on both an untouched reconstruction and the distributed tables.
ADDITIONAL={"primary","transfer_scope_primary","recency","sensitivity","screening","transfer_scope_screening"}
RELEASE=set(LEGACY)|ADDITIONAL


def protect(stem,r):
    """Column names, including empty cells when a metric was undefined."""
    if stem not in RELEASE:
        raise ValueError("Unexpected disclosure table")
    if stem in LEGACY and hidden(stem,r):
        return set(list(r)[list(r).index(LEGACY[stem]):])
    omit=set()
    n=int(r["n"])
    if stem in ("primary","transfer_scope_primary"):
        # Both directions of the cross-tab matter. The complement can
        # have one record even when the printed denominator is larger.
        if 1 in (int(r["resolved_evidence_sets"]),n-int(r["resolved_evidence_sets"])):
            omit.add("complete_set")
        if any(1 in (int(r[k]),n-int(r[k])) for k in ("consistent","unresolved","conflicts")):
            omit.update("assessable_AB issued_AB consistent_flagged unresolved_flags missed".split())
        # No stratified issuance rates in small panels. Avoid learning
        # membership from an issued versus abstaining partition.
        if n<=8:
            omit.add("assessable_AB")
        if 1 in (int(r["review_n"]),int(r["rank_pool"])-int(r["review_n"])):
            omit.add("surfaced")
        if n==2:
            omit.update(("median_tokens","max_tokens"))
    if stem=="recency" and n-int(r["largest_session"])<=1 and int(r["sessions"])>1:
        # Even without the deletion interval, pooled and equal-session
        # means can jointly determine the result of a singleton session.
        omit.update("loo_low loo_high session_mean lo hi".split())
    if stem=="sensitivity" and n<=13:
        # Protect every view and its comparators. The cutoff is post hoc.
        omit.update(list(r)[list(r).index("flags"):])
    if stem=="screening" and n<30:
        omit.update("q7 m7 disagree llama_checked llama_positive negative_sample negative_raised nonkeyword_updates update_sessions".split())
    if stem=="transfer_scope_screening" and n<100:
        omit.add("llama_positive")
    return omit


def mask(stem,r):
    out=r.copy()
    for k in protect(stem,r):
        out[k]="withheld" if k=="resolution" else ""
    return out


def checks(tables):
    """Check joint publication, not just each file on its own."""
    key=lambda r:tuple(r[k] for k in ("source","split","tier","kind","view"))
    rec={key(r):r for r in tables["recency"]}
    if len(rec)!=len(tables["recency"]):
        raise ValueError("Ambiguous retention join")
    for r in tables["sensitivity"]:
        h=rec[key(r)]
        n=int(r["n"])
        if n!=int(h["n"]):
            raise ValueError("Different retention denominators")
        if r["changed"] and 1 in (int(h["hits"]),n-int(h["hits"]),int(r["changed"]),n-int(r["changed"])):
            raise ValueError("Reassess linked retention and change summaries")
    for stem in ("screening","transfer_scope_screening"):
        for r in tables[stem]:
            n=int(r["n"])
            for parent,part in (("q7","disagree"),("m7","disagree"),("updates","nonkeyword_updates"),
                                ("negative_sample","negative_raised"),("llama_positive","negative_raised")):
                if r[parent] and r[part] and 1 in (int(r[parent]),n-int(r[parent])):
                    raise ValueError("Reassess screening subgroups")


def read(path):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def run(folder,apply):
    before={k:read(folder/(k+".csv")) for k in sorted(RELEASE)}
    after={}
    counts={}
    for stem,rows in before.items():
        if not rows or (stem in LEGACY and not any(hidden(stem,r) for r in rows)):
            raise ValueError("Unexpected legacy sample. Reassess disclosure risk.")
        after[stem]=[mask(stem,r) for r in rows]
        counts[stem]=sum(bool(protect(stem,r)) for r in rows)
        if not counts[stem] or any(mask(stem,r)!=r for r in after[stem]):
            raise ValueError("Unstable disclosure policy")
        if not apply and rows!=after[stem]:
            raise ValueError("Unmasked public table "+stem)
    checks(after)
    if apply:
        for stem,rows in after.items():
            target=folder/(stem+".csv")
            tmp=target.with_suffix(".partial")
            with tmp.open("w",encoding="utf8",newline="") as stream:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            tmp.replace(target)
    print("Checked additional disclosure controls in",len(counts),"tables,",sum(counts.values()),"protected rows.")
    return counts

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--apply",action="store_true",help="mask in a release copy of the result directory")
    p.add_argument("--directory",type=Path,default=Path(__file__).resolve().parent/"results")
    args=p.parse_args()
    import paired_release
    run(args.directory,args.apply)
    paired_release.run(args.directory,args.apply)
