# Ordinary workload cost with the memory change integrated

The two ordinary pairs retain59.0–60.1% lower protection-loop cost for the
revised policy against original compiled decisions. Median ns/protection pair:

| Pair | Native | Original compiled | Revised policy |
|---|---:|---:|---:|
| First | 2,139 | 2,201 | 878 |
| Second | 2,107 | 2,191 | 897 |

Whole-command compiled/native ratios across both versions and pairs are
BusyBox0.970–1.018x, syscalls/pipe0.996–1.053x, RR workers1.004–1.232x and
CPU accounting1.490–1.866x. The differing copies and run-to-run spreads remain
in the CSV. The memory policy does not explain every unrelated benchmark's
copy difference; no causal general speedup is assigned to it.

Raw: `results/ev-eval-20261016-13/ordinary/`. Two independent native/compiled
KVM pairs reverse guest order in the second pair. Each compiled guest holds
all272 entries and alternates original bodies and the revised memory policy;
only the one memory object differs. Each compiled version has four samples
per workload and each native guest has eight. Fixed job output must equal the
separate native arm. The memory loop times200,000 protection pairs and checks
data plus fork/COW separately. Its ns/pair is workload cost, not predicate
call latency. Threaded ns/pair is aggregate elapsed throughput with barriers
and CPU placement, not per-call latency.

[Every job](integration-workloads.csv), [native ratios](integration-ratios.csv),
[memory samples](../usefulness/integration-memory.csv),
[thread cases](../usefulness/integration-threads.csv).
Only ordinary groups supply ordinary performance; preflight is a setup check,
counted coverage and safety have removable observers and receive no ordinary
cost credit. Loaded-copy and between-guest variation stay visible; no observer
cost is subtracted. Earlier per-call grouped memory spans remain their own
one-entry measurements and are not assigned to all272 functions.

This changes the memory policy's downstream work and retained mappings; it
is not a compiler speedup. Current RT objects/image also differ from EV267,
so cross-run differences do not isolate five additional bindings. Both arms
within a pair use the same current image. No broad application speedup or
per-function median/tail claim follows from these end-to-end jobs.
