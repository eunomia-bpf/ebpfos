# BPF-lowered IR was not a native differential oracle

Changing a module's target back to x86 after BPF-specific lowering does not recover the original Linux computation. Target-specific intrinsics can prevent compilation, and even compilable lowered code would test the translation against itself rather than an independent source implementation.

## What happened

The 2026-10-10 [3c3b569c regression record](https://github.com/eunomia-bpf/ebpfos/commit/3c3b569c) retains `host/native-lowered-object.log` in `results/v-wk-regressions-20261010.tar.gz`: the host retargeting diagnostic failed on `llvm.bpf.passthrough`. It executed no native case. The actual [differential control](../../experiments/v-verifier/REGRESSIONS-20261010.md), with [key CSV](../../experiments/v-verifier/REGRESSIONS-20261010.csv), instead compiles saved unmodified C control bitcode and boots native Linux separately. Its combined ABI/read repair matches 4,096 KVM pairs; no Linux closure execution is claimed. This lane did not rerun the diagnostic or control.

## Root cause

Target selection is only part of a module's meaning after lowering: the IR already contains BPF-specific operations. Inference: reusing the lowered artifact also risks a correlated oracle even if a later compiler accepts it; the observed failure itself establishes only that this host attempt did not compile.

## Options and trade-offs

Teaching x86 to interpret project-lowered BPF operations adds substantial effort and makes the comparison less independent. Removing unknown intrinsics guesses semantics. Retaining original source/control bitcode and building a separate native oracle costs a second build and guest but preserves the Linux behavior needed by [Design P4/Measurement](../../docs/design.md). Stock acceptance remains a separate BPF observation; the failed host attempt measures no runtime performance.

## Decision and rule location

[The V regression procedure](../../experiments/v-verifier/REGRESSIONS-20261010.md) uses unmodified native control input. [Design P4](../../docs/design.md) requires native Linux run separately; [AGENTS.md Execution evidence](../../AGENTS.md) prevents a failed host build from becoming execution evidence.

## Notice it early

Check whether the proposed oracle input precedes target-specific and project-specific lowering. Keep failed host attempts alongside the successful independent guest comparison, with separate compilation and execution verdicts.

## Related lessons

[Late builtin reads](late-builtin-address-reads.md), [two pipelines](two-pipelines.md), [workload oracle boundaries](workload-oracle-boundaries.md).
