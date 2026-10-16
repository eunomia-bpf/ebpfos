# Ordinary filesystem entry and syscall-workload cost

The already linked `vfs_statx_path` now has a same-image native comparison.
All four cases have a 50 ns native median and 60 ns compiled median, in both
guest orders and both independently loaded copies of the unchanged body.
Cases combine file-descriptor `AT_EMPTY_PATH` and pathname lookup with
ordinary and unique mount-ID requests. Native p99 spans range 60–120 ns;
compiled p99 spans range 60–140 ns. [Every comparison](statx-comparisons.csv),
[case distributions and sample counts](statx-spans.csv).

These are entry spans under removable fentry/fexit observation. Worker names
select the case before the entry timestamp; the observer reads no filesystem
input fields. Task identity/context-switch accounting and tracing machinery
still affect execution. There is no observer subtraction. Values have roughly
10 ns steps; this does not establish a universal 10 ns compiler cost or an
interrupted-call tail bound. The observer sees 6,400,128 calls, pairs 6,399,902
and excludes 226 crossing a task context-switch epoch. Other loss, migration
and unpaired counts are zero. Case reservoirs retain 49,152 samples, 2,048 per
case/version/guest; maxima are sampled maxima. [Exclusions](statx-exclusions.csv).

Separate ordinary guests execute the same four loops without these probes.
Each iteration issues statx, checks the returned fields and calls getuid and
getgid to validate identity. These are **validated-loop costs**, including the
two identity calls and C checks, not bare statx syscall latency. Native loop
medians are 271.312–272.460 ns for descriptor access and 425.911–430.217 ns
for pathname access. Compiled/native ratios are 1.025–1.111x and
1.019–1.101x respectively. [All paired ratios and sample counts](statx-ratios.csv),
[all 256 case rows](statx-loops.csv). Each compiled case has four job samples;
its paired native baseline has eight. The two compiled copies have identical
ELF input, but their timings differ. Run and loaded-copy variation remain;
no particular cache, placement or scheduling cause is identified.

Ordinary whole-command ratios across both copies/pairs are BusyBox
1.002–1.077x, accounting 1.004–1.050x, round-robin workers 1.202–1.431x,
pipe 1.008–1.064x and the complete statx command 1.021–1.094x.
[Job ratios](statx-job-ratios.csv), [all 320 jobs](statx-workloads.csv).
The complete statx command adds setup, calibration, output, error tests,
cleanup and process startup. Observed case loops cost 1.541–2.064x their
ordinary copies, including independent-guest variation;
[observer disturbance](statx-observer-cost.csv) stays separate. This one-entry
experiment does not replace the previous 272-entry overhead results.

The body is unchanged between versions. This is additional overhead evidence,
not a new useful policy or speedup. The ordinary memory proposal retains its
[protection-record benefit](../usefulness/refusal-analysis.md) and
[negative SQLite control](../usefulness/sqlite-analysis.md).

Raw: `results/ev-eval-20261016-21/`. Eight real, serial KVM guests use the same
retained Linux 7.1.8 #6 image, four vCPUs/2 GiB and actual TSC readbacks.
Image SHA256 is `44ee138af79de0913260cba55b81eeabef9fd217b5b9eb14e459f16c5e1c8540`;
the cached historical version stamp is not the build identity. Kernel/source
tools are Clang/LLD 18.1.3; the static C worker uses GCC 13.3.0. Source BPFv4
and cold-manager BPFv3 inputs are retained from RT/EV19; the controller binary,
manager and filesystem body are reused, not rebuilt against concurrent runtime
edits. The unchanged root has 222 JIT bytes and 74 processed verifier
instructions. No whole-image batch, verifier/JIT/authority change or new native
registration runs. The inherited 2,048-subprogram cap (upstream 256) and
million-instruction limit stay. This is partial native Linux with one compiled
filesystem entry and an open native boundary.

[Runner](../statx_run.py), [reader](../statx_report.py),
[C worker](statx_workload.c), [removable observer](statx_spans.bpf.c).
Extract with `python3 experiments/eval/statx_report.py --raw results/ev-eval-20261016-21`.
The initial reader initialized twelve lists for eleven variables and stopped
before reading guests; its source and repair note remain in raw. Only the
reader was fixed; no KVM experiment was repeated for it.
