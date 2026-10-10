# Absolute warmup cost did not establish a relative dispatch-hint change

The [PX2 dispatch warmup prototype](../../experiments/proto/bpf-dispatch-warmup/README.md)
compared identical timed records after replayed and different warmup orders,
using the same six loaded BPF programs and machine addresses for both
histories. Ordinary Clang 18.1.3/LLVM 18 BPF v3 and unchanged canonical Linux
7.1.8 verifier/JIT ran in one KVM guest. All six programs admitted; 4,848
BPF timed batches and 404 separately run untimed native C batches matched
an independent single-step oracle on sum, final observed value and unchanged
inputs. No native cycles or Linux closures were measured.

Original eight-case tree, unhinted target-0 guard and probability-hinted
guard (0.890625) each had inline/shared eight-step recurrences. Counts were
0 or 112; 228 of 256 records selected target 0 or, after a 0/7 swap, target 7.
All variants used the same trial's timed order. Four warmups either repeated
that order or used four different permutations of complete records. Both
histories made four warmup copies/calls and the same fifth restoration of
timed data outside the window. Every observed trial's five orders differed.
Earlier variants and native checks may have seen the timed order; “fresh”
does not mean globally unseen data or reset prediction/cache state.

Ten of twelve zero-step fresh-minus-replayed comparisons had positive middle
halves. Hinted hot0 entries cost +3.480 [+1.578, +6.238] cycles/record more
inline, +3.570 [+0.543, +5.996] shared. No group helper executes at zero
count. Every long-body history comparison crossed zero through its middle
half. These are observed absolute costs with fixed code, not an isolated
CPU mechanism or per-call price.

But relative hint-cost changes, computed per trial before summarizing, all
crossed zero:

| Count/target | Inline fresh-minus-replayed hint cost | Shared fresh-minus-replayed hint cost |
|---|---:|---:|
| 0 / 0 | +0.480 [−1.863, +3.152] | +0.754 [−2.324, +4.586] |
| 0 / 7 | −0.254 [−4.816, +2.961] | +0.309 [−2.375, +3.238] |
| 112 / 0 | +0.512 [−3.270, +2.969] | −0.398 [−5.531, +3.016] |
| 112 / 7 | −0.859 [−6.043, +3.207] | −0.461 [−5.402, +4.410] |

The actual quantity is `(hint_fresh − guard_fresh) −
(hint_replayed − guard_replayed)`. All four paired changes in hot7-minus-hot0
hint cost also had middle halves crossing zero. Thus an absolute history
cost did not establish a consistent relative hint or mismatch-cost change
in this run. Neither does the uncertainty establish equal costs. Separately
summarized medians cannot replace the within-trial difference: hot0/inline
hint and guard absolute-history medians differ by 1.207, while the paired
hint-cost-change median is 0.480.

The same programs retained inline/shared 636/480 slots. Tree/guard/hint JIT
sizes were 3,778/3,778/3,774 inline and 2,741/2,741/2,737 shared. Proof work
and the 1,000,000 budget did not change across histories; every entry ran
from its existing JIT copies. Different entries still had separate copies,
so dispatch comparisons include different code sites. Frequency, physical
affinity, scheduling and host work were uncontrolled. Order/copy-content
changes can affect execution without identifying a specific cache or
branch-prediction cause.

All 62 negative baseline-adjusted cycle values and all outliers remain;
zero TSC negatives or multiplexed sample/baseline intervals were observed.
The common unattached-syscall baseline cancels exactly in every paired
comparison, while separate windows remain noisy. Hardware task cycles count
user/kernel work and exclude hypervisor cycles; TSC ticks remain separate.
No filtering/scaling, equality proof, general hint policy, Linux-function
speed claim or WK gain follows. Final-field matches are bounded evidence,
not proof of every store, fault or concurrent observation.

Evidence: the prototype's 19 adjacent CSVs total 917,006 bytes, with all
4,848 raw samples, shared baselines, native checks, source records and all
1,010 warmup/timed permutations. Seven executed sources, complete KVM
serial/archive, verifier/code output and separately saved post-run inspection
remain compressed under `results/proto-bpf-dispatch-warmup-20261010/`.
[AGENTS.md](../../AGENTS.md) and [design P4/P6](../design.md) retain the
execution and semantic rules; this adds no product rule. Related:
[replayed shuffled warmup](px2-shuffled-caller-warmup.md),
[BPF target mismatch](px2-bpf-dispatch-hint-target-mismatch.md),
[performance attribution](performance-attribution.md).
