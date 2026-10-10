# An empty compiler barrier was implemented as a runtime operation

An empty side-effecting assembly statement with a memory clobber constrains compiler motion without executing a machine instruction. Turning it into a runtime KOperation adds an unnecessary call boundary and can introduce load metadata failures.

## What happened

On 2026-10-02, fd20c48b changed one form-table row from kop_compiler_barrier to bpf_compiler_barrier, leaving the empty ordering constraint in LLVM IR. The matching 1,021-function paired four-vCPU KVM run stayed at 125 objects and moved 17→18 stock admissions: __file_ref_put cleared its function-info BTF failure. Five other roots reached later verifier checks; no object or admission was lost. Raw: results/m2-busybox-compiler-barrier-20261002/full/, paired with results/m2-busybox-percpu-dec-20261002/full/. Synthetic entry admission supplied no composed execution. [Whole barrier comparison](https://github.com/eunomia-bpf/ebpfos/blob/fd20c48b/experiments/m2-busybox-set/compiler-barrier-round.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/fd20c48b).

## Root cause

The complete barrier record identifies a compile-time ordering operation assigned a runtime payload/call pair. Inference: a source assembly category was mistaken for a hardware effect. [Whole barrier comparison](https://github.com/eunomia-bpf/ebpfos/blob/fd20c48b/experiments/m2-busybox-set/compiler-barrier-round.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/fd20c48b).

## Options and trade-offs

Retaining the LLVM side-effect/memory clobber preserves ordering and emits no BPF instruction, with small compiler effort. Deleting the constraint would allow motion and change source effects. A runtime call costs a boundary and requires unnecessary metadata; CPU fences and pause retain distinct semantics. This fits today's separation of compiler constraints, eBPF operations and single-instruction KOperations. The report measures admission, not runtime speed. [Whole barrier comparison](https://github.com/eunomia-bpf/ebpfos/blob/fd20c48b/experiments/m2-busybox-set/compiler-barrier-round.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/fd20c48b).

## Decision and rule location

The empty constraint remained in LLVM; other barriers were unchanged. [Design Compilation and KOperations](../design.md), [machine flags and atomicity](machine-flags-and-atomicity.md) and [AGENTS.md](../../AGENTS.md) require exact source effects and stock checks. The observed unnecessary operation was removed; general ordering compilation remains **open**. [Whole barrier comparison](https://github.com/eunomia-bpf/ebpfos/blob/fd20c48b/experiments/m2-busybox-set/compiler-barrier-round.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/fd20c48b).

## Notice it early

Compare source compiler effects with actual native instruction bytes before adding a KOperation. Test ordering retention as well as absence of emitted instructions and inspect later BTF/load failures. [Whole barrier comparison](https://github.com/eunomia-bpf/ebpfos/blob/fd20c48b/experiments/m2-busybox-set/compiler-barrier-round.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/fd20c48b).
