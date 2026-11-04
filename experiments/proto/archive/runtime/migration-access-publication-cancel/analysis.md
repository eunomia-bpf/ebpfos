# Two cleanup actors removed the same pending contribution

The [previous failure test](../migration-access-failure-rollback/README.md)
showed that restoring a saved count can erase another completion's accounting.
It left cancellation unmeasured. The
[earlier cancellation test](../migration-access-cancel/README.md) concerned a
published continuation's ownership before field access. This experiment asks
whether cancellation during a held submission and its later failure cleanup
can both subtract that submission's pending contribution.

The parent takes one reservation (version 0→4), publishes key 0, increments the
counter and returns. Closing admission changes 4→5; initial copying rejects 16.
CPU 2 successfully compares/increments pending 1→2, marks its submission active
and holds before publishing key 1. CPU 1 claims submission ownership 1→0 and
subtracts pending 2→1. Key 0 remains active and occupies the capacity-one HASH
map. Copying during the hold rejects 16 under all policies.

CPU 2 resumes; the real kernel publication returns -E2BIG=-7. Unconditional
cleanup sees submission ownership zero but subtracts pending 1→0 anyway,
removes the group's reservation and releases version 5→1. Copying now succeeds,
swapping the counter and marker although key 0 still requires its saved offset.
Key 0 subsequently claims its own active record and writes the marker at that
old offset. Its completion also subtracts pending 0→18446744073709551615.
Premature release and copying occur **before** this unsigned underflow.

Claimed cleanup instead compares submission ownership 1→0. Cancellation
already won, so it receives zero and skips the subtraction. Pending remains
one, access remains held and copying rejects 16. Key 0 updates the counter,
subtracts 1→0 and releases the reservation; copying then succeeds. The control
attempts publication and fails before cancellation: failure cleanup claims ownership,
subtracts 2→1 and retains access; later cancellation rejects 125 without another
subtraction. Key 0 again completes correctly.

| Policy | Failure cleanup | Copy before key 0 finishes | Final fields / pending |
|---|---|---|---|
| Unconditional after cancellation | Subtracts 1→0 a second time; releases | Succeeds | Counter missing key 0 update, marker changed / UINT64_MAX |
| Claimed after cancellation | Claim receives 0; no subtraction | Rejects 16 | Both correct / 0 |
| Failure before cancellation | Claim receives 1; subtracts 2→1 | Rejects 16; cancellation rejects 125 | Both correct / 0 |

All sixteen cases per policy per guest follow these transitions. In trial zero,
initial counter 100, marker 1,000, parent +1, stored continuation +3 and bias 14
should give counter 104, marker 1,000 and read 118. Unconditional cleanup instead
gives counter 101, marker 1,003, continuation return 1,003 and read 115. The
attempted key 1 increment +5 never runs. Key 1 remains absent; key 0 remains
present and becomes inactive. All trials end at ready version 2 with inactive
group and submission ownership. Every trial takes/releases exactly **one**
reservation, including the corrupted cases: balanced totals do not establish
that access lasted through the last field use.

Only attempt: `results/proto-migration-access-publication-cancel-20261011-01/`.
Each guest executes 48 trials / 528 entries: 48 parents, 48 closures, 48 held
failed publication attempts, 48 cancellation attempts (32 claims, sixteen
rejections), 48 hold releases, 48 stored-continuation completions, 192 copy
attempts (48 migrations, 144 rejects) and 48 reads. All 48 first publications
succeed; all 48 second publications fail. Sixteen failed cleanups duplicate
cancellation, sixteen skip its owned contribution and sixteen claim first.
Native/JIT match 96 cases, 1,248 snapshots and 192 actor reports. The extractor
independently reconstructs every field, count, record and return, including the
observed unsigned wrap. First builds, both guests and first extraction pass;
timeouts, recursion misses and unexpected errors are zero. Positive source
return 7 reports real map error -7; source rejections remain distinct from TC
return zero and test syscall success.

Compiled maps hold 48-byte state, one 24-byte HASH record, 32-byte hold control
and two 160-byte reports. Queried properties and all 33 BTF fields/offsets agree.
Native uses the same C body with ordinary state and an actual kernel HASH map.
Its publication adapter returns libbpf's real kernel errno; its continuation
adapter reflects the native active-record store back into key 0. Adapter writes
are not source publications. Each native invocation has its own record snapshot.
Neither guest deletes key 0 or supplies a synthetic failure. Cancellation is an
explicit fixture operation claiming an in-flight contribution; it does not
cancel the kernel map helper. No actual Linux workqueue item is involved. The
bounded diagnostic hold uses inherited stock bpf_loop, without truncating
source work.

All 48 stock loads admit 468 BPF instructions / 2482 JIT bytes /
2 functions. Verification processes 1756 instructions,
115 total and 166 peak states at unchanged 1,000,000 work limit.
Complete level-two logs are 674851 bytes each within the inherited 16 MiB
logger. Saved translated/JIT bytes and function lengths match queried sizes.
Clang 18.1.3 builds native x86 and BPF `-mcpu=v3` at O2. C++ links the canonical
static libbpf archive in place. Archived [transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py)
changes only its host archive deadline 240→600 seconds, as in the earlier
transport retry; no verifier or hold limit changes.

The image is read in place from
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this experiment uses ordinary TC, maps,
atomics and stock verifier/JIT paths. Both boots report an unstable tracing
clock and switch to the global clock; those notices are retained in kernel logs
and `boot-notices.json.gz`. Neither reports WARNING, BUG or Oops. No timing or
product-kernel boot claim is made. Compressed sources, IR, objects, machine
bytes and all build/guest/verifier logs remain untracked and retained.

Removing one's contribution from the current count requires a unique cleanup
claim. These schedules exercise both cancellation-first and failure-first
ownership, with every second publication failing. Successful publication after
cancellation, retries, group reuse, other allocation failures, owner death,
source lock/RCU discipline, generated continuations, real workqueue drain,
whole-call quiescence and code retirement remain open. Counts are diagnostics,
not a product per-call charge. No compiler, kernel or verifier rule changes.
