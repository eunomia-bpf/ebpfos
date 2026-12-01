# Restoring a saved count undid a concurrent completion's accounting

The [partial-group test](../migration-access-partial-group/README.md) measured
missing cleanup and premature whole-group release after submission failure,
with serialized entries. Here cleanup actually runs, but another CPU completes
stored work between reserving the new contribution and its publication failing.
The question is whether cleanup can restore its saved count across that completion.

The parent takes one reservation (version 0→4), publishes key 0, increments the
counter and returns. Closing admission changes 4→5; initial copying rejects 16.
CPU 2 observes group ownership=1 and pending=1, successfully compares/increments
pending 1→2, constructs key 1's record and holds before publication. CPU 1 claims
key 0, increments the counter and subtracts its completion 2→1. It retains group
access because one contribution remains. Key 0 becomes inactive but stays in
the capacity-one HASH map. Copying during the hold rejects 16 under every policy.

CPU 2 resumes and real publication of key 1 returns -E2BIG=-7. Restoring the
saved count writes one over the current one. That saved value originally
represented key 0; the current value represents the failed key 1 contribution.
Although the scalar value is unchanged, cleanup has retained nonexistent work
and erased the effect of key 0's completion from the total accounting. It cannot
release access because its restored count is nonzero. Subtracting only the
failed contribution instead changes current pending 1→0 and releases 5→1.
The control fails while key 0 is still pending: restoring saved one over current
two then correctly leaves key 0 counted, and its later completion releases access.

| Policy | Count before failure / cleanup | After all stored work finishes | Copy and read |
|---|---|---|---|
| Restore saved count after completion | 1 / exchange 1→1 | Pending 1, ownership 1, version 5 | Reject 16 |
| Subtract failed contribution | 1 / subtract 1→0 | Pending 0, ownership 0, version 1 | Copy succeeds; correct read |
| Fail before completion | 2 / exchange 2→1 | Key 0 then subtracts 1→0 and releases | Copy succeeds; correct read |

All sixteen cases per policy per guest follow these transitions. All 48 second
publications fail -7; key 1 remains absent and key 0 remains present, becoming
inactive after completion. A subsequent missing-record attempt rejects 125.
In trial zero, counter 100, marker 1,000, parent +1 and stored continuation +3
produce counter 104 under all policies. The failed record's requested +5 is
never performed. Correct copy/read gives marker 1,000 and read 118 with bias 14.
The stale-restore case keeps the same correct fields in the original layout,
but returns 16 because version 5 still retains access. Its reservation remains
held; the other policies take/release exactly one. Two post-cleanup copy attempts
and a read rejection are finite observations, not evidence of an infinite hang.

Only attempt: `results/proto-migration-access-failure-rollback-20261011-01/`.
Each guest executes 48 trials / 528 entries: 48 parents, 48 closures, 48 held
failed publication attempts, 48 successful stored-continuation completions, 48
hold releases, 48 absent-record attempts, 192 copy attempts (32 migrations,
160 rejects) and 48 reads (sixteen reject). Each takes 48 reservations, releases
32 and retains sixteen in the intentional stale-cleanup cases. Native/JIT
match 96 cases, 1,248 snapshots and 192 actor reports. The independent extractor
reconstructs every record, count, field and return, including the retained
contribution after all stored work finishes. First builds, guests and first
extraction pass; timeouts, recursion misses and unexpected errors are zero.
Positive source return 7 reports real map error -7; source rejections remain
distinct from TC return zero and test syscall success.

The compiled program uses three ARRAY maps for 40-byte state, 32-byte hold
control and two 144-byte reports, plus the HASH map for one 24-byte record.
Queried map properties and all 30 BTF fields/offsets are checked. The native
guest uses ordinary storage for the same C field body and an actual HASH map.
Its publication adapter calls libbpf's kernel map API and returns the real
errno; its continuation adapter reflects the native body's active-record store
back into key 0. These adapter writes are not source publications. Each native
invocation takes its own record snapshot, so the held publisher does not share
a mutable host snapshot with the controller. Both guests retain the occupied
key 0 slot: no deletion or synthetic failure makes the second publication fail.
Records and scheduling are explicit fixture inputs, not generated continuations
or Linux workqueue items. The bounded diagnostic hold uses the inherited stock
bpf_loop helper and does not cap unfinished source work.

All 48 stock loads admit 415 BPF instructions / 2151 JIT bytes /
2 functions. Verification processes 1773 instructions,
106 total and 165 peak states at the unchanged 1,000,000 work
limit. Complete level-two logs are 675173 bytes each within the inherited
16 MiB logger. Saved translated/JIT bytes and function lengths agree with
queried machine-code sizes.

Clang 18.1.3 builds native x86 and BPF `-mcpu=v3` at O2; C++ links the existing
canonical static libbpf archive in place. The runner archives and reuses
[transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py), with only its archive deadline changed
240→600 seconds as in the earlier publication-window retry. This changes host
evidence transport, not verifier budgets or hold limits. Both transport sources
are retained. The image is read in place from
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this uses ordinary TC/map/atomic/helper
verifier and JIT paths. Neither boot reports WARNING, BUG, Oops or unstable
clock notices. No timing or product-kernel boot claim is made. Compressed
source, IR, objects, machine bytes, build identities and guest/verifier logs
remain untracked and retained.

A failed submission's inverse is its own contribution, not restoration of a
shared snapshot across other completions. Current-count subtraction preserves
this measured accounting and releases only when no work remains. Allocation
failures beyond capacity, successful concurrent publication, retries,
cancellation, owner death, source lock/RCU discipline, generated continuations,
real workqueue drain, whole-call quiescence and code retirement remain open.
Counts remain a diagnostic, not a product per-call charge. No compiler, kernel
or verifier rule changes.

Publication first stopped before staging because another workstream had uncommitted
edits in the shared TODO. Those edits were preserved; this host publication
check did not change the executed prototype or its measurement.
