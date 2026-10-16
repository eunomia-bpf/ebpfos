# Credential-dependent procfs workload cost

Two ordinary native/compiled pairs reverse guest order. Each fixed job runs
8192 fresh open attempts for each of 16 cases. Successful attempts read the
whole status file, parse and verify its name, target PID and all four UID
fields, then close it; denied attempts check the exact errno. Identity/setup,
mount, fork, report and cleanup work stay outside each per-case timer. These
are validated read/error-loop costs, not bare syscall or permission-function
latencies. Both copies retain the same unchanged body.

Allowed-loop compiled/native ratios span 0.987–1.054x; denied loops
0.750–1.603x. Each case/version has one compiled job sample and two native
samples per guest pair. Preserve the wide denied-case variation and all both-copy
results. [Every case ratio](proc-case-ratios.csv),
[every case outcome/timer](../safety/proc-cases.csv). No stable compiler price,
cache/scheduling cause or benefit from these unchanged bodies is inferred.
New per-call nanosecond timings are unmeasured; the earlier
[default-mode function spans](current-cohort-analysis.md) keep their own scope.

Whole proc-command cost is 0.995–1.054x native; BusyBox
1.010–1.314x, accounting 1.001–1.020x, round-robin
0.731–1.352x and pipe 1.011–1.079x. The command includes
16 mount/unmount pairs, 16 reader processes, two target processes and data/errno
checking. [All job ratios](proc-job-ratios.csv), [all 80 jobs](proc-workloads.csv).
Primary ordinary arms supply the ratios. Corrected counted controls and the
two initial counter attempts stay separate; no observation cost is subtracted.
All 80 jobs pass, including 60 primary jobs. The shared host is not isolated.

Raw: `results/ev-eval-20261016-26/`. Eight successful real KVM guests: six primary arms and two retained initial counter attempts.
Actual TSC before/after, four vCPUs/2 GiB; retained Linux 7.1.8#6 with its
historical stamp. Image SHA256:
`6d83e7d9698d74e344faa149337e50960726bc8917da48ee1bb6177110ce7481`.
The frozen RT281 object is reused: 165 root JIT bytes and 33 processed verifier
instructions, LLVM 18.1.3/BPFv4 source emission. Evaluation native C++ loader uses
Clang 18.1.3; manager/counters use BPFv3; the static C workload usesGCC13.3.0.
The inherited 2048-subprogram cap (upstream 256) and million-instruction limit stay.
This is partial native Linux, not a complete procfs subsystem. No kernel,
product runtime, authority, native registration, verifier/JIT or budget change
and no whole-image batch.

[Runner](../proc_run.py), [reader](../proc_report.py),
[C workload](../safety/proc_permissions.c),
[counter](../coverage/proc_decisions.bpf.c). Preparation reuses the frozen RT
loader, header, authority objects and admitted Linux body. The C++ evaluation
collector generically shares/dumps an optional flat per-CPU decision-count map;
the reader decodes this experiment's case/level/return buckets. No function
names or policy logic enter the product runtime. Failed-width observer code,
all raw guests and both observer binaries/recipes are retained; only counted
guests are repeated after correcting the observer. A host-only dependency
replay reproduces the corrected observer byte-for-byte and archives its
17 source/header dependencies; it adds no guest or execution claim. Extract with
`python3 experiments/eval/proc_report.py --raw results/ev-eval-20261016-26`.
No new agent policy or usefulness claim; existing ordinary-memory conditional
benefit and its negative/resource controls remain.
