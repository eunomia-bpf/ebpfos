# A host control exited before receiving its required IR input

A built test executable can stop during argument validation without exercising the compiler property under study. Treating that exit as a lowering result confuses missing orchestration input with a product failure.

## What happened

On 2026-10-10 [f187c14e](https://github.com/eunomia-bpf/ebpfos/commit/f187c14e) records the U array-analysis removal initially invoking `test_percpu_arguments` without its required IR argument. It exited 2 before any checks. The corrected invocation passes the selected canonical functions explicitly. Both attempts remain in `results/u-percpu-retirement-20261010.tar.gz`; [the frozen U report](https://github.com/eunomia-bpf/ebpfos/blob/f187c14e/archive/experiments/u-imports/STATUS.md) labels the missing-argument setup failure separately from its seven passing host controls/1,436 checks.

## Root cause

The invocation omitted a required runtime input, rather than losing a fixture from a snapshot or failing to compile the executable. The argument-validation exit supplies no evidence about the retired array analysis or the unchanged source CPU selections.

## Options and trade-offs

Passing the documented selected IR input costs a small orchestration correction and exercises the intended property. Supplying an arbitrary default could test the wrong source; bypassing usage validation would hide the missing input. Rebuilding a working executable or relaxing stock checks cannot fix this invocation. Linux behavior, verifier admission and kernel performance are unaffected. [Design Measurement](../../docs/design.md) requires that compiler and execution results correspond to the source actually tested.

## Decision and rule location

The recorded runner passes its required input explicitly. [AGENTS.md Execution evidence](../../AGENTS.md) owns honest setup versus execution claims; [Implementation](../../docs/implementation.md) retains the per-CPU blocker. This host correction adds no admission rule.

## Notice it early

Check usage output and required arguments before interpreting a nonzero exit. Record which checks began and keep the failed invocation alongside the corrected command and selected inputs.

## Related lessons

[Runtime fixtures in snapshots](test-snapshot-runtime-fixtures.md), [missing check command](missing-check-command.md), [target triple before a pass](target-triple-before-specific-pass.md), [duplicate extracted state](separate-extractions-duplicate-state.md).


## Helper argument mismatch before rebind

The [typed-store assembly control](../history/data/p-typed-store-asm-20261010.md) retains an initial host TypeError because invoke did not accept the input keyword used by the caller. The [attempt extract](../history/data/p-typed-store-asm-20261010.orchestration-attempts.csv) preserves the traceback and corrected rebind; the invalid call did not start the affected compiler operation. Inspect the helper's accepted arguments, keep setup failure separate from the later KVM load, and do not change compiler or verifier semantics to repair invocation. This repeats the same orchestration-entry versus measured-operation distinction.


## SYSCALL test-run context channels, October 17

The [native user-address family/CSVs](../experiments/p-asm-files/native-user-contracts-20261017/analysis.md) initially reaches the native-call filter without the existing component flag, then tries an unauthorized context write, then supplies unsupported `ctx_out`. These are fixture failures, not copy-contract regressions. The corrected SYSCALL driver sets the existing component/sleepable flags, returns status, and treats `ctx_in` as the in/out buffer; it compares the unchanged request and all12288 accessible user bytes across4096 native/BPF cases. A kernel pointer substituted for the user address still rejects. Both initial and corrected attempts remain in `results/p-user-contracts-20261017/family-kvm/`; no new context-write authority or verifier relaxation was introduced.
