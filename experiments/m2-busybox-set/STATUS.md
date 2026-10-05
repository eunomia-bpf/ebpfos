# BusyBox end-to-end measurement

**Canonical cohort:** 994 executed functions, 107,116 calls; Linux `6dffecb30`, LLVM18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-6dffecb30-5f847271/` (image, optimized IR, full matching map, BTF, config, lossless trace, features/symbols/operation IDs). Native toolchain `c442667a` includes I `5f847271`; BTF9,451 VARs/ten DATASECs. Later kernel `39fdd90f` excluded. Previous cohorts archived.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 16/1009**

Latest table: `20261005-c775e673d`, `e89cec60`. Substituted 19; exercised 17; compiled calls 3881; divergence -1. Call share unmeasured. Workload oracle passed.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 660 | native_kfunc_permission 322; other_verifier_or_interleaved 182 |
| codegen | 178 | <inline asm>:1:2: error: invalid register/token name 53; call_argument_limit 39 |
| entry | 71 | LLVM ERROR: publish_entry_nonstruct_pointer_result 26; native_btf_function_count_0 18 |
| resolve | 67 | missing_extern_variable_btf 38; extern_btf_type_mismatch 29 |
| extract | 11 | unavailable_native_import 11 |
| workload | 3 | not_exercised 2; native_fallback 1 |
| lower | 2 | opt: /workspaces/repository/.build/r-c775-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') 1; opt: /workspaces/repository/.build/r-c775-route/unified/units/units/11184.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') 1 |
| link | 1 | libbpf_call_relocation 1 |

Emitted 747; stock admitted 19; native permission rejections 322. Full diagnostics: `results/m2-repin-global-vars-20261005.tar.gz/producer/report/summary.json`.

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 31 | native_kfunc_permission |
| jiffies | 18 | missing_extern_variable_btf |
| _raw_spin_lock_irqsave | 14 | native_kfunc_permission |

Removed Python paths present: 0/82 (filesystem snapshot, not a use claim); `results/m2-repin-global-vars-20261005.tar.gz/producer/report/python/restored.tsv`.

Arena compat isolates, not verifies. [Inputs/handoff](REPIN.md); [round history](../../docs/history/m2-busybox-unified-rounds.md).
<!-- UNIFIED_ROUND_END -->

New-pin unchanged747-object control: compiled/admitted +0/+0, resolution67→41, load660→686, link1; fault-missing0. No binding/execution here; composed delta unmeasured. Canonical projection: 992/1009 rows,736 emitted/19 admitted,17 excluded/two missing; not a matching-source build. Raw `results/m2-repin-global-vars-20261005.tar.gz/current/` and `/projection/`.
