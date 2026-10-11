# Successful replacement erased accepted work but retained its count

The [overlapping-submission test](../migration-access-overlapping-submissions/README.md)
used distinct keys and measured failed-publication cleanup ownership. The
[successful-publication test](../migration-access-publication-success/README.md)
inserted into a free slot after cancellation. This question concerns actual
success at an occupied, still-pending key. The earlier
[group reuse](../migration-access-group-reuse/README.md) completed the old group
before replacing key 0; here the replaced continuation has not run.

A parent takes access 0→4, publishes key 0, increments the counter and returns.
Admission closes 4→5; initial copying refuses 16. CPU 2 reserves pending 1→2 and
holds before publishing key 1. CPU 1 reserves 2→3 and really publishes its
continuation at key 1. Both contributions have been counted, but CPU 2's work
has not yet been stored. Copying during the hold refuses 16.

CPU 2 resumes with replacement publication, BPF_ANY=0. The actual helper returns
zero and replaces the competitor's active key 1 record. Its increment changes
from parent delta+6 to parent delta+4; offset stays zero and active stays one.
No failure cleanup runs because publication succeeded. Key 0 updates the
counter and completes 3→2. Key 1 now executes the held producer's update and
completes 2→1. A second invocation at key 1 refuses 125 as already inactive.
Every stored record is inactive, but pending remains one, group access remains
held and version remains five. Subsequent COPY and READ calls refuse 16.
The competitor's accepted update is lost, and its contribution has no remaining
continuation to discharge it. This is finite refusal evidence, not a claim of
an executed infinite hang.

Insert-only publication, BPF_NOEXIST=1, encounters the same actual occupied
key 1 but returns -EEXIST=-17. The source reports 17, marks publication failed
and subtracts only its own contribution 3→2. The competitor's record remains
unchanged. Key 0 and key 1 finish 2→1→0 and release access 5→1 before copying.
The later key 1 replay refuses 125. The held producer's update was rejected,
rather than accepted and silently lost. Map capacity is three and key 2 is
unused: this failure is a key collision, not the earlier capacity failure.

The third control puts the competitor at key 2. Both replacement-capable
publications insert distinct keys, and key 0, key 2 and key 1 finish 3→2→1→0.
Access lasts through all updates and copying then succeeds. All attempted
publications in this control return zero. Only destination key differs from
the replacement case; the held producer's map flag remains BPF_ANY.

| Policy | Held publication | Stored work after it returns | Final outcome |
|---|---|---|---|
| Replace pending key | Success; key 1 overwritten | Key 0 and held key 1, count 3 | Competitor update missing; count 1 and access retained |
| Insert only | Actual -EEXIST; own count removed | Key 0 and competing key 1, count 2 | Both accepted updates correct; count 0 |
| Distinct keys | Success; key 1 inserted | All three records, count 3 | All accepted updates correct; count 0 |

All sixteen cases per policy per guest follow these transitions. Trial zero
starts at counter 100, marker 1,000, parent +1, key 0 +3, held +5 and competitor
+7. Replacement finishes at counter 109, marker 1,000, pending one and read
refusal 16. All three publications reported success, so the accepted sum should
be 116; precisely the competing +7 disappeared. Insert-only refusal preserves
counter 111, marker 1,000 and read 125 with bias 14. Distinct keys preserve
counter 116, marker 1,000 and read 130. No marker change or count underflow
occurs under any policy. Each trial takes one reservation; replacement retains
it, while both controls release it exactly once.

The only attempt is `results/proto-migration-access-publication-collision-20261011-01/`.
Each separate guest executes 48 trials / 672 entries: 48 parents, 48 closures,
96 ENROLL invocations, 48 hold releases, 144 continuation attempts (112 complete,
32 already-inactive refusals), 240 COPY attempts (32 migrations, 208 refusals)
and 48 READ calls (sixteen refusals). All 96 count reservations succeed. There
are 128 successful publications and sixteen actual failed insert-only
publications. Sixteen records are replaced while pending; sixteen failed
contributions are removed. Forty-eight group reservations are taken, 32 released
and sixteen retained. Native/JIT match 96 cases, 1,440 snapshots and 192 reports.
First builds, both guests and first extraction pass; timeouts, recursion misses
and unexpected execution errors are zero. Extraction reconstructs all map
contents, counts, fields, flags and returns, and sums all accepted publications,
including the overwritten competitor. Source 17/125/16 returns remain separate
from TC return zero and test syscall success.

Native Linux runs the same C body with ordinary atomic state and a real kernel
HASH map. Its publication adapter passes the source flag to libbpf's real map
update API and returns the actual errno. Native per-invocation record snapshots
avoid sharing host record storage with the held producer; its continuation
adapter reflects active-field changes into the real map. Those adapter writes
are not source publications. Compiled queried maps match state 40 bytes,
three 24-byte HASH slots, hold 32 bytes and two 168-byte reports. All 33 BTF
fields and offsets agree. Publication key/flags/status and record contents
independently distinguish replacement, insertion and refused insertion.
The inherited bounded diagnostic hold uses stock bpf_loop. These are explicit
fixture records and schedules, not generated Linux workqueue items.

All 48 stock loads admit 430 BPF instructions / 2,244 JIT bytes / two functions.
Verification processes 1,668 instructions, 106 total states and 165 peak states
at the unchanged 1,000,000 work limit. Complete level-two logs contain 735,462
bytes each within the inherited 16 MiB logger. Actual translated/JIT bytes and
function lengths match queried sizes. Clang 18.1.3 builds native and BPF at O2,
with `-mcpu=v3` for BPF; C++ links canonical static libbpf in place. Archived
transport changes only its host archive deadline 240→600 seconds, preserving
verifier and hold limits.

The image is read in place from `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this uses ordinary stock TC/map/atomic/helper
verification and JIT paths. Neither boot reports WARNING, BUG, Oops or unstable
tracing clocks. No timing or product-kernel boot claim. Compressed raw remains.

A successful record update does not establish that another pending item exists.
The compiler/runtime must preserve the source's treatment of existing work;
changing every publication to insert-only is not a general lowering. These
controls measure collision refusal with owned cleanup and preservation through
distinct keys. Concurrent completion during replacement, deliberate coalescing,
key deletion/reuse, other allocation failures, cancellation, owner death, source
lock/RCU discipline, generated continuations, real workqueue drain, whole-call
quiescence and retirement remain open. Counts are diagnostics, not a product
per-call charge. This extends the existing publication/access trap; no compiler,
kernel or verifier rule changes.
