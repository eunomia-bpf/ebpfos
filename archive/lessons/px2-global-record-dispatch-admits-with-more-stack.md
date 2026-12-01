# Global record dispatch admits the four-visit loop with more caller stack

Moving a repeated dispatch into a real global function changes stock admission,
while adding calls and increasing the caller's compiler frame.

## What happened

On 2026-10-10, [abe20a99](https://github.com/eunomia-bpf/ebpfos/commit/abe20a990e7f99683548161e9a14c9bccdf6d76f)
published this source-factoring control.

The [outlining prototype](../experiments/proto/archive/loops/bpf-loop-four-outline-dispatch/README.md)
compares inline and global-noinline eight-target record selection in the same
bound-40 remainder-last four-visit walk. Shared recurrence bodies, source visit
order and overflow flags remain. One real KVM guest runs stock Linux 7.1.8 #10
verifier/JIT/budgets unchanged; Clang 18.1.3/LLVM 18 emits BPF v3.

Inline repeats the preceding work-limit rejection: 1,000,001 processed
instructions, total states 36,846, peak 1,425, maximum per instruction 52.
Global dispatch admits at 7,018, total 177, peak 142, maximum 7. All mark_read
counters are zero. [The control](../experiments/proto/archive/loops/bpf-loop-four-outline-dispatch/control.csv)
reproduces prior inline text, relocations and counters. Rejected work covers a
stopped prefix, so its difference is not a completed-proof cost comparison.
All 656 admitted BPF and 1,312 separate native cases match the independent
oracle over counts 0–40 and four command patterns. Final snapshots are bounded
checks, not proof of all intermediate writes, faults, concurrency or Linux behavior.

Raw: `results/proto-bpf-loop-four-outline-dispatch-20261010/`; control comparisons
also cite the preceding tenth-group raw. The linked analyses and adjacent CSV
retain key data; compressed complete compiler/KVM output and stock logs remain.
No timing, re-entry cost or WK gain.

## Root cause

The outlined callee receives a 32-bit scalar, masks its index internally, reads
the record and calls one of eight global recurrence bodies. [Fixture BTF](../experiments/proto/archive/loops/bpf-loop-four-outline-dispatch/btf-functions.csv)
confirms global linkage, integer argument and return. Stock global-call analysis
checks argument types and separately verifies each reachable global function;
its caller sees an unknown scalar return. The preserved stock source explains
that model. Successful level-one logs retain only final statistics and the last
recurrence's safe message, not detailed dispatch states or per-function work.

Entry text shrinks from 330 to 123 BPF slots; the global dispatch adds 32 slots.
Entry branches/call sites fall from 62/56 to 13/7; dispatch adds 7/8. Caller
frame grows from 40 to 48 bytes despite static stack loads/stores falling from
15/7 to 9/6. Dispatch and recurrence compiler frames are zero. This comparison
changes both factoring and the verification boundary, so it cannot isolate
one contribution. A static noinline control is the next question.

## Options and trade-offs

Keeping inline selection avoids an extra dynamic call but exhausts the
measured stock work budget. A real global callee provides independent
verification only if its own arguments suffice for safety; this fixture
bounds its index inside that callee. Outlining costs an additional call-depth
edge and caller frame space, while reducing repeated text and measured work.
The compiler effort for a Linux rule includes preserving every visit, exit
and effect and establishing the callee contract; the fixture supplies no
automatic rule. Raising budgets or adding arbitrary source bounds would
conflict with [Design P2/P3/P4](../../docs/design.md). [Measured choices](../experiments/proto/archive/loops/bpf-loop-four-outline-dispatch/README.md).

The admitted program loads 747 slots and JIT 4,296 bytes. Entry and dispatch
JIT sizes are 596/156 bytes; the eight recurrence bodies remain 443 each.
Rejected inline has no JIT result. Every visit adds one BPF-to-BPF call and one
call-depth edge by emitted structure; count 40 derives 80 calls instead of 40.
Those counts are not instrumented timings. Native dispatch has eight direct
tail transfers, while the BPF JIT retains eight calls and a return. Neither
smaller text nor fewer static call sites establishes lower cycle cost.

## Decision and rule location

Keep this as a prototype result. [Design](../../docs/design.md) owns faithful automatic
compilation, global versus caller-context subprograms and unchanged limits;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution evidence. No generic lowering or WK
fix follows. [The preceding lesson](px2-four-last-hits-work-limit-at-40.md)
records the original observed work boundary.

## Notice it early

Measure actual linkage and stock work alongside code, caller frame and emitted
call structure. Separate admission from performance, and use a static outlined
control before attributing all savings to independent global verification.

## Related lessons

[Static/global linkage](px2-static-record-dispatch-admits-with-more-work.md),
[the inline work boundary](px2-four-last-hits-work-limit-at-40.md),
[global argument obligations](px2-global-loop-caller-bounds.md).
