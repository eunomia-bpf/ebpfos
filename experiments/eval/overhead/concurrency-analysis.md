# Costs under fork workers and shared-mm threads

Two ordinary native/compiled KVM pairs reverse guest order and original/revised
slot order. Each native guest runs two fixed rounds; each compiled guest runs
one round per body. Separate counted guests establish path use. Each command
runs eight cases: default locked/explicit `sodium_munlock`, separate forked
processes/shared-mm threads, and one/four workers. Each worker performs 16,384
RW/update/NOACCESS pairs on its own 256-byte guarded buffer. COW and access
probes run outside the timed loops; no fork occurs while worker threads live.
Fork workers allocate after fork to retain the default locked configuration.

| Whole command | Compiled/native range, both bodies and pairs |
|---|---:|
| BusyBox | 0.974–0.995x |
| CPU accounting | 1.009–1.046x |
| Round-robin workers | 0.922–1.685x |
| Pipe/syscalls | 0.931–1.132x |
| Entire concurrency command | 0.964–1.027x |

[All times](concurrency-workloads.csv), [all comparisons](concurrency-job-ratios.csv).
Whole-command time includes allocation, fork/thread setup, COW, fault probes
and free. Worker `ns_per_update` includes its complete API/data loop;
case `aggregate_ns_per_update` is the span from first worker start to last
worker end divided by total updates: inverse aggregate throughput, not
individual-operation latency. [Worker times](../usefulness/concurrency-workers.csv),
[case times](../usefulness/concurrency-cases.csv),
[policy comparisons](../usefulness/concurrency-ratios.csv). Shared address-space,
allocation history and scheduling differ across models; these timings cannot
isolate the cost of the mm-user guard. No new per-call timing is collected.
Earlier [memory per-call results](current-state-analysis.md) retain their scope.

Raw: `results/ev-eval-20261016-30/`, six serial real KVM guests, four vCPUs,
2 GiB, TSC readbacks before/after. Image:
`results/rt-export-symbol-20261016-01/execution-image/bzImage`, SHA256
`44ee138af79de0913260cba55b81eeabef9fd217b5b9eb14e459f16c5e1c8540`,
Linux 7.1.8 #6 built with Clang/LLD 18.1.3. This is the earlier memory-policy
image. Original/revised complete-source bodies remain 508/720 JIT bytes and
220/279 processed instructions, freshly admitted; [observations](../safety/concurrency-admissions.csv).
The controller, manager, objects, libsodium 1.0.18-1ubuntu0.24.04.1, loader
and libc are exact retained EV27 inputs. The prebuilt library compiler remains
unknown. Only the C pthread client (GCC 13.3.0) and BPF counter (Clang 18.1.3,
BPFv3) are built here. Compiler argv, warnings, dependencies and source snapshots
are retained in raw build logs and `built-source.tar.gz`.

The inherited 2,048-subprogram cap (upstream 256), million-instruction limit
and open native boundary remain. This is selected-entry execution in partial
native Linux, not a complete eBPF subsystem. No kernel, product-runtime,
verifier/JIT, authority, budget or policy change; no whole-image batch.
[Runner](../concurrency_run.py), [reader](../concurrency_report.py).
