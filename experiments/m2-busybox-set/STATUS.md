# BusyBox end-to-end measurement

**Canonical cohort:** 1,020 executed functions / 108,149 events; committed Linux `e8e943776`. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261006-e8e943776/` retains matching image/IR/map/ELF/BTF/config and lossless four-vCPU/2GiB trace. Previous cohorts are historical.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 23/1,020**

Latest table: `20261006-e8e943776`, `5d58047e028a`. Substituted 24; exercised 23; compiled calls 5608; fallbacks 0; divergence -1. Call share unmeasured. Workload oracle passed.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 801 | native_kfunc_permission 286; scalar_dereference 95 |
| codegen | 115 | bpf_stack_limit 29; <inline asm>:1:2: error: invalid register/token name 28 |
| entry | 66 | LLVM ERROR: publish_entry_nonstruct_pointer_result 26; native_btf_function_count_0 18 |
| extract | 11 | unavailable_native_import 11 |
| lower | 3 | invalid_no_cfi_record 2; LLVM ERROR: Broken module found, compilation aborted! 1 |
| workload | 1 | not_exercised 1 |

Emitted 825; stock admitted 24; BTF resolution failures 0; native permission rejections 286. Full diagnostics: `results/m2-unified-e8e-5d580-20261006.tar.gz (report/summary.json)`. Admission-to-running gap 1.

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock_irqsave | 13 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 12 | native_kfunc_permission |
| __alloc_frozen_pages_noprof | 5 | native_kfunc_permission |

Removed Python paths present: 0/82 (filesystem snapshot, not a use claim); `results/m2-unified-e8e-5d580-20261006.tar.gz (report/python/restored.tsv)`.

Arena compat isolates, not verifies. [Inputs/handoff](REPIN.md); [round history](../../docs/history/m2-busybox-unified-rounds.md).

Actual image/ELF/BTF/config/checked map: `/workspaces/canonical/20261006-e8e943776/unified-5d58047e/`; source IR in parent pin. Stock Linux 7.1.8 / LLVM 18.1.3. Both four-vCPU/2GiB KVMs exit 0, F_GUEST_END; all 825 stock cases parsed, no console recovery.

Previous 1,006/6531/8e9 → current 1,020/e8e/5d: compiled 790→825 (+35), admitted 22→24 (+2), running 21→23 (+2). Cohort, kernel and recipe changed together; no isolated pass credit. Shared 982 roots: compiled 768→793, admitted 22→23, running 21→22.

Newly running arch_scale_freq_tick and hrtimer_active; gap 1 is uncalled tracefs_d_revalidate. BTF resolution 0, missing component_fault 0. Container 44; terminal store 91/atomic 56 are log endings, not precise causes. Counter scope includes background/control; call share unmeasured.

Exact 825 objects/entry reports/frozen C++ retained in `.build/m2-unified-e8e-5d580/`; raw archive compared and fully read back; temporary cut IR retired, source IR pinned on PVC. Next: rerun subsequent landings; native permission 286 is the largest precise load cluster.
<!-- UNIFIED_ROUND_END -->
