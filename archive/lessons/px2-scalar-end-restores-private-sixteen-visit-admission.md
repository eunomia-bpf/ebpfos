# A scalar end argument restores private sixteen-visit admission

A bound loaded from private continuation state and the same bound passed as a
scalar can lead to different stock verification work. Equal step instruction
counts and stack frames do not establish equal admission.

## What happened

On 2026-10-10 [f2e945d24](https://github.com/eunomia-bpf/ebpfos/commit/f2e945d243066d61f7863aac7965a6d56d38cd8f)
published the [scalar-end prototype](../../experiments/proto/archive/loops/bpf-private-continuation-scalar-end/README.md), which
compares cursor-return steps at sizes 1/4/16/40. Both callers capture
`end=records & 255`, initialize a 24-byte private continuation and compare the
returned cursor against the captured end. Direct static call ceilings remain
255/64/16/7, with early completion. The argument form passes end explicitly
instead of reading the private volatile field; the final published end remains.
LLVM 18.1.3/BPF v3 ran in one stock Linux 7.1.8 #10 KVM guest, budgets unchanged.

At sixteen visits the stack form stops at 1,000,001 processed instructions;
the argument form admits at 160,559, with 4,456 total and 406 peak states.
Both forty-visit forms still exhaust work. The argument adds 134 processed
instructions at one visit and saves 1,421 at four visits. These are completed
comparisons only; a budget-stopped prefix is not eventual work. The rejected
sixteen-visit form has a lower peak-state count (126) than the admitted form.

## Root cause

The observed source change removes a private volatile field read and changes
bound transport across the call. **Inference:** changed value flow affects
contextual exploration; this control does not isolate the load instruction's
cost or identify the internal pruning cause.

The additional four-byte scalar survives in both optimized LLVM signatures
and BTF; both keep the private pointer and static linkage. Argument entries
grow from 31 to 32 BPF slots. Larger steps remain 56 slots with 24-byte local
frames, but their register allocation and spill locations change. The caller
copies its captured end into the second argument register. The step eliminates
the field read and retains end through a different spill. Dispatchers have
identical object bytes within each pair. This is not an isolated load-opcode
measurement or an identified verifier pruning mechanism: successful level-one
logs retain aggregates, not detailed paths. All three failures report work
limits during contextual checking before independent global recurrence
validation, with no memory rejection.

All 32,768 native and 20,480 admitted BPF final comparisons match across counts
0–255, two recurrence cohorts, two target distributions and four command
patterns. Failed BPF forms never execute. The report and 13 adjacent CSVs cite
compressed raw at `results/proto-bpf-private-continuation-scalar-end-20261010/`.
No timings were collected.

## Options and trade-offs

Loading end from the continuation preserves that read but rejects the measured
sixteen-visit form. Passing the caller's captured end adds a scalar argument
and one entry instruction, changes spills and admits sixteen visits while
forty still fails. A returned Boolean is a separate successful larger-step
control; returning cursor plus scalar end exposes more state at the interface.
For Linux, replacing a volatile read requires source-effect and context
analysis beyond matching final arithmetic fields. More arguments can consume
registers and change frame demand; here larger step counts/frames stay equal,
but timings are absent. These are measured fixture alternatives, not a
generic threshold or a ready compiler lowering. P3/P4/P6 require fidelity,
ordinary stock checks and measured runtime quality; no independent pointer
authority follows from the scalar bound.

## Decision and rule location

The useful lesson is to measure bound transport and actual emitted value flow
across private calls, even when code size barely changes. This synthetic
final-state comparison does not justify removing a Linux volatile read or
establish read/write history, faults, concurrency, lock/IRQ/RCU continuation
safety, independent pointer authority, a compiler rule or WK admission credit.
[Design Execution and Verification](../../docs/design.md) retain those obligations.

## Notice it early

Compare the optimized signature, BTF arguments, caller registers, step spills
and complete load verdicts. Keep zero-count behavior and the failed forty-step
controls; do not interpret a lower failed-state peak as a cheaper completed
proof. [Counters and code controls](../../experiments/proto/archive/loops/bpf-private-continuation-scalar-end/README.md).

## Related lessons

[cursor returns](px2-returned-cursor-shrinks-code-but-loses-sixteen-visit-admission.md),
[returned completion](px2-returned-completion-admits-private-sixteen-visit-steps.md).
