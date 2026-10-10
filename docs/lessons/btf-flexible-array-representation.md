# LLVM and BTF described the same flexible array differently

A zero-storage flexible array can have LLVM debug subrange count -1 and BTF element count zero. Comparing those encodings literally rejects a matching source graph; normalizing them must not invent bounds for the allocated tail.

## What happened

The 2026-10-05 d7925cea incomplete-graph trial found this mismatch alongside nested forward declarations and omitted pointer tags. Normalizing only zero-storage count -1 arrays expanded emitted contracts from 45 in 34 objects to 104 in 81. The broad candidate still admitted seven of 150, with no executable-section changes or gain, and was reverted. The subsequent parameter-identity record tolerated the missing description without importing a replacement whole graph; its complete 784-object KVM load gained is_mergeable_anon_vma, six→seven admissions. That combined change does not isolate an array-normalization gain. Raw: results/v-btf-incomplete-20261005.tar.gz and results/v-btf-parameter-20261005.tar.xz. [Incomplete graphs](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [parameter-identity follow-up](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).

## Root cause

The incomplete-graph report identifies equivalent zero-storage encodings rejected by complete-graph matching. Inference: representation equality was substituted for C type agreement. [Incomplete graphs](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [parameter-identity follow-up](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).

## Options and trade-offs

Keeping every encoding literal is conservative but excludes a valid description. Normalizing the one evidenced zero-storage form preserves type meaning; accepting arbitrary negative or dynamic counts would lose real uncertainty. Replacing a whole native graph can encounter unrelated tags and ambiguity; retaining available matching source facts avoids that import effort. Neither description proves allocation extent, pointer provenance or write authority. The distinction fits today's source types and separate bounds proof; no performance gain was measured. [Incomplete graphs](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [parameter-identity follow-up](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).

## Decision and rule location

The whole-graph candidate was reverted; the later parameter matcher preserved source graphs and tolerated the named missing-description forms. [Design memory and Types and layouts](../design.md) and [array-member bounds](array-member-bounds-versus-allocation.md) keep actual allocation bounds separate. General flexible-tail proof remains **open**. [Incomplete graphs](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [parameter-identity follow-up](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).

## Notice it early

Compare storage size as well as subrange encoding. Test the zero-storage form alongside dynamic bounds, other negative counts, conflicting tags and accesses beyond the allocated tail. [Incomplete graphs](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [parameter-identity follow-up](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).
