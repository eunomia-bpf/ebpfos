# A rejected load retained its logs but lost the producer object

Failure logs can describe a rejected load without retaining the exact IR and object that produced it. That limits later bytecode, relocation and prototype comparisons: a rebuilt object can diagnose the failure, but cannot be presented as the original failed input.

## What happened

The [October 13 shared family preparation check/CSV](../../experiments/p-asm-files/copy-contracts-20261013.md)
finds the temporary build gone after preparation: the runner's `finally`
retains producers in the output directory and then removes the build.
The new preparation report therefore names that retained object. The
initial missing-file diagnostic stays in raw; the corrected preparation
retains an identical object without compiling an unused oracle or runner.

On 2026-10-10 [23a0c901](https://github.com/eunomia-bpf/ebpfos/commit/23a0c901) records the first port-I/O KVM load rejecting before body processing because its KOperation descriptor was not registered. The [registration lesson](bootstrap-btf-call-registration.md) explicitly states that the first rejected producer object was not retained. Its logs remain diagnostic evidence. The family runner now preserves actual producer IR/objects for failures as well as successful runs.

The [assembly analysis](../../experiments/p-asm-files/BATCH.md) and [CSV](../../experiments/p-asm-files/port-io-20261010.csv) cite `results/p-port-io-20261010.tar.gz`, with failed and repaired attempts, final objects and 1,024 matching separate native/BPF cases. The matching L1 image `286c34d8b` has 68 bindings; the canonical image lacks the six new descriptors. The corrected stock family load processes 560 instructions. These later retained objects support the corrected attempt, not an exact-object audit of the first failure or a canonical whole-image gain.

## Root cause

The family runner's result copy happened only on the successful path. The failed load's available logs and missing producer object expose the resulting evidence gap. Its preservation repair changes reporting/orchestration, not the cause of rejection; descriptor registration is the separate repair.

## Options and trade-offs

Keeping logs alone minimizes storage but loses the exact input needed for later compiler attribution. Retaining compressed producer IR/objects on both paths costs modest derived-output storage and enables exact failed-input review. Recompiling is useful for diagnosis but can encounter changed compiler state or bindings and cannot recover an unavailable original artifact. Copying canonical inputs would waste shared disk and is unnecessary; their references and the actual small generated inputs suffice. These options leave Linux fidelity, stock acceptance and execution speed unchanged and fit [Design Measurement](../../docs/design.md). The limitation remains explicit rather than adding an admission gate or inventing a historical object identity.

## Decision and rule location

[The assembly family runner](../archive/experiments/p-inline-asm/run-family.py) preserves its actual producer output on failure. [AGENTS.md Execution evidence](../../AGENTS.md) owns failure honesty, compression and publication before deletion. The already missing first object remains unavailable.

## Notice it early

Force a failing load after successful compilation and inspect the retained IR, object, command and raw loader/verifier logs before temporary cleanup. Keep the failed attempt separate from a rebuilt or repaired one and state unavailable artifacts explicitly.

## Related lessons

[BTF registration](bootstrap-btf-call-registration.md), [mixed snapshot headers](../../docs/dev/lessons/frozen-compiler-header-layout.md#partial-source-snapshot-mixed-headers), [failed compiler-stage attribution](first-emitted-failure-attribution.md), [publication before deletion](raw-retention-before-data-publication.md).
