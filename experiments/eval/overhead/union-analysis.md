# Native versus 224 compiled entries

Raw: `results/ev-eval-20261016-06/`. Separate ordinary native/compiled KVM
guests use the same Linux 7.1.8 #6 image, four vCPUs, 2 GiB and actual TSC.
Each performs eight fixed blocks; the compiled guest alternates four samples
of each of two identical loaded copies. Median time relative to native is:

| Workload | Copy 1 | Copy 2 |
|---|---:|---:|
| BusyBox file/process/signal/CPU-hotplug work | 0.982× | 0.980× |
| 100,000 getpid + 10,000 pipe pairs | 1.039× | 1.088× |
| Eight RR workers | 0.934× | 1.244× |
| 100,000 getrusage calls | 1.368× | 1.032× |

[Every sample](union-workloads.csv), [ratios](union-ratios.csv). Groups with
counters, call observers or one memory binding remain labeled separately.
Identical-copy variation, small samples and shared-host scheduling prevent
attributing these numbers to a universal per-call penalty or a BusyBox
speedup. They show the distribution requiring explanation, including the
substantial accounting and worker variation. All fixed stdout checks match
native; the separate resource test records its intentional policy regression.

A separate reservoir-observed pair measures the newly linked task_woken_rt
through normal callers. All 177 native and 105/99 compiled entries yield
paired spans, with no omitted/unpaired/migrated/switched/lost samples.
Median spans are **80 ns native, 150/140 ns compiled**; sampled p99 values
are 85.49 µs native and 95.27/84.39 µs compiled.
[Call spans and exclusions](union-call-spans.csv). The observation is removable
and absent in the ordinary pair. These are instrumented source-call spans;
arguments and scheduler states are not paired across guests, and roughly
100 samples per compiled copy cannot establish a tail bound or isolate a
constant added cost. Counter and observer cohorts are not ordinary overhead.

Compiler/LLD identities remain 18.1.3. The borrowed image has the historical
2,048-subprogram cap; the result is a partial native kernel, not a complete
compiled subsystem or pristine-upstream whole-image result. Repetitions with
matched source inputs/state and analysis of loaded-copy variation remain.
