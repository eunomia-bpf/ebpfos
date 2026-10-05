# BusyBox end-to-end measurement

**Canonical cohort:** 992 executed functions, 106,797 calls; Linux `dc7d3232d`, LLVM18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-dc7d3232d/` (image, optimized IR, full matching map, BTF, config, lossless trace, actual features/symbols/operation IDs). Private committed0cb378f0 LLVM plugin and paholev1.31 encoder; BTF9,454 VARs/ten DATASECs. Later kerneldd9ff6c42 excluded; previous cohorts archived.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 16/994**

Latest table: `20261005-dc7d3232d`, `cabdff8f`. Checkpoint; execution unmeasured. Latest completed details are in history.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 722 | native_kfunc_permission 305; other_verifier_or_interleaved 184 |
| codegen | 158 | <inline asm>:1:2: error: invalid register/token name 54; call_argument_limit 38 |
| entry | 67 | LLVM ERROR: publish_entry_nonstruct_pointer_result 26; native_btf_function_count_0 16 |
| extract | 11 | unavailable_native_import 11 |
| resolve | 6 | missing_extern_variable_btf 5; missing_extern_function_btf 1 |
| lower | 2 | opt: /workspaces/repository/.build/r-6dff-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') 1; opt: /workspaces/repository/.build/r-6dff-route/unified/units/units/11184.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') 1 |
| link | 1 | libbpf_call_relocation 1 |
| pending | 25 | substitute 19; build 6 |

Emitted 748; stock admitted 19; native permission rejections 305. Full diagnostics: `results/m2-repin-dc7d-20261005.tar.gz/projection/report/summary.json`.

Retained producer projection: 986/994 rows; 8 excluded, 6 missing. No matching-source rebuild.

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 26 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 10 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 10 | native_kfunc_permission |

Removed Python paths present: 0/82 (filesystem snapshot, not a use claim); `results/m2-repin-dc7d-20261005.tar.gz/projection/report/python/restored.tsv`.

Arena compat isolates, not verifies. [Inputs/handoff](REPIN.md); [round history](../../docs/history/m2-busybox-unified-rounds.md).
<!-- UNIFIED_ROUND_END -->

Current751-object four-vCPU control versus R native image: compiled/admitted +0/+0, identical admission names; six→seven resolve/725→724 load/one link; missing fault0. No binding/execution; new-pin composed delta unmeasured. Full raw `results/m2-repin-dc7d-20261005.tar.gz/current/`.

Latest completed6d/cabd round:751 compiled/19 admitted and bound/17 exercised/16 clean running;3,818 calls,17 fallback calls and two uncalled bindings excluded; stdout identical,divergence-1. Versus prior c775:compiled+4/admitted0/running0, different cohort/recipe. Refresh repair alone +0/+0/+0;53 reporting tests pass.
