# Refused insertion cleanup deleted another producer's accepted work

The previous [publication collision](../migration-access-publication-collision/README.md)
measured successful replacement at an occupied key and insert-only refusal with
owned count cleanup. It did not delete a key after refusal. Earlier
[reservation refusal cleanup](../migration-access-reservation-refusal-cleanup/README.md)
measured subtracting a count contribution never acquired. Here both producers
really acquire contributions, and failed-insertion count cleanup is correct.
The concrete question is ownership of record deletion after actual -EEXIST.

A parent takes access 0→4, publishes key 0, updates the counter and returns.
Admission closes 4→5. CPU 2 reserves pending 1→2 and holds before publication.
CPU 1 reserves 2→3 and publishes its accepted continuation at key 1. Copying
refuses 16 while access is held. Explicit release lets CPU 2 attempt insert-only
publication at the occupied key. The actual helper returns -EEXIST=-17;
capacity is three and key 2 remains unused, so no capacity failure is involved.
No error is injected.

Bad cleanup then calls the actual map-delete helper on key 1. It returns zero
and removes the competitor's active record. The held producer subtracts only
its own count contribution 3→2 and returns source error 17. Key 0 runs and
completes 2→1. The competing and held key 1 invocations both refuse 125 because
lookup finds no record. Pending remains one, group access remains held and
version remains five. The competitor's accepted increment never runs. Copying
and final reading refuse 16. This records finite refusals, not an executed
infinite hang. The bad deletion is reported independently from the legitimate
count cleanup; failed insertion never gave this producer ownership of key 1.

Count-only cleanup uses exactly the same occupied key and actual -EEXIST,
skips deletion and subtracts its own contribution 3→2. The competitor's record
remains active. Key 0 and competing key 1 finish 2→1→0, release access 5→1 and
allow copying. A later held key 1 replay refuses 125 as inactive. The held
increment was rejected, rather than accepted and lost. The distinct-key control
places the competitor at key 2; held insert-only publication at key 1 succeeds.
Key 0, key 2 and key 1 finish 3→2→1→0, release access and allow copying.

| Policy | Held insertion / cleanup | Accepted work | Final pending / access |
|---|---|---|---|
| Delete after refusal | -EEXIST; actual delete succeeds; own count removed | Competitor update lost | 1 / held |
| Remove only own count | -EEXIST; no delete; own count removed | Both accepted updates finish | 0 / released |
| Distinct keys | Insert succeeds; no failure cleanup | All three updates finish | 0 / released |

All sixteen cases per policy per guest follow these transitions. Trial zero
starts at counter 100, marker 1,000, parent +1, key 0 +3, held +5 and competitor
+7. Bad deletion finishes at counter 104, marker 1,000 and pending one; final
reading refuses 16. The accepted sum should be 111: precisely the competitor's
+7 is missing. Count-only cleanup preserves counter 111 and marker 1,000,
with final read 125 including bias 14. Distinct keys preserve counter 116 and
marker 1,000, with final read 130. No marker changes or count underflows occur.
Each trial takes one group reservation; bad deletion retains it and both
controls release it exactly once.

The only attempt is `results/proto-migration-access-collision-cleanup-20261011-01/`.
Each separate guest executes 48 trials / 672 entries: 48 parents, 48 closures,
96 ENROLL invocations, 48 hold releases, 144 continuation attempts (96 complete,
48 refusals), 240 COPY attempts (32 migrations, 208 refusals) and 48 READ calls
(sixteen refusals). All 96 count reservations succeed. There are 112 successful
publications: 48 parent, 48 competitor and sixteen held insertions. Thirty-two
held insertions really fail -EEXIST. Sixteen unowned deletions really succeed;
all 32 failed attempts remove their own contributions. Forty-eight group
reservations are taken, 32 released and sixteen retained. Native/JIT match
96 cases, 1,440 snapshots and 192 reports. First builds, both guests and first
extraction pass with zero timeouts, recursion misses or unexpected execution
errors. Extraction reconstructs every snapshot, report, map record and accepted
sum. Source errors 17/125/16 remain separate from TC return zero and test syscall
success. An attempted deletion flag distinguishes skipped deletion from a real
successful helper even though both have zero status storage.

Native Linux runs the same C body with ordinary atomic state and a real kernel
HASH map. Publication passes the source flag to libbpf's map-update API;
deletion calls its real map-delete API. Both return actual kernel errno.
Per-invocation native record snapshots avoid sharing record storage with the
held producer. The continuation adapter reflects active-field changes into
the real map; these adapter writes are not source publications. Compiled queried
maps match state 40 bytes, three 24-byte HASH slots, hold 32 bytes and two
192-byte reports. All 36 BTF field sizes and offsets agree. Actual map contents,
publication flags/status and deletion attempt/key/status distinguish refused
insertion from deletion. The inherited diagnostic hold uses stock bpf_loop,
32 batches of up to four million visits, with a two-second held-stage deadline.
These are explicit fixture records and schedules, not generated Linux workqueue
items or the product replacement runtime.

All 48 stock loads admit 447 BPF instructions / 2,334 JIT bytes / two functions.
Verification processes 1,659 instructions, 112 total states and 168 peak states
at the unchanged 1,000,000 work limit. Complete level-two logs contain 719,452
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
verification and JIT paths. Neither boot reports WARNING, BUG or Oops. Both
report TSC instability from inter-CPU skew; no timing or product-kernel boot
claim is made. Compressed raw remains.

Failed insertion does not grant authority to delete the occupied record.
Cleanup must follow which resources this attempt actually acquired: removing
its count contribution does not justify deleting a foreign pending item.
The two finite controls preserve accepted work here. Concurrent completion or
deletion, intentional source cancellation/coalescing, key deletion and reuse,
other allocation failures, owner death, source lock/RCU discipline, generated
continuations, Linux workqueue drain, whole-call quiescence and retirement
remain open. Counts are diagnostic, not a product per-call charge. This extends
the existing publication/access trap; no compiler, kernel or verifier rule changes.
