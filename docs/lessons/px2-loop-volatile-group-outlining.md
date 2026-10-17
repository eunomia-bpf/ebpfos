# A larger shared effectful body reduced proof work while growing text

The granularity of a shared function matters. Sharing a sixteen-step
effectful group can reduce caller-context and prototype-based verification
work relative to sharing each step, but requires more generated text.
Neither code counts nor verifier counters establish a runtime speedup.

## What happened

The 2026-10-10 [947fd297](https://github.com/eunomia-bpf/ebpfos/commit/947fd297)
[prototype and analysis](../../experiments/proto/archive/loops/loop-volatile-group-outlining/README.md)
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

## Root cause

The change shares a larger straight-line body and removes fifteen
main-loop call sites while retaining all intermediate writes. Its extra
text duplicates step arithmetic across the group and remainder helper.
Fewer main-loop calls amortize ABI and address materialization work and
change verification structure. The evidence does not isolate a particular
pruning mechanism or assign a cycle price to either operation.

## Options and trade-offs

Sharing each step minimizes text here but repeats calls and map loads.
Sharing the group spends text and reduces processed work by 39–48% in
these controls. All-inline code avoids helper calls but duplicates more
text: the preceding control had 993 JIT bytes, versus 907 for the group
and 727 for the step. Retaining group and step helpers lets remainders
stay unchanged, but alternative remainder sharing needs its own control.
Choosing hot call boundaries requires actual timing. Dropping writes
would change source effects. These choices fit [Design P2–P4/P6](../design.md).

## Decision and rule location

The prototype adds no outlining rule, WK gain or claimed performance
improvement. [Design](../design.md) owns faithful compilation and component
inlining; [AGENTS.md](../../AGENTS.md) owns unchanged stock verification
and execution evidence. Final-value checks and static store sites do not
establish complete event sequences, faults or concurrent effects.

## Notice it early

Compare all functions' combined text, inspect retained call sites and
address loads, distinguish input-based call accounting from measured
events, and report processed work and states together. Keep remainder
handling and input coverage constant when studying the main loop.

## Related lessons

[Single-step outlining](px2-loop-volatile-outlining.md),
[volatile grouping](px2-loop-volatile-grouping.md),
[public call dumps](px2-public-call-dump.md),
[performance attribution](performance-attribution.md),
[store events versus final values](store-event-versus-final-value.md).

The all-inline comparison is across the preceding published run; the current experiment executed only shared-step/shared-group pairs. The [analysis](../../experiments/proto/archive/loops/loop-volatile-group-outlining/README.md) retains that distinction, actual loaded layouts and all per-case comparison counts. Global level-one logs name only the last checked function; their whole-load success does not supply a per-function independent-admission inventory.
