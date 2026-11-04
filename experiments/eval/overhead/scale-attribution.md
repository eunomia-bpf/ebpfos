# What the largest observed differences contain

[The CSV](scale-attribution.csv) places actual repeat costs beside decoded
native/JIT instruction counts, checked reads/writes, NULL guards, native calls,
loop checks and loop-state sizes. It selects up to three largest reported body
differences within each of twenty-seven protocols, retaining both repeats and count
ranges across both actual code copies per form. Smaller protocols retain zero
or negative differences too. Prices are not combined across workloads, images
or compiler versions; no faster copy is selected. All 108 rows equal their source
repeat tables. [Readback](scale-attribution-readback.csv).

Examples show both the additional work and its attribution limits. Times are
observed native→compiled body medians in ns, including probes and excluding
the binding jump. Kernel object contents and helper work generally are not matched.

| Function and protocol | Repeat 0 | Repeat 1 | Actual work and limit |
|---|---:|---:|---|
| push_rt_tasks, supplement | 50→25,890.5 | 50→6,030 | 11→35 root instructions; one NULL guard and one loop-check site. Both forms call push_rt_task; unequal helper-work mixtures prevent assigning the large ratio to these sites. |
| need_active_balance, corrected serio | 505→897.5 | 920→1,505 | 70→355 instructions; twelve NULL guards/seven native boundaries, including five per-CPU/runqueue address helpers. No loop-state sites. Scheduler state remains a confounder. |
| ktime_expiry_to_cycles, timers | 280→410 | 260→240 | 47→201 instructions/two JIT loop checks. The ranking reverses with identical code; no constant timing charge per loop check follows. |
| proc_tgid_stat, arrivals | 5,120→4,731 | 4,730→6,161 | 4→22 root instructions/four NULL guards and a real formatter callee. Root size excludes that callee's work. |
| vga_set_palette, witnesses | 2,044,534→2,108,925 | 2,141,185→2,144,884.5 | 39→75 instructions/four checked reads/four NULL guards/ten native boundaries. Port writes and I/O delays dominate these millisecond spans. |
| no-fault predicate, nofault | 30→30 | 30→30 | 23→39 instructions, including a generated range guard around a CPU-state byte load. No calls or loop state. Rounded equality is not a zero-cost proof. |
| __x64_sys_munmap, kept-entries | 3120→3360 | 2961→3530 | 8→37 instructions/two generated frame-read guards/one NULL check. Sparse successful cleanups receive equal class weight; fixed invalid requests remain50→50ns. Native helper state is not matched. |
| __x64_sys_dup3, kept-entries | 30→40 | 30→40 | 9→47 instructions/three generated frame-read guards/one NULL check; no loop state. Ordinary fixed requests add3.28–6.37ns/call across both batch sizes/repeats. |
| atime_needs_update, atime-input | 45→70 | 40→70 | 86→162 root instructions; four checked reads/three NULL guards; full reachable graph222 instructions and one adapted clock-helper boundary. No loop state; coarse inode classes retain different return mixtures. |
| input_seq_stop, atime-input | 30→40 | 30→40 | 12→24 root instructions; full graph73 instructions, with two checked reads and a nested native unlock call. Native inlines the fast unlock. No loop state. |
| complete_with_flags, catalog | 2270→2475 | 985→1020 | 27→37 instructions; one additional NULL guard; same three destinations with a call/return replacing the native unlock tail jump. Queued wake-up work is not matched. |
| tty_unlock_slave, catalog | 130→210 | 135→207.5 | 19→15 instructions; native inlines unlock work, compiled calls the separately replaced tty_unlock entry. Smaller code adds a component call; no loop state. |
| shmem_create, shmem | 1980→3465 | 2040→2610 | 5→21 instructions; three NULL checks and one native helper call, replacing a native tail jump; no loop state. Equal class weights include sparse output-log creations; dedicated workload prices are below. |
| getgroups query, queries | 30→50 | 30→50 | 40→50 root instructions; 56-byte saved loop state and generated group/callback calls even for the zero-size query. The full generated graph is 296 instructions/1,050 bytes. Ordinary requests add 22.715/24.691 ns. |
| tty_termios_encode_baud_rate, vma-serial | 155→617.5 | 187.5→657.5 | 93→58 root instructions hides a 697-instruction generated graph and 128-byte loop context. Its step has three switches/63 constant arms; static counts do not price individual branches. |

The [signal/unmount study](../../../archive/experiments/eval/overhead/scale-signal-layout/analysis.md) adds two small
comparisons with complete generated graphs: signal layout 40→30/30→30 ns and
54→143 instructions, unmount 100→120/70→70 ns and5→35 instructions. The unmount
graph includes a checked read; signal arithmetic helpers serve branches outside
the sampled nonpositive-code inputs. No native calls or loop state occur in
either graph. Rounded equality does not erase the additional code.

The [scalar-record comparison](../../../archive/experiments/eval/overhead/scale-tnum/analysis.md) gives30→30ns in both
repeats despite25→108 instructions. Its highest-set-bit computation expands
3→70 instructions/12 conditional branches, with no memory checks, calls or loop
state. This isolates a static code-generation cost without a per-instruction
timing charge; the observed medians remain below useful timing resolution.

The [file-reference study](../../../archive/experiments/eval/overhead/scale-file-ref/analysis.md) retains the single
locked compare-and-exchange in both forms. Root growth13→22 instructions and
full graph growth26→38 coexist with110→110/115→115ns medians. The compiled
root compares the returned old value where native uses condition flags. The
cold helper and its source guard are outside every retained input path; the
actual helper has no NULL test. A backward return-join jump is not a loop.

The [retained syscall study](../../../archive/experiments/eval/overhead/scale-kept-entries/analysis.md) uses a separate
native build with four compiler noinline attributes, not source annotations.
Both forms retain these call boundaries. The original instruction payloads
compare equally before native LTO; actual entry counters cover all fixtures.
Its four roots each have one native operation boundary and zero loop state.

Inserted source checks and generated machine checks are different counts. The
[no-fault code](../../../archive/experiments/eval/overhead/scale-nofault/analysis.md) has a guarded load despite zero IR
checked-read/NULL-guard sites. One native byte-load instruction corresponds to
eleven JIT instructions including address setup and the failure path: ten of
the net sixteen added static instructions occur around that load. This is a
structural explanation without an individual timing price. Root counts exclude
generated callees and are not dynamic instruction or branch frequencies.

Loop counts distinguish inline JIT loop checks from saved state and outlined
groups. The [earlier code analysis](scale-analysis.md) retains
pcpu_next_md_free_region's 96-byte context and chacha_permute's 168-byte context,
with actual generated group calls. Their generated callees are additional code;
a smaller root does not imply a smaller complete graph. Sparse samples and
unmeasured trip counts limit timing attribution.

Separate [scheduler call-tree measurements](../../../archive/experiments/eval/overhead/scale-boundary/scale-boundary-summary.csv)
find native/compiled parent medians of 130 ns for common one-helper cases,
with 40–50 ns inside that helper. Repeated helper calls can take tens or hundreds
of microseconds. This shows why a coarse pointer class cannot establish a
120–518× code-generation penalty. The
[formatter/CPU-offline diagnostic](../../../archive/experiments/eval/overhead/scale-arrivals-boundary/analysis.md) finds large
delays both inside and outside helpers. Those separate runs do not retroactively
price each earlier sample; subtracting traced helper intervals does not isolate
ordinary binding cost.

The source-version columns mark the native-result-width repair and its eight
affected graphs. Older affected-graph prices remain historical; corrected
serio/serial profiles give fresh comparisons. No check or verifier limit is
removed for an ablation. Whole-workload tables retain their separate probe-free
native runs; these body differences are not a completed eBPF-kernel overhead.

This reads existing real KVM results, with **zero new executions**. Totals stay
234 boots/5,464 checked windows and 229/279 body comparisons. [The reader](scale_attribution.py)
and exact source tables are frozen in
`results/u-overhead-kept-entries-20261019/comparison-inputs.zip`, which passes CRC.
No canonical whole IR, BTF or image is copied. Source annotations added: **0**.

The [remaining-name table](scale-current-stops.csv) retains 233 recorded protocol
and source outcomes for all 50 names lacking a body price: 44 never activate in
these runs, two activate without completed samples and four have no common
non-suspended class. Two of those four have separate suspended wall comparisons.
These are recorded outcomes on the existing images, not a new compiler replay
or an assertion that every earlier diagnostic is the latest compiler failure.
Missing registered callees, native entry/layout constraints and absent matching
inputs remain explicit. [The collector](scale_remaining.py) replays byte for byte;
the preceding source tables remain in `results/u-overhead-source-closure-20261019/comparison-inputs.zip`;
the latest opaque-source/callee tables, coverage and collector are frozen in
`results/u-overhead-kept-entries-20261019/comparison-inputs.zip`.

The [shared-memory filesystem comparison](../../../archive/experiments/eval/overhead/scale-shmem/analysis.md) adds one price
and two repeat/code rows. Its repeated mode0600 file classes measure310→320/320→320 ns;
exclusive tmpfs classes measure300→320/310→435 ns. The larger class-weighted
summary above gives sparse output-log calls the same weight as repeated creates.
A separate nested-probe diagnostic measures410 ns parents/320 ns helper medians
in both forms;it does not price the three checks or a standalone boundary tax.
All98 rows retain their own protocol. Latest readers/source tables are frozen in
`results/u-overhead-kept-entries-20261019/comparison-inputs.zip`.

The [broader-catalog run](../../../archive/experiments/eval/overhead/scale-catalog/analysis.md) adds four measured functions
and six top-three repeat/code rows. All four prepared syscall wrappers remain
unpriced:the image dispatcher inlines them andcalls their underlying helpers,
so successful requests produce zero calls to the replaced wrapper symbols.
Disabled-probe counts are left empty in the request extract. A separate two-boot
control validates actual-BTF frame decoding on the already priced personality
entry;its1368 calls per form and40→40ns body median add no new scope name.
