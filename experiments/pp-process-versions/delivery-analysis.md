# Retain a constructor result before cancellation can discard its return

The generic cold constructor now offers persistent result delivery under its
existing owner. Separate native/compiled KVM guests pass **64 final cancellation
cases**, retaining **32 successful file descriptors and 32 failed-construction
errors**. No successful object is left without a published result. The matched
return-only controls leave 32 successful files open without a published result;
their explicit diagnostic reap receives no API delivery credit.
[Cases](../../archive/experiments/pp-process-versions/delivery-data/cases.csv), [outcomes](../../archive/experiments/pp-process-versions/delivery-data/outcomes.csv).

Four first complete KVM boots pass: return-only and delivered APIs, each with
separate native and compiled guests. There are 128 new cases in total. Each
guest also passes all prior effect-recovery, cancellation, selector, exec,
constructor and lifetime regressions. This is a bounded ownership step toward
acceptance PoC #5, using actual file objects and inherited method calls.
It is native bootstrap control code; full compiled-runtime ownership and
arbitrary kernel callback closure remain open.

## Generic result delivery

[`rt_function_view_create_delivered`](../rt-live/function_view_create.h) takes
the ordinary constructor and argument plus caller-owned `{value, error}` storage.
After acquiring the same cold owner, it checks pending recovery, calls the
constructor only when permitted, and writes the result before unlocking and
restoring cancellation. A successful result has error zero; a failed constructor
retains its errno. Pending recovery delivers `-1/EOWNERDEAD` without invoking
the constructor. NULL delivery storage refuses before the callback.

The result storage belongs to a surviving owner and must outlive the constructing
thread. Its reader synchronizes through the owner or thread join. Successful
objects belong to that owner even if the constructing thread never observes its
return. Partial-construction cleanup remains the constructor's responsibility;
the API does not close, retry or undo an arbitrary resource automatically.
A lock-acquisition failure creates no object and leaves the sink unchanged.
The return-only API remains available with its existing caller-owned handoff
obligation; it does not acquire persistent storage on the caller's behalf.

The native owner remains 88 bytes with the selected descriptor at offset 40.
The separate result is eight bytes. No allocated owner or Linux kernel layout
changes, and no migration is required for this source-compatible API addition.
Five existing C/C++ clients compile unchanged.
[Layout](../../archive/experiments/pp-process-versions/delivery-data/owner-layout.csv),
[client builds](../../archive/experiments/pp-process-versions/delivery-data/client-compatibility.csv).

## Actual cancellation and object ownership

Two unprivileged BusyBox process groups retain different, file-owned split/remap
versions. Each case combines a group, phase, selector flag, successful/failed
constructor and deferred/asynchronous cancellation: 32 cases per guest.

The constructor creates a real policy file while cancellation is disabled and
holds the cold owner. In the failure case it closes that partial object before
returning `-1/EIO`. In the successful case the descriptor remains open; the
callback deliberately leaves unrelated `EUCLEAN` in errno, which must not become
the delivered success status. The main thread requests cancellation while the
callback is paused, then releases it. Each thread joins as `PTHREAD_CANCELED`.
Its cleanup handler can reacquire the released owner and inspect the persistent
result. Deferred controls include an explicit cancellation point before ordinary
caller-side handoff; asynchronous cancellation can arrive when the owner restores
cancellation. The construction itself is never cancelled mid-callback.

Return-only controls still have the initial `-1/EINPROGRESS` result. Their audit
descriptor identifies the open file solely for diagnosis and explicit manual
transfer/reap. This extends the API's known ownership boundary; it is not a claim
that the old API promised cancellation-safe resource delivery.

With delivered storage, a surviving thread obtains the successful descriptor
from that storage, checks both actual methods, duplicates it and forks. The
parent closes both descriptors before releasing the child. The child retains
its inherited duplicate, checks both methods after that handoff, then closes
it. Shared/private mappings in these checks execute actual split/remap calls.
The native and compiled methods match for every source argument and result;
the compiled files carry the expected program IDs for both exports.
[Bindings](../../archive/experiments/pp-process-versions/delivery-data/objects.csv), [methods](../../archive/experiments/pp-process-versions/delivery-data/methods.csv).

Every case preserves the selected view, its descriptor flags and its final
descriptor count. Each final guest also checks eight real pending-selector
refusals and four NULL-delivery controls before constructor execution.
[Controls](../../archive/experiments/pp-process-versions/delivery-data/controls.csv). The previous 48 effect cases, eight
two-thread cancellation cases, eight selector-restore faults and eight successful
update exec probes pass per guest. Final totals are **576 splits/544 remaps**
per guest, including the unchanged **512/480** checks.
[Retained regressions](../../archive/experiments/pp-process-versions/delivery-data/after-regression/outcomes.csv).

## Compatibility obligations and limits

The [explicit obligations](../../archive/experiments/pp-process-versions/delivery-data/compatibility.csv) distinguish the
unchanged representation, existing owner/lock order, persistent result lifetime,
constructor partial-failure cleanup, inherited child ownership and pending-view
rollback. The fixture supplies surviving storage and object membership; this
is not automatic source-level ownership inference. A cancelled thread can lose
its return without losing a successfully delivered object, but SIGKILL/process
death, arbitrary suspended kernel frames and kernel-worker/IRQ callbacks remain
outside this experiment. Existing source-specific effect inverses and generated
work-record migration retain their earlier bounded scope.

Only cold construction/result publication changes. Four executable policy ELF
sections are byte-identical before/after. Ordinary component calls gain no
instructions, locks, atomics or lookups from this change. No new timing samples
or isolated per-call overhead result is claimed.
[Policy code](../../archive/experiments/pp-process-versions/delivery-data/policy-code.csv).

## Execution and replay

Raw: `results/rt-pp-delivery-20261017-01/{before,after}/{native,compiled}/`.
The retained Linux 7.1.8 #6 image runs on four KVM vCPUs/2 GiB, with TSC read
back. Actual BPF output is LLVM 18.1.3 and native stimulus is GCC 13.3.0.
The existing L1 verifier/extensions and inherited 2,048-subprogram ceiling
(upstream 256), with the 1,000,000 processed-instruction budget, remain unchanged.
No kernel, verifier, JIT or KOperation is added or modified.

Each compiled guest links/restores its retained 272 originals (230 scheduler)
with 2,062 matching entry-byte observations and zero runtime errors. Complete
BusyBox bodies match their separate native controls. Existing graph IDs disappear
after final child VMA owners release; no physical JIT-memory reclamation is
claimed. This step adds zero source-function coverage; the separate whole-image
headline was 2,210 at this step's start.
[Runtime](../../archive/experiments/pp-process-versions/delivery-data/after-regression/retained-regression/shared-runtime.csv),
[image identities](../../archive/experiments/pp-process-versions/delivery-data/after-regression/retained-regression/images.csv),
[original artifacts](../../archive/experiments/pp-process-versions/delivery-data/retained-artifacts.csv).

The compact archive retains exact before/after sources, actual workers,
controllers, managers, policies, generated work-record migration, commands and
build logs. The checked 835-member PP bundle supplies the actual execution image
and all 816 byte-identical original object/authority/final-IR files.
[Replay](../../archive/experiments/pp-process-versions/delivery-data/archive.csv). Completed raw and rebuildable scratch retire
only after this analysis and its small CSVs are pushed. Two reusable RT build
roots remain below 3 GiB each.

After `a8f861f32` was pushed, [retirement](../../archive/experiments/pp-process-versions/delivery-data/retirement.csv) removed 8,760 completed files / 941,731,840 allocated file bytes across three owned build/raw paths. The raw directories cited above are now historical. [Compact execution receipts](../../archive/experiments/pp-process-versions/delivery-data/retained-observations.csv), exact source/executable replay, the shared PP bundle and all 6,630 current whole-image artifact references remain hash-identical. [Readback](../../archive/experiments/pp-process-versions/delivery-data/retirement-checks.csv). No live process referenced a removed path; no foreign path was removed. Two reusable RT build roots remain, with the bounded arrival batch still active.
