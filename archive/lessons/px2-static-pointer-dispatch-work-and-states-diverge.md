# Static pointer dispatch used fewer instructions but more verifier states

A verification boundary can reduce processed instructions while retaining more
states. Choosing it from one resource count alone hides another compiler cost.

## What happened

On 2026-10-10, [aa0badb0](https://github.com/eunomia-bpf/ebpfos/commit/aa0badb0dcbc7cf9b89c9bf71ce57ba26d7814eb)
published the [bound-35 static/global prototype](../experiments/proto/archive/loops/bpf-loop-record-static-at-35/README.md), which
measured two admitted pointer interfaces in stock Linux 7.1.8 #10 on one-vCPU
KVM. Static dispatch used 497,877 processed instructions, versus 576,971 for
global nonnull dispatch. Static total/peak/max states were 25,925/1,494/52,
versus 21,024/275/24. All 1,152 BPF and 1,152 native bounded cases matched.
Raw is compressed under `results/proto-bpf-loop-record-static-at-35-20261010/`;
report and adjacent CSV retain verdicts, contracts, code and checks.

## Root cause

The completed static/global comparison reduces processed work by 79,094,
while increasing total states by 4,901 and peak states by 1,219. Both use
matching unlinked entry and dispatcher bytes, equal frames and equal loaded
slot/JIT sizes; entry relocations differ only by the dispatcher symbol.
The source pointer argument survives optimization in both bodies, unlike the
constant one-visit static specialization. BTF linkage is static zero versus
global one, and only the global carries the stock nonnull contract.

Static checking uses the actual caller context while global checking uses
its independent contract. This observation does not identify a particular
pruning mechanism: successful logs retain aggregate statistics and the last
recurrence's safe message, not detailed states or per-function work. The
comparison changes both verification boundary and contract; it is not merely
one metadata linkage flag. More states and fewer processed instructions can
coexist. Equal code sizes establish no runtime-cycle or JIT-byte result.

## Options and trade-offs

Global verification need not minimize every resource for pointer-rich callers.
Record processed instructions, total states, peak states and retained call
arguments separately before choosing a boundary. Here static has more work
budget remaining at 35 but retains far more states; the prior static bound-40
work is much higher. No general monotonicity or global/static ordering follows.
Any compiler choice still needs faithful source contracts and actual call facts.
No cycles, re-entry cost, Linux lowering, pointer chains, field authority,
workstream-U decision or WK gain was measured. Final bounded snapshots establish no
intermediate-write, fault or concurrent equivalence proof.

Keeping static dispatch retains caller facts and uses less processed work here,
but more retained states and potentially repeated checking across callers.
Independent global checking gives a reusable contract but requires every caller
to justify it and costs more processed work in this fixture. Splitting or
specializing the boundary changes code and demands a separate source argument.
P2–P4/P6/P9 in [design](../../docs/design.md) requires generic faithful compilation,
unchanged stock limits and measured whole-image/code costs; no resource ordering
or runtime speed follows from this one completed comparison.

## Decision and rule location

Faithful compilation and stock semantics stay in [design](../../docs/design.md) and
[CONTRIBUTING.md](../../CONTRIBUTING.md).
The prototype retains both completed verdicts; it selects no product boundary
or Linux annotation rule. Global/static placement must use actual source call
facts, not a universal preference inferred from these counts.

## Notice it early

Report processed instructions, total/peak states, physical arguments and frames
separately. Compare completed verdicts with compatible code and preserve the
successful log's attribution limits before naming a pruning explanation.

## Related lessons

[Static scalar dispatch cost much more work](px2-static-record-dispatch-admits-with-more-work.md),
[constant private specialization](px2-static-record-specialization-retains-pointer-btf.md),
[smaller caller revealed a nullable callee](px2-smaller-loop-reveals-nullable-global-callee.md).
