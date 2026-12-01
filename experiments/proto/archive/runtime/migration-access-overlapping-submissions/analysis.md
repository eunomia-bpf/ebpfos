# One completion removed another submission's cleanup ownership

The [previous failure prototype](../migration-access-publication-claim-failure/README.md)
measured the cleanup state after a publication claim, leaving simultaneous
submissions open. The [sibling prototype](../migration-access-siblings/README.md)
started with both records already published; the
[record-reuse prototype](../migration-access-reuse/README.md) measured a delayed
old claim against a reused record. This test instead has two overlapping source
submission entries sharing one group's pending count. One publishes and
completes while the other is held before its real publication fails.

The parent takes one reservation (version 0→4), publishes key 0, increments the
counter and returns. Admission closes 4→5; initial copying rejects 16. CPU 2
reserves the first submission's pending contribution 1→2, sets its ownership
one and claims 1→2, then holds before key 1 insertion. Ownership zero means no
submission; two belongs to a publisher. CPU 1 reserves another contribution
2→3, sets and claims its ownership word, and successfully inserts key 2. Both
submission entries have successfully claimed publication, but the shared-word
policies have assigned them the same storage. The separate-word policy uses
one word for key 1 and another for key 2; queried source reports record that
selection.

In completion-first cases, CPU 1 runs key 2: it increments the counter, clears
its ownership 2→0 and subtracts pending 3→2. It then runs key 0, increments the
counter and subtracts 2→1. Access remains held for the outstanding submission;
copying while CPU 2 is held rejects 16. Both stored records remain in the
capacity-two HASH map, now inactive. CPU 2 resumes; key 1 insertion really fails
-E2BIG=-7 because both map slots are occupied.

With a shared word, key 2's completion already cleared key 1's cleanup word.
The held producer's cleanup comparison expects two, receives zero and refuses
to subtract its failed contribution. Pending remains one and group access stays
held, although neither stored continuation is active and key 1 is absent.
Both ownership words are zero: zero submission ownership does not establish
that every pending contribution was removed. With separate words, key 2 clears
only its own word. Key 1's cleanup receives two from its word, clears it,
subtracts pending 1→0 and releases access 5→1. Copying/read then succeed.

The control also overlaps both submissions and uses the shared word, but
resumes the held producer before key 2 or key 0 completes. Publication still
fails because both records occupy the map. Cleanup receives two, clears the
shared word and subtracts pending 3→2, retaining access. Key 2 later updates
the counter and receives zero when attempting to clear ownership, but its
record is active and its work still counted; completion subtracts 2→1. Key 0
then completes 1→0 and releases access. This finite order preserves accounting;
it does not establish that shared ownership distinguishes the contributions.

| Policy | Held producer's failure cleanup | Final pending / group access | Fields and copying |
|---|---|---|---|
| Shared word, other completion first | Expects 2, receives 0; no subtraction | 1 / held | Fields correct; copy/read reject 16 |
| Separate words, other completion first | Own word 2→0; pending 1→0 | 0 / released | Fields correct; copy/read succeed |
| Shared word, failure cleanup first | Shared word 2→0; pending 3→2; stored work then finishes | 0 / released | Fields correct; copy/read succeed |

All sixteen trials per policy per guest follow these transitions. Trial zero
starts at counter 100, marker 1,000, parent +1, key 0 +3, failed key 1 +5 and
successful key 2 +7. All finish with counter 111 and marker 1,000; the failed +5
never runs. Key 2 returns 108 and key 0 returns 111. Correct cleanup permits the
migrated read 125 with bias 14. The shared-word case keeps the correct fields
in the old layout but returns 16 because version five retains access. Its one
post-cleanup copying attempt and read refusal are finite observations, not an
infinite-hang claim. All ownership words and stored active flags end at zero;
key 1 stays absent, keys 0 and 2 remain present. No published update is lost.

Only attempt: `results/proto-migration-access-overlapping-submissions-20261011-01/`.
Each guest executes 48 trials / 576 entries: 48 parents, 48 closures, 96
submission entries, 48 hold releases, 144 continuation attempts (96 complete,
48 missing-record refusals), 144 copy attempts (32 migrations, 112 refusals)
and 48 reads (sixteen refuse). All 48 parent and 48 key 2 publications succeed;
all 48 held key 1 publications fail. Each guest observes 96 publication claims,
32 successful failed-publication cleanup claims, sixteen cleanup refusals,
48 reservations, 32 releases and sixteen retained reservations. Native/JIT
match 96 cases, 1,440 snapshots and 192 actor reports. The extractor reconstructs
every record, word selection, count, field and return. First builds, guests and
first extraction pass; timeouts, recursion misses and unexpected errors are
zero. Positive source return 7 reports real map error -7; source refusals
remain distinct from TC return zero and test syscall success.

Compiled maps hold 56-byte state, two 24-byte HASH records, 32-byte hold control
and two 192-byte reports. Queried properties and all 38 BTF fields/offsets agree.
Native runs the same C body with ordinary state and a real kernel HASH map.
Its publication adapter returns libbpf's actual kernel errno; its continuation
adapter reflects native active-record stores into the map. Adapter writes are
not source publications. Each invocation has its own record snapshot. Neither
guest deletes occupied records or supplies a synthetic failure. Work and
ownership-slot selection are explicit fixture inputs, not generated Linux
workqueue items. The inherited bounded diagnostic hold uses stock bpf_loop
without truncating source work.

All 48 stock loads admit 485 BPF instructions / 2524 JIT bytes /
2 functions. Verification processes 3218 instructions,
193 total and 254 peak states at unchanged 1,000,000 work limit.
Complete level-two logs are 1278426 bytes each within the inherited 16 MiB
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

A completion must clear only its own submission's ownership, preserving cleanup
for overlapping producers. Separate words preserve these measured schedules.
General simultaneous claim contention, cancellation of multiple submissions,
ownership-word/group reuse, retries, other allocation failures, owner death,
source lock/RCU discipline, generated continuations, real workqueue drain,
whole-call quiescence and code retirement remain open. Counts are diagnostics,
not a product per-call charge. No compiler, kernel or verifier rule changes.

The first publication scope check stopped before staging after a concurrent edit to another workstream’s TODO row. Once that edit was committed, the publication was rebuilt against the current TODO, preserving it and changing only PX2’s row. The measurements and execution attempts are unchanged. Raw scope/preparation records and the concurrent diff are retained alongside the guest evidence.
