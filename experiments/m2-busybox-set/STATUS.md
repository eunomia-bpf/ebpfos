# BusyBox end-to-end measurement

**Canonical cohort:** 1,062 executed functions, 119,085 calls; Linux `dd9ff6c42`, LLVM18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-dd9ff-i-arrays/` (matching image/IR/map/BTF/config, lossless trace, actual features/symbols/operation IDs). Lane I's whole-link LLVM metadata and pahole v1.31 encoder complete assembly arrays: 9,517 VARs / ten DATASECs / zero overlaps; embedded BTF passes stock BTF_LOAD in four-vCPU KVM. Previous 1,027 cohort archived. Same 751-object control: 19 admitted, missing VAR four→three, resolve five→four; no new binding or composition. Table below is the preceding checkpoint; fresh matching-source execution remains unmeasured.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 16/994 (latest completed 6d/cabd cohort)**

Latest table: `20261005-dd9ff6c42-0865d17a`, `cabdff8f`. Checkpoint; execution unmeasured. Latest completed details are in history.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 725 | native_kfunc_permission 307; other_verifier_or_interleaved 142 |
| codegen | 160 | <inline asm>:1:2: error: invalid register/token name 54; call_argument_limit 39 |
| entry | 68 | LLVM ERROR: publish_entry_nonstruct_pointer_result 26; native_argument_count 16 |
| extract | 11 | unavailable_native_import 11 |
| resolve | 5 | missing_extern_variable_btf 4; missing_extern_function_btf 1 |
| lower | 2 | opt: /workspaces/repository/.build/r-6dff-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') 1; opt: /workspaces/repository/.build/r-6dff-route/unified/units/units/11184.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') 1 |
| link | 1 | libbpf_call_relocation 1 |
| pending | 55 | substitute 19; build 36 |

Emitted 750; stock admitted 19; native permission rejections 307. Full diagnostics: `results/m2-verifier-clusters-20261005.tar.gz/projection/report/summary.json`.

Retained producer projection: 991/994 rows; 3 excluded, 36 missing. No matching-source rebuild.

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 27 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 10 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 10 | native_kfunc_permission |

Removed Python paths present: 0/82 (filesystem snapshot, not a use claim); `results/m2-verifier-clusters-20261005.tar.gz/projection/report/python/restored.tsv`.

Arena compat isolates, not verifies. [Inputs/handoff](REPIN.md); [round history](../../docs/history/m2-busybox-unified-rounds.md).
<!-- UNIFIED_ROUND_END -->

Replayed latest four-vCPU load: 751 compiled / 19 admitted / five BTF-resolution / 726 verifier-load / one relocation. Invalid kernel BTF IDs 39, recursive calls 19, kernel-call limit five; other 206→143. Source load and stages unchanged. No new binding/execution; new-pin running remains unmeasured. Original raw `results/m2-repin-narrow-20261005.tar.gz/current/`.

Replayed completed 6d/cabd oracle: 751 compiled / 19 admitted and bound / 17 exercised / 16 clean running; 3,818 calls, 17 fallbacks and two uncalled bindings excluded; stdout identical, divergence -1. Reporting-only delta: compiled 0 / admitted 0 / clean running 0; 53 reporting tests pass. One active kernel build, all completed M2 evidence compressed; images/IR on PVC.
