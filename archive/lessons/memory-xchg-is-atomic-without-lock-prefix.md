# Memory XCHG is atomic without an explicit LOCK prefix

An assembly lifter that recognizes atomicity only from an explicit LOCK prefix
can split a memory exchange into separately ordered accesses. Matching final
memory then hides returned values that no indivisible exchange could produce.

## What happened

On 2026-10-10 [74d3b711c](https://github.com/eunomia-bpf/ebpfos/commit/74d3b711c8f2802bc9dcc1cc3b365ba6f3f138e1)
published the [four-worker exchange prototype](../../experiments/proto/archive/native-abi/xchg-memory-implicit-lock/analysis.md), which
runs 768 native trials / 3,072 operations in a real four-vCPU KVM Linux
AMD guest. Unprefixed XCHG and LOCK XCHG each fit a complete serial exchange
order in all 256 trials. A split MOV/MFENCE/read-rendezvous/MFENCE/MOV control
fits none of its 256 trials: every worker returns the initial zero, although
memory ends with a valid worker token. Independent analysis enumerates all
24 possible serial orders, instead of relying on the native chain verdict.

## Root cause

The memory operand form carries indivisibility independently of an explicit
prefix. The deliberate rendezvous finishes all four split loads before allowing
writes. It measures a constructed conflicting schedule, not spontaneous
race frequency. Its ordering, including explicit fences and an atomic
rendezvous, does not make those operand reads and writes indivisible.
Checking only final memory would miss every invalid split history. A generic
lifter that checks only prefixes is an inferred failure mode; this native
control does not establish a product regression.

## Options and trade-offs

Separate loads/stores are easy to emit but change Linux's atomic operation;
fences constrain order without repairing indivisibility. Preserving an atomic
exchange requires its width, returned old value and source memory contract.
Ordinary BPF atomic lowering, when supported for that operand and target, must
still pass stock checking; an instruction KOperation must fit the design's
single-instruction boundary. Neither route is tested here. Complete operand
and effect recognition costs more lifter work than a prefix test but preserves
the source. The split control adds a rendezvous, so its timing is no lowering
overhead comparison. Native medians of 610/580/1770 ns at 32 bits and
620/630/1770 ns at 64 bits include clocks and contention; they establish no
prefix speed advantage. [Producer analysis](../../experiments/proto/archive/native-abi/xchg-memory-implicit-lock/analysis.md).

## Decision and rule location

A compiler must retain a memory XCHG's atomic exchange semantics even when
its source has no LOCK prefix. The
[primary instruction reference](https://cdrdv2-public.intel.com/789589/334569-sdm-vol-2d.pdf#page=30)
documents implicit locking for the memory form. Register exchange has a
different effect. These finite observations cover aligned ordinary RAM at
32/64 bits only; they are not a general concurrency proof or BPF admission,
and do not establish fault, MMIO or interrupt behavior.

The README analyzes `results/px3-xchg-memory-implicit-lock-20261010-01/`
(the initial host compilation failure) and
`results/px3-xchg-memory-implicit-lock-20261010-02/` (the successful KVM run).
Its [777-row CSV](../../experiments/proto/archive/native-abi/xchg-memory-implicit-lock/measurements.csv)
retains both attempts. All expected outcomes, full returns, narrow memory
upper bits, guards and contexts pass in the final run. Original diagnostics
and all compressed raw remain retained; timing outlier causes are untraced.

[Design Compilation and Execution](../../docs/design.md) require preservation of
instruction effects and typed writable storage; [CONTRIBUTING.md](../../CONTRIBUTING.md)
keeps stock semantics unchanged. This prototype publishes no product lowering
or new exception.

## Notice it early

Classify the complete opcode and operand form before lowering. Observe all
returned old values, guards and final memory under a conflicting schedule,
then ask whether one serial exchange order explains the whole observation.
Include narrow register zero-extension and preserved memory upper bits.
[Run and independent audit](../../experiments/proto/archive/native-abi/xchg-memory-implicit-lock/analysis.md).

## Related lessons

[Machine flags and atomicity](machine-flags-and-atomicity.md),
[store events versus final values](store-event-versus-final-value.md),
[Linux macro build failure](linux-current-macro-is-not-a-local-variable.md).
