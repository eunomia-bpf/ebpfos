# Failure cleanup checked the state from before publication ownership

The [publication-ownership prototype](../migration-access-publication-success/README.md)
measured cancellation-first and publication-first success, leaving failure
after the publication claim open. Earlier
[count rollback](../migration-access-failure-rollback/README.md) and
[cancellation cleanup](../migration-access-publication-cancel/README.md)
measured failure without that state transition. Here every producer successfully
claims publication ownership before its real map insertion fails. The question
is whether cleanup can still use the old cancellable state.

The parent takes one reservation (version 0→4), publishes key 0, increments the
counter and returns. Closing admission changes 4→5; initial copying rejects 16.
CPU 2 reserves a pending contribution 1→2 and claims submission ownership 1→2
before holding. Ownership zero means no submission, one permits cancellation,
and two belongs to the publisher. CPU 1's cancellation comparison 1→0 receives
two and rejects 125 under every policy, changing neither ownership nor pending.

In the two completion-first policies, CPU 1 claims key 0, updates the counter
and subtracts pending 2→1. Group access remains held for the submission. Key 0
becomes inactive but stays in the capacity-one HASH map; copying while the
producer is held rejects 16. CPU 2 resumes and real key 1 publication returns
-E2BIG=-7. Comparing old submission state 1→0 receives two. Cleanup skips the
subtraction and leaves submission ownership two, pending one, group ownership
one and version five, even though key 1 is absent and key 0 has finished.
Comparing the publisher-owned state 2→0 receives two and succeeds. Cleanup then
subtracts current pending 1→0 and releases access 5→1. Copying succeeds and the
new-layout read preserves the successful updates.

The control fails before key 0 completes. Its cleanup claims state 2→0 and
subtracts pending 2→1, retaining access for key 0. The later key 0 completion
subtracts 1→0 and releases access; copying and reading again succeed. This
executes the same ownership cleanup with another count and completion order.

| Policy | Cleanup comparison / pending subtraction | After all stored work finishes | Copy / read |
|---|---|---|---|
| Old cancellable state after completion | Expects 1, receives 2; no subtraction | Submission 2, pending 1, access held | Reject 16 |
| Publisher-owned state after completion | Expects 2, receives 2; 1→0 | Submission 0, pending 0, access released | Correct |
| Publisher-owned state before completion | Expects 2, receives 2; 2→1 | Key 0 then completes 1→0 and releases | Correct |

All sixteen cases per policy per guest follow these transitions. Trial zero
starts at counter 100, marker 1,000, parent +1, stored key 0 +3 and attempted
key 1 +5. Every policy preserves counter 104 and marker 1,000; +5 never runs.
Correct cleanup permits the migrated read 118 with bias 14. Old-state cleanup
keeps the correct fields in the old layout but returns 16 because version five
still retains access. Both post-cleanup copy attempts and the read reject.
These are finite refusal observations, not an infinite-hang claim. Key 0 remains
present and inactive; key 1 remains absent. No marker changes, missing published
updates or pending-count underflows occur. Each trial takes one reservation;
old-state cleanup retains it, while each correct cleanup releases it once.

Only attempt: `results/proto-migration-access-publication-claim-failure-20261011-01/`.
Each guest executes 48 trials / 576 entries: 48 parents, 48 closures, 48 held
failed publications, 48 cancellation refusals, 48 hold releases, 48 successful
stored-continuation completions, 48 missing-record refusals, 192 copy attempts
(32 migrations, 160 refusals) and 48 reads (sixteen refuse). All 48 first
publications succeed; all 48 second publications fail. Each guest observes 48
successful publication claims, 32 successful cleanup claims, sixteen rejected
cleanup claims, 48 reservations, 32 releases and sixteen retained reservations.
Native/JIT match 96 cases, 1,344 snapshots and 192 actor reports. The extractor
reconstructs every record, ownership state, count, field and return. First
builds, both guests and first extraction pass; timeouts, recursion misses and
unexpected errors are zero. Positive source return 7 reports real map error
-7; source refusals remain distinct from TC return zero and test syscall success.

Compiled maps hold 48-byte state, one 24-byte HASH record, 32-byte hold control
and two 184-byte reports. Queried properties and all 36 BTF fields/offsets agree.
Native executes the same C body with ordinary state and an actual kernel HASH
map. Its publication adapter calls libbpf's kernel map API and returns the
real errno. Its continuation adapter reflects the native active-record store
back into key 0; those adapter writes are not source publications. Each native
invocation has its own record snapshot. Key 0 is never deleted to simulate
capacity: its occupied slot causes actual failure whether active or inactive.
Cancellation is an explicit fixture operation, not cancellation of the map
helper or a Linux workqueue item. The inherited bounded diagnostic hold uses
stock bpf_loop without truncating source work.

All 48 stock loads admit 518 BPF instructions / 2747 JIT bytes /
2 functions. Verification processes 1699 instructions,
123 total and 170 peak states at unchanged 1,000,000 work limit.
Complete level-two logs are 704549 bytes each within the inherited 16 MiB
logger. Saved translated/JIT bytes and function lengths match queried sizes.
Clang 18.1.3 builds native x86 and BPF `-mcpu=v3` at O2; C++ links the canonical
static libbpf archive in place. Archived [transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py)
changes only its host archive deadline 240→600 seconds as in the earlier
transport retry, without changing verifier or hold limits.

The image is read in place from
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this uses ordinary TC/map/atomic/helper
verifier and JIT paths. Both boots report unstable tracing clocks and switch
to the global clock; notices remain in kernel logs and `boot-notices.json.gz`.
Neither reports WARNING, BUG or Oops. No timing or product-kernel boot claim.
Compressed sources, IR, objects, machine bytes and all logs remain retained.

The publication claim transfers cleanup responsibility to the publisher-owned
state. Cleanup must discharge that state and subtract its own current-count
contribution, preserving other completions. Only these finite schedules and
capacity failures are measured. Other allocation failures, retries, simultaneous
submissions, group/ownership-word reuse, owner death, source lock/RCU discipline,
generated continuations, real workqueue drain, whole-call quiescence and code
retirement remain open. Counts are diagnostics, not a product per-call charge.
No compiler, kernel or verifier rule changes.
