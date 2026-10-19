# File checks and memory-pin arguments at their actual entries

The longer comparison passes **eight KVM boots/264 complete workload windows**
in both run orders. All four bindings execute and restore, with **6,759 body
samples and zero observer recursion losses**. Three functions gain matching
body classes; the unmount callback has 22 native and 25 compiled samples but
no matching full address words, so it remains unpriced. Current coverage is
**208/274 body comparisons, 213 sampled and 219 active** across separate images
and replacement sets. Two more names have suspended wall comparisons; 66
still lack a body price. Main comparisons/helper diagnostics total 148 KVM
boots/2,724 passing windows, excluding admissions and pilots.
[Actual functions](scale-functions.csv), [repeat costs](scale-function-repeats.csv).

The file-copy check has the steadiest addition: native/compiled body medians
are **30→40 ns in both repeats**, with six common classes. Its root grows
31→113 instructions and 114→443 bytes, retaining four source NULL guards;
there are no native-call boundaries or loop-state sites. The read/write range
check grows 30→96 instructions and 89→331 bytes, with four NULL guards and
one checked-read call. Its nine matched classes contain only 22 native/37
compiled samples: medians are 30→70 then 40→40 ns. Those sparse classes do
not establish a fixed 40 ns charge for the added checks. The pin-argument
check grows 36→59 instructions with one checked-read call and no explicit
NULL guard or loop state; 27 exact-word classes give 30→30 then 37.5→35 ns.
Its pointed-to flag/lock values and mutable kernel state are not fully matched.
Root counts exclude the checked-read helper bodies. No native boundary or
generated loop-state site explains this cohort's root costs.
[Code counts](scale-code-counts.csv), [all matched classes](scale-matched-classes-00.csv).

Probe-free ratios are 0.991–1.101 for BusyBox, 1.136–1.179 for the expanded
file workload, 1.079–1.141 for pipes, 1.006–1.271 for process creation and
1.010–1.024 for the witness job. The file arms include **1,536 checked kernel
copies** in addition to their ordinary roundtrips. Each request uses the same
4 KiB contents, explicit offsets and file modes; kernel object addresses and
histories are not equated. Native Linux boots separately, with the same
monotonic clock and verified TSC clocksource. Body probes include observation
work and exclude dispatch. Other ordinary work and probe disturbance are not
subtracted into a price per check or a completed compiled-OS cost.
[Workload ratios](scale-workload-ratios.csv), [observer cost](scale-observer-cost.csv).

Ten selected original definitions compile from configured Linux C against the
existing RT image. Four admit and prepare: `rw_verify_area`,
`generic_file_rw_checks`, `is_valid_gup_args` and `umount_check`. Six refuse
before execution because actual native callees are missing: the file-reference
warning helper, `make_vfsuid`, `is_mergeable_anon_vma` for both merge checks,
`in_group_p` and `_raw_spin_lock_irqsave`. No helper registration or source
annotation is added. [Source/load outcomes](source-outcomes.csv).

The first four-boot pilot passes 44 workload windows and retains 1,051
samples, with two common-function comparisons. Three entries activate; the
unmount callback refuses load because an older entry tool reconstructs a
mandatory `void *` argument that the body does not use. Source admission is
not native-entry admission. The actual load refuses `UNKNOWN` reference size;
no compiled unmount timing is credited.
[Initial pilot](initial-pilot-summary.csv).

The existing committed rule in b0da5edeb preserves that unused register as a
scalar, with no memory capability. Rebuilding the entry restorer and ABI audit
from de22600c3 and committed headers applies that rule. The four original
sources, admitted load objects and field-authority tables match. The other
three prepared objects remain byte identical; only the unmount callback
changes. A four-boot rerun passes 44 windows with all four replacements
executing and restoring to native selection. It retains 1,120 samples with
zero observer recursion losses. [Entry comparison](entry-tool-comparison.csv),
[current pilot](current-pilot-summary.csv).

The rebuilt tools pass 23 existing compiler controls, including refusing an
unused argument with a declaration contract, a used erased address and wrong
packet widths/indices. Their host return/state controls also match; these are
diagnostics, not KVM execution. An initial test invocation mixes concurrently
edited controls with the committed tool and fails the new field-view case;
the first frozen test lacks a Python helper. Both setup failures are retained.
The complete committed controls and their helpers pass.
[Compiler controls](entry-tool-controls.csv).

The file workload now adds **64 real kernel file copies per window** to its
256 ordinary read/write/truncate/rename/unlink roundtrips. Every 4 KiB copy
checks contents, size, both explicit offsets and unchanged descriptor offsets.
The source is unchanged across those copies. The added ordinary operation
reaches the original generic file checks, which the previous file workload
never called. The separate witness job retains group-sort, ramfs mount/write/
read/unmount and console-palette readbacks. BusyBox, pipes, process creation
and the other ordinary jobs run in both forms. These native and compiled
pilots pass; their timings are excluded from the main comparison.

The current pilot samples all four functions, but only two have matching input
classes. Address words retain every bit: kernel-stack array addresses and
unmount dentry addresses do not match in this short run. They are not merged
into a NULL-only class to obtain a price. Other pointer parameters retain the
existing NULL-state classification; mutable pointed-to objects generally are
not equated. The larger comparison keeps those limitations explicit.

Raw: `results/u-overhead-file-core-20261019/{source,entry-current,pilot,current-pilot,primary}/`.
`derived-inputs.zip` retains the ten selected source/lowered units, objects,
field tables, both prepared-entry versions and pilot extracts.
`entry-tools-source-controls.tar.gz` retains the two rebuilt tools, committed
relative source dependencies and compiler controls. Actual consumed sources,
inputs, commands, raw verifier failures and KVM output are compressed beside
them. Canonical whole IR, BTF and images are referenced in place. LLVM
18.1.3/BPF and the inherited L1 Linux 7.1.8 image keep the approved generic
checks and unchanged 2,048-subprogram/one-million-instruction limits. New
compiler/verifier rules: **0**; source annotations: **0**.

All 14 main report tables replay byte for byte; 24 actual native/JIT roots
are inspected. All 49 report-test invocations (22 distinct controls) pass.
The attribution's 72 rows equal their source repeat tables; all 66 missing
names retain 298 recorded outcomes. Four consumed/derived/report archives
pass CRC, and the tool/source/control archive passes full member readback.
[Readback](readback.csv). `comparison-inputs.zip` freezes the current readers,
selected code text and attribution/remaining source tables. Main observer
counters report zero unmatched returns, migrations and read failures.
