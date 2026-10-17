# Static outlined dispatch reaches the work limit at the eleventh group

Equal-size outlined loops can have different admission boundaries when their
callees use caller-context versus independent global verification.

## What happened

On 2026-10-10, [ad0fb6e5](https://github.com/eunomia-bpf/ebpfos/commit/ad0fb6e5d90636df39ddabf297b998aa59fe84f5)
published these adjacent-bound controls.

The [eleventh-group prototype](../../experiments/proto/archive/loops/bpf-loop-four-eleventh-group/README.md)
tests static/global noinline dispatch at adjacent bounds 43 and 44. Only guard
bounds and private dispatcher names change from the preceding bound-40 setup.
One real KVM guest runs stock Linux 7.1.8 #10 verifier/JIT/budgets unchanged;
Clang 18.1.3/LLVM 18 emits BPF v3 with the kernel overflow flag.

Static 43 admits at 919,704 work instructions, total states 41,760, peak 1,732,
maximum per instruction 68. Static 44 rejects at 1,000,001 against 1,000,000,
total 45,431, peak 1,661, maximum 67. Global admits both: 7,018/7,660 work,
total 177/199, peak 142/150, maximum seven. All mark_read counters are zero.
[The six-row series](../../experiments/proto/archive/loops/bpf-loop-four-eleventh-group/bound-series.csv)
includes the preceding bound 40; each linkage's 43 counters reproduce 40.
Guards 41/42 are not separately compiled. The adjacent 43/44 boundary applies
to this fixture/compiler/verifier pair, not Linux generally.

All 2,128 admitted BPF and 2,848 separate native checks match an independent
oracle. BPF count 44 executes only in global linkage (16 cases); static 44 BPF
never executes. Final snapshots are bounded checks, not proof of every write,
fault, concurrency or Linux behavior. No timing, re-entry cost or WK gain.
Raw: `results/proto-bpf-loop-four-eleventh-group-20261010/`; series/comparisons
also cite preceding static-dispatch raw. Linked analyses and adjacent CSV retain
key data; compressed complete compiler/KVM output, stock logs and dumps remain.

## Root cause

Bound 43 permits ten full groups; 44 permits eleven. The failed static trace
retains count 1–44, quotient 1–11, decrement 0–10 and continuation 1–10. Its
reported stopping cause is work exhaustion, while accumulating sums at a stack
load, not a reported unbounded loop or stack overflow. These are selected states,
not a proof of one pruning mechanism. Successful logs contain only final
statistics and the last recurrence's safe message.

[Compiler text](../../experiments/proto/archive/loops/bpf-loop-four-eleventh-group/control.csv)
changes only guard bytes 76/84 relative to the preceding bound 40; relocations
agree within each linkage. Within each bound entry bytes match across linkages,
as do all dispatcher bytes. Entry target relocation names and BTF linkage
retain the real distinction. Entries remain 123 slots and 48-byte frames;
dispatchers 32 slots and zero-byte frames. Lower peak states than an admitted
control do not predict whether completed work fits.

## Options and trade-offs

Stopping at the admitted static bound saves experiment effort but cannot
locate its next work boundary. Testing the adjacent next full group exposes
that boundary without modifying Linux or the verifier. Independent globals
retain much more measured headroom at the cost of an argument contract;
static callees can retain caller facts. Both have identical compiler frames
and the same emitted call structure here. Moving pointer facts across such
a boundary requires further compiler analysis; no generic pointer rule or
runtime cost is established. [Measured alternatives](../../experiments/proto/archive/loops/bpf-loop-four-eleventh-group/README.md),
[Design Compilation/Verification](../design.md).

Global 44 adds only 642 completed work instructions, 22 total states and eight
peak states versus 43. Static adds 80,297 work and 3,671 total states before
its budget stops it; that failed prefix is not a complete verification cost.
Three admitted programs load 747 slots and JIT 4,296 bytes each. Rejected
static 44 has no loaded/JIT result. Emitted call structure and native tail
transfers do not establish cycle costs.

Independent global verification leaves substantial room here, but the global
callee must still be safe for its own scalar arguments. Moving pointer or range
facts across a boundary is a separate question; this source mask is part of the
fixture, not a proposed Linux bound or repair.

## Decision and rule location

Keep this as a measured prototype fact. [Design](../design.md) owns faithful
compilation and unchanged limits; [AGENTS.md](../../AGENTS.md) owns execution
evidence. [The preceding linkage lesson](px2-static-record-dispatch-admits-with-more-work.md)
records the completed-work gap at 40. No generic lowering or WK fix follows.

## Notice it early

Test the next full group, retain both real stopping causes and finite loop facts,
and separate completed work from capped failures. Short text, small stack and
lower peak states are insufficient to locate a verification work boundary.

## Related lessons

[Completed linkage work at 40](px2-static-record-dispatch-admits-with-more-work.md),
[initial global outlining](px2-global-record-dispatch-admits-with-more-stack.md),
[inline rejection at 40](px2-four-last-hits-work-limit-at-40.md).
