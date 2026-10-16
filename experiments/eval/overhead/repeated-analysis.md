# Independent guest pairs and an accounting workload

Raw: `results/ev-eval-20261016-02/`. `repeated/` contains three independent
native/compiled guest pairs, with guest order reversed in the middle pair.
Each compiled guest alternates the unchanged and arithmetic-optimized
`cputime_adjust` versions in order 1,2,2,1,1,2,2,1 while all 185 entries remain
installed. Every version has four samples of each fixed workload; each native
guest has eight. These ordinary arms have no source-call observers. The
periodic userspace task remains in every guest. [Per-guest samples](repeated-workloads.csv),
[paired native ratios](guest-ratios.csv). Do not pool instrumented groups.

The new C workload makes 100,000 real `getrusage(RUSAGE_SELF)` syscalls, with
64 checked volatile additions per iteration. It checks normalized, monotonic
user/system times and its deterministic arithmetic result. Source readback
finds `getrusage` → `thread_group_cputime_adjusted` → `cputime_adjust`; the
separate complete-counter run confirms 400,944 real entries per compiled
version. No kernel function pointer or synthetic source call is used.

| Guest pair | Native accounting median | Unchanged compiled | Optimized compiled |
|---|---:|---:|---:|
| 0 | 23.41 ms | 33.96 ms | 25.09 ms |
| 1 | 24.04 ms | 33.79 ms | 23.11 ms |
| 2 | 22.34 ms | 29.14 ms | 23.24 ms |

The optimized version reduces this workload's median time by **20.2–31.6%**
in all three guests. Its native-relative ratios are 1.072, 0.961 and 1.040;
the unchanged ratios are 1.451, 1.405 and 1.304. This is a targeted benchmark
benefit; the workload includes user computation, process launch and syscall
work beyond the changed function.

General application costs remain variable. Across the three pairs, BusyBox
native-relative medians range 0.837–1.109; syscall/pipe medians range
0.898–1.198, and RR workers 0.560–3.929. The large RR tail and both faster and
slower results remain in the tables. Shared-host activity and small per-guest
sample counts preclude a general close-to-native bound. BusyBox old/new
changes are -0.11% to +1.52% in time; no BusyBox speedup is established.

The [`observed/` and `reservoir/` sampling comparison](sampling-analysis.md)
keeps source-call spans separate. The original prefix measurement is retained
because it illustrates an observed bias, not because it characterizes the
whole workload. Identical-code controls are described with the
[live accounting improvement](../usefulness/accounting-analysis.md).
