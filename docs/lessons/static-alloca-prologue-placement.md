# An ABI prologue made an originally static stack allocation dynamic

Inserting an argument-decoding block before a function's entry can move its original fixed allocas outside the entry. Later LLVM inlining then treats that storage as a dynamic frame, even though the source allocation was fixed.

## What happened

On 2026-10-05, 40e7c774 repaired the defined-call ABI clone by moving only original entry-block static allocations into its new prologue. A same-input ksys_mmap_pgoff control failed dynamic stack allocation; the candidate emitted BPF with no callx, R11 or invalid terminal forms, then failed stock KVM loading on missing __ebpfos_packed_vm_mmap_pgoff BTF. The 100,000-input native differential is a host diagnostic. Together with earlier form repairs, all thirty targeted retries emitted valid forms and none admitted; the selected census stayed 891/221. Raw: results/v-type-lowering-20261004.tar.gz. [Dated V status and ABI evidence](https://github.com/eunomia-bpf/ebpfos/blob/40e7c774/experiments/v-verifier/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/40e7c774).

## Root cause

The report locates the failure at the clone's newly inserted entry. Inference: allocation size was preserved but its compiler placement contract was lost. [Dated V status and ABI evidence](https://github.com/eunomia-bpf/ebpfos/blob/40e7c774/experiments/v-verifier/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/40e7c774).

## Options and trade-offs

Moving proven original static allocas preserves their source lifetime and costs a small compiler change; it retains normal stock frame limits. Hoisting originally conditional or variable allocations changes storage behavior and is excluded. Shared map scratch adds nesting, IRQ and ownership obligations. Inlining everything can increase frames and proof work. None supplies the missing callee or a performance result; today's compiled-call design still needs faithful ABI storage. [Dated V status and ABI evidence](https://github.com/eunomia-bpf/ebpfos/blob/40e7c774/experiments/v-verifier/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/40e7c774).

## Decision and rule location

The C++ ABI clone preserves original static entry storage and leaves conditional/dynamic allocation in place. [Design Compilation](../design.md) and [AGENTS.md Safety invariant](../../AGENTS.md) own faithful lowering and unchanged stock limits. The placement defect was fixed; full source stack/callee admission remains **open**. [Dated V status and ABI evidence](https://github.com/eunomia-bpf/ebpfos/blob/40e7c774/experiments/v-verifier/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/40e7c774).

## Notice it early

Inspect the first block after ABI cloning and again after inlining. Pair original-entry fixed allocations with conditional and variable-size negative controls, then retain the next real loader/verifier result. [Dated V status and ABI evidence](https://github.com/eunomia-bpf/ebpfos/blob/40e7c774/experiments/v-verifier/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/40e7c774).

