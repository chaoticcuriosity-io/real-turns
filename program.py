"""One-shot continuation after the locked pilot and Protocol 02. No scheduler.

Each stage is also independently runnable. No task is started on a remote
host unless the explicit --larger, --binding, --forms, --correction-words, --position-codes,
--missing-turns, --screen-third, --proposal-screen, --cue-visibility or --word-evidence command is selected.
"""
import os
from pathlib import Path
import subprocess
import sys

from freeze import verify
from sources import load, P

LOG = P / "program"
LOG.mkdir(exist_ok=True)


def step(*args):
    name = "-".join(args)
    cmd = list(args) if args[0]=="node" else [sys.executable,"-u",*args]
    print("Stage",name,flush=True)
    with (LOG/(name+".log")).open("w",encoding="utf8") as f:
        code = subprocess.run(cmd,stdin=subprocess.DEVNULL, stdout=f,stderr=subprocess.STDOUT,
            env={**os.environ,"PYTHONUTF8":"1","PYTHONHASHSEED":"0"}).returncode
    if code:
        raise SystemExit("Stopped at "+name+". Inspect the private stage locally.")


def workstation():
    """Run without concurrent GPU jobs. Reuse completed outputs, validate at analysis."""
    from direction_plan import ROOT, FILE, digest
    from direction_score import PLAN, READERS
    from transfer import WORK
    for model in ("q1","phi"):
        if not all((WORK/f"balance_{key}_{model}.json").exists() for key in ("mono","excel")):
            step("balance_score.py",model)
    if not (WORK/"outside_cases.json").exists():
        step("outside.py","--fetch")
        step("outside_panel.py","--build")
    for m in ("q1","phi"):
        step("outside_panel.py",m)
    step("outside_panel.py","--analyze")
    # Protocol 16 has no eligible cases. The reader functions skip empty panels.
    if not (WORK/"operator.json").exists():
        step("operator_frame.py","--intake")
    for m in ("q1","phi"):
        step("operator_frame.py",m)
    if not FILE.exists():
        step("direction_plan.py")
    if digest(load(FILE))!=PLAN:
        raise SystemExit("Review change in group selection.")
    # Download sampled ranges again only if the memory-only text pass was interrupted.
    if not all((ROOT/(stem+".json")).exists() for stem in
              ["observations","flow",*[m+"_scores" for m in READERS],"menu_q1","menu_phi"]):
        step("direction_menu.py","--compute")
    step("direction_analysis.py")
    for model in ("q1","phi"):
        step("complete_menu.py",model)
    late_workstation()


def late_workstation():
    """Run the later workstation studies once the full workstation scoring phase has stopped."""
    from direction_score import READERS
    from limits import OUTPUT as LIMIT
    from read_then_check import WORK as RULES, ROOTS
    from prior_tool import CHECKPOINTS, cache_file, DISPLAYS, condition, prepare
    limits_done=all((LIMIT/(stem+".json")).exists() for stem in
               ["observations","flow",*[m+"_scores" for m in READERS]])
    reading_done=all((RULES/f"{task}_{m}_links.json").exists() for task in ROOTS for m in READERS)
    if not limits_done or not reading_done:
        step("read_then_check.py","--compute")
    step("prior_tool.py","--prepare")
    pairs=prepare()
    for model in CHECKPOINTS:
        complete=False
        if all(cache_file(model,j).exists() for j in range(len(DISPLAYS))):
            try:
                for j in range(len(DISPLAYS)):
                    list(condition(pairs,model,j))
                complete=True
            except (KeyError,AssertionError):
                pass
        if not complete:
            step("prior_tool.py",model)
    if not (P/"phase2"/"trajector.json").exists():
        step("trajector.py","--intake")
    step("trajector.py","--check")
    for model in ("q1","phi"):
        step("trajector_panel.py",model)
    from visibility import ROOT as VIS
    if not all((VIS/f"{m}_links.json").exists() for m in CHECKPOINTS):
        step("visibility.py","--compute")
    from structure import ROOT as STRUCTURE
    if not all((STRUCTURE/f"{m}_links.json").exists() for m in CHECKPOINTS):
        step("structure.py","--compute")
    from recovered import OUTPUT as RECOVERED
    if not RECOVERED.exists():
        step("recovered.py","--compute")
    step("recovered_panel.py","--design")
    for model in ("q7","m7","q1","phi"):
        step("recovered_panel.py",model)
    from export_frame import TARGET as EXPORTED
    if not EXPORTED.exists():
        step("export_frame.py","--compute")
    step("export_panel.py","--design")
    for model in ("q7","m7","q1","phi"):
        step("export_panel.py",model)
    print("Workstation scoring finished. Run the offline summaries after the separate local larger-reader run.")


def records():
    """Public structural, categorical and fixed marker analyses. Recheck source terms first."""
    step("linkage.py","--compute")
    step("linkage_analysis.py")
    step("key_coverage.py","--compute")
    step("alternate_link.py","--compute")
    step("observability.py","--compute")
    step("role_windows.py","--compute")
    step("feedback_slots.py","--compute")
    step("error_expiry.py","--compute")
    step("feedback_boundary.py","--compute")
    step("forecast.py","--compute")
    step("first_signal.py","--compute")
    step("proposal_threshold.py","--compute")
    step("development_rotation.py","--compute")
    step("alarm_timing.py","--compute")
    step("flag_composition.py","--compute")
    step("recording.py","--compute")
    step("recording_sensitivity.py","--compute")
    step("export_shapes.py","--compute")
    step("export_links.py","--compute")
    step("repeat_after.py","--compute")
    step("marker_origins.py","--compute")
    step("edit_scope.py","--compute")
    step("signal_mix.py","--compute")
    step("mix_controls.py")


def completed_verdicts():
    step("completed.py","--plan")
    for m in ("q1","phi"):
        step("completed.py",m)
    step("completed_analysis.py")


def offline():
    """Rebuild from the local-only observations and scores. Never fetch, infer or open reviews."""
    step("study.py","--offline")
    step("analysis02.py")
    step("replay_branches.py","--offline")
    step("trigram_audit.py")
    step("transition_analysis.py","--original")
    step("transition_analysis.py")
    step("transition_audit.py")
    step("node","audit.test.cjs","--transitions")
    step("future_context.py")
    step("node","chronology.test.cjs")
    step("transition_ratings.py","--check")
    step("transfer_sensitivity.py")
    step("threshold_deposit.py")
    step("analysis03.py")
    step("constraint_analysis.py")
    step("string_analysis.py")
    step("fidelity_analysis.py")
    step("position_analysis.py")
    step("position_ranks.py")
    step("citation_selection.py")
    step("screen_agreement.py","--earlier")
    step("screen_agreement.py")
    step("govern_analysis.py")
    step("label_effects.py")
    step("binding_analysis.py")
    step("position_code_analysis.py")
    step("missing_analysis.py")
    step("proposal_analysis.py")
    step("word_analysis.py")
    step("form_analysis.py")
    step("one_word.py","--offline")
    step("list_counts.py")
    step("lexical_analysis.py")
    step("script_query.py","--offline")
    step("query_analysis.py")
    step("list_markers.py","--offline")
    step("list_readers.py")
    step("request_analysis.py")
    step("cue_analysis.py")
    step("evidence_budgets.py")
    step("file_mentions.py")
    step("nesting.py")
    step("transfer_audit.py")
    step("node","audit.test.cjs")
    step("balance.py")
    step("tie_analysis.py")
    step("outside.py")
    step("operator_frame.py","--analyze")
    step("trajector.py","--check")
    step("trajector_panel.py","--analyze")
    step("role_windows.py")
    step("feedback_slots.py")
    step("error_expiry.py")
    step("feedback_boundary.py")
    step("forecast.py")
    step("tie_ranges.py")
    step("forecast_distribution.py")
    step("first_signal.py")
    step("proposal_threshold.py")
    step("development_rotation.py")
    step("alarm_timing.py")
    step("first_check.py")
    step("flag_composition.py")
    step("flags_check.py")
    step("recording.py")
    step("recording_sensitivity.py")
    step("recovered.py")
    step("recovered_panel.py","--analyze")
    step("export_shapes.py")
    step("export_links.py")
    step("permission_links.py")
    step("permission_settings.py")
    step("export_frame.py")
    step("export_panel.py","--analyze")
    step("repeat_after.py")
    step("marker_origins.py")
    step("edit_scope.py","--analyze")
    step("signal_mix.py")
    step("mix_controls.py")
    step("outside_panel.py","--build")
    step("outside_panel.py","--analyze")
    step("direction_analysis.py")
    step("direction_menu_analysis.py")
    step("direction_cutoffs.py")
    step("menu_analysis.py")
    step("paired_schedule.py","--previous")
    step("check_pairing.py","--previous")
    step("schedule_rank.py","--previous")
    step("small_transfer.py","--analyze")
    step("check_pairing.py","--new")
    step("schedule_rank.py","--new")
    step("interface_effects.py")
    step("orthogonal.py")
    step("adjacent.py")
    step("menu_bounds.py","--build")
    step("capacity.py")
    step("alarm_volume.py","--write")
    step("capacity_policy.py")
    step("reader_transfer.py","--earlier")
    step("reader_transfer.py")
    step("representatives.py","--earlier")
    step("representatives.py","--additional")
    step("mono_slots.py","--earlier")
    step("mono_slots.py","--additional")
    step("consensus.py","--earlier")
    step("consensus.py","--additional")
    step("display_adjustment.py","--earlier")
    step("paired_estimate.py","--earlier")
    step("display_adjustment.py","--additional")
    step("paired_estimate.py","--additional")
    step("review_sets.py")
    step("node","audit.test.cjs","--lists")
    step("test_review_sets.py")
    step("evidence_audit.py","--build")
    step("node","audit.test.cjs","--evidence")
    step("review_overlap.py")
    step("node","chronology.test.cjs","--union")
    step("union_ratings.py","--check")
    step("policy_bounds.py","--earlier")
    step("policy_bounds.py","--additional")
    step("complete_audit.py")
    step("node","chronology.test.cjs","--complete")
    step("complete_ratings.py","--additional","--check")
    step("independent_review.py","--offline")
    step("frame_limits.py","--build")
    step("node","chronology.test.cjs","--independent")
    step("independent_ratings.py","--check")
    step("blind_monitor.py","--offline")
    step("blind_errors.py","--check")
    step("relevance_paths.py","--offline")
    step("occurrence_audit.py","--offline")
    step("node","relevance.test.cjs")
    step("relevance_ratings.py","--inputs")
    step("relevance_scores.py","--offline")
    step("relevance_ratings.py","--check")
    step("action_analysis.py","--plan")
    step("action_analysis.py","--build")
    step("limit_analysis.py")
    step("rule_analysis.py")
    step("prior_analysis.py")
    step("visibility_analysis.py")
    step("completed_analysis.py","--bounds")
    step("completed_analysis.py")
    step("structure_analysis.py")
    step("matched_chat_analysis.py")
    step("next_request.py")
    step("check_coupling.py")
    step("unsupported_agreement.py")
    step("alarm_error.py","--earlier")
    step("alarm_error.py","--additional")
    step("identical_inputs.py","--earlier")
    step("identical_inputs.py","--additional")
    step("restore_analysis.py")
    step("state_analysis.py")
    step("absence_scores.py")
    step("check_absence.py")
    step("offers.py","--offline")
    step("offer_loss.py")
    step("shape_controls.py")
    step("linkage_analysis.py")
    step("key_coverage.py")
    step("alternate_link.py")
    step("observability.py")
    step("denial_audit.py")
    step("workload.py")
    step("test_word_evidence.py")
    step("test_extensions.py")
    step("test_followups.py")
    step("test_study.py")
    print("Rebuilt and tested saved results without network access or human judgments.",flush=True)


if __name__=="__main__":
    if Path.cwd()!=Path(__file__).resolve().parent:
        raise SystemExit("Run from the checkout root.")
    flags=sys.argv[1:]
    if flags!=["--records"]:
        verify()
    if flags==["--workstation"]:
        workstation()
    elif flags==["--larger"]:
        step("larger.py")
        step("analysis03.py")
        step("constraint.py")
        step("constraint_analysis.py")
        step("govern.py","--compute")
        step("govern_analysis.py")
        step("evidence_budgets.py")
        step("string_modes.py","--compute")
        step("string_analysis.py")
    elif flags==["--binding"]:
        step("binding.py","--plan")
        step("binding.py","--compute")
        step("binding_analysis.py")
    elif flags==["--screen-forms"]:
        step("shared_screen.py","--plan")
        step("screen_agreement.py","--earlier")
        for model in ("q7","m7"):
            step("shared_screen.py",model)
    elif flags==["--screen-third"]:
        step("shared_screen.py","--third")
    elif flags==["--position-codes"]:
        step("position_codes.py","--plan")
        step("position_code_analysis.py","--earlier")
        step("position_codes.py","--compute")
        step("position_code_analysis.py")
    elif flags==["--missing-turns"]:
        step("notice_snapshot.py","--review")
        step("missing_turns.py","--plan")
        step("missing_analysis.py","--check-inputs")
        step("missing_turns.py","--compute")
        step("notice_snapshot.py","--review")
        step("missing_analysis.py")
    elif flags==["--proposal-screen"]:
        step("notice_snapshot.py","--review")
        step("proposal_screen.py","--plan")
        step("proposal_analysis.py","--earlier")
        step("proposal_screen.py","--compute")
        step("notice_snapshot.py","--review")
        step("proposal_analysis.py")
    elif flags==["--cue-visibility"]:
        step("cue_visibility.py","--plan")
        step("cue_analysis.py","--earlier")
        step("cue_visibility.py","--compute")
        step("cue_analysis.py")
    elif flags==["--forms"]:
        step("response_shapes.py","--plan")
        step("response_shapes.py","--compute")
        step("form_analysis.py")
    elif flags==["--one-word"]:
        step("one_word.py","--plan")
        step("one_word.py","--acquire")
        step("one_word.py","--offline")
    elif flags==["--script-retrieval"]:
        step("script_query.py","--compute")
        step("query_analysis.py")
    elif flags==["--list-scan"]:
        step("list_changes.py","--acquire")
        step("list_counts.py")
        step("list_scoring.py","--verify-source")
    elif flags==["--list-readers"]:
        step("list_scoring.py","--compute")
        step("list_readers.py")
    elif flags==["--correction-words"]:
        step("correction_words.py","--plan")
        step("correction_words.py","--compute")
        step("request_analysis.py")
    elif flags==["--word-evidence"]:
        step("word_evidence.py","--plan")
        step("word_evidence.py","--compute")
        step("word_analysis.py")
    elif flags==["--late"]:
        late_workstation()
    elif flags==["--seven"]:
        step("small_sources.py","--check")
        for m in ("q1","phi"):
            step("small_transfer.py",m)
        step("small_transfer.py","--analyze")
        step("check_pairing.py","--new")
        step("schedule_rank.py","--new")
    elif flags==["--review-readers"]:
        step("review_readers.py","--plan")
        step("reader_transfer.py","--earlier")
        for block in range(1,6):
            for model in ("q7","m7"):
                step("review_readers.py",model,str(block))
        step("reader_transfer.py")
    elif flags==["--matched-chat"]:
        step("matched_chat.py","--plan")
        step("matched_chat.py","--compute")
        step("matched_chat_analysis.py")
        step("check_coupling.py")
        step("unsupported_agreement.py")
    elif flags==["--completed"]:
        completed_verdicts()
    elif flags==["--transitions"]:
        step("transition_sources.py","--check")
        step("transition_analysis.py","--original")
        for model in ("q1","phi"):
            step("transition_score.py",model)
        step("transition_analysis.py")
    elif flags==["--monitor-states"]:
        step("monitor_states.py","--plan")
        step("state_analysis.py","--earlier")
        for model in ("q1","phi"):
            step("monitor_states.py",model)
        step("state_analysis.py")
    elif flags==["--sequence-reader"]:
        step("independent_review.py","--prepare")
        step("blind_monitor.py","--offline")
        step("relevance_paths.py","--offline")
        step("relevance_ratings.py","--inputs")
        step("relevance_scores.py","--inputs")
        step("relevance_scores.py","--compute")
        step("relevance_scores.py","--offline")
        step("relevance_ratings.py","--check")
    elif flags==["--action-order"]:
        step("action_order.py","--inputs")
        step("action_order.py","--verify-inputs")
        step("action_analysis.py","--plan")
        for model in ("q1","phi","q7","m7"):
            step("action_order.py",model)
        step("action_analysis.py","--build")
        step("action_analysis.py","--check")
    elif flags==["--restore-latest"]:
        step("restore_latest.py","--plan")
        step("restore_analysis.py","--earlier")
        for model in ("q1","phi","q7","m7"):
            step("restore_latest.py",model)
        step("restore_analysis.py")
    elif flags==["--positions"]:
        step("all_positions.py","--plan")
        step("position_ranks.py","--earlier")
        step("citation_selection.py","--earlier")
        for model in ("q1","phi","q7","m7"):
            step("all_positions.py",model)
        step("position_analysis.py")
        step("position_ranks.py")
        step("citation_selection.py")
    elif flags==["--selections"]:
        step("fidelity.py","--validate")
        for model in ("q1","phi","q7","m7"):
            step("fidelity.py",model)
        step("fidelity_analysis.py")
    elif flags==["--records"]:
        records()
    elif flags==["--offline"]:
        offline()
    else:
        raise SystemExit("Choose --workstation, --late, --larger, --binding, --forms, --word-evidence, --position-codes, --missing-turns, --screen-forms, --screen-third, --proposal-screen, --cue-visibility, --script-retrieval, --one-word, --list-scan, --list-readers, --correction-words, --completed, --seven, --matched-chat, --review-readers, --monitor-states, --sequence-reader, --action-order, --restore-latest, --transitions, --positions, --selections, --records or --offline.")
