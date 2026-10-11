# A returned recovery failure can leave its retry unable to claim

[Retained-field recovery](../migration-access-restoration-recovery/README.md)
restored accepted work after producer return; failure during that recovery
store remained open. This measures its phase after a real failed store, with
original journal fields retained under both policies.

The parent acquires access 0→4, publishes binding key 0 → payload slot 0
(increment parent delta+2, active one), updates the counter and returns.
Closing changes access 4→5. CPU 2 claims payload active 1→2, reserves pending
1→2 and saves original offset/increment/validity in the shared state. It
prepares delta+4/active two, really fails insertion into the full binding HASH
(-E2BIG), then really fails BPF_NOEXIST restoration of the existing ARRAY slot
(-EEXIST). It removes only its failed contribution 2→1, retains active two
and returns 17. Accepted work and its access reservation remain.

CPU 1 recovery claims active 2→3 and uses the original journal fields. Its
first store requests BPF_NOEXIST and really fails -EEXIST. Both policies keep
the valid journal, prepared fields and pending one. The comparison is whether
that returned recovery leaves active three or atomically returns active 3→2.
Every claim-return comparison observes three. No failure exposes active one,
subtracts accepted work or releases group access. An ordinary consumer refuses
on three or two respectively; copying refuses under both policies.

| Failed recovery's phase | Correct-operation retry | Final accepted work |
|---|---|---|
| Kept at three | Refuses on active three; attempts no store | Pending one, copy/read refusal |
| Returned to two | Claims 2→3; BPF_ANY restore succeeds | Original increment applied, pending zero, copy succeeds |

Successful retry restores original delta+2 with active three, clears journal
validity before release, then releases active 3→1. It changes no pending count.
The accepted continuation subsequently applies the original increment, completes
pending 1→0 and releases access 5→1. Copying swaps fields and publishes version
two. Later recovery and consumption refuse active zero. The blocked policy
retains active three and valid journal through all later attempts. Its recovery
call has returned, but no later recovery in this protocol can acquire its phase.
The report `payload_released` on first failure records claim return to phase two,
not ordinary readiness or group access release.

Trial zero starts counter 100, marker 1,000, parent +1, accepted +3 and prepared
+5. Returned-claim retry ends counter 104/read 118. Retained-running retry
refuses 125 and leaves counter 101, pending one, journal +3/valid one,
version five and copy/read refusal 16. Both preserve the marker and prevent
application of prepared +5. The latter is incomplete accepted work, not a
wrong completed counter update or a phantom count.

Raw: `results/proto-migration-access-recovery-retry-20261011-01/`.
First builds, both first controllers and first extraction pass. Each guest runs
32 cases / 512 source entries: 32 parents, 32 closures, 32 failed producers,
32 hold releases, 128 consumer attempts, 96 recovery attempts, 128 copy attempts
and 32 reads. It records 32 actual failed publications, 32 failed initial
restorations and 32 failed first recovery restorations. Sixteen retries restore
successfully; 48 recovery attempts refuse. Sixteen continuations complete and
112 refuse; 16 copies succeed and 112 refuse. Thirty-two access acquisitions and
16 releases leave 16 deliberately blocked groups. Recovery changes no pending
counts. Timeouts, recursion misses, native adapter errors, marker changes,
count underflows, revived claims and unexpected execution/helper errors are zero.
Combined: 64 cases / 1,088 snapshots / 128 reports / 1,024 entries. Extraction
independently reconstructs every field/report and compares every native/JIT cell,
including blocked work. Nine CSVs are below 1 MB each; largest 239,437 bytes.

Native Linux runs the same C body in a separate guest using atomic shared state
and shared C payload slots. Actual libbpf updates supply publication/restoration
statuses and snapshot state. Compiled code uses real ARRAY pointers. No detached
entry copies or injected helper returns are used. BPF_NOEXIST is a controlled
wrong-flag request, not allocator/OOM evidence. These are explicit prototype
steps and a finite schedule, not generated Linux code or a retry progress proof.

All 32 ordinary stock loads admit 623 BPF instructions / 3,323 queried JIT bytes /
two functions. Each verification processes 1,971 instructions, 122 total states
and 170 peak states at unchanged work limit 1,000,000. Complete level-two logs
are 581,192 bytes within the inherited 16 MiB buffer. Queried translated/JIT
lengths agree. Maps: state ARRAY 64×1, binding HASH 4×1, payload ARRAY 24×2,
hold ARRAY 32×1, report ARRAY 232×2; all flags zero. All 44 BTF member sizes/offsets match.

Clang 18.1.3 builds O2/g (`-mcpu=v3` for BPF); C++ links canonical libbpf in place.
QEMU 8.2.2 runs KVM/host CPU/four CPUs/1,024 MiB using
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Both guests report Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0/ld 2.42. The image includes project services; these use ordinary stock
TC/map/atomic/helper admission and JIT paths. Neither boot logs WARNING, BUG,
Oops or TSC instability. No timing or product-kernel boot claim is made. Stock
bpf_loop supplies the producer hold; archived transport changes only its host
archive deadline 240→600 seconds. Compressed primary raw remains; working files
are removed after publication.

Returning ownership to needs-recovery lets this later call restore progress while
still excluding ordinary consumers. Returning a failure while leaving recovery
running blocks that call here. Repeated failures, competing recoveries, journal
reuse, interruption/owner death, generated protocols and code retirement remain
open. A field phase does not establish that a call frame has returned. The
existing ownership/storage lesson is extended; no product, kernel, verifier-budget
or architectural rules change.
