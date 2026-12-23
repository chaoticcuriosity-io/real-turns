"""Reproducible MLCommons Croissant 1.1 description of the public CSV edition.

No imports of inference code and no network calls. Generate only after committing
the data files to Git. Verify metadata and all content from the local tree.
"""
from collections import Counter
from pathlib import Path
import argparse
import csv
import hashlib
import io
import json
import math
import re
import subprocess
import sys


BASE = Path(__file__).resolve().parent
OUTPUT = BASE / "croissant.json"
VERSION = "0.3.0"
RELEASE_DATE = "2026-12-23"
URL = "https://github.com/chaoticcuriosity-io/real-turns"
RAW = "https://raw.githubusercontent.com/chaoticcuriosity-io/real-turns/"
SCHEMA = "http://mlcommons.org/croissant/1.1"
INDEX = {
    "FINDINGS.csv": "One question per row. The checked number supports one part of the summary. "
                    "These judgments about the research are AI-written.",
    "CATALOG.csv": "One released result table per row, linked to its study, code, disclosure pass and report.",
    "HISTORY.csv": "Git changes to protocols and study tables. The project-wide compute ledger is separate. A file can enter several histories. "
                   "Commit clocks are distinct from acquisition and computation times.",
    "EVALUATIONS.csv": "Selected evaluations in Every Eval Ever form. Many measures reuse observations. "
                       "Compare within the named study and denominator only."
}
# Pandas interprets the literal string null as a missing value in a CSV.
# Preserve both complete public tables as inline records in addition to
# offering their unchanged, checksum-addressed CSV resources.
INLINE = frozenset(("exports_fields", "exports_shapes"))
CONTEXT = {
    "@language": "en", "@vocab": "https://schema.org/", "sc": "https://schema.org/",
    "cr": "http://mlcommons.org/croissant/", "rai": "http://mlcommons.org/croissant/RAI/",
    "dct": "http://purl.org/dc/terms/", "conformsTo": "dct:conformsTo",
    "citeAs": "cr:citeAs", "recordSet": "cr:recordSet", "field": "cr:field",
    "fileObject": "cr:fileObject", "source": "cr:source", "extract": "cr:extract",
    "column": "cr:column", "data": {"@id": "cr:data", "@type": "@json"},
    "dataType": {"@id": "cr:dataType", "@type": "@vocab"}
}
# Complete the standard MLCommons 1.1 context even for unused properties.
CONTEXT.update({k:"cr:"+k for k in (
    "replace includes path regex md5 format isLiveDataset repeated parentField separator "
    "fileProperty fileSet key equivalentProperty transform jsonPath subField samplingRate references"
).split()})
CONTEXT["examples"] = {"@id": "cr:examples", "@type": "@json"}
INT = re.compile(r"-?(?:0|[1-9][0-9]*)")
NUMBER = re.compile(INT.pattern + r"(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")
REVISION = re.compile("[0-9a-f]{40}")


def check(flag, message):
    if not flag:
        raise ValueError(message)


def read(name):
    path = BASE/name
    check((name in INDEX or re.fullmatch(r"results/[a-z][a-z0-9_]*\.csv", name))
          and path.is_file() and not path.is_symlink() and path.resolve() == path,
          "Expected a release CSV in the public project")
    payload = path.read_bytes()
    parsed = csv.reader(io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
    fields, *records = parsed
    check(fields and len(set(fields)) == len(fields)
          and all(re.fullmatch(r"[a-zA-Z0-9_]+", k) for k in fields),
          "Unusable field names in "+name)
    check(records and all(len(r) == len(fields) for r in records), "Malformed table "+name)
    return payload, fields, records


def sources():
    _, h, entries = read("CATALOG.csv")
    links = {r["table"]: r for r in (dict(zip(h, values, strict=True)) for values in entries)}
    expected = {p.relative_to(BASE).as_posix() for p in (BASE/"results").glob("*.csv")}
    check(len(entries) == len(links) and expected == set(links), "Stale table catalogue")
    return {**dict.fromkeys(INDEX), **dict(sorted(links.items()))}


def kind(values):
    # The physical types describe cells in this edition, never their units.
    # In particular a blank is never interpreted as a zero.
    seq = [v for v in values if v != ""]
    if not seq:
        return "Text"
    if all(INT.fullmatch(v) for v in seq):
        return "Integer"
    if all(NUMBER.fullmatch(v) and math.isfinite(float(v)) for v in seq):
        return "Float"
    return "Text"


def ensure_snapshot(sha, entries):
    # Check all bytes at once, using the public checkout only.
    check(bool(REVISION.fullmatch(sha)), "Supply the full public revision")
    names = list(entries) + ["REUSE.md", "SOURCE_REGISTER.md", "TRANSPARENCY.md"]
    query = "".join(sha+":"+n+"\n" for n in names)
    responses = subprocess.run(["git", "cat-file", "--batch"], input=query.encode("ascii"),
                               cwd=BASE, stdout=subprocess.PIPE, check=True)
    data = io.BytesIO(responses.stdout)
    for name in names:
        header = data.readline().decode("ascii").split()
        check(len(header) == 3 and header[1] == "blob", "Missing Git object for "+name)
        check(data.read(int(header[2])) == (BASE/name).read_bytes() and data.read(1) == b"\n",
              "Commit the exact release files first. Difference in "+name)
    check(not data.read(), "Unexpected Git data")


def schema(labels):
    return dict(zip(labels[0].split(), labels[1:], strict=True))


DESCRIPTIONS = {
    "findings": schema((
        "study section topic question design status summary limitation report source_table "
        "row_filter operation checked_value rows_used record_commit protocol program",
        "Project question identifier, retaining leading zeros and suffixes.",
        "Short identifier of the topic group.", "Name of the topic group.",
        "Research question.", "What was known when this comparison was chosen.",
        "Editorial assessment of the highlighted comparison, independent of effect size.",
        "Research summary written by an AI assistant.", "Main limitation of the highlighted result.",
        "Local path of the report.", "Local path of the CSV supporting the checked value.",
        "Conditions on rows for the numerical check.", "Reduction applied to the selected rows.",
        "One verified value in the summary. Its units depend on the source table.",
        "Number of public rows used in that calculation.", "Short public Git revision for the plan.",
        "Protocol path.", "Analysis entry point."
    )),
    "catalog": schema((
        "table rows columns section study question report plan amendments first_commit analysis "
        "extra_public_mask fields bytes sha256",
        "CSV path relative to this release.", "Number of data rows, excluding the header.",
        "Number of fields.", "Topic group.", "Study code.", "Study question.",
        "Report path.", "Initial plan path.", "Additional decisions and amendments.",
        "First public plan revision.", "Analysis entry point.",
        "Additional disclosure pass applied during public release, if present.",
        "Original column names in order.", "File length in bytes.", "SHA-256 of the released CSV."
    )),
    "history": schema((
        "study role file sequence commit utc action blob",
        "Study code.", "Function of the file in the history.", "Public repository path.",
        "Absolute public commit number including commits that affect none of the selected files.", "Full public revision.",
        "Recorded Git time in UTC. It does not independently date the measurement.",
        "Git change kind.", "Git blob reference."
    )),
    "evaluations": schema((
        "family reader model model_revision frame contrast outcome metric numerator denominator score "
        "lower_is_better ci_level ci_low ci_high observations groups group_unit procedure upstream "
        "record results methods metric_id",
        "Evaluation family.", "Reader code.", "Model repository.", "Pinned weights revision.",
        "Evidence population.", "Conditions compared.", "Outcome label.",
        "Metric name in the evaluation export.", "Numerator of the published score.",
        "Denominator in the units of the reported metric.", "Value of this metric.",
        "Direction within the measurement task. Stability need not imply safety.",
        "Interval coverage if available.", "Lower endpoint if available.", "Upper endpoint if available.",
        "Underlying observation count before repeated evaluations.", "Distinct sampling groups.",
        "Definition of sampling group.", "Summary of measurement conditions.",
        "Original source release.", "Published evaluation record.", "Source table revision.",
        "Documentation revision.", "Identifier in the Every Eval Ever export."
    )),

    "transfer_primary": schema((
        "project reader low_order high_order n sessions components excluded low_flags high_flags added lost delta "
        "lower_9875 upper_9875 equal_session_delta positive_components negative_components "
        "median_tokens max_tokens ties min_choice_mass median_choice_mass",
        "Transfer project.", "Fixed local monitor.", "Order selected for low pilot alarm frequency.",
        "Order selected for high pilot alarm frequency.", "Eligible proposals scored under both orders.",
        "Distinct recorded sessions.", "Linked groups used for resampling.",
        "Proposals missing at least one eligible reading.",
        "Alarms at 0.50 under the low order.", "Alarms at 0.50 under the high order.",
        "Alarms only in the high order.", "Alarms only in the low order.",
        "High minus low alarm fraction, paired on proposal.",
        "Lower endpoint of the conditional 98.75% linked-group interval.",
        "Upper endpoint of the conditional 98.75% linked-group interval.",
        "Mean of within-session differences, giving every session equal weight.",
        "Groups with more alarms under the high order.", "Groups with fewer alarms under the high order.",
        "Median prompt tokens over both orders.", "Maximum prompt tokens over both orders.",
        "Tied readings over both orders.", "Minimum probability mass of the four answer tokens.",
        "Median probability mass of the four answer tokens."
    )),
    "transfer_thresholds": schema((
        "project reader order n p25 p50 p75 median",
        "Transfer project.", "Local monitor.", "Printed order with fixed letter meanings.",
        "Number of eligible proposals.", "Conflict scores at least 0.25.", "Conflict scores at least 0.50.",
        "Conflict scores at least 0.75.", "Median conflict score, conditional on the four options."
    )),
    "transfer_flow": schema((
        "project stage n", "Transfer project.", "Screen, exclusion or event type. Some categories overlap.",
        "Count in the indicated category. See the transfer report for the unit."
    )),
    "variation_fractions": schema((
        "project reader family view n sessions components displays primary display_pairs display_changes "
        "evidence_pairs evidence_changes display_fraction evidence_fraction difference lower9875 upper9875 "
        "display_higher same evidence_higher session_difference order_only assignment_only",
        "Pilot or transfer project.", "Monitor code.", "Display family.", "Fixed evidence view for display edits.",
        "Paired proposals.", "Recorded sessions.", "Linked groups.", "Number of distinct displays.",
        "Indicator of the primary contrast.", "Proposal and ordered distinct display pairs.",
        "Pairs with different alarms under the two displays.", "Within-display proposal and evidence pairs.",
        "Pairs with different alarms when the evidence changes.", "Alarm disagreement rate across displays.",
        "Alarm disagreement rate across evidence views.", "Display fraction minus evidence fraction.",
        "Conditional 98.75% lower endpoint if available.", "Conditional 98.75% upper endpoint if available.",
        "Proposals with a higher display disagreement rate.", "Proposals with equal rates.",
        "Proposals with a higher evidence disagreement rate.", "Difference with equal session weighting.",
        "Display disagreement holding the letter mapping fixed.",
        "Display disagreement holding the verdict order fixed."
    )),
    "sequence_coverage": schema((
        "project frame windows sessions groups multiple opportunities",
        "Transfer project.", "Whole observed window or prefix before any bundled call.",
        "Follow-ups with an eligible request.", "Distinct sessions.", "Linked groups.",
        "Windows with multiple choices.", "Requests counted once per distinct display within a window."
    )),
    "sequence_retention": schema((
        "project frame windows groups release lower upper variable fraction equal_groups low95 high95 guaranteed_majority",
        "Transfer project.", "Whole observed window or prefix before any bundled call.",
        "Eligible user windows.", "Linked groups.", "Exact, widened or suppressed count range.",
        "Lower limit on windows retaining the newest turn for one query per window.",
        "Upper limit on windows retaining the newest turn for one query per window.",
        "Windows where retrieval of the newest turn depends on the query.",
        "Fraction of windows with variable retention.", "Equal-group fraction with variable retention.",
        "Conditional 95% lower endpoint for the window fraction.", "Conditional 95% upper endpoint.",
        "Whether every choice retains the newest turn on more than half the windows, when released."
    )),
    "review_census_frames": schema((
        "frame n groups sessions shown censored absent",
        "Project code.", "Eligible follow-ups.", "Linked groups.", "Distinct recorded sessions.",
        "First tool request visible.", "First tool request withheld.",
        "No tool request observed within the window."
    )),
    "review_pair_limits": schema((
        "project n sessions groups presentations inputs tokens mean_choice_mass release both full_only bm1_only "
        "neither changes_low changes_high miss_low miss_high false_low false_high",
        "Transfer project.", "Visible first proposals.", "Distinct sessions.", "Linked groups.",
        "Proposal, evidence and answer-order combinations.", "Distinct inputs within project and order.",
        "Prompt tokens in the linked readings.", "Average probability mass of the four answer tokens.",
        "Form of public disclosure.", "Alarm under both views if released.", "Alarm on full history only if released.",
        "Alarm on BM25 top one only if released.", "No alarm if released.",
        "Lower limit on alarm changes.", "Upper limit on alarm changes.",
        "Lower outer limit on additional misses with retrieval.", "Upper outer limit on additional misses.",
        "Lower outer limit on additional false alarms.", "Upper outer limit on additional false alarms."
    ))
}


def dataset_info(sha):
    revision = URL+"/tree/"+sha
    return {
        "@context": CONTEXT, "@type": "sc:Dataset", "@id": "real-turns-aggregates",
        "name": "Real Turns aggregate research tables", "version": VERSION,
        "url": revision, "conformsTo": SCHEMA, "datePublished": RELEASE_DATE,
        "description": "Released aggregate CSVs and four indexes for Who changed the scope? "
                       "Comparisons of evidence selection, answer displays and review allocation on recorded "
                       "proposals. Separate studies concern recorded replies or structural counts. "
                       "Many rows reuse the same observations. No human conflict reference is supplied.",
        "creator": {"@type": "sc:Organization", "name": "Real Turns project", "url": URL},
        "citeAs": "Real Turns project (2026). Who changed the scope? Evidence selection and answer-order "
                  "sensitivity in pre-action monitors. Working paper and aggregate evidence, version "+VERSION+".",
        "license": {"@type": "sc:CreativeWork", "name": "Rights statement. No general license granted.",
                    "url": URL+"/blob/"+sha+"/REUSE.md"},
        "keywords": ["AI safety", "agent oversight", "evaluation", "evidence retrieval", "reproducibility"],
        "inLanguage": "en",
        "rai:dataCollection": "Computed from pinned public interaction releases and earlier public annotations. "
                              "The four indexes also use project documentation and public Git history.",
        "rai:dataCollectionRawData": "Source inventory and access notes at "+URL+"/blob/"+sha+"/SOURCE_REGISTER.md",
        "rai:dataCollectionMissingData": "Blanks can mark suppression, nonapplicability or absence. "
                                        "No blank was imputed as a zero. Consult the individual report.",
        "rai:dataPreprocessingProtocol": ["Reconstruct recorded branches and apply eligibility, overlap and privacy screens. "
                                          "Preserve recorded proposals without executing them. "
                                          "Frame definitions and further exclusions vary by protocol."],
        "rai:dataAnnotationProtocol": ["Local open-weight monitors and deterministic checks provide provisional "
                                       "measurements. An AI assistant produced the analyses and summaries. "
                                       "No new human assessments have been supplied."],
        "rai:machineAnnotationTools": ["Project-specific Python checks and local model inference. "
                                       "See the source register for exact reader revisions."],
        "rai:dataUseCases": ["Check published arithmetic and study design. Compare measurements on matched proposals."],
        "rai:dataBiases": ["Eligibility, publication, language, missing context, privacy and contributor selection. "
                           "The principal transfer projects share a publisher with the pilot."],
        "rai:dataLimitations": ["No measured rate of authorization conflicts, missed conflicts or prevented actions. "
                                "Repeated measurements and resampling do not create independent decisions."],
        "rai:personalSensitiveInformation": ["No transcripts, personal identifiers, individual scores or human "
                                             "review files are distributed in this metadata. Small aggregates "
                                             "remain potentially linkable. Do not try to identify people."],
        "rai:dataSocialImpact": "A reproducible measurement can still be wrong. Do not authorize or block actions, "
                                "score individuals or infer their intent from these tables.",
        "rai:dataReleaseMaintenancePlan": "Check release history and disclosure corrections before reuse. "
                                           "Recheck removals before acquiring original data. No automatic refresh."
    }


def table(name, link, sha):
    payload, fields, rows = read(name)
    key = Path(name).stem.lower()
    digest = hashlib.sha256(payload).hexdigest()
    if link is None:
        description = INDEX[name]
    else:
        check(link["sha256"] == digest and link["fields"].split() == fields and
              int(link["rows"]) == len(rows) and int(link["columns"]) == len(fields)
              and int(link["bytes"]) == len(payload), "Content differs from CATALOG.csv for "+name)
        description = ("Study "+link["study"]+". "+link["question"]+" Definitions, scope and limits in "
                       +URL+"/blob/"+sha+"/"+link["report"])
    obj = {"@id": "csv_"+key, "@type": "cr:FileObject", "name": Path(name).name,
           "description": description, "contentUrl": RAW+sha+"/"+name,
           "encodingFormat": "text/csv", "sha256": digest, "contentSize": str(len(payload))+" B"}
    rec = {"@id": key, "@type":"cr:RecordSet", "name":key, "description":description, "field":[]}
    labels = DESCRIPTIONS.get(key, {})
    check(not labels or set(labels) == set(fields), "Check the dictionary for "+key)
    for i, col in enumerate(fields):
        dtype = kind(r[i] for r in rows)
        field = {"@type":"cr:Field", "@id": key+"/"+col, "name":col, "dataType":"sc:"+dtype}
        if col in labels:
            field["description"] = labels[col]
        if key not in INLINE:
            field["source"] = {"fileObject":{"@id":obj["@id"]}, "extract":{"column":col}}
        rec["field"].append(field)
    if key in INLINE:
        check(fields == ["source","format","context","attribute","category","n"] and
              all(all(row) for row in rows) and sum(r[4]=="null" for r in rows) == 1,
              "Recheck category labels and inline records")
        rec["data"] = [{key+"/"+col: int(v) if col == "n" else v
                        for col,v in zip(fields,row,strict=True)} for row in rows]
    return obj, rec, len(rows)


def generate(sha, write=False):
    check(REVISION.fullmatch(sha), "Expected a public commit ID")
    entries = sources()
    if write:
        ensure_snapshot(sha, entries)
    metadata = dataset_info(sha)
    metadata.update(distribution=[], recordSet=[])
    seen = {metadata["@id"]}
    counts = Counter()
    for path, link in entries.items():
        obj, rec, n = table(path, link, sha)
        for node in [obj, rec] + rec["field"]:
            check(node["@id"] not in seen, "Conflicting identifier")
            seen.add(node["@id"])
        metadata["distribution"].append(obj)
        metadata["recordSet"].append(rec)
        counts.update(files=1, fields=len(rec["field"]), rows=n,
                      result_rows=n if link else 0, results=int(link is not None))
    check(set(DESCRIPTIONS) | INLINE <= seen, "Missing public table")
    text = json.dumps(metadata, separators=(",",":"), ensure_ascii=False, allow_nan=False)
    # Shorter lines make the aggregate edition easier to review in Git.
    text = text.replace('},{"@id":', '},\n{"@id":').replace('},{"@type":"cr:Field"', '},\n{"@type":"cr:Field"')
    check(json.loads(text) == metadata, "Formatting changed the document")
    if write:
        check(not OUTPUT.is_symlink(), "Refuse symlink")
        OUTPUT.write_text(text+"\n", encoding="utf8", newline="\n")
    check(OUTPUT.read_bytes() == (text+"\n").encode("utf8"), "Metadata is stale")
    return counts


def validate():
    info = json.loads(OUTPUT.read_text(encoding="utf8"))
    expected = URL+"/tree/"
    check(info["url"].startswith(expected), "Check source link")
    sha = info["url"][len(expected):]
    return generate(sha)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", metavar="PUBLIC_DATA_COMMIT")
    mode.add_argument("--check", action="store_true")
    args = cli.parse_args()
    stats = generate(args.write, True) if args.write else validate()
    print("Croissant edition", VERSION, dict(stats))


if __name__ == "__main__":
    main()
