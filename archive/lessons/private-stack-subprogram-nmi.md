# Private subprogram frames survive bounded task-to-NMI overlap

Stock private stacks are per-program, per-CPU allocations associated with
individual subprograms. A direct call does not imply one shared frame, and
passing a caller-stack pointer does not erase which frame owns that pointer.

## What happened

On 2026-10-10 [375525a9](https://github.com/eunomia-bpf/ebpfos/commit/375525a9)'s [PX3 prototype](../../experiments/proto/archive/native-abi/private-stack-subprogram-nmi/analysis.md)
executed separate native and compiled KVM controls in
`results/px3-private-stack-subprogram-nmi-20261010-03/`. Caller and callee each
held sixteen volatile words across a real NMI request in the callee. The
callee also checked sixteen words through its caller pointer. Stock admission
accepted 591 instructions, processed 1,419, and typed that argument as
`fp[0]-128`. Actual subprogram records reported distinct private allocations
for 320-byte caller and 448-byte callee frames. Independent loaded instances
used four distinct allocations. Exported JIT bodies saved/restored `r9`
around the direct call and selected separate per-CPU bases in each prologue.

All 256 native task/NMI pairs and all 256 independent-instance compiled pairs
completed with zero local-word or caller-pointer errors. Sharing one active
compiled instance instead delivered 256 hardware NMIs but skipped all 256
compiled NMI invocations through the stock recursion guard. No guard bypass
was attempted. Counts, allocation observations and sizes are in the
[64-row CSV](../../experiments/proto/archive/native-abi/private-stack-subprogram-nmi/measurements.csv).

The four-vCPU guest was Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
with GCC 13.3.0/GNU ld 2.42, LLVM 18.1.3 O2/BPF v3 and QEMU 8.2.2.
Its two exported function bodies measured 1,041/1,945 JIT bytes. CPU 0's
native request kept IRQ/preemption disabled and RCU protection in place;
the measured boundary remained intact. The earlier two runs stopped at an
[observer layout mismatch](probe-module-image-member-offsets.md), after
stock loading and before compiled entry; they are retained failed controls.
[Run identities and complete analysis](../../experiments/proto/archive/native-abi/private-stack-subprogram-nmi/analysis.md).

The October 11 [cross-CPU follow-up](../../experiments/proto/archive/native-abi/cross-cpu-nmi-frames/analysis.md)
loads one compiled instance at both task and NMI entries. A task holds live
caller/callee words while three remote CPUs enter that same call tree and
hold their own frames. Each CPU takes the task role for 64 groups. Separate
native and compiled KVM guests report identical 256 task / 768 NMI calls,
zero value, caller-pointer, context, timeout or recursion-miss errors. The
two array-bearing functions have private 328/488-byte frames, distinct
allocations and distinct selected bases across CPUs. Stock admission is
633 instructions / 3,301 JIT bytes, 978 processed instructions with unchanged
limits. Raw `results/proto-cross-cpu-nmi-frames-20261011-01/` and adjacent CSVs
retain all counts, image-derived observer offsets and exact JIT bodies.
This measures simultaneous live invocations on different CPUs without
duplicate program loading; it does not change the same-CPU guard behavior.
The native delivery/wait function is a bounded test carrier, not an end-state
entry implementation or KOperation.

## Root cause

Inference: reasoning from a single source-local array, summed source frame
sizes or the entry guard alone would conflate three different properties:
subprogram allocation, typed access to a caller's live frame and permission
to enter the program again. The observed `fp[0]-128`, four allocation bases
and separate missed/executed counters distinguish them in this control.
[Actual program metadata and counters](../../experiments/proto/archive/native-abi/private-stack-subprogram-nmi/measurements.csv).

## Options and trade-offs

The observed 768-byte sum is compatible with stock adaptive private-frame
admission, extending the earlier [call-chain lesson](px2-private-stack-call-chains.md)
with execution during interrupt overlap. This does not grant unlimited stack
space or entry recursion. Tail calls, asynchronous callbacks and other entry
types have their own stock eligibility conditions. Ordinary subprogram calls
preserve caller locals in this control, but required NMI work still needs an
entry/storage arrangement that allows it to execute: the same-instance guard
suppresses the entire second call tree. Independent instances cost code and
per-CPU storage; they are a bounded control, not an end-state replacement rule.

Inlining could avoid this call boundary but increases body/proof size and
does not make re-entry permissible. Distinct compiled instances preserve
the measured inner work at extra text/storage and compiler-placement effort.
Changing the guard or verifier would violate the safety invariant. None of
these measurements prices latency or establishes a general entry policy.
[Design P3/P4/P7](../../docs/design.md) requires faithful calls and interrupt context;
[CONTRIBUTING.md](../../CONTRIBUTING.md) keeps stock admission unchanged.

## Decision and rule location

Keep frame ownership and entry eligibility as separate compiler/runtime
obligations under [design Compilation and execution contexts](../../docs/design.md).
The prototype observes the stock implementation; it chooses no product stack
or replacement scheme. [Implementation](../../docs/implementation.md) keeps the
complete compiled kernel and entry/runtime arrangements open.

## Notice it early

Check the actual per-subprogram allocation bases, emitted prologues and
caller-pointer type, then count hardware delivery, inner execution and
recursion misses separately. Intact outer values are insufficient when
required inner work never ran. Use actual function addresses when interpreting
relative calls, since concatenated exported bytes omit allocation gaps.
[Retained observations](../../experiments/proto/archive/native-abi/private-stack-subprogram-nmi/analysis.md).

NMI occurred inside the native request kfunc, not at an arbitrary JIT
instruction. The original control did not measure cross-CPU overlap; the
follow-up measures only its synchronized four-CPU case. NMI-to-NMI nesting
and recursive calls remain unmeasured; no timing, tail-call or arbitrary
stack-size result follows.

## Related lessons

[Private-stack entry suppression](private-stack-nmi-work-suppression.md),
[private call chains](px2-private-stack-call-chains.md),
[observer offsets](probe-module-image-member-offsets.md),
[exported function layout](concatenated-jit-export-lost-function-layout.md).
