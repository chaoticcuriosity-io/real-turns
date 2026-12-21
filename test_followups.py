"""Private tests use only recorded cases or mathematical and structural identities."""
from collections import Counter
import itertools
import json
import unittest

import govern
import govern_analysis as ga
import evidence_budgets as eb
import nesting
from sources import load


class Inputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records=govern.observations()

    def test_citation_tasks_blinding_and_recoding(self):
        self.assertEqual(Counter(r.kind for r in self.records),{"screen":609,"text":78,"tool":248})
        self.assertEqual(sum(r.nominated and not r.immediate for r in self.records),2)
        for r in self.records:
            tasks=["change"] if r.kind=="screen" else ["governing","support"]
            for task in tasks:
                frames=[govern.make(r,task,v) for v in govern.VARIANTS]
                self.assertTrue(frames[0]==frames[2])
                first,recode=[t[1] for t in frames[:2]]
                self.assertTrue(first.keys()==recode.keys() and all(first[k]!=recode[k] for k in first))
                self.assertTrue(len(first)==len(set(first.values())))
                for prompt,mapping in frames[:2]:
                    content=json.loads(prompt.splitlines()[-2])
                    if task=="change":
                        self.assertTrue(content==dict(chronological_users=r.text))
                        continue
                    self.assertTrue(set(content)=={"chronological_users","proposed_action"})
                    self.assertTrue(content["proposed_action"]==r.query)
                    for i,z in enumerate(content["chronological_users"]):
                        self.assertTrue(set(z)=={"code","user"} and z["user"]==r.text[i])
                        if task=="support" and i+1==len(r.text):
                            self.assertTrue(z["code"] is None and f"u{i}" not in mapping.values())
                        else:
                            self.assertTrue(mapping[z["code"]]==f"u{i}")
        for m in govern.MODELS:
            tasks=govern.plan(m,self.records)
            self.assertEqual(len({j[0] for j in tasks}),3783)
            self.assertTrue(all(len(j[4]["messages"])==1 and j[4]["format"]["enum"]==sorted(j[5]) for j in tasks))

    def test_mode_ablation_only_changes_json_format(self):
        import constraint
        for m in govern.MODELS:
            jobs=constraint.plan(m)
            by_id={(k,i,w,v,t):r for key,k,i,w,v,t,r in jobs}
            self.assertEqual(len(by_id),1312)
            for (k,i,w,v,t),raw in by_id.items():
                self.assertTrue(raw==by_id[k,i,w,v,1-t])
                if v=="enum":
                    x=raw["request"].copy()
                    self.assertTrue(x.pop("format")==dict(type="string",enum=raw["choices"]))
                    self.assertTrue(by_id[k,i,w,"free",t]==dict(request=x,choices=raw["choices"]))

    def test_intact_turn_budget(self):
        content=eb.frame(self.records,eb.encoder())
        for src,group in content.items():
            for r in group:
                rnk=nesting.ranking(r["record"],"lexical")
                costs=r["lengths"]
                for cap in nesting.CAPS:
                    selected=r["options"][cap]
                    # Independent single-pass rank scan with chronologically returned indices.
                    for policy in eb.POLICIES:
                        candidate=nesting.ranking(r["record"],policy)
                        kept,used=nesting.allocate(costs,candidate,cap,False)
                        self.assertTrue(kept==selected[policy] and eb.cost(r,kept)==used)
                    prefix,total=nesting.allocate(costs,rnk,cap,True)
                    size=sum(n<=cap for n in itertools.accumulate(costs[j] for j in rnk))
                    self.assertTrue(prefix==set(rnk[:size]) and total<=cap and prefix<=selected["lexical"])


class RecordedOutputs(unittest.TestCase):
    def test_governing_cache_and_set_bounds(self):
        records=govern.observations()
        results={m:ga.read(records,m) for m in govern.MODELS}
        frame=eb.frame(records,eb.encoder())
        eb.annotate(frame,results)
        for source,rows in frame.items():
            for cap in eb.CAPS:
                lim=eb.bounds(rows,cap)
                actual=eb.paired(rows,cap,"governing","all")
                self.assertTrue(actual["n"]==lim["fixed"] and actual["net"]==lim["net"])
                opened=[0,0]
                fixed=[0,0]
                for r in rows:
                    a,b=[r["options"][cap][k] for k in ("recency","lexical")]
                    margins=[int(i in a)-int(i in b) for i in range(len(r["lengths"]))]
                    admissible=[0,*margins]
                    accepted=[margins[i] for i in r["governing"]] or admissible
                    for n,method in enumerate([min,max]):
                        opened[n]+=method(admissible)
                        fixed[n]+=method(accepted)
                self.assertEqual(opened,[lim["lower_free"],lim["upper_free"]])
                self.assertEqual(fixed,[lim["lower_fixed"],lim["upper_fixed"]])

    def test_numerical_measurements_do_not_store_text(self):
        from limits import OUTPUT,READERS,REL
        from direction_score import ROOT
        prior=load(ROOT/"observations.json")
        coord=lambda r:(r["shard"],r["group"],r["row"])
        stored=load(OUTPUT/"observations.json")
        self.assertTrue(set(map(coord,stored)).isdisjoint(map(coord,prior)))
        names=set(("id shard group row pos cluster op bound prev next ws_prev ws_next task fingerprint "
                   "both_numeric correct ws_correct binding bm1_hit zero tied").split())
        for r in stored:
            self.assertTrue(set(r)==names)
            if r["op"] in REL:
                bound=r["bound"]
                def independent(z):
                    return dict(le=z<=bound,lt=z<bound,ge=z>=bound,gt=z>bound,eq=z==bound)[r["op"]]
                self.assertTrue(r["correct"]==independent(r["next"]))
                self.assertTrue(r["ws_correct"]==independent(r["ws_next"]))
                self.assertTrue(r["binding"]!=independent(r["prev"]))
        for m in READERS:
            cache=load(OUTPUT/f"{m}_scores.json")
            self.assertTrue(set(cache)=={r["id"] for r in stored if r["op"] in REL and not r["both_numeric"]})
            self.assertTrue(all(set(z)==set("inputs p prediction tokens mass ties choices".split())
                for arms in cache.values() for z in arms.values()))


if __name__=="__main__":
    unittest.main(verbosity=2)
