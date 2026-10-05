# BusyBox end-to-end measurement

**Canonical cohort:** 1,031 matching-image executed functions, 109,968 traced calls; Linux `f696333e3`, LLVM 18.1.3. [Function table](canonical-executed.tsv), [persistent inputs](canonical.json): `/workspaces/canonical/20261004-f696333e3/`. The original image and IR remain pinned there; each unified round records its actual guest and compiler inputs.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (843) | 843 |
| entry | slot_argument_not_scalar (126); slot_result_not_u32_or_void (26); native_btf_function_count_0 (7); … | 168 |
| codegen | register_constraint_output:{rsp} (4); <inline asm>:1:2: error: invalid register/token name (3) | 7 |
| load | native_readonly_access (4); native_kfunc_permission (2); missing_extern_btf (1) | 7 |
| Pending substitution | Stock loaded; not yet substituted | 6 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 839 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |

Unavailable-import hubs can overlap and lie in transitive closures; full table `results/m2-unified-iterator-timestamp-20261005/report/import-hubs.tsv`.

Stock-load checkpoint `9c2be1e39124`; raw `results/m2-unified-iterator-timestamp-20261005/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Compared with `results/m2-unified-typed-measurement-20261005/report`: compiler candidates 13 → 13 (gained 0, lost 0); stock loads 6 → 6 (+0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 0; roots pending comparison 0; raw `results/m2-unified-iterator-timestamp-20261005/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-iterator-timestamp-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-iterator-timestamp-20261005/report/summary.json`, `results/m2-unified-iterator-timestamp-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Works: full iterator/timestamp rerun at `9c2be1e3`: 13 → 13 candidates, 6 → 6 stock loads; all first outcomes unchanged. The six await substitution. Complete-load deltas are now automatic; incomplete deltas stay unknown. All-table assertions and 24 report tests pass; raw `results/m2-unified-iterator-timestamp-20261005/`.

Next: measure later typed-export/atomic-authority landings with matching inputs, then compose through S's implemented BTF marshaller (`9f6d7363`). I's separate native typed-export lease proposal remains unfinished; compiler entries/result transport must match the implemented interface. No full-cohort composition is available. [Python findings](PRODUCT-PYTHON.md).
