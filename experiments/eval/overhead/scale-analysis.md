# RQ2: call costs across the witnessed functions

**Current coverage: 186/266 functions have common sampled input classes,
and 191 have completed compiled-call samples. RQ2 remains incomplete.**
[All 266 names and the observation protocols](scale-coverage.csv),
[coverage counts](scale-coverage-summary.csv). Prices from different observation
protocols remain separate; no faster copy or protocol is selected for a pooled
headline. The earlier 145 use scalar/NULL-state classes. The additional 21
use actual syscall words and checked fixed user-page contents; arbitrary mutable
kernel objects remain unmatched. These descriptive body/callee spans do not
establish a causal compiler tax for every source input.

The [larger per-CPU allocation workload](scale-percpu/analysis.md) adds a
comparison for pcpu_block_update on 520 common offset classes. Eight KVM boots
pass 24 windows, retain 6,127 samples and restore the binding. The whole-job
rankings reverse, and rounded body medians 30/30 ns do not establish zero cost.
The union becomes 186 common/191 sampled/205 active, leaving 80 unpriced
(61 inactive, 14 without completed samples, five without common unsuspended
classes). Main comparison/diagnostic totals are 52 boots/972 checked windows;
pilots/admissions/refusals stay separate. No source annotation is added.

The [two-root call-tree diagnostic](scale-arrivals-boundary/analysis.md) adds
four boots/96 matching windows, taking the main comparison/diagnostic total to
44 boots/948 windows. Its 24 records distinguish the process formatter's real
callee work from CPU-offline cancellation and retain unexplained outliers.
Residual rankings change between repeats; they are not isolated binding prices.

The [newly available body comparison](scale-arrivals/analysis.md) adds 19
file, pipe and memory functions from 29 new retained WK bodies. All 23 emitted
versions activate and restore; eight KVM boots pass 192 windows and retain 54,347
call samples with zero observer recursion losses. Ordinary file ratios are
1.038–1.392, pipe 1.102–1.243 and process creation 1.138–1.237, across the two
run orders. These 23-function replacements form a separate protocol from the
162-function runs below. Native/JIT counts for the largest 12 gaps retain checks,
per-CPU address helpers and real callees; their stateful work remains unisolated.
The union is now 205 active/191 sampled/185 with common classes, leaving 81
unpriced: 61 inactive, 14 active without completed samples and six with unmatched
samples. Main comparison/diagnostic studies total 40 KVM boots/852 checked windows;
pilots, admission and refused attempts remain separate. Source annotations +0.

The [task-context extension](scale-task-analysis.md) adds 21 real-entry functions
on an existing image with the required native helper registrations. Eight new
KVM boots pass 120 workload windows, retain 38,304 call samples with zero observer
recursion losses, and provide both ordinary whole-syscall windows and observed
body/callee spans. A legal NULL call exposes an unsound inserted trap; the
[generic compiler repair](task-null-contract/analysis.md) retains strict refusal
instead of publishing that version. Its native control gets no compiled price.
Across the separate profiles, 183 names have active bindings, 172 have samples
and 166 have common classes; these are unions rather than simultaneous counts.
The remaining 100 comprise 83 inactive, 11 active without completed samples
and six without matching classes. The completed comparison/diagnostic protocols
now total 32 KVM boots and 660 passing workload windows; pilots, admission runs
and failed attempts remain separate. No complete compiled-kernel cost is claimed.

The expanded protocol adds eight matched KVM boots and 192 complete checked
windows. All 162 bindings restore and all workload outputs match native.
It samples every entry for names with at most 2,048 entry observations in the
first primary repeat, retaining one-in-eight sampling for busier names. This
choice uses counts, not favorable timings. Workload children disable ASLR in
both arms so stack-address arguments can match. Device work adds 256 null/full
checks, 512 PTY roundtrips and an actual UART write per job; all eight serial
logs contain all three UART markers. Eight software performance counters per
job open successfully. [Expanded per-function data](scale-supplement/scale-functions.csv),
[all 192 windows](scale-supplement/scale-workloads.csv),
[ordinary/observed ratios](scale-supplement/scale-workload-ratios.csv).
The ordinary pipe ratios are 1.110–1.147, file ratios 1.112–1.143, and device
ratios 1.001–1.006. Other job families retain substantial run variation, including
the syscall mixture's 1.130–2.785 range; these are two repeat medians, not bounds.

Entry/return pairing now uses a per-task stack of eight observed calls. IRQ
entry functions can change interrupt nesting inside their body, so the original
interrupt-context key could not find their start record at return. Stack
overflow discards timing records and increments a loss counter; it does not
bound kernel execution. The separate four-boot pilot pairs all 744 native and
732 compiled irq_enter_rcu calls, with no pairing/recursion losses, and supplies
1,805 retained samples across four functions. [Pilot](scale-pairing-pilot/scale-summary.csv),
[counters](scale-pairing-pilot/scale-counter-totals.csv). The expanded protocol
retains 210,850 samples from 148 compiled functions, with common classes for
142; its 8,907 observer recursion misses remain explicit. Together with the
primary protocol this gives 143 common-class names, not 266.

The first expanded native-only control fails three syscall windows because
it expected EINVAL from iopl/ioperm. Actual image disassembly and the corrected
native control show ENOSYS: these configured implementations return -38.
The corrected client records exact availability/error results and requires
native/compiled output equality. The failed native boot remains under
`results/u-overhead-scale-20261019/supplement/`; it launches no compiled arm and
receives no cost credit. Corrected raw is in `supplement-v2/` under that parent.

A focused four-boot call-tree diagnostic keeps the same 162 active compiled
functions but observes only push_rt_tasks and its real native callee,
push_rt_task. All 96 workload windows pass. Parent and callee timestamps use
the same monotonic clock; nested child intervals are counted as a union rather
than added twice. All 1,522 records fit inside their parent interval, and
observer recursion misses are zero. [All records](scale-boundary/scale-boundary-samples.csv),
[per-call-count summary](scale-boundary/scale-boundary-summary.csv).
Most calls invoke the helper once: native/compiled parent medians are both
130 ns, helper medians 40–50 ns and remaining observed time 80–90 ns. Equal
rounded medians do not establish zero overhead. Calls with two to four helper
invocations can spend tens to hundreds of microseconds in that helper. One
native 201,205 ns outlier retains 149,974 ns outside the helper interval.
This demonstrates unequal helper-work mixtures and unisolated delays; it does
not retroactively explain every earlier sample or turn the residual, which
includes probes, into an isolated binding price.

The largest expanded coarse-class gap is push_rt_tasks: 50/15,960.25 ns, with
per-repeat compiled/native ratios 517.81 and 120.6. Actual root code is only
11→35 instructions, one added NULL guard and one static JIT loop-check call;
both versions call the same native helper. The call-tree observations above
show why that coarse pointer class cannot support attributing a 120–518×
penalty to code generation. [Expanded code counts](scale-supplement/scale-code-counts.csv)
and [decoded edges](scale-supplement/scale-code-edges.csv) preserve this negative
alongside the earlier structural attribution. chacha_permute separately carries
a 168-byte loop context and generated group call; its 220/485 ns class medians
include that work. Its smaller root excludes generated callees, so it does not
mean the complete graph is smaller than native.

Four additional native/compiled KVM boots exercise two otherwise unobserved
core functions through 128 unchanged pipe-max-size writes/readbacks and 128
kernel-log end seeks per window. All 12 windows match. do_proc_uint_conv_pipe_maxsz
has 768 native and 768 compiled samples, with 30/40 ns class medians;
prb_next_seq has the same counts and 50/50 ns medians. These remain observed
body/callee spans, not zero-overhead or binding-price claims.
[Control data](scale-controls/scale-functions.csv),
[workloads](scale-controls/scale-workloads.csv). The coverage union becomes
145; control prices are separate columns rather than pooled with earlier jobs.

Before the task-context extension, the comparison protocols and two diagnostics have
24 real KVM boots and 540 passing workload windows; pilots, source-admission
guests and the failed native control are additional, separate records. The
remaining 121 names comprise 104 not active on this image, 11 active without a
completed observed call, and six with no common sampled input class. Two of
the active names have reserved notrace entries. Some syscall names still have
no entry observations despite explicit userspace syscall requests; actual
x64_sys_call disassembly has no direct transfer to those retained named
bodies. A symbol/binding receipt cannot manufacture a call sample. Context-
appropriate loading, callable entry coverage and stronger object-state matching
remain required before claiming all 266 per-call costs. No verifier rule,
budget, native registration, compiler lowering or source contract annotation
is changed to obtain these results. Nine report checks pass, including rejection
of a child duration outside its parent.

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
CPU, context-switch status and the first five logical ABI argument words; pointers are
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

The [frozen 266-name scope](scale-scope.csv) comes from the original positive
compiled-entry ledger. It is a historical union across images, not concurrent
execution of every name on this image. Only this named cut was extracted,
compiled or loaded; no whole-image batch or canonical IR/BTF/image copy ran.

The corrected initial pilot uses four KVM boots, passes 24 workload windows
and retains 667 samples with three common-class functions.
[Pilot extract](scale-pilot/scale-summary.csv). Raw is
`results/u-overhead-scale-20261019/pilot-v2/`. The earlier four-boot diagnostic
at `pilot/` compares unused upper register bits and undefined void-return
bits. The corrected observer masks logical values to BTF widths. Its first
reader also matched return values; the larger studies retain return ranges
separately so different correct clock readings cannot suppress comparisons.
No pilot is promoted into the 266-function target.

All raw remains under `results/u-overhead-scale-20261019/`, including selected
source recovery, complete loader refusals, consumed source/input archives,
actual commands and compressed serial/output. `derived-ir.zip` retains only the
266 selected original definitions, 179 lowered units, 177 prepared units and
three manifests; no complete canonical IR, BTF or image is copied. Its 625
members pass CRC readback. [Report replay checks](scale-readback.csv) retain
byte-for-byte regeneration of all five final report protocols and both code
tables. `scale_report.py --raw results/u-overhead-scale-20261019/primary --out OUT`
reads a completed protocol without compiler/KVM calls; substitute
`supplement-v2`, `pairing-pilot`, `boundary` or `controls` for other protocols.
`scale_coverage.py` joins the named
coverage tables without pooling prices. The runner requires a fresh output
directory so another attempt cannot replace already consumed inputs.

Actual substrate throughout: L1 Linux7.1.8 #6, image aa8331b8475b, four CPUs and
4GiB, actual TSC before/after readbacks, the approved verifier extensions,
unchanged one-million instruction budget and inherited 2,048-subprogram ceiling
(upstream 256). LLVM18.1.3 emits BPFv4 bodies and BPFv3 manager/probes;
GCC13.3 builds the shared scheduling client. Native means the original Linux
paths on that same L1 image. These are partial-kernel measurements, not a
complete compiled kernel or unmodified-upstream-verifier result. Source
contract annotations added: **0**. One observation-only type relocation attribute
lets the probe read the native task layout; it states no NULL, lifetime or
write-authority invariant.
