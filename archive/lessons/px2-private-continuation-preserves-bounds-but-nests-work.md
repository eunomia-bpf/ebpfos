# Private continuation bounds survive calls, but verification work still nests

An initialized stack continuation can preserve useful address bounds through
static function calls. Moving work into those functions does not give each call
an independent stock-verifier budget.

## What happened

On 2026-10-10 [e858b05f6](https://github.com/eunomia-bpf/ebpfos/commit/e858b05f6) published
the [private record-loop prototype](../experiments/proto/archive/loops/bpf-private-record-continuation/README.md), which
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

## Root cause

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

The admitted full-one/full-four forms have 690/709 instruction slots and 4,046/4,111 JIT bytes; each has 11 functions. These are loaded code sizes, not processed verifier work. All 4/16/40 variants retain the same object structure except the step/caller bound immediates. **Inference:** shrinking the number of direct calls alone does not bound the nested exploration of each larger loop. The two failures are work-limited explored prefixes; their exact eventual totals remain unknown. [Code, counters and failure traces](../experiments/proto/archive/loops/bpf-private-record-continuation/README.md).

## Options and trade-offs

Keeping initialized private state in caller-owned stack storage preserves the source-established ranges across the measured contextual calls, avoiding the public map fixture's entry checks. It still pays nested verification and uses active stack frames. Public re-entry lets each separately loaded step establish its own domain, but transport, intermediate progress, context and faithful Linux behavior require proof; it is not an isolated faster alternative here. One/four-visit direct calls admit full runs with more call opportunities, while sixteen/forty reduce fixed call counts but exhaust unchanged work limits. Stopping calls at completion is an untested option in this source snapshot. Global independent contracts may reduce repeated contextual work, but these static steps supply no such contract. These choices fit [Design P3/P4 Execution](../../docs/design.md) only when source events, ordering and continuation context are preserved; the fixture has no timing, fault or intermediate-effect comparison. Hiding loop structure is prohibited by [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Decision and rule location

Keep source-established address ranges distinct from the amount of exploration
needed to verify repeated calls. Public reloads need an explicit valid-state
domain; these initialized private calls can retain useful ranges, but do not
reset the caller's work budget. Stopping after completion could change that
work and needs its own measurement. The current outer loops always make their
fixed number of calls, including no-op calls after completion.

[Design Execution and Verification](../../docs/design.md) own faithful bounded steps
and unchanged stock semantics. This fixture changes storage and invocation
boundaries, so comparison with checked syscall re-entry is not a controlled
splitting-cost estimate. It measures final arithmetic state only: no timings,
intermediate effects, fault/concurrency proof, Linux context rule, product
lowering or WK gain follows.

The producer retains admitted small-step forms and both rejected larger forms without executing the latter. [Design Verification/Execution](../../docs/design.md) owns the current requirement; this observation selects no product step size or runtime state layout. [Archived data assessment](../history/data/proto-bpf-private-record-continuation-20261010.md).

## Notice it early

Check initialized-state bounds, physical pointer signatures, BTF linkage, active frame costs and caller exploration separately. Vary both step quantum and call count, retain full failing logs, and identify whether the actual stop is a memory rejection, nested work limit or independent-global phase. Compare every final continuation field; do not infer intermediate effects or CPU cost from a matching final sum. [Admission and execution extracts](../experiments/proto/archive/loops/bpf-private-record-continuation/README.md).

## Related lessons

[Public cursor domain](px2-bpf-continuation-needs-cursor-domain.md),
[native continuation costs](px2-native-continuation-size-and-cost.md),
[bounded-step context](bounded-step-context-and-cost.md).
