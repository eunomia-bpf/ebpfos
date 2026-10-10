# Private subprogram frames survive bounded task-to-NMI overlap

Stock private stacks are per-program, per-CPU allocations associated with
individual subprograms. A direct call does not imply one shared frame, and
passing a caller-stack pointer does not erase which frame owns that pointer.

On 2026-10-10 the [PX3 prototype](../../experiments/proto/private-stack-subprogram-nmi/README.md)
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
[64-row CSV](../../experiments/proto/private-stack-subprogram-nmi/measurements.csv).

The observed 768-byte sum is compatible with stock adaptive private-frame
admission, extending the earlier [call-chain lesson](px2-private-stack-call-chains.md)
with execution during interrupt overlap. This does not grant unlimited stack
space or entry recursion. Tail calls, asynchronous callbacks and other entry
types have their own stock eligibility conditions. Ordinary subprogram calls
preserve caller locals in this control, but required NMI work still needs an
entry/storage arrangement that allows it to execute: the same-instance guard
suppresses the entire second call tree. Independent instances cost code and
per-CPU storage; they are a bounded control, not an end-state replacement rule.

NMI occurred inside the native request kfunc, not at an arbitrary JIT
instruction. NMI-to-NMI nesting, recursive calls and cross-CPU overlap remain
unmeasured. [Design P3/P4/P7](../design.md) owns faithful calls and context;
[AGENTS.md](../../AGENTS.md) owns unchanged verifier semantics. Related:
[private-stack entry suppression](private-stack-nmi-work-suppression.md).
