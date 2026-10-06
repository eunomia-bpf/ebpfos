# BusyBox end-to-end measurement

**Canonical cohort:** 1,012 executed functions /107,384 events; committed Linux `2d3e88d9f`. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261006-2d3e88d9f/` retains matching image/IR/map/ELF/BTF/config and lossless four-vCPU/2GiB trace. Previous cohorts are historical; the latest completed execution below may use a previous cohort.

<!-- UNIFIED_ROUND_BEGIN -->
**Latest completed end-to-end running: 23/1,020 (previous e8e cohort)**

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

New canonical pin: `/workspaces/canonical/20261006-2d3e88d9f/`, committed kernel2d3e88d9f; 1,012 roots/107,384 events, zero unmatched/drop/overrun. Image/IR/map/ELF/BTF/config retained. All ten refreshed source files match the commit; no shared kernel edits used.

Unchanged e8e/5bc objects on the new minimal pin: 839 attempted/25 admitted/107 BTF-resolution/707 verifier loads; missing component_fault 0. Missing generated spin-lock wrappers 93+14; hrtimer_active now readonly-rejected. This diagnostic is not a matching build or composed run.

Raw pin/control: `results/m2-repin-2d3e88d-20261006.tar.gz`; all 839 cases parsed, QEMU0/F_GUEST_END, recovery[]. Twelve retained assets match the manifest; raw archive compared/read back. Reload now reads the exact ELF archive directly into guest staging; no extra expanded object copy.

Active matching round: frozen C++3206638d with U scalar-write contracts plus previous26 admitted-name hints, `results/m2-unified-2d3e88d-3206-20261006/`; interrupted processes preserved and restarted; bootstrap cut running, fresh baseline/composed count pending. Global queues/caps removed; only the shared Kbuild output is locked. [New lane handoff](REPIN.md).

Unserialized four-vCPU/3GiB KVM reload:839 unchanged objects/25 admitted/107 BTF/707 verifier failures, missing fault0; no first-outcome change. Raw active round `serialization-removal/reload.tar.gz`, compared/read back. Reporting58/preparation1 host tests pass; removed Python0/82. Latest composed839/26/23 on previous cohort unchanged; fresh baseline pending.
<!-- UNIFIED_ROUND_END -->
