# A saved active flag can revive a completed claim

[Binding failure](../migration-access-binding-failure/README.md) measured payload
restoration before consumption and explicitly left concurrent consumption open.
This measures that window: an accepted entry finishes between the failed binding
update and restoration of its saved payload. It uses one returned parent's
continuation and two fixed ARRAY slots, without another held continuation.

The parent reserves access 0→4, publishes HASH key 0 → payload slot 0, increments
the counter and returns. Its accepted continuation stores offset zero, increment
parent delta+2 and active one; pending is one. Closing changes access 4→5.
CPU 2 enrollment saves those fields, reserves pending 1→2 and really writes
parent delta+4/active one to slot 0 or distinct slot 1. BPF_NOEXIST insertion of
HASH key 1 really returns -E2BIG (-7): capacity one is occupied by key 0. The
binding remains slot 0, and key 1 stays absent in every snapshot.

Late-restoration and distinct-preparation policies hold CPU 2 after this failure
and before cleanup. CPU 1 follows key 0, claims active 1→0 and completes its
field write. The overwritten slot supplies delta+4 in the bad policy; distinct
preparation leaves accepted delta+2. Completion reduces pending 2→1 and retains
access because the failed producer still owns that remaining contribution.
Copying refuses 16. Releasing CPU 2 lets the bad policy restore its saved whole
record through an actual ARRAY update. That writes accepted delta+2 and active
one over the now-completed active zero. Distinct preparation performs no restore.
Both then remove their own pending contribution 1→0 and release access 5→1.
When failed cleanup removes the last contribution it releases the group, just
as the last continuation does; otherwise it subtracts only its own contribution.

Copying swaps counter and marker and publishes layout version two. A second
entry then follows the unchanged key 0. The restored active one lets it claim
successfully again, use saved offset zero and add delta+2 to the migrated marker.
It subtracts pending zero to UINT64_MAX. It does not release access again.
Distinct preparation leaves active zero, so the repeated entry refuses 125 and
writes nothing. Slot 1 retains prepared bytes but is unbound and never claimed.

The restore-before-consumption control completes the same real failed insertion,
restoration and cleanup on CPU 2 before CPU 1 claims. Cleanup removes 2→1 without
releasing access. The accepted entry applies delta+2 and completes 1→0, releasing
5→1. Its next COPY succeeds; the later COPY refuses because version is already
two. Its repeated claim sees active zero and refuses 125. Every policy attempts
copying four times, with one successful migration and three refusals.

| Policy | First accepted increment | Repeated entry after copying, per guest |
|---|---|---|
| Restore after consumption | delta+4 | Claims again; marker changes and count underflows in all 16 trials |
| Restore before consumption | delta+2 | Refuses 125 in all 16 trials |
| Prepare distinct unbound slot | delta+2 | Refuses 125 in all 16 trials |

Trial zero starts counter 100, marker 1,000, parent +1, accepted +3 and prepared
+5. Late consumption returns counter 106. Restoration and last cleanup reopen
access; copying migrates that counter. The repeated entry returns marker 1,003,
leaves counter 106 and pending 18,446,744,073,709,551,615. Expected accepted
counter is 104. Controls leave counter 104, marker 1,000 and pending zero.
Final read with bias 14 returns 120 or 118. Group reservation/release totals
are one/one in all policies, including the bad policy.

Raw is `results/proto-migration-access-payload-rollback-20261011-01/`.
First builds, both first controllers and first extraction pass. Each guest
executes 48 cases / 528 entries: 48 parents, 48 closures, 48 failed enrollments,
48 hold releases, 96 CONTINUE attempts, 192 COPY attempts and 48 reads. There
are 48 successful parent publications, 48 actual failed binding publications
after successful payload preparation, 48 pending reservations/cleanups, 32
successful restores and 32 diagnostic hold stages. Sixty-four CONTINUE attempts
complete (32 in the bad cohort, 16 in each control); 32 repeated attempts refuse.
Forty-eight migrations and group reservations/releases balance. Each guest has
16 revived claims, changed accepted increments, wrong counter sums, changed
markers and count underflows, all deliberate negative controls. Timeouts,
recursion misses, adapter errors and unexpected helper/execution errors are zero.
Combined: 96 cases, 1,152 snapshots, 192 reports and 1,056 entries. Extraction
reconstructs every snapshot and actor report and compares every native/JIT cell,
including the exact underflow value and unbound prepared slot. All nine CSVs
are below 1 MB; the largest is 235,655 bytes.

Native runs the same C field body in a separate Linux guest with atomic state
and direct pointers to shared C slots. Actual libbpf map updates supply failure,
restoration and snapshot results and update corresponding native fields
atomically. The claim adapter records active zero before return; no detached
entry copy is written back. Compiled code uses actual ARRAY pointers. The
consumer finishes before the producer resumes restoration, so there is no torn
copy race here: the stale active store alone reverses its completed claim.
This is prototype input, not generated Linux continuation code or a general
source lowering. Diagnostic holds use stock bpf_loop; no interpreter, custom
verifier/JIT, budget increase or bytecode rewriting is used.

All 48 stock loads admit 491 BPF instructions / 2,567 queried JIT bytes / two
functions. Each processes 1,591 instructions, 115 total states and 172 peak
states at unchanged work limit 1,000,000. Complete level-two logs are 673,675
bytes within the inherited 16 MiB buffer; queried translated/JIT lengths agree.
Maps are state ARRAY 40×1, binding HASH 4×1, payload ARRAY 24×2, hold ARRAY 32×1
and report ARRAY 192×2, flags zero. All 36 BTF member sizes/offsets agree. Native
uses matching binding/payload maps for real update results and snapshots.

Clang 18.1.3 builds O2/g with BPF `-mcpu=v3`; C++ links canonical static libbpf
in place. The diagnostic hold uses 32 batches of up to four million visits,
with a two-second reached-stage deadline. Archived transport changes only its
host archive deadline 240→600 seconds. QEMU 8.2.2 uses KVM, host CPU, four CPUs
and 1,024 MiB. Both guests read
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
They report Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. The image contains project services; this uses ordinary
stock TC/map/atomic/helper admission and JIT paths. Neither kernel log reports
WARNING, BUG, Oops or TSC instability. No timing or product-kernel boot claim
is made. Compressed primary raw remains; working files are removed after push.

Restoration of saved bytes is itself a mutation of shared claim state. It can
undo completion metadata while leaving the completed update in place. A correct
failed count cleanup cannot repair that resurrection. Restoring before any
consumption and using an unbound preparation slot work in this finite schedule;
neither implements general exclusion, reclamation or rollback ownership. Merely
keeping the new active zero would prevent the repeat but would still leave the
first wrong increment; that alternative was not executed here. Partial writes,
other simultaneous producers, cancellation, owner death, generated steps,
workqueue drain, whole-call quiescence and code retirement remain open. The
existing storage lesson is extended; no product, kernel or verifier rule changes.
