# First publication now shares the compiled activation and inverse protocol

Initial BusyBox group publication now uses the same compiled registration
journal as reactivation. Real descriptor exhaustion previously left one
published member that the group inverse could not remove. The repaired path
reverses that prefix, retains its binding history, returns to ABSENT and
successfully retries. All83 [checks](../../../archive/experiments/rt-component-runtime/native-entry/bootstrap-data/checks.csv) pass in separate
native/compiled KVM runs. A fresh full filesystem lifecycle passes119 checks.
This repairs the existing six-entry runtime; it adds no new Linux admission.

In `results/rt-bootstrap-ledger-20261014-01/`, the manager starts IDLE at epoch1
with empty bindings, and the controller attaches members individually. The
test temporarily sets the process's soft descriptor limit to256, fills its
available slots, then frees exactly one. The first compiled individual bind
returns descriptor255. The second returns actual kernel EMFILE(-24), after
the first registration has published. `set_remove_begin` returns EBUSY(-16):
it requires every member BOUND. The [snapshot](../../../archive/experiments/rt-component-runtime/native-entry/bootstrap-data/counterexample.csv)
is IDLE, applied0, one BOUND member and five EMPTY members. Initial publication
has bypassed the cursor used by group activation/recovery.

The diagnostic releases its owned filler descriptors, restores the original
limit and removes that one registration with the compiled single-entry inverse
before exiting8. This is a reproduced protocol gap, not a kernel bug or a
claim that the descriptor survives process exit. Its native guest completes
normally; the compiled guest receives no completed-workload credit. The old
path remains only in retained raw source/binaries, not as a final runtime mode.

Product `EBPFOS_TRACING_SET_INITIALIZER(count)` initializes fresh, exclusively
owned storage as ABSENT at epoch zero, with empty bindings. It must never reset
a used journal. The manager uses that initializer; after preparing all typed
source programs, the controller supplies their descriptor array to one
compiled `set_bind`. The fixture's direct-member bind command is removed.
`set_bind` already records its successful prefix and reverses it in compiled
C; initial publication now enters that protocol. Success advances the set to
epoch1, preserving existing subsequent-switch epoch semantics. The journal
layout and its eight-member capacity do not change.

Final raw: `results/rt-bootstrap-ledger-20261014-02/`. Under the same shortage,
compiled activation returns EMFILE after its first registration. Compiled
recovery synchronously removes/closes that prefix. [Readback](../../../archive/experiments/rt-component-runtime/native-entry/bootstrap-data/bootstrap.csv)
shows ABSENT, epoch0, applied0, retained failure-24 and all six bindings EMPTY
with zero link/program descriptors. The first binding retains epoch1. A real
descriptor duplication succeeds once and the next returns EMFILE, confirming
the inverse restored exactly the one available slot. Only the test's owned
filler descriptors are then closed and the original limit restored.

Retry binds all six prepared originals, records IDLE at set epoch1 and advances
the first binding to epoch2. An inverse carrying its temporary epoch1 returns
ESTALE(-116), preserving every journal byte. It cannot remove the later
incarnation even if descriptor numbers are reused. No live journal snapshot
is restored, and no completed Linux operation is undone. C++ supplies the
resource condition and syscall/observation transport; actual binding, reversal
and retry policy execute through the project's compiled C runtime.

The unchanged six originals then match separate native Linux across256 exec
results,256 file cases,256 type cases and eight32-line BusyBox outputs. Eight
held exec switches, eight wrong-target partial-update reversals, six final
registration inverses and21 existing refusal controls pass. Both compiled load
calculations also match all512 recorded native scalar input/returns each.
[Source regression](../../../archive/experiments/rt-component-runtime/native-entry/bootstrap-data/source-regression.csv) confirms source
bitcode and both field tables match the preceding load-decay run03. Ordinary
calls gain no journal lookup. Shared layouts remain unchanged.

[Timings](../../../archive/experiments/rt-component-runtime/native-entry/bootstrap-data/timings.csv):

| Operation | Result |
| --- | ---: |
| Initial EMFILE and prefix inverse, one sample |427.972 ms|
| Successful six-entry initial retry, one sample |6.650 ms|
| Eight held six-entry switches, median |2,713.825 ms|
| Eight refused updates and reversal, median |823.791 ms|
| Native/compiled small fork/exec/wait, medians |1.363/1.486 ms|

Inverse/switch times include L1 grace periods and held calls. Ordinary timings
include diagnostic counters and, in native, the scalar exit observer; they do
not isolate switching cost or establish zero overhead. Manager verification
processes3,935 instructions, after removal of the unused per-member command;
all limits remain1,000,000. Linux bodies, compiler rules and the L1 kernel are
unchanged. Executed C/C++/header/runner snapshots match the final files.

`results/rt-bootstrap-filesystem-regression-20261014-01/` freshly repeats the
three-entry filesystem lifecycle on this initial group-bind path:119 checks,
512 file cases and24 BusyBox outputs pass. Its source and authority tables
remain unchanged. The reactivation timing extractor now selects trials100–107
so the newly journaled initial bind is not counted as a ninth reactivation.
Saved130 rseq checks are additionally re-extracted, not rerun. The [run table](../../../archive/experiments/rt-component-runtime/native-entry/bootstrap-data/runs.csv)
cites all three raw roots, including the pre-fix failure.

The reused four-vCPU/1-GiB KVM image has source commit
`afcb9745d94aecc2c106f8908342d2ff27172d3b`, bzImage SHA256
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`, at
`.build/rt-native-entry-20261014-01/image-final`, with LLVM18.1.3 and retained
separate component/runtime bundles. This is the existing generic L1 substrate
and verifier extensions, not an unmodified stock kernel or concurrent gitlink.
Final consoles show no warning, oops or stall. No whole-image batch or new
KOperation runs. Failed work is compressed after this analysis/extract push;
canonical IR/BTF/images stay in place. Complete ELF/BTF preparation, general
source effects, atomic all-user layout migration and physical reclamation
remain open.
