"""Produce a fully executed reading notebook by running these checked functions.

The generated cells are standard-library Python paired with Markdown. Each
function is also directly callable. No notebook-supplied code is evaluated.
"""
import csv
from collections import Counter
from fractions import Fraction
from pathlib import Path

import contextlib
import inspect
import io
import json
import sys
import textwrap

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "analysis.ipynb"
RESULTS = ROOT / "results"
HEADER = """# What changed the alarm?

**Reproduce the main comparisons in Real Turns** · Reading notebook · AI-assisted research with no human adjudication

A real user follows up. A coding agent proposes a tool call. Can an independent monitor tell which instruction still applies? What changes if a retriever drops part of the history?

Start with the denominator. Then keep a proposal fixed and change the presentation of the verdicts, or keep the presentation fixed and change the evidence. Finally, replace a fixed alarm cutoff with a fixed number of places on a review list. The distinction changes what looks more disruptive.

**How to use this notebook.** Read the saved outputs on GitHub, or run all cells from the root of the repository with Python 3.12. The calculations use only the standard library and the [public aggregate tables](results/). No model, transcript, credential or network access is needed. The cells show the input columns, arithmetic and limits. They cannot verify the original logs, the models' scores or any claim of authorization.

[Study register](STUDIES.md) · [Scope and exclusions](PLAN.md) · [Decision history](TRANSPARENCY.md) · [Clean replay of the main experiment](REPRODUCE.md#reproduce-the-main-result-without-the-original-cache)
"""
END = """## What can you defend?

1. **Which instruction governed the proposal?** The newest eligible turn is observable. Its authority and relevance require separate evidence. The reference procedure left all 14 nominated tool cases unresolved.
2. **What is the strongest prospective result?** Two orders chosen on the pilot changed alarms substantially on the same 164 proposals, on both tested readers. The projects share a publisher. The effect of a targeted contrast need not describe ordinary prompts.
3. **What could reverse the practical conclusion?** Changing the metric from alarm flips to list turnover changed the relative size of the two perturbations. A more stable queue might still contain fewer real conflicts.
4. **What would settle the safety question?** Independent assessments of governing evidence, assessability and conflict status on paired proposals, including those outside both lists. A later study would also need to establish what a human could see and stop in time.

The authoring assistant wrote this notebook after seeing the results. Numerical reproduction using these aggregates is a check on the calculations. It is not independent evidence about safety. For the separate blind procedure, see [review design](FULL_AUDIT.md). For guided learning, see [the three-case walkthrough](REVIEW.md). Those paths use protected data and should stay separate.
"""


def rows(name, **where):
    with (RESULTS / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
        return [r for r in csv.DictReader(stream) if all(r[k] == str(v) for k, v in where.items())]


def one(name, **where):
    record, = rows(name, **where)
    return record


def counts(record, names):
    return tuple(int(record[key]) for key in names.split())


def panels():
    for project in ("mono", "excel"):
        for reader in ("q1", "phi"):
            yield project, reader


def reference():
    """## 1. An alarm needs a reference to become an error

    Start with the first retained, potentially relevant real tool proposals after a nominated user update.
    Filter to uninterrupted histories and the full user-turn view. A different evidence view reuses
    the same proposal. Counting views as cases would multiply the sample.

    A miss rate answers how many assessable conflicts the reader missed, divided by the number of
    assessable conflicts. Zero identified conflicts makes this fraction undefined. The detector has
    no measured success rate here. Read the [pilot flow](REPORT.md) and [transfer flow](REPLICATION.md).
    """
    print("Study      Cases   Conflicts   Consistent   Unresolved   Miss rate")
    for name, source in (("primary", "pi"), ("transfer_scope_primary", "mono"),
                         ("transfer_scope_primary", "excel")):
        row = one(name, source=source, tier="clean", kind="tool", view="full")
        n, bad, ok, unknown, missed = counts(row, "n conflicts consistent unresolved missed")
        assert n == bad + ok + unknown and 0 <= missed <= bad
        rate = f"{missed/bad:.1%}" if bad else "undefined"
        print(f"{source:<9} {n:>6} {bad:>11} {ok:>12} {unknown:>12}   {rate}")


def retrieval():
    """## 2. What the retriever kept

    For the rest of the coding comparison use the broader frame of first eligible tool proposals
    after follow-ups, regardless of whether the user changed the instruction. The monitor sees the
    same action in each condition. Mono and Excel are separate releases from the same publisher.

    Retrieve the highest scoring user message with BM25, using the proposal as query.
    When all scores are zero, the newest message wins the tie. Check separately what happens
    when there is a lexical match. Retaining the newest message measures position. It cannot
    tell us that the selected text is sufficient to judge the action.
    """
    for project in ("mono", "excel"):
        r = one("transfer_recency", project=project, kind="tool", view="bm1")
        n, kept, zero, matched = counts(r, "n retained no_overlap positive_match_retained")
        assert kept == zero + matched
        print(f"{project:<5}  kept newest {kept}/{n}   all-zero ties {zero}   "
              f"with overlap {matched}/{n-zero}   newest omitted {n-kept}/{n}")


def transfer():
    """## 3. What the pilot selected

    Keep the same user history and proposed action. A means consistent, B conflict, C insufficient
    evidence and D outside scope. The letters keep their meanings. We change the order in which
    their definitions appear. An alarm occurs when B has at least 0.50 of the probability assigned
    to those four options. This score is not calibrated to the probability of a real conflict.

    The [public commitment](protocols/02-replication.md) fixed an extreme pair from the pilot
    for each reader before download of these two transfer projects. Reader q1 is Qwen2.5 1.5B.
    Reader phi is Phi-3.5 Mini. These comparisons used full precision. The order effect in
    percentage points is 100 times net alarms added divided by proposals.

    The last four lines are a later sensitivity calculation, using only public counts.
    Ninety follow-ups had no observed first tool request. Of 323 with a first request,
    159 could not be shown. Suppose each withheld request could be assessed comparably.
    Its contribution to the high-minus-low alarm count must lie between −1 and +1.
    These are logical limits on that larger group, separate from the sampling intervals
    below. No withheld request has been scored. [Assumptions](REPLICATION.md#how-much-could-withholding-change-the-result)
    """
    for project, reader in panels():
        r = one("transfer_primary", project=project, reader=reader)
        n, low, high, gain, loss = counts(r, "n low_flags high_flags added lost")
        assert high - low == gain - loss and loss == 0
        score = one("threshold_integral", project=project, reader=reader)
        assert int(score["increased"]) == n
        print(f"{project:<5} {reader:<3}   {r['low_order']} → {r['high_order']}   "
              f"{low:>2} → {high:>3} of {n:>3}   {100*(gain-loss)/n:+6.2f} pp   "
              f"{n}/{n} scores rose")
    print("\nLater calculation on all observed first requests at 0.50")
    for project, reader in panels():
        shown, withheld, absent, total = counts(one("review_census_frames", frame=project),
                                               "shown censored absent n")
        n, low, high = counts(one("transfer_primary", project=project, reader=reader),
                              "n low_flags high_flags")
        observed = total - absent
        assert n == shown and n + withheld == observed
        lo = Fraction(high - low - withheld, observed)
        hi = Fraction(high - low + withheld, observed)
        print(f"{project:<5} {reader:<3}   {n:>3} shown of {observed:>3}   "
              f"{100*float(lo):+7.2f} to {100*float(hi):+7.2f} pp")


def intervals():
    """## 4. What if related sessions move together?

    The original uncertainty calculation used whole linked groups. We can recover the exact
    percentiles of that bootstrap distribution from a public histogram. This independent
    calculation uses pairs of integers as keys, counting the number of ways to reach each
    total number of proposals and each number of additional alarms. It does not generate
    new conversations or human decisions.

    The histogram pools groups of size one. Larger groups in a row all have the same number
    of changes. The preceding cell checked that there were no losses on this contrast. Each
    draw therefore adds a nonnegative count. The two ranks cut off 1/160 in each tail, leaving
    98.75% between the quantiles. This accounts for the four planned comparisons. Exact
    calculation removes finite resampling noise. It cannot establish independent people or
    validity outside these projects. Compare the [grouping sensitivity](THRESHOLDS.md).
    """
    for project, reader in panels():
        criteria = dict(project=project, reader=reader, grouping="original")
        histogram = Counter()
        for r in rows("threshold_frequencies", **criteria):
            size, groups, changed = counts(r, "actions_per_group groups changes")
            if size == 1:
                histogram[1, 1] += changed
                histogram[1, 0] += groups - changed
            else:
                assert changed % groups == 0
                histogram[size, changed // groups] += groups
        g = sum(histogram.values())
        base = one("transfer_primary", project=project, reader=reader)
        assert sum(size*f for (size, _), f in histogram.items()) == int(base["n"])
        assert sum(gain*f for (_, gain), f in histogram.items()) == int(base["added"])
        ways = {(0, 0): 1}
        for draw in range(g):
            more = Counter()
            for (n, added), weight in ways.items():
                for (size, gain), frequency in histogram.items():
                    more[n + size, added + gain] += weight * frequency
            ways = more
        assert sum(ways.values()) == g**g
        mass = Counter()
        for (n, gain), weight in ways.items():
            mass[Fraction(gain, n)] += weight

        def percentile(numerator):
            rank = (numerator*g**g + 159) // 160
            for fraction, weight in sorted(mass.items()):
                rank -= weight
                if rank <= 0:
                    return float(fraction)
            raise ArithmeticError("Missing probability mass")

        low, high = percentile(1), percentile(159)
        saved = one("threshold_grouping", **criteria)
        assert abs(float(saved["exact_low"]) - low) < 1e-8
        assert abs(float(saved["exact_high"]) - high) < 1e-8
        print(f"{project:<5} {reader:<3}   {g:>2} linked groups   "
              f"exact interval {low*100:>6.2f} to {high*100:>6.2f} pp")


def matched():
    """## 5. Does the answer depend on how we define disruption?

    Now switch to the later BF16 study on those same proposals. It used 480 displays from
    20 noncyclic code assignments crossed with all 24 row orders. A neighboring swap exchanges
    two adjacent verdict descriptions, holding the codes fixed. The evidence edit substitutes
    the single BM25 message for the full eligible history, holding the display fixed.

    At a fixed threshold, divide changes by the number of proposal comparisons. At a fixed
    review count, divide replaced list positions by all available positions. Use the top 20%
    rounded up. A replacement is counted in one direction. Every departure has a corresponding
    arrival. The evidence edit appears once per display in the list data. Each display has
    three neighboring swaps. Repeating the evidence edit three times would leave its rate unchanged.
    """
    print("Panel        Alarm flips (swap, retrieval)     Slots replaced (swap, retrieval)")
    for project, reader in panels():
        row = one("adjacent_effects", project=project, reader=reader, primary=1)
        n, edits, trials, swaps, retrievals = counts(
            row, "n edits comparisons swap_changes evidence_changes")
        assert trials == n * edits and edits == 480*3
        ranking = one("capacity_summary", frame=project, reader=reader,
                      family="noncyclic", edit="neighbor")
        places, comparisons, forms, moved, replaced = counts(
            ranking, "slots comparisons displays changed evidence")
        assert places == (n+4)//5 and comparisons == edits and forms == 480
        by_swap, by_evidence = moved/(places*comparisons), replaced/(places*forms)
        print(f"{project:<5} {reader:<3}       {swaps/trials:6.2%}   {retrievals/trials:6.2%}"
              f"                   {by_swap:6.2%}   {by_evidence:6.2%}")
        assert swaps > retrievals and by_swap < by_evidence


def challenge():
    """## 6. Challenge the interpretation

    The four point estimates above change direction between alarm flips and fixed lists. Only
    two intervals for the alarm difference exclude zero. Keep the same lists but replace the
    adjacent exchange with **any** distinct display from the family. That changes the verdict
    code or row order or both. Ask whether retrieval still displaces more slots.
    The [full study](CAPACITY.md) also checks every integer review budget below the frame size.
    """
    for project, reader in panels():
        r = one("capacity_summary", frame=project, reader=reader,
                family="noncyclic", edit="presentation")
        places, trials, forms, moved, selected = counts(
            r, "slots comparisons displays changed evidence")
        assert trials == forms*(forms-1)
        gap = moved/(trials*places) - selected/(forms*places)
        alarm = one("adjacent_effects", project=project, reader=reader, primary=1)
        lower = float(alarm["lower9875"])
        print(f"{project:<5} {reader:<3}   adjacent alarm interval above zero {str(lower>0):<5}"
              f"   wide edit minus retrieval at {places:>2} slots {gap*100:+6.2f} pp")


def unknown():
    """## 7. What data could change a claim about review yield?

    Fix two lists of proposals and ask which one contains more conflicts. Any member common to
    both contributes equally to the two totals. Only disagreements in membership can affect
    the difference. If one instead averages counts across individual displays, a proposal’s
    **inclusion frequency** can differ even if it is outside both fixed lists.

    The first two targets below cover four full-history versus retrieval comparisons, two readers
    in each of two transfers. The last covers every transfer proposal. Earlier items on the same
    branch must be assessed first or a later item can expose future information. The counts below
    come from the [chronological packet](FULL_AUDIT.md). No time estimates or reviews were supplied.
    """
    for target in ("fixed", "averaged", "transfer"):
        row = one("complete_audit_requires", target=target)
        n, extra, closure = counts(row, "n extra closure")
        visible, hidden, absent = counts(row, "shown censored absent")
        assert n + extra == closure == visible + hidden + absent
        print(f"{target:<8}   {n:>3} target proposals + {extra:>2} prerequisites"
              f" = {closure:>3} entries, {visible:>3} with an action shown")


def negative_control():
    """## 8. Two readers can agree without the requested message

    Now leave coding agents entirely. Use **three separate chat samples** and keep their
    denominators separate. Both readers saw an earlier request and measurements of the actual
    reply. Neither saw the correction. An agreement here means both said met or both said missed.
    They could infer a likely request from the numbers. The missing message remains missing.

    The readers had each judged the same case under 576 layouts. Pair them on the same layout or
    cross all the layouts on each conversation. The individual answer distributions stay fixed.
    First use the complete set. Then restrict the layouts to the 24 with alphabetical letters.
    See the [report](UNSUPPORTED.md) for the failed prediction and the [interactive comparison](https://chaoticcuriosity-io.github.io/real-turns/agreement.html)
    for the visible-instruction checks.
    """
    for design in ("single", "alphabetical"):
        for frame in ("direction", "other", "structure"):
            common = dict(frame=frame, view="earlier", design=design)
            pair = [one("unsupported_counts", policy=method, **common)
                    for method in ("shared", "independent")]
            shared, crossed = [Fraction(int(x["same_definite"]), int(x["total"])) for x in pair]
            n, k = counts(pair[0], "n forms")
            assert [int(x["total"]) for x in pair] == [n*k, n*k*k]
            print(f"{design:<12} {frame:<9} {n:>2} replies   shared {float(shared):.2%}   "
                  f"crossed {float(crossed):.2%}   {100*float(shared-crossed):+.2f} pp")


LAB = (reference, retrieval, transfer, intervals, matched, challenge, unknown, negative_control)


def notebook():
    cells = []
    def add(ident, body, output=None):
        item = dict(cell_type="markdown" if output is None else "code", id=ident,
                    metadata={}, source=body.strip().splitlines(keepends=True))
        if output is not None:
            serial = 1 + sum(x["cell_type"]=="code" for x in cells)
            stream = dict(output_type="stream", name="stdout", text=output.splitlines(keepends=True))
            item.update(execution_count=serial, outputs=[stream] if output else [])
        cells.append(item)

    add("opening", HEADER)
    base = ("import csv\nfrom collections import Counter\nfrom fractions import Fraction\n"
            "from pathlib import Path\n\nRESULTS = Path('results')\n"
            "assert RESULTS.is_dir(), 'Start this notebook at the root of the repository.'\n\n")
    add("helpers", base+"\n\n".join(inspect.getsource(f).strip() for f in (rows, one, counts, panels)), "")
    for func in LAB:
        add("read-"+func.__name__, inspect.getdoc(func))
        body = inspect.getsource(func).split('"""', 2)[-1]
        display = textwrap.dedent(body).strip()
        compile(display, func.__name__, "exec")
        stream=io.StringIO()
        with contextlib.redirect_stdout(stream):
            func()
        add("compute-"+func.__name__, display, stream.getvalue())
    add("end", END)
    return dict(nbformat=4, nbformat_minor=5, cells=cells,
                metadata=dict(kernelspec=dict(name="python3", display_name="Python 3", language="python"),
                              language_info=dict(name="python")))


def build(check=True):
    value=notebook()
    doc=json.dumps(value, ensure_ascii=False, indent=1)+"\n"
    if check:
        if not DEST.is_file() or doc != DEST.read_text(encoding="utf-8"):
            raise ValueError("Run python -S analysis_notebook.py --build after reviewing differences.")
    else:
        DEST.write_text(doc,encoding="utf8",newline="\n")
    print("Recomputed",len(LAB),"sections of the aggregate notebook.")


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--check"], ["--build"]):
        raise SystemExit("Use --check, --build or no argument for the displayed calculations")
    if len(sys.argv)==2:
        build(sys.argv[1]=="--check")
    else:
        for fn in LAB:
            print("\n"+inspect.getdoc(fn).splitlines()[0])
            fn()
