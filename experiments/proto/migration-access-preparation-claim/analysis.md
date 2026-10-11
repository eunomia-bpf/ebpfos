# A refused late claim prevents replay but leaves the first wrong update

[Payload rollback](../migration-access-payload-rollback/README.md) measured
restoration of saved active one after another entry had claimed and completed.
That restored a completed claim and allowed another update after layout copying.
This asks whether ownership acquired before the payload mutation excludes that
consumption. The comparison acquires ownership late and refuses restoration if
its claim loses; it measures both replay avoidance and preservation of the
accepted increment. This is distinct from submission ownership during cancellation:
the atomic word here belongs to the payload that the consumer actually claims.

The parent reserves access 0→4, publishes HASH key 0 → ARRAY slot 0 with increment
parent delta+2/active one, increments the counter and returns. Closing changes
access 4→5. CPU 2 enrollment sees pending one and reserves 1→2. In the early
policy it first claims the bound payload active 1→2; every comparison observes
one. It reads/saves the protected offset and increment and retains the previous
active one justified by that successful comparison. Preparation writes delta+4
with active two, keeping the record unavailable to consumers. The late policy
writes the bound payload with delta+4/active one without this prior claim. The
distinct policy writes those fields into unbound slot 1 instead.

All policies then really attempt BPF_NOEXIST insertion of key 1 into the binding
HASH (capacity one, occupied key 0). All 48 attempts per guest fail -E2BIG (-7).
Key 0 stays bound to slot 0 and key 1 stays absent in every snapshot. CPU 2 holds
after the actual failure and before cleanup; CPU 1 tries the current continuation.
Its active 1→0 comparison observes two in all early-claim cases and refuses 125,
without reading the prepared increment or changing count/state. Late preparation
lets it claim and apply delta+4; distinct preparation lets it apply accepted
delta+2. Both complete pending 2→1 without releasing access. Copying refuses 16
under every policy while CPU 2 retains its contribution.

On release, the early owner restores saved delta+2/active one through an actual
ARRAY update, removes its own contribution 2→1 and retains access. The late
producer attempts active 1→2 now, observes zero in every trial, records refusal
and performs no restoration. It removes its contribution 1→0 and releases
access 5→1. Distinct preparation needs no claim/restore and performs the same
last-contribution cleanup. No cleanup restores a saved pending count.

The next continuation attempt in early cases claims restored active one,
applies accepted delta+2 and completes pending 1→0/release 5→1. Late and distinct
cases refuse because their accepted entry already completed (active zero).
Copying now succeeds under all policies, swaps fields and publishes version two.
All final repeated claims refuse 125, without writes, count subtraction or
another release. The late policy thus avoids the preceding experiment's revived
claim, changed marker and underflow, yet retains the first wrong counter update.

| Payload policy | During preparation | After cleanup | Accepted sum, per guest |
|---|---|---|---|
| Claim before write | Refuses on active two | Applies original delta+2 | Correct in all 16 |
| Claim after consumption | Applies prepared delta+4 | Refuses on active zero | Two too high in all 16 |
| Prepare distinct slot | Applies original delta+2 | Refuses on active zero | Correct in all 16 |

Trial zero starts counter 100, marker 1,000, parent +1, accepted +3 and prepared
+5. Early consumption refuses 125; after cleanup it returns counter 104. Late
consumption returns 106; its later claim observes zero and restoration is skipped.
Distinct preparation returns 104 during the hold. Final reads with bias 14 return
118, 120 and 118 respectively. Every marker stays 1,000, version is two, pending
zero and group access inactive. Bound slot 0 is inactive in all final snapshots;
late cases retain prepared delta+4, while distinct slot 1 retains an unbound
active prepared record. These bytes and refused operations remain in the CSVs.

Raw is `results/proto-migration-access-preparation-claim-20261011-01/`.
First builds, both first controllers and first extraction pass. Each guest
executes 48 cases / 576 entries: 48 parents, 48 closures, 48 failed enrollments,
48 hold releases, 144 continuation attempts, 192 COPY attempts and 48 reads.
There are 48 successful parent publications, 48 failed binding publications after
successful payload writes, 48 pending reservations/cleanups, 32 payload claim
attempts (16 early successes, 16 late refusals), 16 successful restores and 48
hold stages. Forty-eight continuations complete and 96 attempts refuse. Forty-eight
migrations and group reservations/releases balance. Sixteen changed accepted
increments and wrong sums per guest are deliberate negative controls. Revived
claims, changed markers, count underflows, timeouts, recursion misses, native
adapter errors and unexpected helper/execution errors are zero. Combined: 96
cases, 1,248 snapshots, 192 reports and 1,152 entries. Extraction reconstructs
every snapshot and report cell and checks all native/JIT cells exactly. All nine
CSVs are below 1 MB; the largest is 261,074 bytes.

Native runs the same C field body in a separate Linux guest with atomic state
and direct pointers into shared C slots. Actual libbpf updates supply preparation,
binding failure and restoration results and snapshot state. The native claim
adapter mirrors the actual atomic phase changes; no detached record copy is
written back. Compiled code uses actual ARRAY pointers. The held-stage consumer
finishes before restoration/cleanup resumes. These are explicitly written
prototype steps and a finite schedule, not generated Linux continuation code.
Active two is a source synchronization phase; verifier semantics are unchanged.

All 48 stock loads admit 538 BPF instructions / 2,836 queried JIT bytes / two
functions. Each verification processes 1,745 instructions, 118 total states and
172 peak states at unchanged work limit 1,000,000. Complete level-two logs are
734,805 bytes within the inherited 16 MiB buffer; queried translated/JIT lengths
agree. Maps are state ARRAY 40×1, binding HASH 4×1, payload ARRAY 24×2, hold ARRAY
32×1 and report ARRAY 216×2, flags zero. All 39 BTF member sizes/offsets match.
Native uses matching binding/payload maps for real update results and snapshots.

Clang 18.1.3 builds O2/g with BPF `-mcpu=v3`; C++ links canonical static libbpf
in place. Stock bpf_loop supplies the diagnostic hold (32 batches of up to four
million visits, two-second reached-stage deadline). Archived transport changes
only its host archive deadline 240→600 seconds. QEMU 8.2.2 uses KVM, host CPU,
four CPUs and 1,024 MiB. Both guests read
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
They report Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. The image contains project services; this uses ordinary
stock TC/map/atomic/helper admission and JIT paths. Neither kernel log reports
WARNING, BUG, Oops or TSC instability. No timing or product-kernel boot claim
is made. Compressed primary raw remains; working files are removed after push.

A failed late claim can preserve completion metadata without preserving the
accepted update. Exclusion before this reachable payload mutation preserves
both in the measured schedule. Separate preparation avoids that mutation here.
The early-claim control does not establish successful-publication handoff,
reservation failures while payload ownership is held, restoration failures,
arbitrary producers, cancellation, owner death, source lock/RCU discipline,
generated steps, workqueue drain, whole-call quiescence or code retirement.
The existing storage lesson is extended; no product, kernel or verifier rule
changes.
