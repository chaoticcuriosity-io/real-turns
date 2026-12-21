"""Reconstruct anonymized histograms for Protocol 02B from verified local inputs."""
from collections import Counter
from itertools import chain

from transfer_sensitivity import PROJECTS, SELECTED, GROUPINGS, partition, cases, verify, save_csv


def deposit():
    verify()
    public=[]
    for project in PROJECTS:
        for reader in SELECTED:
            rows=cases(project,reader)
            # With losses a net total would not identify a change count. Never assume monotonicity.
            assert all(r["delta"] in (0,1) and r["low"]<r["high"] for r in rows)
            for mode in GROUPINGS:
                groups=partition(rows,mode)
                totals=Counter((len(g),sum(g)) for g in groups if len(g)>1)
                ones=list(chain.from_iterable(g for g in groups if len(g)==1))
                assert len(ones)>1
                tag=dict(project=project,reader=reader,grouping=mode)
                # One pooled row for ALL size-one groups, with their total number of changes.
                public.append(dict(**tag,actions_per_group=1,groups=len(ones),changes=sum(ones)))
                for (size,changed),n in sorted(totals.items()):
                    assert 0<=changed<=size
                    public.append(dict(**tag,actions_per_group=size,groups=n,changes=n*changed))
    assert all(row["actions_per_group"]*row["groups"]>=2 for row in public)
    save_csv("threshold_frequencies",public)
    print("Aggregate rows with at least two observations per row",len(public))


if __name__=="__main__":
    deposit()
