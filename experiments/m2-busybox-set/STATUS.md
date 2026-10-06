# BusyBox end-to-end measurement

**Canonical cohort:** 1,020 executed functions /108,149 events; committed Linux `e8e943776`. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261006-e8e943776/` retains matching image/IR/map/ELF/BTF/config and lossless four-vCPU/2GiB trace. Previous cohorts are historical; the latest completed execution below may use a previous cohort.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 21/1006**

Latest table: `20261006-6531fb1b5`, `8e9a023f1a1d`. Substituted 22; exercised 21; compiled calls 3378; fallbacks 0; divergence -1. Call share unmeasured. Workload oracle passed.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 768 | native_kfunc_permission 234; typed_container_offset 120 |
| codegen | 137 | call_argument_limit 39; <inline asm>:1:2: error: invalid register/token name 28 |
| entry | 64 | LLVM ERROR: publish_entry_nonstruct_pointer_result 26; native_btf_function_count_0 18 |
| extract | 11 | unavailable_native_import 11 |
| lower | 4 | invalid_no_cfi_record 3; LLVM ERROR: Broken module found, compilation aborted! 1 |
| workload | 1 | not_exercised 1 |

Emitted 790; stock admitted 22; BTF resolution failures 0; native permission rejections 234. Full diagnostics: `results/m2-unified-8e9a-20261006.tar.gz (report/summary.json)`. Admission-to-running gap 1.

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| kmem_cache_alloc_noprof | 11 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 7 | native_kfunc_permission |
| __alloc_frozen_pages_noprof | 5 | native_kfunc_permission |

Removed Python paths present: 0/82 (filesystem snapshot, not a use claim); `results/m2-unified-8e9a-20261006.tar.gz (report/python/restored.tsv)`.

Arena compat isolates, not verifies. [Inputs/handoff](REPIN.md); [round history](../../docs/history/m2-busybox-unified-rounds.md).

Actual image/ELF/BTF/config/checked map: `/workspaces/canonical/20261006-6531fb1b5/unified-8e9a023f/`; source IR/cohort in the parent pin. Stock Linux7.1.8/LLVM18.1.3. Both four-vCPU/2GiB KVMs exit0,F_GUEST_END;all790 cases parsed,no console recovery.

Same1,006/db39→8e9:compiled790→790,admitted22→22,running21→21 (+0/+0/+0);same compiled/admitted/running membership and first stages. Permission234→234,BTF resolution0→0. No count gain from the combined landings.

Gap1 is uncalled tracefs_d_revalidate. Counters include background/control;call share unmeasured. Terminal-instruction groups119 are log endings,not precise rejection causes. Exact objects/entry reports/frozen C++ retained under `.build/m2-unified-8e9a/`;raw/ELFs archived and read back;unused cut IR retired,source IR pinned on PVC.

Next:measure subsequent committed landings;native permission234 remains the largest precise load cluster.
New e8e pin published:1,020 roots/108,149 events,zero trace loss. Exact old790 objects reload22 admitted/105 BTF-resolution/663 verifier loads;fault missing0. Raw `results/m2-repin-e8e943-20261006.tar.gz`. Fresh matching5d58047e full round active;latest completed execution above is the previous1,006/6531 cohort.
<!-- UNIFIED_ROUND_END -->
