# A failed count acquisition still leaves payload ownership to release

The preceding [preparation claim](../migration-access-preparation-claim/README.md)
measured ownership before mutation, followed by successful count reservation and
failed binding publication. Its failed count-comparison branch was unmeasured.
The earlier [reservation refusal](../migration-access-reservation-refusal-cleanup/README.md)
measured subtracting a contribution never acquired; it did not hold payload
ownership. This measures that separate resource with two policies.

The parent acquires access 0→4, publishes key 0 → payload slot 0 (increment
parent delta+2, active one), updates the counter and returns. Closure changes
access 4→5. CPU 2 sees pending one, claims slot 0 active 1→2, saves its fields,
and holds before count comparison. No prepared fields have been written.
CPU 1 runs another producer: it reserves pending 1→2 and really publishes
slot 1 (delta+4, active one) through binding key 1. Binding key 0 still names
slot 0. A held-stage consumer of slot 0 refuses on active two; copying refuses
while access is held. CPU 2 resumes and its actual comparison expecting one
observes two, returning 11. It acquired no count contribution, publishes nothing
and performs no count subtraction under either policy.

| Failed producer cleanup | Original continuation | Final pending/access | Copy |
|---|---|---|---|
| Release payload active 2→1 | Applies original delta+2 | Zero/inactive | Succeeds |
| Keep payload active two | Refuses, remains accepted | One/held | Refuses |

All release comparisons observe two. After release, the original consumer
completes pending 2→1, and the competitor completes 1→0/release 5→1. Copying swaps
counter/marker and publishes layout version two. Both repeated consumers refuse.
Without release, only the competitor completes (pending 2→1); the original
continues refusing active two. Its count is real accepted work, stranded by
unreleased ownership. Copy and read return 16, version stays five, and the
counter lacks the original increment. Neither policy changes payload increments,
revives completed work, changes the marker or underflows the count.

Trial zero starts counter 100, marker 1,000, parent +1, original +3 and competitor
+5. Releasing the claim gives counter 109/read 123 and a completed copy. Keeping
it gives counter 106/read refusal 16 and pending one. Across sixteen trials the
missing accepted increments are 3, 5, 7 or 9. The CSV preserves the incorrect
policy's observations rather than treating matching native/JIT output as safety.

Raw: `results/proto-migration-access-claim-reservation-failure-20261011-01/`.
Each guest executes 32 cases / 448 source entries: 32 parents, 32 closures,
64 producers (32 successful count reservations, 32 refused), 32 hold releases,
160 consumer attempts, 96 copy attempts and 32 reads. There are 64 successful
publications, 32 payload claims, 16 payload releases, 48 completed consumers,
112 refused consumers, 16 completed copies and 80 refused copies. Thirty-two
access acquisitions and sixteen releases leave sixteen deliberately blocked
access groups. Timeouts, recursion misses, native adapter errors and unexpected
execution/helper errors are zero. Combined: 64 cases / 960 snapshots / 128
reports / 896 entries. Extraction independently reconstructs every state and
report and checks every native/JIT cell. Nine CSVs are each below 1 MB; the
largest is 211,944 bytes.

First builds and both first guest controllers pass. Initial extraction passed
state/report comparisons but asserted the inherited BTF member total 39 instead
of 41 after adding two release observations. `initial-extract.py.gz` and
`initial-extraction.log.gz` preserve that failed extraction. Correcting only
that total passes on the same raw execution; no measured C body, object or guest
was changed or rerun to produce the corrected extract.

Native Linux runs the same C body in a separate guest with atomic state and
pointers into shared C payload slots. Real libbpf map publications and mirrored
phase changes supply snapshot state; no detached entry copy is used. Compiled
code operates on actual ARRAY value pointers. Key 0 and key 1 remain distinct.
The competitor reads the original fields while its owner is paused and leaves
that slot untouched. This finite schedule does not license arbitrary concurrent
access to another producer's claimed record.

All 32 ordinary stock loads admit 611 BPF instructions / 3,208 queried JIT bytes /
two functions, processing 2,973 instructions, 200 total states and 258 peak states
at unchanged work limit 1,000,000. Full level-two logs are 1,389,395 bytes within
the inherited 16 MiB buffer. Queried translated/JIT lengths agree. Maps: state
ARRAY 40×1, binding HASH 4×2, payload ARRAY 24×2, hold ARRAY 32×1, report ARRAY
232×2; all flags zero. All 41 BTF member sizes/offsets agree.

Clang 18.1.3 builds O2/g (`-mcpu=v3` for BPF); C++ links canonical libbpf in place.
QEMU 8.2.2 runs KVM/host CPU/four CPUs/1,024 MiB using
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Both guests report Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0/ld 2.42. The image includes project services; these are ordinary stock
TC/map/atomic/helper verification and JIT paths. No WARNING, BUG or Oops occurs.
The compiled guest logs TSC instability; no timing claim is made. Stock bpf_loop
holds the diagnostic entry; the archived transport changes only its host archive
deadline 240→600 seconds. Compressed primary raw remains after push; only working
files are removed.

Count reservation failure does not remove an earlier payload claim. Cleanup must
release resources actually acquired and leave accepted-work counts alone here.
Successful publication handoff, restoration failure, cancellation, other producer
schedules, owner death, generated Linux steps and general drain/retirement remain
open. The existing ownership/storage lesson is extended; no product or kernel
code, verifier semantics, budgets or architectural rules change.
