# One/four independent clients, unchanged copies and native controls

Eight serial KVM guests comprise two ordinary native/unchanged-copy/policy
triples in opposite guest order, plus separate counted native/policy guests.
Policy slot order also reverses in the second triple; unchanged compiled slots
both load the original object. A native guest runs two fixed rounds, each
compiled guest one round per slot. No counted times supply ordinary costs.

Each extra command runs locked/unlocked configurations with one/four
independently exec-started processes. Each owns one 256-byte libsodium guarded
allocation and is pinned to CPU 0 or CPUs 0–3. Workers perform an excluded
4,096-update warm-up, wait for parent release, then measure 16,384
RW/update/NOACCESS pairs with 16 fork/COW checks inside the timer. Each update
changes 32 words and a shadow. Additional protection probes and one final COW
check run outside timing, before free. Separate commands allocate fresh state;
fixed policy comparisons do not retain one allocation across both bodies.

Worker ns/update measures the complete update/COW batch. Case aggregate
ns/update divides first-start-to-last-finish span by all workers' updates: it
is inverse aggregate throughput, not individual latency or kernel-function
cost. Whole-command time also includes exec, allocation, warm-ups, IPC, probes,
COW and free. [Worker times/resources](../usefulness/exec-workers.csv),
[case times](../usefulness/exec-cases.csv).

| Whole command | Compiled/native range, all bodies and ordinary copies |
|---|---:|
| BusyBox | 0.958–1.113x |
| CPU accounting | 0.957–1.062x |
| Round-robin workers | 0.531–1.811x |
| Pipe/syscalls | 0.947–1.287x |
| Entire exec-memory command | 0.181–1.206x |

[All command times](exec-workloads.csv), [all native comparisons](exec-job-ratios.csv).
The entire memory command's revised/original ratios are 0.2350/0.2375;
unchanged-copy second/first ratios are 0.8557/1.3081. Large timing variation and
one fixed sample per copy/case/guest remain; favorable ratios do not isolate a
compiler tax. [Scoped policy benefit and controls](../usefulness/exec-analysis.md).
No new per-call spans: earlier [memory per-call costs](current-state-analysis.md)
and [statx costs](statx-analysis.md) keep their original methods.

Raw: `results/ev-eval-20261016-31/`, four vCPUs, 2 GiB, before/after TSC
readbacks. Retained Linux 7.1.8 #6 image:
`results/rt-export-symbol-20261016-01/execution-image/bzImage`, SHA256
`44ee138af79de0913260cba55b81eeabef9fd217b5b9eb14e459f16c5e1c8540`,
built with Clang/LLD 18.1.3. Readbacks do not prove cross-CPU synchronization.
This is the earlier memory-policy image, with unchanged EV27 controller,
manager, full-source bodies, libraries and loader retained via EV30. Healthy
bodies freshly admit as original 508 JIT bytes/220 processed instructions and
revised 720/279. [Admissions](../safety/exec-admissions.csv).

Only the C client (GCC 13.3.0) and BPFv3 observer (Clang 18.1.3) are built here.
Ubuntu libsodium 1.0.18-1ubuntu0.24.04.1 is unchanged; its prebuilt compiler is
unknown. No host package install. Raw compiler versions, argv, warnings,
dynamic dependencies and compiler-discovered source dependencies remain in
build logs and `built-source.tar.gz`. The inherited 2,048-subprogram cap versus
upstream 256 and million-instruction limit are unchanged. No kernel,
product-runtime, verifier/JIT, authority, budget or source-policy change;
no whole-image batch. [Runner](../exec_run.py), [reader](../exec_report.py).
