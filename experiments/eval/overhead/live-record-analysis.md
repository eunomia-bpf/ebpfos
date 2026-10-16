# Stable batch cost and sampled stream latency

Two ordinary pairs retain66.4/66.1% lower stable-batch cost for revised
memory decisions on the same retained table. Original medians3,040/2,951ns
become1,022/1,002ns per transaction. Source observations remain separate.
Other fixed-job compiled/native ratios span BusyBox1.006–1.144x,
syscalls/pipe1.056–1.167x, RR workers1.106–1.644x and accounting1.091–1.957x.
[All command ratios](live-record-ratios.csv). These mixed costs are not assigned
to the memory policy or compared causally with EV14's different execution windows.

Stream maxima are32.95/24.07ms in the ordinary compiled guests and36.16/28.09ms
in their native controls. Native scheduling tails are therefore material;
the compiled maxima do not establish a publication penalty. The systematic
samples and overlapping peaks keep their own scope in the CSV.

Raw: `results/ev-eval-20261016-15/ordinary/`.
[Stable batches](../usefulness/live-record-batches.csv),
[within-process medians](../usefulness/live-record-benefit.csv),
[stream cost](live-record-streams.csv), [systematic samples](live-record-samples.csv),
[standard jobs](live-record-workloads.csv).

Each ordinary pair uses separate native and compiled guests; the second pair
reverses guest order. A retained process alternates three original and three
revised batches, each16,384 transactions with32-word updates and16 fork/COW
snapshots. A final native batch runs after rollback. This measures steady
work on retained data, excluding controlled switch pauses and allocation/
teardown; it must not be compared directly with EV14 allocation-lifetime costs.
The native control follows the same logical epochs but never publishes code.

Stream transactions are timed individually; one in64 is exported along with
that block's exact maximum. Sample medians/p99 are systematic samples, not
all-transaction quantiles or predicate-call costs. Stream wall time includes
CSV logging, validation, timestamps and concurrent BusyBox work. It mixes
versions, so a native/compiled stream ratio is not a steady per-policy price.
No observer cost is subtracted. Counted source observers are reported separately.
Native controls can also have long scheduling gaps, so temporal overlap alone
cannot assign every tail to code publication. No per-call cost for all272
functions or broad production speedup is inferred.
