# Shared volatile steps saved text but changed proof costs

Outlining an effectful step can shrink generated code while increasing
caller-context verification work. Prototype-based verification can reduce
processed work for that same source change while increasing state counts.
Neither result measures execution latency.

## What happened

On 2026-10-10 [df0a7bcb](https://github.com/eunomia-bpf/ebpfos/commit/df0a7bcb)'s
[prototype and analysis](../../experiments/proto/archive/loops/loop-volatile-outlining/analysis.md)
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
source behavior. These choices fit [Design P2–P4/P6](../../docs/design.md).

## Decision and rule location

No generic outlining rule, speed benefit or WK gain follows from this
toy control. [Design](../../docs/design.md) owns faithful compilation and component
inlining; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged verifier semantics
and execution evidence. Final field values do not count dynamic store
events or prove their complete ordering, faults or concurrent effects.

## Notice it early

Compare combined helper and whole-program sizes, retain actual call sites,
report processed work and states separately, and measure runtime before
choosing hot call boundaries. Level-one named successes can reset between
global checks; whole-load admission is a different observation.

## Related lessons

[Volatile grouping](px2-loop-wide-grouping.md#px2-loop-volatile-grouping),
[whole-group outlining](px2-loop-volatile-outlining.md#px2-loop-volatile-group-outlining),
[cold outlining](px2-cold-outlining-proof-work.md),
[call-live spills](px2-call-live-value-spills.md),
[named global attribution](global-verification-attribution.md),
[store events versus final values](store-event-versus-final-value.md).

<a id="px2-loop-volatile-group-outlining"></a>

<a id="px2-loop-volatile-group-outlining-a-larger-shared-effectful-body-reduced-proof-work-while-growing-text"></a>

# A larger shared effectful body reduced proof work while growing text

The granularity of a shared function matters. Sharing a sixteen-step
effectful group can reduce caller-context and prototype-based verification
work relative to sharing each step, but requires more generated text.
Neither code counts nor verifier counters establish a runtime speedup.

<a id="px2-loop-volatile-group-outlining-what-happened"></a>

## What happened

The 2026-10-10 [947fd297](https://github.com/eunomia-bpf/ebpfos/commit/947fd297)
[prototype and analysis](../../experiments/proto/archive/loops/loop-volatile-group-outlining/analysis.md)
and [eight-row CSV](../../experiments/proto/archive/loops/loop-volatile-group-outlining/results.csv)
record unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM with
LLVM 18.1.3/O2/BPF v3. Raw:
`results/proto-loop-volatile-group-outlining-20261010/`.

Eight controls compare sixteen calls to a shared volatile step with one
call to a shared group that inlines all sixteen steps. Both use the same
step helper for remainders, count bound 127, ascending/reversed caller
masks and static/global linkage. All load and match 65,536 native result
and final-field comparisons; verifier budgets and semantics stay stock.

Recurrence code shrinks 83→53 slots. Adding a 52-slot group while keeping
the seven-slot step grows combined helpers 90→112 and whole programs
152→174; JIT text grows 727→907 bytes (24.8%). Retained recurrence call
sites fall 31→16, with one group call plus fifteen remainder sites. The
group contains sixteen volatile stores, and the step contains one.

Static processed work falls 2,306→1,221 with ascending masks and
1,831→943 with reversed masks; total/peak states fall 227/224→46/46 and
135/135→39/39. Global processed work falls 409→250 and total/peak states
45/45→19/19. No stock limit is reached. Loaded named function sizes and
call targets agree with emitted code and stock dump metadata.

For the exercised inputs, source helper-call totals fall 359,424→59,904
per case, with maximum 127→22 per trigger. These are input/source counts,
not measured dynamic events. A main group uses one direct call and one
map load rather than sixteen. Cycles and verification time are unmeasured.

<a id="px2-loop-volatile-group-outlining-root-cause"></a>

## Root cause

The change shares a larger straight-line body and removes fifteen
main-loop call sites while retaining all intermediate writes. Its extra
text duplicates step arithmetic across the group and remainder helper.
Fewer main-loop calls amortize ABI and address materialization work and
change verification structure. The evidence does not isolate a particular
pruning mechanism or assign a cycle price to either operation.

<a id="px2-loop-volatile-group-outlining-options-and-trade-offs"></a>

## Options and trade-offs

Sharing each step minimizes text here but repeats calls and map loads.
Sharing the group spends text and reduces processed work by 39–48% in
these controls. All-inline code avoids helper calls but duplicates more
text: the preceding control had 993 JIT bytes, versus 907 for the group
and 727 for the step. Retaining group and step helpers lets remainders
stay unchanged, but alternative remainder sharing needs its own control.
Choosing hot call boundaries requires actual timing. Dropping writes
would change source effects. These choices fit [Design P2–P4/P6](../../docs/design.md).

<a id="px2-loop-volatile-group-outlining-decision-and-rule-location"></a>

## Decision and rule location

The prototype adds no outlining rule, WK gain or claimed performance
improvement. [Design](../../docs/design.md) owns faithful compilation and component
inlining; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged stock verification
and execution evidence. Final-value checks and static store sites do not
establish complete event sequences, faults or concurrent effects.

<a id="px2-loop-volatile-group-outlining-notice-it-early"></a>

## Notice it early

Compare all functions' combined text, inspect retained call sites and
address loads, distinguish input-based call accounting from measured
events, and report processed work and states together. Keep remainder
handling and input coverage constant when studying the main loop.

<a id="px2-loop-volatile-group-outlining-related-lessons"></a>

## Related lessons

[Single-step outlining](px2-loop-volatile-outlining.md),
[volatile grouping](px2-loop-wide-grouping.md#px2-loop-volatile-grouping),
[public call dumps](px2-public-call-dump.md),
[performance attribution](performance-attribution.md),
[store events versus final values](store-event-versus-final-value.md).

The all-inline comparison is across the preceding published run; the current experiment executed only shared-step/shared-group pairs. The [analysis](../../experiments/proto/archive/loops/loop-volatile-group-outlining/analysis.md) retains that distinction, actual loaded layouts and all per-case comparison counts. Global level-one logs name only the last checked function; their whole-load success does not supply a per-function independent-admission inventory.
