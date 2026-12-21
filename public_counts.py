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


def mask(stem,r):
    out=r.copy()
    if hidden(stem,r):
        for k in list(r)[list(r).index(LEGACY[stem]):]:
            out[k]=""
        if stem=="windows":
            out["resolution"]="withheld"
    return out


def run(folder,apply):
    total=0
    for stem in LEGACY:
        target=folder/(stem+".csv")
        with target.open(encoding="utf-8-sig",newline="") as stream:
            before=list(csv.DictReader(stream))
        after=[mask(stem,r) for r in before]
        if not before or not any(hidden(stem,r) for r in before):
            raise ValueError("Unexpected legacy sample. Reassess disclosure risk.")
        if any(mask(stem,r)!=r for r in after):
            raise ValueError("Unstable disclosure policy.")
        if apply:
            tmp=target.with_suffix(".partial")
            with tmp.open("w",encoding="utf8",newline="") as stream:
                writer=csv.DictWriter(stream,fieldnames=list(before[0]),lineterminator="\n")
                writer.writeheader()
                writer.writerows(after)
            tmp.replace(target)
        elif before!=after:
            raise ValueError("Unmasked public table "+stem)
        total+=sum(hidden(stem,r) for r in after)
    print("Legacy disclosure checks passed for",total,"protected rows.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--apply",action="store_true",help="mask in a release copy of the result directory")
    p.add_argument("--directory",type=Path,default=Path(__file__).resolve().parent/"results")
    args=p.parse_args()
    run(args.directory,args.apply)
