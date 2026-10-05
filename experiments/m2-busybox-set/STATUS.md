# BusyBox end-to-end measurement

**Canonical cohort:** 1,031 matching-image executed functions, 109,968 traced calls; Linux `f696333e3`, LLVM 18.1.3. [Function table](canonical-executed.tsv), [persistent inputs](canonical.json): `/workspaces/canonical/20261004-f696333e3/`. The original image and IR remain pinned there; each unified round records its actual guest and compiler inputs.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | <inline asm>:1:2: error: invalid register/token name (38); call_argument_limit (29); native_entry_stack_arguments (23); … | 209 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (2) | 2 |
| Pending guest | Compiler candidate; no guest outcome | 778 |

Compiler checkpoint `3064b589e095`; raw `results/m2-unified-removal-followup-20261005/r-preserved/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-round-next-20261005/r-fentry/report`: compiler candidates 369 → 778 (gained 416, lost 7); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 542; roots pending comparison 0; raw `results/m2-unified-removal-followup-20261005/r-preserved/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-removal-followup-20261005/r-preserved/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-removal-followup-20261005/r-preserved/report/summary.json`, `results/m2-unified-removal-followup-20261005/r-preserved/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Running means real BTF-generated entries checked in the same form that is installed together through L1 direct calls and retained through the BusyBox output comparison. Exercised functions and compiled-call share accompany each round; synthetic entries and ftrace redirection remain diagnostics.

`record-unified-round.py` consumes one canonical outcome table and one composed four-vCPU KVM guest log. Its table ranks failures by the first end-to-end stage; full classes and per-function outcomes remain under the round's raw path. Each published round is archived in `docs/history/m2-busybox-unified-rounds.md`.

The retired census and separate route totals are [historical diagnostics](../../docs/history/m2-busybox-two-pipeline-20261005.md). The interrupted census has no complete set or admission result. `record-round.py` now writes legacy diagnostics only to history.

Works: native-entry backend ABI limits cluster separately from private call limits; raw signatures and every lost candidate remain visible (19 host reporting tests). Raw `results/m2-unified-removal-followup-20261005/report-tests.log`; host diagnostics are not admissions.
Latest complete combined compiler recipe is pinned to `20556063`: 778 candidates, +416 gained / seven lost versus 369; 209 codegen / 42 entry / two lower, zero link or final entry_abi failures. Producer `results/r-unified-preserved-20261005/`; frozen inputs and comparison `results/m2-unified-removal-followup-20261005/r-preserved/`. Later P/U landings are not included.
All seven losses expose unsupported native entries: six stack-argument ABIs and `timestamp_truncate`'s aggregate return. Full first-failure classes include 23 native-entry stack-argument and four aggregate-return failures. No admission or execution gain is assigned.
[Product Python findings](PRODUCT-PYTHON.md): after the coordinator's removal, both initial and completed-round snapshots find 0/82 deleted paths present. Raw `results/m2-unified-removal-followup-20261005/{python,r-preserved/report/python}/`. Comparisons use recorded tables only.
Other compiler arms remain in progress; their partial outputs do not replace this complete canonical table. Earlier arms and partial snapshots are archived in the round history above.
Next: consume the later P/U full reruns and measure the same accepted objects through the direct-entry KVM BusyBox oracle. The current recipe has no guest command; S's context/u32 slot still lacks arbitrary native signatures and full typed results, and the typed fault service is missing. See I's `COMPILER-PORT.md`. Arena compat provides isolation, not verification.
