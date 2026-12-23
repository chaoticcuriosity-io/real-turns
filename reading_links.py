"""Connect register entries to sections of the working paper and the research talk.

A register entry is a question. A page or a film section can cover several
questions, and one question can have several relevant pages. The links help with
navigation. Several measurements reuse the same evidence.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = "https://chaoticcuriosity-io.github.io/real-turns/"

# The renderer checks the section keys against its actual page order.
SECTIONS = (
    ("first", ""),
    ("prior", ""),
    ("methods", "01 02"),
    ("pilot", "01"),
    ("replication", "02"),
    ("frame_extension", "02"),
    ("transitions", "52"),
    ("thresholds", "02B"),
    ("formats", "01A 02A"),
    ("interfaces", "11"),
    ("fixed_lists", "43"),
    ("quota_counts", "43B"),
    ("reader_transfer", "44"),
    ("fixed_overlap", "53"),
    ("matched", "40"),
    ("budget", "04 06A"),
    ("discussion", ""),
    ("appendix", ""),
    ("references", ""),
    ("materials", ""),
    ("guide", ""),
    ("guide_extra", ""),
    ("large_models", "03"),
    ("schema", "07"),
    ("decoded", "37"),
    ("inside_monitor", "73"),
    ("string_choices", "20"),
    ("form_followup", "20B"),
    ("wording_effect", "45"),
    ("shared_screen", "63"),
    ("proposal_switch", "75"),
    ("anchor", "10"),
    ("labels", "38"),
    ("binding", "39"),
    ("position_labels", "60"),
    ("missing_positions", "78"),
    ("capacity", "12 12B"),
    ("sensitivity", "36"),
    ("fidelity", "22"),
    ("prompt_repeats", "68"),
    ("put_back", "69"),
    ("one_turn", "48"),
    ("position_lists", "48B 72"),
    ("file_evidence", "18"),
    ("prior_calls", "19"),
    ("list_review", "17"),
    ("both_yields", "56"),
    ("conditional_error", "65"),
    ("balanced_layouts", "29"),
    ("neighboring", "31"),
    ("representatives", "50"),
    ("quota_links", "50B"),
    ("rotation_check", "53"),
    ("newmatched", "40B"),
    ("rankchecks", "40C"),
    ("adjusted_lists", "58"),
    ("adjusted_levels", "58"),
    ("branch_check", "49"),
    ("trigram_check", "51"),
    ("cross_item", "54 54B"),
    ("coverage_review", "56B 71"),
    ("paired_errors", "71"),
    ("action_windows", "74"),
    ("occurrence_audit", "74A"),
    ("same_history", "77"),
    ("inference", "14"),
    ("outside", "03A 04A 16"),
    ("publicai", "21 66"),
    ("roles", "21B"),
    ("feedback", "26"),
    ("recurrence", "27"),
    ("first_feedback", "28"),
    ("advance_cutoff", "62"),
    ("cutoff_stability", "62B"),
    ("alarm_location", "70"),
    ("signals", "34 34B"),
    ("recordings", "24 24B"),
    ("recovered", "25"),
    ("exports", "32 32B 32C"),
    ("permission_channels", "57"),
    ("repeats", "33 33B"),
    ("retention", "26B 26C"),
    ("tie_limits", "27"),
    ("flags", "30"),
    ("logs", "09 09B 09C"),
    ("validation", "13"),
    ("offer_context", "42"),
    ("chat", "05 06B"),
    ("limits", "08"),
    ("measures", "15"),
    ("visibility", "23"),
    ("structure", "35 35B"),
    ("joint_visibility", "41"),
    ("without_request", "64"),
    ("absence_gate", "41"),
    ("short_replies", "46"),
    ("correction_requests", "47"),
    ("cue_screen", "76"),
    ("list_count", "55"),
    ("list_judge", "55B"),
    ("next_slot", "59"),
    ("lexical_change", "61"),
    ("script_retention", "67"),
)

# Selected demonstrations. The chapter time comes from the final edit.
FILM = {
    "01": "external",
    "01A": "orders",
    "02": "pairs",
    "31": "edits",
    "43": "lists",
    "44": "failure",
    "49": "branch",
    "69": "restore",
    "71": "flow",
    "74": "windows",
    "74A": "fields",
    "75": "proposal",
    "76": "cues",
    "77": "history",
    "78": "absent",
}


def related(layout):
    """Return linked study numbers indexed by the actual PDF page."""
    expected = {name:n for n,(name,_) in enumerate(SECTIONS,1)}
    if layout != expected or len(expected)!=len(SECTIONS):
        raise ValueError("Reconcile the paper and study register before rendering")
    return {layout[name]:codes.split() for name,codes in SECTIONS if codes}


def destinations(records):
    """Return local hrefs. Markdown copies use the parallel web addresses."""
    pages = {}
    for n,(_,codes) in enumerate(SECTIONS,1):
        for code in codes.split():
            pages.setdefault(code,[]).append(n)
    if set(records)!=set(pages) or not set(FILM)<=set(records):
        raise ValueError("Every register entry needs a matching paper section")
    doc=json.loads((ROOT/"data"/"video_cues.json").read_bytes())
    starts={s["id"]:s["global_start"] for s in doc["scenes"]}
    out={}
    for code,nums in pages.items():
        links=[(f"Paper p. {n}",f"real-turns.pdf#page={n}") for n in nums]
        if code in FILM:
            key=FILM[code]
            t=starts[key]//int(doc["fps"])
            # Like the film's own index, display mm:ss at the scene boundary.
            links.append((f"Transcript {t//60:02}:{t%60:02}","conference.html#text-"+key))
        out[code]=links
    return out
