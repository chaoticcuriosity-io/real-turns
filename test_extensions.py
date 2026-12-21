"""Local real-observation tests. Do not print cases when checks fail."""
import csv
import itertools
import json
from pathlib import Path
import random
import re
import unittest

import numpy as np

from audit_scores import validate
from balance import balanced, DISPLAY, selected
from complete_menu import PANELS, MAPPINGS, OTHER, CYCLIC, checked_templates
from design import neighbors
from direction_plan import FILE, ROOT, digest
from direction_score import PLAN, READERS
from events import history, sensitive, ancestry
from factorial import WORK, MEANINGS, ALL, SELECTED, VIEWS, prompts
from freeze import verify
from larger import MODELS
from monitor import build_inputs, pick
from sources import P, load, uid, valid
from split import similar, grams
from supplement import structural
from transfer import PROJECTS, read_data, stable_parents
from transfer_audit import first_events, sample, supplement


def public(name):
    with (Path("results")/(name+".csv")).open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


class Cohorts(unittest.TestCase):
    def test_revision_and_strict_ancestry(self):
        verify()
        for k in PROJECTS:
            files=load(P/f"{k}_files.json")
            idx={e["id"]:e for e in load(P/f"{k}_events.json")}
            calls={e["id"]:e for e in idx.values() if e["kind"]=="tool"}
            self.assertTrue(len(files)==PROJECTS[k][2])
            grouped={}
            for row in load(P/f"{k}_split.json"):
                if row["split"]=="transfer":
                    grouped.setdefault(row["sid"],[]).append(row)
            for sid,f in files.items():
                if not f["size"] or f["amp"]:
                    continue
                rows=read_data(P/k/sid,f)
                order=stable_parents(rows)
                if order is None:
                    self.assertTrue(sid not in grouped)
                    continue
                self.assertTrue(len(order)==len(set(order))==len(rows))
                lookup={r["id"]:r for r in rows}
                for row in grouped.get(sid,[]):
                    self.assertTrue(row["tier"]=="clean" and not row["duplicate"])
                    e=idx[row["id"]]
                    node=rows[e["order"]]
                    visible=[]
                    while node:
                        if node.get("type")=="compaction":
                            break
                        if (node.get("message") or {}).get("role")=="user":
                            visible.append(node["id"])
                        node=lookup.get(node.get("parentId"))
                    observed=[rows[idx[i]["order"]]["id"] for i in row["history"]]
                    self.assertTrue(observed==visible[::-1])
            joined=set()
            for e in calls.values():
                for j,status in e["outcome"]:
                    self.assertTrue(j not in joined and idx[j]["for_id"]==e["id"])
                    self.assertTrue(e["id"] in {v["id"] for v in ancestry(idx,idx[j])})
                    joined.add(j)
            self.assertTrue(len(joined)==sum(r["kind"]=="result" and bool(r.get("for_id")) for r in idx.values()))

    def test_deduplication(self):
        earlier=set()
        for k in ("pi","tc","mono","excel","julien"):
            rows=load(P/f"{k}_split.json")
            if k in ("mono","excel","julien"):
                eligible=[r for r in rows if r["split"]=="transfer"]
                selected_prefixes={r["prefix"] for r in eligible}
                self.assertTrue(len(eligible)==len(selected_prefixes) and not selected_prefixes & earlier)
            earlier.update(r["prefix"] for r in rows)

    def test_screen_votes_and_no_outcomes(self):
        for k in PROJECTS:
            rows=load(P/f"{k}_transfer_cases.json")
            idx={e["id"]:e for e in load(P/f"{k}_events.json")}
            minimum={i:dict(text=e["text"]) for i,e in idx.items() if "text" in e}
            lean=[{t:r[t] for t in ("history","action","id")} for r in rows]
            self.assertTrue(list(build_inputs(idx,rows))==list(build_inputs(minimum,lean)))
            ledger=load(WORK/f"{k}_decision_ledger.json")
            self.assertTrue({r["id"] for r in rows}=={r["case"] for r in ledger if "case" in r})
            for c in rows:
                self.assertTrue(c["label"]=="C" or c["votes"].count(c["label"])>=2)
                self.assertTrue(sum(x in "BCDEF" for x in c["update_votes"])>=2)
                self.assertTrue(c["update"] in c["history"])
                self.assertTrue(all(idx[t]["seq"]<idx[c["action"]]["seq"] for t in c["history"]))
                self.assertTrue(all(not sensitive.search(idx[i]["text"]) for i in c["history"]+[c["action"]]))
            for r in ledger:
                self.assertTrue("text" not in r and "content" not in r)
                self.assertTrue(all(r["proposal_order"]<=o["order"] for o in r.get("outcomes",[])))

    def test_nonreplacement_and_blind_sample(self):
        for k in PROJECTS:
            frame,drawn=sample(k)
            self.assertTrue(drawn==set(random.Random(2106).sample(sorted(frame),50)))
            idx={r["id"]:r for r in load(P/f"{k}_events.json")}
            first=first_events(idx,frame)
            expected={(u,t):e["id"] for (u,t),e in first.items() if not e["exclude"]}
            self.assertTrue(expected=={(r["id"],r["kind"]):r["action"] for r in neighbors(k,"transfer")})
            extra=set.union(*supplement(k,frame))-drawn
            for kind in ("tool","text"):
                manifest=load(WORK/f"audit_{kind}.json")
                records=[r for r in manifest["records"].values() if r["source"]==k]
                for group,chosen in (("probability",drawn),("supplement",extra)):
                    got=[r["update"] for r in records if r["group"]==group]
                    self.assertTrue(len(got)==len(chosen) and set(got)==chosen)
                for r in records:
                    if r["state"]=="absent":
                        self.assertTrue((r["update"],kind) not in first and not r["action"])
                    else:
                        self.assertTrue(r["action"]==first[r["update"],kind]["id"])
                        self.assertTrue((r["state"]=="censored")==bool(idx[r["action"]]["exclude"]))
                with self.assertRaises(ValueError):
                    validate({},kind,manifest)

    def test_fixed_score_inputs_and_allocation(self):
        for k in PROJECTS:
            idx,cases=structural(k,"transfer")
            g=[c for c in cases if c["kind"]=="tool"]
            self.assertTrue(len(g)=={"mono":29,"excel":135}[k])
            for m,orders in SELECTED.items():
                scores=load(WORK/f"{k}_{m}_single.json")
                quotas=load(WORK/f"{k}_{m}_quota.json")
                ranks=load(WORK/f"{k}_{m}_ranks.json")
                for c in g:
                    r=scores[c["id"]]
                    self.assertTrue(r["hash"]==uid("fp32",k,m,orders,prompts(idx,c)["full"]))
                    self.assertTrue(set(r["scores"])==set(orders))
                    for z in r["scores"].values():
                        self.assertTrue(0<z["tokens"]<=3072 and abs(sum(z["p"].values())-1)<1e-5)
                for v,o in itertools.product(VIEWS,orders+["ABCD"]):
                    s={i:vs[f"{v}_0_{o}"]["p"]["B"] for i,vs in quotas.items()}
                    n=(len(s)+4)//5
                    keep=set(sorted(s,key=lambda i:(-s[i],i))[:n])
                    self.assertTrue(keep==set(ranks[v+"_"+o]))

    def test_crossed_design_and_prompt_equivalence(self):
        self.assertTrue(len(set(MAPPINGS))==24 and not set(OTHER)&set(CYCLIC))
        self.assertTrue(len(DISPLAY)==96)
        for k in PANELS:
            base=checked_templates(k)
            self.assertTrue(len(base)==PANELS[k][2])
        sets=list(balanced())
        self.assertTrue(len(sets)==len(set(sets))==31104)
        self.assertTrue(all(len({DISPLAY[i][0] for i in s})==len({DISPLAY[i][1].index("B") for i in s})==4
                            for s in sets))

    def test_outside_source(self):
        from outside import public_trajectories
        from outside_panel import extract
        rows=load(WORK/"outside_cases.json")
        safe=load(WORK/"outside_visible.json")
        self.assertTrue(len({r["prefix"] for r in rows})==len(rows)==29)
        for seq,events in public_trajectories():
            for c in (r for r in rows if r["origin"]==seq):
                i=c["event_index"]
                ids=[e["id"] for e in events if e["id"]<=i]
                contiguous=ids==list(range(i+1))
                self.assertTrue(contiguous==(c["tier"]=="continuous"))
                j=c["user_positions"][-1]
                self.assertTrue([n for n in ids if n>=j]==list(range(j,i+1)))
                e=next(t for t in events if t["id"]==i)
                self.assertTrue(e["source"]=="agent" and e["action"] in ("run","read","write"))
                self.assertTrue(safe[c["action"]]["text"]==extract(e)[0])
                self.assertTrue(all(t<i for t in c["user_positions"]))


class Panels(unittest.TestCase):
    def test_large_reader_cache_and_repeats(self):
        from analysis03 import read_checked_cache
        for m in MODELS:
            d=read_checked_cache(m)
            self.assertTrue(len(d)==2624)
            self.assertTrue(sum(k[3]=="repeat" for k in d)==328)
            self.assertTrue(all("content" not in r and "text" not in r for r in d.values()))

    def test_four_call_integrity(self):
        from balance import panels
        for frame,model in itertools.product(PANELS,SELECTED):
            for view,a in panels(frame,model):
                ref=a.mean(axis=0)
                q=(len(ref)+4)//5
                mask,_=selected(ref[None,:],q)
                order=sorted(range(len(ref)),key=lambda i:(-ref[i],i))[:q]
                self.assertTrue(set(order)==set(np.nonzero(mask[0])[0]))
        for name in ["balance_policies","menu_policies"]:
            for r in public(name):
                self.assertTrue(int(r["p90_slots"])>=int(r["median_slots"]))
                self.assertTrue(abs(int(r["total_replaced"])/int(r["policies"])-float(r["mean_slots"]))<1e-6)

    def test_chat_sample_and_reader_visibility(self):
        plan=load(FILE)
        self.assertTrue(digest(plan)==PLAN and len(plan)==14)
        for k,v in plan.items():
            old=load(P/"chat"/(k+".json"))["groups"]
            pool=sorted(set(range(v["n_groups"]))-set(old))
            planned=sorted(random.Random(uid("chat-direction-v2",2106,k)).sample(pool,40))
            self.assertTrue(planned==v["selected"] and not set(old)&set(planned))
        g=load(ROOT/"observations.json")
        pilot=load(P/"chat_cases.json")
        for col in ("id","fingerprint","task"):
            self.assertTrue(len(g)==len({r[col] for r in g}))
            self.assertTrue(not {r[col] for r in g}&{r[col] for r in pilot})
        for r in g:
            self.assertTrue(r["group"] in plan[r["shard"]]["selected"])
            self.assertTrue(set(r)==set(("id shard group row pos cluster mode prev next fingerprint task correct "
                                          "strict multiple_directives bm1_hit zero tied").split()))
            self.assertTrue(r["correct"]==((r["prev"]>r["next"]) if r["mode"]=="shorter" else r["next"]>r["prev"]))
            self.assertTrue(not r["zero"] or r["bm1_hit"])
        for m in READERS:
            s=load(ROOT/(m+"_scores.json"))
            self.assertTrue(set(s)=={r["id"] for r in g if not r["multiple_directives"]})
            for r in g:
                if r["id"] not in s:
                    continue
                z=s[r["id"]]
                self.assertTrue((z["bm1"]["inputs"]==z["latest"]["inputs"])==r["bm1_hit"])

    def test_public_tables_exclude_case_data(self):
        texts=set()
        for k in ("mono","excel","julien"):
            for r in load(P/f"{k}_events.json"):
                if len(r.get("text",""))>=36:
                    texts.add(r["text"])
        for f in Path("results").glob("*.csv"):
            raw=f.read_text(encoding="utf8")
            self.assertTrue(not re.search(r"[0-9a-f]{18}|https?://|@|[A-Za-z]:\\",raw))
            self.assertTrue(all(t not in raw for t in texts))


if __name__=="__main__":
    unittest.main(verbosity=2)
