# Recover effects after the updating thread is cancelled

Separate native and compiled KVM guests pass **16 cancellation cases** with
**32 cancelled threads**, **32 pending-constructor refusals**, and **16 coherent
final constructors**. Consumers retain exactly **80 bytes**, sixteen copies
of `AuvBC`. Both guests also pass the previous 48 effect-recovery cases and
all selector, exec, constructor and lifetime regressions.
[Cases](../../archive/experiments/pp-process-versions/effect-cancel-data/cases.csv), [outcomes](../../archive/experiments/pp-process-versions/effect-cancel-data/outcomes.csv).

This advances acceptance PoC #5 using the existing generic
[`function_view_update.h`](../rt-live/function_view_update.h) owner. Its
cancellation mechanism is unchanged: disable cancellation before acquiring
the cold mutex, retain a refused inverse and its old-view lease, unlock, then
restore cancellation state. The API comment now states the consequence:
borrowed recovery storage and object/code leases must outlive the updating
thread, including cancellation before it observes its return value.
This experiment verifies an existing guarantee, rather than repairing a
demonstrated implementation failure.

## Actual interleaving and recovery

Two unprivileged process groups retain opposite, file-owned split/remap
versions. Each group exercises both selector flags before and after switching
its view. Each case reuses the real graph from the
[effect-recovery experiment](effect-recovery-analysis.md): duplicated file
descriptors, two shared aliases, a forked child retaining the old graph and
aliases, candidate mappings, and BTF-generated 16-to-24-byte work records.
The child sleeps in an actual pipe read, consumes `A`, independently writes
`uv`, acknowledges it, then parks while `uvBC` remains queued.

The first thread applies the candidate and starts its inverse. After one
candidate alias is unmapped, an actual unaligned second `munmap` fails with
`EINVAL`. The inverse pauses while still holding the cold owner. A constructor
observes mutex contention, then calls the public constructor API. Cancellation
is requested for the updater before the inverse returns. Its cleanup handler
can reacquire the owner and finds the callback, surviving argument, saved
close-on-exec old-view descriptor, cursor 1 and both error fields intact.
The constructor refuses with `EOWNERDEAD` without calling its constructor body.

A second thread resumes recovery with the alias error repaired, but with the
new record's declared reserved default deliberately invalid. It unmaps the
second alias; the generated reverse migration refuses with `ERANGE` before
target writes. A second contended constructor and cancellation repeat the
same checks, now at cursor 2. Both cancelled threads join with
`PTHREAD_CANCELED`; their cleanup handlers verify retained state only after
reacquiring the released owner. [Pending states](../../archive/experiments/pp-process-versions/effect-cancel-data/pending.csv).

The surviving main thread owns recovery storage for the entire case. It repairs
the declared default under the same owner. A third thread completes the inverse,
while a final constructor again observes contention. Only after recovery may
that constructor execute; its new file captures both restored methods and
the exact old selector flags. Existing files remain callable even while the
inverse holds the cold owner. Another recovery is idempotent and does not
repeat cleanup. The child then receives exactly `AuvBC`; both aliases retain
accepted/delivered progress 3/3. Final descriptor counts match their initial
counts. [Bindings](../../archive/experiments/pp-process-versions/effect-cancel-data/objects.csv),
[actual split/remap calls](../../archive/experiments/pp-process-versions/effect-cancel-data/methods.csv).

Each guest passes **512 splits and 480 remaps**: the unchanged 448/416 checks
plus 64/64 checks during cancellation and after recovery. The original 128/96
constructor/concurrency subset is independently extracted. Eight successful
update exec probes, eight selector-restore faults, four absent-inverse refusals
and all 48 earlier effect cases pass per guest. Actual program IDs, source
arguments and returns are checked against each selected view and against the
separate native guest. [Regressions](../../archive/experiments/pp-process-versions/effect-cancel-data/regressions.csv),
[original subset](../../archive/experiments/pp-process-versions/effect-cancel-data/retained-regression/outcomes.csv).

## Compatibility and limits

Representation uses the existing generated migration and inverse-domain check.
The supplied owner serializes constructors and recovery. A surviving thread
retains callback storage and both graph leases; a cancelled thread does not
own the last copy of the recovery argument. The child layout user remains
explicitly parked until restoration, and callbacks do not recursively acquire
the owner. Delivered output and unrelated producer bytes are preserved.

These are native bootstrap callbacks and native work-record migration over
real Linux file mappings. The split/remap methods in the compiled arm are
verified eBPF. Linux VMA/file/task layouts remain unchanged. Automatic alias
discovery, arbitrary callback lifetime ownership, process death, kernel
workqueue/IRQ descendants and fully compiled runtime migration remain open.
Cancellation is pthread cancellation in the cooperating owner threads, not
recovery after SIGKILL or an arbitrary interrupted kernel frame.

Ordinary component calls receive no new instructions. All four executable
policy ELF sections are byte-identical to the preceding pushed experiment.
That comparison is not an isolated JIT-cost measurement; **no new timing
samples** are collected. [Policy code](../../archive/experiments/pp-process-versions/effect-cancel-data/policy-code.csv).
The per-process replay uses the retained 272-original/230-scheduler cohort,
adding zero source-function coverage. The separate whole-image headline at
this step is 2,192 linked together.

## Execution and replay

Raw output is under `results/rt-pp-cancel-20261017-01/{native,compiled}/`.
Both first complete KVM boots pass: Linux 7.1.8 #6, four vCPUs, 2 GiB,
TSC read back, LLVM 18.1.3 BPF output and GCC 13.3.0 native stimulus. The
retained L1 verifier/extensions, inherited 2,048-subprogram ceiling versus
upstream 256, and 1,000,000 processed-instruction budget are unchanged.
The compiled guest links and restores all 272 originals with 2,062 matching
entry-byte checks and zero runtime errors. Complete BusyBox bodies match the
separate native run. Program IDs disappear after final child VMA release;
this is not a physical JIT-memory reclamation claim.
[Images](../../archive/experiments/pp-process-versions/effect-cancel-data/retained-regression/images.csv),
[runtime](../../archive/experiments/pp-process-versions/effect-cancel-data/retained-regression/shared-runtime.csv).

The compact archive retains frozen source, actual workers/controllers/managers,
policies, generated migration, commands and build logs. It reuses the checked
835-member PP bundle for the actual image and all 816 unchanged original
object/authority/final-IR files. The frozen owner differs from the committed
owner only by the new cancellation-lifetime comment.
[Replay archives](../../archive/experiments/pp-process-versions/effect-cancel-data/archive.csv),
[unchanged originals](../../archive/experiments/pp-process-versions/effect-cancel-data/retained-artifacts.csv).
Completed raw and rebuildable scratch retire after this analysis and the
extracts are pushed; two reusable RT build roots remain.

After `2707bd9e0` was pushed, [retirement](../../archive/experiments/pp-process-versions/effect-cancel-data/retirement.csv) removed 4,727 completed files / 589,332,480 allocated file bytes across four owned build/raw paths. The raw directories cited above are now historical. [Compact execution receipts](../../archive/experiments/pp-process-versions/effect-cancel-data/retained-observations.csv), exact source/executable replay, the shared PP bundle and all 6,576 current whole-image artifact references remain hash-identical. [Readback](../../archive/experiments/pp-process-versions/effect-cancel-data/retirement-checks.csv). No live process referenced a removed path; no foreign path was removed. Two reusable RT build roots remain, with the bounded arrival batch still active.
