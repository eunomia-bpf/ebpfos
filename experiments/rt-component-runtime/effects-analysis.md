# Compiled export-binding journals, abort and removal

The min/max runtime now journals its two export bindings, rebinds both under
the closed entry writer, reverses a partial rebind on failure, and unregisters
only bindings still owned by the removed version. Separate native and compiled
KVM guests match 552 complete source/entry observations and 2,992 journal
observations. Sixteen failed preparations abort, including eight after one
actual registry write; eight superseded removals preserve the current bindings,
and one current removal clears both bindings and leaves entry admission closed.
Completed Linux min/max work survives every abort and removal.

This is a journal for the runtime's publication of Linux's two declared
exports. Min/max itself performs no callback, timer, work, notifier or
operations-table registration. No register/unregister source idiom was lowered
here, and the stock loop callback used to hold the test calls is not counted
as a component effect. The source-registration part of step 4 remains open.
Both code versions remain resident; removing registration ownership is not
code reclamation. Layout migration is not exercised.

Raw output is retained, compressed and untracked:

- `results/rt-export-effects-20261012-03/`: final differential and complete
  source/compiler snapshots, object files, native binaries, KVM transport,
  admission logs, observations and timings; scratch retained as `work.tar.gz`.
- `results/rt-export-effects-20261012-01/` and `-02/`: passing native histories
  followed by compiled admission failures, with a detailed control-only KVM
  retry of each unchanged BPF object under `compiled-diagnostic/`.
- `results/rt-export-effects-regression-20261012-01/`: existing publication
  workload rerun without the journal, in separate native/compiled guests.

[Key data](effects.csv), [source and entry state](effects-cases.csv),
[all journal records](effects-journals.csv), [publication timings](effects-timings.csv),
[abort timings](effects-rollback-timings.csv) and
[ordinary-call batches](effects-ordinary.csv) are committed extracts, each
under 1 MB. Raw scratch from failed attempts is retained compressed after
these extracts and this analysis are pushed.

The guest is the same Linux 7.1.8 L1 image used by the earlier RT publication:
`.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, read in place,
SHA256 `1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
Each guest uses KVM, four vCPUs, 1 GB, and the host CPU model. The native guest
calls the original selected Linux functions compiled to x86, alongside the
native C runtime policy, in the private fixture. The compiled guest runs the
same policy and source through admitted BPF syscall entries. It uses no native
component route. Neither run admits the absent TCP/RxRPC callers.
LLVM is 18.1.3, with WK's retained lowering recipe and pass binaries restored
only from the focused RT archive. Canonical IR, BTF and images are not copied.
Kernel version, CPU information, kernel log, compiler recipe and image identity
are retained in the raw output. Both boots report HPET reference calibration
after PIT calibration fails; the captured logs report no unstable-clock notice.

`effects.c` is product C, compiled by the project's pipeline. It reserves eight
registration records, returning `ENOSPC` rather than truncating a registration
sequence. A record holds a stable registry slot, registering version, new
target, old cell and progress state. A journal cannot be reused while published
or partially applied. Preparation refuses duplicate slots and incomplete
sequences. The fixture uses two records; it does not test arbitrary capacity
or registration discovery. Targets are scalar names of already admitted
entries, with bootstrap-owned executable references. A target value alone
does not authorize execution.

Applying the journal validates each old cell immediately before changing it.
A stale expected cell can therefore fail after a preceding binding has changed.
Rollback first checks that every applied inverse still matches its current
cell, then reverses applied records in reverse order. It never restores a
source-object snapshot. An invalid inverse refuses and leaves admission
closed; the fixture tests returning stale preparations with valid applied
inverses, not a lost writer or corrupted inverse during recovery.

`execution_effects.c` shares the execution inventory's writer with the existing
entry reservation and closure code. It checks a closed, complete, unchanged
zero drain and completed typed selection while holding that writer. It applies
and commits the journal before changing the entry binding and reopening.
No entry can reserve a segment through a partially changed registry. Initial
registration uses this same operation on a prepared, still-closed graph.
Registration removal also requires closed admission and a fresh zero drain.

Abort and unregister have different inverses. Before commit the old cell is
the abort inverse. On commit, that predecessor is discarded; removing the
published version unregisters its bindings rather than resurrecting a version
that may already have been removed. A superseded version's removal skips cells
owned by its successor. A same-owner target mismatch refuses instead of blindly
clearing a changed cell. Removing the current version clears the entry binding
as well and keeps admission closed. This removes registrations only; the BPF
object remains open and both prepared code graphs remain resident.

The existing C++ typed ELF linker still checks each provider/caller import by
symbol, actual BTF prototype and layout version. Both separately emitted source
versions retain the original Linux min/max contracts, including the 24-byte
owned state. Version 2 inlines the private window helper; version 1 retains the
out-of-line helper. Their emitted instruction sequences differ. The loader
resolves both actual min and max exports for both versions. The registered
targets are those actual exports, not arbitrary version tags. Native target
names and loaded program/BTF handles are normalized only for comparison; all
generations, incarnations, source values, counts and journal progress compare
exactly. No executable-reference proof follows from these names.

The stable test entry checks the published export at its existing boundary
after reserving the selected version. Its chosen caller has two fixed direct
Linux calls. Neither call consults the binding, journal or inventory. The
handover code and its journal/storage types are outside both replaced source
graphs. In this private fixture there are three known source objects and three
task-entry slots, no escaped object addresses, and no independent registry
updater. General compiler discovery of users, updaters and all execution
contexts is still required.

Each of eight alternating publications runs this schedule:

1. Prepare typed selection and the two-entry journal. Open publication refuses.
2. Hold a min caller and a max caller after their first Linux call, plus one
   pre-permit request. Close admission; a busy publication refuses. Park the
   pre-permit request and late arrivals without touching source objects.
3. Release and join the two old caller frames. Inspect two→one→zero blockers,
   check both direct calls used the old version, and retain their updates.
4. Invalidate the zero with a stale completion; publication refuses. Rescan.
5. Corrupt the test-owned expected first cell and attempt publication: no cell
   changes. Repeat with the expected second cell: the first cell changes and
   is reversed. Both return `ESTALE`, retain the old graph closed, preserve
   all post-drain source state, and deny arriving calls. Fresh scans follow.
6. Prepare a correct journal and publish both new exports and the new entry
   binding under the same writer. Complete the retained request and call min
   and max on the same live objects, now entirely through the new graph.
7. Close/drain the new graph, remove the superseded version's registrations,
   check that both new bindings survive, and reopen the new graph.
8. Compare raw and boundary-managed entries calling an identical 4,096-call
   benchmark subprogram, 32 invocations each, alternating measurement order.

The fault is a stale journal value in test-owned preparation, not a failure
injection API in the product publisher. The ordinary entry uses the actual
published registry. The raw benchmark is a diagnostic baseline executed only
after all update actors finish; it is not an authorized entry that can bypass
closed admission. After the final trial, current removal unregisters both
exports. A subsequent actual request remains parked with `EAGAIN`.

Final per-guest results:

| Observation | Count |
| --- | ---: |
| Initial export registrations / rebound registrations | 2 / 16 |
| Successful replacement publications | 8 |
| Failed attempts / partial binding reversals | 16 / 8 |
| Superseded / current registration removals | 8 / 1 |
| Complete source/entry observations / journal observations | 552 / 2,992 |
| Linux calls on the three persistent objects | 80 |
| Closed-entry denials / busy / stale-zero refusals | 265 / 16 / 8 |
| Additional benchmark Linux calls | 2,097,152 |
| State differences / assertion failures | 0 / 0 |

All three complete contexts admit with the unchanged 1,000,000-instruction
work limit: worker 6,914 processed instructions, control 3,499, benchmark
209,459. The loaded worker reports 2,436 BPF instructions, 10,217 JIT bytes
and 19 JIT functions. Verifier statistics are work counts, not runtime cost.
The regression passes its original 384 observations, eight publications,
80 persistent-object calls and 2,097,152 benchmark calls with zero differences.
It verifies the shared writer refactor and optional-fixture behavior.

Measured nanoseconds, minimum / median / maximum:

| Test interval | Native | Compiled |
| --- | --- | --- |
| Close call | 230 / 260 / 280 | 470 / 515 / 580 |
| Release, join and inspect old callers | 150363 / 177624 / 270909 | 150328 / 158210 / 223106 |
| Successful journal publication call | 80 / 100 / 140 | 400 / 410 / 420 |
| Request through tested failures to publication | 400867 / 429753.5 / 702032 | 402801 / 438505.5 / 601261 |

Median failed publication call: native 270.5 ns at the first stale inverse and
70 ns at the second; compiled 430.5 ns and 410 ns respectively. Each has eight
samples. These measurements include test invocation costs; compiled calls
include `BPF_PROG_TEST_RUN`, while native calls invoke C directly. The request
interval deliberately includes two aborts, parked arrivals and observations.
It is not a general Linux switch latency, a bound, or a price for independently
loading, patching and reclaiming code. The cheaper partial abort in these
samples is not evidence that doing more work is faster.

Median amortized nanoseconds per source call, four batches per version/route:

| Version | Native raw / managed | Compiled raw / managed |
| --- | --- | --- |
| 1 | 7.611 / 7.731 | 15.293 / 15.589 |
| 2 | 4.371 / 3.719 | 10.583 / 9.923 |

The measured deltas include boundary/syscall cost, scheduling and code
placement noise. These runs do not establish exactly zero timing overhead
or a cross-run performance change. The retained IR check establishes the
narrow structural fact: both routes call the same benchmark subprogram,
with no execution, link, drain or effect operation inside its direct-call
loop. Full ordinary-call machine code and timing remain in the raw artifacts.

Attempt `-01` passes the native history but compiled control admission fails
with `R1 unbounded memory access`, after 815 processed instructions. The
unchanged-object, control-only detailed retry identifies a reloaded request
slot after `effect_begin`, at the export-target lookup. Caching the validated
slot and fault index in the stable fixture frame fixes that access. Attempt
`-02` again passes native but compiled control admission fails after 1,084
instructions: `ebpfos_effect_remove` is independently checked with nullable
memory arguments, and its first field read lacks a NULL branch. Detailed retry
retains `R1 invalid mem access 'mem_or_null'`. All new C APIs now explicitly
refuse NULL with `EINVAL`; this is source behavior, not an unchecked nonnull
annotation or verifier change. Attempt `-03` reruns the complete native and
compiled workloads and succeeds. Neither rejected control workload executed
in the compiled guest; a separately admitted benchmark during object loading
is not a successful full test.

The remaining effect work is real register/unregister idiom lowering, queued
and executing callback holders, deadlines, source multiplicity and rearm
producers. The remaining switch work includes independently allocated direct
call patches, after-handoff loading, all-context admission/inventory discovery,
arrival queues and executable/address/future-producer retirement. The remaining
layout work is BTF-generated migration of all owned objects and users in one
epoch, including inverse/refusal and publication rollback. This finite private
fixture proves none of those general obligations.
