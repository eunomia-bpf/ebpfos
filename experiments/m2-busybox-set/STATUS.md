# BusyBox end-to-end measurement

**Canonical cohort:** 1,009 executed functions, 107,020 calls; Linux `dd9ff6c42`, LLVM18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-dd9ff6c42/` (image, optimized IR, full matching map, BTF, config, lossless trace, actual features/symbols/operation IDs). Private LLVM plugin `0cb378f0` and pahole v1.31 encoder; BTF: 9,454 VARs, ten DATASECs. Later I scalar narrowing (`0865d17a`) excluded; previous 992 cohort archived.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 16/994 (latest completed 6d/cabd cohort)**

Latest table: `20261005-dd9ff6c42`, `cabdff8f`. Checkpoint; execution unmeasured. Latest completed details are in history.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 717 | native_kfunc_permission 301; other_verifier_or_interleaved 184 |
| codegen | 157 | <inline asm>:1:2: error: invalid register/token name 53; call_argument_limit 38 |
| entry | 67 | LLVM ERROR: publish_entry_nonstruct_pointer_result 26; native_btf_function_count_0 16 |
| extract | 11 | unavailable_native_import 11 |
| resolve | 6 | missing_extern_variable_btf 5; missing_extern_function_btf 1 |
| lower | 2 | opt: /workspaces/repository/.build/r-6dff-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') 1; opt: /workspaces/repository/.build/r-6dff-route/unified/units/units/11184.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') 1 |
| link | 1 | libbpf_call_relocation 1 |
| pending | 48 | substitute 19; build 29 |

Emitted 743; stock admitted 19; native permission rejections 301. Full diagnostics: `results/m2-repin-dd9ff-20261005.tar.gz/projection/report/summary.json`.

Retained producer projection: 980/994 rows; 14 excluded, 29 missing. No matching-source rebuild.

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 26 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 10 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 10 | native_kfunc_permission |

Removed Python paths present: 0/82 (filesystem snapshot, not a use claim); `results/m2-repin-dd9ff-20261005.tar.gz/projection/report/python/restored.tsv`.

Arena compat isolates, not verifies. [Inputs/handoff](REPIN.md); [round history](../../docs/history/m2-busybox-unified-rounds.md).
<!-- UNIFIED_ROUND_END -->

751-object four-vCPU control versus previous dc7: compiled 751→751, admitted 19→19; identical names, zero changed first outcomes; resolve 7 / load 724 / link 1. Missing fault: 0. Leading load classes: native permission 306, other 185, scalar dereference 76, container 44, KOperation permission 33. No binding/execution; composed delta on this pin unmeasured. Full raw `results/m2-repin-dd9ff-20261005.tar.gz/current/`.

Latest completed 6d/cabd round: 751 compiled / 19 admitted and bound / 17 exercised / 16 clean running; 3,818 calls, 17 fallback calls and two uncalled bindings excluded; stdout identical, divergence -1. This refresh changes compiled/admitted by 0/0 in the same-object control; latest completed running remains 16, running on this pin unknown. One active Kbuild variant; completed raw compressed; large image/IR on PVC.
