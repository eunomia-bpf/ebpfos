# Private continuation bounds survive calls, but verification work still nests

An initialized stack continuation can preserve useful address bounds through
static function calls. Moving work into those functions does not give each call
an independent stock-verifier budget.

## What happened

The [private record-loop prototype](../../experiments/proto/bpf-private-record-continuation/README.md)
loaded six entries in one stock Linux 7.1.8 #10 KVM guest, using LLVM 18.1.3/BPF
v3 and unchanged budgets. A caller initialized a 24-byte stack continuation
with cursor/index/sum zero and `end=records & 255`. Static steps updated that
storage through a real physical pointer argument, without the public
saved-state checks used in the preceding map-state prototype.

One- and two-call controls admitted at 4,006 and 4,173 processed instructions.
Complete 255-record runs using 255 one-visit calls or 64 four-visit calls admitted
at 106,431 and 189,535. Sixteen sixteen-visit calls and seven forty-visit calls
both stopped at 1,000,001 processed instructions. All 24,576 native and 16,384
admitted BPF final comparisons matched; failed BPF forms never executed.
Raw remains compressed under
`results/proto-bpf-private-record-continuation-20261010/`; the report and adjacent
CSVs cover verdicts, state counters, code differences and execution counts.

## What the logs establish

The two failed programs exhaust work while exploring nested caller/step/
dispatcher paths, before independent global recurrence validation. Neither
reports the unbounded command cursor seen when unchecked public map state was
reloaded. The 4/16/40 forms have identical emitted instruction structure; only
the step and caller bound immediates differ. Larger steps reduce call count but
do not reduce verification work in these measurements. Failure counters reveal
only the explored prefix, not total eventual work or a general threshold.

Steps retain one physical pointer argument and static BTF linkage, so the
private-state result is not the constant-address argument specialization seen
in the map fixture. Caller frames are 24 bytes; steps use 8 or 24 bytes. This is
contextual verification of scalar fields in caller-owned stack storage, not an
independently verified pointer/field-authority contract.

## Consequence

Keep source-established address ranges distinct from the amount of exploration
needed to verify repeated calls. Public reloads need an explicit valid-state
domain; these initialized private calls can retain useful ranges, but do not
reset the caller's work budget. Stopping after completion could change that
work and needs its own measurement. The current outer loops always make their
fixed number of calls, including no-op calls after completion.

[Design Execution and Verification](../design.md) own faithful bounded steps
and unchanged stock semantics. This fixture changes storage and invocation
boundaries, so comparison with checked syscall re-entry is not a controlled
splitting-cost estimate. It measures final arithmetic state only: no timings,
intermediate effects, fault/concurrency proof, Linux context rule, product
lowering or WK gain follows.

Related: [public cursor domain](px2-bpf-continuation-needs-cursor-domain.md),
[native continuation costs](px2-native-continuation-size-and-cost.md),
[bounded-step context](bounded-step-context-and-cost.md).
