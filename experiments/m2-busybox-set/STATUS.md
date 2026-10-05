# BusyBox end-to-end measurement

**Canonical cohort:** 1,031 matching-image executed functions, 109,968 traced calls; Linux `f696333e3`, LLVM 18.1.3. [Function table](canonical-executed.tsv), [persistent inputs](canonical.json): `/workspaces/canonical/20261004-f696333e3/`. The original image and IR remain pinned there; each unified round records its actual guest and compiler inputs.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | <inline asm>:1:2: error: invalid register/token name (38); call_argument_limit (30); native_entry_stack_arguments (23); … | 209 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (4) | 4 |
| Pending guest | Compiler candidate; no guest outcome | 776 |

Compiler checkpoint `249018edc513`; raw `results/m2-unified-numeric-loops-20261005/p-loops/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-loop-followup-20261005/i-combined/report`: compiler candidates 778 → 776 (gained 0, lost 2); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 3; roots pending comparison 0; raw `results/m2-unified-numeric-loops-20261005/p-loops/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-numeric-loops-20261005/p-loops/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-numeric-loops-20261005/p-loops/report/summary.json`, `results/m2-unified-numeric-loops-20261005/p-loops/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Running means real BTF-generated entries checked in the same form that is installed together through L1 direct calls and retained through the BusyBox output comparison. Exercised functions and compiled-call share accompany each round; synthetic entries and ftrace redirection remain diagnostics.

`record-unified-round.py` consumes one canonical outcome table and one composed four-vCPU KVM guest log. Its table ranks failures by the first end-to-end stage; full classes and per-function outcomes remain under the round's raw path. Each published round is archived in `docs/history/m2-busybox-unified-rounds.md`.

The retired census and separate route totals are [historical diagnostics](../../docs/history/m2-busybox-two-pipeline-20261005.md). The interrupted census has no complete set or admission result. `record-round.py` now writes legacy diagnostics only to history.

Works: comparisons label compiler candidates `pending_load`, distinct from recorded load failures; raw diagnostics and every loss stay visible (19 host reporting tests). Raw `results/m2-unified-numeric-loops-20261005/report-tests.log`; host checks are not admissions.
P's completed loop-enabled recipe covers all 1,031 pinned cut units: 778 → 776 candidates, zero gained / two lost; 209 codegen / 42 entry / four lower, zero link or final entry_abi failures. Producer `results/p-unified-loops-20261005/`; frozen recipe and comparison `results/m2-unified-numeric-loops-20261005/p-loops/`. Later fixes/landings are not included.
Lost `folio_batch_move_lru` and `folios_put_refs`: the numeric-loop pass leaves exit PHIs with missing predecessor entries. `vfs_parse_fs_param` changes from stack-limit to call-argument-limit failure. No admission or execution delta is assigned; the prior 778-candidate control remains in history.
[Product Python findings](PRODUCT-PYTHON.md): initial and completed P-round snapshots find 0/82 deleted paths present. Raw `results/m2-unified-numeric-loops-20261005/{python-start,p-loops/report/python}/`. Comparisons read recorded result tables only.
R's newer loop recipe and U's authority work remain incomplete; their partial outputs do not replace this completed paired measurement.
Next: measure the repaired loop/import recipes and the accepted objects through a direct-entry KVM BusyBox oracle. No cohort guest command is configured; scalar slot bridges are separate diagnostics, and arbitrary native ABIs/full results plus the typed fault service remain unresolved. Arena compat provides isolation, not verification.
