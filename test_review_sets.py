"""Check list arithmetic on recorded outcomes and packet integrity without human responses."""
import csv
from pathlib import Path
import unittest

import numpy as np

from balance import DISPLAY
from direction_score import ROOT
from review_sets import limits,rank,contrast,combine,READERS,TARGET
from review_bounds import evaluate
from sources import load
from transfer import WORK


class Arithmetic(unittest.TestCase):
    def test_observed_counts(self):
        # The measured relative-length check supplies known binary outcomes.
        # These tests do not create labels or execute any tool action.
        measured={r["id"]:int(not r["correct"]) for r in load(ROOT/"observations.json")
                  if not r["multiple_directives"]}
        ids=sorted(measured)
        q=(len(ids)+4)//5
        self.assertEqual((len(ids),sum(measured.values())),(162,3))
        scores={m:load(ROOT/f"menu_{m}.json") for m in READERS}

        def verify_interval(s,exact):
            initial=limits(s,{})
            self.assertLessEqual(initial["lower"],exact)
            self.assertGreaterEqual(initial["upper"],exact)
            partial={}
            for i in sorted(s):
                partial[i]=measured[i]
                narrowed=limits(s,partial)
                self.assertEqual(initial["upper"]-initial["lower"]-abs(s[i]),
                                 narrowed["upper"]-narrowed["lower"])
                self.assertTrue(initial["lower"]<=narrowed["lower"]<=exact<=narrowed["upper"]<=initial["upper"])
                initial=narrowed
            self.assertEqual((initial["lower"],initial["upper"]),(exact,exact))

        for r,o in DISPLAY:
            total=0
            signs=[]
            for m in READERS:
                z=scores[m]
                (full,_,_),(top,_,_)=[rank(ids,np.array([z[k][f"{v}_{r}_{o}"]["p"]["B"]
                                            for k in ids]),q) for v in ("full","bm1")]
                exact=sum(measured[i] for i in top)-sum(measured[i] for i in full)
                s=contrast(full,top)
                self.assertEqual(len(s),2*(q-len(full&top)))
                self.assertEqual(sum(s.values()),0)
                verify_interval(s,exact)
                total+=exact
                signs.append(s)
            verify_interval(combine(*signs),total)


class Packets(unittest.TestCase):
    def test_blank_coverage(self):
        a=load(WORK/"review_lists.json")
        orig=load(WORK/"audit_tool.json")["records"]
        self.assertTrue(a["old"].keys()<=orig.keys())
        whole,extra=[{r["item"]:r for r in a["packets"][packet]["records"].values()}
                     for packet in ("priority","addendum")]
        self.assertEqual(set(extra),set(whole)-set(a["old"].values()))
        self.assertFalse(set(extra)&set(a["old"].values()))
        for k,i in a["old"].items():
            self.assertEqual(whole[i]["history"],orig[k]["history"])
        self.assertEqual(set(whole),set().union(*(s.keys() for m in a["targets"].values() for s in m.values())))
        # No judgments here. An empty reading leaves all items unresolved.
        empty=evaluate(a,[{}])
        self.assertEqual(empty,evaluate(a,[{},{}]))
        for name in ("review_sets","review_joint"):
            with (Path("results")/(name+".csv")).open(newline="",encoding="utf-8-sig") as f:
                for r in csv.DictReader(f):
                    if r["family"]!=TARGET:
                        continue
                    check=empty[r["project"]][r.get("model","sum_over_readers")]
                    self.assertEqual(check["accepted"],0)
                    self.assertEqual(check["items"],int(r["to_compare"]))
                    for k in ("lower","upper"):
                        self.assertEqual(check[k],int(r[k]))


if __name__=="__main__":
    unittest.main()
