# A valid arena offset zero collided with the missing-root sentinel

A handle table represented a missing object root with integer zero, although the arena allocator could return a live first page whose 32-bit offset was also zero. An admitted lookup therefore still needed execution to distinguish a valid allocation from an absent root.

## What happened

On October 1, the earlier root-map probe loaded in four-vCPU Linux 7.1.8 KVM, but execution at `results/z-arena-root-kvm-20261001/guest6/guest.log` returned `RETVAL 2`. The whole Z report identifies first-page offset zero as the collision. Commit 10f47923 retained that page and allocated a nonzero root; `guest7/guest.log` then recorded `TEST_RESULT 0 RETVAL 0` for create/lookup/remove. The subsequent 806a4a00 report records an AS1 field write/read in `guest8/guest.log`, also load/run zero. These are generic root-map controls, not eventfd execution, live migration or complete component admission. [Whole October 1 Z record](https://github.com/eunomia-bpf/ebpfos/blob/806a4a00/experiments/z-componentizer/README.md), [repair and support code](https://github.com/eunomia-bpf/ebpfos/commit/10f47923).

## Root cause

The actual allocator address and the truncated offset had different null meanings. The committed support checked the allocation pointer for failure, then converted a successful pointer to a u32 offset; zero in that second domain was valid. Inference: assigning a sentinel without checking the allocator's value domain conflated allocation failure, absent binding and a live object. [Whole October 1 Z record](https://github.com/eunomia-bpf/ebpfos/blob/806a4a00/experiments/z-componentizer/README.md), [repair and support code](https://github.com/eunomia-bpf/ebpfos/commit/10f47923).

## Options and trade-offs

Retaining the first page made zero unavailable to roots with small compiler/runtime effort and one page of storage cost; it fixed this representation without granting object bounds or lifetime. A separate presence flag or successful map-lookup result can represent a live offset zero, but requires every consumer to retain that distinction. Assuming zero cannot allocate is cheaper and contradicted the run. Neither representation establishes Linux object identity or migration fidelity. Today's compiled allocation and typed references require actual producer/consumer/cleanup behavior; the retired arena table is evidence of the trap, not a proposed runtime. No throughput improvement was measured. [Whole October 1 Z record](https://github.com/eunomia-bpf/ebpfos/blob/806a4a00/experiments/z-componentizer/README.md), [repair and support code](https://github.com/eunomia-bpf/ebpfos/commit/10f47923).

## Decision and rule location

The historical table reserved zero and moved missing-root failure before source locks. The word 'guard' in its implementation describes allocation/sentinel bookkeeping; it does not imply trapping memory access, as the separate [arena reservation lesson](reserved-arena-guard.md) explains. [Design memory, Compilation and Verification](../../../docs/design.md) owns today's typed object and faithful source obligations. The observed sentinel defect was repaired; general compiled allocation and lifetime remain **open**. [Whole October 1 Z record](https://github.com/eunomia-bpf/ebpfos/blob/806a4a00/experiments/z-componentizer/README.md), [repair and support code](https://github.com/eunomia-bpf/ebpfos/commit/10f47923).

## Notice it early

Execute the first allocation, lookup, field access and removal as well as an absent lookup. Compare the full allocation pointer, stored offset and presence result. A successful load cannot expose this runtime collision; test a valid zero in each representation before choosing it as an error sentinel. [Whole October 1 Z record](https://github.com/eunomia-bpf/ebpfos/blob/806a4a00/experiments/z-componentizer/README.md), [repair and support code](https://github.com/eunomia-bpf/ebpfos/commit/10f47923).
