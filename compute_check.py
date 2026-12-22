"""Cross-check saved computation against denominators and released accounting.

Works on public aggregates only. The separate cache reader is workload.py.
No inferred token count is imputed for a missing or suppressed field.
"""
from collections import Counter
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "results"
FIELDS = "study model format files rows skipped evaluations tokens generated".split()
SMALL, LATER = ("q1","phi"), ("q7","m7")
FOUR = SMALL+LATER
SERVICE = ("q32","ll70")
CHAT = SMALL+("q7",)


def require(ok, name):
    if not ok:
        raise ValueError("Check "+name)


def table(name):
    with (ROOT/(name+".csv")).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def reconcile(entries, pending=False):
    """Account for every row. Recheck fixed designs and independent workload tables."""
    expected = {}
    def declare(code, models, fmt, files, rows=None):
        for model in models:
            key = code, model, fmt
            require(key not in expected, "distinct stages")
            expected[key] = files, rows

    # These four totals span several stages to limit what can be deduced
    # about the small screening panels. Do not unpack them in the release.
    declare("early_reading", ("pooled",), "bf16", 34)
    declare("early_reading", ("pooled",), "q4_k_m", 10)
    declare("other_coding", ("pooled",), "bf16", 4)
    declare("other_coding", ("pooled",), "fp32", 34)
    declare("direct_chat", CHAT, "bf16", 2)
    for k, jobs in (("direction",17), ("limit",50)):
        declare(k+"_rule", CHAT, "bf16", jobs)
    declare("visibility", FOUR, "bf16", 1)
    declare("structure", FOUR, "bf16", 1)
    declare("fidelity", FOUR, "bf16", 17)
    declare("prior_proposal", FOUR, "bf16", 17)
    declare("list_reader", FOUR, "bf16", 1)
    declare("all_positions", FOUR, "bf16", 17)
    declare("matched_chat", SMALL, "bf16", 576)
    declare("direction_cycle", SMALL, "bf16", 96)
    declare("pilot_extremes", SMALL, "fp32", 1, 2*82)
    declare("transfer_extremes", SMALL, "fp32", 2, 2*(29+135))
    declare("transition_replay", SMALL, "fp32", 2, 2*(29+135))
    declare("transitions", SMALL, "fp32", 2, 6*41)
    declare("completed_verdict", SMALL, "fp32", 3*24, 2*24*(82+29+135))
    declare("pilot_five", LATER, "bf16", 5, 5*147)
    declare("pilot_order", SMALL, "bf16", 1, 24*147)
    declare("transfer_quota", SMALL, "bf16", 6, 3*(58+264))
    declare("pilot_cycle", SMALL, "bf16", 96, 96*147)
    declare("transfer_cycle", SMALL, "bf16", 192, 96*(58+264))
    declare("seven", SMALL, "bf16", 576, 576*2*11)
    for project, inputs in (("pilot",147),("mono",58),("excel",264)):
        declare(project+"_remaining", SMALL, "bf16", 480, 480*inputs)
        declare(project+"_reader_transfer", LATER, "bf16", 480, 480*inputs)
    for k in "binding citation large string_mode response_mode word_evidence correction_words".split():
        declare(k, SERVICE, "q4_k_m", 1)
    declare("response_shapes", ("q32",), "q4_k_m", 1)
    if not pending:
        declare("monitor_states", SMALL, "fp32", 82+29+135, 2*82+16*(29+135))
        declare("position_codes", SERVICE, "q4_k_m", 1, 20*(82+29+135))
        declare("missing_turns", SERVICE, "q4_k_m", 1, 24*(65+19+103))
        declare("proposal_screen", SERVICE, "q4_k_m", 1, 3*2*2*(82+29+135))
        declare("cue_visibility", SERVICE, "q4_k_m", 1, 2*3*2*2*(74+22+26))
        declare("shared_screen", LATER, "bf16", 147, 147*609)
        declare("shared_screen", ("ll8",), "q4_k_m", 1, 609-276)
        declare("later_candidates", ("q1",), "bf16", 4, 2012)
        declare("action_order", FOUR, "bf16", 2*117, 631*26)
        for project,inputs in (("pilot",146),("mono",23),("excel",162)):
            declare(project+"_restore_latest", FOUR, "bf16", 480, 480*inputs)

    counts = {}
    for r in entries:
        require(list(r) == FIELDS, "accounting columns")
        key = r["study"], r["model"], r["format"]
        require(key in expected and key not in counts, "workload group")
        files, rows = expected[key]
        actual = {c:int(r[c]) for c in FIELDS[3:]}
        require(min(actual.values()) >= 0 and actual["evaluations"] >= 100, "release support")
        require(actual["files"] == files and (rows is None or rows == actual["rows"]), "fixed job size")
        require(actual["rows"] == actual["evaluations"]+actual["skipped"], "count skipped jobs once")
        require(actual["tokens"] >= actual["evaluations"] and actual["skipped"] != 1 and
                actual["generated"] != 1, "resource fields")
        if r["format"] == "bf16" or r["format"] == "fp32" and r["study"] != "completed_verdict":
            require(actual["generated"] == 0, "next-token-only scoring")
        counts[key] = actual
    require(counts.keys() == expected.keys(), "coverage of model and stage combinations")
    linked, active = set(), 0

    def match(stage, model, source, columns, subset=None, field="reader"):
        nonlocal active
        key, = (k for k in counts if k[:2] == (stage,model))
        rows = [r for r in table(source) if (field is None or r[field] == model) and
                all(r[k] == value for k, value in (subset or {}).items())]
        require(rows and key not in linked, "workload mapping "+source)
        for source_name, target_name in zip(columns.split(), ("rows","tokens","generated")):
            require(all(r[source_name] != "" for r in rows), "unavailable cost "+source)
            require(sum(int(r[source_name]) for r in rows) == counts[key][target_name],
                    stage+" and "+source+" "+source_name)
        active += len(columns.split())
        linked.add(key)
    for model in FOUR:
        match("all_positions", model, "positions_work", "requests evaluated_tokens")
        match("list_reader", model, "list_reader_work", "scored input_tokens")
        match("prior_proposal", model, "prior_quality", "evaluations total_tokens", field="model")
        match("visibility", model, "visibility_quality", "unique")
        key = ("structure", model, "bf16")
        r = [s for s in table("structure_quality") if s["reader"] == model]
        require(len(r) == 9 and {int(s["unique_total"]) for s in r} == {counts[key]["rows"]},
                "do not add the repeated structure total")
        linked.add(key)
        active += 1
    for model in SMALL:
        match("completed_verdict", model, "completed_returns", "n input_tokens output_tokens")
        match("matched_chat", model, "coupling_work", "charged tokens")
        match("seven", model, "paired_new_cost", "prompts")
        match("transitions", model, "transitions_work", "n")
    for model in LATER:
        for project in ("pilot","mono","excel"):
            match(project+"_reader_transfer", model, "readers_work", "distinct distinct_tokens",
                  {"frame":project})
    for model in SERVICE:
        match("word_evidence", model, "wording_work", "evaluated tokens generated")
        match("correction_words", model, "requests_work", "calls tokens generated")
        match("binding", model, "binding_work", "n prompt output")
        match("citation", model, "govern_stability", "requests")
        match("large", model, "larger_conditions", "planned")
        match("response_mode", model, "constraint_returns", "n")
        match("string_mode", model, "strings_returns", "n")
    match("response_shapes", "q32", "forms_returns", "n tokens generated", field=None)
    if not pending:
        for model in SERVICE:
            match("position_codes", model, "index_work", "n prompt output")
            match("missing_turns", model, "missing_work", "attempts input_tokens output")
            match("proposal_screen", model, "proposal_work", "calls prompt_tokens output_tokens")
            match("cue_visibility", model, "cue_work", "calls prompt_tokens output_tokens")
        for model in SMALL:
            match("monitor_states", model, "state_work", "inputs tokens")
        for model in LATER:
            match("shared_screen", model, "joint_screen_work", "requests tokens")
        match("shared_screen", "ll8", "joint_screen_work", "requests tokens", {"run":"completion"})
        match("later_candidates", "q1", "sequence_work", "fresh fresh_tokens", field=None)
        for model in FOUR:
            match("action_order", model, "action_work", "n tokens")
            for project in ("pilot","mono","excel"):
                match(project+"_restore_latest",model,"restore_work","requests charged_tokens",{"project":project})
    totals = Counter()
    for row in counts.values():
        totals.update(row)
    require(totals["evaluations"] + totals["skipped"] == totals["rows"], "total requests")
    return dict(lines=len(counts), linked=len(linked), comparisons=active, **totals)


def verify():
    print("Reconciled retained computation", reconcile(table("compute_ledger")))


if __name__ == "__main__":
    verify()
