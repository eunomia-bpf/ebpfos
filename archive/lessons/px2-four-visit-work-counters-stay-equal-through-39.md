# Four-visit work counters stayed equal through bound 39

The remainder-last form admitted additional remainder cases without increasing
measured verification work within the same maximum number of full groups.

## What happened

On 2026-10-10, [86b963de](https://github.com/eunomia-bpf/ebpfos/commit/86b963de2bf4614c487835fe6a65b948ae3ff752)
published these next-bound controls.

The [next-bounds prototype](../experiments/proto/archive/loops/bpf-loop-four-next-bounds/README.md)
changes only guards to 37/38/39 for first/last remainder placement in four-visit
pointer walks. The fixture body and compiler flags remain unchanged. Clang
18.1.3/LLVM 18 compiles BPF v3 with `-fno-strict-overflow`; separate native builds
retain the same flag. One real KVM guest runs stock Linux 7.1.8 #10 verifier,
JIT and budgets unchanged.

Last placement admits all three: 918,727 processed instructions, total states
34,150, peak 1,481, maximum per instruction 50, mark_read 0. First placement
rejects all three at 1,000,001 against limit 1,000,000, total 29,088, peak 1,208,
maximum 53. [The 36–39 series](../experiments/proto/archive/loops/bpf-loop-four-next-bounds/bound-series.csv)
retains current and preceding key data: each form's counters stay identical
through those bounds. Failed counters cover stopped prefixes, not complete proofs.

All 1,872 admitted BPF and 3,744 separate native checks match an independent
oracle. BPF counts 37/38/39 execute in 48/32/16 checks, covering each additional
remainder; rejected first-form BPF never executes. Final snapshots are bounded
checks, not proof of all intermediate writes, faults, concurrency or Linux
behavior. No timing, re-entry cost or WK gain.
Raw: `results/proto-bpf-loop-four-next-bounds-20261010/`; series/comparisons also
cite the preceding placement raw. Linked analyses and adjacent CSV retain key
data; compressed complete compiler/guest output and stock logs remain.

## Root cause

Bounds 36–39 permit at most nine full groups; the remainder at each maximum count changes
from zero through three. [Saved first-form states](../experiments/proto/archive/loops/bpf-loop-four-next-bounds/loop-code.csv)
retain distinct guard bounds 37/38/39 but identical first quotient range 1–9,
decrement 0–8 and continuation 1–8. That source arithmetic and those selected
states are consistent with the measured equal-counter range. They do not isolate
one pruning cause or establish that the verifier ignores every remainder relation.
Successful last logs retain only statistics, so no successful-state trace is claimed.

Within each form versus current bound 38 and preceding 36, only guard bytes 76/84
differ; relocations agree. Entry sizes remain 338/330 BPF slots, frames 32/40
bytes and static stack loads/stores 7/5 versus 15/7. The next last-form rejection
boundary is unmeasured; admission through 39 supplies no claim above it.

## Options and trade-offs

Measuring each remainder class costs additional scoped loads and execution
but tests whether the preceding result extends within the same group count.
Extrapolating from code size or bound 36 would save experiment effort while
leaving the actual stock verdict unknown. Keeping unchanged limits and source
effect order fits [Design Compilation/Verification](../../docs/design.md); the result
does not justify imposing a smaller bound on Linux or a generic grouping rule.
[Measured scope](../experiments/proto/archive/loops/bpf-loop-four-next-bounds/README.md).

Admitted last entries retain 922 loaded slots and JIT 5,036 total/1,492 entry
bytes. First entries have no loaded/JIT sizes because admission fails. Additional
source work does not imply more verification work or equal CPU time. Bounds
40/41/42, permitting a tenth full group, are a next small question with all limits
unchanged. No bound is imposed on Linux.

## Decision and rule location

Keep this as a prototype fact. [Design](../../docs/design.md) owns faithful compilation
and the current verifier rules; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns real execution
evidence. [The placement lesson](px2-four-remainder-last-admits-with-more-stack.md)
records the preceding source-shape comparison. No generic lowering or WK fix follows.

## Notice it early

Record exact guard bounds, group/remainder shapes, ordinary compiler output and
stock stopping causes. Measure newly admitted input lengths and retain the actual
counter series; do not extrapolate a boundary from a run of equal counters.

## Related lessons

[Remainder placement](px2-four-remainder-last-admits-with-more-stack.md),
[the tenth group](px2-four-last-hits-work-limit-at-40.md),
[repeated loop checking](px2-repeated-loop-proof-work.md).
