# BusyBox allocator metadata component

Linux's original `pcpu_block_update` now runs as a typed component with two
compiled layouts and the compiled runtime's drain, migration and inverse
journal. Separate native/eBPF four-CPU KVM agrees on all 368 source calls,
225 complete observations and eight publications under 128 concurrent BusyBox
mount/file workloads. Sixteen failed copy/publication attempts retain completed
old work; four nondefault-field inverses refuse. This operates on three private
records. It does not replace Linux's live allocator or increase the live BusyBox
replaceable share, which remains zero.

## Selection and compilation

The [saved WK BusyBox table](../../archive/history/wk-runs/wk-busybox-coverage-20261012.csv)
marks this member closure-complete; [the selected row](pcpu-selection.csv)
preserves that classification. It owns eight signed integer fields in the
32-byte `pcpu_block_md` record. Real callers in `mm/percpu.c` maintain allocation,
free and scan hints, including lines 730, 763, 795, 1022, 1029 and 1055 in the
selected source. Its small pointer-free state makes a useful second BusyBox
component after accounting, while exercising an internal LLVM calling convention
and a real allocator layout. It is a static Linux helper; compilation exposes a
typed component entry for these private callers, not a native routing hook.

[Selection run 01](../../results/rt-busybox-pcpu-20261012-01/) reads canonical
IR in place and extracts only this function. Its two machine-call entries in the
selection graph are integer `tzcnt` instructions. Existing assembly/integer
lowering converts both to ordinary eBPF arithmetic with zero KOperation bindings;
no KOperation or native-set entry is added. LLVM has merged the eight-integer IR
structure with another identical record. Source debug information and original
BTF identify it as `pcpu_block_md`; the IR structure spelling is not its identity.

The selected definition uses `fastcc`. The new product C++ `export-abi` tool
creates an ordinary C export with a direct Fast-convention call to the unchanged
internal body. It preserves physical argument attributes and source formal
descriptions. C definitions are untouched; unsupported public conventions refuse.
The existing import tool still checks the LLVM calling convention, physical ABI
and logical source types before adopting a provider's physical BPF description.
The host control uses actual Clang internal calls and a stateful record: all 33
C entries match the original C caller, the implementation instructions remain
unchanged, and another convention refuses. Host controls are diagnostics.

Each version is a separate BPF provider object, with the Linux implementation as
a subprogram. The caller/runtime/migration is another object. Typed libbpf ELF
linking produces a resident graph of direct calls before admission. The original
export contract equals canonical Linux BTF; the changed contract differs. A real
old-layout caller importing the new symbol is refused. Two test entry roles
use the same exported allocator member; CSV `min`/`max` labels come from the
shared migration harness and are not two Linux allocator functions.

## Layout and transaction

[Layout CSV](pcpu-layout.csv) records an eight-byte unsigned `reserved` prefix,
default zero, moving every retained field by eight bytes. The existing C++ BTF
relayout tool changes 26 actual memory addresses and updates source debug types.
The migration generator emits C that copies all eight integer leaves, initializes
the prefix, and refuses reverse migration if its current value is not zero.
No Python code implements the algorithm or migration. The native-only second
layout oracle copies named fields into an original-size record, runs the
unmodified original algorithm, and copies back; the transformed source is not
its own oracle. That oracle is absent from the eBPF graph.

In each of eight trials, two old callers stop between two source invocations.
Closing entry admission does not change their version. A complete scan blocks
migration until both return; later entries refuse while closed. Copying all three
owned records and publishing both entry descriptors occurs under one reserved
runtime generation. An injected second-object copy failure aborts to the
post-drain old state. A stale predecessor on the second descriptor reverses the
first published descriptor, retaining old state. Successful publication releases
one coherent code/layout graph. Removing a superseded registration preserves the
new descriptors. Migration back uses current state; an unsupported added-field
value is refused, then its current value is repaired before another drain.

These descriptors are runtime-owned entry registrations, not callbacks, timers
or work items registered by this Linux helper. The helper performs no such
registrations. The complete private closure has three stable, disjoint owned
records and no escaped object pointers. General Linux per-CPU object discovery,
embedded records, all kernel layout users, saved contexts and executable-reference
retirement are not established.

## KVM results and failures

Raw runs are [02](../../results/rt-busybox-pcpu-20261012-02/),
[03](../../results/rt-busybox-pcpu-20261012-03/),
[04](../../results/rt-busybox-pcpu-20261012-04/) and
[05](../../results/rt-busybox-pcpu-20261012-05/).
[Attempt/results CSV](pcpu-results.csv) keeps failures separate from execution.
Run 02's native comparison completes, but the compiled worker rejects with
`R1 invalid mem access 'mem_or_null'`: the export lacked formal descriptions
when the existing memory-contract pass ran. The repaired compiler supplies
those descriptions before lowering. The existing pass derives the bounded
writable extent through the internal call and emits its checked contract;
the exporter adds no trust or nonnull assumption. Run 03 then admits and matches.

Run 02's absent ftrace fallback left an unfiltered trace; it is not allocator
coverage evidence. Run 03 safely leaves tracing off but its pattern incorrectly
requires trailing whitespace after an available function name. The exact-name
repair in run 04 traces `pcpu_block_update` directly. Run 05 repeats the same
component object and native source objects with ordinary-entry timings. Its
complete filtered traces retain 7,065/7,201 native kernel calls, with 4,489/4,645
in BusyBox processes and 1,408/1,305 in the workload shell. There are no missing
trace entries. [Trace CSV](pcpu-trace.csv) includes other tasks separately.
These actual native kernel calls are distinct from the 368 compiled calls on
private records. An acknowledged FIFO keeps the mount/file producer active
through the controller's work instead of precomputing its request file.

Both guests use the existing fixture-free L1 image in place: Linux 7.1.8,
Clang/LLVM 18.1.3, image SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`,
four CPUs and 1 GB RAM. This is the older measured L1 image, not the latest SC
native-set image. Worker/manager process 6,490/10,754 instructions against the
unchanged 1,000,000 limit; [admission CSV](pcpu-verifier.csv) retains the initial
rejection too. [Actual exports](pcpu-exports.csv) contain two source versions,
in one worker graph with 1,583 instructions, 6,802 JIT bytes and 14 functions.
Source, runtime, generated migration and rollback all execute as verified eBPF.

[Cases](pcpu-cases.csv) include all eight original fields, both inactive/active
layouts, code stamps and source counts. [Journal observations](pcpu-transactions.csv)
record partial publication and reversal. Complete normalized storage is compared
byte for byte between the guests and retained compressed in raw results; its
large hex dump is not committed.

| Run 05 measurement | Native median | eBPF median |
|---|---:|---:|
| Copy three records and publish | 355 ns | 760 ns |
| Close through successful publication, including fault controls | 801,544 ns | 884,229 ns |
| Ordinary entry, two source invocations | 690 ns | 3,131 ns |

[Publication timings](pcpu-timings.csv) and [128 ordinary entries](pcpu-ordinary.csv)
include controller invocation cost; eBPF entries include the test-run syscall and
compiled entry bookkeeping. They are finite fixture measurements, not isolated
callee timings or a zero-overhead result. The Linux body has direct calls and
no runtime lookup, switch counter or conditional rebinding. Both typed graphs
remain resident; the fixture chooses its graph at entry. Independently loaded
post-handoff code, atomic instruction/caller patching and zero total ordinary-call
overhead remain open. No kernel change, new KOperation or whole-image batch was run.
