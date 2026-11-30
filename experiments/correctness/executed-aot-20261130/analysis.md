# Correctness-suite execution observations

RQ1, todo item 7. The original LTP 214/214 and kselftest 125/125 differential
results already exist. Their bpf_stats observations enumerate registered BPF
programs and leave complete static-AOT execution totals unknown. The later
four application RIP datasets do not supply suite-specific execution counts.
This collection fills that remaining observation population.

The existing correctness runners now optionally use the shared QMP/RIP
sampler at 0.1-second intervals, bounded by console markers around the original
test commands. The AOT image, two-GiB/four-vCPU guests, retained test binaries,
LTP 60-second and kselftest 40-second per-case timeouts remain unchanged.
The existing observed launch still enables bpf_stats during both suites.
No test, kernel, image, Native, component or tool binary is compiled.

The two jobs each run the AOT arm once as a new instrumented execution
observation. They retain every test outcome but do not replace the published
Native/AOT comparisons made without RIP sampling or turn matching failures into passes.
They are independent untimed jobs, not a new performance comparison.

Both actual dry-runs resolve the original 214 and 125 cases. The generated
BusyBox shell parses successfully, and removing only the two observation
markers reproduces each original test launch byte for byte. The exact
commands, resources and validation records are in [plan.json](plan.json).
Results and frozen-build worker-log counts follow from the actual jobs.

The existing sampler reads every vCPU through QMP `info registers -a`.
This path does not explicitly stop all vCPUs for a coherent snapshot, and
this new record makes no such claim. Idle vCPUs and the guest telemetry
threads are included; the observer perturbs execution. Raw per-vCPU RIPs,
timestamps, marker presence and sampler errors remain available alongside
the image/census symbol reduction. Observed distinct definitions form a
finite lower bound, not a frequency profile or complete execution total.
Older application datasets retain their original provenance and numbers.

LTP job 2526 has completed: [its retained result](ltp-2526/analysis.md) observes
160 census names in 2,260 RIPs / 565 rounds, with both markers and no sampler
error. All 214 AOT exit codes match their original per-case exits. The separate
[kselftest job 2527](kselftest-2527/analysis.md) also completes its 125 test
outcomes. It retains 20,424 RIPs / 5,106 complete rounds and observes 132
census names, alongside one terminal Broken pipe sampling error. All 125
AOT exit codes match their original per-test exits; no new Native arm is run.

The two suite datasets contain 22,684 returned RIPs and 270 observed census
names in union, with 22 names shared between suites.
[observed-name-union.csv](observed-name-union.csv) retains each name and
its per-suite sample counts; [union-summary.json](union-summary.json) retains
the kselftest error and null complete-execution total. The union covers only
these two finite runs and is not pooled with older application datasets.
Both suite observations are now reported; no replacement guest is queued.
