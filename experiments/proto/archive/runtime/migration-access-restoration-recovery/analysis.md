# Later recovery needs the original payload fields

[Restoration failure](../migration-access-restoration-failure/README.md) left
accepted work blocked when the producer retained its claim after rollback failed;
its saved fields were local and disappeared at return. This measures later
recovery with retained inputs. Earlier migration undo experiments measured a
saved counter's validity and exclusive undo; this instead restores continuation
fields after real publication/rollback helper failures, without removing the
accepted continuation's pending contribution.

The parent acquires access 0→4, publishes binding key 0 → payload slot 0
(increment parent delta+2, active one), updates the counter and returns. Closing
changes access 4→5. CPU 2 claims payload active 1→2, reserves pending 1→2 and
saves the original offset/increment, then valid one, in three shared words.
It prepares delta+4/active two in the bound slot and really fails BPF_NOEXIST
insertion into the full binding HASH (-E2BIG). After a diagnostic hold, rollback
BPF_NOEXIST on the existing ARRAY slot really fails -EEXIST. The producer removes
only its failed contribution 2→1, retains active two and returns 17. Held and
post-return consumers refuse; copying refuses. The journal survives that return.

CPU 1 recovery atomically claims active 2→3. The two policies use either the
current prepared offset/increment or the retained original journal values.
Both perform actual successful BPF_ANY restoration with active three, clear
journal validity before release, and release active 3→1. Neither changes the
pending count, publishes new work or releases group access. The existing
continuation subsequently claims active 1→0, applies its restored increment,
completes pending 1→0 and releases access 5→1. Copying swaps fields and publishes
layout version two. A second recovery before consumption observes active one
and refuses; one after copying observes zero and refuses. Repeated consumption
also refuses. Recovery does not restore completion state after accepted work runs.

| Recovery inputs | Applied increment | Final counter versus accepted sum |
|---|---|---|
| Current prepared payload | Parent delta+4 | Two high in all 16 per guest |
| Retained original fields | Parent delta+2 | Correct in all 16 per guest |

Trial zero starts counter 100, marker 1,000, parent +1 and accepted +3. Preparation
changes the payload to +5. Both producers return 17 with pending one, active two
and journal +3/valid one. Current-field recovery restores +5 and gives final
counter 106/read 120. Saved-field recovery restores +3 and gives 104/read 118.
Every final marker remains 1,000, pending is zero, layout version two, payload
inactive and journal invalid. Balanced counts and successful stores cannot
distinguish the bad recovery inputs. The journal is present under both policies;
the negative control deliberately ignores its original values.

Raw: `results/proto-migration-access-restoration-recovery-20261011-01/`.
First builds, both first controllers and first extraction pass. Each guest runs
32 cases / 512 source entries: 32 parents, 32 closures, 32 failed producers,
32 hold releases, 128 consumer attempts, 96 recovery attempts, 128 copy attempts
and 32 reads. There are 32 actual failed publications, 32 actual initial
restoration failures, 32 successful recovery restorations and 64 refused
repeated recoveries. Thirty-two continuations complete, 96 refuse; 32 copies
succeed, 96 refuse. Access acquisitions/releases balance at 32; recovery changes
no pending counts. Timeouts, recursion misses, native adapter errors, count
underflows, revived claims, marker changes and unexpected execution/helper
errors are zero. Combined: 64 cases / 1,088 snapshots / 128 reports / 1,024 entries.
Extraction independently reconstructs every state/report and compares every
native/JIT cell, including the wrong sums. Nine CSVs are below 1 MB each;
largest 241,933 bytes.

The journal is three words in the shared state, extending its ARRAY value from
40 to 64 bytes. Native runs the same C field body in separate Linux with direct
atomic shared state and shared C payload slots; the state outlives the producer
thread. Actual libbpf publications/restorations supply helper statuses and slot
snapshots. Compiled code uses real ARRAY pointers, with journal stores directly
in the state map. No detached per-entry copy or injected helper error is used.
The initial -17 is a controlled wrong-flag refusal, not allocator/OOM evidence.
These are explicit prototype steps and a finite schedule, not generated Linux code.

All 32 ordinary stock loads admit 607 BPF instructions / 3,260 queried JIT bytes /
two functions. Each verification processes 1,935 instructions, 119 total states
and 170 peak states at unchanged work limit 1,000,000. Complete level-two logs
are 572,127 bytes within the inherited 16 MiB buffer. Queried translated/JIT
lengths agree. Maps: state ARRAY 64×1, binding HASH 4×1, payload ARRAY 24×2,
hold ARRAY 32×1, report ARRAY 232×2; all flags zero. All 44 BTF member sizes/offsets match.

Clang 18.1.3 builds O2/g (`-mcpu=v3` for BPF); C++ links canonical libbpf in place.
QEMU 8.2.2 uses KVM/host CPU/four CPUs/1,024 MiB and
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Both guests report Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0/ld 2.42. The image includes project services; these use ordinary stock
TC/map/atomic/helper admission and JIT paths. Neither boot logs WARNING, BUG,
Oops or TSC instability. No timing or product-kernel boot claim is made. Stock
bpf_loop holds the diagnostic entry; archived transport changes only its host
experiments deadline 240→600 seconds. Compressed primary raw remains; working files
are removed after publication.

Retaining original inputs across return recovers accepted work here. A current
payload can remain exclusively owned while holding the failed preparation's
values. Concurrent recovery, journal/object reuse, interruption during journal
publication, failure during the recovery restore, owner death and generated
protocols remain open. The existing storage/ownership lesson is extended;
no product, kernel, verifier-budget or architectural rules change.
