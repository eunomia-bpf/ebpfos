# BusyBox end-to-end measurement

**Canonical cohort:** 1,006 executed functions /106,793 events; committed Linux `6531fb1b5`. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261006-6531fb1b5/` retains matching image/IR/map/ELF/BTF/config and lossless four-vCPU/2GiB trace. Previous cohorts are historical.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 21/1006**

Latest table: `20261006-6531fb1b5`, `db39f5fc3171`. Substituted 22; exercised 21; compiled calls 4805; fallbacks 0; divergence -1. Call share unmeasured. Workload oracle passed.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 768 | native_kfunc_permission 234; typed_container_offset 120 |
| codegen | 137 | call_argument_limit 38; <inline asm>:1:2: error: invalid register/token name 28 |
| entry | 64 | LLVM ERROR: publish_entry_nonstruct_pointer_result 26; native_btf_function_count_0 18 |
| extract | 11 | unavailable_native_import 11 |
| lower | 4 | invalid_no_cfi_record 3; LLVM ERROR: Broken module found, compilation aborted! 1 |
| workload | 1 | not_exercised 1 |

Emitted 790; stock admitted 22; BTF resolution failures 0; native permission rejections 234. Full diagnostics: `results/m2-unified-6531-follow-20261006.tar.gz` (report/summary.json). Admission-to-running gap 1.

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| kmem_cache_alloc_noprof | 11 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 7 | native_kfunc_permission |
| __alloc_frozen_pages_noprof | 5 | native_kfunc_permission |

Removed Python paths present: 0/82 (filesystem snapshot, not a use claim); `results/m2-unified-6531-follow-20261006.tar.gz` (report/python/restored.tsv).

Actual native variant: `/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`; source IR/cohort at the parent pin. Stock Linux7.1.8/LLVM18.1.3. Both production four-vCPU/2GiB KVMs exit0,F_GUEST_END;790 stock cases parsed,no console recovery. M2 replays R's completed evidence,with no additional guest.

Gap1 is uncalled tracefs_d_revalidate. Terminal-instruction groups119 describe the log ending,not a precise cause. Counters cover background/control too;call share unmeasured.

Previous992/c850/4b→current1,006/6531/db39:compiled768→790 (+22),admitted22→22,running21→21. Cohort/image/recipe changed together,no isolated pass credit. Shared979 names:compiled758→768,running21→21;215 first outcomes change.

Exact790 objects/entry-role reports and frozen C++ retained under `.build/m2-unified-6531/`;objects and raw archived/CRC-read,expanded copies retired. Snapshot helper now preserves the C++ role reports required for cold composition. Next:rerun after landings;U's native permission234 remains the largest cluster.

Arena compat isolates, not verifies. [Inputs/handoff](REPIN.md); [round history](../../docs/history/m2-busybox-unified-rounds.md).
Active committed-recipe rerun: C++8e9a023f/6531/same1,006 cohort;18 tools prepared,one reused M2 kernel directory. Scheduler freezes the cohort before preparation and records prepare/round/report phases. Raw `results/m2-unified-8e9a-20261006/`;new execution is unmeasured.
<!-- UNIFIED_ROUND_END -->
