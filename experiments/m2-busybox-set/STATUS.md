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

Unavailable-import hubs can overlap and lie in transitive closures; full table `results/m2-unified-mc-round-20261005/report/import-hubs.tsv`.

Compiler checkpoint `b41c913a1cb7`; raw `results/m2-unified-mc-round-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-post-authority-20261005/report`: compiler candidates 13 → 13 (gained 0, lost 0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 0; roots pending comparison 0; raw `results/m2-unified-mc-round-20261005/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-mc-round-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-mc-round-20261005/report/summary.json`, `results/m2-unified-mc-round-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Works: all 1,031 canonical outcomes retain their previous stages: 13 → 13 objects, zero gains/losses; hub and import-authority counts are unchanged. Full-table assertions pass; raw `results/m2-unified-mc-round-20261005/comparison.log`.

Next: measure newer section/callback/CR3 and optional BTF recovery changes through R's pre-entry/report handoff (`f2e5abd4`), then compose all accepted slot objects in the matching KVM image. The native diagnostic default is explicitly overridden here; no canonical guest is configured. [Python findings](PRODUCT-PYTHON.md).
