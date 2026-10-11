# A successful HASH-record replacement did not stop an old claimed entry

The [publication collision](../migration-access-publication-collision/README.md)
replaced pending work before any entry looked it up. Accepted work disappeared
and its count remained. The [collision cleanup](../migration-access-collision-cleanup/README.md)
deleted another producer's pending record after refused insertion. The
[delayed claim reuse](../migration-access-reuse/README.md) compared a saved claim
against an overwritten record after cancellation. This question instead holds
a successfully claimed entry with its actual old HASH-map value pointer, then
replaces the binding while that entry is running. No cancellation or deletion
occurs, and no saved claim retries against the new record.

A parent takes access 0→4, publishes key 0, increments the counter and returns.
Admission closes 4→5. CPU 2 looks up key 0, claims active 1→0 and holds before
reading its offset/increment or writing the counter. The controller observes
active zero, pending one and the entry still held. CPU 1 enrolls a successor,
reserving pending 1→2, and calls actual replacement publication with BPF_ANY=0
at key 0. It succeeds and leaves a new active record at the key, with increment
parent delta+4 rather than the old delta+2. The old admitted entry retains its
old map value pointer. The emitted IR retains the atomic offset/increment reads
after the diagnostic hold. In both same-key policies its eventual reported
increment and return are the old values, while snapshots show the successor's
new values still bound at key 0. This is execution evidence for this single
replacement schedule, rather than an assumption that lookup reopens the key.

The bad policy treats successful replacement as stopping the old work and
subtracts its contribution 2→1. Copying during the hold still refuses 16.
Explicit release lets the old entry update the counter and complete 1→0,
releasing access 5→1. Copying now succeeds, swapping the counter and marker and
publishing version two. A fresh invocation looks up and claims the successor's
active record at key 0. It uses offset zero, selected before migration, and
updates the marker instead of the counter. Its pending subtraction sees zero
and wraps to 18,446,744,073,709,551,615. No second group release occurs because
the reservation flag is already zero. Final copying refuses 16 at ready version
two; final reading succeeds but misses the successor's accepted counter update.
Both entries claimed successfully and both executed writes. Replacing the
binding did not revoke the first claim or wait for its return.

The retained-count policy performs the same successful replacement without
removing the running entry's contribution. Its old entry completes 2→1;
copying between old and new entries refuses 16. The successor then completes
1→0 and releases access. Copying succeeds only after both updates finish.
The distinct-key control publishes the successor at key 1 instead, retains
both contributions and follows the same 2→1→0 order. No marker change, missing
accepted update or underflow occurs in either control.

| Policy | Pending after publication | Old completion / intervening copy | Successor / final state |
|---|---|---|---|
| Drop running contribution | 1 | 1→0; releases; copy succeeds | Writes marker; pending underflows |
| Retain running contribution | 2 | 2→1; copy refuses | 1→0; releases; both counter updates preserved |
| Distinct keys, retain both | 2 | 2→1; copy refuses | 1→0; releases; both counter updates preserved |

All sixteen cases per policy per guest follow these transitions. Trial zero
starts at counter 100, marker 1,000, parent +1, old continuation +3 and successor
+5, with read bias 14. The bad policy finishes with counter 104, marker 1,005,
pending UINT64_MAX and final read 118. Both controls finish with counter 109,
marker 1,000, pending zero and final read 123. Each case has one balanced group
reservation/release, including the corrupting policy. Publication reports alone
also pass: every parent and successor publication actually succeeds.

The only attempt is `results/proto-migration-access-running-replacement-20261011-01/`.
Each separate guest executes 48 cases / 528 entries: 48 parents, 48 closures,
48 successor enrollments, 48 hold releases, 96 continuation completions,
192 COPY attempts (48 migrations, 144 refusals) and 48 successful READ calls.
There are 48 successful count reservations and 96 successful publications.
Thirty-two publications replace a record while its old entry is claimed and
held; sixteen use distinct keys. All 48 old entries finish, including all
32 whose record was replaced. Sixteen old count contributions are withdrawn,
causing sixteen changed markers, missing accepted updates and count underflows.
Native/JIT match 96 cases, 1,152 snapshots and 192 reports. First builds, guests
and extraction pass; timeouts, recursion misses and unexpected execution errors
are zero. Extraction reconstructs every snapshot, map record, report and
accepted sum. TC return zero and test syscall success remain separate from
source results and COPY refusal 16. This run needs no retry or increased budget.

Native Linux runs the same C field body with ordinary atomic state and real
kernel HASH publication. Each native invocation owns a record snapshot obtained
through libbpf's lookup API. Its claim adapter publishes active zero into the
real map before the hold, using BPF_EXIST; it never writes the old snapshot back
after a successor has replaced the binding. Those adapter writes are not source
publications. Thus native record storage remains independent while the compiled
entry uses the actual old kernel map value pointer. This oracle checks the
fixture's retained-record field semantics and schedule, not native execution
of a Linux workqueue callback or general kernel map allocation lifetime.
No adapter error occurs. Queried compiled maps match state 40 bytes, two 24-byte
HASH slots, hold 32 bytes and two 160-byte reports. All 32 BTF field sizes and
offsets agree. In the distinct-key control key 0 stays inactive while key 1
is active; in the same-key policies the active successor survives the old
entry's return. These snapshots distinguish old completion from a claim against
the replacement. No pointers are retained across BPF invocations.

All 48 stock loads admit 405 BPF instructions / 2,138 JIT bytes / two functions.
Verification processes 1,656 instructions, 106 total states and 148 peak states
at the unchanged 1,000,000 work limit. Complete level-two logs contain 643,702
bytes each within the inherited 16 MiB logger. Translated/JIT bytes and queried
function lengths agree. Clang 18.1.3 builds native and BPF at O2, with
`-mcpu=v3` for BPF; C++ links canonical static libbpf in place. The inherited
bounded hold uses stock bpf_loop, 32 batches of up to four million visits,
with a two-second held-stage deadline. Archived transport changes only its
host archive deadline 240→600 seconds, preserving verifier and hold limits.

The image is read in place from `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this uses ordinary stock TC/map/atomic/helper
verification and JIT paths. Neither guest reports WARNING, BUG, Oops or unstable
clocks. No timing or product-kernel boot claim is made. Compressed raw remains.

Updating the current binding does not join a running entry already using the
old record. Its remaining field access must stay covered until it finishes.
Removing that contribution on publication breaks access accounting even when
all publications and final reservation/release totals look correct. The finite
controls keep both contributions. Repeated replacement, preallocated element
reuse, arbitrary map allocation lifetime, cancellation or deletion, intentionally
coalesced source work, owner death, source lock/RCU discipline, generated
continuations, actual workqueue drain, whole-call quiescence and code retirement
remain open. This is explicit fixture C, not generated runtime code. Counts are
diagnostic, not a product per-call charge. This extends the existing publication
and access trap; no compiler, kernel or verifier rule changes.
