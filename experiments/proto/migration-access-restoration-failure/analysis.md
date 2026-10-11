# A restoration error followed by claim release changes accepted work

[Preparation claim](../migration-access-preparation-claim/README.md) measured
successful restoration under ownership after a real binding failure.
[Publication handoff](../migration-access-publication-handoff/README.md) measured
readiness after successful publication. Neither measured an actual rollback
update failure. This asks whether payload ownership alone protects the accepted
increment when cleanup ignores restoration status.

The parent acquires access 0→4, publishes key 0 → payload slot 0 (parent delta+2,
active one), updates the counter and returns. Closing changes access 4→5.
CPU 2 claims the payload active 1→2 and saves original offset/increment with
active two, preserving ownership through restoration. It reserves pending 1→2,
prepares delta+4/active two in the bound slot, and really attempts BPF_NOEXIST
binding key 1 insertion into the HASH (capacity one, occupied key 0). All 48
insertions per guest fail -E2BIG (-7). CPU 2 holds before restoration; every
held consumer refuses active two, and copying refuses while access is held.

After release, two policies request BPF_NOEXIST restoration of existing ARRAY
slot 0. All 32 calls per guest really fail -EEXIST (-17) without replacing its
prepared fields. The control requests BPF_ANY; all sixteen restorations succeed,
restore delta+2 and retain active two until explicit claim release. Both failure
policies remove only their failed pending contribution 2→1.

| Restoration policy | Claim after cleanup | Accepted continuation | Final pending/copy |
|---|---|---|---|
| Ignore real -17 | Released 2→1 | Applies prepared delta+4 | Zero; succeeds with wrong sum |
| Check real -17 | Kept at two | Refuses | One; refuses |
| Successful replacement | Released 2→1 | Applies original delta+2 | Zero; succeeds correctly |

All successful release comparisons observe two. The unchecked failure and
successful control let the continuation complete pending 1→0/release 5→1,
then copy the layout. Balanced counts and a completed copy do not distinguish
the wrong increment. The checked failure returns 17, suppresses release and
blocks the continuation; its access stays held and COPY/READ return 16. Other
producer returns are the original publication error 7. The inherited report
field `restore_refused` records suppression of claim release after the failed
attempt; `restoration_attempted` is one and raw `restoration_status` is -17.
Repeated claims never complete under any policy, including after copying.

Trial zero: counter 100, marker 1,000, parent +1, accepted +3, prepared +5.
Unchecked failure ends counter 106/read 120 instead of 104/read 118. Checked
failure ends counter 101 with pending one and read refusal 16. Successful
restoration ends 104/read 118. Every marker remains 1,000. Sixteen wrong completed
sums per guest are exactly two high; sixteen checked cases remain incomplete.
Keeping the claim prevents applying prepared fields in this schedule, but does
not finish recovery. Saved fields are local to the returning producer; a general
recovery path and durable recovery state are not supplied by this fixture.

Raw: `results/proto-migration-access-restoration-failure-20261011-01/`.
First builds, both first controllers and first extraction pass. Each guest
executes 48 cases / 576 entries: 48 parents, 48 closures, 48 failed producers,
48 hold releases, 144 consumer attempts, 192 copy attempts and 48 reads.
There are 48 successful parent publications, 48 pending reservations/cleanups,
48 original claims, 32 claim releases, 32 failed restores and sixteen successful
restores. Thirty-two consumers complete, 112 refuse, 32 copies succeed and 160
refuse. Forty-eight access acquisitions and 32 releases leave sixteen deliberately
blocked groups. Timeouts, recursion misses, native adapter errors, count underflows,
marker changes and unexpected execution/helper errors are zero. Combined:
96 cases / 1,248 snapshots / 192 reports / 1,152 entries. Extraction reconstructs
every state/report independently and checks all native/JIT cells exactly,
including wrong sums and blocked work. Nine CSVs are below 1 MB each; largest
268,604 bytes.

Native Linux runs the same C body in a separate guest with atomic state and
shared C payload slots. Actual libbpf map updates supply publication/restoration
statuses; successful writes and atomic claims are mirrored for snapshots, while
failed restoration does not change native slot fields. Compiled code uses
actual ARRAY value pointers. This is an explicit finite prototype protocol,
not automatically generated Linux steps. BPF_NOEXIST is a controlled wrong-flag
request that produces a real helper refusal, not an injected return or evidence
of allocator/OOM behavior. Other failure classes remain unmeasured.

All 48 ordinary stock loads admit 528 BPF instructions / 2,753 queried JIT bytes /
two functions. Each verification processes 1,893 instructions, 111 total states
and 173 peak states at unchanged work limit 1,000,000. Complete level-two logs
are 585,677 bytes within the inherited 16 MiB buffer; queried translated/JIT
lengths agree. Maps: state ARRAY 40×1, binding HASH 4×1, payload ARRAY 24×2,
hold ARRAY 32×1, report ARRAY 232×2; all flags zero. All 41 BTF member
sizes/offsets match.

Clang 18.1.3 builds O2/g (`-mcpu=v3` for BPF); C++ links canonical libbpf in place.
QEMU 8.2.2 uses KVM/host CPU/four CPUs/1,024 MiB and
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Both guests report Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0/ld 2.42. The image includes project services; these use ordinary stock
TC/map/atomic/helper admission and JIT paths. Neither boot logs WARNING, BUG,
Oops or TSC instability. No timing or product-kernel boot claim is made. Stock
bpf_loop supplies the diagnostic hold; archived transport changes only its host
archive deadline 240→600 seconds. Compressed primary raw remains; working files
are removed after publication.

Rollback success is a separate condition from ownership acquisition and count
cleanup. Releasing ownership after an unsuccessful restore can authorize the
failed preparation. Retaining ownership avoids that effect here but requires
recovery to restore progress. Recovery after refused restoration, other errors,
concurrent producers/cancellation, owner death, generated steps and general
drain/retirement remain open. The existing ownership/storage lesson is extended;
no product, kernel, verifier-budget or architectural rules change.
