# Static outlined dispatch reaches the work limit at the eleventh group

Equal-size outlined loops can have different admission boundaries when their
callees use caller-context versus independent global verification.

## What happened

On 2026-10-10, [ad0fb6e5](https://github.com/eunomia-bpf/ebpfos/commit/ad0fb6e5d90636df39ddabf297b998aa59fe84f5)
published these adjacent-bound controls.

The [eleventh-group prototype](../experiments/proto/archive/loops/bpf-loop-four-eleventh-group/README.md)
tests static/global noinline dispatch at adjacent bounds 43 and 44. Only guard
bounds and private dispatcher names change from the preceding bound-40 setup.
One real KVM guest runs stock Linux 7.1.8 #10 verifier/JIT/budgets unchanged;
Clang 18.1.3/LLVM 18 emits BPF v3 with the kernel overflow flag.

Static 43 admits at 919,704 work instructions, total states 41,760, peak 1,732,
maximum per instruction 68. Static 44 rejects at 1,000,001 against 1,000,000,
total 45,431, peak 1,661, maximum 67. Global admits both: 7,018/7,660 work,
total 177/199, peak 142/150, maximum seven. All mark_read counters are zero.
[The six-row series](../experiments/proto/archive/loops/bpf-loop-four-eleventh-group/bound-series.csv)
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

[Compiler text](../experiments/proto/archive/loops/bpf-loop-four-eleventh-group/control.csv)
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
runtime cost is established. [Measured alternatives](../experiments/proto/archive/loops/bpf-loop-four-eleventh-group/README.md),
[Design Compilation/Verification](../../docs/design.md).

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

Keep this as a measured prototype fact. [Design](../../docs/design.md) owns faithful
compilation and unchanged limits; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution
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

<a id="px2-static-pointer-dispatch-eleventh-group-limit"></a>

<a id="px2-static-pointer-dispatch-eleventh-group-limit-static-record-pointer-dispatch-exhausts-work-at-the-eleventh-group"></a>

# Static record-pointer dispatch exhausts work at the eleventh group

A pointer interface and small emitted frames can preserve a finite loop's
meaning while its caller-context verification still exhausts stock work.
The 2026-10-10 adjacent-bound control finds this at 43/44, rather than deriving
admission from instruction size or peak states.
[Published control](https://github.com/eunomia-bpf/ebpfos/commit/d7c2fcf09cc89f9ed0abd1ed40245a7815cb46d4).

<a id="px2-static-pointer-dispatch-eleventh-group-limit-what-happened"></a>

## What happened

The [bounds 41–44 prototype](../experiments/proto/archive/loops/bpf-loop-record-static-eleventh-group/README.md)
ran four static pointer-dispatch entries on stock Linux 7.1.8 #10 in one-vCPU
KVM. Bounds 41, 42 and 43 admitted with identical aggregate counters:
889,951 processed instructions, 42,774 total states, 1,741 peak states and
maximum 60 states/instruction. Bound 44 failed at 1,000,001 processed
instructions, 47,539 total states, 1,701 peak states and maximum 67.
All 2,064 admitted BPF and 2,784 native cases matched the bounded oracle.
Raw is compressed under
`results/proto-bpf-loop-record-static-eleventh-group-20261010/`; the report
and adjacent CSVs retain verdicts, failure excerpts, code, signatures and checks.

<a id="px2-static-pointer-dispatch-eleventh-group-limit-root-cause"></a>

## Root cause

Allowing eleven full four-visit groups crosses the observed 43/44 admission
boundary. Only two guard immediate bytes differ, with equal entry relocations
and identical dispatcher bytes/relocations. All four dispatchers retain their
one physical record-pointer argument and static BTF linkage. Caller frames
remain 40 bytes; dispatcher frames remain zero. Historical bound 40 matches
the completed 41–43 counters. The aggregate plateau does not reveal the
verifier's detailed pruning behavior or establish monotonicity in general.

The complete 130,762-byte failure log stops inside the static dispatcher at
slot 174 calling global `inline_rec2`, after entering from caller slot 47 with
record index 20 and selecting target 2. It reports stock work exhaustion,
without an invalid-memory diagnostic. Static dispatch is checked in caller
context. The opening `UNKNOWN` prototype diagnostic is not the final failure.
Successful logs retain aggregates rather than detailed successful traces.
Bound 44 is a stopped prefix, not a full verification cost; its lower peak
state count does not indicate a cheaper completed verification.

<a id="px2-static-pointer-dispatch-eleventh-group-limit-options-and-trade-offs"></a>

## Options and trade-offs

- Keep static pointer dispatch: natural source interface and caller-established
  access facts, with measured admission through 43. The eleventh full group
  still exceeds stock work; small frames do not remove that cost.
- Use independently checked globals: can share callee checking, but requires
  actual source-valid pointer contracts. The earlier nonnull global caller
  already exhausted work at 36, so that interface is no automatic repair.
- Compile faithful bounded steps: the [design](../../docs/design.md) permits re-entry
  when a full loop cannot fit. This needs explicit live-state, effects and
  execution-context preservation, adds compiler/runtime effort and may cost
  calls. No step implementation or timing is measured here. Raising limits
  or truncating source iterations cannot satisfy Linux fidelity and stock
  admission. These are design alternatives, not an attribution of detailed
  pruning to the retained aggregate logs.

<a id="px2-static-pointer-dispatch-eleventh-group-limit-notice-it-early"></a>

## Notice it early

Inspect processed work and the reached verification stage as well as generated
size, stack and state peaks. Static factoring can still make finite loops
exceed stock work. A natural pointer interface admitted the same measured
43 endpoint and failed the same 44 endpoint as the
[preceding scalar-index fixture](px2-static-dispatch-hits-work-limit-at-eleventh-group.md);
it did not remove this full-group boundary. Bounded-step execution and its
cost remain to be measured. No cycles, intermediate-write/fault/concurrency
proof, Linux lowering, workstream-U decision or WK admission gain follows.

<a id="px2-static-pointer-dispatch-eleventh-group-limit-decision-and-rule-location"></a>

## Decision and rule location

Faithful compilation, termination and unchanged stock budgets remain in
[design](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md).
The [prototype and CSVs](../experiments/proto/archive/loops/bpf-loop-record-static-eleventh-group/README.md)
own this adjacent-bound evidence; no Linux compiler rule was chosen by it.

<a id="px2-static-pointer-dispatch-eleventh-group-limit-related-lessons"></a>

## Related lessons

[The pointer form admitted the ninth group](px2-static-pointer-dispatch-admits-ninth-group.md);
[nonnull global contracts did not reduce caller work](px2-nonnull-contract-does-not-reduce-caller-work.md).
