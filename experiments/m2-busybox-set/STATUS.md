# BusyBox end-to-end measurement

**Canonical cohort:** 1,031 matching-image executed functions, 109,968 traced calls; Linux `f696333e3`, LLVM 18.1.3. [Function table](canonical-executed.tsv), [persistent inputs](canonical.json): `/workspaces/canonical/20261004-f696333e3/`. The original image and IR remain pinned there; each unified round records its actual guest and compiler inputs.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (843) | 843 |
| entry | slot_argument_not_scalar (126); slot_result_not_u32_or_void (26); native_btf_function_count_0 (7); … | 168 |
| codegen | register_constraint_output:{rsp} (4); <inline asm>:1:2: error: invalid register/token name (3) | 7 |
| Pending guest | Compiler candidate; no guest outcome | 13 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 839 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |

Unavailable-import hubs can overlap and lie in transitive closures; full table `results/m2-unified-btf-callback-20261005/p-loops/report/import-hubs.tsv`.

Compiler checkpoint `5d4bf5c6edb3`; raw `results/m2-unified-btf-callback-20261005/p-loops/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-btf-callback-20261005/report`: compiler candidates 13 → 13 (gained 0, lost 0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 0; roots pending comparison 0; raw `results/m2-unified-btf-callback-20261005/p-loops/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-btf-callback-20261005/p-loops/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-btf-callback-20261005/p-loops/report/summary.json`, `results/m2-unified-btf-callback-20261005/p-loops/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Works: full BTF/callback round `43b8d608` and paired P loop update `5d4bf5c6`: 13 → 13 candidates, zero gains/losses. P changes no first outcome; the earlier round moves `fpu_flush_thread` from lower to codegen. All-table assertions pass; raw `results/m2-unified-btf-callback-20261005/{comparison.log,p-loops/comparison.log}`. Recipe: loop pass at `5d4bf5c6`, other passes at `43b8d608`; explicit scalar slot mode.

Next: measure I's generalized typed-export build (`7e2fd63b`) when complete, then all accepted objects through its L1 binding in KVM. The lease API is pending; this recipe has no canonical guest command (raw `results/m2-unified-btf-callback-20261005/guest-unavailable.log`). [Python findings](PRODUCT-PYTHON.md).
