# Original process-wait predicate joins four BusyBox components

Thirteen original Linux entries now execute in four independently published
components. The new component is `pid_child_should_wake`, reached through
Linux's child-wait callback on actual wait options and task objects. Both
compiled versions run from BusyBox child exits, including false matches for
unselected children. Separate native and compiled four-vCPU KVM runs pass
**230 current checks**; a fresh preceding twelve-entry run passes **181**.
[87 CSVs](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/checks-summary.csv) retain the checks, programs, native
results, timings and unsuccessful attempts. This adds one actual entry, not
a new WK admission or an 80% BusyBox completion claim.

## Selection, compilation and publication

WK's completed open-boundary `20261014T181433Z` admits this function and its
closure; [the selected row](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/wk-selection.csv) is retained. It is a
small leaf without external source callees, assembly, writes or registration
operations. BusyBox and the selector differential supply real Linux callers.
It extends the process lifecycle coverage beside the existing filesystem,
VMA/scheduler and state-owning allocator groups. It grants no new field
permission. Its source reads live wait selection and task/pid relationships;
its caller retains their original Linux lifetime and locking discipline.

The runner extracts it recursively from the matching execution image's
original `kernel/exit.o`, read in place under
`/var/tmp/sc-native-inline-cr4-20261012/image/`. The existing C++ source ABI,
BTF header, write-authority, imports, context and LLVM tools compile it.
Version 2 applies ordinary O3 to the same selected source. No algorithm,
prototype, argument trust or verifier rule is changed. The leaf needs no
native import; other current-stage dependencies retain their declared-set
rules. Python only orchestrates and reports.

[Four components](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/components.csv) use eight objects, one per
component/version, with members as direct BPF subprogram calls. Their 26
published programs bind actual typed entries. The new native BTF function is
53902, prototype 22566; the original source has
[zero write spans](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/source-writes.csv). The actual source call uses
its entry pointers directly. Neither a private substitute object nor a call
to the native predicate implements its result.

The compiled C manager instantiates the existing product tracing-set runtime
a fourth time and accepts group 3. Its existing load, initial bind, update,
quiescent wait and inverse perform all policy. C++ prepares and transports
objects, drives workloads and observes state. The request layout and the
other groups remain intact. The preceding original modules and six authority
tables are [byte-identical](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/source-regression.csv).

[Actual program records](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/wait-programs.csv) retain IDs 37/39, target
53902, 375/376 BPF slots, nine function records and 2,051/2,061 JIT bytes.
[Verification](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/verifier.csv) processes 7,112/7,120 instructions for
the instrumented entries and 4,223 for the manager, with the unchanged
1,000,000 limit. Both direct attempts to write the owned observation maps
return EPERM and leave their bytes unchanged. No ownership guard is relaxed.

## Whole calls, independent progress and removal

The existing three groups retain their eight held switches each, sixteen
partial-update reversals and file/type/exec/mapping differentials. The new
[wait histories](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/wait-trials.csv) add eight held switches. Every
old call records the same version before its diagnostic hold and after the
complete original predicate. Every update reaches the next epoch, 2 through 9,
and leaves all three other journals unchanged.

The held child belongs to an independent waiting process. All such families
are forked before experiment threads. The publisher is created before the
child is released. The final diagnostic assigns publisher CPU 0, held child
CPU 1, observer CPU 2 and waiting parent CPU 3. The actual
[CPU records](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/wait-publication.csv) and
[release records](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/wait-gate.csv) check those roles. A separate
blocked real-time signal bit in the controller releases each old call only
after the observer sees the compiled journal in UPDATING. Immutable masks
are initialized before load; owned component maps stay protected.

The BPF loop is bounded at 8,388,608 callbacks. Its recorded returns are
447–1,240 callbacks, every release is observed, and both versions finish with
zero expiry/error counts. The measured wrappers inspect configured TIDs and count calls at each
entry; held calls additionally execute this diagnostic gate. Ordinary source
calls do not read the product publication journal. Whole-call markers cover
the source predicate itself. The finite schedule establishes these observed calls, not
progress or complete context coverage for every kernel schedule.

This progress setup was necessary. A fixed delay first lost overlap. A host
release-map write correctly hit EPERM. Signalling the held child's waiting
parent, or using that parent as observer, can depend on the signal lock held
by the child-wakeup path. Source review also identifies IRQ-disabled exit
notification and cross-CPU text synchronization. Sharing the observer CPU
with the patching thread left all eight gates expired in attempt 12. Splitting
observer and publisher CPUs passes attempt 13; the final run additionally pins
and records the waiting parent. These are context and test-progress repairs,
not a verifier or kernel change. Raw failed records remain in the
[publication history](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/publication-history.csv) and
[gate history](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/gate-history.csv).

After all workloads, [counts](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/wait-counts.csv) conserve 4,051
completed wait calls: 2,052/1,999 by version, including 3,783 BusyBox calls.
Both versions produce true and false predicate results; 134 false results are
observed in total. Eight held calls finish, four per version. Each retired
version stays unchanged after subsequent workloads.

The compiled inverse removes the one binding synchronously and then closes
the retained source descriptors. The wait journal reaches ABSENT/epoch 10;
the other three journals remain unchanged. A further BusyBox workload runs
without advancing either removed version's counters. The other groups then
remove through their existing inverses. No completed child status or file
state is restored from an earlier snapshot.

## Native differential and timing

Both guests pass 256 child-state cases covering PID, process-group and all-child
selection, four exit statuses, WNOWAIT observation, subsequent single reaping
and ECHILD on another attempt. PID/group cases also reap an unselected child
in a separate group. All [result tuples](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/wait-cases.csv) match
native Linux. Nine sixteen-line BusyBox wait outputs, including the absence
workload, match. The previous allocator contributes 64 complete native-state
replays, and the earlier groups retain their 1,024 scalar comparisons and
file/type/exec/mapping checks.

Current checks comprise 100 primary/verifier checks, 44 filesystem checks, 39
allocator checks and 47 new wait checks. The 100 include the new wait verifier
budget records. A fresh preceding mode passes 98+44+39=181, with its old
request ABI. Historical 119 filesystem and 130 rseq checks copied from committed
extracts remain labeled historical; they are not fresh execution.

[Measured latency](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/timings.csv): eight wait switches range
222.705–445.169ms, median 427.849ms. One removal takes 147.119ms. These include
the diagnostic hold, publication and grace periods. The 256 ordinary
fork/exec/status-observation/reaping intervals have native/compiled medians
12.125/15.963 ms; each includes a deliberate 10 ms child delay, and PID/group
cases include the other child. They do not isolate the predicate or call
instruction's cost. The old fixed-delay windows are not comparable timing
controls. This establishes no zero-overhead or close-to-native claim.

## Inputs, attempts and limits

Final raw: `results/rt-busybox-wait-20261014-14/`. Fresh prior raw:
`results/rt-wait-allocator-regression-20261014-01/`. Both retain compiler,
source, object, authority, command, verifier, serial and differential outputs.
[Execution identity](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/execution.csv) records the reused L1 image:
Linux 7.1.8 #6, Clang/LLD 18.1.3, four vCPUs, 1 GiB, bzImage
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
It has the existing generic verifier extensions and exclusive synchronous
tracing substrate, from retained source `afcb9745d94aecc2c106f8908342d2ff27172d3b`.
It is not an unmodified stock kernel or the current WK image. No new
compiler/kernel rule, KOperation, native registration or whole-image batch
is introduced. WK owns the wider current-checker measurement.

[Every attempt](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/attempts.csv) has its own retained raw root:

| Raw root under `results/` | Outcome |
|---|---|
| `rt-busybox-wait-20261014-01/` | Host C++ struct-tag hiding error; no guest. |
| `rt-busybox-wait-20261014-02/` | Complete preliminary pair and eight held switches, simple positive workload. |
| `rt-busybox-wait-20261014-03/` | Expanded native completes; second compiled wait assertion fails. |
| `rt-busybox-wait-20261014-04/` | Exact record isolates lost overlap, with matching markers and unchanged journals. |
| `rt-busybox-wait-20261014-05/` | External write to owned release map refuses EPERM. |
| `rt-busybox-wait-20261014-06/` | Host diagnostic needs explicit complete signal_struct header. |
| `rt-busybox-wait-20261014-07/` | Waiting-parent-dependent setup loses overlap. |
| `rt-busybox-wait-20261014-08/` | Gate expiry and later lost overlap remain. |
| `rt-busybox-wait-20261014-09/` | Store-only nonvolatile trace disappears; missing map stops transport. |
| `rt-busybox-wait-20261014-10/` | Trace records expiry before release becomes pending. |
| `rt-busybox-wait-20261014-11/` | Separate waiters still lack independent CPU roles. |
| `rt-busybox-wait-20261014-12/` | Eight updates and status cases finish, but all eight gates expire; the post-removal check correctly rejects the test verdict. |
| `rt-busybox-wait-20261014-13/` | Split observer/publisher CPUs pass all eight explicit releases and the complete pair. |
| `rt-busybox-wait-20261014-14/` | Final pair pins and records all four CPU roles; 230 checks. |
| `rt-wait-allocator-regression-20261014-01/` | Fresh preceding pair; 181 checks. |

Raw outputs are compressed. Four completed owned build trees are removed
after checking their retained archives; [the retirement extract](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/build-retirement.csv)
records their published references. Only the active L1 input tree remains.
Canonical IR, BTF and images are not copied or deleted.

The surrounding kernel remains the staged L1 image; the absence workload
measures retirement only. The shared layouts remain compatible. This predicate performs no source
registrations; its entry inverse does not establish the caller's complete
wait-registration ledger. Complete source effects, compiled ELF/BTF
preparation after handoff, independent cross-component direct-call patching,
physical code/storage reclamation and incompatible all-user migration remain
open. The frozen switching obligations keep their wording.
