# Publishing a second compiled min/max graph after drain

The compiled runtime now publishes a prepared entry binding under the same
writer that records and closes entries. In four-vCPU KVM, eight publications
between two real compiled min/max versions match separate native Linux across
384 complete observations and 80 source calls. Calls held at the update request
finish entirely in their old graph; subsequent calls use the new graph on the
same live objects. Busy and stale-zero publication attempts refuse. The source
calls themselves remain direct, with no switching lookup or counter.

This is publication between two already resident, typed caller graphs. Both
versions and their caller closures are admitted before the first entry. Their
objects and executable references remain resident throughout the measurement;
no instruction patching or text reclamation occurs. Independently allocated
cross-program call targets, after-handoff loading and complete Linux entry/frame
integration remain separate work. This result does not establish a general
component switch or retirement protocol.

Final raw is `results/rt-resident-switch-20261012-06/`, untracked. Earlier attempts
`-01/` through `-05/` remain alongside it; `-04/compiled-diagnostic/` retains a
focused worker trace. Source snapshots, compiler commands/recipes, contracts,
objects, LLVM/disassembly, verifier logs, KVM serial, complete state and timings
are compressed. The successful runs also retain complete compressed scratch
archives. [Key CSV](switch.csv), [complete observations](switch-cases.csv),
[publication timings](switch-timings.csv) and [ordinary-call batches](switch-ordinary.csv)
are below one megabyte each. `extract_switch.py` verifies complete comparisons
and the final benchmark call structure before extracting those tables.

## Preparation and compiled publication

Each provider object contains Linux's original min/max exports and their
private helper. Version one retains the selected component's out-of-line
helper. Version two internalizes non-exported members and uses ordinary LLVM
inlining of that helper into its owners. `version_object.cpp` is a C++ LLVM
packaging tool; it namespaces definitions and marks internal functions for
inlining. There is no source specialization, new algorithm or fixed-input
assumption. The two emitted provider instruction sequences differ; their
Linux callable prototypes and type versions agree. Both min and max contracts
also match the original canonical Linux BTF, read in place.

The provider versions are lowered separately and emitted as `v1.o` and `v2.o`.
The caller/runtime object contains the independent entry, producer, scanner,
link policy and publication policy, plus versioned min/max callers. Its known
source closure is assembled before lowering, retaining the existing boundary
measurement's logical/actual ABI limit rather than bypassing an ELF refusal.
The existing typed ELF wrapper checks all four actual provider imports by
symbol, BTF prototype and type version, then uses ordinary libbpf relocation
for direct source calls.
The resulting complete graph is stock-admitted on L1. General separate-object
packaging of scalar-reader runtime interfaces remains open; this experiment
uses source assembly for those known runtime dependencies only.

The compiled control entry prepares the target through the existing link
scanner over an immutable, bootstrap-owned export registry. Handles describe
actual resident min exports from the worker's program/BTF/function records.
Each handle names this prepared component graph, whose min and max call targets
are fixed and admitted. It is not an executable capability. Bootstrap owns the
loaded object and its references for the entire run. Native mode uses symbolic
labels; CSVs normalize only the code-version labels to graph index one or two.
All other source fields, counters, generations, record states and errors match.

`ebpfos_execution_publish` acquires the inventory writer and checks closed
admission, completed successful selection, a complete successful zero drain,
its retiring version, and its generation against the generation acquired by
the writer. It then changes the binding and releases admission under that same
writer. A new entry selects the binding and reserves its pending record under
the writer; it cannot observe a partially published graph. Failure preserves
the old binding and source state. A failed writer attempt may conservatively
advance the inventory generation, so another inspection is required.

The owner must supply the complete affected inventory, already admitted typed
code, stable registry membership and owned executable references. The new
policy checks publication conditions; it does not discover that closure or
turn compatibility metadata into code authority. It publishes one entry graph,
not a set of instruction patches or a code-release decision.

## Actual in-flight calls and shared state

Three min/max objects are initialized once at bootstrap. Their samples are
never reset or copied during the eight updates. One actor runs min and another
max on independent objects, on CPUs 1 and 2. Each enters its version-specific
caller, executes the first direct source call, retains checked local words,
and waits before its second source call. A third actor on CPU 3 stays in the
independent entry prelude, holding only stable request scalars. The observer
runs on CPU 0. Test delays use stock `bpf_loop` and compiled callbacks; native
mode uses bounded C callback loops. There is no native pause or replacement
service. Timeout fails the test, rather than completing truncated source work.

The update request closes admission while the two old callers are in flight.
Publication refuses `-EBUSY`, with both calls still recorded. Releasing the
prelude causes it to refuse entry without acquiring a source object or code
binding. Eight further arrivals refuse without changing source state or the
inventory. The two old callers then finish their second source calls and
return to the independent entry; only after their version-specific caller and
source frames return does that entry clear their records. Joining them gives
two→one→zero blockers while admission remains closed.

Eight more arrivals leave the zero snapshot unchanged. A stale completion
attempt then advances the inventory generation while refusing `-ESTALE`.
Publishing with the preceding zero snapshot also refuses `-ESTALE`; the old
graph remains closed. A fresh zero scan allows publication and reopening in
one writer operation. Publication leaves the post-drain samples untouched.
The retained prelude request completes in the new graph. New min and max calls
then update the same objects used by the old callers. Switching back repeats
the drain against current state; it never restores an earlier snapshot.

Both guests record eight publications, 384 complete snapshots, 80 source calls,
136 denied entries, 16 busy publication refusals and eight stale-zero publication
refusals, with zero differences or assertion failures. The contexts deliberately
carry obsolete version hints; the entry reserves the current binding instead.
The request retained by the test harness executes once after reopening. This
fixture does not implement a compiled scheduler queue for arbitrary arrivals.
The original Linux networking callers remain outside the NET-disabled canonical
configuration, as recorded in [the component selection](selection-analysis.md).

## Failures, corrections and actual admission

Attempt `-01` passes the native schedule, then the compiled worker refuses
`-EACCES` after 344 processed instructions. A source request-slot reload after
the callback loses its prior bounds fact. The entry retains its validated slot
in its stable frame instead. Attempts `-01` and `-02` also show that adding
size-optimization attributes produced identical provider instructions; no
machine-code improvement is attributed to those attributes.

Attempt `-02` passes native execution but reaches the unchanged 1,000,001
processed-instruction refusal in the multipurpose test callback. Its delay
path shares entry/return record mutation alternatives and repeated callback
states. The C fixture separates entry, return, source hold and prelude delay
callbacks. Delay callbacks no longer contain record mutation paths. The
runtime's admission/publication rules and the Linux bodies are unchanged.
Version two now uses actual private-helper inlining, with different code.

Attempt `-03` passes native publication and benchmarks, then the compiled
benchmark load returns `ENOSPC`. Its level-one saved tail is only 188 bytes,
ending at 410,198 processed instructions; captured length alone therefore
cannot classify diagnostic capacity. Attempt `-04` changes only observer
logging to stock statistics-only level four. Its BPF object is byte-identical
to `-03`; benchmark and control actually admit, but the worker still refuses
bounds after 265 processed instructions. The detailed worker-only KVM retry
in `-04/compiled-diagnostic/` records the same refusal: the previously cached
slot was passed by address to a callback, then reloaded from the widened stack
cell. Prelude delay now passes no context, and source hold passes a separate
checkpoint copy. The validated entry/hold index retains its own value.
No verifier check or proof budget changes.

Attempt `-05` admits all entries and passes the complete native/compiled
schedule and benchmark state comparison. Its IR audit finds that LLVM inlined
the ordinary-call loop into the raw and managed entry routes. Those timings do
not isolate one identical machine-code loop. The final fixture keeps the
benchmark and version-specific callers as subprograms. Attempt `-06` repeats
the full native/compiled workload with that correction; the extraction checks
four entry calls to the two shared benchmark subprograms, and no runtime calls
inside either ordinary-call loop. Old successful results remain in the attempt
CSV rather than being silently replaced.

The final image SHA256 is
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`,
the retained fixture-free L1 image. Both modes boot it separately with four
vCPUs and one gigabyte. LLVM is 18.1.3; the same WK `20261011T235356Z` passes
are restored from RT's earlier compressed work archive. Only the selected
component IR is reused. Canonical IR/BTF/images are not copied; no whole-image
batch, kernel change or verifier extension is made here. C++ supplies LLVM
packaging, libbpf bootstrap and test observation; the runtime policy is C
compiled through the project pipeline. Native mode executes the original
Linux source and runtime C compiled for x86 in its separate Linux guest.

All three entries load successfully, at the unchanged million-instruction limit:

| Entry | Processed instructions | Maximum states/instruction | Total states | Peak states |
|---|---:|---:|---:|---:|
| Worker | 6820 | 11 | 533 | 533 |
| Publication/control | 1070 | 1 | 84 | 84 |
| Ordinary-call benchmark | 209459 | 9 | 2400 | 1369 |

The worker has 2,405 loaded BPF instructions, 10,057 JIT bytes and 19 JIT
functions. Its actual resident program is 6, BTF 13. Version-one min/max
function BTF IDs are 10/17 at subprogram indices 15/6; version-two IDs are
25/27 at indices 17/13. These describe this run and supply no independent
reference-lifetime or per-function proof claim beyond the successful complete
loads and executed graph.

## Timing and ordinary calls

Eight publication schedules per separate guest, in nanoseconds:

| Interval | Guest | Minimum | Median | Maximum |
|---|---|---:|---:|---:|
| Close | Native | 80 | 100 | 280 |
| Close | Compiled | 350 | 375 | 520 |
| Release, two joins and scans | Native | 128706 | 134767 | 336423 |
| Release, two joins and scans | Compiled | 130853 | 142598 | 271556 |
| Publish binding and reopen | Native | 50 | 60 | 60 |
| Publish binding and reopen | Compiled | 330 | 330 | 410 |
| Update request to publication | Native | 224151 | 234324.5 | 431209 |
| Update request to publication | Compiled | 232525 | 264065.5 | 436289 |

The request interval includes controlled source holds, negative attempts,
inspections, thread scheduling and joins. The compiled control measurements
include `BPF_PROG_TEST_RUN` overhead; native control invokes C directly.
Candidate preparation precedes this interval. These are latencies of this
resident-graph test schedule, not bounds on arbitrary Linux updates or the
cost of loading, patching and retiring independently allocated code.

The ordinary-call test executes 32 entries of 4,096 direct min calls per batch,
using the same benchmark subprogram from raw and boundary-managed entry routes.
It alternates route order and has four batches per version/route/guest. Both
routes and both guests match all returned values and six final sample fields.
The raw route is a diagnostic baseline without admission bookkeeping. It runs
only after publication, with all caller actors joined and no concurrent update;
it is not a proposed kernel entry that may bypass closed admission.
There are 2,097,152 benchmark source calls per guest, counted separately from
the 80 calls in the publication schedule. No timer or runtime check is added
inside the loop. The managed route reserves/completes one segment per entry.

Median elapsed batch time divided by source-call count, in nanoseconds:

| Version | Native raw | Native managed | Compiled raw | Compiled managed |
|---|---:|---:|---:|---:|
| Out-of-line helper | 7.624 | 7.736 | 14.599 | 14.715 |
| Inlined private helper | 4.213 | 3.905 | 9.926 | 9.839 |

These include entry/syscall, initialization and loop overhead amortized over
4,096 calls. The emitted ordinary-call body contains no switching operations.
Measured route medians differ by about +0.116 ns/call for compiled version one
and -0.087 ns/call for version two; the negative difference and four samples
per case prevent claiming an exact zero timing cost or a performance bound.
The structural result is direct unchanged source call sites with boundary
work outside their shared loop. The two source compilations also differ in
ordinary code quality, independently of switching.

Complete task/IRQ/NMI/device inventories, hardware/scheduling entry integration,
executable reference closure, instruction-patch publication and text retirement
remain open. The component has no source registrations; test-delay callbacks
are not an effect-ledger result. Registration inverse/rebinding policy and
BTF-generated layout migration with publication failure rollback remain open.
