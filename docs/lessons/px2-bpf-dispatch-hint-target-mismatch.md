# Smaller BPF dispatch favored the hinted target only in a short warmed control

The [PX2 BPF Boolean dispatch timing prototype](../../experiments/proto/bpf-boolean-dispatch-cycles/README.md)
followed the equal-instruction-count code/proof control with actual cycles in
one KVM guest. All six programs admitted through the unchanged Linux 7.1.8
verifier/JIT; Clang 18.1.3 and the ordinary LLVM 18 BPF v3 backend compiled
six toy entries, not Linux closures. All 4,848 timed BPF/native C batches
matched a single-step arithmetic oracle on sum, final observed field and
unchanged inputs. Intermediate stores, faults and concurrency were not proved.

Original tree, unhinted target-0 guard and probability-hinted guard each
called common source body IR, with inline or shared eight-step groups.
Every trial shuffled 256 complete records, then each variant replayed its
timed sequence four times. All variants shared that trial's record order;
228 of 256 records chose target 0, or target 7 after a 0/7 swap preserving
counts and seeds. Counts were 0 or 112, with 101 trials per count. This is
warmed replay; fresh sequences and reset hardware state were not studied.

Paired hint-minus-guard hardware cycles per record were:

| Count/target | BPF inline median [quartiles] | BPF shared median [quartiles] |
|---|---:|---:|
| 0 / 0 | −2.258 [−4.633, +0.289] | −3.391 [−5.191, −1.160] |
| 0 / 7 | +5.465 [+0.746, +8.129] | +3.750 [+0.562, +5.461] |
| 112 / 0 | +0.340 [−1.906, +2.363] | +1.480 [−0.562, +2.961] |
| 112 / 7 | −0.480 [−2.273, +1.285] | +2.641 [+1.402, +4.832] |

The paired zero-step hot7-minus-hot0 change in hint cost was +7.324
[+0.703, +12.172] inline (77/101 positive) and +6.535 [+3.578, +9.023]
shared (86 positive). The shared short-work gain became a penalty when the
other target dominated. No group helper ran at zero count, so this is not
its call cost. Long-work expected-target middle halves crossed zero for
both BPF styles. Descriptive quartiles neither prove equality nor supply
confidence intervals.

The hint again saved 8,491 stock processed instructions, decreased total
states by 244, increased peak states 232→240, and shortened JIT entry text
234→230 bytes at the same 44 BPF entry slots. These facts did not imply a
cycle gain. The native entry saving remained 221→185 bytes, with different
native effects: long/hot0/shared hint-minus-guard was +1.566 [+0.984, +2.039]
while long/hot7/shared crossed zero. No fixed native-to-BPF hint benefit follows.

The unhinted guard and original tree had identical unlinked instruction
bytes and relocations on both targets. Yet native zero/hot0/inline
guard-minus-tree was −4.551 [−5.258, −3.938]. Thus identical source work
and code shape still leave site/history/window effects. BPF programs own
separate JIT copies; common body IR does not equal common machine addresses.
Hint-minus-guard includes a code change and those effects. Branch prediction,
cache state and the precise cause of each timing difference were not isolated.

Hardware cycles count user/kernel task work and exclude hypervisor cycles;
TSC ticks are separate. A common baseline cancels exactly in same-kind pairs,
while BPF/native comparisons use different baselines and include tracing and
entry glue. Frequency, physical affinity, scheduling and host work were
uncontrolled. All 12 negative adjusted-cycle values, zero negative adjusted
TSC values and every outlier remain, with no filtering/scaling. Neither
samples nor baselines reported multiplexing. One negative sample was 17,428
raw cycles minus 24,178 baseline cycles, not negative work.

The trap is treating a smaller proof or JIT representation as an execution
policy, or treating the declared probability as the actual workload. Here
short-work behavior changed when the dominant target changed, while long-work
behavior remained mixed and an identical-code control moved. These results
justify another small history control, not a compiler dispatch policy,
branch price, Linux-function speed claim, stock-budget change or WK gain.

The analysis and 19 adjacent CSVs (547,927 bytes) include every timing sample,
shared baselines, expected final fields, complete inputs/permutations, paired
summaries and code/proof data. Raw remains compressed at
`results/proto-bpf-boolean-dispatch-cycles-20261010/`, including the seven
executed sources, full KVM serial/archive, verifier/code output and separately
saved post-run inspection. Existing rules live in [AGENTS.md](../../AGENTS.md)
and [design P4/P6](../design.md); this adds no product rule. Related:
[Boolean BPF proof work](px2-bpf-boolean-dispatch-proof-work.md),
[replayed shuffled warmup](px2-shuffled-caller-warmup.md),
[performance attribution](performance-attribution.md).
