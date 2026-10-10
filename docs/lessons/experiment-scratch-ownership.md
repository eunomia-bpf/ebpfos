# Reused guest files lived inside another round's cleanup directory

Reusing a completed compiler batch saved disk and avoided rebuilding canonical inputs, but placed the new guest's files under the source round's directory. Retiring that source round also deleted the dependent run's initramfs and scratch.

## What happened

On 2026-10-06 [8808b4da](https://github.com/eunomia-bpf/ebpfos/commit/8808b4da) records R reusing M2's completed c850 batch: 768 emitted objects, 22 fresh stock admissions and 20 exercised clean roots in real four-vCPU KVM. M2 retired its variant after both R guests completed, revealing that R's nested scratch was removed too. The driver moved reused admission/composition scratch beside the source variant into `reuse-<out-name>/`; a host regression removed the source directory and checked that the guest artifact survived. Evidence: [native cohort replay](../history/runtime-before-end-state/NATIVE-COHORT.md), [unified reuse recipe](../history/runtime-before-end-state/UNIFIED.md), and `results/r-unified-c850-reuse-20261006.tar.gz`. No failed guest is attributed to this cleanup: the recorded deletion occurred after both guests completed.

The October 5 [V parameter-graph report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md) records a second lifetime consequence: the baseline full objects were removed by their owner after the 73-object focused comparison. The full candidate’s executable byte identity could therefore not be claimed. Native cut inputs and the ABI dictionary had been captured before cleanup; the raw `results/v-btf-parameter-20261005.tar.xz` retains both focused sets, the full candidate and 857 actual load records. There is no assertion that a running guest failed from this deletion. Keeping a compressed small control object set until comparison is complete enables exact attribution without copying canonical inputs; reconstructing it later may introduce recipe variability. Coordinating the lifetime of inputs being reused is more precise than retaining every output forever. Check which comparison still needs each artifact before its owner retires it, and label any lost control honestly under [AGENTS.md](../../AGENTS.md).

## Root cause

Directory nesting implicitly assigned cleanup ownership to the source lane. Reusing immutable objects and images did not imply that another lane should own or delete newly produced guest files.

## Options and trade-offs

Copying the full source variant would isolate cleanup but wastes the shared disk and violates today's no-copy instruction. Keeping every completed variant forever retains dependencies but consumes capacity. Reusing canonical inputs in place while putting newly generated scratch under the consuming run's ownership avoids those copies and limits cleanup to owned outputs; retained large inputs still need coordinated lifetimes. This is orchestration work, with no Linux behavior or stock-verifier change. The paired replay had zero compiled/admitted/bound gain; different roots being exercised was workload variation, not evidence that moving files improved code performance.

## Decision and rule location

The historical reuse driver separated scratch from source cleanup. [AGENTS.md](../../AGENTS.md) owns preservation of concurrent work and honest execution evidence. The current task's no-copy/compression constraint governs storage; [Design measurement](../design.md) keeps admission and execution distinct. The observed nesting defect is **fixed** in the historical recipe; that native-route driver is now retired.

## Notice it early

List each directory's producer, users and cleanup owner before a reuse run. Test source cleanup against a small synthetic guest artifact. Retain compressed raw logs independently of disposable compiler scratch, without copying canonical IR, BTF or images.
