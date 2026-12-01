# Remainder-last four-visit grouping hits the work limit at bound 40

A finite countdown and unchanged code size still exhaust stock verification
work when one more full group becomes possible.

## What happened

On 2026-10-10, [4006165c](https://github.com/eunomia-bpf/ebpfos/commit/4006165c79d7729d5f78709c11d432647ceccdb6)
published the repeated control and next three bounds.

The [tenth-group prototype](../experiments/proto/archive/loops/bpf-loop-four-tenth-group/README.md)
changes only guard bounds to 39/40/41/42 for remainder-last four-visit pointer
walks. Bound 39 repeats the preceding admission control. Clang 18.1.3/LLVM 18
compiles BPF v3 with `-fno-strict-overflow`; separate native entries use the same
flag. One real KVM guest runs stock Linux 7.1.8 #10 verifier/JIT/budgets unchanged.

Bound 39 admits at 918,727 processed instructions, total states 34,150, peak
1,481, maximum per instruction 50. Bounds 40/41/42 all reject at 1,000,001
against limit 1,000,000, total 36,846, peak 1,425, maximum 52. All mark_read
counters are zero. [The series](../experiments/proto/archive/loops/bpf-loop-four-tenth-group/bound-series.csv)
retains seven rows from two runs, including both controls at 39. The first
observed rejection in the measured last-placement range is 40. Failed work
counters cover stopped prefixes, not completed proofs.

All 640 admitted BPF checks, only at bound 39, and 2,656 separate native checks
match the independent oracle. Native counts 40/41/42 execute in 48/32/16 checks;
rejected BPF never executes. Final snapshots are bounded checks, not proof of
all intermediate writes, faults, concurrency or Linux behavior. No timing,
re-entry cost or WK gain. Raw: `results/proto-bpf-loop-four-tenth-group-20261010/`;
series/code comparisons also cite the preceding next-bounds raw. Linked analyses
and adjacent CSV retain key data; compressed complete compiler/guest output and
stock logs remain.

## Root cause

Bounds 40–42 permit ten full groups instead of nine. Selected failed states
retain guard counts 1–40/41/42, loop-entry counts 4–40/41/42, quotient 1–10,
decrement 0–9 and continuation 1–9. The stock stopping cause is verification
work exhaustion, not a reported unbounded loop, stack overflow or map access
error. Those selected states do not isolate a pruning cause or describe every
path. The successful control has only statistics, not a detailed state trace.

[Saved code](../experiments/proto/archive/loops/bpf-loop-four-tenth-group/loop-code.csv)
reproduces preceding bound 39's text and relocations byte for byte. Higher
bounds change only guard bytes 76/84; relocations agree. All entries retain 330
BPF slots, 319 instructions, 62 conditional branches, 56 call sites and a
40-byte frame with 15 static stack loads and seven stores. These static limits
leave substantial room while verification work reaches its limit. Rejected
entries even have lower peak states than the admitted control.

## Options and trade-offs

Continuing inline dispatch keeps the source organization and modest code/frame
sizes, but fails these stock work limits. Ordinary separately verified functions
can change repeated checking at the cost of call ABI and stack obligations;
their effect/order argument still belongs to the compiler. Capping Linux work
would lose semantic fidelity, and higher verifier budgets would violate
[Design Verification](../../docs/design.md). The [report](../experiments/proto/archive/loops/bpf-loop-four-tenth-group/README.md)
measures neither an outlined alternative nor runtime performance.

The admitted control loads 922 slots and JIT 5,036 total/1,492 entry bytes.
Rejected entries have no loaded/JIT size or execution timing. Outlining dispatch
into a separately verified scalar-argument function is a next small question:
it may reduce repeated verification but adds calls and changes stack use. That
has not been measured here. No source bound is imposed on Linux.

## Decision and rule location

Keep this as a fixture/compiler/verifier fact. [Design](../../docs/design.md) owns
faithful compilation and the current verifier rules; [CONTRIBUTING.md](../../CONTRIBUTING.md)
owns real execution evidence. [The preceding lesson](px2-four-visit-work-counters-stay-equal-through-39.md)
records equal work counters through 39. No generic lowering or WK fix follows.

## Notice it early

Retain actual work counters and stock stopping causes across the next possible
full group. Neither short text, small stack, finite bounds nor lower peak
states alone establishes that a program fits the verifier's work budget.

## Related lessons

[Equal counters through 39](px2-four-visit-work-counters-stay-equal-through-39.md),
[larger frames with successful admission](px2-four-remainder-last-admits-with-more-stack.md),
[global callee bounds](px2-global-loop-caller-bounds.md).
