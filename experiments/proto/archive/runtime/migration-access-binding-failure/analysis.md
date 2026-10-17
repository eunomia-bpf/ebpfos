# Count cleanup does not undo an earlier payload write

[Separate payload slots](../migration-access-payload-slots/README.md) measured
successful repeated publication and reuse after completion. This asks about the
failure between two actual updates: payload preparation succeeds, then binding
publication fails. The payload being overwritten is accepted and still pending,
not the old claimed slot from the previous prototype. No allocation-flag question
or successful-publication control is repeated.

A parent reserves access 0→4, sets pending one, publishes slot 0 with increment
parent delta+2, updates the counter and returns. Closure changes access 4→5.
CPU 2 claims slot 0 active 1→0 and holds before its field reads. CPU 1 reserves
pending 1→2, writes slot 1 with delta+4 and changes the current HASH key 0 binding
to slot 1. This accepted continuation remains active and has not run.

The next enrollment reserves 2→3 and saves the current payload. It actually
writes delta+6 and active one into slot 1 (first two policies) or distinct slot 2
(third policy) using an ARRAY BPF_ANY update. It then tries BPF_NOEXIST insertion
of HASH key 1. The HASH has capacity one and existing key 0; all 48 attempts per
guest really return -E2BIG (-7). No error is injected. Key 0 continues to select
slot 1 and key 1 remains absent in every snapshot. Publication reports success
zero; the source returns positive seven and subtracts its own contribution 3→2.
The restoration policy first writes the saved slot 1 payload back through an
actual ARRAY update; every restoration returns zero. Other policies leave the
prepared bytes in place. The failure schedule is the same under all policies.

A fresh entry follows key 0 to the accepted slot 1. Leaving the overwritten
payload makes it claim and apply delta+6 rather than its accepted delta+4.
Restoration and distinct preparation retain delta+4. Completion reduces pending
2→1 without releasing access. Copying still refuses 16. Releasing the held old
entry lets it apply its unchanged delta+2, complete 1→0 and release access 5→1.
Copying swaps counter and marker, publishes version two, and a final read succeeds.

| Failure cleanup | Bound continuation increment | Accepted sum, per guest |
|---|---|---|
| Leave overwritten slot 1 | delta+6 | Two too high in all 16 trials |
| Restore saved slot 1 | delta+4 | Correct in all 16 trials |
| Prepare distinct slot 2 | delta+4 | Correct in all 16 trials |

Trial zero starts counter 100, marker 1,000, parent +1 and accepted increments
+3 and +5. The failed submission prepares +7. Leaving it changes the bound
entry's return to 108 and the held old entry's return to 111; accepted sum is
109. Both controls return 106 then 109. Final read with bias 14 returns 125 or
123. Every policy leaves marker 1,000, version two, pending zero and access
inactive. There is no count underflow or extra release. Distinct slot 2 retains
prepared +7/active one but has no binding and is never claimed; it contributes
no accepted work. Its bytes are retained in the extract, not hidden as cleanup.

Raw is `results/proto-migration-access-binding-failure-20261011-01/`.
First builds and both first controllers pass; first extraction passes. Each
guest executes 48 cases / 624 entries: 48 parents, 48 closures, 96 enrollments,
48 hold releases, 96 completed continuations, 240 COPY attempts (48 successes,
192 refusals) and 48 reads. There are 96 successful source publications and
48 failed binding publications after successful payload writes, 96 pending
reservations, 48 failed contributions removed, 16 successful restorations and
48 balanced group reservations/releases. Sixteen changed bound increments and
wrong sums per guest are deliberate negative controls; timeouts, recursion
misses, adapter errors and unexpected helper/execution errors are zero.
Combined: 96 cases, 1,344 snapshots, 192 reports and 1,248 entries. Extraction
reconstructs every state and report cell, including the absent key and unused
prepared slot, and compares every native/JIT cell exactly. All nine CSVs are
below 1 MB; the largest is 273,052 bytes.

The separate native Linux guest executes the same C field body with atomic
state and direct pointers into shared C payload slots. Actual libbpf map updates
supply publication/restoration results and snapshots. Successful payload writes
also update shared C fields atomically. The claim adapter mirrors active zero
before the hold; entry reports observe actual shared-slot reads. No detached
entry copy is used. This explicit memory arrangement and schedule are prototype
input, not an automatic Linux lowering. Failure cleanup finishes before the
accepted slot 1 entry begins; restoration under concurrent claim/use is open.

All 48 stock loads admit 473 BPF instructions, 2,462 queried JIT bytes and two
functions. Verification processes 1,891 instructions, 112 total states and 149
peak states at the unchanged 1,000,000 work limit. Complete level-two logs are
692,130 bytes within the inherited 16 MiB buffer. Queried translated/JIT lengths
agree. Maps are state ARRAY 40×1, binding HASH 4×1, payload ARRAY 24×3, hold ARRAY
32×1 and report ARRAY 192×2, flags zero. All 36 BTF member sizes/offsets match.
Native uses matching binding/payload maps for actual update results and snapshots.

Clang 18.1.3 builds O2/g with BPF `-mcpu=v3`; C++ links canonical static libbpf
in place. Stock bpf_loop supplies the diagnostic hold (32 batches of up to four
million visits, two-second reached-stage deadline). Archived transport changes
only its host archive deadline 240→600 seconds. QEMU 8.2.2 uses KVM, host CPU,
four CPUs and 1,024 MiB. Both guests read
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
They report Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. This image contains project services; the fixture uses
ordinary stock TC/map/atomic/helper verification and JIT paths. Neither guest
reports WARNING, BUG or Oops. The compiled guest reports TSC instability from
inter-CPU skew; native does not. No timing or product-kernel boot claim is made.
Compressed primary raw remains; working files are removed only after publication.

Separate binding/payload storage does not make their two updates atomic.
Correct rollback must preserve earlier accepted work as well as remove the
failed count contribution. Restoring the saved record works in this ordered
fixture; doing so while another entry changes that record could lose its
changes. Distinct preparation avoids this overwrite here but leaves preparation
cleanup and later slot reuse open. General concurrent publication, restoration
ownership, cancellation, owner death, generated steps, source workqueue drain,
whole-call quiescence and code retirement remain open. The existing storage
lesson is extended; no product, kernel or verifier rule changes.
