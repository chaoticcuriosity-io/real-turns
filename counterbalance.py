"""Four displays for four meanings. No data, model, API or nonstandard packages.

A call is (assignment, order). Assignment lists the answer letters for
meanings A through D. Order lists the meanings from first to last.
The letters A through D in 'order' denote original meanings, not buttons.
"""
from collections import Counter
from itertools import combinations,permutations,product
from functools import lru_cache

KEYS="ABCD"
ALL=tuple(map("".join,permutations(KEYS)))
CYCLIC=tuple(KEYS[i:]+KEYS[:i] for i in range(4))


def latin(rows):
    return len(rows)==4 and all(s in ALL for s in rows) and all(len(set(t))==4 for t in zip(*rows))


@lru_cache(None)
def groups():
    """The 24 unordered groups of four mutually balanced assignments."""
    return tuple(g for g in combinations(ALL,4) if latin(g))


@lru_cache(None)
def orders():
    return tuple(sorted(o for rows in groups() for o in permutations(rows)))


def printed(assignment,order):
    return "".join(assignment[KEYS.index(k)] for k in order)


def conflict():
    """All four-call orders controlling the position of meaning B."""
    cells=tuple(tuple(o for o in ALL if o.index("B")==i) for i in range(4))
    for schedule in permutations(cells):
        yield from product(*schedule)


@lru_cache(None)
def orthogonal(group):
    if group not in groups():
        raise ValueError("Use one of the 24 sorted, balanced assignment tuples.")
    return tuple(o for o in orders() if latin(tuple(map(printed,group,o))))


def design():
    """First complete balance in lexical order. Never search measured scores."""
    for group in groups():
        candidates=orthogonal(group)
        if candidates:
            return tuple(zip(group,candidates[0]))
    raise AssertionError("No complete balance.")


def audit(group,orderset):
    """Independent incidence check for all three pairs."""
    hits=[Counter(),Counter(),Counter()]
    for a,o in zip(group,orderset,strict=True):
        for j,m in enumerate(o):
            letter=a[ord(m)-65]
            hits[0][m,letter]+=1
            hits[1][m,j]+=1
            hits[2][letter,j]+=1
    return tuple(len(h)==16 and set(h.values())=={1} for h in hits)


def verify():
    assert len(groups())==24 and len(orders())==576 and CYCLIC in groups()
    # Independent construction chooses one occurrence of B in each position.
    direct=tuple(conflict())
    assert len(direct)==len(set(direct))==31104
    allpos={o for o in direct if all(len({s.index(c) for s in o})==4 for c in KEYS)}
    assert allpos==set(orders())
    assert all(Counter(row[i] for row in direct)==Counter({s:1296 for s in ALL}) for i in range(4))
    assert all(Counter(row[i] for row in orders())==Counter({s:24 for s in ALL}) for i in range(4))
    designs=Counter()
    for group in groups():
        choices=orthogonal(group)
        checked={o for o in allpos if all(audit(group,o))}
        assert checked==set(choices)
        designs[len(choices)]+=1
        assert all(Counter(x[k] for x in choices)==Counter({s:len(choices)//24 for s in ALL})
                   for k in range(4))
    assert not orthogonal(CYCLIC)
    first=design()
    assert all(audit(*zip(*first)))
    return designs


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Use Python with its checks enabled.")
    print("Complete schedules per group and number of groups",dict(verify()))
    print("First design in lexical order")
    for mapping,sequence in design():
        print("Assignment",mapping,"meaning order",sequence,"displayed letters",printed(mapping,sequence))
