# BusyBox end-to-end measurement

**Canonical cohort:** 981 executed functions, 106,423 calls; Linux `39fdd90f8`, LLVM18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-39fdd90f8/` (image, optimized IR, full matching map, BTF, config, lossless trace, actual features/symbols/operation IDs). Native toolchain `1663a9f6`, private paholev1.31; BTF9,451 VARs/ten DATASECs. Previous cohorts archived by name.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 16/1009**

Latest table: `20261005-39fdd90f8`, `e89cec60`. Checkpoint; execution unmeasured. Latest completed details are in history.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 670 | native_kfunc_permission 311; other_verifier_or_interleaved 179 |
| codegen | 172 | <inline asm>:1:2: error: invalid register/token name 49; call_argument_limit 38 |
| entry | 68 | LLVM ERROR: publish_entry_nonstruct_pointer_result 26; native_btf_function_count_0 17 |
| resolve | 37 | extern_btf_type_mismatch 27; missing_extern_variable_btf 9 |
| extract | 11 | unavailable_native_import 11 |
| lower | 2 | opt: /workspaces/repository/.build/r-c775-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') 1; opt: /workspaces/repository/.build/r-c775-route/unified/units/units/11184.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') 1 |
| link | 1 | libbpf_call_relocation 1 |
| pending | 20 | substitute 19; build 1 |

Emitted 727; stock admitted 19; native permission rejections 311. Full diagnostics: `results/m2-repin-39fdd-20261005.tar.gz/projection/report/summary.json`.

Retained producer projection: 980/1009 rows; 29 excluded, 1 missing. No matching-source rebuild.

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 31 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 10 | native_kfunc_permission |
| __static_call_return | 5 | unavailable_native_import |

Removed Python paths present: 0/82 (filesystem snapshot, not a use claim); `results/m2-repin-39fdd-20261005.tar.gz/projection/report/python/restored.tsv`.

Arena compat isolates, not verifies. [Inputs/handoff](REPIN.md); [round history](../../docs/history/m2-busybox-unified-rounds.md).
<!-- UNIFIED_ROUND_END -->

Paired unchanged747-object four-vCPU control versus6d/I pin: compiled/admitted +0/+0;41 resolve/686 load/one link; nine first-diagnostic changes, identical admission names, missing fault0. No binding/execution; new-pin composed delta unmeasured. Full raw `results/m2-repin-39fdd-20261005.tar.gz/current/`.

Latest completed c775/e89 result:747 compiled/19 admitted and bound/17 exercised/16 clean running;3,881 calls,17 native fallbacks excluded, two uncalled excluded; stdout identical,divergence-1. New981 projection is not a matching-source rebuild. Archive repair changes compiled/admitted/running +0/+0/+0;53 tests pass.
