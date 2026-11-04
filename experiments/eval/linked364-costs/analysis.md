# Current 364-function call spans and ordinary workload costs

Eight separate four-CPU/2GiB KVM boots complete **256 fixed jobs on the same aa83/8518 image**. All 364 previously linked functions remain selected. The four compiled boots independently load two copies each, giving **2,912 healthy body loads**. **14 of the 16 selected scheduler functions have both native and compiled timing samples**, including 7 canonical BusyBox members. Across 55 repetition/copy/function cells, the instrumented median difference ranges from **-440 to 425 ns**. [Counts](counts.csv), [every comparison, tail and maximum](span-comparisons.csv), [distribution summaries](per-call.csv), [membership](membership.csv).

These observer-bracketed spans include the body, callees and instrumentation effects. They do not isolate resolved-entry binding cost or the complete caller-to-return path. Native and compiled calls use different dynamic inputs and may have different call shapes. Work outside the observer timestamps is unpriced. Equal medians cannot establish zero production overhead; negative differences cannot establish a compiler speedup.

The existing sampler retains up to 2,048 spans per CPU/function/version across the full run. Combined per-CPU reservoirs are not call-count-weighted global percentiles, and finite modulo draws are not an exact global estimator. Raw p99s and maxima retain outliers but exclude unpaired, migrated, context-switched and lost entries. All totals and exclusions remain visible. [Sampling](sampling.csv), [observer recursion misses](observer-loss.csv).

Two independent repetitions reverse the four-arm boot order. The compiled copies use identical source graphs. The six functions with the most retained compiled samples are:

| Function | Native median ns (two boots) | Compiled copy1 median ns | Copy2 median ns |
|---|---:|---:|---:|
| arch_cpu_idle_exit | 110.0 | 90–110 | 110.0 |
| vruntime_eligible | 40.0 | 60.0 | 60.0 |
| avg_vruntime | 50.0 | 90.0 | 70–90 |
| place_entity | 550–610 | 150–170 | 150–180 |
| cputime_adjust | 40.0 | 40–230 | 40.0 |
| post_init_entity_util_avg | 70.0 | 130.0 | 120–135.5 |

Each range preserves both boot results. Independent loaded copies remain separate. Two boot pairs on a shared host, with unpaired source inputs, cannot support a stable causal bound of a few nanoseconds.

Separate ordinary arms detach source-call timing observers:

| Ordinary job | Compiled/native median ratios (two boots,two copies) |
|---|---:|
| busybox | 1.01139–1.04367 |
| cpu-accounting | 1.53866–1.97689 |
| rr-workers | 1.16494–1.53118 |
| syscalls-pipe | 1.05259–1.07147 |

Each compiled version has four job samples per boot; native has eight. These small groups support minima, medians and maxima, not workload p99 estimates. Jobs include process launch and checks; BusyBox also includes its workload and CPU hotplug. Observed job costs are reported separately so instrumentation effects stay visible. No job delta is divided by aggregate calls to invent a function cost. [All 256 jobs](workloads.csv), [ordinary and observed comparisons](job-costs.csv).

All fixed outputs match their native oracle bodies. **1948 controller checks and 2912 entry-byte checks pass**, with zero load or controller errors. Stale updates, invalid names and the bounded faulty-address diagnostic retain their refusals. Forced workload failure restores native bindings. Cold switch timings include userspace map/test/readback transport and journal work across the cohort; they are not per-call costs. [Arms and actual image identities](arms.csv), [checks](checks.csv), [loads](loads.csv), [cold requests](switches.csv). This replay adds no links or source-admission credit and does not prove each function's state and effects.

Raw `results/wk-linked364-costs-20261017T051226Z/` retains actual commands, compressed serial/output archives, per-function logs, spans and executed tools/readers. All 364 loaded object/authority pairs and sites match the retained RT manifest. Canonical IR/BTF/images are borrowed, never copied. [Body hashes](manifest-bodies.csv), [setup and selected functions](../../../archive/history/wk-runs/wk-linked364-costs-20261017T051226Z/analysis.md). The inherited 2,048-subprogram ceiling differs from upstream's 256; no verifier semantics, budgets or kernel configuration change.

Costs of other scheduler functions, VFS functions and the full BusyBox trace remain unmeasured. The earlier full-cohort counted replay remains the [coverage measurement](../linked364/analysis.md). Changed-policy usefulness retains the separate [crypto experiment's scope](../crypto-continuation/analysis.md).

After the analysis/extracts were pushed and the executed-tools archive matched, removed this finished build and frozen runner with no open file users. [Removal](retirement.csv). Allocated totals include hardlinks and do not claim physical freed space. Compressed runtime evidence andcanonical artifacts remain.

The existing collector’s completed05:18UTC sweep reports189,993,873,408 allocated bytes against200,000,000,000,bounded=true;the live watcher continues. [Collector extract](collector.csv). This timestamped storage result is separate from the KVM timing measurements.

After the analysis and extracts were pushed, all eight materialized guest-output folders were checked byte-for-byte against their existing compressed output archives and retired. [Raw retirement](raw-retirement.csv). The updated reader reproduces every generic report CSV and all counts directly from those retained archives; no guest reruns or canonical copies are needed. Commands, serial logs, complete per-guest output archives and executed tools remain. Allocated totals are not physical-space claims.

The later [successful-file retirement](../../../archive/experiments/eval/task-file-success-costs/historical-retirement.csv) removes this older raw after exact origin/main analysis/key-data readback and no active process references. The current ledger continues to read the committed function/count/cost extracts;canonical inputs and the two newest scoped raw runs remain.
