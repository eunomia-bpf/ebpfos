# Original scheduler state and eligibility switched under BusyBox

`avg_vruntime` and `vruntime_eligible` now execute and switch in the compiled
runtime's BusyBox group, alongside directory flags, argument-stack limits and
mapping accounting. Separate native/compiled KVM guests match256 exec results
(144 success,112 E2BIG),256 file cases,256 type cases and eight32-line BusyBox
outputs. All68 [checks](../../../archive/experiments/rt-component-runtime/native-entry/sched-data/checks.csv) pass. This adds two distinct
executed replacements, without changing WK admission totals or claiming80%.

[Selection](../../../archive/experiments/rt-component-runtime/native-entry/sched-data/selection.csv) uses WK's newly completed scoped
`163005Z` table. Both new functions admit their own bodies and closures,
IDs4442/4444; the existing three remain admitted. WK's lost admission is
`cputime_adjust`, outside this group. The scheduler pair shares live `cfs_rq`
state: one maintains the virtual-time origin and weighted sum, the other
determines eligibility. They have closed original bodies, with no native
imports, new KOperations or assembly. Source comes from the execution image's
retained `kernel/sched/fair.o`, read in place with the previous three source
units. No original Linux body is edited.

One ELF object per version contains the five entries and their direct local
subprograms. Version2 applies ordinary O3 to the same source. Existing compiler
passes retain the source's NULL guard on the current scheduling entity and
lower the signed128-bit eligibility comparison; no weaker pointer contract
or truncated comparison is introduced. New native BTF targets are34446 and
63689. [Source authority](../../../archive/experiments/rt-component-runtime/native-entry/sched-data/fields.csv) adds only two eight-byte writes
by `avg_vruntime`, `cfs_rq.sum_w_vruntime` at32 and `zero_vruntime` at48,
type39701. Both missing authority and authority assigned only to the adapter
refuse EACCES. All21 context/authority/epoch/return controls pass.

Raw: `results/rt-busybox-sched-20261014-01/`. Four-vCPU,1-GiB KVM runs native
Linux separately, then the compiled group. Existing `load.c`, `tracing.c` and
`tracing_set.c` execute as verified eBPF; their algorithms are unchanged, with
the same eight-entry journal capacity. The manager is compiled for five
entries. C++/libbpf still prepares ELF/BTF/maps and field declarations and
provides observations/syscall transport. Complete preparation after handoff
remains open. [Source readback](../../../archive/experiments/rt-component-runtime/native-entry/sched-data/source-regression.csv) matches every
executed C/C++ source and the runner to the final files.

Eight old exec calls are explicitly held across five-entry publication; every
held call finishes in its original version. Scheduler entries run concurrently
on actual run queues but are not deliberately paused. Eight wrong-target
partial updates reverse their applied directory prefix and retain the previous
epoch. The final compiled inverse removes all five registrations before
source descriptors close. Ordinary calls read no runtime journal; every entry
retains its immutable direct-call graph. This is compatible publication per
entry, not an atomic view across five entries or their enclosing native callers.

The new scheduler callbacks remain active on other CPUs during observation.
Two of32 [active snapshots](../../../archive/experiments/rt-component-runtime/native-entry/sched-data/observations.csv) catch unequal entry/
exit totals. The test therefore checks final conservation only after the
synchronous inverse drains all callbacks. All ten final version/entry records
conserve calls and return classifications, with zero bad readbacks. Averages
execute16,345,928 times and change the live virtual-time origin16,341,113 times;
their return equals the actual updated origin. Eligibility executes49,214,257
times, exercising both decisions in both versions. Actual tasks named BusyBox
account for6,692 average calls and6,496 eligibility calls, positive in both
versions. The remaining calls include busy controller workers and kernel
activity;65.6 million calls are not a BusyBox-only census or a general proof.
The output differential does not independently establish scheduler fairness.

[Timings](../../../archive/experiments/rt-component-runtime/native-entry/sched-data/timings.csv) include the explicit exec hold and existing
L1 grace periods:

| Operation | Minimum | Median | Maximum |
| --- | ---: | ---: | ---: |
| Five-entry switch |1,218.580 ms|2,266.410 ms|2,283.408 ms|
| Refused update and reversal |817.046 ms|823.781 ms|894.295 ms|
| Native small-argument fork/exec/wait |1.097 ms|1.316 ms|1.540 ms|
| Compiled small-argument fork/exec/wait |1.031 ms|1.443 ms|5.570 ms|

The48 fork/exec/wait samples per guest include pipe creation, fork and wait.
Mmap/touch/munmap medians are68.271 us native and70.065 us compiled, with broad
spread. All compiled entries carry diagnostic counters. These measurements
do not isolate scheduler-call or switching overhead and do not establish zero
ordinary-call cost.

[Program readback](../../../archive/experiments/rt-component-runtime/native-entry/sched-data/programs.csv): average159 slots/six functions/
1,302 JIT bytes; eligibility207/nine/1,181, identical sizes in both versions.
Their verifier work is225 and250 processed instructions; manager3,945.
Every limit remains1,000,000. LLVM18.1.3 component/runtime lowering bundles,
commands, source snapshots and logs remain compressed. The unchanged L1 image
has source commit `afcb9745d94aecc2c106f8908342d2ff27172d3b`, bzImage SHA256
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`, at
`.build/rt-native-entry-20261014-01/image-final`. This is the previously measured
generic typed replacement substrate and verifier extensions, not an
unmodified stock kernel or a newer concurrent gitlink. Neither console reports
a kernel warning, oops or stall.

The [fresh preceding exec regression](../../../archive/experiments/rt-component-runtime/native-entry/sched-data/exec-regression-checks.csv)
runs at `results/rt-sched-exec-regression-20261014-01/`:61 checks pass on the
final shared harness, with all three source/authority inputs unchanged and the
same256 exec/file/type cases each and eight outputs. [Run table](../../../archive/experiments/rt-component-runtime/native-entry/sched-data/runs.csv)
cites both new raw roots; neither has a failed attempt. Saved119 filesystem
lifecycle and130 rseq checks are additionally re-extracted, not re-executed.
All raw output is compressed and retained; canonical IR/BTF/images are neither
copied nor retired. No whole-image batch, compiler rule or kernel patch runs.
The ledger covers these runtime entry registrations. General source effects,
all live users/aliases, wait/interrupt handover, layout migration with rollback,
complete runtime preparation and physical code/storage reclamation remain open.
