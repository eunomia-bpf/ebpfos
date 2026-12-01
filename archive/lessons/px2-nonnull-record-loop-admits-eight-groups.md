# Nonnull record dispatch admitted eight groups and exhausted work at nine

At a smaller bound, an independently verified record-pointer dispatcher can
admit the complete loop while costing much more work than scalar addressing.

## What happened

On 2026-10-10, [eafe40c2](https://github.com/eunomia-bpf/ebpfos/commit/eafe40c20dc32ab3f46f415fad7b8706daca327d)
published the [smaller-bound prototype](../experiments/proto/archive/loops/bpf-loop-record-pointer-smaller-bounds/README.md), which
paired global scalar-index and stock nonnull record-pointer interfaces at bounds
32 and 36. Canonical stock Linux 7.1.8 #10 in one-vCPU KVM admitted pointer-32
at 576,971 processed instructions, versus 6,283 for index-32. Pointer-36 exhausted
work at 1,000,001 in the caller before independent dispatcher checking; index-36
admitted at 6,619. All accepted programs matched 1,648 bounded cases; all four
native forms matched 2,240. Raw is compressed under
`results/proto-bpf-loop-record-pointer-smaller-bounds-20261010/`; report and
adjacent CSV retain verdicts, failure states, code/BTF and native comparisons.

## Root cause

The completed bound-32 comparison adds 570,688 processed instructions, 20,869
total states and 139 peak states for the pointer interface. It adds 23 loaded
slots/92 JIT bytes while shrinking the caller frame eight bytes. Address
formation moves from one callee into seven caller sites; code and call contracts
both change, so argument checking alone is not isolated. Within each interface,
only two guard immediate bytes change between 32, 36 and historical 40, with
equal relocation tuples. The pointer-36 failure ends while forming a record
address at caller slot 124, not on a null-pointer read.

Bounds 33–35 were not tested in this first run; its bracket alone supplies no
exact threshold or general monotonicity result. The later
[remainder control](px2-record-pointer-remainders-keep-verifier-work.md)
admits all three with the same aggregate work; that later evidence is distinct.
Successful logs retain aggregate work and the last recurrence's safe
message, not per-function work attribution or a detailed pruning explanation.
The pointer-36 counter is a failed prefix, unlike completed bound-32 checking.

## Options and trade-offs

A source-justified stock nonnull contract permits record reads, but caller loop
cost remains a separate question. Scalar addressing admits both bounds cheaply
here while changing the physical interface; a compiler needs a source-equality
argument before choosing it for Linux. Smaller callee text and stack frames do
not predict verifier work. Another scoped boundary test can resolve the missing
33–35 outcomes without changing budgets. No cycles, Linux lowering or WK gain
were measured.

Keeping pointer addressing in the caller preserves this explicit interface
but spends more verifier work. Moving it into the scalar callee costs different
machine instructions and requires an exact source-equivalence argument.
Static caller-context checking is another option with different work and
specialization behavior. Measured smaller frames do not establish better runtime
performance. P2–P4/P6 in [design](../../docs/design.md) requires generic faithful
lowering, unchanged stock limits and measured code quality.

## Decision and rule location

Faithful compilation and stock semantics remain in [design](../../docs/design.md) and
[CONTRIBUTING.md](../../CONTRIBUTING.md).
This fixture selects no Linux transformation and changes no product rule.

## Notice it early

Measure completed verification, failed prefixes, frames and text separately.
Test adjacent bounds and retain the precise instruction at the first rejection
before blaming a callee contract or claiming a monotonic work threshold.

## Related lessons

[Nonnull did not reduce bound-40 caller work](px2-nonnull-contract-does-not-reduce-caller-work.md),
[isolated nonnull read](px2-global-record-pointer-needs-nonnull-contract.md),
[global scalar bounds](px2-global-loop-caller-bounds.md).
