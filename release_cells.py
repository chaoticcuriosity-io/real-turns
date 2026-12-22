"""Targeted small-group controls on complete, local aggregate tables.

Nothing in this file produces or changes a score. The release uses specified
row and denominator relationships, not a guarantee against re-identification.
The public check can only test conditions whose denominators were retained.
"""
from collections import defaultdict
from copy import deepcopy


def partition(rows, keys):
    groups=defaultdict(list)
    for r in rows:
        groups[tuple(str(r[k]) for k in keys.split())].append(r)
    return groups.values()


def hide(r, fields):
    for key in fields.split():
        r[key]=None
    r["withheld"]=1


def omit(r, first, keep=()):
    """Columns in the generator's row order, starting with first."""
    columns=list(r)
    for key in columns[columns.index(first):]:
        if key not in keep and key!="withheld":
            r[key]=None
    r["withheld"]=1


def nested(rows, keys, first):
    # The stricter subset is drawn from exactly the same nominations.
    for group in partition(rows,keys):
        v={r["votes"]:r for r in group}
        if set(v)!={4,6}:
            raise ValueError("Expected both agreement thresholds")
        a,b=v[4],v[6]
        if None not in (a["n"],b["n"]) and b["n"]>0:
            if abs(a["n"]-b["n"])==1 or (a["n"]==b["n"] and a["withheld"]):
                omit(b,first)


def govern(t):
    for r in t["agreement"]:
        if r["n"]==1:
            omit(r,"invalid")
        elif r["specific"]==1:
            hide(r,"latest earlier")
    for r in t["sets"]:
        if r["n"]==1:
            omit(r,"direct")
        else:
            if r["direct"]==1:
                hide(r,"governing_latest overlap")
            if r["support"]==1:
                hide(r,"overlap")
            if r["joint"]==1:
                hide(r,"two_distinct overlap")
    # When one current nomination ceases to be stable, do not expose
    # its position by subtraction, either here or in the target summary.
    for group in partition(t["agreement"],"source kind pool task"):
        v={r["votes"]:r for r in group}
        if v[4]["specific"] and v[6]["specific"] and abs(v[4]["specific"]-v[6]["specific"])==1:
            hide(v[6],"latest earlier")
    for group in partition(t["sets"],"source kind pool"):
        v={r["votes"]:r for r in group}
        for k,keys in (("direct","governing_latest overlap"),("support","overlap"),("joint","two_distinct overlap")):
            if v[4][k] and v[6][k] and abs(v[4][k]-v[6][k])==1:
                hide(v[6],keys)
    for key,marker in (("retention","hits"),("paired","bm2")):
        for r in t[key]:
            if r["frame"]==1:
                omit(r,"n",("view","primary"))
            elif r["n"]==1:
                omit(r,"two_distinct",("view","primary"))
            elif key=="retention" and 1 in (r["two_distinct"],r["n"]-r["two_distinct"]):
                hide(r,"both_hits")
        tags="source kind pool target"+(" view" if key=="retention" else "")
        nested(t[key],tags,marker)
        # 'all' differs from 'three' by the two-message histories.
        for group in partition(t[key],tags.replace(" pool"," votes")):
            x={r["pool"]:r for r in group}
            a,b=x["all"],x["three"]
            if a["n"] and b["n"] and a["n"]-b["n"]==1:
                omit(a,marker)
    # The standard frames have no one-observation model or change sample.
    if min(r["n"] for name in ("stability","screen") for r in t[name])<2:
        raise ValueError("Review additional sample protections")


def evidence(t):
    for group in partition(t["paired"],"source budget target"):
        rows={r["stratum"]:r for r in group}
        if rows["all"]["n"]==1:
            for k,r in rows.items():
                omit(r,"possible" if k=="all" else "n")
        elif 1 in (rows["latest"]["n"],rows["older"]["n"]):
            for k in ("latest","older"):
                omit(rows[k],"possible")
    for r in t["bounds"]:
        if 1 in (r["fixed"],r["unresolved"]):
            omit(r,"net",("lower_free","upper_free"))


def mentions(t):
    # The path and name tests in Pi differ by one case. Their neither
    # groups and the group with a match only under one rule are nested.
    for r in t["nominations"]:
        if r["n"]==1 or (r["project"]=="pi" and r["mentions"]=="neither"):
            omit(r,"specific")
        elif r["specific"]==1:
            hide(r,"specific_latest names_target")


def fidelity(t):
    for key,start in (("primary","different"),("quality","retained"),("views","messages"),
                      ("selection","different"),("coverage","different")):
        for r in t[key]:
            if r["n"]==1:
                omit(r,start)
    for key,tags in (("primary","display"),("selection","votes first second")):
        for group in partition(t[key],"project reader "+tags):
            v={r["subset"]:r for r in group}
            if v["all"]["n"]==1:
                for subset in ("same","different"):
                    omit(v[subset],"n")
            elif 1 in (v["same"]["n"],v["different"]["n"]):
                for subset in ("same","different"):
                    omit(v[subset],"different")
    nested(t["selection"],"project reader first second subset","different")
    # Coverage partitions add back to the primary comparison. Hide the
    # associated outcomes in a partition with a singleton, also across
    # the parallel sensitivity at the other voting threshold.
    for group in partition(t["coverage"],"project reader target"):
        if any(r["n"]==1 for r in group):
            for r in group:
                if r["n"]:
                    omit(r,"different")
        for rows in partition(group,"votes"):
            if sum(r["n"] for r in rows if r["event"]!="unresolved")==1:
                for r in rows:
                    if r["event"]!="unresolved":
                        omit(r,"n")
    nested(t["coverage"],"project reader target event","different")
    for group in partition(t["coverage"],"project reader votes target"):
        if any(r["withheld"] for r in group):
            for r in group:
                if r["n"]:
                    omit(r,"different")


def strings(t):
    # Retain counts of invalid requests. A lone switched trajectory
    # must not disclose the reader's choice under the intermediate format.
    for r in t["returns"]:
        if r["n"]-r["invalid"]==1:
            hide(r,"A B C D")
    for r in t["paired"]:
        if 1 in (r["paired"],r["invalid"]):
            omit(r,"changes")
    for r in t["paths"]:
        if 1 in (r["complete"],r["invalid"]):
            omit(r,"stable_endpoints")
        elif 1 in (r["switch"],r["stable_endpoints"]):
            hide(r,"middle_changes_only matches_enum matches_free third")
    for r in t["interaction"]:
        if 1 in (r["complete"],r["invalid"]):
            omit(r,"orig_free")
    # Additional 20 disclosure rule, set after seeing broad counts and risk
    # diagnostics. Preserve the prespecified paired C contrast except for
    # the direction of a single change on an identical repeat.
    matrix=" ".join(x+y for x in "ABCD" for y in "ABCD")
    def singleton_margin(r):
        return any(1 in (sum(r[x+y] for y in "ABCD"),sum(r[y+x] for y in "ABCD")) for x in "ABCD")

    for r in t["paired"]:
        if r["withheld"]:
            continue
        single=1 in (r["changes"],r["paired"]-r["changes"])
        if r["contrast"]=="repeat" and single:
            omit(r,"first_C")
            item,=[a for a in t["returns"] if a["project"]==r["project"] and a["reader"]==r["reader"]
                and a["mode"]==r["first"] and a["request"]==r["fixed"] and a["repeat"]==1]
            hide(item,"A B C D")
        elif single or singleton_margin(r):
            hide(r,"first_AB second_AB "+matrix)
    # A path-level blank can be defeated by other cells. In a panel with
    # just one free-to-enum switch (or stable endpoint), hide the generic
    # string choices and every comparison that would expose its middle step.
    for r in t["paths"]:
        if 1 not in (r["switch"],r["stable_endpoints"]):
            continue
        hide(r,"C_string")
        for s in t["returns"]:
            if same_middle(r,s) and s["mode"]=="string" and s["request"]==r["request"]:
                hide(s,"A B C D")
        for s in t["paired"]:
            if linked_middle(r,s):
                omit(s,"changes")


def same_middle(path,r):
    return (r["project"],r["reader"])==(path["project"],path["reader"])


def linked_middle(path,r):
    return same_middle(path,r) and (
        r["contrast"]=="request" and r["fixed"]=="string" or
        r["fixed"]==path["request"] and "string" in (r["first"],r["second"]))


def check_linked_strings(tables):
    for r in tables["paths"]:
        if "1" not in (r["switch"],r["stable_endpoints"]):
            continue
        a=[s for s in tables["returns"] if same_middle(r,s) and s["mode"]=="string"
           and s["request"]==r["request"]]
        b=[s for s in tables["paired"] if linked_middle(r,s)]
        if r["C_string"] or len(a)!=2 or len(b)!=4 or any(s["withheld"]!="1" for s in a+b):
            raise ValueError("Review intermediate margins")
        if any(s[k] for s in a for k in "ABCD") or any(s[k] for s in b
                for k in list(s)[list(s).index("changes"):] if k!="withheld"):
            raise ValueError("Review comparisons associated with the middle step")


POLICIES={"strings":strings,"govern":govern,"evidence":evidence,"mentions":mentions,"fidelity":fidelity}


def release(name,tables):
    from sources import P,save
    folder=P/"phase2"
    folder.mkdir(exist_ok=True)
    save(folder/(name+"_original.json"),dict(tables))
    public=deepcopy(tables)
    for k,rows in public.items():
        if name=="evidence" and k=="costs" or name=="mentions" and k!="nominations":
            continue
        for r in rows:
            r["withheld"]=0
    POLICIES[name](public)
    return public


def check_visible(name, rows):
    """Validate output invariants without needing any private source."""
    origins={
        "govern_agreement":"invalid","govern_sets":"direct","govern_paired":"two_distinct",
        "govern_retention":"two_distinct","evidence_paired":"possible",
        "mentions_nominations":"specific","fidelity_quality":"retained","fidelity_views":"messages",
        "fidelity_selection":"different","fidelity_primary":"different","fidelity_coverage":"different"
    }
    def blank(r,first):
        columns=list(r)
        fields=columns[columns.index(first):]
        if r["withheld"]!="1" or any(r[k] for k in fields if k not in ("primary","view","withheld")):
            raise ValueError("Disclosure control failed in "+name)
    for r in rows:
        if r["withheld"] not in ("0","1"):
            raise ValueError("Missing disclosure flag")
        if name in origins and r["n"] in ("1",""):
            blank(r,origins[name])
        if name in ("govern_paired","govern_retention") and r["frame"]=="1":
            blank(r,"n")
        if name=="govern_retention" and r["n"] and r["two_distinct"] and (
                1 in (int(r["two_distinct"]),int(r["n"])-int(r["two_distinct"]))):
            blank(r,"both_hits")
        if name=="govern_agreement" and r["specific"]=="1" and (r["latest"] or r["earlier"]):
            raise ValueError("Conditional nomination")
        if name=="strings_returns" and r["withheld"]=="1" and any(r[k] for k in "ABCD"):
            raise ValueError("Repeat marginal release")
        if name=="strings_paired" and r["changes"]:
            if r["withheld"]=="1" and any(r[x+y] for x in "ABCD" for y in "ABCD"):
                raise ValueError("Withheld transition release")
            if r["AA"]:
                if any(1 in (sum(int(r[x+y]) for y in "ABCD"),sum(int(r[y+x]) for y in "ABCD"))
                        for x in "ABCD") or 1 in (int(r["changes"]),int(r["paired"])-int(r["changes"])):
                    raise ValueError("Conditional category transition")
            if r["contrast"]=="repeat" and "1"==r["changes"]:
                blank(r,"first_C")
        if name.startswith("strings_") and name!="strings_returns":
            key={"strings_paired":"paired","strings_paths":"complete","strings_interaction":"complete"}[name]
            if "1" in (r[key],r["invalid"]):
                blank(r,{"strings_paired":"changes","strings_paths":"stable_endpoints","strings_interaction":"orig_free"}[name])
            if name=="strings_paths" and "1" in (r["switch"],r["stable_endpoints"]):
                if r["withheld"]!="1" or any(r[k] for k in ("middle_changes_only","matches_enum","matches_free","third","C_string")):
                    raise ValueError("Intermediate choice disclosure")
        if name=="mentions_nominations" and r["project"]=="pi" and r["mentions"]=="neither":
            blank(r,"specific")
    if name in ("govern_agreement","govern_sets"):
        detail=name=="govern_agreement"
        for group in partition(rows,"source kind pool"+(" task" if detail else "")):
            a,b=sorted(group,key=lambda z:z["votes"])
            k="specific" if detail else "direct"
            if a[k] and b[k] and min(int(a[k]),int(b[k]))>0 and abs(int(a[k])-int(b[k]))==1:
                if b["latest" if detail else "governing_latest"] or (detail and b["earlier"]):
                    raise ValueError("Nested response position")
    if name in ("fidelity_primary","fidelity_selection","evidence_paired"):
        keys={"fidelity_primary":"project reader display","fidelity_selection":"project reader votes first second",
              "evidence_paired":"source budget target"}
        field="stratum" if name=="evidence_paired" else "subset"
        for group in partition(rows,keys[name]):
            if any(r["n"]=="1" for r in group):
                for r in group:
                    if r[field]!="all":
                        blank(r,origins[name])
