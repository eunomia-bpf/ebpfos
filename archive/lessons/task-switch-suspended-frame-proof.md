# A typed stack field does not prove a resumable task frame

Saving a typed frame pointer does not establish that another task can safely
resume its suspended call. Native stack transfer can preserve local state
while ordinary BPF frame and scalar-pointer rules still reject its proposed
representation. The [pilot](../../experiments/proto/archive/native-abi/task-switch-handover/analysis.md)
isolates the memory and continuation obligations without claiming a compiled
scheduler or a new verifier permission.

## What happened

On 2026-10-10, [e4ce62a0](https://github.com/eunomia-bpf/ebpfos/commit/e4ce62a0960ebd1638d9b758174b3ec762dee487)
published the two attempts below. Removing the link-only `-no-pie` from the
IR command repaired preparation without changing the guest instructions;
the first attempt supplies no execution verdict.

The [task-handover prototype](../../experiments/proto/archive/native-abi/task-switch-handover/README.md),
[analysis](../../experiments/proto/archive/native-abi/task-switch-handover/analysis.md) and
[CSV](../../experiments/proto/archive/native-abi/task-switch-handover/measurements.csv) cite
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

## Root cause

Inference: a typed saved-frame pointer is only the memory part of a task switch.
The inactive stack's allocation/lifetime, initialized suspended frame, saved
register types, resumable return point and exclusive task ownership must remain
valid while its call is suspended. Outstanding pointers into locals and code
references must survive replacement until the continuation no longer uses them.
IRQ/preemption and other machine state belong to the resumed task's contract.
A source integer SP is not a pointee proof, and an ordinary BPF call with a
fixed frame does not supply that suspended-state transfer.

## Options and trade-offs

Keeping the state explicit costs compiler/context analysis. An opaque native
switch hides the source machine effects; treating it as one KOperation violates
the single-instruction boundary. Rewriting the frame rules or accepting an
arbitrary return address would weaken verification. This control neither
implements nor proposes those paths. The generic approved typed-store rule
checks stores and adds no continuation permission.

Inference from the [native and stock controls](../../experiments/proto/archive/native-abi/task-switch-handover/analysis.md):
ordinary BPF calls preserve the verifier's existing frame rules but supply
no cross-task resume edge. Explicit compiled preparation with each machine
instruction represented separately fits the source-fidelity and KOperation
boundary in [Design P1/P3/P4/P7](../../docs/design.md#required-properties), but still
needs a supported static representation of the suspended state. This pilot
does not show that representation is possible under the approved rules.
The native split/direct timing spread does not resolve its preparation cost,
and cannot price a future verified implementation. Extending the fixture to
Linux's machine state, interrupt entry and SMP ownership costs further work;
neither a successful isolated transfer nor a typed store discharges it.

## Decision and rule location

[Design P1/P3/P4/P7 and Execution](../../docs/design.md) owns compiled task switching,
context typing and source behavior; [memory model](../history/idioms/memory-model.md)
owns the approved store checks. No new rule or verifier extension is added.
The end-state stock representation of the whole task switch remains open.

## Notice it early

Check a real suspend/resume edge, live pointers into locals and the outgoing
frame that remains suspended at the end. Separate native preservation from
load-only BPF controls, and inspect the exact saved-SP register type rather
than inferring it from a trusted task pointer. Preserve preparation failures
before counting guest attempts. These checks follow the
[recorded matrix](../../experiments/proto/archive/native-abi/task-switch-handover/measurements.csv);
they provide neither complete scheduler coverage nor a switching proof.

## Related lessons

[Live local-pointer call chains](stack-self-reference-across-subprograms.md),
[task epochs and request boundaries](task-epoch-versus-request-boundary.md),
[effect retirement](effect-ledger-retirement.md), and
[machine state ownership](machine-flags-and-atomicity.md).
