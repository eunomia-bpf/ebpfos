# BusyBox end-to-end measurement

**Canonical cohort:** 1,031 matching-image executed functions, 109,968 traced calls; Linux `f696333e3`, LLVM 18.1.3. [Function table](canonical-executed.tsv), [persistent inputs](canonical.json): `/workspaces/canonical/20261004-f696333e3/`. The original image and IR remain pinned there; each unified round records its actual guest and compiler inputs.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| slot | slot_argument_not_scalar (669); slot_result_not_u32_or_void (224); slot_native_argument_count (2); … | 896 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| codegen | <inline asm>:1:2: error: invalid register/token name (17); call_argument_limit (5); register_constraint_output:{rsp} (3); … | 32 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (1) | 1 |
| Pending guest | Compiler candidate; no guest outcome | 60 |

Compiler checkpoint `0bd89b747730`; raw `results/m2-unified-slot-form-20261005/i-scalar-slot/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-numeric-loops-20261005/p-loops/report`: compiler candidates 776 → 60 (gained 0, lost 716); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 896; roots pending comparison 0; raw `results/m2-unified-slot-form-20261005/i-scalar-slot/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-slot-form-20261005/i-scalar-slot/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-slot-form-20261005/i-scalar-slot/report/summary.json`, `results/m2-unified-slot-form-20261005/i-scalar-slot/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Running means real BTF-generated entries checked in the same form that is installed together through L1 direct calls and retained through the BusyBox output comparison. Exercised functions and compiled-call share accompany each round; synthetic entries and ftrace redirection remain diagnostics.

`record-unified-round.py` consumes one canonical outcome table and one composed four-vCPU KVM guest log. Its table ranks failures by the first end-to-end stage; full classes and per-function outcomes remain under the round's raw path. Each published round is archived in `docs/history/m2-busybox-unified-rounds.md`.

The retired census and separate route totals are [historical diagnostics](../../docs/history/m2-busybox-two-pipeline-20261005.md). The interrupted census has no complete set or admission result. `record-round.py` now writes legacy diagnostics only to history.

Works: `slot` ABI conversion failures retain their stage and group the C++ diagnostic codes across roots without discarding raw messages (20 host reporting tests). Raw `results/m2-unified-slot-form-20261005/report-tests.log`; host checks are not admissions.
Latest full recipe emits scalar context/u32 slot objects: 60 candidates / 896 slot / 42 entry / 32 codegen / one lower, on all 1,031 pinned roots. Producer `results/i-entry-bridge-20261005/scalar-slot/`; frozen inputs and comparison `results/m2-unified-slot-form-20261005/i-scalar-slot/`.
Entry-profile transition: prior 776 native-entry candidates → 60 scalar-slot candidates, zero gained / 716 lost. This changes the interface profile, not an isolated compiler-rule regression or an execution delta. Previous native-mode compiler counts remain historical diagnostics.
Largest first-failure classes: 669 pointer/non-scalar arguments, 224 results outside u32/void, two native argument counts and one BTF result type. The recorded recipe predates numeric loops and R's slot-specific export validator; emission is not validation or admission.
[Product Python findings](PRODUCT-PYTHON.md): initial and completed scalar-slot snapshots find 0/82 deleted paths present. Raw `results/m2-unified-slot-form-20261005/{python-start,i-scalar-slot/report/python}/`. Comparisons use recorded result tables only.
R stopped its incomplete native-loop prefix when slot form landed. P's repaired native-mode loop rerun remains in progress. Neither prefix is a completed guest measurement.
Next: measure R's complete slot-form recipe with its actual export validator, matching native-bridge Kbuild image and S's load/publish/BusyBox oracle. Wider/pointer entry contracts and typed fault service remain unresolved; no cohort guest command is configured. Arena compat provides isolation, not verification.
