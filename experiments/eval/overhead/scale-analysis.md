# RQ2: call costs across the witnessed functions

**229/279 witnessed functions have common body classes without task suspension;
two further functions have matched wall spans across suspension. Compiled call
samples cover 233 functions and active bindings cover 235. RQ2 remains
incomplete.** [Current prices](scale-current-coverage.csv),
[counts](scale-current-coverage-summary.csv), [scope](scale-scope-summary.csv).
The original 266-name reports remain frozen at 196 common, 200 sampled and 207
active. [Historical prices](scale-coverage.csv), [historical counts](scale-coverage-summary.csv).
The latest committed ledger adds [thirteen witnesses](scale-scope-additions.csv),
ten with new body comparisons and three still unpriced. Fifty names
in the current task scope lack a body price.
[The attribution summary](scale-attribution.md) and [108 repeat/code rows](scale-attribution.csv)
put the largest differences beside actual checks, calls, loop state and code
growth, with separate protocol/compiler versions and explicit causal limits.
[Recorded stops and observation gaps](scale-current-stops.csv) retain 233 rows covering every one
of the 50 remaining names, retaining source and protocol distinctions.
The [retained syscall-entry study](../../../archive/experiments/eval/overhead/scale-kept-entries/analysis.md) adds four
prices in a separate native build that keeps these exports out of line.
Its probe-free request differences are1.72–6.37ns/call across both batch sizes
and repeats, including the unchanged client loop.
The preceding [access-time and iterator study](../../../archive/experiments/eval/overhead/scale-atime-input/analysis.md) adds two
real-entry prices through original helper composition and checked listing reads.
Its earlier [source-callee replay](../../../archive/experiments/eval/overhead/source-callees/analysis.md) retains the older
image's clock-helper refusal.
Counts are unions across separate images
and replacement sets, not functions active together. No completed eBPF-kernel
cost is claimed.

The main comparisons and helper diagnostics comprise **234 real KVM boots and
5,464 passing workload windows**, with native Linux booted separately for each
comparison. Pilots, admissions and refused attempts are additional, excluded
records. Both forms use one monotonic clock, checked against the TSC clocksource
before and after each boot. Ordinary workload boots have no call probes;
observed body/callee spans include tracing and exclude the entry binding jump.
Probe disturbance is reported separately and never subtracted into a binding
price. Input joins match workload, repeat, window, CPU, suspension class and
logical scalar argument words; numeric address words retain all bits, while
other pointers generally match only NULL state.
Headline body prices give equal weight to matched class medians. Sparse calls,
including creation of controller output logs, can therefore outweigh repeated
workload calls in that statistic. The [shared-memory filesystem study](../../../archive/experiments/eval/overhead/scale-shmem/analysis.md)
also reports prices for each workload/input class and the retained-call distribution.
The task fixtures additionally preserve actual syscall words and checked fixed
user-page contents. Mutable kernel objects and allocation histories are not
equated, so these descriptive spans are not a causal compiler tax for every
source input. Prices from different protocols are never pooled.

| Comparison or diagnostic | KVM boots | Checked windows | Data and analysis |
|---|---:|---:|---|
| Native syscall calls retained before LTO | 8 | 264 | [Four new prices; actual syscall words and ordinary request windows](../../../archive/experiments/eval/overhead/scale-kept-entries/analysis.md) |
| Access-time decisions and input iterator cleanup | 8 | 312 | [Two new prices, checked timestamps and listing bytes](../../../archive/experiments/eval/overhead/scale-atime-input/analysis.md) |
| Broader native-call catalog and frame-decoder control | 10 | 312 | [Four new body prices; uncalled wrappers unpriced](../../../archive/experiments/eval/overhead/scale-catalog/analysis.md) |
| Shared-memory filesystem creation | 12 | 268 | [One new price plus nested-helper diagnostic](../../../archive/experiments/eval/overhead/scale-shmem/analysis.md) |
| First broad workloads | 8 | 240 | [112 common functions](../../../archive/experiments/eval/overhead/scale-primary/scale-functions.csv) |
| Expanded devices/performance work | 8 | 192 | [142 common functions](../../../archive/experiments/eval/overhead/scale-supplement/scale-functions.csv) |
| Pipe-limit/kernel-log controls | 4 | 12 | [2 additional functions](../../../archive/experiments/eval/overhead/scale-controls/scale-functions.csv) |
| Explicit task-context syscalls | 8 | 120 | [21 additional functions](scale-task-analysis.md) |
| Additional syscall wrappers | 8 | 120 | [4 additional functions](../../../archive/experiments/eval/overhead/scale-syscall-more/analysis.md) |
| Newly available file/pipe/memory bodies | 8 | 192 | [19 additional functions](../../../archive/experiments/eval/overhead/scale-arrivals/analysis.md) |
| Larger per-CPU allocations | 8 | 24 | [1 additional function](../../../archive/experiments/eval/overhead/scale-percpu/analysis.md) |
| Unchanged sysfs permissions | 8 | 24 | [1 additional function](../../../archive/experiments/eval/overhead/scale-kernfs/analysis.md) |
| Corrected serial and kernel-log helpers | 8 | 24 | [2 refreshed comparisons](../../../archive/experiments/eval/overhead/scale-serial-controls/analysis.md) |
| Corrected narrow-result calls and new sysfs nodes | 8 | 264 | [1 additional function; 7 refreshed comparisons](../../../archive/experiments/eval/overhead/scale-serio/analysis.md) |
| Group sorting, ramfs and console palettes | 8 | 264 | [2 additional functions; six source/load refusals retained](../../../archive/experiments/eval/overhead/scale-witnesses/analysis.md) |
| No-fault reads with numeric address inputs | 8 | 264 | [1 additional function; recursive observer repaired](../../../archive/experiments/eval/overhead/scale-nofault/analysis.md) |
| Concurrent BPF code allocations | 8 | 24 | [1 additional function](../../../archive/experiments/eval/overhead/scale-jitpack/analysis.md) |
| Isolated scheduler bodies and expanded CPU/program-load work | 8 | 240 | [2 additional functions](scale-isolated-core/analysis.md) |
| Absolute monotonic timer requests | 8 | 24 | [1 additional function](../../../archive/experiments/eval/overhead/scale-timers/analysis.md) |
| User-output and count-query wrappers | 8 | 120 | [5 additional functions; native fault behavior repaired](../../../archive/experiments/eval/overhead/scale-queries/analysis.md) |
| Personality query and identity source refresh | 8 | 120 | [1 additional function; eight entry/load stops retained](../../../archive/experiments/eval/overhead/scale-identities/analysis.md) |
| File checks and memory-pin arguments | 8 | 264 | [3 additional functions; one unmount input mismatch retained](../../../archive/experiments/eval/overhead/scale-file-core/analysis.md) |
| VMA merge predicates and serial baud changes | 8 | 264 | [3 additional functions; original local helper closure retained](../../../archive/experiments/eval/overhead/scale-vma-serial/analysis.md) |
| Verifier register-state helpers | 8 | 264 | [2 additional functions; fixed initializer widths and bounded BPF-load differential](../../../archive/experiments/eval/overhead/scale-verifier-state/analysis.md) |
| Further witnessed verifier initializer | 8 | 264 | [1 additional function; two original-body controls unchanged](../../../archive/experiments/eval/overhead/scale-reg-not-init/analysis.md) |
| Signal layout and source-based unmount argument roles | 8 | 288 | [2 additional functions; same unmount object and authority](../../../archive/experiments/eval/overhead/scale-signal-layout/analysis.md) |
| Scalar record in the verifier | 8 | 264 | [1 additional function; all three machine argument words retained](../../../archive/experiments/eval/overhead/scale-tnum/analysis.md) |
| File-reference release with original local helper | 8 | 240 | [1 additional function; locked atomic instruction preserved](../../../archive/experiments/eval/overhead/scale-file-ref/analysis.md) |
| Scheduler helper call tree | 4 | 96 | [Real helper work](../../../archive/experiments/eval/overhead/scale-boundary/scale-boundary-summary.csv) |
| Formatter/CPU-offline call trees | 4 | 96 | [Real helper work and unexplained delays](../../../archive/experiments/eval/overhead/scale-arrivals-boundary/analysis.md) |

The [file-reference comparison](../../../archive/experiments/eval/overhead/scale-file-ref/analysis.md) adds one body price
after240 passing windows/3,144 samples. Both native/compiled forms retain one
locked compare-and-exchange; roots grow13→22 instructions and full graphs26→38.
Body medians110→110/115→115ns round equally; retained calls all take the final
reference success path, so the cold helper remains unpriced. An eight-root
source refresh retains local callees; a finite seven-provider wave and a
current-linker replay expose later source/entry barriers without native-call
registrations. These admissions are separate from measured root coverage.

The [scalar-record comparison](../../../archive/experiments/eval/overhead/scale-tnum/analysis.md) adds tnum_step after
264 passing windows and 1,536 samples. Both repeats round to30→30ns despite
25→108 instructions; the highest-set-bit calculation alone expands3→70
instructions, with no memory guards, native calls or saved loop state.
All9,984 program-load decisions and1,792 retained mathematical set results
including the pilot agree. The observer now retains all three machine argument
words; the prior216 priced functions have no affected multiword records.

The [signal/unmount comparison](../../../archive/experiments/eval/overhead/scale-signal-layout/analysis.md) adds two body
prices after 288 passing windows and 1,344 samples. Both repeat orders agree on
2,304 checked signal/child records and 768 ramfs cycles. Generic source/entry
argument analysis repairs the unmount observation classes without changing its
object or authority. The signal body measures 40→30/30→30 ns; the unmount body
100→120/70→70 ns. Their complete generated graphs have 143/35 instructions,
respectively. No fixed cost per check or whole-command speedup follows.

The [query comparison](../../../archive/experiments/eval/overhead/scale-queries/analysis.md) adds five original syscall
entries with exact request words and checked user-output bytes. A legal NULL
destination first exposed an incorrect compiler trap; honoring the helper's
existing address-word contract fixes it without changing the verifier.
Both repeat orders pass 120 windows/7,680 samples. The group-count query adds
22.715/24.691 ns per ordinary request: its root allocates 56 bytes of loop
state and calls generated loop functions even for a zero-size query. Full
generated code is retained beside root counts. Source annotations added: zero;
containing WK acceptance is pending.

The [identity refresh](../../../archive/experiments/eval/overhead/scale-identities/analysis.md) adds personality, whose
ordinary unchanged-query windows add 1.170/1.193 ns per request despite rounded
40→40 ns body medians. The other eight selected functions receive no price:
four admit but lack native BTF entries, and four lack registered native callees.
Ten available images confirm the four missing BTF entries; an unavailable
eleventh image and a failed source-intake attempt remain explicit.

The [file-core refresh](../../../archive/experiments/eval/overhead/scale-file-core/analysis.md) adds rw_verify_area,
generic_file_rw_checks and is_valid_gup_args after 264 passing windows and
6,759 samples. The file command now performs checked kernel copies, reaching
the original copy check. Its 30→40 ns body medians accompany four NULL guards
and 31→113 root instructions. Refreshing an older entry tool applies the
already committed unused-register rule to umount_check: it executes and
restores, but its full address words do not match in that historical study.
The later signal/unmount study derives actual argument roles and adds its price.
Six other selected roots retain native-callee admission refusals.

The [VMA/serial comparison](../../../archive/experiments/eval/overhead/scale-vma-serial/analysis.md) adds three prices after
264 passing windows/7,717 samples. Retaining original local helper bodies
admits the two VMA predicates. Their exact address-word classes match only in
the reversed-order repeat; unmatched samples remain unpriced. The serial job
checks 768 actual baud transitions and restores the original settings. The
baud encoder adds 462.5/470 ns per observed call: its root excludes two generated
loop functions, and the complete graph has 697 instructions/2,696 bytes plus
128 bytes of saved loop state. Static dispatch/check counts explain extra work
without assigning a causal nanosecond charge to each operation. Four newer
committed execution witnesses extend the current union to 278; only the baud
encoder gains a price here. The frozen run itself selected 276 names, before
two additional committed V execution receipts were joined into current coverage.

The [verifier-state comparison](../../../archive/experiments/eval/overhead/scale-verifier-state/analysis.md) adds two
original register-state helpers after 264 passing windows/1,920 samples.
All9,984 fixed BPF-load requests retain equal decisions, including bounds and
released-pointer refusals. A generic short-fill rule preserves source bytes
and scalar field widths, with complete zero-pointer words still checked by L1.
Both roots add two NULL checks and grow27→84/32→99 instructions, without native
boundary calls or saved loop state. First-helper body medians reverse
40→85/80→70ns; second-helper medians30→35/30→30ns. The probe-free admission
command also reverses1.020→0.888. These observations do not isolate a timing
charge per inserted check. The initial wrong-context zero-active attempt stays
separate; the corrected source snapshot and both run orders pass. WK acceptance
of the generic compiler change remains pending; annotations added zero.

The [further witnessed register initializer](../../../archive/experiments/eval/overhead/scale-reg-not-init/analysis.md)
adds bpf_mark_reg_not_init to a frozen279-name scope. Both repeat medians round
to30→30ns, while its root grows29→86 instructions and adds two explicit NULL
checks, without native boundaries or saved loop state. All264 windows and
9,984 BPF-load decisions match; observed compiled arms count27,648 real entries.
Its large whole-command ratios cannot be explained by these unresolved body
spans. No causal compiler speedup or zero-overhead claim follows. The current
source refresh also retains both preceding controls' exact BPF text and
source-authority tables. No new rule or annotation is added for this price.

The corrected narrow-result comparison's ordinary file ratios are 1.038–1.392, pipe ratios
1.102–1.243, process-creation ratios 1.138–1.237 and BusyBox ratios 1.004–1.053.
Other jobs and isolated controls retain large repeat variation and ranking
reversals. All copies, windows and checked output hashes remain visible; no
faster copy is chosen as a compiler price. Actual JIT/native inspection records
inserted checks, original-layout per-CPU address helpers, real callees, generated
loop state and code growth. Parent/helper timing distinguishes variable helper
work from unexplained delays; neither a small root nor subtracting a traced
callee isolates ordinary binding cost. Each linked report gives the actual
counts and the limits of its attribution.

The [new witness comparison](../../../archive/experiments/eval/overhead/scale-witnesses/analysis.md) adds group sorting and
console palettes through normal Linux interfaces. All 1,536 group-sort requests,
768 ramfs cycles and 768 palette readbacks pass, plus the ordinary workloads.
Group medians are rounded 30/30 ns; palette medians stay around 2 ms, including
actual I/O delays. Code inspection identifies two checked-read calls in the
group root and four checked reads/four NULL guards/ten native boundaries in the
palette root, with no loop-state sites in either. Six other new witnesses initially remain
unpriced after explicit source-layout, argument-contract or load refusals.
The [no-fault follow-up](../../../archive/experiments/eval/overhead/scale-nofault/analysis.md) recovers one using the landed
address-word packet rule and a typed current-task observer: 4,896 samples/twelve
common classes, full observed address values, zero pairing or recursion losses.
Its generated JIT memory guard explains ten of the sixteen extra static root
instructions, while body medians round to 30/30 ns in both repeats.

The [timer protocol](../../../archive/experiments/eval/overhead/scale-timers/analysis.md) obtains 1,125 common real converter
input classes during fixed absolute requests. This 250 Hz image does not deliver
high-resolution timer events: none of those matched helper inputs equals an
unrounded request/slack endpoint. Actual periodic expiries, request records and
late wakes stay explicit. Converter medians reverse 280/410→260/240 ns despite
identical code; the two added JIT loop checks cannot be assigned the entire gap.
The timer job's near-equal duration largely consists of waiting, not CPU work.

In the frozen original 266-name tables, seventy functions lack common body prices without suspension: 59 inactive,
seven without completed samples and four without common non-suspended classes.
Two of those four have [15 matched suspended classes](../../../archive/experiments/eval/overhead/scale-suspended/analysis.md)
for cpuhp_kick_ap and preempt_schedule_irq. Their wall latencies include waiting
and other tasks' execution; they are kept separate from body prices. Thus 198
functions have some matching observed span, while 68 lack even that comparison.
[Every remaining name's actual per-protocol stops](../../../archive/experiments/eval/overhead/scale-serio/remaining-stops.csv)
retains entry-layout/argument/site refusals, missing native helper registrations
and load failures. The three syscall wrappers that lack native-entry calls also
refuse on the task image because their real native callees are unregistered in
that context; no compiled workload or timing credit follows those refusals.

The [isolated scheduler profile](scale-isolated-core/analysis.md) keeps callers
native and recovers actual account_system_time and need_active_balance calls.
The latter adds twelve NULL guards and five per-CPU/runqueue address-helper
sites; its body medians vary 160/335→655/785 ns. This profile's BusyBox, file,
pipe and process jobs pass, with ordinary ratios and probe disturbance retained.
The later [larger code-allocation workload](../../../archive/experiments/eval/overhead/scale-jitpack/analysis.md) reaches
__flush_tlb_all, obtaining 24 common classes/660 samples. Both forms retain two
CR4-write call sites; the compiled form adds interrupt-helper boundaries. Body
medians reverse 26,663/26,738.5→26,610.5/25,847.75 ns. Sparse scheduler classes,
mutable state and privileged flush work prevent a causal nanosecond cost per
inserted check or helper.

Creating new sysfs nodes exposed a second correctness defect: a native boolean
returned in AL was tested through EAX, so leftover pointer bits made false appear
true and left nodes inactive. The [generic late narrow-result repair](../../../archive/experiments/eval/overhead/native-result-width/analysis.md)
materializes the defined bool/byte/short result bits; 20 compiler controls and
four original-source pilot boots pass. Eight affected graphs then pass 264
windows, with seven fresh common-class prices and one new kernfs_activate_one
comparison. The [serial/kernel-log profile](../../../archive/experiments/eval/overhead/scale-serial-controls/analysis.md)
then completes fresh comparisons for all eight affected names: prb_next_seq has
a boolean mask and one loop-check site, with rounded 50/50 ns medians in both
repeats. Old compiler prices remain historical columns, not measurements of
the repair. Containing WK acceptance is pending; source annotations added: zero.

The task study exposed an unsound trap on a legal NULL source call. Its
[generic compiler repair](../../../archive/experiments/eval/overhead/task-null-contract/analysis.md) preserves the NULL
path and obtains strict verifier refusal; containing WK acceptance is pending.
Source annotations added: **0**; one existing observer-only type relocation
attribute is reused. No verifier budget or native registration changes obtain
these prices. Twenty distinct report controls pass; the new report/code/coverage
extracts replay exactly, with prior protocol price columns unchanged.

The protocol details below retain their original cohort counts; the current
union and totals are the ones above.

The expanded protocol adds eight matched KVM boots and 192 complete checked
windows. All 162 bindings restore and all workload outputs match native.
It samples every entry for names with at most 2,048 entry observations in the
first primary repeat, retaining one-in-eight sampling for busier names. This
choice uses counts, not favorable timings. Workload children disable ASLR in
both arms so stack-address arguments can match. Device work adds 256 null/full
checks, 512 PTY roundtrips and an actual UART write per job; all eight serial
logs contain all three UART markers. Eight software performance counters per
job open successfully. [Expanded per-function data](../../../archive/experiments/eval/overhead/scale-supplement/scale-functions.csv),
[all 192 windows](../../../archive/experiments/eval/overhead/scale-supplement/scale-workloads.csv),
[ordinary/observed ratios](../../../archive/experiments/eval/overhead/scale-supplement/scale-workload-ratios.csv).
The ordinary pipe ratios are 1.110–1.147, file ratios 1.112–1.143, and device
ratios 1.001–1.006. Other job families retain substantial run variation, including
the syscall mixture's 1.130–2.785 range; these are two repeat medians, not bounds.

Entry/return pairing now uses a per-task stack of eight observed calls. IRQ
entry functions can change interrupt nesting inside their body, so the original
interrupt-context key could not find their start record at return. Stack
overflow discards timing records and increments a loss counter; it does not
bound kernel execution. The separate four-boot pilot pairs all 744 native and
732 compiled irq_enter_rcu calls, with no pairing/recursion losses, and supplies
1,805 retained samples across four functions. [Pilot](../../../archive/experiments/eval/overhead/scale-pairing-pilot/scale-summary.csv),
[counters](../../../archive/experiments/eval/overhead/scale-pairing-pilot/scale-counter-totals.csv). The expanded protocol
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
observer recursion misses are zero. [All records](../../../archive/experiments/eval/overhead/scale-boundary/scale-boundary-samples.csv),
[per-call-count summary](../../../archive/experiments/eval/overhead/scale-boundary/scale-boundary-summary.csv).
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
penalty to code generation. [Expanded code counts](../../../archive/experiments/eval/overhead/scale-supplement/scale-code-counts.csv)
and [decoded edges](../../../archive/experiments/eval/overhead/scale-supplement/scale-code-edges.csv) preserve this negative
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
[Control data](../../../archive/experiments/eval/overhead/scale-controls/scale-functions.csv),
[workloads](../../../archive/experiments/eval/overhead/scale-controls/scale-workloads.csv). The coverage union becomes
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
[Every function](../../../archive/experiments/eval/overhead/scale-primary/scale-functions.csv),
[summary](../../../archive/experiments/eval/overhead/scale-primary/scale-summary.csv),
[actual preparation/load stops](../../../archive/experiments/eval/overhead/scale-primary/scale-input-stops.csv),
[each repeat](../../../archive/experiments/eval/overhead/scale-primary/scale-function-repeats.csv).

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

[All complete windows and checked-output hashes](../../../archive/experiments/eval/overhead/scale-primary/scale-workloads.csv),
[ratios](../../../archive/experiments/eval/overhead/scale-primary/scale-workload-ratios.csv),
[observation disturbance](../../../archive/experiments/eval/overhead/scale-primary/scale-observer-cost.csv).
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
[All comparison classes](../../../archive/experiments/eval/overhead/scale-primary/scale-matched-classes-00.csv),
[retained-sample medians/tails](../../../archive/experiments/eval/overhead/scale-primary/scale-retained-distributions.csv),
[observer misses](../../../archive/experiments/eval/overhead/scale-primary/scale-observer-loss.csv).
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

[Code counts](../../../archive/experiments/eval/overhead/scale-primary/scale-code-counts.csv),
[decoded calls and jumps](../../../archive/experiments/eval/overhead/scale-primary/scale-code-edges.csv).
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
[Pilot extract](../../../archive/experiments/eval/overhead/scale-pilot/scale-summary.csv). Raw is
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
