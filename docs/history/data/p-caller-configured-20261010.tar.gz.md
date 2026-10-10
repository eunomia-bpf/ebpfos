# p-caller-configured-20261010.tar.gz

Recorded 2026-10-10 from `results/p-caller-configured-20261010.tar.gz`. Run date 2026-10-10 (name); lane P; stored allocation 1,241,088 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/configured-machine-features.md](../../../docs/lessons/configured-machine-features.md):

> Caller-register analysis missed 11 configured `rep_stos_alternative` CALLs; configured-only analysis then lost an inactive `__clear_pages_unrolled` prototype proof.
> Retaining both proofs gives one lifted-body gain and no losses; BPF aggregate-return codegen remains open. The rule remains Design P1/P4.
> Evidence: `results/p-caller-configured-20261010.tar.gz`, nine host controls and 1,024 separate native/eBPF KVM pairs, zero differences.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-caller-configured-20261010/configured-host-final.log`: test_fixed_alternative_call_rebinds_only_a_configured_bare_call (__main__.ConfiguredCFG.test_fixed_alternative_call_rebinds_only_a_configured_bare_call) ... FAIL
- `p-caller-configured-20261010/configured-host-final.log`: test_replacement_call_has_its_own_incoming_register_state (__main__.ConfiguredCFG.test_replacement_call_has_its_own_incoming_register_state) ... FAIL
- `p-caller-configured-20261010/configured-host-final.log`: FAIL: test_fixed_alternative_call_rebinds_only_a_configured_bare_call (__main__.ConfiguredCFG.test_fixed_alternative_call_rebinds_only_a_configured_bare_call)
- `p-caller-configured-20261010/batch-host-final.log`: File "/workspaces/repository/tools/componentizer/plan/test_asm_file_batch.py", line 449, in test_sectioned_register_calls_and_unchanged_result_projection
- `p-caller-configured-20261010/batch-host-final.log`: AssertionError: 'asm sideeffect "661:' not found in '; ModuleID = \'/tmp/tmp99tjl91d/input.ll\'\nsource_filename = "/tmp/tmp99tjl91d/input.ll"\ntarget datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"\ntarget triple = "x86_64-pc-linux-gnu"\n\ndefine { i32, i64 } @caller0(i32 %value, i64 %stack) {\n  %1 = call i32 @plain_helper(i32 %value)\n  %2 = insertvalue { i32, i64 } poison, i32 %1, 0\n  %3 = insertvalue { i32, i64 } %2, i64 %stack, 1\n  ret { i32, i64 } %3\n}\n\ndefine { i32, i64 } @caller1(i32 %value, i64 %stack) {\n  %1 = call i32 @alternative_helper(i32 %value)\n  %2 = insertvalue
- `p-caller-configured-20261010/batch-host-final.log`: FAILED (failures=1)

The extract contains 5,519 observation/field/table rows from 18 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 108 regular files and read 76 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- p-caller-configured-20261010/caller-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-caller-configured-20261010/configured-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-caller-configured-20261010.tar.gz.001.csv](p-caller-configured-20261010.tar.gz.001.csv).
