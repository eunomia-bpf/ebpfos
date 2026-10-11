# The same pending count belonged to a different group

The [previous retry test](../migration-access-reservation-retry/README.md)
left count/group reuse open. Its positive retry succeeded while original work
still protected access; its zero retry admitted work after completion. Here the
count is positive again because a new parent starts a different group after
migration. The [earlier continuation-record reuse](../migration-access-reuse/README.md)
held an existing continuation before claiming its running phase, then cancelled
and reused that record. This test holds a producer before adding any pending
contribution, completes rather than cancels the old group, and attempts to
publish additional work in a new group. The paused invocation is an enrollment producer, rather than a continuation
claiming execution.

A parent takes access 0→4, publishes key 0, increments the counter and returns.
Admission closes 4→5; initial copying refuses 16. CPU 2 saves positive pending
one, old offset zero and key 1's increment, then holds before enrollment CAS.
CPU 1 completes key 0, reducing pending 1→0 and releasing 5→1. Copying swaps the
counter and marker and publishes ready two. A second parent takes access 2→6,
updates the migrated counter through offset eight, replaces key 0's record and
starts a new group with pending one. CPU 2 still holds its original operands.

Comparing only the saved count one succeeds against the new count one. CPU 2
adds 1→2 and really publishes key 1 with its old offset and increment. The new
key 0 correctly updates the migrated counter and completes 2→1. Key 1 updates
the marker through offset zero, completes 1→0 and releases the new group's
access 6→2. All count arithmetic, new-parent updates and new-key-0 updates are
correct; one newly published update used a field address from the old group.
No premature second migration or unsigned underflow is needed for corruption.

The comparison control packs a group number above eight count bits. Original
group one/count one is 257; after old completion the raw word is 256/count zero.
New group two/count one is 513. The saved complete word 257 receives 513 from
CAS and refuses with source 11, preserving count one and skipping the map
helper. The new key 0 completes 513→512/count zero and releases access.
Comparing the whole word binds the count to the sampled group; the separate
`group_observed` report is diagnostic and is not the protection.

The third control also packs group/count but resumes and joins CPU 2 before
old completion. CAS 257→258 succeeds and key 1 really publishes. Key 0 and key 1
finish 258→257→256, then copying and new-parent reuse proceed. New key 0 completes
513→512. This confirms admission when the saved group still matches. It combines
packed representation with earlier completion; it does not isolate waiting as
a count-only remedy. No general ordering or generation-wrap claim is inferred.

| Policy | Saved word / actual word | Enrollment | Published-update result |
|---|---|---|---|
| Count only | 1 / 1 from different groups | Succeeds | Key 1 changes the marker |
| Count and group | 257 / 513 | Refuses 11 before publication | Both parent/key-0 updates preserved |
| Before reuse, packed word | 257 / 257 from the same group | Succeeds | All old and new updates preserved |

All sixteen cases per policy per guest follow these transitions. Trial zero
starts at counter 100 and marker 1,000. Old parent +1 and key 0 +3 bring the
counter to 104; new parent +11 and new key 0 +13 should bring it to 128. The held
producer's attempted key 1 adds five. Count-only reuse gives counter 128, marker
1,005 and read 142 with bias 14; the accepted +5 should instead give counter 133.
The tagged refusal gives counter 128, marker 1,000 and read 142; +5 was never
accepted. Completing packed enrollment before reuse gives counter 133, marker
1,000 and read 147. Every trial ends ready two, group number two, zero pending,
all present records inactive and two reservations/two releases. Packed raw 512
is group two/count zero, not outstanding work. Those final totals do not bind
a field address to the reservation under which it was selected.

The only attempt is `results/proto-migration-access-group-reuse-20261011-01/`.
Each separate guest executes 48 trials / 624 entries: 96 parents, 48 closures,
48 ENROLL invocations, 48 hold releases, 144 continuation attempts (128 complete,
sixteen missing-record refusals), 192 COPY attempts (48 migrations, 144 refusals)
and 48 reads. All 96 parent publications and 32 held publications succeed;
sixteen group-mismatching enrollments skip publication. No publication fails.
Native/JIT match 96 cases, 1,536 snapshots and 192 reports. First builds, both
guests and first extraction pass, with zero timeouts, recursion misses or
unexpected execution errors. The extractor reconstructs every field, count,
record, return and packed word and sums only accepted updates. Source 11/125/16
refusals remain separate from TC return zero and test syscall success.

Native Linux runs the same C body with ordinary atomic state and a real kernel
HASH map; its publication adapter calls the real map API. Per-invocation native
record snapshots preserve the held producer's operands. Its continuation adapter
reflects native active-field changes into the kernel map; those adapter writes
are not source publications. Compiled queried maps match state 48 bytes, two
24-byte HASH slots, hold 32 bytes and two 152-byte reports. All 32 BTF fields and
offsets agree. Record presence independently confirms accepted work. The second
parent actually replaces key 0 with a new offset/increment. Records and schedules
are explicit fixture inputs, not automatically generated Linux continuations.
The eight-bit count never approaches capacity; only group numbers one and two
are tested. Completion tests the low count bits before releasing access.

All 48 stock loads admit 430 BPF instructions / 2,266 JIT bytes / two functions.
Verification processes 1,649 instructions, 107 total states and 165 peak states
at unchanged 1,000,000 work limit. Complete level-two logs contain 623,784 bytes
each within the inherited 16 MiB logger; actual translated/JIT bytes and queried
function lengths agree. Clang 18.1.3 builds native x86 and BPF at O2, with
`-mcpu=v3` for BPF. C++ links the canonical static libbpf archive in place. Stock
bpf_loop implements the inherited bounded diagnostic hold. Archived transport
changes only its host archive deadline 240→600 seconds, preserving verifier and
hold limits.

The image is read in place from `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this uses ordinary stock TC/map/atomic/helper
verification and JIT paths. Neither boot reports WARNING, BUG, Oops or unstable
tracing clocks. No timing or product-kernel boot claim. Compressed raw remains.

A positive count may have returned after its original group ended. Comparing
the saved group and count together catches that measured stale enrollment;
joining before old completion provides a successful matching-group control.
Further reuse, generation/count wrap, concurrent operand sampling, cancellation,
capacity and allocation failures, owner death, source lock/RCU discipline,
generated continuations, Linux workqueue drain, whole-call quiescence and code
retirement remain open. Counts are diagnostics, not a product per-call charge.
This extends the existing access/reuse trap; no compiler, kernel or verifier
rule changes.
