# Releasing the original owner does not ready a copied claim phase

[Preparation claim](../migration-access-preparation-claim/README.md) measured
failed publication after acquiring payload ownership, and
[count refusal](../migration-access-claim-reservation-failure/README.md) measured
releasing that ownership after losing count acquisition. Neither measured a
successfully published new continuation carrying the original preparation phase.
This measures new-work readiness, with original ownership released in both policies.

The parent acquires access 0→4, publishes binding key 0 → payload slot 0
(increment parent delta+2, active one), updates the counter and returns.
Closing changes access 4→5. CPU 2 claims slot 0 active 1→2 and reads its protected
fields. It reserves pending 1→2 and really publishes slot 1 (increment delta+4)
through distinct binding key 1. The new active field is either the original's
current preparation phase two, or explicit ready phase one. CPU 2 then holds
before releasing slot 0. A consumer of slot 0 refuses on active two under both
policies. The new consumer behaves differently:

| Published new phase | New consumer during hold | After original release/completion |
|---|---|---|
| Ready one | Applies delta+4, pending 2→1 | Pending 1→0, one access release, copy succeeds |
| Copied preparation two | Refuses; pending stays two | Original finishes 2→1; new work remains blocked |

The ready new consumer completes before producer return, but cannot release
access while the original accepted continuation is pending. Copying still
refuses during the hold. Both producers then release only slot 0 active 2→1;
every comparison observes two and succeeds. Producer return reports pending
one for ready cases and two for copied-phase cases. Neither producer subtracts
a contribution or rewrites the new record on return. In ready cases slot 1 stays
completed (active zero), and all later claims refuse. In copied-phase cases it
stays active two and all later claims refuse. Original completion succeeds under
both policies, but only ready cases release access and copy the layout.

Trial zero: counter 100, marker 1,000, parent +1, original +3, new +5. Ready
publication gives held counter 106, final counter 109 and final read 123.
Copied preparation gives held refusal 125, final counter 104, pending one,
layout version five and copy/read refusal 16. The missing accepted new increments
across trials are 5, 7, 9 or 11. Every marker stays intact; no completed claim is
revived and no count underflows. The blocked policy retains genuine accepted
work, not an invented count or a rejected publication.

Raw: `results/proto-migration-access-publication-handoff-20261011-01/`.
First builds, both first controllers and first extraction pass. Each guest runs
32 cases / 448 source entries: 32 parents, 32 closures, 32 producers, 32 hold
releases, 160 consumer attempts, 96 copy attempts and 32 reads. There are 64
successful publications, 32 pending reservations, 32 original payload claims and
32 successful releases. Forty-eight consumers complete and 112 refuse. Sixteen
copies succeed and 80 refuse. Thirty-two access acquisitions and sixteen releases
leave sixteen deliberately blocked groups. Timeouts, recursion misses, native
adapter errors and unexpected execution/helper errors are zero. Combined:
64 cases / 960 snapshots / 128 reports / 896 entries. Extraction reconstructs
every field and report independently and compares all native/JIT cells exactly,
including the blocked policy. Nine CSVs are below 1 MB each; largest 203,024 bytes.

Native runs the same C field body in a separate Linux guest with actual atomic
state and shared C payload slots. Real libbpf publications and mirrored phase
changes supply map snapshots; no detached entry copy is used. Compiled code
uses actual ARRAY value pointers. This is an explicit prototype protocol and
finite ordered schedule, not automatically generated Linux continuation code.

All 32 ordinary stock loads admit 496 BPF instructions / 2,611 queried JIT bytes /
two functions. Each verification processes 1,775 instructions, 107 total states
and 169 peak states at unchanged work limit 1,000,000. Complete level-two logs
are 586,586 bytes within the inherited 16 MiB buffer. Queried translated/JIT
lengths agree. Maps are state ARRAY 40×1, binding HASH 4×2, payload ARRAY 24×2,
hold ARRAY 32×1 and report ARRAY 232×2, all flags zero. All 41 BTF member
sizes/offsets match.

Clang 18.1.3 builds O2/g (`-mcpu=v3` for BPF); C++ links canonical libbpf in place.
QEMU 8.2.2 runs KVM/host CPU/four CPUs/1,024 MiB with
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` reused in place, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Both guests report Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0/ld 2.42. The image includes project services; this uses ordinary stock
TC/map/atomic/helper admission and JIT paths. Neither boot logs WARNING, BUG,
Oops or TSC instability. No timing or product-kernel boot claim is made.
Stock bpf_loop supplies the diagnostic hold; archived transport changes only
its host archive deadline 240→600 seconds. Compressed primary raw is retained;
working files are removed after publication.

A new published continuation needs its own ready state. Releasing the original
owner does not transition a separately stored copy of its preparation phase.
Ready publication preserves both increments and does not replay early completion
in this schedule. Restoration failures, cancellation, other producers, owner
death, source lifetime protocols, generated steps and general drain/retirement
remain open. The existing ownership/storage lesson is extended; no product,
kernel, verifier-budget or architectural rule changes.
