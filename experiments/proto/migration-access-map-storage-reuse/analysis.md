# Both HASH allocation modes changed a held record after two replacements

The [running replacement](../migration-access-running-replacement/README.md)
measured one replacement while an old entry held a claimed record. It preserved
the old record's fields through that single update; dropping its count contribution
allowed early migration. It explicitly left repeated replacement and allocation
reuse open. Earlier [delayed claim reuse](../migration-access-reuse/README.md)
compared claims against an overwritten continuation after cancellation. Here
the old claim has already succeeded, all contributions stay counted, and the
same admitted invocation retains its kernel map value pointer throughout.
The concrete question is whether another replacement can change its late reads.

A parent takes access 0→4, publishes key 0 with increment parent delta+2, updates
the counter and returns. Admission closes 4→5. CPU 2 looks up key 0, claims active
1→0 and holds before reading its offset/increment. CPU 1 reserves pending 1→2
and really publishes a successor at key 0 using BPF_ANY=0. It then completes
that successor, applying delta+4 and reducing pending 2→1 without releasing
the old entry's access. Copying refuses 16. CPU 1 reserves 1→2 again and really
publishes a last successor with delta+6 at key 0. No publication fails and no
contribution is withdrawn. A second copying attempt still refuses 16.

When released, the held JIT entry reads delta+6 rather than delta+2 in every
late-read trial under both default preallocation and BPF_F_NO_PREALLOC. It
applies that later increment and completes 2→1. The last record remains active
at key 0 after the old entry returns. Copying refuses 16. A fresh invocation
claims that record and applies delta+6 again, reduces 1→0 and releases access
5→1. Copying then succeeds. The original accepted increment has been replaced
by another application of the last increment. Final count zero, balanced
reservation/release, successful publication, successful source execution and
an intact marker all conceal the changed counter sum.

The saved-field control retains the same default preallocated map and same
replacement sequence. After claiming, it reads offset/increment before the
hold and keeps those scalar values until its field access. It applies delta+2,
not the later delta+6. All three accepted increments finish before release and
copying. No pointers are retained across BPF invocations. The emitted C/IR uses
atomic reads on the appropriate side of the hold; no interpreter, custom JIT,
verifier change or hidden bytecode rewrite is used.

| Policy, per attempt | Native old increment | JIT old increment | JIT final accepted sum |
|---|---|---|---|
| Preallocated, late read | delta+2 | delta+6 | Four too high in all 16 trials |
| NO_PREALLOC, late read | delta+2 | delta+6 | Four too high in all 16 trials |
| Preallocated, saved fields | delta+2 | delta+2 | Correct in all 16 trials |

Trial zero begins with counter 100, marker 1,000, parent +1 and published
increments +3, +5 and +7. The first successor completes at counter 106.
Both JIT late-read policies report old observed increment seven and return 113;
the last entry returns 120. Expected accepted sum is 116. The saved-field JIT
control and all native snapshots report old increment three, old return 109
and last return 116. Final reading with bias 14 returns 134 or 130, respectively.
All policies leave marker 1,000, version two, pending zero and access inactive.
No count underflow or marker corruption occurs; the mismatch is the counter sum.

There are two retained attempts:
`results/proto-migration-access-map-storage-reuse-20261011-01/` and
`results/proto-migration-access-map-storage-reuse-20261011-02/`.
The first builds succeed and both guests execute all 48 cases and all 48 stock
loads. Native controller returns zero. Compiled controller returns ten with
sixteen expectation failures: I had expected BPF_F_NO_PREALLOC to preserve the
old late-read values, but queried map flags really are one and all sixteen cases
observe the later increment. The runner retains its actual failure traceback;
it stops before generating the optional host disassembly of the loaded JIT.
Its actual JIT bytes and function lengths were already queried for every load.
No failure is reclassified as a successful controller run.

I changed only `bool reused=compiled && policy==0` to
`bool reused=compiled && policy!=2` in the controller's expected-result calculation.
Every C field body, ABI, runner, native object, BPF object and emitted IR is
byte-identical across the two attempts; only the controller source predicate
and rebuilt control executable differ. The second native and compiled guests
both return zero and retain the same observation. Correcting a diagnostic
expectation does not make the late-read storage semantics preserve the sum.
First extraction of the two-attempt data passes. Allowing corrected-only replay
in the extractor also passes and produces unchanged published CSV data.

Each guest per attempt executes 48 cases / 672 source entries: 48 parents,
48 closures, 96 enrollments, 48 hold releases, 144 completed continuations,
240 COPY attempts (48 migrations, 192 refusals) and 48 successful READ calls.
All 96 count reservations and 144 publications succeed. Ninety-six publications
replace records while the old entry remains held. Forty-eight group reservations
and releases balance. Each compiled guest has 32 changed old increments and
wrong accepted sums; each native guest has none. Timeouts, recursion misses,
adapter failures and unexpected helper/execution errors are zero. The initial
sixteen controller expectation failures remain a separate column. Both attempts
retain 192 execution cases, 2,880 snapshots, 384 reports and 2,688 entries.
For each attempt, 32 late-read native/JIT pairs differ and sixteen saved-field
pairs match. Extraction checks every cell against its observed schedule,
retains all differences, and checks the precise differing cells between guests.
All nine CSVs are below one megabyte; the largest is 554,740 bytes.

The native guest runs the same C field body with ordinary atomic state. Real
kernel map update calls supply actual publication results and map snapshots.
Each native invocation owns an independent local snapshot obtained through
libbpf lookup. Its claim adapter publishes active zero before the hold with
BPF_EXIST and never writes its detached old snapshot back after replacement.
These adapter writes are not source publications. This arrangement intentionally
retains native record contents while compiled code holds the actual kernel map
value pointer. It is a reference for accepted, retained-record values, not a
native implementation of kernel map value pointer lifetime. Its disagreements
are evidence about the backend and the oracle's limit, not evidence that Clang
miscompiled equivalent native and BPF memory operations. No automatic Linux
lowering or general native/compiled equivalence is established.

Queried map flags distinguish the two allocation modes in both guests: zero
for default and one for BPF_F_NO_PREALLOC. Compiled maps match state 40 bytes,
two 24-byte HASH slots, hold 32 bytes and two 168-byte reports. All 33 BTF field
sizes and offsets agree. The local Linux implementation uses a per-CPU spare
element when replacing a preallocated entry; the old element becomes the spare.
The non-preallocated path returns removed elements through bpf_mem_cache_free,
which places them on the current CPU cache's free list. That source explains
how another update can reuse old storage under either flag. This is an inference
from the source consistent with the held-pointer reads; no pointer addresses
are exported and no general allocation-lifetime proof is claimed. Relevant
source excerpts are retained compressed with the second run.

All 96 stock loads admit 414 BPF instructions / 2,221 JIT bytes / two functions.
Each verification processes 2,438 instructions, 178 total states and 223 peak
states at the unchanged 1,000,000 work limit. Complete level-two logs contain
1,161,617 bytes each within the inherited 16 MiB logger. Translated/JIT sizes
and queried function lengths agree. Clang 18.1.3 builds at O2, with `-mcpu=v3`
for BPF. C++ links canonical static libbpf in place. The bounded diagnostic hold
uses stock bpf_loop, 32 batches of up to four million visits, with a two-second
held-stage deadline. Archived transport changes only its host archive deadline
240→600 seconds, preserving verifier and hold limits.

All four guests read the same image in place from
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this uses ordinary stock TC/map/atomic/helper
verification and JIT paths. No guest reports WARNING, BUG or Oops. The first
compiled guest reports TSC instability from inter-CPU skew; the other three do
not. No timing or product-kernel boot claim is made. Compressed raw remains.

Keeping the access count correct does not preserve a continuation's record
contents when the backend reuses its storage. A map key and a valid pointer
are insufficient substitutes for the source's record lifetime and mutation
protocol. Neither tested allocation flag is a general solution. Saving selected
fields preserves this explicit fixture's chosen values; moving Linux loads
before waits or calls would change when they observe mutations and is not a
blanket compiler lowering. Reuse exclusion, general source lock/RCU discipline,
more replacements, other CPUs/map types, allocation errors, cancellation,
owner death, generated continuations, actual workqueue drain, whole-call
quiescence and code retirement remain open. The new lesson records this map
storage and native-oracle trap. No product, kernel or verifier rule changes.
