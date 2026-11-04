# A copied completion does not redirect a saved producer pointer

Exact state copying can preserve existing completion tokens while a future
signal still lands on the old object. Keeping that object alive prevents an
expired-pointer access, but does not make a waiter on its replacement receive
the notification.

## What happened

On 2026-10-10, [a37f1817](https://github.com/eunomia-bpf/ebpfos/commit/a37f18174ee0dbcc13aaf5d61494865f97d90cbd)
published the [native prototype](../../experiments/proto/archive/runtime/completion-old-producer/README.md), which
lets a producer capture the original completion before publication, then
copies its count into an independently initialized replacement. A consumer
uses the selected object, consumes an optional initial token and parks in a
native timed wait. The controller records actual queue membership and sleeping
state before releasing the producer to signal with its saved or reloaded pointer.

KVM `results/px1-completion-old-producer-20261010a/` completed all 48 cases.
All 16 saved-pointer producers after copying signaled an empty old queue;
all 16 replacement waiters timed out. Ordinary signals left old counts 1 or 2,
while `complete_all` left old `UINT_MAX`; the replacement stayed zero. Each
old signal completed 40.264320–105.159300 ms before the new wait's timeout
return. Unchanged and explicitly reloaded-pointer controls delivered all
32 signals. Initial-token consumption agreed in all 48 cases and both queues
were empty after all joins. [Analysis and adjacent CSV](../../experiments/proto/archive/runtime/completion-old-producer/analysis.md)
retain 50 records, 11,907 bytes. Locked copy/publication measured 90–1,020 ns,
with no ordinary-call or general switching-performance claim.

## Root cause

The [previous state-transfer prototype](px1-completion-state-transfer.md)
compared future waits after all old users were excluded. Here the producer's
saved native stack pointer survives publication. A release store of the new
selected pointer does not rewrite that saved pointer. Native
[completion operations](../../kernel/kernel/sched/completion.c) operate on
the passed object's count and wait queue; both old and new objects remain valid,
but only one contains the sleeping consumer.

Reloading the selected pointer at signal time delivered in this fixture. That
requires changing the producer's addressing behavior; it is not an automatic
consequence of count copying or object lifetime. Old initial counts also
remain resident after copying. This run observes those counts without an old
consumer and makes no executed duplicate-event claim.

[Design](../../docs/design.md) owns faithful replacement and lifetime. This diagnostic
adds no runtime policy, forwarding mechanism or native/eBPF coexistence path.
The fixture does not move sleeping waiters, retire code, revoke references,
handle a concurrent signal/copy race or establish payload compatibility.
BTF-generated migration and compiled eBPF remain untested.

## Options and trade-offs

Preserving resident original storage avoids expired accesses but strands events
when consumers move. Explicitly reloading the selected target works in this
ordered fixture, costs a selection and changes producer addressing; it does
not update arbitrary old frames. Quiescing all old users before migration
avoids this saved-target dependency but can wait on blocked work. A forwarding
design would need a separate ordering/ownership proof and extra operation cost;
none was tested or added. P4/P5 in [design](../../docs/design.md) requires faithful
whole-call behavior and effects, beyond an equal copied count. Instrumented
copy intervals establish no ordinary-call or complete switching cost.

## Decision and rule location

The count-copy finding remains exclusive-use evidence; this separate lesson
records future producer addressing. [Design Safety](../../docs/design.md) owns the
replacement, epoch and effect obligations. The native diagnostic's explicit
reload is not a product mechanism or general migration policy.

## Notice it early

Capture a producer pointer before publication, park a new consumer on the
selected object, and record both target queue and count at signal time. Check
that a missed wait expires after the producer has already signaled. Compare
with an unchanged object and an explicit reload; retaining a correct snapshot
alone does not test future operations through admitted old frames.

## Related lessons

[Counted completion state](px1-completion-state-transfer.md),
[result ownership after delivery](px1-completion-result-owner.md),
[pending wake state](px1-wait-transfer-pending-wake.md).
