# A typed stack field does not prove a resumable task frame

The [task-handover prototype](../../experiments/proto/task-switch-handover/README.md),
[analysis](../../experiments/proto/task-switch-handover/analysis.md) and
[CSV](../../experiments/proto/task-switch-handover/measurements.csv) cite
`results/px3-task-switch-handover-20261010-01/` (IR command rejected link-only
flag) and `results/px3-task-switch-handover-20261010-02/` (two real KVM controls).
The first is host diagnostics; the second retains 2,048 checked native handovers,
880,000 timed handovers and four stock verifier verdicts, with compressed raw.

A C++ function storing the live `Frame *` and loading the next task's pointer
can prepare a native six-register/stack handover. Checked calls preserve local
words, pointers into those locals, six callee-saved registers and the previous-
task return value. Split/direct medians are 28.490/28.361 virtual TSC ticks per
handover; paired extra median 0.052, range -1.901..1.818 does not resolve a cost.
This isolated native stack switch omits Linux scheduler, `__switch_to`, CR3,
GS/FPU/TSS, stack-canary and RSB work; it is not eBPF execution.

The unchanged verifier accepts local stack access, but rejects even assigning
R10 its existing frame value (`frame pointer is read only`). A trusted current-
task BTF pointer permits reading the actual integer `thread.sp`, returning a
scalar; dereferencing it rejects (`R0 invalid mem access 'scalar'`). Two programs
admit and reach the stock JIT, two reject; none is attached or executed.

Inference: a typed saved-frame pointer is only the memory part of a task switch.
The inactive stack's allocation/lifetime, initialized suspended frame, saved
register types, resumable return point and exclusive task ownership must remain
valid while its call is suspended. Outstanding pointers into locals and code
references must survive replacement until the continuation no longer uses them.
IRQ/preemption and other machine state belong to the resumed task's contract.
A source integer SP is not a pointee proof, and an ordinary BPF call with a
fixed frame does not supply that suspended-state transfer.

Keeping the state explicit costs compiler/context analysis. An opaque native
switch hides the source machine effects; treating it as one KOperation violates
the single-instruction boundary. Rewriting the frame rules or accepting an
arbitrary return address would weaken verification. This control neither
implements nor proposes those paths. The generic approved typed-store rule
checks stores and adds no continuation permission.

[Design P1/P3/P4/P7 and Execution](../design.md) owns compiled task switching,
context typing and source behavior; [memory model](../idioms/memory-model.md)
owns the approved store checks. No new rule or verifier extension is added.
The end-state stock representation of the whole task switch remains open.
