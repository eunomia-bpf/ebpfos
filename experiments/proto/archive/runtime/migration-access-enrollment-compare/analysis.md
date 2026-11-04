# A positive pending-work sample became stale before enrollment

The [zero-enrollment test](../migration-access-zero-enrollment/README.md)
measured rejecting a count already zero at the producer's check. Its guarded
positive-count CAS path was unexecuted. This test starts all producers at
ownership=1 and pending=1, then lets the last completion run between the check
and increment. It executes both success and failure of the positive-count CAS.

The parent takes one reservation (version 0→4), increments the counter,
publishes key 0 and returns. Admission closes (4→5); initial copying rejects 16.
CPU 2 reads ownership and pending work, records the observed count as one,
saves offset/increment and holds before changing the count. CPU 1 claims key 0,
performs its counter update and decrements pending 1→0. It releases access 5→1;
copying swaps the fields and publishes ready=2 while the producer remains held.

The separate-check policy resumes with its earlier positive observation, but
fetch-and-add now returns zero and increases pending 0→1. It publishes key 1
with the old counter offset. The descendant's later increment changes the
marker and is absent from the published counter. Its completion clears pending
work without a second release because group ownership is already zero.

Compare-and-swap expects the observed one, receives the actual zero, and rejects
with 11 without publishing key 1. The subsequent inactive-record attempt rejects
125. The control completes that same compare-and-swap while pending remains one:
it succeeds 1→2 and publishes key 1 before the first continuation runs. That
completion then leaves pending=1 and retains access; copying rejects until the
descendant finishes and releases it. No source retries or work truncation are
used: this fixture exposes a single enrollment attempt and its returned error.

| Policy | Observed / actual count at increment | Enrollment result | Field result |
|---|---|---|---|
| Check then add | 1 / 0 | Accepts 0→1 after copying | Descendant increments marker; accepted counter update missing |
| Compare changed count | 1 / 0 | Rejects 11; no record | All admitted updates preserved |
| Compare before completion | 1 / 1 | Accepts 1→2 before completion | Both updates preserved; copying waits for descendant |

All sixteen trials per policy per guest follow these transitions. In trial
zero, counter 100, marker 1,000, parent +1 and first continuation +3 give 104.
The accepted descendant +5 should give counter 109 and return 109. Separate
checking instead gives counter 104, marker 1,005 and descendant return 1,005;
final read with bias 14 gives 118 instead of 123. Failed enrollment correctly
gives counter 104, marker 1,000 and read 118 because its requested work was
rejected. Successful comparison gives 109, 1,000 and 123. Parent and first
continuation returns are correct under all policies. Every final state has
pending=0, inactive records, inactive group and one balanced reservation/release.
These final counts still miss the bad enrollment and wrong-field update.

Only attempt: `results/proto-migration-access-enrollment-compare-20261011-01/`.
Each guest executes 48 trials / 528 entries: 48 parents, 48 closures, 48
enrollment attempts (32 accepted, 16 rejected), 96 continuation attempts (80
completed, 16 rejected), 48 hold releases, 192 copy attempts (48 migrations,
144 rejects) and 48 reads. All 48 held producers report observing pending=1;
32 see zero at their later increment/comparison, sixteen execute successful
comparisons and sixteen execute failed comparisons. Native/JIT match 96 cases,
1,248 snapshots and 192 actor reports. The independent extractor reconstructs
every transition, record, count, field and return. First builds, both guests
and first extraction pass with zero timeouts, recursion misses or unexpected
errors. Source errors 11/125/16 remain distinct from TC return zero and test
syscall success.

Four ARRAY maps hold 40-byte state, two 24-byte continuations, 32-byte hold
control and two 112-byte reports. Queried map properties and all 26 BTF
fields/offsets are checked. Native runs the same C field body over ordinary
storage in a separate Linux guest. Records and scheduling are explicit fixture
inputs. The bounded diagnostic hold uses the inherited stock bpf_loop helper;
it does not cap unfinished source work or add a product runtime check.

All 48 stock loads admit 364 BPF instructions / 1932 JIT bytes /
2 functions. Verification processes 1611 instructions,
99 total and 159 peak states at the unchanged 1,000,000 work
limit. Complete level-two logs are 683376 bytes each within the inherited
16 MiB logger. Saved translated/JIT bytes and function lengths agree with
queried machine-code sizes.

Clang 18.1.3 builds native x86 and BPF `-mcpu=v3` at O2; C++ links the existing
canonical static libbpf archive in place. The runner archives and reuses
[transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py), with only its archive deadline changed
240→600 seconds as in the earlier publication-window retry. This changes host
evidence transport, not verifier budgets or hold limits. Both original and
used transport sources are retained. The image is read in place from
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this uses ordinary TC/map/atomic/helper
verifier and JIT paths. Neither boot reports WARNING, BUG, Oops or unstable
clock notices. No timing or product-kernel boot claim is made. Compressed
source, IR, objects, machine bytes, build identities and guest/verifier logs
remain untracked and retained.

Comparing a positive sample at the increment prevents this measured stale
check. This does not establish arbitrary retries, count overflow, group reuse
or a count restored to the same value, publication ordering, cancellation,
allocation failure, owner death, source lock/RCU discipline, Linux workqueue
drain, generated continuations, whole-call quiescence or code retirement.
Counts remain a diagnostic, not a product per-call charge. No compiler, kernel
or verifier rule changes.
