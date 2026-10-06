#!/usr/bin/env python3
"""Host reporting regressions; these fixtures are not KVM execution evidence."""

from pathlib import Path
import base64
import gzip
import json
import runpy
import tempfile
import unittest
from unittest.mock import patch

REPORT = runpy.run_path(str(Path(__file__).with_name("record-unified-round.py")))
LOG = """smp: Brought up 1 node, 4 CPUs
UNIFIED_STOCK_LOADED symbol=running
UNIFIED_PUBLISHED symbol=running
COMPOSED_ENABLED symbol=running
COMPOSED_PROVIDER symbol=running compiled_calls=3 fallback=0 native_imports=0 provider=1 epoch=1
COMPOSED_REJECT symbol=load_failed rc=-13
COMPOSED_RESULT selected=2 substituted=1 exercised=1 compiled_calls=3 fallbacks=0 native_imports=0 trace_calls=10 first_divergence=-1
COMPOSED_GUEST_EXIT 0
"""


def row(name, stage="", failure=""):
    return {"function": name, "first_failure_stage": stage,
            "first_failure": failure}


class UnifiedReportTest(unittest.TestCase):
    def test_repin_updates_input_cohort_without_promoting_execution(self):
        publish = runpy.run_path(str(Path(__file__).with_name('repin-cohort.py')))['publish_status']
        with tempfile.TemporaryDirectory() as directory:
            lane = Path(directory)
            status = lane / 'STATUS.md'
            status.write_text('# Measurement\n\n**Canonical cohort:** old\n\n'
                              '**End-to-end running: 21/992**\n')
            publish(lane, {'count': 1006, 'trace_events': 106793,
                           'kernel_gitlink': '6531fb1b5a5d05af',
                           'image': '/workspaces/canonical/new/image.bzImage'})
            text = status.read_text()
            self.assertIn('1,006 executed functions /106,793 events', text)
            self.assertIn('`6531fb1b5`', text)
            self.assertIn('`/workspaces/canonical/new/`', text)
            self.assertIn('**End-to-end running: 21/992**', text)

    def test_prototype_mismatch_hubs_count_first_failure_roots(self):
        detail = ("libbpf: extern (func ksym) 'acpi_thermal_zone_device_hot': "
                  "func_proto [801] incompatible with vmlinux [15615]")
        rows = [dict(row(name, "resolve", "extern_btf_type_mismatch"), detail=detail)
                for name in ("caller_a", "caller_b", "caller_a")]
        rows.append(dict(row("earlier_failure", "codegen", "bpf_stack_limit"), detail=detail))
        self.assertEqual(REPORT["load_import_hubs"](rows), [
            {"callee": "acpi_thermal_zone_device_hot", "functions": 2,
             "failure": "extern_btf_type_mismatch"}])

    def test_same_kernel_and_size_cohorts_keep_separate_archives(self):
        archive = runpy.run_path(str(Path(__file__).with_name('repin-cohort.py')))['archive_previous']
        with tempfile.TemporaryDirectory() as directory:
            lane = Path(directory)
            for cohort in ('20261005-6dffecb30', '20261005-6dffecb30-5f847271'):
                previous = {'count': 994, 'kernel_gitlink': '6dffecb30', 'cohort': cohort}
                (lane / 'canonical.json').write_text(json.dumps(previous))
                (lane / 'canonical-executed.tsv').write_text(cohort)
                archive(lane, previous)
            for cohort in ('20261005-6dffecb30', '20261005-6dffecb30-5f847271'):
                saved = lane / 'cohorts' / ('994-' + cohort)
                self.assertEqual(json.loads((saved / 'canonical.json').read_text())['cohort'], cohort)
                self.assertEqual((saved / 'canonical-executed.tsv').read_text(), cohort)

    def test_completed_composition_keeps_stock_import_failure_hubs(self):
        rows = [row('running'),
                {**row('load_failed', 'load', 'native_kfunc_permission'),
                 'detail': 'calling kernel function _raw_spin_lock is not allowed'},
                {**row('unresolved', 'resolve', 'missing_extern_variable_btf'),
                 'detail': "libbpf: extern (var ksym) 'jiffies': not found in kernel or module BTFs"}]
        outcomes, summary = REPORT['summarize'](rows, [r['function'] for r in rows], LOG)
        self.assertEqual(summary['running'], 1)
        self.assertEqual(summary['import_hubs'], [
            {'callee': '_raw_spin_lock', 'functions': 1, 'failure': 'native_kfunc_permission'},
            {'callee': 'jiffies', 'functions': 1, 'failure': 'missing_extern_variable_btf'}])
        self.assertEqual(outcomes[1]['detail'], rows[1]['detail'])

    def test_published_checkpoint_preserves_completed_execution_headline(self):
        _, summary = REPORT["checkpoint"]([], ["new_root"])
        summary.update(canonical_cohort="new-pin", first_stage_counts={"pending_build": 1})
        for headline in ("**End-to-end running: 18/991**",
                         "**Latest completed end-to-end running: 23/1,020 (previous e8e cohort)**"):
            with self.subTest(headline=headline):
                existing = "# Measurement\n\nCanonical new-pin\n\n<!-- UNIFIED_ROUND_BEGIN -->\n" \
                           + headline + "\n<!-- UNIFIED_ROUND_END -->\nOld details\n"
                text = REPORT["status_text"](summary, "snapshot", "raw", existing)
                self.assertIn(headline, text)
                self.assertIn("Checkpoint; execution unmeasured", text)
                self.assertIn("Latest table: `new-pin`", text)
                self.assertNotIn("Old details", text)

    def test_published_status_keeps_all_stages_under_forty_lines(self):
        _, summary = REPORT["summarize"]([row("running"), row("load_failed")],
                                        ["running", "load_failed"], LOG)
        summary.update(canonical_cohort="pin", compiler_emitted=2, stock_loaded=1,
                       first_stage_counts={stage: 1 for stage in REPORT["STAGES"]},
                       import_hubs=[{"callee": f"callee{i}", "functions": 5,
                                     "failure": "unavailable_native_import"} for i in range(20)],
                       python_restoration={"present": 0, "removed_python_paths": 82})
        summary['build_projection'] = {'selected_rows': 1, 'input_rows': 2,
                                       'excluded_functions': ['old_root'],
                                       'missing_functions': ['new_root']}
        summary["first_stage_counts"].update({"pending_build": 1, "pending_open": 2,
                                             "pending_load": 3, "pending_substitute": 4})
        existing = "# Measurement\n\nCanonical pin\n\n<!-- UNIFIED_ROUND_BEGIN -->\nold\n<!-- UNIFIED_ROUND_END -->\n"
        text = REPORT["status_text"](summary, "snapshot", "raw", existing)
        self.assertLessEqual(len(text.splitlines()), 40)
        for stage in REPORT["STAGES"]:
            self.assertIn(f"| {stage} | 1 |", text)
        self.assertIn("| pending | 10 |", text)
        self.assertIn("Emitted 2; stock admitted 1", text)
        self.assertIn("No matching-source rebuild", text)
        self.assertIn("callee0", text)
        self.assertNotIn("callee19", text)

    def test_bound_but_uncalled_function_is_not_running(self):
        log = LOG.replace("compiled_calls=3", "compiled_calls=0").replace("exercised=1", "exercised=0")
        log = log.replace("symbol=running compiled_calls=0", "symbol=running compiled=0")
        outcomes, summary = REPORT["summarize"](
            [row("running"), row("load_failed")], ["running", "load_failed"], log)
        self.assertEqual(summary["substituted"], 1)
        self.assertEqual(summary["exercised"], 0)
        self.assertEqual(summary["running"], 0)
        self.assertEqual(outcomes[0]["first_failure"], "not_exercised")

    def test_completed_status_reports_zero_resolution_and_uncalled_gap(self):
        log = LOG.replace("compiled_calls=3", "compiled_calls=0").replace("exercised=1", "exercised=0")
        _, summary = REPORT["summarize"](
            [row("running"), row("load_failed")], ["running", "load_failed"], log)
        summary.update(canonical_cohort="pin", compiler_emitted=2, stock_loaded=1,
                       first_stage_counts={"load": 1, "workload": 1})
        text = REPORT["status_text"](summary, "snapshot", "raw", "# Measurement\n\n")
        self.assertIn("**End-to-end running: 0/2**", text)
        self.assertIn("BTF resolution failures 0", text)
        self.assertIn("Admission-to-running gap 1", text)
        self.assertIn("fallbacks 0", text)

    def test_native_binding_provider_counter_format(self):
        log = LOG.replace("symbol=running compiled_calls=3", "symbol=running compiled=3")
        _, summary = REPORT["summarize"](
            [row("running"), row("load_failed")], ["running", "load_failed"], log)
        self.assertEqual(summary["running"], 1)

    def test_stock_then_composed_join_preserves_observed_fallback(self):
        rows = [row("running"), row("load_failed")]
        names = ["running", "load_failed"]
        loads = [{"function": name, "accepted": "1", "failure": "", "detail": ""}
                 for name in names]
        checkpoint, _ = REPORT["stock_checkpoint"](rows, names, loads,
            "smp: Brought up 1 node, 4 CPUs\nF_GUEST_END\n")
        log = LOG.replace("fallback=0", "fallback=2").replace("fallbacks=0", "fallbacks=2")
        outcomes, summary = REPORT["summarize"](checkpoint, names, log)
        self.assertEqual(summary["running"], 0)
        self.assertEqual(outcomes[0]["first_failure_stage"], "workload")
        self.assertEqual(outcomes[0]["first_failure"], "native_fallback")

    def test_missing_optional_counters_are_unknown_not_zero(self):
        log = LOG.replace(" native_imports=0 trace_calls=10", "")
        _, summary = REPORT["summarize"]([row("running"), row("load_failed")],
                                        ["running", "load_failed"], log)
        self.assertIsNone(summary["trace_calls"])
        self.assertIsNone(summary["native_imports"])
        self.assertEqual(summary["compiled_calls"], 3)
        self.assertIn("executed-call share unmeasured",
                      REPORT["render"](summary, "fixture", "raw"))

    def test_composed_round_keeps_missing_call_denominator_unknown(self):
        names = ["running", "denied"]
        _, summary = REPORT["summarize"](
            [row("running"), row("denied", "load", "native_kfunc_permission")],
            names, LOG.replace("trace_calls=10", "trace_calls=0"))
        self.assertEqual(summary["running"], 1)
        self.assertEqual(summary["compiled_calls"], 3)
        self.assertEqual(summary["import_rejections"], 1)
        text = REPORT["render"](summary, "fixture", "raw")
        self.assertIn("executed-call share unmeasured (no trace denominator)", text)
        self.assertNotIn("compiled calls 3/0", text)
        _, traced = REPORT["summarize"](
            [row("running"), row("denied", "load", "native_kfunc_permission")], names, LOG)
        self.assertIn("compiled calls 3/10 (30.0000%)", REPORT["render"](traced, "fixture", "raw"))

    def test_frozen_manifest_keeps_the_source_cohort_when_another_pin_is_published(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("old", "new"):
                (root / (name + ".tsv")).write_text(
                    "function\tevents\tjoin\n" + name + "_root\t3\texact\n")
                (root / (name + ".json")).write_text(json.dumps({
                    "cohort": name, "functions": name + ".tsv",
                    "count": 1, "trace_events": 3}))
            old, old_names = REPORT["selection"](root / "old.json")
            _, new_names = REPORT["selection"](root / "new.json")
            self.assertEqual(old_names, ["old_root"])
            self.assertEqual(new_names, ["new_root"])
            outcomes, summary = REPORT["checkpoint"]([row("old_root")], old_names)
            self.assertEqual(summary["pending_build"], 0)
            self.assertEqual(outcomes[0]["pending_stage"], "load")
            self.assertEqual(old["cohort"], "old")
            self.assertIsNone(summary["running"])

    def test_guest_open_failure_is_a_terminal_open_stage_not_pending_load(self):
        build = [{"function": "missing_btf", "id": "1", "stage": "built", "reason": ""}]
        log = ("smp: Brought up 1 node, 4 CPUs\nF_CASE_BEGIN 1__unit__closure\n"
               "libbpf: BTF is required, but is missing or corrupted.\nOPEN_FAIL -2\n"
               "F_CASE_END 1__unit__closure\nF_GUEST_END\n")
        loads, pending = REPORT["stock_verdicts"](build, log)
        outcomes, summary = REPORT["stock_checkpoint"](
            REPORT["build_outcomes"](build), ["missing_btf"], loads, log)
        self.assertEqual(pending, [])
        self.assertEqual(outcomes[0]["first_failure_stage"], "open")
        self.assertEqual(outcomes[0]["first_failure"], "missing_object_btf")
        self.assertIn("BTF is required", outcomes[0]["detail"])
        self.assertEqual(summary["pending_guest"], 0)
        self.assertEqual(summary["compiler_emitted"], 1)
        self.assertEqual(summary["stock_loaded"], 0)
        self.assertIsNone(summary["running"])

    def test_retained_build_projection_does_not_credit_foreign_or_missing_roots(self):
        build = [{"function": "current", "id": "1", "stage": "built", "reason": ""},
                 {"function": "old_only", "id": "2", "stage": "built", "reason": ""}]
        selected, projection = REPORT["project_build"](build, ["current", "new_only"])
        loads, pending = REPORT["stock_verdicts"](selected,
            "F_CASE_BEGIN 1__unit__closure\nPROGRAM entry PASS fd=4\nLOAD_RESULT 0\n"
            "F_CASE_END 1__unit__closure\nF_CASE_BEGIN 2__unit__closure\n"
            "PROGRAM entry PASS fd=5\nLOAD_RESULT 0\nF_CASE_END 2__unit__closure\n")
        _, summary = REPORT["stock_checkpoint"](REPORT["build_outcomes"](selected),
            ["current", "new_only"], loads, "smp: Brought up 1 node, 4 CPUs\nF_GUEST_END\n")
        summary["build_projection"] = projection
        self.assertEqual(pending, [])
        self.assertEqual(summary["stock_loaded"], 1)
        self.assertEqual(summary["pending_build"], 1)
        self.assertEqual(projection["excluded_functions"], ["old_only"])
        self.assertEqual(projection["missing_functions"], ["new_only"])
        self.assertIsNone(summary["running"])
        self.assertIn("does not establish a fresh matching-image build",
                      REPORT["render"](summary, "test", "raw"))

    def test_stock_case_index_matches_interrupted_object_boundaries(self):
        decision = runpy.run_path(str(Path(__file__).parents[1] /
                                      "v-verifier/cut_decision_table.py"))
        log = ("noise F_CASE_BEGIN 1__unit__closure\nLOAD_RESULT -22\n"
               "libbpf: loading object from /objects/2__unit__closure.o\n"
               "PROGRAM entry PASS fd=4\nLOAD_RESULT 0\n"
               "printk F_CASE_END 2__unit__closure\n"
               "OBJECT /objects/3__unit__closure.o\nOPEN_FAIL -2\n")
        cases = REPORT["stock_cases"](log)
        for ident in ("1", "2", "3"):
            self.assertEqual(cases[ident], decision["case_text"](log, ident))

    def test_interrupted_console_frame_preserves_both_case_verdicts(self):
        def compressed(text):
            return base64.b64encode(gzip.compress(text.encode())).decode() + "\n"
        first = "OBJECT /objects/1__unit__closure.o\nPROGRAM entry PASS fd=3\nLOAD_RESULT 0\n"
        second = ("OBJECT /objects/2__unit__closure.o\n"
                  "libbpf: extern (func ksym) 'component_fault': not found in kernel or module BTFs\n"
                  "PROGRAM entry FAIL fd=-2\nLOAD_RESULT -22\n")
        wire = ("smp: Brought up 1 node, 4 CPUs\nF_CASE_BEGIN 1__unit__closure\n"
                "F_LOG_GZIP_BEGIN\n" + compressed(first) +
                "F_CASE_END 1__unit__closure\nF_CASE_BEGIN 2__unit__closure\nF_LOG_GZIP_BEGIN\n" +
                compressed(second) + "F_LOG_GZIP_END\nF_CASE_END 2__unit__closure\nF_GUEST_END\n")
        log, recovery = REPORT["decode_console"](wire)
        self.assertIn(first, log)
        self.assertIn(second, log)
        self.assertEqual(len(recovery), 1)
        self.assertTrue(recovery[0]["crc_checked"])
        build = [{"id": str(i), "function": name, "stage": "built", "reason": ""}
                 for i, name in ((1, "loaded"), (2, "failed"))]
        loads, pending = REPORT["stock_verdicts"](build, log)
        self.assertEqual(pending, [])
        outcomes, summary = REPORT["stock_checkpoint"](
            REPORT["build_outcomes"](build), ["loaded", "failed"], loads, log)
        self.assertEqual(summary["stock_loaded"], 1)
        self.assertEqual(outcomes[1]["first_failure_stage"], "resolve")
        self.assertEqual(outcomes[1]["detail"], second.splitlines()[1])
        self.assertIsNone(summary["running"])

    def test_corrupt_console_payload_does_not_create_a_load_verdict(self):
        wire = ("smp: Brought up 1 node, 4 CPUs\nF_CASE_BEGIN 1__unit__closure\n"
                "F_LOG_GZIP_BEGIN\nAAAA\nF_LOG_GZIP_END\n"
                "F_CASE_END 1__unit__closure\nF_GUEST_END\n")
        log, recovery = REPORT["decode_console"](wire)
        self.assertFalse(recovery[0]["crc_checked"])
        build = [{"id": "1", "function": "unknown", "stage": "built", "reason": ""}]
        loads, pending = REPORT["stock_verdicts"](build, log)
        self.assertEqual(loads, [])
        self.assertEqual(pending[0]["function"], "unknown")
        _, summary = REPORT["stock_checkpoint"](
            REPORT["build_outcomes"](build), ["unknown"], loads, log)
        self.assertEqual(summary["pending_guest"], 1)
        self.assertEqual(summary["clusters"], [])

    def test_rcu_printk_inside_payload_keeps_verdict_and_warning(self):
        original = "PROGRAM entry PASS fd=3\nLOAD_RESULT 0\n"
        encoded = base64.b64encode(gzip.compress(original.encode())).decode()
        wire = ("F_LOG_GZIP_BEGIN\n" + encoded[:13] +
                "rcu: INFO: rcu_sched detected stalls on CPUs/tasks:\n" +
                encoded[13:] + "\nF_LOG_GZIP_END\n")
        decoded, recovery = REPORT["decode_console"](wire)
        self.assertIn(original, decoded)
        self.assertIn("rcu_sched detected stalls", decoded)
        self.assertTrue(recovery[0]["crc_checked"])
        self.assertEqual(recovery[0]["errors"], [])

    def test_stock_parser_keeps_missing_program_and_duplicate_results_pending(self):
        for result in ("LOAD_RESULT 0\n", "PROGRAM entry PASS fd=3\nLOAD_RESULT 0\nLOAD_RESULT 0\n"):
            log = "F_CASE_BEGIN 1__unit__closure\n" + result + "F_CASE_END 1__unit__closure\n"
            loads, pending = REPORT["stock_verdicts"](
                [{"id": "1", "function": "unknown", "stage": "built"}], log)
            self.assertEqual(loads, [])
            self.assertEqual(len(pending), 1)

    def test_stock_parser_preserves_early_open_failure(self):
        log = ("F_CASE_BEGIN 1__unit__closure\nlibbpf: failed to find BTF for extern 'global': -2\n"
               "OPEN_FAIL -2\nLOAD_RESULT 1\nF_CASE_END 1__unit__closure\n")
        build = [{"id": "1", "function": "failed", "stage": "built", "reason": ""}]
        loads, pending = REPORT["stock_verdicts"](build, log)
        self.assertEqual(pending, [])
        outcomes, _ = REPORT["stock_checkpoint"](
            REPORT["build_outcomes"](build), ["failed"], loads, LOG + "F_GUEST_END\n")
        self.assertEqual(outcomes[0]["first_failure_stage"], "open")

    def test_kernel_btf_resolution_and_permission_are_separate_stages(self):
        rows = [row(name) for name in ("a", "b", "var", "mismatch", "denied", "loaded")]
        rows.append(row("compiler_failed", "entry", "unsupported"))
        diagnostics = {
            "a": "libbpf: extern (func ksym) 'component_fault': not found in kernel or module BTFs",
            "b": "libbpf: extern (func ksym) 'component_fault': not found in kernel or module BTFs",
            "var": "libbpf: extern (var ksym) '__per_cpu_offset': not found in kernel BTF",
            "mismatch": "libbpf: extern (var ksym) 'live_state': incompatible types",
            "denied": "calling kernel function effect_atomic is not allowed"}
        loads = [{"function": name, "accepted": "0", "failure": "loader_failure",
                  "detail": detail} for name, detail in diagnostics.items()]
        loads.append({"function": "loaded", "accepted": "1", "failure": ""})
        names = [r["function"] for r in rows]
        outcomes, summary = REPORT["stock_checkpoint"](rows, names, loads, LOG + "F_GUEST_END\n")
        self.assertEqual([r["first_failure_stage"] for r in outcomes],
                         ["resolve", "resolve", "resolve", "resolve", "load", "", "entry"])
        self.assertEqual(outcomes[0]["first_failure"], "missing_extern_function_btf")
        self.assertEqual(outcomes[2]["first_failure"], "missing_extern_variable_btf")
        self.assertEqual(outcomes[3]["first_failure"], "extern_btf_type_mismatch")
        self.assertEqual(outcomes[0]["detail"], diagnostics["a"])
        self.assertEqual(summary["import_hubs"][0],
                         {"callee": "component_fault", "functions": 2,
                          "failure": "missing_extern_function_btf"})
        self.assertEqual(summary["import_rejections"], 1)
        self.assertEqual(summary["stock_loaded"], 1)
        self.assertIsNone(summary["running"])
        previous, old_summary = REPORT["checkpoint"](rows, names)
        _, movement = REPORT["compare_rounds"](outcomes, summary, previous, old_summary)
        self.assertEqual(movement["compiler_candidates_after"], 6)
        self.assertEqual(movement["compiler_gained"], [])
        self.assertEqual(movement["compiler_lost"], [])
        self.assertIn("Native kfunc permission rejections: 1", REPORT["render"](summary, "test", "raw"))

    def test_missing_entry_btf_is_not_a_verifier_rejection(self):
        message = "libbpf: prog 'entry': failed to find kernel BTF type ID of target function"
        self.assertEqual(REPORT["load_failure"]("loader_failure", message),
                         ("resolve", "missing_entry_btf"))
        self.assertEqual(REPORT["load_failure"]("pointer_type", "R1 type=scalar expected=fp"),
                         ("load", "pointer_type"))

    def test_native_variable_hubs_and_call_relocation_precede_verification(self):
        message = "libbpf: prog 'ebpfos_program': failed to relocate calls: -4005"
        self.assertEqual(REPORT["load_failure"]("libbpf_load_or_diagnostic", message),
                         ("link", "libbpf_call_relocation"))
        rows = [{**row('a', 'resolve', 'missing_extern_variable_btf'),
                 'detail': "libbpf: extern (var ksym) 'live_state': not found in kernel BTF"}]
        self.assertEqual(REPORT["load_import_hubs"](rows),
                         [{'callee': 'live_state', 'functions': 1,
                           'failure': 'missing_extern_variable_btf'}])

    def test_runtime_call_link_failure_does_not_lose_emitted_object_credit(self):
        build = [{'function': name, 'stage': stage, 'reason': reason}
                 for name, stage, reason in [('one', 'built', ''), ('two', 'built', ''),
                                            ('failed', 'link', 'opt: invalid module')]]
        rows = REPORT['build_outcomes'](build)
        names = [r['function'] for r in rows]
        before, old_summary = REPORT['checkpoint'](rows, names)
        loads = [{'function': 'one', 'accepted': '1', 'failure': ''},
                 {'function': 'two', 'accepted': '0', 'failure': 'libbpf_load_or_diagnostic',
                  'detail': "libbpf: prog 'entry': failed to relocate calls: -4005"}]
        after, summary = REPORT['stock_checkpoint'](rows, names, loads, LOG + 'F_GUEST_END\n')
        _, movement = REPORT['compare_rounds'](after, summary, before, old_summary)
        self.assertEqual(summary['compiler_emitted'], 2)
        self.assertEqual(movement['compiler_candidates_after'], 2)
        self.assertEqual(movement['compiler_lost'], [])
        self.assertEqual(after[1]['first_failure_stage'], 'link')
        legacy = [{k: v for k, v in r.items() if k != 'compiler_emitted'} for r in after]
        _, movement = REPORT['compare_rounds'](after, summary, legacy, summary)
        self.assertEqual(movement['compiler_candidates_before'], 2)
        self.assertIsNone(summary['running'])

    def test_verifier_diagnostics_split_the_other_class_without_changing_stage(self):
        messages = {
            "kernel btf_id 33754 is not a function": "kernel_btf_id_not_function",
            "recursive call from () to ()": "recursive_bpf_call",
            "too many different kernel function calls": "kernel_call_limit",
            "18: (c3) r2 = atomic_fetch_add((u32 *)(r9 +52), r2)": "atomic_at_verifier_log_end",
            "38: (63) *(u32 *)(r7 +132) = r1": "store_at_verifier_log_end",
            "arg#0 reference type('UNKNOWN ') size cannot be determined: -22": "btf_argument_type_incomplete",
            "Global function entry() return value not void or scalar. Only those are supported.": "global_result_type_unsupported",
            "Arg#0 type STRUCT in entry() is not supported yet.": "global_argument_type_unsupported",
            "R3 type=scalar expected=fp": "scalar_for_pointer_argument",
            "R6 invalid mem access 'mem_or_null'": "nullable_pointer_access"}
        rows = [row(str(i)) for i in range(len(messages))]
        loads = [{"function": str(i), "accepted": "0", "failure": "other_verifier_or_interleaved",
                  "detail": message} for i, message in enumerate(messages)]
        outcomes, summary = REPORT["stock_checkpoint"](
            rows, [r["function"] for r in rows], loads, LOG + "F_GUEST_END\n")
        self.assertEqual([r["first_failure"] for r in outcomes], list(messages.values()))
        self.assertEqual([r["detail"] for r in outcomes], list(messages))
        self.assertEqual({r["first_failure_stage"] for r in outcomes}, {"load"})
        self.assertEqual(summary["stock_loaded"], 0)
        self.assertIsNone(summary["running"])
        self.assertEqual(REPORT["load_failure"]("other_verifier_or_interleaved", "unknown diagnostic"),
                         ("load", "other_verifier_or_interleaved"))

    def test_logged_write_endpoint_is_not_a_missing_program_exit(self):
        messages = {
            "12: (c3) r0 = atomic_cmpxchg((u32 *)(r6 +0), r0, r1)": "atomic_at_verifier_log_end",
            "12: (db) r2 = atomic_fetch_add((u64 *)(r6 +0), r2)": "atomic_at_verifier_log_end",
            "7: (73) *(u8 *)(r1 +0) = r2": "store_at_verifier_log_end",
            "7: (72) *(u8 *)(r1 +0) = 0": "store_at_verifier_log_end",
            "7: (79) r1 = *(u64 *)(r2 +0)": "instruction_at_verifier_log_end",
            "7: (95) exit": "instruction_at_verifier_log_end",
        }
        for message, expected in messages.items():
            with self.subTest(message=message):
                self.assertEqual(REPORT["load_failure"]("other_verifier_or_interleaved", message),
                                 ("load", expected))
        # A genuine control-flow diagnostic retains its explicit class.
        self.assertEqual(REPORT["load_failure"]("invalid_bpf_form",
                                              "last insn is not an exit or jmp"),
                         ("load", "invalid_bpf_form"))

    def test_host_open_stops_before_stock_load(self):
        rows = [row("opened"), row("rejected"), row("not_tested"),
                row("compiler_failed", "codegen", "bad_register")]
        opens = [{"function": "opened", "opened": "1", "failure": ""},
                 {"function": "rejected", "opened": "0",
                  "failure": "native_global_relocation", "detail": "libbpf: bad relocation"}]
        outcomes, summary = REPORT["open_checkpoint"](rows, [r["function"] for r in rows], opens)
        self.assertEqual(summary["host_opened"], 1)
        self.assertEqual(summary["pending_open"], 1)
        self.assertEqual(summary["pending_guest"], 1)
        self.assertEqual(outcomes[1]["first_failure_stage"], "open")
        self.assertEqual(outcomes[1]["detail"], opens[1]["detail"])
        self.assertEqual(outcomes[2]["pending_stage"], "open")
        self.assertIsNone(summary["running"])
        self.assertNotIn("stock_loaded", summary)
        rendered = REPORT["render"](summary, "test", "raw")
        self.assertIn("Host-open checkpoint only", rendered)
        self.assertIn("not stock-verifier admission or execution", rendered)
        self.assertIn("Pending host open", rendered)

    def test_complete_open_delta_keeps_compiler_and_execution_counts(self):
        rows = [row("one"), row("two")]
        names = [r["function"] for r in rows]
        before = [{"function": name, "opened": "0", "failure": "outside_text"}
                  for name in names]
        after = [dict(r, opened="1", failure="") for r in before]
        old, old_summary = REPORT["open_checkpoint"](rows, names, before)
        new, summary = REPORT["open_checkpoint"](rows, names, after)
        _, movement = REPORT["compare_rounds"](new, summary, old, old_summary)
        self.assertEqual(movement["compiler_candidates_before"], 2)
        self.assertEqual(movement["compiler_candidates_after"], 2)
        self.assertEqual(movement["host_opened_delta"], 2)
        self.assertIsNone(movement["stock_loaded_delta"])
        self.assertIsNone(movement["running_delta"])
        summary.update(movement=movement, previous_report="old")
        self.assertIn("host opens 0 → 2 (+2)", REPORT["render"](summary, "test", "raw"))

    def test_partial_open_count_is_not_a_complete_delta(self):
        rows = [row("one"), row("two")]
        names = [r["function"] for r in rows]
        opens = [{"function": "one", "opened": "1", "failure": ""}]
        old, old_summary = REPORT["open_checkpoint"](rows, names, opens)
        new, summary = REPORT["open_checkpoint"](rows, names, opens + [dict(opens[0], function="two")])
        _, movement = REPORT["compare_rounds"](new, summary, old, old_summary)
        self.assertIsNone(movement["host_opened_before"])
        self.assertIsNone(movement["host_opened_delta"])

    def test_host_open_rejects_noncanonical_or_failed_candidates(self):
        rows = [row("candidate"), row("failed", "entry", "unsupported")]
        good = {"function": "candidate", "opened": "1", "failure": ""}
        for opens in ([good, good], [dict(good, function="failed")],
                      [dict(good, function="foreign")], [dict(good, opened="unknown")],
                      [dict(good, opened="0")]):
            with self.assertRaises(ValueError):
                REPORT["open_checkpoint"](rows, ["candidate", "failed"], opens)

    def test_stock_admission_stops_at_pending_substitution(self):
        rows = [row("loaded"), row("rejected"), row("not_tested"),
                row("compiler_failed", "codegen", "bad_register")]
        loads = [{"function": "loaded", "accepted": "1", "failure": ""},
                 {"function": "rejected", "accepted": "0",
                  "failure": "readonly_memory", "detail": "R0 cannot write into rdonly_mem"}]
        outcomes, summary = REPORT["stock_checkpoint"](
            rows, [r["function"] for r in rows], loads, LOG + "F_GUEST_END\n")
        self.assertIsNone(summary["running"])
        self.assertEqual(summary["stock_loaded"], 1)
        self.assertEqual(summary["pending_guest"], 1)
        self.assertEqual(outcomes[0]["pending_stage"], "substitute")
        self.assertEqual(outcomes[1]["first_failure_stage"], "load")
        self.assertEqual(outcomes[1]["detail"], loads[1]["detail"])
        self.assertIn("Pending substitution", REPORT["render"](summary, "test", "raw"))
        self.assertIn("execution are unmeasured", REPORT["render"](summary, "test", "raw"))
        before, old_summary = REPORT["checkpoint"](rows, [r["function"] for r in rows])
        _, movement = REPORT["compare_rounds"](outcomes, summary, before, old_summary)
        self.assertEqual(movement["compiler_candidates_before"], 3)
        self.assertEqual(movement["compiler_candidates_after"], 3)
        self.assertIsNone(movement["running_delta"])
        self.assertIsNone(movement["stock_loaded_after"])
        self.assertIsNone(movement["stock_loaded_delta"])

    def test_complete_stock_delta_does_not_become_execution_delta(self):
        rows = [row("one"), row("two")]
        names = [r["function"] for r in rows]
        before = [{"function": "one", "accepted": "1", "failure": ""},
                  {"function": "two", "accepted": "0", "failure": "readonly_memory"}]
        after = [dict(r, accepted="1", failure="") for r in before]
        old, old_summary = REPORT["stock_checkpoint"](rows, names, before, LOG + "F_GUEST_END\n")
        new, summary = REPORT["stock_checkpoint"](rows, names, after, LOG + "F_GUEST_END\n")
        _, movement = REPORT["compare_rounds"](new, summary, old, old_summary)
        self.assertEqual(movement["stock_loaded_delta"], 1)
        self.assertIsNone(movement["running_delta"])
        summary.update(movement=movement, previous_report="old")
        text = REPORT["render"](summary, "test", "raw")
        self.assertIn("stock loads 1 → 2 (+1)", text)
        self.assertIn("End-to-end running: not yet measured", text)

    def test_native_control_cmp_status_never_establishes_compiled_execution(self):
        rows = [row("candidate")]
        loads = [{"function": "candidate", "accepted": "1", "failure": ""}]
        for status, label in ((0, "outputs matched"), (1, "outputs did not match")):
            with self.subTest(compare_exit=status):
                log = ("smp: Brought up 1 node, 4 CPUs\n"
                       f"UNIFIED_NATIVE_CONTROL before=0 after=0 equality={status} bound=0\n"
                       "F_GUEST_END\n")
                outcomes, summary = REPORT["stock_checkpoint"](
                    rows, ["candidate"], loads, log)
                self.assertEqual(summary["native_controls"], [{
                    "before_exit": 0, "after_exit": 0, "compare_exit": status, "bound": 0}])
                self.assertEqual(summary["stock_loaded"], 1)
                self.assertEqual(outcomes[0]["pending_stage"], "substitute")
                self.assertIsNone(summary["running"])
                text = REPORT["render"](summary, "test", "raw")
                self.assertIn(label, text)
                self.assertIn("no compiled execution count", text)

    def test_pipeline_boot_failure_keeps_load_and_execution_results_separate(self):
        outcomes, summary = REPORT["stock_checkpoint"](
            [row("loaded")], ["loaded"],
            [{"function": "loaded", "accepted": "1", "failure": ""}],
            "smp: Brought up 1 node, 4 CPUs\nF_GUEST_END\n")
        summary["pipeline_failure"] = {
            "scope": "prior-native-image", "stage": "guest_boot",
            "failure": "exit_before_guest_begin", "qemu_exit": 0,
            "evidence": "raw/failure.json"}
        text = REPORT["render"](summary, "test", "raw")
        self.assertIn("guest_boot/exit_before_guest_begin", text)
        self.assertIn("prior-native-image", text)
        self.assertIn("No function cause or composed execution count", text)
        self.assertEqual(outcomes[0]["pending_stage"], "substitute")
        self.assertEqual(summary["stock_loaded"], 1)
        self.assertIsNone(summary["running"])

    def test_stock_checkpoint_rejects_mixed_or_incomplete_evidence(self):
        rows = [row("candidate"), row("failed", "entry", "unsupported")]
        good = {"function": "candidate", "accepted": "1", "failure": ""}
        for loads in ([good, good], [dict(good, function="failed")],
                      [dict(good, accepted="unknown")]):
            with self.assertRaises(ValueError):
                REPORT["stock_checkpoint"](rows, ["candidate", "failed"],
                                           loads, LOG + "F_GUEST_END\n")
        with self.assertRaisesRegex(ValueError, "completed four-vCPU"):
            REPORT["stock_checkpoint"](rows, ["candidate", "failed"], [good], LOG)

    def test_only_installed_working_entries_count(self):
        log = LOG.replace("COMPOSED_ENABLED", "UNIFIED_STOCK_LOADED symbol=not_installed\nUNIFIED_PUBLISHED symbol=not_installed\nCOMPOSED_ENABLED")
        rows = [row("running"), row("code_failed", "codegen", "llvm_error"),
                row("load_failed"), row("not_installed")]
        outcomes, summary = REPORT["summarize"](rows, [r["function"] for r in rows], log)
        self.assertEqual(summary["running"], 1)
        self.assertEqual([r["first_failure_stage"] for r in outcomes],
                         ["", "codegen", "load", "substitute"])
        self.assertEqual(sum(c["functions"] for c in summary["clusters"]), 3)
        self.assertIn("End-to-end running: 1/4", REPORT["render"](summary, "test", "raw"))

    def test_census_table_cannot_become_headline(self):
        with self.assertRaisesRegex(ValueError, "legacy census"):
            REPORT["summarize"]([{"function": "running", "verified": "pass"}],
                                ["running"], LOG)
        old_log = "\n".join(line for line in LOG.splitlines() if not line.startswith("UNIFIED_"))
        _, summary = REPORT["summarize"]([row("running")], ["running"], old_log)
        self.assertEqual(summary["running"], 0)

    def test_fallback_or_output_failure_has_no_credit(self):
        for log in (LOG.replace("fallback=0", "fallback=1").replace("fallbacks=0", "fallbacks=1"),
                    LOG.replace("first_divergence=-1", "first_divergence=0")):
            _, summary = REPORT["summarize"]([row("running")], ["running"], log)
            self.assertEqual(summary["running"], 0)
            self.assertEqual(summary["clusters"][0]["stage"], "workload")

    def test_incomplete_cohort_or_guest_not_published(self):
        with self.assertRaisesRegex(ValueError, "canonical cohort"):
            REPORT["summarize"]([row("running")], ["running", "missing"], LOG)
        with self.assertRaisesRegex(ValueError, "no end-to-end"):
            REPORT["summarize"]([row("running")], ["running"], "smp: Brought up 1 node, 4 CPUs")

    def test_supporting_provider_does_not_inflate_cohort(self):
        log = LOG.replace("COMPOSED_RESULT", "COMPOSED_ENABLED symbol=dependency\nCOMPOSED_RESULT")
        log = log.replace("substituted=1", "substituted=2")
        _, summary = REPORT["summarize"]([row("running")], ["running"], log)
        self.assertEqual(summary["running"], 1)
        self.assertEqual(summary["guest_substituted"], 2)

    def test_split_enable_record_and_inconsistent_total(self):
        log = LOG.replace("COMPOSED_ENABLED symbol=running\n", "")
        _, summary = REPORT["summarize"]([row("running")], ["running"], log)
        self.assertEqual(summary["running"], 1)
        with self.assertRaisesRegex(ValueError, "provider list"):
            REPORT["summarize"]([row("running")], ["running"],
                                log.replace("substituted=1", "substituted=2"))

    def test_native_unified_build_table_and_unfinished_phase(self):
        rows = REPORT["build_outcomes"]([
            {"function": "running", "stage": "built", "reason": ""},
            {"function": "signature", "stage": "entry", "reason": "native_btf_function_count_0"}])
        _, summary = REPORT["summarize"](rows, ["running", "signature"], LOG)
        self.assertEqual(summary["running"], 1)
        self.assertEqual(summary["clusters"][0]["stage"], "entry")
        self.assertEqual(summary["clusters"][0]["failure"], "native_btf_function_count_0")
        with self.assertRaisesRegex(ValueError, "no final outcome"):
            REPORT["build_outcomes"]([{"function": "running", "stage": "prepared", "reason": ""}])

    def test_cpp_driver_failure_stages_and_reasons_survive(self):
        failures = [("entry", "native_btf_function_count_0"),
                    ("lower", "unmapped_x86_operation"),
                    ("codegen", "Cannot select"),
                    ("link", "native_symbol_missing")]
        rows = REPORT["build_outcomes"]([
            {"function": stage, "stage": stage, "reason": reason,
             "entry": "", "object": ""}
            for stage, reason in failures])
        _, summary = REPORT["summarize"](rows, [r["function"] for r in rows], LOG)
        self.assertEqual(summary["running"], 0)
        self.assertEqual([(c["stage"], c["failure"]) for c in summary["clusters"]],
                         failures)

    def test_rejection_after_stock_load_is_a_substitution_failure(self):
        for published, reason in ((False, "publication_reject"),
                                  (True, "installation_reject")):
            events = "UNIFIED_STOCK_LOADED symbol=load_failed\n"
            if published:
                events += "UNIFIED_PUBLISHED symbol=load_failed\n"
            log = LOG.replace("COMPOSED_REJECT", events + "COMPOSED_REJECT")
            outcomes, summary = REPORT["summarize"](
                [row("running"), row("load_failed")], ["running", "load_failed"], log)
            self.assertEqual(summary["running"], 1)
            self.assertEqual(outcomes[1]["first_failure_stage"], "substitute")
            self.assertEqual(outcomes[1]["first_failure"], reason)

    def test_runtime_slot_form_failures_keep_stage_and_group_diagnostic_codes(self):
        reasons = [
            "LLVM ERROR: scalar slot lowering: ____fput: slot_argument_not_scalar",
            "LLVM ERROR: scalar slot lowering: ___d_drop: slot_argument_not_scalar",
            "LLVM ERROR: scalar slot lowering: ktime_get: slot_result_not_u32_or_void"]
        rows = REPORT["build_outcomes"]([
            {"function": str(i), "stage": "slot", "reason": reason}
            for i, reason in enumerate(reasons)])
        outcomes, summary = REPORT["checkpoint"](rows, [r["function"] for r in rows])
        self.assertEqual([r["first_failure"] for r in outcomes], reasons)
        self.assertEqual(summary["clusters"], [
            {"stage": "slot", "failure": "slot_argument_not_scalar", "functions": 2},
            {"stage": "slot", "failure": "slot_result_not_u32_or_void", "functions": 1}])
        self.assertIn("| slot |", REPORT["render"](summary, "fixture", "raw"))
        self.assertEqual(REPORT["failure_class"]("entry", reasons[0]), "slot_argument_not_scalar")
        self.assertEqual(REPORT["failure_class"]("slot", "unexpected compiler failure"),
                         "unexpected compiler failure")
        self.assertIsNone(summary["running"])

    def test_final_native_abi_rejection_is_not_an_emitted_candidate(self):
        rows = REPORT["build_outcomes"]([
            {"function": "candidate", "stage": "built", "reason": ""},
            {"function": "changed_entry", "stage": "entry_abi",
             "reason": "native_parameter_type"}])
        names = [r["function"] for r in rows]
        outcomes, summary = REPORT["checkpoint"](rows, names)
        self.assertEqual(summary["pending_guest"], 1)
        self.assertEqual(summary["clusters"], [
            {"stage": "entry_abi", "failure": "native_parameter_type", "functions": 1}])
        self.assertIn("| entry_abi |", REPORT["render"](summary, "fixture", "raw"))
        before, old_summary = REPORT["checkpoint"]([row(name) for name in names], names)
        changes, movement = REPORT["compare_rounds"](outcomes, summary, before, old_summary)
        self.assertEqual(movement["compiler_lost"], ["changed_entry"])
        self.assertEqual(changes[0]["before_stage"], "pending_load")
        self.assertEqual(changes[0]["after_stage"], "entry_abi")
        self.assertIsNone(movement["running_delta"])

    def test_import_hubs_count_failed_canonical_roots_not_edges(self):
        outcomes, summary = REPORT["checkpoint"]([
            row("a", "extract", "unavailable_native_import"),
            row("b", "extract", "unavailable_native_import"), row("candidate")],
            ["a", "b", "candidate"])
        inventory = [{"id": str(i), "function": name} for i, name in
                     enumerate(["a", "b", "candidate", "other_cohort"])]
        bindings = [{"id": i, "callee": callee, "binding": binding}
                    for i, callee, binding in [
                        ("0", "hub", "unavailable_native_import"),
                        ("0", "hub", "unavailable_native_import"),
                        ("1", "hub", "unavailable_native_import"),
                        ("0", "second", "unavailable_native_import"),
                        ("1", "ignored", "compiled_denied_kfunc"),
                        ("2", "ignored", "unavailable_native_import"),
                        ("3", "ignored", "unavailable_native_import")]]
        summary["import_hubs"] = REPORT["import_hubs"](outcomes, inventory, bindings)
        self.assertEqual(summary["import_hubs"], [
            {"callee": "hub", "functions": 2, "failure": "unavailable_native_import"},
            {"callee": "second", "functions": 1, "failure": "unavailable_native_import"}])
        text = REPORT["render"](summary, "fixture", "raw")
        self.assertIn("| hub | 2 | unavailable_native_import |", text)
        self.assertIn("can overlap and lie in transitive closures", text)
        self.assertIsNone(summary["running"])

    def test_compiler_checkpoint_keeps_missing_and_built_roots_pending(self):
        outcomes, summary = REPORT["checkpoint"](
            [row("candidate"), row("failure", "entry", "native_argument_count")],
            ["candidate", "failure", "missing"])
        self.assertIsNone(summary["running"])
        self.assertEqual([r["pending_stage"] for r in outcomes], ["load", "", "build"])
        self.assertEqual((summary["pending_build"], summary["pending_guest"]), (1, 1))
        self.assertEqual(summary["clusters"], [
            {"stage": "entry", "failure": "native_argument_count", "functions": 1}])
        text = REPORT["render"](summary, "fixture", "raw")
        self.assertIn("End-to-end running: not yet measured", text)
        self.assertIn("No completed KVM BusyBox oracle", text)
        self.assertNotIn("Substituted", text)

    def test_checkpoint_rejects_duplicate_or_other_cohort_names(self):
        for rows in ([row("candidate"), row("candidate")], [row("other")]):
            with self.assertRaisesRegex(ValueError, "duplicate or noncanonical"):
                REPORT["checkpoint"](rows, ["candidate"])

    def test_observed_backend_diagnostics_cluster_without_losing_detail(self):
        reasons = [
            "error: couldn't allocate output register for constraint '{cx}' at line 5089044",
            "error: couldn't allocate output register for constraint '{cx}' at line 2158715819",
            "error: kernel-src/mm/mmap.c:852:10: in function __get_unmapped_area void (ptr): "
            "0x5ae3f89b36c0: i64 = GlobalAddress<ptr @mm_get_unmapped_area_vmflags> 0, "
            "kernel-src/mm/mmap.c:852:10 too many arguments",
            "error: kernel-src/fs/xattr.c:446:9: in function __vfs_getxattr void (ptr): "
            "0x5a507a04e8e0: i64 = GlobalAddress<ptr @pidfs_xattr_get> 0, "
            "kernel-src/fs/xattr.c:446:9 too many arguments",
            "#13 0x000057281d5e0d95 _start (/usr/lib/llvm-18/bin/llc+0x10d95)",
            "#13 0x000058a3bb29ad95 _start (/usr/lib/llvm-18/bin/llc+0x10d95)",
            "error: <unknown>:0:0: in function sched_balance_rq void (ptr): unsupported dynamic stack allocation",
            "error: <unknown>:0:0: in function shmem_symlink void (ptr, ptr, ptr, ptr, ptr): unsupported dynamic stack allocation",
        ]
        rows = [row(str(i), "codegen", reason) for i, reason in enumerate(reasons)]
        outcomes, summary = REPORT["checkpoint"](rows, [r["function"] for r in rows])
        self.assertEqual([r["first_failure"] for r in outcomes], reasons)
        self.assertEqual({c["failure"]: c["functions"] for c in summary["clusters"]},
                         {"register_constraint_output:{cx}": 2, "call_argument_limit": 2,
                          "llvm_stack_trace_tail": 2, "dynamic_stack_allocation": 2})
        self.assertIsNone(summary["running"])

    def test_lower_diagnostic_paths_cluster_without_changing_root_outcomes(self):
        reasons = [f"opt: /workspaces/repository/.build/run/units/{key}.bc: error: "
                   "Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3')"
                   for key in (11177, 11185, 3563)]
        rows = [row(str(i), "lower", reason) for i, reason in enumerate(reasons)]
        outcomes, summary = REPORT["checkpoint"](rows, [r["function"] for r in rows])
        self.assertEqual([r["first_failure"] for r in outcomes], reasons)
        self.assertEqual(summary["clusters"],
                         [{"stage": "lower", "failure": "invalid_no_cfi_record", "functions": 3}])

    def test_python_restoration_flag_does_not_assign_execution_or_product_use(self):
        _, summary = REPORT["checkpoint"]([row("candidate")], ["candidate"])
        summary["python_restoration"] = {"present": 82, "removed_python_paths": 82}
        text = REPORT["render"](summary, "fixture", "raw")
        self.assertIn("End-to-end running: not yet measured", text)
        self.assertIn("Python restoration flag", text)
        self.assertIn("Presence does not establish product use", text)
        with patch("subprocess.run", side_effect=OSError("report command unavailable")):
            summary["python_restoration"] = REPORT["python_snapshot"](Path("raw"))
        text = REPORT["render"](summary, "fixture", "raw")
        self.assertIn("Measurement retained", text)
        self.assertIsNone(summary["running"])

    def test_native_entry_backend_abi_limits_cluster_without_hiding_losses(self):
        reasons = [
            "error: <unknown>:0:0: in function ebpfos_function_entry i64 "
            "(ptr, i64, i64, i32, ptr, ptr): stack arguments are not supported",
            "error: <unknown>:0:0: in function ebpfos_function_entry i1 "
            "(ptr, i32, i64, i32, i32, i64): stack arguments are not supported",
            "error: kernel-src/fs/inode.c:2792:0: in function ebpfos_function_entry "
            "{ i64, i64 } (i64, i64, ptr): aggregate returns are not supported"]
        names = ["__get_user_pages", "__zone_watermark_ok", "timestamp_truncate"]
        outcomes, summary = REPORT["checkpoint"](
            [row(name, "codegen", reason) for name, reason in zip(names, reasons)], names)
        self.assertEqual([r["first_failure"] for r in outcomes], reasons)
        self.assertEqual({c["failure"]: c["functions"] for c in summary["clusters"]},
                         {"native_entry_stack_arguments": 2, "native_entry_aggregate_return": 1})
        before, old_summary = REPORT["checkpoint"]([row(name) for name in names], names)
        _, movement = REPORT["compare_rounds"](outcomes, summary, before, old_summary)
        self.assertEqual(movement["compiler_lost"], sorted(names))
        self.assertIsNone(movement["running_delta"])

    def test_stage_movement_does_not_turn_compiler_frontier_into_running_gain(self):
        before, old_summary = REPORT["checkpoint"]([
            row("void_root", "link", "LLVM ERROR: indirect fault entry must return integer status"),
            row("candidate")], ["void_root", "candidate"])
        after, summary = REPORT["checkpoint"]([
            row("void_root", "codegen", "LLVM ERROR: Not supported instr: <MCInst 26>"),
            row("candidate")], ["void_root", "candidate"])
        changes, movement = REPORT["compare_rounds"](after, summary, before, old_summary)
        self.assertEqual(movement["compiler_candidates_before"], 1)
        self.assertEqual(movement["compiler_candidates_after"], 1)
        self.assertIsNone(movement["running_delta"])
        self.assertEqual([(r["function"], r["before_stage"], r["after_stage"])
                          for r in changes], [("void_root", "link", "codegen")])
        summary.update(movement=movement, previous_report="previous")
        self.assertIn("compiler candidates 1 → 1", REPORT["render"](summary, "fixture", "raw"))
        self.assertIn("execution unmeasured", REPORT["render"](summary, "fixture", "raw"))

    def test_round_movement_keeps_partial_builds_unknown_and_cohorts_distinct(self):
        before, old_summary = REPORT["checkpoint"]([], ["candidate"])
        after, summary = REPORT["checkpoint"]([row("candidate")], ["candidate"])
        _, movement = REPORT["compare_rounds"](after, summary, before, old_summary)
        self.assertIsNone(movement["compiler_candidates_before"])
        self.assertEqual(movement["compiler_candidates_after"], 1)
        self.assertEqual(movement["changed_functions"], 0)
        self.assertEqual(movement["compared_functions"], 0)
        self.assertEqual(movement["pending_comparison"], 1)
        with self.assertRaisesRegex(ValueError, "same canonical cohort"):
            REPORT["compare_rounds"](after, summary, [row("previous_image_root")], old_summary)

    def test_pending_roots_do_not_inflate_first_failure_movement(self):
        names = ["known", "pending"]
        before, old_summary = REPORT["checkpoint"]([
            row("known", "link", "typed_fault"),
            row("pending", "codegen", "call_argument_limit")], names)
        after, summary = REPORT["checkpoint"]([row("known")], names)
        changes, movement = REPORT["compare_rounds"](after, summary, before, old_summary)
        self.assertEqual([r["function"] for r in changes], ["known"])
        self.assertEqual(movement["changed_functions"], 1)
        self.assertEqual(movement["compared_functions"], 1)
        self.assertEqual(movement["pending_comparison"], 1)
        self.assertIsNone(movement["compiler_gained"])
        self.assertIsNone(movement["running_delta"])

    def test_equal_candidate_totals_do_not_hide_a_lost_function(self):
        names = ["__hrtimer_setup", "uprobe_munmap"]
        before, old_summary = REPORT["checkpoint"]([
            row(names[0]), row(names[1], "codegen", "call_argument_limit")], names)
        after, summary = REPORT["checkpoint"]([
            row(names[0], "codegen", "LLVM ERROR: Not supported instr: <MCInst 26>"),
            row(names[1])], names)
        _, movement = REPORT["compare_rounds"](after, summary, before, old_summary)
        self.assertEqual(movement["compiler_candidates_before"], 1)
        self.assertEqual(movement["compiler_candidates_after"], 1)
        self.assertEqual(movement["compiler_gained"], [names[1]])
        self.assertEqual(movement["compiler_lost"], [names[0]])
        self.assertIsNone(movement["running_delta"])


if __name__ == "__main__":
    unittest.main()
