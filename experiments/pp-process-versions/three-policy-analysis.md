# Concurrent use of three process memory policies, 2026-10-16

Two BusyBox process groups now race ordinary Linux `mprotect` callers against
updates among deny, allow and 64-KiB-aligned split policies, including the
policy admitted after both groups started. Four caller threads run with their
processes' UID/GID1000 and empty capability/group sets. Separate native and
compiled four-CPU, 2-GB KVM guests pass with the same saved kernel image.
Raw commands, exact sources/binaries, verifier/JIT output and guest logs:
`results/pp-three-policy-20261016-01/`.

| Additional concurrent workload, per guest | Native | Compiled |
|---|---:|---:|
| Process updates | 96 | 96 |
| VMA bindings replaced | 19,864 | 19,362 |
| Fresh split requests | 776 | 776 |
| Checks after completed updates, including initial checks | 392 | 392 |
| Requests racing an update | 384 | 384 |
| Successful permission restores | 377 | 368 |
| Racing results matching only old / only new / both policies | 239 / 17 / 128 | 232 / 24 / 128 |
| Shared alias bytes checked | 67,108,864 | 67,108,864 |
| Errors | 0 | 0 |

Each process owns two bound mappings of one shared 32-MiB RAMFS file. Every
caller uses fresh boundaries, alternating aligned and unaligned 64-KiB spans.
The main thread releases both callers, selects the next prepared view and
rebinds its mm under Linux's existing mm write lock. Each caller then checks
both argument classes after update completion. Per-epoch rendezvous keeps
the two groups on different versions at completed epochs; changing one mm
does not update the other. All three versions govern actual split requests.

A racing request must match either the old or new policy's return value.
Some version/argument pairs both refuse, or both allow: those 128 results per
guest are explicitly ambiguous. A pair of syscalls can straddle an update;
it is not claimed to be one atomic policy transaction. Update counts are
checked against VMA growth from actual successful splits. Different native
and compiled interleavings explain the different replacement totals; these
are correctness counts, not a performance comparison. All coordination and
logging stay in userspace; no epoch, counter or version selection is added
to Linux's policy call path. This is a bounded concurrency test, not a proof
over arbitrary schedules.

Each group checks its entire unbound 32-MiB shared alias, including four
thread markers written through the bound mappings. Original page-cache and
fault operations remain shared. The preceding six-phase workload also passes:
nine updates, three no-ops, 79 replacements, 28 split checks and 24 MiB of
alias reads, plus 1,130 earlier object/file/COW/fork checks. Capability-free
imports succeed through the exec-isolated courier, which exits before new
policy use; four privileged operations and four bad-descriptor imports refuse
without changing old policies. The same RT manager publishes eleven views
and refuses ten requests; its programs process 176/21 instructions. Policy
graphs process 6/8/11 instructions, two functions each. The compiled old
callers complete at least 565,248 whole calls during late load/publication
(native 20,480); the interval includes capture and file output and is not a
throughput comparison. Real RT entry readback, switch/restore and graph
registry retirement after final unmap pass.

Before the concurrent workload, callback-plus-loop medians from one resident
copy of each graph are **2.139 ns unaligned / 2.451 ns aligned compiled** for
the aligned policy, versus **1.826 / 1.826 ns native**, over 640 windows of
1,024 calls per argument class. Deny/allow compiled medians are 2.148/2.158 ns,
versus 1.523/1.523 ns native. These are window averages, not syscall costs,
individual-call tails, measurements during the concurrent workload or a
causal change from earlier loaded copies. Selection and locking precede the
timer. The unchanged saved image reuses the earlier 71-byte caller comparison;
no per-call version-selection instructions are added.

The first report extraction stops because the earlier caller comparison was
not copied into this raw directory. The failure is retained as
`report-missing-comparison.log.gz`. Copying that existing comparison from the
identical saved image repairs report input only; no guest or executable is
rerun. `inherited-caller-comparison.json.gz` records its narrower scope.

Exact image: `results/pp-aligned-image-20261016-01/bzImage.gz`, Linux7.1.8 #6,
Clang/LLD18.1.3, CONFIG_NET=n, older pair-entry API and historical
2,048-subprogram cap. No whole-image batch, kernel, verifier or budget change.
Native attachment/rebinding remains an experimental carrier; publication and
policy functions execute as verified eBPF. General per-process direct-call
routing, VMA-field-reading policies and adoption in RT's current 272-function
workload remain open; these tests add no globally linked functions.

[Outcomes](../../archive/experiments/pp-process-versions/three-policy-data/three-outcomes.csv),
[every request](../../archive/experiments/pp-process-versions/three-policy-data/three-calls.csv),
[every update](../../archive/experiments/pp-process-versions/three-policy-data/three-updates.csv),
[callers](../../archive/experiments/pp-process-versions/three-policy-data/three-callers.csv),
[cost windows](../../archive/experiments/pp-process-versions/three-policy-data/aligned-costs.csv) and the earlier regression
tables reproduce with `three_policy_report.py --run
results/pp-three-policy-20261016-01 --out <directory>` (31 CSVs).
`rt_run.py --three-policy-callers` builds the focused C/C++ callers,
controllers and small BPF objects using the saved image; report extraction
also uses the retained `call-prefix-comparison.json.gz` for that image.

After evidence commit `eff1f5278` was pushed, the one owned build tree
was removed: 53,096,448 allocated bytes (50.6 MiB), with no live process
references and no remaining PP build trees. The [retirement CSV](../../archive/experiments/pp-process-versions/three-policy-data/build-retirement.csv)
and raw `build-retirement.json.gz` retain the record. All raw execution inputs
and borrowed kernel/SDK inputs remain available.
