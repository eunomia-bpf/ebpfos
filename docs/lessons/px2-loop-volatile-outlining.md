# Shared volatile steps saved text but changed proof costs

Outlining an effectful step can shrink generated code while increasing
caller-context verification work. Prototype-based verification can reduce
processed work for that same source change while increasing state counts.
Neither result measures execution latency.

## What happened

On 2026-10-10 [df0a7bcb](https://github.com/eunomia-bpf/ebpfos/commit/df0a7bcb)'s
[prototype and analysis](../../experiments/proto/archive/loops/loop-volatile-outlining/README.md)
and [eight-row CSV](../../experiments/proto/archive/loops/loop-volatile-outlining/results.csv)
recorded unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM, using
LLVM 18.1.3/O2/BPF v3. Raw:
`results/proto-loop-volatile-outlining-20261010/`.

Eight controls compare inline/shared noinline steps in a bounded,
sixteen-step grouped recurrence, ascending/reversed caller masks and
static/global linkage for both retained functions. Every source step
includes a volatile map-field write. All eight load and match 65,536
native final-value comparisons; no verifier limit changes or product
lowerings were involved.

Outlining shrinks the recurrence from 123 to 83 BPF slots and adds a
seven-slot helper. Combined helpers shrink to 90 slots; whole programs
185→152; JIT text 993→727 bytes. Thirty-one retained call sites share one
volatile store site rather than thirty-one inlined sites. Each executed
step now requires a direct call, argument move and its own map load.

Static processed work grows 1,108→2,306 with ascending caller masks and
899→1,831 with reversed masks; total/peak states grow 28/26→227/224 and
21/20→135/135. Global processed work falls 519→409 for either mask order,
while total/peak states grow 14/14→45/45. All processed limits stay
1,000,000; no stock limit is reached. No execution cycles or verification
time were measured.

## Root cause

The source change retains the intermediate writes and shares their code.
The stock static/global verification models differ: static calls are
checked with caller state, globals against prototypes. The measured
outlining benefit depends on that choice. Named emitted sizes and loaded
function/call layout establish that the calls and shared helper survived
compilation. These observations do not isolate a particular pruning cause.

## Options and trade-offs

Inlining avoids per-step ABI work and hoists the main map load, at the cost
of duplicated text. Outlining saves 26.8% JIT text here but adds runtime
calls and map loads; its static proof cost roughly doubles. Global helpers
cut processed work here but need valid independent argument contracts in
real Linux closures. Sharing a whole group could reduce call frequency
and needs a separate control. Dropping intermediate writes would change
source behavior. These choices fit [Design P2–P4/P6](../design.md).

## Decision and rule location

No generic outlining rule, speed benefit or WK gain follows from this
toy control. [Design](../design.md) owns faithful compilation and component
inlining; [AGENTS.md](../../AGENTS.md) owns unchanged verifier semantics
and execution evidence. Final field values do not count dynamic store
events or prove their complete ordering, faults or concurrent effects.

## Notice it early

Compare combined helper and whole-program sizes, retain actual call sites,
report processed work and states separately, and measure runtime before
choosing hot call boundaries. Level-one named successes can reset between
global checks; whole-load admission is a different observation.

## Related lessons

[Volatile grouping](px2-loop-volatile-grouping.md),
[whole-group outlining](px2-loop-volatile-group-outlining.md),
[cold outlining](px2-cold-outlining-proof-work.md),
[call-live spills](px2-call-live-value-spills.md),
[named global attribution](global-verification-attribution.md),
[store events versus final values](store-event-versus-final-value.md).
