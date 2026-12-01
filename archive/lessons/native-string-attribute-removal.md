# Forceattrs retained the native entry string attribute

Naming an attribute-removal pass does not establish that a native string
attribute was removed. A direct BPF diagnostic can fail on retained entry
instrumentation before it reaches the source lowering being evaluated.

## What happened

On 2026-10-10 [ba7fd7ef](https://github.com/eunomia-bpf/ebpfos/commit/ba7fd7ef)
retained this LLVM 18.1.3 selected-source diagnostic and its correction.
A direct selected-source codegen diagnostic for `intel_pmu_event_map` aborted
with LLVM 18's `Not supported instr: <MCInst 26>`. The source still carried
`"fentry-call"="true"`; even `forceattrs` with
`-force-remove-attribute=intel_pmu_event_map:fentry-call` left that string
attribute in the IR. Its assembly retained the `FEntry call` marker.

The existing C++ scalar driver explicitly removes native entry instrumentation
attributes. Using that normal diagnostic prefix emitted both the Intel and
Zhaoxin functions in both compiler arms. Inference: the direct diagnostic's
native instrumentation residue caused its emission failure. It was not a
stock-verifier result, and no product attribute rule was added.

Evidence: [raw archive](../../results/v-finite-loads-20261010.tar.gz),
`native-attribute-diagnostic.txt` (transcribed failure and retained attribute),
`selected-switch.s`, and `selected-commands.json` / selected objects. See
[assembly backend residue](assembly-backend-residue.md).

## Root cause

The direct diagnostic retained `fentry-call` despite the requested forceattrs
removal. Inference from the surviving IR/assembly marker and successful
normal-driver emission: native entry instrumentation caused this codegen
failure. The intended table rule was not the failing operation. The archived
diagnostic is partly transcribed; it is not a fresh verifier or guest log.

## Options and trade-offs

Using the normal C++ driver preparation preserves the intended BPF diagnostic
recipe with little setup work and an observable attribute check. Assuming
forceattrs succeeded is cheaper but misclassifies the failure. Implementing
native fentry machine instrumentation on the BPF target would solve a
different interface and add effort; it does not supply the end-state compiled
entry contract. [Design P2/P4/P7](../../docs/design.md) requires faithful source
operations and actual execution contexts. Attribute removal alone proves
neither admission nor runtime performance; both selected compiler arms
emitted, and the PMU functions' execution remained unmeasured.

## Decision and rule location

[The scalar diagnostic driver](../../tools/componentizer/whole_kernel/scalar_test_driver.cpp)
already removes native entry attributes explicitly; this run uses it.
[Design Compilation](../../docs/design.md) owns retargeting and [CONTRIBUTING.md](../../CONTRIBUTING.md)
owns honest compiler failures. No new product attribute rule was added.

## Notice it early

Inspect the optimized IR's actual string attributes and emitted markers
after a removal request. Compare a failed direct invocation with the normal
compiler preparation before blaming the lowering or stock verifier. Retain
the diagnostic's original scope and transcription status.

## Related lessons

The [October 11 memory-inlining control](../../experiments/v-verifier/MEMORY-INLINE-SCREEN-20261011.md)
first nests module-level `forceattrs` after function passes and gets
`unknown function pass 'forceattrs'`. Explicit `function(mem2reg,simplifycfg)`
ends that adaptor before `forceattrs`. The final control instead removes the
ordinary `norecurse` fact from optimized IR before ABI preparation, retaining
the failed command and both O0 writer rejections. Raw:
`results/v-memory-inline-attribute-20261011.tar.gz`.

[Native instrumentation on BPF](native-instrumentation-on-bpf-target.md),
[target triple before a specific pass](target-triple-before-specific-pass.md),
[assembly backend residue](assembly-backend-residue.md),
[live mutable table reads](mutable-table-loads-stay-live.md).


## Native scalar timing recurrence, 2026-10-16

The [checked PELT cost prototype](../experiments/proto/archive/performance/sched-checked-pelt-cost/README.md) first linked the original extracted Linux scalar body with its surviving `fentry-call` string attribute. The final executable called glibc `__fentry__`, saved registers and called `__mcount_internal`; that native timing was contaminated even though the scalar arithmetic was unchanged. The excluded KVM pair and actual linked instruction dump are cited in its [analysis](../experiments/proto/archive/performance/sched-checked-pelt-cost/analysis.md) and [attempts CSV](../experiments/proto/archive/performance/sched-checked-pelt-cost/attempts.csv). The C++ measurement adapter explicitly removes `fentry-call` before native code generation, and extraction checks the final native function has no call. The corrected oracle remains an original-source body in a guest user process, not live kernel-entry timing or a claim about Linux tracing preservation.
