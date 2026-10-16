# Two ordinary 254-entry timing pairs retain substantial overhead

Two independent native/compiled KVM pairs run BusyBox, RR workers, syscall/pipe
work and 100,000 getrusage calls. Each native guest supplies eight samples;
each identical compiled copy supplies four, in alternating order. Raw:
`results/ev-eval-20261016-08/plain254/`.
[All timings](ready254-workloads.csv), [ratios](ready254-ratios.csv).

| Workload | Pair 1, copies 1 / 2 | Pair 2, copies 1 / 2 |
|---|---:|---:|
| BusyBox | 1.018 / 1.055 | 1.012 / 1.035 |
| Syscalls and pipe | 1.094 / 1.233 | 1.041 / 1.288 |
| RR workers | 1.410 / 2.150 | 1.515 / 2.393 |
| CPU accounting | 1.686 / 1.352 | 1.586 / 1.608 |

Values are compiled/native median elapsed-time ratios. All outputs match.
The benchmark therefore exposes substantial scheduler/accounting overhead;
near-native end-to-end performance is not established. Loaded-copy spread,
independent guests and shared-host activity remain visible. These two pairs
cannot isolate an instruction cost or a causal regression from the older
230-entry cohort; the runs differ in cohort and execution window.

Ordinary arms have no source-call observers or serial stage reporting.
All use the same image, four vCPUs, 2 GiB and before/after TSC readbacks.
The inherited 2,048-subprogram cap is unchanged. The separate whole-cohort
counting preparation stalls and supplies no new per-call timings. The latest
completed source-span comparison remains the earlier memory result
[90/100/110 ns medians](budget-analysis.md), with observer cost and unpaired
source states explicitly retained. Matching source inputs and tracing the
ordinary overhead remain open evaluation work.
