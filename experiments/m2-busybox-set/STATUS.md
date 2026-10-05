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

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| arch_bpf_timed_may_goto | 808 | unavailable_native_import |
| write_ibpb | 31 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |

Unavailable-import hubs can overlap and lie in transitive closures; full table `results/m2-unified-post-authority-20261005/report/import-hubs.tsv`.

Compiler checkpoint `1b27a3d00433`; raw `results/m2-unified-post-authority-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-validated-slot-20261005/current-slot/report`: compiler candidates 13 → 13 (gained 0, lost 0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 0; roots pending comparison 0; raw `results/m2-unified-post-authority-20261005/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-post-authority-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-post-authority-20261005/report/summary.json`, `results/m2-unified-post-authority-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Works: all 1,031 canonical outcomes are unchanged: 13 → 13 objects, zero gains/losses; the automated hub table is identical. 21 host reporting tests and full-table assertions pass. Raw `results/m2-unified-post-authority-20261005/{report-tests.log,comparison.log}`.

Next: rerun V `aa84791d`/P `d4f47877` with their actual pipeline integration, then measure matching native bridges plus all accepted functions in one KVM BusyBox oracle. I's separately selected PELT guest reports one running function and 44 ordinary compiled calls; the full canonical running count is still unknown. [Python findings](PRODUCT-PYTHON.md).
