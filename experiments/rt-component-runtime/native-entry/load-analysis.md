# Original load decay switched and compared with native returns

Linux's original `__accumulate_pelt_segments` now executes and switches with
the five preceding scheduler/setup entries. Separate native/compiled KVM
matches256 exec results (144 success/112 E2BIG),256 file cases,256 type cases
and eight32-line BusyBox outputs. All77 [checks](../../../archive/experiments/rt-component-runtime/native-entry/load-data/checks.csv) pass,
including eight held exec switches, eight partial-update reversals and six
final registration inverses. This adds one executed runtime original; WK's
admission totals and the80% target are unchanged.

[Selection](../../../archive/experiments/rt-component-runtime/native-entry/load-data/selection.csv) uses WK's completed scoped `163005Z`
table. The new function, ID4603, admits its own body and closure. It computes
decayed scheduler-load contributions using scalar inputs and the original
immutable32-entry `runnable_avg_yN_inv` table. Its native unit is
`kernel/sched/build_policy.o`, which includes `pelt.c`, not a separate
`pelt.o`. LLVM extraction retains that table's initializer with the body.
The compiler's existing constant-table lowering preserves it; there are no
new native imports, source writes, compiler rules or KOperations.

One ELF object per version contains six original entries and their direct
local subprograms. Version2 applies O3 to the same source. The previous
per-function write declarations are unchanged. Actual body loading,
publication, reversal and inverse execute in the unchanged compiled C
`load.c`, `tracing.c` and `tracing_set.c`; the manager selects six entries
within its existing eight-entry capacity. C++/libbpf still prepares ELF/BTF/maps
and field declarations. [Source readback](../../../archive/experiments/rt-component-runtime/native-entry/load-data/source-regression.csv)
matches the executed C/C++ sources, header and runner to the final files.

Raw final execution: `results/rt-busybox-load-20261014-03/`. Each separate KVM
boot uses four vCPUs and1 GiB. Both actual entry versions bind native BTF26155
and execute112,476 load-decay calls,4,348 attributed to actual BusyBox tasks.
Both have positive-period inputs and positive BusyBox attribution. After
synchronous removal, all12 version/entry records conserve source entries,
completions and return classifications, with zero bad readbacks. The existing
average/accounting/argument-bound readbacks remain checked. Each entry's
direct-call graph is immutable; publication remains per entry with unchanged
layouts, not an atomic six-entry caller view.

The [scalar differential](../../../archive/experiments/rt-component-runtime/native-entry/load-data/pelt-replay.csv) observes completed native
Linux calls in the native guest using an admitted read-only exit observer.
No compiled source replacement is installed there. It records the first512
BusyBox-attributed input/return tuples, marking each record complete after its
fields are written. The observation limit does not limit source execution.
The compiled guest later feeds every recorded tuple through a separate pure
scalar replay entry in each compiled version. All1,024 results match native
Linux exactly, retaining input order and multiplicity. The actual published
entries are measured separately; replay adds no entry-execution credit.

[Observed domain](../../../archive/experiments/rt-component-runtime/native-entry/load-data/oracle-domain.csv):271 distinct tuples, periods1–2,
512 nonzero native returns. This checks this finite native input set and the
retained table, not all possible periods/arguments or scheduler fairness.
Diagnostic replay uses another loading of each same component ELF and libbpf
transport; it is not the runtime's publication policy. The native observer
processes57 verifier instructions and both replay programs321. Actual load-decay
entries have291 slots, three functions and1,626 JIT bytes in each version;
their verifier work is404. Manager remains3,945, every limit1,000,000.

[Timings](../../../archive/experiments/rt-component-runtime/native-entry/load-data/timings.csv) include the held exec and L1 grace periods:

| Operation | Minimum | Median | Maximum |
| --- | ---: | ---: | ---: |
| Six-entry switch |1,570.972 ms|2,719.013 ms|2,735.165 ms|
| Refused update and reversal |801.782 ms|830.352 ms|1,033.271 ms|
| Native small-argument fork/exec/wait |1.121 ms|1.361 ms|2.663 ms|
| Compiled small-argument fork/exec/wait |1.142 ms|1.475 ms|8.444 ms|

The48 ordinary fork/exec/wait samples per guest include pipe creation, fork and
wait. Compiled entries carry test counters; the native guest carries the exit
observer. Mmap/touch/munmap medians are67.358/70.038 us native/compiled with
broad spread. These costs do not isolate switching or load-decay call overhead
and do not establish zero ordinary-call cost. Ordinary source calls inspect
no runtime journal.

[Run history](../../../archive/experiments/rt-component-runtime/native-entry/load-data/runs.csv) retains four raw roots. Run01's seven-entry
candidate completes native Linux, then stops before publication: `entity_lag`
has an ELF machine-code symbol but BTF lookup returns ENOENT(-2). Only the
first five version1 programs load; no replacement is attached and no compiled
workload is credited. [Entry evidence](../../../archive/experiments/rt-component-runtime/native-entry/load-data/candidate-entry.csv) and raw
`candidate-btf.log.gz`/`candidate-elf.log.gz` distinguish missing callable type
metadata from a verifier rejection. WK own-body admission does not supply a
native attachment prototype. The final controller names a missing symbol and
lookup error explicitly. No prototype is invented or check relaxed; that
candidate needs its original native prototype retained before replacement.

Run02 executes the six-entry group without the scalar oracle. Run03 adds the
native observer/replay and supplies the final77 checks; selected Linux source
is byte-identical between them. `results/rt-load-sched-regression-20261014-01/`
freshly repeats the preceding five-entry group on the final harness and passes
68 checks, with source and both field tables unchanged. Saved119 filesystem
lifecycle/130 rseq checks are re-extracted, not re-executed.

LLVM18.1.3 component/runtime bundles and raw commands/logs remain compressed.
The unchanged generic L1 image has source commit
`afcb9745d94aecc2c106f8908342d2ff27172d3b`, bzImage SHA256
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`, at
`.build/rt-native-entry-20261014-01/image-final`; it is not an unmodified stock
kernel or a newer concurrent gitlink. Neither final console reports a warning,
oops or stall. No whole-image batch or kernel patch is added. Failed expanded
work is compressed only after this analysis and CSVs push; canonical assets
stay in place. General source-effect collection, all-user/alias ownership,
wait/interrupt handover, layout migration and rollback, complete runtime
preparation and physical reclamation remain open.
