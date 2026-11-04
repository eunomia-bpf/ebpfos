# Returned cursor shrinks code but loses sixteen-visit admission

Returning a bounded cursor instead of a completion flag can save compiled
instructions without improving admission at every step size. The meaning and
flow of a return value matter beyond its physical type.

## What happened

On 2026-10-10 [85bc51034](https://github.com/eunomia-bpf/ebpfos/commit/85bc51034b49147671d18b51dc87dced880948f5)
published the [cursor-return prototype](../../experiments/proto/archive/loops/bpf-private-continuation-return-cursor/README.md), which
compared unsigned completion flags with unsigned cursor results over the same
24-byte private stack continuation. The cursor caller keeps the end captured at
entry and performs the completion comparison itself. Both forms stop after a
completed call, retain the same finite outer ceilings and preserve state/result
stores. LLVM 18.1.3/BPF v3 ran in one stock Linux 7.1.8 #10 KVM guest with unchanged
budgets.

Cursor returns reduced processed work from 99,066 to 72,287 for one-visit steps
and from 90,157 to 77,640 for four-visit steps. At sixteen visits, however, the
flag admitted at 166,191 while the cursor exhausted work at 1,000,001. Both
forty-visit forms exhausted that budget. The failed cursor-sixteen prefix had
peak states 126, below the admitted flag-sixteen's 385; peak states alone cannot
predict completion. Failed counters do not estimate eventual work.

All 32,768 native and 20,480 admitted BPF final comparisons matched for counts
0–255 across two recurrence cohorts, two target distributions and four walk
patterns. Failed BPF forms never executed. Raw remains compressed under
`results/proto-bpf-private-continuation-return-cursor-20261010/`; the report and
adjacent CSVs retain counters, code comparisons, failures and execution counts.

## Root cause

Observed value transport and caller control flow change even though the
physical interface types stay equal. **Inference:** this changes contextual
exploration; aggregate logs identify no particular pruning cause. Address
bounds and smaller code alone do not establish completion within the budget.

Both forms retain one physical pointer argument, static BTF linkage and an
LLVM `i32`/BTF four-byte integer result. Entries retain 31 BPF slots but their
instructions change. Cursor steps shrink from 42 to 37 slots at one visit and
from 60 to 56 at larger sizes, including the rejected forms. Dispatchers have
identical object bytes within pairs. The one-visit step frame shrinks from 16
to 8 bytes; larger steps retain 24-byte frames.

The failing logs stop during contextual caller/step/dispatcher checking before
independent global recurrence validation, with work-limit messages and no memory
rejection. The cursor-forty excerpt reloads a broad 32-bit cursor and then
narrows it to 0–254 using the end comparison. Useful address bounds can remain
while exploration exceeds budget. Successful logs discard detailed paths, so
these counters do not identify one verifier pruning mechanism.

## Options and trade-offs

Returning completion keeps the comparison in the step and admits the measured
sixteen-visit form, at larger step code and higher small-step work. Returning
cursor makes progress explicit and shrinks steps, but loses that admission
and keeps the captured end live in the caller. Passing end explicitly is
another transport choice with argument/register cost and requires its own
control. Neither an equal BTF signature nor fewer instructions makes these
alternatives cost-equivalent for the stock verifier. Automatic Linux lowering
also needs an effect argument for captured versus live reads, faults and
continuation contexts; final snapshots do not supply it. Runtime speed and
general thresholds remain unmeasured. This fits P3/P4/P6 only with faithful
source effects, actual code-quality evidence and unchanged stock limits.

## Decision and rule location

Measure the representation of progress and its caller use rather than assuming
that a smaller return calculation or an equal BTF signature preserves verifier
cost. Moving the comparison to the caller also keeps the captured end live there
and changes emitted value flow; this is not an isolated opcode measurement.
Passing that end as a scalar step argument is a separate control worth testing.

[Design Execution and Verification](../../docs/design.md) own faithful bounded steps
and unchanged stock semantics. The measurements cover final arithmetic state
only: no timings, source read/write-history proof, faults, concurrency,
lock/IRQ/RCU continuation rule, independent pointer authority, Linux lowering,
source-function admission credit or WK gain follows.

## Notice it early

Inspect emitted caller and callee value flow, result meaning and captured
bounds together. Keep completed and budget-stopped counters distinct and
compare final source effects before proposing a compiler rule. Lower peak
states do not establish lower total work or admission.

## Related lessons

[scalar end transport](px2-scalar-end-restores-private-sixteen-visit-admission.md),
[returned completion](px2-returned-completion-admits-private-sixteen-visit-steps.md),
[early completion](px2-early-completion-does-not-uniformly-reduce-work.md),
[private state and nested work](px2-private-continuation-preserves-bounds-but-nests-work.md).
