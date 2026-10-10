# A reused async-call record still has an older invocation in flight

Queue ownership and completion belong to different operations. Updating an
async CPU-call record does not update the function and argument already
captured by its old callback, and completion of the next invocation does not
complete that old callback's pending store.

On 2026-10-10 PX3 ran the
[native record-reuse prototype](../../experiments/proto/async-call-record-reuse/README.md)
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
analyzes it; the adjacent [130-row CSV](../../experiments/proto/async-call-record-reuse/measurements.csv)
contains every pair, final result and guest exit. Linux was the existing
`7.1.8-00269-gb809cfaaf37b-dirty` #63 image; module compiler GCC 13.3.0.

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

No verifier, JIT or product code changed. This is no proof of shootdown
ordering, reclamation or component retirement; no page was freed early and
no mapping changed. [Design P4/P5/P7/P8](../design.md) owns faithful effects,
captured holders, context and hardware operations; [AGENTS.md](../../AGENTS.md)
owns bounded execution evidence. The result adds no admission gate or native
runtime mechanism to the product.
