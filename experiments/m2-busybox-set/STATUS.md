# BusyBox end-to-end measurement

**Canonical cohort:** 992 executed functions /106,859 events; committed Linux `c850dcfc0`, LLVM18.1.3. [Table](canonical-executed.tsv),[inputs](canonical.json): `/workspaces/canonical/20261006-c850dcfc0/` retains matching image/IR/map/ELF/BTF/config and lossless four-vCPU/2GiB trace. Current L1 fault/lease/context/two-register results. Previous1,017/981/1,008/990/999 cohorts are historical.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 21/992**

Latest table: `20261006-c850dcfc0`, `4b8b168ea50b`. Substituted 22; exercised 21; compiled calls 4973; fallbacks 0; divergence -1. Call share unmeasured. Workload oracle passed.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 746 | native permission256; container offset118; terminal instruction118; scalar dereference74 |
| codegen | 145 | <inline asm>:1:2: error: invalid register/token name 39; call_argument_limit 37 |
| entry | 65 | LLVM ERROR: publish_entry_nonstruct_pointer_result 26; native_btf_function_count_0 18 |
| extract | 11 | unavailable_native_import 11 |
| lower | 3 | invalid_no_cfi_record 3 |
| workload | 1 | not_exercised 1 |

Emitted 768; stock admitted 22; BTF resolution failures 0; native permission rejections 256. Full diagnostics: `results/m2-unified-c850-20261006/report/summary.json`. Admission-to-running gap 1.

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 25 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 11 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 8 | native_kfunc_permission |

Removed Python paths present: 0/82 (filesystem snapshot, not a use claim); `results/m2-unified-c850-20261006/report/python/restored.tsv`.

Arena compat isolates, not verifies. [Inputs/handoff](REPIN.md); [round history](../../docs/history/m2-busybox-unified-rounds.md).

Raw archive `results/m2-unified-c850-20261006.tar.gz` (report/ contains full diagnostics); actual native variant `/workspaces/canonical/20261006-c850dcfc0/unified-4b8b168e/`. Both locked four-vCPU/2GiB guests exit0;768 parsed cases,zero console recovery/missing fault. Uncalled `tracefs_d_revalidate` excluded.

Round4b8b168e:768 compiled/22 admitted/21 running; first fresh992 baseline. Previous990/R1b:764/23/21,nominal +4/-1/0 across different cohorts/images/recipes;no isolated gain claim. Paired same-object old control:763→763/22→22;composition unmeasured.

Next:freeze the latest landed kernel/compiler and repin;landings after4b8b168e/c850 are outside this measured round. Completed raw compressed,768 final objects retained as `.build/m2-unified-c850/unified/objects.tar.gz`;3.1GiB extracted bitcode retired. One owned Kbuild remains;link threads4 now default (initial LTO17 before fix).
<!-- UNIFIED_ROUND_END -->
