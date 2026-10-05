# BusyBox end-to-end measurement

**Canonical cohort:** 1,031 matching-image executed functions, 109,968 traced calls; Linux `f696333e3`, LLVM 18.1.3. [Function table](canonical-executed.tsv), [persistent inputs](canonical.json): `/workspaces/canonical/20261004-f696333e3/`. The original image and IR remain pinned there; each unified round records its actual guest and compiler inputs.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (843) | 843 |
| entry | slot_argument_not_scalar (126); slot_result_not_u32_or_void (26); native_btf_function_count_0 (7); … | 168 |
| codegen | <inline asm>:1:2: error: invalid register/token name (3); register_constraint_output:{rsp} (3) | 6 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (1) | 1 |
| Pending guest | Compiler candidate; no guest outcome | 13 |

Compiler checkpoint `fc320532ced5`; raw `results/m2-unified-validated-slot-20261005/current-slot/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-validated-slot-20261005/r-slot/report`: compiler candidates 60 → 13 (gained 0, lost 47); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 844; roots pending comparison 0; raw `results/m2-unified-validated-slot-20261005/current-slot/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-validated-slot-20261005/current-slot/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-validated-slot-20261005/current-slot/report/summary.json`, `results/m2-unified-validated-slot-20261005/current-slot/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Running means real BTF-generated entries checked in the same form that is installed together through L1 direct calls and retained through the BusyBox output comparison. Exercised functions and compiled-call share accompany each round; synthetic entries and ftrace redirection remain diagnostics.

`record-unified-round.py` consumes one canonical outcome table and one composed four-vCPU KVM guest log. Its table ranks failures by the first end-to-end stage; full classes and per-function outcomes remain under the round's raw path. Each published round is archived in `docs/history/m2-busybox-unified-rounds.md`.

The retired census and separate route totals are [historical diagnostics](../../docs/history/m2-busybox-two-pipeline-20261005.md). The interrupted census has no complete set or admission result. `record-round.py` now writes legacy diagnostics only to history.

Works: the full canonical slot/authority table and hub join pass assertions. Compiler source `fc320532`: 60 → 13 candidates, zero gains / 47 losses (46 extraction, one `kernel_fpu_end` backend). Generated RAW_TRACEPOINT authority makes this a combined recipe change. Raw `results/m2-unified-validated-slot-20261005/current-slot/{comparison.log,first-unavailable-hubs.tsv}`.

| First unavailable callee | Roots blocked | Form class |
| --- | ---: | --- |
| arch_bpf_timed_may_goto | 808 | unavailable_native_import |
| write_ibpb | 31 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |

Next: rerun U `e56bbea8`/`de54d32a` and P `d3a07292`, then measure matching native-bridge image plus load/publish/BusyBox oracle. No canonical guest command is configured; wider/pointer contracts and typed fault service remain unresolved. [Python findings](PRODUCT-PYTHON.md).
