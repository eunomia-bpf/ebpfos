# Interleaving did not establish a consistent change in sharing cost

**Question:** Does visiting the eight callers in round-robin order rather
than sixteen consecutive records per caller change the cost of sharing an
eight-step body? This follows [the first timing run](../loop-eight-step-sharing-cycles/analysis.md).

**Setup:** The same two loaded BPF programs process both orders: eight
distinct global bound-127 recurrences with either inline eight-step updates
or one common noinline eight-step helper, plus inline 4/2/1 tails. Every
update writes a volatile field. Matching native C runs separately in guest
user space. These are small generated-code controls, not Linux-function
benchmarks or a compiler transformation.

Each table contains 256 complete `(count, seed, selector)` records. Blocked
order visits callers 0–7 sixteen records each, then repeats. Interleaved
order reads source records `0,16,32,...,112,1,17,...,127`, then applies the
same permutation to records 128–255. Actual input records are extracted in
[inputs.csv](config.csv): each occurs exactly once, preserving per-caller
counts and seeds. Both orders end with record 255. Count tables are zero,
15 (`small`), 112 (`groups`) and `i & 127` (`mixed`); mean steps/record are
0/15/112/63.5. Counts and seeds move with callers, so this changes their
**temporal ordering too**; it does not isolate branch prediction or caches.

Clang/LLVM 18.1.3 O2, BPF v3/native x86; one-vCPU/4-GiB KVM on unchanged
canonical Linux 7.1.8 #10 (Oct 6 build), stock verifier/JIT and unchanged
limits. Only two programs load, each with its own `.data` map. Each table
has 101 trials rotating all eight order/kind/placement combinations, with
four warmups per variant. Table resets and attach/detach stay outside timing.
Hardware CPU cycles cover the guest task's user/kernel execution; TSC ticks
remain separate. One unattached getpid baseline and one empty native-call
baseline are shared by all same-kind variants in each trial. An independent
single-step oracle checks sums, final fields and unchanged inputs.

**Result:** Both stock loads returned `rc=0`; saved `errno=22` on success is
not a failure. All **3,232 timed batches** matched: 1,616 BPF / 1,616 native.
JIT text remains **3,778 inline / 2,741 shared bytes**, a 27.4% saving,
independent of order. Translated slots are 636 / 480; loaded functions nine /
ten. Processed instructions are 39,602 / 36,941 (limit 1,000,000), total
states 2,410 / 2,413, peak 232 and max states/instruction 37 in both.

Paired shared-minus-inline hardware cycles/record: median [middle half].
Each cell has 101 pairs; all samples and extreme values are retained.

| Table | BPF blocked | BPF interleaved | Native blocked | Native interleaved |
|---|---:|---:|---:|---:|
| Zero | +1.852 [−0.648, +3.688] | −1.934 [−5.121, +0.234] | −3.406 [−5.062, −1.301] | −3.461 [−5.203, −1.906] |
| Small | +5.781 [+3.715, +7.898] | +5.793 [+4.535, +7.074] | +0.129 [−0.754, +2.824] | −1.316 [−2.969, +0.668] |
| Groups | +4.410 [+1.402, +8.664] | +3.293 [−1.547, +6.500] | −2.523 [−4.688, −0.980] | −0.418 [−2.320, +0.910] |
| Mixed | +7.613 [+1.605, +19.980] | +2.426 [−6.711, +6.953] | −0.340 [−3.336, +2.004] | −1.859 [−5.340, +0.543] |

The order effect on sharing is computed **within each trial** as
`(shared − inline)interleaved − (shared − inline)blocked`, then summarized.
It is not the difference of the preceding marginal medians.

| Table | BPF change: median [middle half]; positive/101 | Native change: median [middle half]; positive/101 |
|---|---|---|
| Zero | −4.051 [−8.160, +0.121]; 26 | −0.047 [−2.984, +2.879]; 50 |
| Small | +0.277 [−3.492, +3.359]; 53 | −1.773 [−4.852, +0.461]; 30 |
| Groups | −2.008 [−16.848, +5.055]; 43 | +2.230 [−0.238, +6.848]; 75 |
| Mixed | −6.621 [−29.660, +4.016]; 33 | −1.773 [−9.945, +8.746]; 47 |

Every middle half in this second table includes zero. This run does not
establish a consistent order-driven change in sharing cost. Small BPF
sharing penalties remain positive in both orders (87/92 positive pairs).
Individual placements can respond to order: zero-count BPF inline costs
+4.926 [+2.082, +7.707] for interleaving, although no group helper executes.
The experiment cannot attribute that difference to a particular CPU mechanism.

Native entries use jump tables; BPF entries use branches. Native inline
recurrences are leaf bodies; shared recurrences preserve registers and call
the group helper. Source helper calls/batch remain 0/256/3,584/1,920 across
tables in either order; these are source accounting, not measured call events.
Common baselines cancel exactly in both kinds of paired difference. Separate
execution windows still permit noise: all **52 negative adjusted-cycle
samples**, no negative adjusted TSC samples and all outliers remain. No
filtering or perf scaling; no timed variant reports multiplexing. Guest
clocksource was unobserved; host-idle, CPU affinity, frequency and scheduling
were uncontrolled. The middle half is descriptive, not a confidence interval.

**What it teaches:** Equal text and count distributions do not determine
cycles. Preserve complete records when controlling order, measure both
orders on the same loaded code, and distinguish an individual placement's
order effect from a change in the sharing penalty. Reordering these volatile
records is a workload variation, not a faithful Linux lowering. Aggregate
checks do not prove every dynamic store, fault or concurrent observation.
[Lesson](../../../../../archive/lessons/px2-caller-order-sharing.md).

**Data/raw:** [results.csv](results.csv) (32 rows), [sharing.csv](sharing.csv)
(16), [order.csv](order.csv) (24), [samples.csv](samples.csv) (3,232),
[inputs.csv](config.csv) (2,048), [admission.csv](admission.csv) (two) and
[functions.csv](functions.csv) (19): **700,591 bytes** total, each below 1 MB.
[Raw](../../../../../results/proto-loop-caller-order-20261010): **3,990,756 bytes**
in 68 compressed files, including sources/commands, IR, objects, loader,
complete KVM serial/archive, stock logs, native/JIT disassembly and timings.
Build files remain until analysis and extracts are pushed; compressed
execution evidence remains thereafter. Canonical inputs were read in place.
One small KVM run; no whole-image batch or product edits.

```sh
python3 experiments/proto/archive/loops/loop-caller-order/run.py --out results/proto-loop-caller-order-NEW --iterations 256
python3 experiments/proto/archive/loops/loop-caller-order/extract.py --out results/proto-loop-caller-order-NEW --csv-dir experiments/proto/archive/loops/loop-caller-order
```

**Next:** Does an unpredictable complete-record shuffle change these costs
at fixed counts, compared with the two predictable orders?
