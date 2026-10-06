# BusyBox end-to-end measurement

**Canonical cohort:** 1,020 executed functions / 108,149 events; committed Linux `e8e943776`. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261006-e8e943776/` retains matching image/IR/map/ELF/BTF/config and lossless four-vCPU/2GiB trace. Previous cohorts are historical.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 23/1,020**

Latest table: `20261006-e8e943776`, `5bc8fbaec711`. Substituted 26; exercised 23; compiled calls 5296; fallbacks 0; divergence -1. Call share unmeasured. Workload oracle passed.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 813 | native_kfunc_permission 293; scalar_dereference 97 |
| codegen | 101 | bpf_stack_limit 31; <inline asm>:1:2: error: invalid register/token name 28 |
| entry | 66 | LLVM ERROR: publish_entry_nonstruct_pointer_result 26; native_btf_function_count_0 18 |
| extract | 11 | unavailable_native_import 11 |
| lower | 3 | invalid_no_cfi_record 2; LLVM ERROR: Broken module found, compilation aborted! 1 |
| workload | 3 | not_exercised 3 |

Emitted 839; stock admitted 26; BTF resolution failures 0; native permission rejections 293. Full diagnostics: `results/m2-unified-e8e-5bc8-20261006.tar.gz (report/summary.json)`. Admission-to-running gap 3.

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock_irqsave | 13 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 12 | native_kfunc_permission |
| __alloc_frozen_pages_noprof | 5 | native_kfunc_permission |

Removed Python paths present: 0/82 (filesystem snapshot, not a use claim); `results/m2-unified-e8e-5bc8-20261006.tar.gz (report/python/restored.tsv)`.

Arena compat isolates, not verifies. [Inputs/handoff](REPIN.md); [round history](../../docs/history/m2-busybox-unified-rounds.md).

Actual image/ELF/BTF/config/checked map: `/workspaces/canonical/20261006-e8e943776/unified-5d58047e/`; source IR in parent pin. Stock Linux 7.1.8 / LLVM 18.1.3. Both four-vCPU/2GiB KVMs exit 0; all 839/26 cases parsed, no console recovery. Missing component_fault 0.

Same 1,020 cohort/image, 5d58047e→5bc8fbae: compiled 825→839 (+14), admitted 24→26 (+2), running 23→23 (0). Compiler and provider hints changed jointly; 51 first outcomes changed. Archive retention changes no code or counts.

New admissions/running: can_vma_merge_left/right. is_mergeable_anon_vma, kernfs_active and tracefs_d_revalidate were unexercised. Counter scope includes background/control; call share unmeasured. Container 44; terminal store 93/atomic 57 are log endings, not precise causes.

Exact 839 ELF files/entry reports/frozen C++/cut tables retained in `.build/m2-unified-e8e-5bc8/`; shared completed object archive fully CRC-read, no expanded object copies. Raw archive compared/read back. Next: subsequent landings; native permission 293 is the largest precise rejection cluster.
<!-- UNIFIED_ROUND_END -->
