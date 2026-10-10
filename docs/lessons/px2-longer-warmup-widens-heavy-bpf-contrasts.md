# Longer warmup widened most heavy BPF argument contrasts

The [heavy-work warmup prototype](../../experiments/proto/bpf-private-continuation-heavy-warmup/README.md)
kept twenty stock-loaded programs and one map alive. The same 255-record walk,
112 recurrence iterations per record, seeds and closed eight-target set ran
with four or 64 warmup invocations. Four groups of pointer-first/last private
steps at sizes 4/16 plus empties ran both group and window directions in each
of 31 trials. Warmup/group precedence alternated together with trial parity.
Task hardware cycles included user/kernel; TSC ticks remained separate.

Increasing warmup did not generally narrow the BPF last-minus-first cost
comparison: 25/32 middle-half widths widened. Median width at size 4 went
603.6 → 901.8 cycles per invocation, size 16 went 589.0 → 1,049.2. These are
medians of sixteen matched distribution widths per size, not paired timing
change medians or confidence intervals. Native narrowed in 27/32 comparisons,
yet 26/32 median argument-order signs flipped, versus 13/32 BPF. Narrower
spread alone did not retain a point ranking. The [paired quartiles](../../experiments/proto/bpf-private-continuation-heavy-warmup/paired-cycles.csv)
retain every case, including zero-spanning middle halves.

Four of 32 BPF paired warmup-induced contrast changes had middle halves
excluding zero, two positive/two negative; all change medians ranged −1,246.6
to +1,102.1 cycles. Native had thirteen, seven positive/six negative, with
medians −2,419.9 to +2,714.7. Separately, 43/64 absolute BPF warmup-cost
changes had positive middle halves, but this cannot establish a relative
argument-order benefit. [Actual paired changes](../../experiments/proto/bpf-private-continuation-heavy-warmup/paired-warmup-change.csv)
and [absolute changes](../../experiments/proto/bpf-private-continuation-heavy-warmup/warmup-cycles.csv)
keep those different questions separate.

Two warmup counts establish neither convergence nor a universal threshold.
More calls change execution history; trial parity also controls group precedence
and correlated window rotations. Host scheduling/frequency, predecessors and
placement remain uncontrolled. No cache/prediction cause, preferred compiler
argument order, Linux volatile/fault/concurrency proof or WK improvement follows.
A useful next control varies timed batch length at fixed warmup.

The successful guest preceded a post-run extraction failure: all twenty loads
admitted, 4,096 native and 4,096 BPF initial final-state checks matched, and
all 7,936 timed final snapshots matched. Its first complete CSV export totaled
1,001,995 bytes and failed the size assertion. Constant recurrence/target/walk
settings moved out of aggregate rows; they remain in the execution summary,
and every sample/control remains. Final 28 CSVs total 990,514 bytes. Executed
fixtures/controller stayed unchanged; the repaired reporter regenerated from
the same raw, without a guest retry. Original/repaired snapshots and failure
log are retained. Numeric field widths also consume a CSV budget; row counts
alone did not predict this limit.

Raw: `results/proto-bpf-private-continuation-heavy-warmup-20261010/`, covered by
the linked analysis and adjacent CSVs. One real KVM run; no whole-image batch,
product/kernel change or canonical artifact copy.
