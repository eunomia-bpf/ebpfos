# Nonnull call obligations, 2026-10-11

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Defer unknown LLVM nonzero proofs to L1; preserve BTF contracts and instructions; reject direct NULL early | Pending WK's next containing full run; 75 prior types-stage failures targeted | 8,192 separate native/eBPF KVM pairs, zero differences in all six observation words |

[Key CSV](NONNULL-CALL-PROOF-20261011.csv). Raw: `results/v-nonnull-call-proof-20261011/`, retained compressed as `results/v-nonnull-call-proof-20261011.tar.gz`.

WK `111520Z` reports 17,217 compiled / 2,962 own-body admitted / 2,734 closure-complete with predecessor plugins. The saved per-function table supplies all 75 candidate rows. `regsafe`, `regs_exact`, `init_scattered_cpuid_features` and `inat_get_avx_attribute` remain admitted. [is_x86_event](X86-EVENT-REGRESSION-20261011.md) remains open: its nullable pmu field has an actual NULL writer and lacks checked use-phase evidence. No new field/provenance contract is added.

Only two affected real caller/callee pairs were compiled: core `get_cpu_cap` → `init_scattered_cpuid_features` and `ZSTD_initStaticDCtx` → `ZSTD_initDCtx_internal`. Both reproduce the baseline types failure (−6) and reach candidate codegen (0), using the frozen WK stages with only the subprogram plugin changed. Four bodies were streamed out of prepared blob `074910297300064e6e2b0d23963bc107203dad6b0ebcd3653bea54d102208692`; canonical IR/BTF/images were used in place. These bodies were not loaded or executed. No whole-image batch or load loop was started.

The existing generic fixture's `MEMORY_CALL_VIEW_CONTROL` reloads one of two initialized private pointer slots and calls an independently verified writable 8-byte global. Its former LLVM gate refuses; L1 admits with 57 processed instructions. Separate four-CPU native/eBPF guests execute 8,192 matching cases. Ubuntu LLVM 18.1.3 emits BPF v3; native image SHA256 `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`, L1 c6e040983 image `5249affa16bb2b5be23864d6b51ab0e0a46ea502af1b1058550bf12f4bc42570`. The latter includes the existing ef7172974 NULL-and-nullable global-call correction. Verifier rules and budgets are unchanged by this compiler step.

Load-only controls reject literal/loaded NULL, a nullable global argument, a branch-specific nullable reload, scalar address, one-past bound and read-only write. The first pointer/NULL select instead fails at LLVM's pointer AND before the call; it is not nullable-call evidence. A privileged uninitialized-stack control admits under existing policy, emits identical baseline/candidate objects and never executes. Direct NULL still fails the compiler; its deliberately raw-llc control checks L1 rejection only.

Seven host contract controls and five deferred view controls pass with the final plugin, retaining LLVM instructions. Byte-rule compatibility passes 15 positive/29 excluded controls with its measured type plugin. Removing the redundant LLVM proof analysis produces complete ELF objects identical to the eight already measured objects and both scoped codegens. The two later nullable controls use the final plugin directly.

Retained attempts include a guessed encoded global name (successful load, zero eBPF executions), the negative controller's incorrect uninitialized-stack expectation (completed guest outputs recovered), missing BTF setup and a stale byte-rule type plugin. Corrected checks and exact commands are alongside the failures. Full-run admission credit remains pending WK.
