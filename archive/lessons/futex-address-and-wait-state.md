# Futex address and wait state

These related records were merged on 2026-10-27. Each section retains the original observations, dates, limits and evidence. Rules remain in [AGENTS.md](../../AGENTS.md). The [lesson index](../../docs/dev/lessons.md) links to individual records; the [merge record](../history/2026-10-27-lessons-by-topic.md) lists the source files.

<a id="px1-futex-address-reuse"></a>
<a id="px1-futex-address-reuse--reusing-an-address-let-an-old-waker-reach-a-new-objects-waiter"></a>
# Reusing an address let an old waker reach a new object's waiter

A private futex's key has no allocation generation. An empty wait queue for a
retired object is insufficient evidence that its address can be reused while
an old actor still holds that address.

<a id="px1-futex-address-reuse--what-happened"></a>
## What happened

In [bd4006ce](https://github.com/eunomia-bpf/ebpfos/commit/bd4006ce), the native KVM [address reuse prototype](../../experiments/proto/archive/process-versions/futex-address-reuse/analysis.md)
on 2026-10-10 ran 36 cases. Raw:
`results/px1-futex-address-reuse-20261010a/console.log.gz`; field-level checks
and timing ranges are in that directory's `analysis.json`.

An old waker thread captured an original object's address before retirement.
That object had no queued waiter. Unmapping its page and mapping a fresh object
at exactly the same address let the late `FUTEX_WAKE_PRIVATE` find and wake
the new object's waiter in all twelve reuse-before-drain cases. The new word
remained 7: no old code dereferenced or wrote it. A successful wait return
therefore did not indicate progress. The new wait loop rechecked the condition,
slept again, and completed only after its own update to 8 and proper wake.
The independent reference never observed an extra return.

The matching twelve retain-storage cases and twelve drain-before-reuse cases
had zero late wake recipients and zero extra successful returns. Every task
joined and every mapping was released. Unmap/remap/initialization measured
8.05–49.72 us across the two reuse policies; releasing/joining the held actor
before reuse took 29.91–139.28 us, excluding its deliberately held duration.
These are VM observations, not bounds on a general grace period.

<a id="px1-futex-address-reuse--root-cause"></a>
## Root cause

Linux's [get_futex_key](../../kernel/kernel/futex/core.c) forms the private
key from `current->mm` and the virtual word address (page base plus offset).
Its private branch does not look up the mapping's underlying allocation.
[futex_wake](../../kernel/kernel/futex/waitwake.c) matches queued keys and
bitsets, without testing that the caller belongs to the same logical object
or that its predicate changed. Reuse within one address space therefore
recreates the key even when the old allocation no longer exists. This is
native futex behavior, not a kernel bug; callers must tolerate wakes without
condition progress.

<a id="px1-futex-address-reuse--options-and-trade-offs"></a>
## Options and trade-offs

Retaining storage preserves address identity while its users drain, at a
memory cost. Finishing the captured old actor before reuse establishes the
needed ordering in this test and delays reuse. A normal predicate loop absorbs
the observed extra wake at a scheduling/syscall cost, but cannot repair a
stale store or establish safe retirement of arbitrary references. Merely
observing zero queued waiters misses future uses of captured addresses.

The test excludes old queued waiters, stale stores, shared or PI keys, code
replacement and generated migrations. It supplies neither eBPF admission nor
a general reclamation algorithm. That next queued-waiter question remains open.

<a id="px1-futex-address-reuse--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety](../../docs/design.md) owns quiescence, abstract-state preservation and
effect rebinding. This observation adds a concrete object-lifetime obligation
to the [saved futex pointer](futex-address-and-wait-state.md#px1-futex-key-saved-pointer) and
[restart address](futex-address-and-wait-state.md#px1-futex-restart-address-deadline) findings; it adds no
product rule or runtime admission check.

Printk interrupted two records. The analysis retains the exact four removed
notices and reconstructs only its parsing view; compressed raw output remains
unchanged. The guest selected `kvm-clock` and later reported unstable TSC from
inter-CPU skew; all observed timing outliers are retained. The corrected
analysis schema checks every case rather than dropping incomplete records.

<a id="px1-futex-address-reuse--notice-it-early"></a>
## Notice it early

Hold a real old actor after it captures the address, inspect both queued registrations and outstanding users, and test deliberate address reuse. Distinguish a successful wait return from predicate progress. Preserve all cases and outliers rather than equating an empty queue with retirement.

<a id="px1-futex-address-reuse--related-lessons"></a>
## Related lessons

[Queued waiter after unmap](futex-address-and-wait-state.md#px1-futex-unmap-registration), [saved caller pointer](futex-address-and-wait-state.md#px1-futex-key-saved-pointer), [restart address](futex-address-and-wait-state.md#px1-futex-restart-address-deadline), [effect retirement](effect-ledger-retirement.md), [interior pointers](px1-migration-interior-pointers.md).


<a id="px1-futex-key-saved-pointer"></a>
<a id="px1-futex-key-saved-pointer--moving-a-futex-queue-did-not-move-the-sleeping-calls-pointer"></a>
# Moving a futex queue did not move the sleeping call's pointer

A sleeping caller can retain the original predicate pointer after its kernel wait registration moves to a replacement address. Successful queue migration and a successful wake therefore do not establish that resumed source code reads the migrated state.

<a id="px1-futex-key-saved-pointer--what-happened"></a>
## What happened

On 2026-10-10 [0d9d33fd](https://github.com/eunomia-bpf/ebpfos/commit/0d9d33fd), the native KVM [futex-word-migration prototype](../../experiments/proto/archive/process-versions/futex-word-migration/analysis.md) compared forty candidate/reference cases. The copy-only queue failure is recorded separately in [futex word copying](futex-address-and-wait-state.md#futex-word-copy-registration). Raw: `results/px1-futex-word-migration-20261010a/console.log.gz`.

<a id="px1-futex-key-saved-pointer--root-cause"></a>
## Root cause

Linux's `get_futex_key` in [futex/core.c](../../kernel/kernel/futex/core.c) derives
a private futex key from the address space and word address. Equal word values
at different addresses do not name the same wait registration. In
[futex/requeue.c](../../kernel/kernel/futex/requeue.c), `requeue_futex` updates
the queued waiter's key, moving its bucket membership when necessary.

`FUTEX_CMP_REQUEUE_PRIVATE` with zero wakes moved one waiter in each of eight
successful migration cases. The original key then woke zero tasks; writing 8
and waking the replacement returned one, and the wait syscall returned 0.
However, proc still showed the original syscall address while sleeping after
requeue, and the resumed caller's load read 7 through its saved original pointer.
The independent native reference read 8 after its normal update/wake.
Successful wait return therefore did not establish migrated predicate state.
In [futex/waitwake.c](../../kernel/kernel/futex/waitwake.c), a dequeued wake can
return success without rechecking the original word's value.

<a id="px1-futex-key-saved-pointer--options-and-trade-offs"></a>
## Options and trade-offs

Retaining the original word avoids relocating in-flight source references. Queue requeue preserves the tested wake route but leaves the saved pointer unchanged. A defined restart or complete alias/caller migration could address that pointer, at substantial compiler/runtime effort and with source effects and lock protocols preserved. Inventing predicate success from syscall success is cheap and changes Linux behavior. None of these native controls admits switching code or measures a general performance cost; [Design P4/P5 and Safety](../../docs/design.md) retains those obligations.

Eight comparison failures returned `EAGAIN` with both words still 7 and left
the waiter available at the old key. Eight rollback cases moved the queue back
before progress, also preserving both values at that checkpoint. Updating and
waking the original then matched reference return/value in both policies.
These reversals exclude new waiters, signals, progress arriving during migration,
multiple waiters and priority-inheritance state.

All 80 reference/candidate wait calls completed without timeout, joined, and
left no waiter found by subsequent wakes. Original storage stayed live: this
does not demonstrate safe freeing, a restarted wait loop, code retirement or
generated BTF migration. It separates queued registration identity from the
[interior/saved-pointer migration problem](px1-migration-interior-pointers.md).
An address-keyed effect and an in-flight caller can require different repairs.

One input-device message split raw record 12. The analysis records the exact
notice removed only from its parsing view; the compressed raw console retains
both fragments, following the existing
[serial attribution lesson](interleaved-serial-records.md).

<a id="px1-futex-key-saved-pointer--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety](../../docs/design.md) owns abstract-state preservation, wait restart,
effect rebinding and rollback. This adds a concrete futex lifetime observation,
not a product runtime or admission rule. General resumed-caller migration remains open.

<a id="px1-futex-key-saved-pointer--notice-it-early"></a>
## Notice it early

Observe both the queued key and the caller's saved syscall argument while asleep. After wake, compare the actual predicate read with an independent reference; successful return alone is insufficient.

<a id="px1-futex-key-saved-pointer--related-lessons"></a>
## Related lessons

[Futex word registration](futex-address-and-wait-state.md#futex-word-copy-registration), [migration interior pointers](px1-migration-interior-pointers.md), [entry restart partial effects](px1-entry-restart-partial-effects.md), [rollback pending work](px1-rollback-pending-work.md).


<a id="px1-futex-requeue-not-inverse"></a>
<a id="px1-futex-requeue-not-inverse--reversing-a-futex-requeue-count-did-not-restore-waiter-identities"></a>
# Reversing a futex requeue count did not restore waiter identities

A native queue operation need not have an inverse obtained by swapping its
arguments. Counts and retained object bytes can match after rollback while
registrations belong to different objects.

<a id="px1-futex-requeue-not-inverse--what-happened"></a>
## What happened

The native KVM [partial-requeue prototype](../../experiments/proto/archive/process-versions/futex-partial-requeue-rollback/analysis.md)
on 2026-10-10 ran 32 cases on Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.
[9da3fecf](https://github.com/eunomia-bpf/ebpfos/commit/9da3fecf)
records native C++17/GCC 13.3.0, four-vCPU KVM and QEMU 8.2.2.
Raw evidence: `results/px1-futex-partial-requeue-rollback-20261010a/console.log.gz`;
the adjacent `analysis.json` checks every case and its measured times.

Waiters 1 and 2 enrolled on A, followed by resident waiter 3 on B. Proc confirmed
actual sleep before the next enrollment. All words remained 7 and no new task
joined during mutation. Distinct masks identified registrations during final
wakes; no candidate woke during requeue or reversal.

Across all eight destination offsets, moving one A waiter to B and reversing
one B waiter moved resident 3 to A and left waiter 1 on B. A still had two
registrations and B one, but membership was `{1:B, 2:A, 3:A}`. Reversing both
instead left all three on A, including B's original resident. Either reversal
selected waiter 2 on the next single A wake; all untouched controls selected
waiter 1. With an initially empty B, moving/reversing one preserved membership
but still selected waiter 2 first in all eight cases.

These are eight destination offsets crossed with four policies, not 32
identical repetitions. All 192 threads joined and final wakes found no
registrations. Forward moves took 1.63–4.33 us and reverse moves 0.41–0.93 us,
including clocks; scheduling outliers stay in the report and none is a bound.
One exact input notice interrupted a serial record; analysis repairs only
the parsing view and retains its text and compressed raw output. The
[history report](../history/2026-10-10-proto-futex-partial-requeue-rollback-rounds.md)
retains the full policy matrix and recipe.

<a id="px1-futex-requeue-not-inverse--root-cause"></a>
## Root cause

The inspected [requeue implementation](../../kernel/kernel/futex/requeue.c)
traverses registrations matching the source key up to the requested count.
The public call has no argument naming the waiter moved by an earlier call.
When buckets differ, `requeue_futex` removes a list node and adds it to the
destination priority list. The inspected [list insertion](../../kernel/lib/plist.c)
places equal-priority nodes after existing peers. Reversal is another insertion,
not restoration of an earlier position. When keys share a bucket, requeue can
change only the key without relocating its node. The experiment did not trace
bucket identity, and these checkout sources explain the mechanism without
asserting exact source equality with every file in the existing guest image.

<a id="px1-futex-requeue-not-inverse--options-and-trade-offs"></a>
## Options and trade-offs

An initially empty destination avoided mixing registrations in this test, but
did not restore the observed source position after a partial move. Moving all
destination waiters is safe as an inverse only under further ownership and
ordering conditions; the occupied-destination control violated ownership.
Preserving registrations in place avoids these particular mutations, at the
cost of retaining storage until sleeping operations drain. A migration protocol
would need to account for registration identity and any observable ordering,
including arrivals during the transition; none was implemented here.
Recording actual moved registrations could support a more precise inverse,
at implementation and synchronization cost, but the public count-based
operation does not provide that interface. A future compiled protocol would
need stock admission for its own operations; this native experiment supplies
no such proof or compiled performance estimate. [Design P4/P5](../../docs/design.md)
requires abstract-state preservation and faithful rollback, not merely
matching field bytes or queue counts.

This extends the [exclusive wait-order lesson](px1-exclusive-wait-order.md) with
a distinct rollback failure: a reverse operation can move an unrelated resident,
even when queue counts and object fields appear restored. Linux does not promise
FIFO futex wakes; these bounded observations do not declare native Linux wrong
or prove that every change of recipient violates an application contract.

<a id="px1-futex-requeue-not-inverse--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety and P4/P5](../../docs/design.md) own faithful abstract state, registrations
and rollback. This is a diagnostic counterexample to restoring state by reversed
counts, not a new product rule or admission mechanism. No eBPF, code replacement,
shared/PI futex, signal, application predicate or storage retirement was tested.

<a id="px1-futex-requeue-not-inverse--notice-it-early"></a>
## Notice it early

Measure registration identities and captured masks before/after rollback,
not only counts and words. Include occupied destinations and partial moves,
and state whether concurrent arrivals or priority differences were tested.
Separate measured recipient changes from a claimed Linux FIFO guarantee or
an application-level correctness failure.

<a id="px1-futex-requeue-not-inverse--related-lessons"></a>
## Related lessons

[Captured wake mask](futex-address-and-wait-state.md#px1-futex-wake-bitset-state),
[exclusive wait order](px1-exclusive-wait-order.md),
[rollback state](switching-rollback-state.md),
[late wakers and address reuse](futex-address-and-wait-state.md#px1-futex-address-reuse),
[effect-ledger retirement](effect-ledger-retirement.md).


<a id="px1-futex-restart-address-deadline"></a>
<a id="px1-futex-restart-address-deadline--futex-restart-retained-the-deadline-but-returned-to-the-old-address"></a>
# Futex restart retained the deadline but returned to the old address

Moving a sleeping wait registration does not update the arguments saved for a later kernel restart. A signal path can therefore reconstruct the old-key wait after queue migration succeeded.

<a id="px1-futex-restart-address-deadline--what-happened"></a>
## What happened

On 2026-10-10 [bf6c82f2](https://github.com/eunomia-bpf/ebpfos/commit/bf6c82f2), the native KVM [futex-signal-restart prototype](../../experiments/proto/archive/process-versions/futex-signal-restart/analysis.md)
moved a sleeping shared-futex waiter from an original word to a replacement,
then interrupted it about 80 ms into a 200 ms timed wait. Eight cases of
stop/continue resumed through `restart_syscall` at the original key, despite
the successful initial requeue. They timed out after 200.11–200.25 ms, including
the 20.34–21.55 ms stopped interval. Evidence:
`results/px1-futex-signal-restart-20261010a/console.log.gz`.

<a id="px1-futex-restart-address-deadline--root-cause"></a>
## Root cause

In [futex/waitwake.c](../../kernel/kernel/futex/waitwake.c), interrupted timed
`futex_wait` builds its restart record from the call's `uaddr`, value and absolute
timeout. `futex_wait_restart` uses those recorded arguments. Requeue updates
the queued waiter's key, not that saved call address; restart can reconstruct
an old-key registration. This adds a concrete restart path to the
[saved-pointer finding](futex-address-and-wait-state.md#px1-futex-key-saved-pointer).

The separate [relative-timeout replay](futex-address-and-wait-state.md#futex-relative-timeout-replay) and [handled-signal semantics](futex-address-and-wait-state.md#futex-handled-signal-restart) lessons record the other two failures found by this control.

<a id="px1-futex-restart-address-deadline--options-and-trade-offs"></a>
## Options and trade-offs

Retaining the original predicate storage avoids this address mismatch. Updating only the queue is low effort but demonstrably fails across automatic restart. A defined compiled restart or complete saved-state migration needs source-specific analysis of the original address, deadline and effects; suppressing restart or inventing retry behavior can change Linux's signal contract. The native controls admit no switching code and provide no latency bound or general runtime cost. This fits [Design P4/P5 wait restart](../../docs/design.md).

Non-waking requeue probes identify the key after each restart/retry and move
it again before timeout. Separate untouched child waiters provide the native
duration references. Each policy has eight repetitions; all 64 children exit
normally and are reaped, words remain 7, and final wakes find no waiters.
Original storage is retained throughout. Private/PI futexes, new arrivals,
multiple signals and component-code or storage retirement remain untested.

<a id="px1-futex-restart-address-deadline--decision-and-rule-location"></a>
## Decision and rule location

A restart obligation includes queue identity, deadline and interruption
semantics. Repairing the queued effect once cannot establish that every later
restart keeps it repaired. [Design Safety](../../docs/design.md) owns wait restart,
abstract-state preservation and effect rebinding. This is a measured Linux
restart trap, not a product runtime or admission rule. General transparent compiled restart remains open.

<a id="px1-futex-restart-address-deadline--notice-it-early"></a>
## Notice it early

Interrupt an already requeued sleeping call and inspect its key after restart. Compare proc syscall arguments with queue probes and retain the original memory until restart and caller references are accounted for.

<a id="px1-futex-restart-address-deadline--related-lessons"></a>
## Related lessons

[Saved futex pointers](futex-address-and-wait-state.md#px1-futex-key-saved-pointer), [relative timeout replay](futex-address-and-wait-state.md#futex-relative-timeout-replay), [handled signals](futex-address-and-wait-state.md#futex-handled-signal-restart), [entry restart partial effects](px1-entry-restart-partial-effects.md).


<a id="px1-futex-restart-mapping-state"></a>
<a id="px1-futex-restart-mapping-state--automatic-futex-restart-re-read-an-unmapped-or-reused-word"></a>
# Automatic futex restart re-read an unmapped or reused word

A private wait registration can survive removal of its original mapping, but
automatic restart depends on that mapping again. Preserving the queued key and
deadline alone does not preserve the call's observable outcome.

<a id="px1-futex-restart-mapping-state--what-happened"></a>
## What happened

The native KVM [unmap/restart prototype](../../experiments/proto/archive/process-versions/futex-unmap-restart/analysis.md)
on 2026-10-10 ran 30 candidate/reference cases.
[8ac0566a](https://github.com/eunomia-bpf/ebpfos/commit/8ac0566a)
records native C++17/GCC 13.3.0 and four-vCPU KVM with Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 and QEMU 8.2.2. Raw evidence:
`results/px1-futex-unmap-restart-20261010a/console.log.gz`; all case fields and
timings are checked in that directory's `analysis.json`.

The candidate waiter made exactly one user invocation of `FUTEX_WAIT_PRIVATE`
with a 200 ms timeout. Its controller removed or replaced the private mapping
after observing actual sleep. Proc confirmed the old syscall still slept after
unmap; `mincore` confirmed the address had no mapping. The parent then either
left the child running or stopped it around 60 ms, observed the stop, held it
for 20 ms and continued it. No old code dereferenced the word after return.

All six unmapped/no-stop calls expired with `ETIMEDOUT` at 200.12–200.19 ms.
All six unmapped/stop-continue calls instead returned `EFAULT` at 80.60–80.73 ms,
97.77–148.77 us after sending continue. Replacing the word at its original
address with value 8 produced `EAGAIN` in all six cases at 80.54–80.88 ms.
Retaining the original mapping or replacing it with another word containing 7
preserved timeout in twelve cases; those waits were observed in `restart_syscall`.
The fast error path was not directly traced; its cause below follows from the
source and controlled stop/continue outcomes.

All 60 children were reaped, 30 waiter threads joined and final wakes found
no registrations. Candidate/reference duration differences retain a +601.87 us
retained-case outlier; none is a general timing bound. One exact stack-depth
notice split the final serial record. Analysis reconstructs only its parsing
view and retains the notice text; raw output stays unchanged. The
[history report](../history/2026-10-10-proto-futex-unmap-restart-rounds.md)
retains reproduction and scope.

<a id="px1-futex-restart-mapping-state--root-cause"></a>
## Root cause

In [futex/waitwake.c](../../kernel/kernel/futex/waitwake.c), the interrupted
timed wait saves its original address, expected value and absolute expiry in
the restart block. `futex_wait_restart` calls `futex_wait` with those saved
arguments. `futex_wait_setup` reads the word again: inaccessible memory returns
an access error, and a different value returns `EWOULDBLOCK` (`EAGAIN`). The
private key can be derived without a VMA, as the
[queued-waiter prototype](futex-address-and-wait-state.md#px1-futex-unmap-registration) showed, but that
does not eliminate the restarted wait's word read. The causal explanation
is an inference from that source and the controlled outcomes, rather than
a direct trace of each fast restart failure.

<a id="px1-futex-restart-mapping-state--options-and-trade-offs"></a>
## Options and trade-offs

Retaining the source mapping preserves this read until old calls and their
restart state drain, at a memory and potentially long quiescence cost.
A defined migration of restart arguments
would have to preserve both the original condition meaning and Linux's return
behavior; it was not implemented here. Recreating equal bytes at the same
address allowed restart to block again in this test, but does not prove that
the old caller belongs to the replacement object. Suppressing the error or
blindly retrying would change the measured Linux outcome.
This control performs no eBPF load: a future restart/migration implementation
must be compiled and stock-admitted independently. Source-faithful mapping
and restart handling fits [Design P4/P5](../../docs/design.md); designing and testing
that protocol is substantial work. The measured durations include scheduling
and syscall costs and supply no performance estimate for compiled switching.

<a id="px1-futex-restart-mapping-state--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety](../../docs/design.md) owns wait restart, quiescence and abstract-state
preservation; P4 owns faithful Linux behavior. This adds a mapping-dependence
observation to the [saved restart-address lesson](futex-address-and-wait-state.md#px1-futex-restart-address-deadline),
not a product rule, eBPF admission or transparent restart algorithm.
No requeue, wake delivery, handled signals, shared/PI futexes or code replacement
was tested. Retaining only a queue key and expiry is insufficient for the
source's automatic restart path; no transparent restart algorithm was delivered.

<a id="px1-futex-restart-mapping-state--notice-it-early"></a>
## Notice it early

Trace the saved restart arguments and every access made when wait setup
runs again. Compare unmap with and without automatic restart, and changed
with equal replacement values at the same address. Observe actual sleep
and stopped state before attributing errors to restart; keep user retries
and post-return stale accesses out of this particular control.

<a id="px1-futex-restart-mapping-state--related-lessons"></a>
## Related lessons

[Saved restart address and deadline](futex-address-and-wait-state.md#px1-futex-restart-address-deadline),
[queued registration after unmap](futex-address-and-wait-state.md#px1-futex-unmap-registration),
[late waker and address reuse](futex-address-and-wait-state.md#px1-futex-address-reuse),
[relative timeout replay](futex-address-and-wait-state.md#futex-relative-timeout-replay),
[interleaved serial records](interleaved-serial-records.md).


<a id="px1-futex-unmap-registration"></a>
<a id="px1-futex-unmap-registration--unmapping-a-private-futex-word-did-not-remove-its-queued-waiter"></a>
# Unmapping a private futex word did not remove its queued waiter

Removing an object's virtual mapping and removing an address-keyed wait
registration are separate operations. A queued old waiter can survive unmap,
then consume a new object's wake after that address is reused.

<a id="px1-futex-unmap-registration--what-happened"></a>
## What happened

In [48b5b01e](https://github.com/eunomia-bpf/ebpfos/commit/48b5b01e), the native KVM [unmapped-waiter prototype](../../experiments/proto/archive/process-versions/futex-unmapped-waiter/analysis.md)
on 2026-10-10 ran 32 cases with 96 old/new/reference threads. Raw evidence:
`results/px1-futex-unmapped-waiter-20261010a/console.log.gz`; all case fields and
timings are checked in that directory's `analysis.json`.

Sixteen old waiters were observed still asleep in their private futex syscall
after `munmap`, over a 5.14–5.18 ms interval; `mincore` confirmed no mapping.
In eight cases, a private wake issued while the address remained unmapped
returned 1 and the old wait returned 0, without a memory-access error. The
old caller deliberately made no post-return access through that address.

In the other eight cases, a fresh mapping and new waiter used exactly the
same address while the old waiter remained queued. Updating the new condition
to 8 and waking one task returned 1, but released the old waiter. The new task
remained asleep with condition 8 during the deliberate 5.25–5.40 ms observation
interval; a second wake was needed. Eight retain-storage and eight
drain-before-reuse controls delivered the new object's first wake to its new
waiter. All threads joined without errors/timeouts and final wakes found no
remaining registrations. Draining before reuse measured 52.38–97.53 us for
wake/join, excluding prior held time; this is not a general retirement bound.

<a id="px1-futex-unmap-registration--root-cause"></a>
## Root cause

In [futex/core.c](../../kernel/kernel/futex/core.c), `get_futex_key` uses the
address space and virtual word address for private keys, without looking up
a VMA. `__futex_queue` places registrations in the futex hash bucket; its
normal-priority entries use FIFO order. In
[futex/waitwake.c](../../kernel/kernel/futex/waitwake.c), `futex_wake` matches
keys and spends the requested wake count on those registrations. A dequeued
wait returns success without re-reading the original word. The observed
recipient order agrees with this kernel's source, not a universal futex
ordering promise for arbitrary priorities or implementations.

<a id="px1-futex-unmap-registration--options-and-trade-offs"></a>
## Options and trade-offs

Retaining storage keeps old and new keys distinct, at a memory cost. Draining
old registrations before reuse delays reuse but prevents the tested collision.
A broader wake would avoid spending the entire wake count on one old waiter,
at extra scheduling cost; it was not tested here and would still leave old
callers with invalid saved pointers. Predicate rechecks handle extra wakes,
as in the [late-waker prototype](futex-address-and-wait-state.md#px1-futex-address-reuse), but cannot rescue
a task that stays asleep after its notification went to another registration.
Unmapping alone is not a wait-effect inverse.

<a id="px1-futex-unmap-registration--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety](../../docs/design.md) owns quiescence, effect rebinding and state
preservation. This adds a measured queued-registration lifetime fact, not a
product rule, eBPF admission or a reclamation algorithm. Shared/PI futexes,
signals, code replacement and old post-return memory access remain untested.
The [restart-address finding](futex-address-and-wait-state.md#px1-futex-restart-address-deadline) makes
automatic restart after unmap a separate open question.

Four exact printk notices split three serial records. Analysis reconstructs
only its parsing view and records every removed notice, including shutdown
messages; compressed raw remains unchanged. Timing includes guest clocks and
scheduling, and every outlier is retained.

<a id="px1-futex-unmap-registration--notice-it-early"></a>
## Notice it early

Check for an already queued waiter separately from a live mapping or a captured late waker. Observe the recipient of the first bounded wake after reuse, retain the old caller until it joins, and account for which registration consumed the notification.

<a id="px1-futex-unmap-registration--related-lessons"></a>
## Related lessons

[Late old waker](futex-address-and-wait-state.md#px1-futex-address-reuse), [word versus registration](futex-address-and-wait-state.md#futex-word-copy-registration), [restart address](futex-address-and-wait-state.md#px1-futex-restart-address-deadline), [effect retirement](effect-ledger-retirement.md), [wait rebind wakeup gap](px1-wait-rebind-wakeup-gap.md).


<a id="px1-futex-wake-bitset-state"></a>
<a id="px1-futex-wake-bitset-state--a-futex-registration-carries-its-own-wake-mask"></a>
# A futex registration carries its own wake mask

Moving or recreating a sleeping operation must account for registration state
beyond the object's bytes. In this experiment, retaining values and deadlines
while dropping the captured futex bitset changed selective wake behavior.

<a id="px1-futex-wake-bitset-state--what-happened"></a>
## What happened

The native KVM [selective-wake prototype](../../experiments/proto/archive/process-versions/futex-requeue-bitset/analysis.md)
on 2026-10-10 ran 32 cases on Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.
[ea2e11bf](https://github.com/eunomia-bpf/ebpfos/commit/ea2e11bf)
records native C++17/GCC 13.3.0, four-vCPU KVM and QEMU 8.2.2.
Raw evidence: `results/px1-futex-requeue-bitset-20261010a/console.log.gz`;
`analysis.json` checks every complete case record and reports timings.

Two candidates waited on a private word containing 7 with masks 1 and 2;
two untouched reference threads waited on another word with the same masks.
Proc confirmed actual sleep and syscall masks. Keeping registrations, requeueing
both with zero wake count, and requeueing then reversing before a wake each
rejected wake mask 4 in all eight cases. Mask 2 subsequently woke only waiter 2;
waiter 1 remained asleep across a 5 ms observation before its mask-1 wake.
The abandoned address had no queued waiter and all retained words remained 7.

The negative control delivered a handled signal, observed both original waits
return EINTR, and explicitly retried them at the replacement word using
`FUTEX_BITSET_MATCH_ANY`. It retained each absolute monotonic deadline and
confirmed both new registrations asleep with that mask. Mask 4 then woke both
in every case, while all references rejected it. Calls returned 0 without a
word change; a futex return is not evidence that an application predicate holds.
The observed difference is wake selection and count, not a Linux error.

All 128 threads joined and final wakes found no registrations. Requeue took
1.76–36.24 us; reversal 0.51–1.27 us. Full signal/retry setup with proc
checks took 123.46–5878.65 us. Timings include clocks/scheduling and retain
outliers; none is a switching bound. The selected kvm-clock's watchdog
timeout and three exact notices splitting two serial records remain in raw
output. Analysis removes only those notices from its parsing view. The
[history report](../history/2026-10-10-proto-futex-requeue-bitset-rounds.md)
retains reproduction and the checked scope.

<a id="px1-futex-wake-bitset-state--root-cause"></a>
## Root cause

The inspected [wait implementation](../../kernel/kernel/futex/waitwake.c)
assigns the caller's bitset to `futex_q.bitset`; the wake path selects a queued
task only when that mask intersects the requested wake mask. The inspected
[requeue implementation](../../kernel/kernel/futex/requeue.c) changes queue
membership, lock pointer and key while retaining the existing registration's
bitset. This explains the measured selection. The checkout source was inspected
for this mechanism; it is not an assertion that every current source file was
used to build the existing guest image.

<a id="px1-futex-wake-bitset-state--options-and-trade-offs"></a>
## Options and trade-offs

Preserving the native registration retained its mask without waking either
task. Recreating the registration would require carrying the captured mask
alongside the address, expected value and deadline; using the ordinary default
changed behavior here. This alone would still not preserve signal return
semantics or a suspended caller's saved pointers. Original storage stayed live,
and explicit retry consumed an observable EINTR in the negative control.
An object-layout migration therefore needs an account of sleeping operations
and their registrations in addition to retained fields.
Keeping registrations costs retained storage and can delay retirement;
faithful recreation requires a defined source protocol and more state
analysis. No compiled migration was emitted or stock-admitted. Static
layout copying alone cannot prove these registration effects; runtime
retries also cannot silently replace a source-visible EINTR under
[Design P4/P5](../../docs/design.md). No runtime-performance comparison of compiled
switching was made.

<a id="px1-futex-wake-bitset-state--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety and P4](../../docs/design.md) own abstract-state preservation and faithful
Linux behavior. This adds registration-mask evidence to the
[saved-pointer lesson](futex-address-and-wait-state.md#px1-futex-key-saved-pointer), without adding a product
rule or a transparent restart algorithm. It demonstrates neither eBPF admission
nor safe retirement. No shared/PI futex, automatic restart, application predicate
loop, concurrent queue arrival or nonempty migration destination was tested.

<a id="px1-futex-wake-bitset-state--notice-it-early"></a>
## Notice it early

List the state captured by each registration, not just the waited-on word.
Test wake masks that should match neither, one or both waiters, observe
actual sleep and retain absolute deadlines. Distinguish transparent restart
from a signal-return-and-user-retry fixture. Check the occupied-destination
and arrival assumptions before generalizing a reversal result.

<a id="px1-futex-wake-bitset-state--related-lessons"></a>
## Related lessons

[Saved wait pointer](futex-address-and-wait-state.md#px1-futex-key-saved-pointer),
[restart mapping state](futex-address-and-wait-state.md#px1-futex-restart-mapping-state),
[requeue is not an inverse](futex-address-and-wait-state.md#px1-futex-requeue-not-inverse),
[handled signal semantics](futex-address-and-wait-state.md#futex-handled-signal-restart),
[interleaved serial records](interleaved-serial-records.md).


<a id="futex-handled-signal-restart"></a>
<a id="futex-handled-signal-restart--sa_restart-did-not-restart-this-handled-futex-interruption"></a>
# SA_RESTART did not restart this handled futex interruption

A generic restart flag does not determine every Linux syscall's handled-signal behavior. Silently retrying an operation that should return EINTR changes observable semantics even if its address and deadline are preserved.

<a id="futex-handled-signal-restart--what-happened"></a>
## What happened

In the 2026-10-10 [bf6c82f2 control](https://github.com/eunomia-bpf/ebpfos/commit/bf6c82f2), handled `SIGUSR1` with `SA_RESTART` returned `EINTR` in all 24 handled shared-futex cases. The eight without explicit retry finished at 80.30–80.46 ms and left no waiter. Explicit new-address/original-deadline retries continued to timeout near 200 ms, preserving those two fields but changing the handled-only API outcome. Evidence: [report](../../experiments/proto/archive/process-versions/futex-signal-restart/analysis.md), `results/px1-futex-signal-restart-20261010a/console.log.gz`, and its x86 signal-source analysis. All 64 reference/candidate children were reaped; this native process test admitted no eBPF function.

<a id="futex-handled-signal-restart--root-cause"></a>
## Root cause

The tested timed futex interruption uses `ERESTART_RESTARTBLOCK`. With a delivered handler, x86 signal handling converts that path to `EINTR`; it does not use the same `SA_RESTART` decision as `ERESTARTSYS`. Stop/continue without that delivered handler follows a different observed restart path.

<a id="futex-handled-signal-restart--options-and-trade-offs"></a>
## Options and trade-offs

Propagating the native handled interruption preserves the tested API outcome. Explicit retry can be an application policy, with deadline and address handling effort, but cannot be hidden as transparent kernel equivalence. A compiled restart point must preserve the applicable syscall/signal contract and prior effects; ignoring the distinction is cheaper and wrong. These choices fit [Design P4/P7 and Safety](../../docs/design.md), without changing stock verification. This control isolates neither per-call switching overhead nor arbitrary signal sequences.

<a id="futex-handled-signal-restart--decision-and-rule-location"></a>
## Decision and rule location

[Design P4 and Safety](../../docs/design.md) owns source-visible interruption and restart behavior. No general retry or suppression rule is adopted; private/PI waits, repeated signals and compiled code retirement remain open.

<a id="futex-handled-signal-restart--notice-it-early"></a>
## Notice it early

Test stop/continue and a delivered handler separately. Observe actual errno and restart syscall path before applying generic retry policy, then compare the untouched native outcome rather than only eventual completion.

<a id="futex-handled-signal-restart--related-lessons"></a>
## Related lessons

[Restarted futex key](futex-address-and-wait-state.md#px1-futex-restart-address-deadline), [relative timeout replay](futex-address-and-wait-state.md#futex-relative-timeout-replay), [entry restart effects](px1-entry-restart-partial-effects.md), [execution context](../../docs/dev/lessons/execution-context.md).


<a id="futex-relative-timeout-replay"></a>
<a id="futex-relative-timeout-replay--retrying-a-full-futex-timeout-extended-the-original-wait"></a>
# Retrying a full futex timeout extended the original wait

Replaying a timed wait with its original relative duration starts a new deadline. A restart that intends to preserve the outstanding wait must retain elapsed time and the original deadline, as well as its address and source effects.

<a id="futex-relative-timeout-replay--what-happened"></a>
## What happened

On 2026-10-10 [bf6c82f2](https://github.com/eunomia-bpf/ebpfos/commit/bf6c82f2) interrupted native shared-futex waits about 80 ms into an original 200 ms timeout. Eight explicit old-address/full-duration retries finished at 280.40–280.71 ms, 80.20–80.49 ms later than their independent reference duration. Eight replacement-address retries using the original monotonic deadline finished at 200.13–200.40 ms. Kernel stop/continue also retained the original duration while restoring the old address. Evidence: [signal-restart report](../../experiments/proto/archive/process-versions/futex-signal-restart/analysis.md), `results/px1-futex-signal-restart-20261010a/console.log.gz`. Storage remained live; no code was replaced or eBPF admitted.

<a id="futex-relative-timeout-replay--root-cause"></a>
## Root cause

A full relative retry constructs another 200 ms wait after the already elapsed interval. The source control distinguishes that API choice from preserving a saved absolute deadline.

<a id="futex-relative-timeout-replay--options-and-trade-offs"></a>
## Options and trade-offs

Full-duration retry is simple but changes source-visible timeout behavior. Retaining the deadline and recomputing remaining time, or using the appropriate absolute-time API, costs state and clock-domain reasoning and preserves the tested duration. It does not by itself preserve queue identity or handled-signal behavior. The observed syscall/scheduling ranges are no latency guarantee or compiled-runtime performance result. These alternatives fit [Design P4/P5](../../docs/design.md), with stock admission still untested.

<a id="futex-relative-timeout-replay--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety](../../docs/design.md) owns faithful wait restart and abstract-state preservation. The native explicit retry is diagnostic, not a transparent product algorithm; general restart remains open.

<a id="futex-relative-timeout-replay--notice-it-early"></a>
## Notice it early

Interrupt partway through a nonzero timeout and compare total elapsed wait against an untouched reference. Track clock domain, stop intervals and the original deadline separately from a retry's local duration.

<a id="futex-relative-timeout-replay--related-lessons"></a>
## Related lessons

[Restarted futex key](futex-address-and-wait-state.md#px1-futex-restart-address-deadline), [timer deadline state](timer-lifetime-and-deadlines.md#px1-timer-deadline-state), [handled-signal outcome](futex-address-and-wait-state.md#futex-handled-signal-restart).


<a id="futex-word-copy-registration"></a>
<a id="futex-word-copy-registration--copying-a-futex-word-left-its-waiter-on-the-old-key"></a>
# Copying a futex word left its waiter on the old key

Equal futex word values at different addresses do not identify the same private wait queue. Moving the memory value without its address-keyed registration can strand a task that is already asleep.

<a id="futex-word-copy-registration--what-happened"></a>
## What happened

On 2026-10-10 [0d9d33fd](https://github.com/eunomia-bpf/ebpfos/commit/0d9d33fd) observed a native KVM task sleeping in `FUTEX_WAIT_PRIVATE` on a word containing 7. Copying to a distinct address, then publishing 8 and waking there, woke zero tasks in all eight copy-only controls. The original wait remained asleep after a deliberate 10 ms hold; a wake at the old address repaired it. Storage remained live. Evidence: [futex report](../../experiments/proto/archive/process-versions/futex-word-migration/analysis.md), [retained rounds](../history/2026-10-10-proto-futex-word-migration-rounds.md), `results/px1-futex-word-migration-20261010a/console.log.gz`. This was a native process diagnostic, with no code replacement, generated migration or eBPF admission.

<a id="futex-word-copy-registration--root-cause"></a>
## Root cause

Linux's `get_futex_key` derives a private key from address space and word address. Copying the value changes neither the queued key nor the sleeping call's original argument. The later requeue test exposes a separate [saved caller pointer](futex-address-and-wait-state.md#px1-futex-key-saved-pointer) obligation.

<a id="futex-word-copy-registration--options-and-trade-offs"></a>
## Options and trade-offs

Keeping the word in place avoids both migration obligations and preserves the tested wait. Copying alone is easy but loses notification at the replacement address. Private compare/requeue can move the queue with additional syscall/coordination effort, but does not relocate saved callers or prove arbitrary futex protocols. Closing or freeing old storage would add lifetime hazards. The alternatives concern [Design P4/P5 wait restart and effect rebinding](../../docs/design.md); native syscall timings provide neither compiled-runtime admission nor a latency bound.

<a id="futex-word-copy-registration--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety](../../docs/design.md) owns registration preservation and wait restart. The control leaves general concurrent futex migration open; it adds no product algorithm or verifier policy.

<a id="futex-word-copy-registration--notice-it-early"></a>
## Notice it early

Keep a waiter asleep while relocating its predicate word. Observe its actual syscall key before and after migration, test wakes on both addresses, and retain the original storage until all callers are accounted for.

<a id="futex-word-copy-registration--related-lessons"></a>
## Related lessons

[Saved futex caller pointers](futex-address-and-wait-state.md#px1-futex-key-saved-pointer), [epoll file identity](px1-epoll-file-identity.md), [migration interior pointers](px1-migration-interior-pointers.md), [effect retirement](effect-ledger-retirement.md).


<!-- End of merged records. -->
