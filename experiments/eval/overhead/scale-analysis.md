# RQ2: call costs across the witnessed functions

**The first scaled comparison measures 112 functions on common sampled input
classes, from 132 functions with compiled call samples. The 266-function target
is not yet met.** Eight real KVM boots offer every name, link 162 functions on
one image, and complete 240 checked workload windows with no workload or entry
restoration errors. The two run orders retain 194,799 call samples and 21,588
observer recursion misses. Missing observations never receive a zero price.
[Every function](scale-primary/scale-functions.csv),
[summary](scale-primary/scale-summary.csv),
[actual preparation/load stops](scale-primary/scale-input-stops.csv),
[each repeat](scale-primary/scale-function-repeats.csv).

Native and compiled arms boot separately on the same image, use the same six
fixed jobs and use CLOCK_MONOTONIC, including bpf_ktime_get_ns in probes.
The first repeat runs native before compiled; the second reverses both ordinary
and observed arm order. Five windows per job and arm give these **ordinary,
probe-free whole-command** ratios, compiled/native:

| Workload | Ratio across the two repeats |
|---|---:|
| BusyBox script, CPU hotplug and scheduling workers | 0.893–1.043 |
| 256 file write/read/truncate/rename/unlink sequences | 0.708–1.313 |
| 4,096 checked 128-byte pipe messages and EOF | 1.118–1.145 |
| 128 fork/BusyBox-exec/wait sequences | 0.631–1.112 |
| 2,048 protection changes and page sentinels | 0.702–1.155 |
| 256 credential, CPU, signal-zero and error-path sets | 1.225–1.276 |

[All complete windows and checked-output hashes](scale-primary/scale-workloads.csv),
[ratios](scale-primary/scale-workload-ratios.csv),
[observation disturbance](scale-primary/scale-observer-cost.csv).
Every output agrees with its native counterpart. Timings include process launch,
the user loop, functional checks and cleanup, and exclude program loading and
publication. The large reversal between repeats remains visible: these shared-
host runs do not establish a BusyBox, file or process-creation speedup. Pipe and
credential windows are slower in both repeats. Instrumented workload ratios
are kept separately; their disturbance is never subtracted from call spans.

The raw call observer samples one in eight entries and keeps a reservoir of
128 completions per CPU and window. Comparisons match workload, repeat, window,
CPU, context-switch status and logical scalar argument words; pointers are
classified as NULL or non-NULL. Narrow values are masked to BTF widths and void
return bits are ignored. Pointer contents and allocation histories are **not**
equated. Call durations include tracing and actual callees; the entry binding
jump is outside this source-body bracket. They do not isolate a complete
ordinary-call or binding-only price. Returns stay visible independently of the
input join, including naturally different clock readings.
[All comparison classes](scale-primary/scale-matched-classes-00.csv),
[retained-sample medians/tails](scale-primary/scale-retained-distributions.csv),
[observer misses](scale-primary/scale-observer-loss.csv).
Per-function prices are medians of matched class medians, with equal class
weighting. Sampled p99s describe the retained samples, not population tails.
Sparse cells, unmatched arguments, migrations and nesting losses stay explicit.

Actual JIT/native code inspection covers the 12 largest aggregate span gaps
plus two pilot controls. It identifies concrete extra work without assigning
unmeasured nanoseconds to individual instructions:

- **Inserted checks:** is_mergeable_anon_vma has 13 checked-read calls and five
  explicit NULL guards. Its root grows from 51 native instructions/150 bytes to
  118 JIT instructions/385 bytes; class medians are 100/190 ns. Helper bodies are
  additional code, outside those root size counts.
- **Calls across the compiled/native boundary:** __set_cpus_allowed_ptr calls
  the same two real native callees in both forms, while its root grows from
  38 to 79 instructions and adds six NULL guards. Its observed class-median
  difference changes from +3,395.5 to +200 ns between repeats. Stateful callee
  work and tracing prevent attributing that entire difference to the boundary.
- **Loop state:** pcpu_next_md_free_region creates a 96-byte loop context and
  calls its generated bounded group. Only nine retained native/compiled samples
  and three common classes support its 35/410 ns aggregate, so it is sparse.
  update_vsyscall contains two actual JIT calls to arch_bpf_timed_may_goto;
  those are recorded separately from source/native call boundaries.
- **Code generation:** update_vsyscall grows from 115 native instructions/501
  bytes to 574 JIT instructions/2,416 bytes, including five NULL guards and the
  loop checks. Its class medians are 140/460 ns. cputime_adjust grows from 61 to
  191 instructions, with 4→19 conditional branches and 4→14 stack-memory
  instructions; its medians are 70/112.5 ns.

[Code counts](scale-primary/scale-code-counts.csv),
[decoded calls and jumps](scale-primary/scale-code-edges.csv).
These are structural explanations, not timed ablations. No checks or loop
operations were removed. The workload does not force loop-check exhaustion;
the existing loop-completion limitation remains open. A native-equal bounded
workload cannot prove equivalence for every source input.

The remaining scope is recorded rather than hidden. Of the 266 names, 179 had
retained lowered IR and authority; all 87 other original definitions were
recovered and compiled. Existing cold preparation emits 158 from the former
group and 19 from the latter. Of these 177, 15 refuse actual loading or binding;
89 never reach that entry stage. Several names need different existing image
registrations or task-context selection; others retain argument/entry-site
restrictions. These refusals do not revoke their historical linking receipts,
and a union of historical images does not authorize their joint loading here.
Of 162 active functions, two have reserved notrace entries and no timing probe;
30 have no completed compiled sample in this protocol. A further 20 sampled
functions lack a common input class. Consequently **RQ2 remains incomplete**.

Raw: `results/u-overhead-scale-20261019/primary/`, with the exact consumed
objects, authority tables, manager, probes, clients, build dependencies, actual
KVM commands, entry bytes/JIT exports, compressed serial/output and every sample.
The selected-source recovery, original loader refusals and archived pilot
diagnostics remain under `results/u-overhead-scale-20261019/`. All key CSVs are
at most 1 MB. Eight reporting checks pass: altered clocks, type widths,
checked output, failed jobs, missing samples and bad restoration refuse;
zero samples leave prices blank. No extra KVM run is used for report tests.

The measurement scope is every original function with a positive compiled-entry
witness in the linked-function ledger at the start of this study: **266 names**.
[The frozen scope](scale-scope.csv) retains their source modules and preceding
execution evidence. This is a union across scoped images, not a claim that all
266 functions were active together. The existing small timing studies remain
historical results; their numbers are not new measurements for this scope.

Measurement is in progress. Each real-entry comparison must use the same original
implementation and image in its native and compiled arms, the same workload
inputs, and CLOCK_MONOTONIC (including bpf_ktime_get_ns in removable probes).
Sampled windows retain counts, input classes, CPU, migration, pairing failures
and context-switch observations. Calls that never return cannot supply a
completed entry/return duration; they stay visible instead of receiving a
fabricated zero cost. Workload comparisons use separately booted native runs.

Complete BusyBox scripts, file operations, pipes and process creation are
priced with probes detached as well as in diagnostic observed runs. The
observed/unobserved difference describes measurement disturbance and is not
subtracted from individual call times. Loaded copies and reversed run orders
retain placement and shared-host variation. Static instruction/check/call/loop
counts can explain plausible costs but cannot alone establish causal timing
attribution. No source semantics, checks, authority or verifier budget changes
are part of this experiment. Only the selected witnessed-function cut is
compiled or loaded; no whole-image batch is run.

The timing transport now passes a four-function pilot in four separate real
KVM boots: native and compiled, each with and without probes. All four bodies
load, bind and restore; all 24 complete workload windows return success and
their checked outputs agree. The corrected observer retains 667 call samples.
Three functions have common sampled scalar/NULL-state classes; arch_align_stack
has none because stack addresses and randomized results differ. Its cost stays
blank. This validates the measurement path, **not the 266-function objective**.
[Pilot counts](scale-pilot/scale-summary.csv),
[per-function coverage](scale-pilot/scale-functions.csv),
[workloads](scale-pilot/scale-workload-ratios.csv).

Raw: `results/u-overhead-scale-20261019/pilot-v2/`, including actual commands,
compressed serial/export output, code bytes, entry journals, samples and the
consumed source/input archives. The initial four-boot diagnostic remains at
`results/u-overhead-scale-20261019/pilot/`: its reader compared unused upper
register bits for narrow C values and undefined void-return registers.
The corrected reader masks to the native BTF scalar widths and omits void
return bits. It reads arguments before the entry timestamp and records
NULL/non-NULL for pointers; it does not equate pointee state. CPU, workload,
window, logical argument words and context-switch status define each
comparison class. The table takes the median of the matched class medians,
with equal class weighting; it is not a population-weighted mean or an
isolated binding price. Probes include unrelated activity in marked windows.
The first pilot reader also matched returned values. For the larger study,
returns are recorded separately: a clock-reading function must not lose its
entire comparison merely because its two correct time values differ. Sampled
result ranges and set equality remain in each class row; they are bounded
observations, not a per-function semantic proof.

Pilot image: L1 Linux 7.1.8, aa8331b8475b, four CPUs/4GiB, the approved verifier
extensions, unchanged one-million instruction limit and inherited 2,048
subprogram ceiling (upstream 256). LLVM18.1.3 emits BPFv4 bodies and BPFv3
manager/probes. These are partial-kernel measurements on L1, not a complete
compiled kernel or an unmodified upstream verifier. No annotations are added.
