# BusyBox end-to-end measurement

**Canonical cohort:** 1,031 matching-image executed functions, 109,968 traced calls; Linux `f696333e3`, LLVM 18.1.3. [Function table](canonical-executed.tsv), [persistent inputs](canonical.json): `/workspaces/canonical/20261004-f696333e3/`. The original image and IR remain pinned there; each unified round records its actual guest and compiler inputs.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Host-open checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | <inline asm>:1:2: error: invalid register/token name (40); call_argument_limit (29); native_entry_stack_arguments (23); … | 205 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 40 |
| lower | opt: /workspaces/repository/.build/r-f696-route/unified/units/units/11112.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-f696-route/unified/units/units/11120.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| Pending guest | Compiler candidate; no guest outcome | 784 |

Host-open checkpoint `46662a6d0f20`; raw `results/m2-unified-export-open-20261005/r-current/report`. No completed KVM BusyBox oracle. Host open is not stock-verifier admission or execution.

Compared with `results/m2-unified-export-open-20261005/report`: compiler candidates 784 → 784 (gained 0, lost 0); host opens 784 → 784 (+0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 0; roots pending comparison 0; raw `results/m2-unified-export-open-20261005/r-current/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-export-open-20261005/r-current/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-export-open-20261005/r-current/report/summary.json`, `results/m2-unified-export-open-20261005/r-current/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Works: full typed-export pairs: `5ad7828e` keeps 784 compiled and moves host opens 0 → 784; R's `46662a6d` rebuild keeps 784 / 784 and changes no first outcomes. M2 audited the exact emitted objects with C libbpf. Stock admission and running remain unmeasured. Generic open-stage reporting, 28 tests and full-table assertions pass. Raw `results/m2-unified-export-open-20261005/`.

Next: load/publish these exact objects together through the unified typed direct-entry guest and run the BusyBox oracle when integration is available; then measure later P/V/compiler landings. Native-cut typed exports differ from the older authority-recut scalar diagnostic; 13 → 784 is not a paired gain. [Python findings](PRODUCT-PYTHON.md).
