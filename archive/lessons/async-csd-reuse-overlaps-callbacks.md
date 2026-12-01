# A reused async-call record still has an older invocation in flight

Queue ownership and completion belong to different operations. Updating an
async CPU-call record does not update the function and argument already
captured by its old callback, and completion of the next invocation does not
complete that old callback's pending store.

## What happened

On 2026-10-10 [c40b9ecf](https://github.com/eunomia-bpf/ebpfos/commit/c40b9ecf7f8b6cffa7f8bfe6f1e177a0604787a8) publishes the
[native record-reuse prototype](../../experiments/proto/archive/native-abi/async-call-record-reuse/analysis.md)
in one four-vCPU KVM guest. CPU 1's old callback paused before writing its
allocated page. CPU 0 observed the record's cleared queue flag, changed its
function and argument, then submitted it to CPU 2. All 64 second submissions
returned zero and completed while the old callback remained active. In every
case the old page was still unchanged after the new acknowledgment, then
received the old callback's store after release. All 64 controls that joined
the old callback before reuse avoided overlap and later old-page stores.

All 256 callbacks were actual hard-IPI entries with IRQs disabled and no
measured context change or timeout. Both pages and both callback functions
remained allocated; synchronous joins drained their return paths before state
reuse. Raw: `results/px3-async-call-record-reuse-20261010-01/`. The linked README
analyzes it; the adjacent [130-row CSV](../../experiments/proto/archive/native-abi/async-call-record-reuse/measurements.csv)
contains every pair, final result and guest exit. Linux was the existing
`7.1.8-00269-gb809cfaaf37b-dirty` #63 image; module compiler GCC 13.3.0.

## Root cause

In `kernel/smp.c` at image source revision `b809cfaaf37b`, async dispatch copies
`csd->func` and `csd->info`, unlocks the CSD, then calls the copied function.
`smp_call_function_single_async()` checks its queue lock and can return zero
after that unlock; its documentation assigns serialization to the caller.
The experiment's early-reuse variant deliberately omits an old-callback join
and tests the resulting insufficient completion protocol. Return zero is not
evidence that this protocol satisfies the caller's completion obligations.

The [earlier TLB control](remote-tlb-request-completion.md) observed an unlocked
record before invalidation. This follow-up actually reuses the record and
observes another invocation finish while the older captured state still has
a future write. Stronger fences around the new acknowledgment cannot order
an old store that has not executed. A source-faithful compiler/runtime must
keep the captured function, argument and completion tied to their invocation.

## Options and trade-offs

Treating the unlocked record or newest acknowledgment as completion is cheap and contradicted by every early-reuse case. Joining the old callback before record reuse prevented this overlap in the native control, at synchronization/scheduling cost that was not isolated as a production price. Preserving each captured invocation and its actual completion permits source-intended overlap, but requires lifetime/effect accounting for both old and new code/data. Stronger flag fences cannot complete an old store that has not happened. An unconditional global join could change Linux's intended asynchronous work; a source-faithful compiled protocol must preserve the original serialization obligation. Stock acceptance of such a runtime is untested. [Primary control](../../experiments/proto/archive/native-abi/async-call-record-reuse/analysis.md), [Design P3–P8](../../docs/design.md).

## Decision and rule location

No verifier, JIT or product code changed. This is no proof of shootdown
ordering, reclamation or component retirement; no page was freed early and
no mapping changed. [Design P4/P5/P7/P8](../../docs/design.md) owns faithful effects,
captured holders, context and hardware operations; [CONTRIBUTING.md](../../CONTRIBUTING.md)
owns bounded execution evidence. The result adds no admission gate or native
runtime mechanism to the product.

## Notice it early

Track the function and argument copied by an invocation independently of the queue record's current fields. Pause the old callback before its last effect, reuse only in the deliberate negative, and ask which invocation each acknowledgment actually completes. Keep body-end observations separate from full return joins. These are the fixture's recorded distinctions, not a new reclamation test. [Cases and synchronous cleanup](../../experiments/proto/archive/native-abi/async-call-record-reuse/analysis.md).

## Related lessons

[Remote invalidation completion](remote-tlb-request-completion.md), [callback identity](px1-work-callback-identity.md), [running successor work](px1-running-work-pending-successor.md), [switching proof scope](switching-proof-scope.md).
