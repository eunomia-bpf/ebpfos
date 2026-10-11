# A mutable binding can point away from a still-running payload

The preceding [HASH storage experiment](../migration-access-map-storage-reuse/README.md)
found that two replacements could change the fields read through an already
claimed map pointer. Its native entries used independent copies and therefore
could not observe that reuse. This asks a different question: separate the
current binding from payload storage, then compare reuse of a running entry's
slot with reuse after an entry returns. It changes the native storage model to
shared slots so the negative control can be compared too.

The binding is HASH key 0 with a four-byte slot number. Payload is an ARRAY of
three 24-byte records: offset, increment and active. Each publication really
updates the payload ARRAY and then the binding HASH with BPF_ANY. The admitted
entry reads the scalar binding once and looks up the selected ARRAY cell. It
retains that pointer across its hold, then reads its fields. No field is saved
before the hold. All map flags are zero; this is not another allocation-flags
experiment. `entry_slot` records the slot selected on entry; value three denotes
an absent initial binding. `publication_slot` records the written payload slot.

A parent reserves access 0→4, sets pending one, publishes slot 0 with increment
parent delta+2, updates the counter and returns. Closure changes access 4→5.
CPU 2 claims slot 0 active 1→0 and holds before reading either payload field.
CPU 1 reserves pending 1→2, writes slot 1 with delta+4 and changes binding 0→1.
A fresh entry completes slot 1, reducing pending 2→1; it returns before any reuse.
Copying refuses 16 because the old entry still owns access. CPU 1 reserves 1→2
and publishes delta+6 to slot 0, 1 or 2 according to policy, then rebinds key 0.
The held entry has not returned and copying again refuses 16.

After release, the old entry reads its retained slot 0. Reusing that slot makes
it observe delta+6; the other policies leave delta+2 there. It applies the read
increment and completes 2→1 without releasing access. Copying still refuses 16.
The last entry follows the current binding, claims its active record, applies
delta+6 and completes 1→0, releasing access 5→1. Copying succeeds, swaps the
counter and marker, publishes version two, and a final read succeeds.

| Second publication | Old increment, both guests | Accepted counter sum, per guest |
|---|---|---|
| Reuse claimed slot 0 | delta+6 | Four too high in all 16 trials |
| Reuse completed slot 1 | delta+2 | Correct in all 16 trials |
| Use distinct slot 2 | delta+2 | Correct in all 16 trials |

Trial zero starts counter 100, marker 1,000, parent +1 and accepted increments
+3, +5 and +7. After the first successor, counter is 106. Unsafe reuse makes
the old entry return 113 and the last return 120, although the accepted sum is
116. Both safe controls return 109 then 116. Final read with bias 14 returns
134 or 130 respectively. All markers stay 1,000, pending drains to zero, the
access reservation releases exactly once and there is no count underflow.
These accounting facts alone cannot distinguish the payload error.

Raw is `results/proto-migration-access-payload-slots-20261011-01/`.
Both first controllers exit zero; both first builds and extraction succeed.
Per guest there are 48 trials / 672 entries: 48 parents, 48 closures, 96 count
reservations, 48 hold releases, 144 completed continuations, 240 COPY attempts
(48 successful, 192 refusals) and 48 reads. All 144 source publications succeed;
each comprises two actual map updates. Ninety-six replace the binding while
slot 0 is held. Forty-eight group reservations/releases balance. Sixteen wrong
counter sums and changed old increments per guest are deliberate negative
controls, retained separately from unexpected errors (zero). Timeouts, recursion
misses and native claim-adapter errors are zero. Combined: 96 cases, 1,440
snapshots, 192 actor reports and 1,344 source entries. Extraction reconstructs
every snapshot/report cell and compares the native/JIT cells exactly, including
the bad policy. All nine CSVs are below 1 MB; the largest is 276,806 bytes.

The native Linux guest runs the same C field body with atomic state and direct
pointers into three shared C slots. Successful publications use actual libbpf
map updates, update the native slot's fields atomically, and publish the scalar
binding. The native claim adapter mirrors active zero to the snapshot ARRAY
before the hold; it never writes an entry copy back after return. Native reads
use shared C storage, not map lookup copies. Snapshot maps retain publication
and claim state; the entry reports record the actual late reads. This is an
explicit prototype memory arrangement, not generated Linux continuation code.
Publication finishes while the old entry is held, and only completed slot 1
is reused in the safe reuse policy; concurrent torn publication is unmeasured.

All 48 stock loads admit 442 BPF instructions / 2,297 queried JIT bytes / two
functions. Each processes 1,836 instructions, 111 total states and 149 peak
states at the unchanged 1,000,000 work limit. Complete level-two logs are
676,906 bytes within the inherited 16 MiB buffer. Queried translated/JIT sizes
and function lengths agree. Maps are state ARRAY 40×1, binding HASH 4×1,
payload ARRAY 24×3, hold ARRAY 32×1 and report ARRAY 176×2; all 34 BTF member
sizes/offsets match. Native creates the same binding and payload maps for
publication results and snapshots.

Clang 18.1.3 builds O2/g, BPF `-mcpu=v3`; C++ links the canonical static libbpf
archive in place. Stock bpf_loop supplies the diagnostic hold (32 batches of
up to four million visits, two-second reached-stage deadline). Archived
transport changes only its host archive deadline 240→600 seconds. QEMU 8.2.2
runs KVM with host CPU, four CPUs and 1,024 MiB. Both guests use
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
They report Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. The image contains project services; this fixture uses
ordinary TC, map, atomic and helper stock admission/JIT paths. Both kernel logs
contain no WARNING, BUG, Oops or TSC instability notice. No timing or product
kernel boot claim is made. Compressed primary raw remains; build/guest working
files are removed only after this analysis and CSVs are pushed.

Keeping payload storage separate allows repeated binding changes while a running
entry keeps its fields. Stable addresses alone do not exclude writes to those
fields. Reuse must follow the source's actual last use; an inactive claim flag
alone is insufficient because slot 0 becomes inactive before its fields are
read. The completed-slot reuse is explicit orchestration after return, not a
general free-list, generation or reclamation implementation. Allocation errors,
other simultaneous publications, cancellation, owner death, generated compiler
steps, kernel workqueue drain, whole-call quiescence and code retirement remain
open. The existing lesson is extended; no product or verifier rule changes.
