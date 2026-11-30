# Exported bytecode normalizes fault-protected load modes

Exported BPF instructions are an observation interface, not necessarily the JIT's internal instruction representation. Inferring native fault behavior from an ordinary exported load opcode can miss normalization performed by the dump path. [Observed prototype](../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/analysis.md).

## What happened

On 2026-10-10 commit `61cfccd1` records the verifier traces and exported bytecode from dirty Linux `7.1.8-00269-gb809cfaaf37b` #63, using Clang 18.1.3/BPF v3 components in four-vCPU KVM.

The [interrupt pointer prototype](../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/analysis.md)
captured admitted instructions through `bpf_prog_get_info_by_fd`. Its saved
bytecode contained no `BPF_PROBE_MEM` or `BPF_PROBE_MEM32` load modes, even
for the component whose verifier trace allowed a scalar read through an
explicitly untrusted task pointer. That absence did not resolve how the
native load handles a fault.

## Root cause

The kernel's `bpf_insn_prepare_dump` changes `BPF_PROBE_MEM` loads to
ordinary `BPF_MEM` in the exported copy; it similarly normalizes
`BPF_PROBE_MEM32` accesses. This code is present both in the running image's
recorded source revision `b809cfaaf37b` and in the currently pinned source.
The syscall's dump is a readable representation, not every internal
instruction flag used by the JIT.

The [dump implementation](../../kernel/kernel/bpf/syscall.c) copies and normalizes the instructions before export. This explains why the absent modes do not settle the prototype's native fault question; it does not establish a particular fault outcome for a live mapped read.

## Options and trade-offs

Treating the exported opcode as the internal mode is cheap but ignores this
observed representation change. Comparing verifier traces and JIT bytes,
then using exception metadata or a real fault control, costs inspection or
execution effort and answers the actual semantic question. Adding a product
identity gate would not recover the missing observation. These options leave
stock verification unchanged and fit design P1/P4's emitted-semantics
obligation; no runtime speed follows from the opcode dump. [Design](../../docs/design.md), [dump](../../kernel/kernel/bpf/syscall.c).

## Decision and rule location

The [prototype](../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/analysis.md)
withholds fault-handling conclusions from this dump. [AGENTS.md](../../AGENTS.md#execution-evidence)
owns honest observations; the [design](../../docs/design.md) owns actual instruction
semantics. No product or verifier rule changed.

## Notice it early

Keep verifier state logs, exported bytecode and native JIT bytes distinct.
Do not infer absence of fault handling from a normal load opcode in the
export. Internal instruction observation, exception-table metadata or an
actual fault control would answer that different question. This prototype
read live mapped tasks and did not exercise a fault or count exception-table
entries. Raw bytecode/JIT snapshots and verifier logs are compressed under
`results/px3-interrupt-rcu-pointers-20261010-03/`.

The later [signed-load control](signed-probe-dump-modes.md) limits this
normalization observation: signed `BPF_PROBE_MEMSX` opcodes survived the
public dump in the same image. Its real guard-page faults still returned
zero. Do not extend the unsigned-mode conversion to every internal load mode.

The 2026-10-10 [1da808fc](https://github.com/eunomia-bpf/ebpfos/commit/1da808fc)
[syscall-register control](../../experiments/proto/archive/native-abi/syscall-task-registers/analysis.md)
provides a further live-image comparison. Its first KVM run executes 192
matching syscall entries. The second, load-only run exports two readers:
the ordinary helper-returned `ptr_pt_regs` reader is 799 JIT bytes and has
13 address-range checks before its fields; the trusted BTF-entry reader is
260 bytes and has none. Both public dumps still report 19 normal loads and
zero probe-mode loads. This directly shows why the public mode count cannot
settle the native code difference. Raw inspection:
`results/px3-syscall-task-registers-20261010-02/`; combined
[CSV](../../experiments/proto/archive/native-abi/syscall-task-registers/measurements.csv).
No faulting register frame or isolated latency is measured.
The separate [typed-frame lesson](syscall-task-register-pointer-types.md)
owns actual entry/helper pointer authority, negative stores and the limits of
frame self-comparison. Here, identical unsigned public load counts conceal
different actual JIT checks; they do not establish equivalent pointer trust,
equal native code or the cost of thirteen checks in isolation. Keep the two
loads and 192 actual entry samples as separate cohorts rather than counting
the load-only inspection as further execution.

## Related lessons

[RCU pointer qualifiers](rcu-pointer-qualifier-after-unlock.md), [fault semantics](fault-semantics.md), [placed fault fixups](jit-fault-fixup-placement.md), [typed helper versus instruction emission](typed-helper-versus-instruction-emission.md).
