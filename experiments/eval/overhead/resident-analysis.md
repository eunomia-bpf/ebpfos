# Successful observation setup and repeated ordinary memory timing

Raw: `results/ev-eval-20261016-09/`.
[All workload rows](resident-workloads.csv). The descriptor-starved diagnostic
contains 32 exit126 rows: they are failed child setup, not fast workloads.
They receive no performance ratio. Raising the guest file limit permits all
254-entry counting workloads; counted durations include instrumentation and
are not ordinary end-to-end overhead estimates.

Two ordinary one-entry memory native/compiled pairs after live candidate
refusals report native 2.165/2.164 µs, unchanged compiled 2.416/2.161 µs and
revised compiled 0.945/0.883 µs per protection pair. The unchanged/native ratios
are 1.116/0.998, exposing loaded-copy and guest variation. The policy gain is
59.1–60.9% against unchanged compiled code, with retained-VMA costs documented
[in the usefulness analysis](../usefulness/resident-analysis.md).

No source-span observer runs in those ordinary arms. The counted after-refusal
windows prove real calls but supply no per-call latency distribution. The latest
per-call spans remain the [earlier 90/100/110 ns memory medians](budget-analysis.md),
including observer cost and unpaired source states. The latest ordinary
254-entry costs remain the [previous two pairs](ready254-analysis.md), with
substantial RR/accounting slowdown. Current counts do not narrow those costs.
The same four-vCPU/2-GiB partial-native image and inherited subprogram-cap
limitation remain; no verifier budget changes.
