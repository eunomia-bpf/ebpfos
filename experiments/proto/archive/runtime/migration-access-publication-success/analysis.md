# Successful publication after cancellation escaped pending accounting

The [previous prototype](../migration-access-publication-cancel/README.md)
measured two cleanup actors after real publication failure. Successful
publication after cancellation remained open. The
[earlier cancellation prototype](../migration-access-cancel/README.md) concerned
an already-published continuation's field access. This experiment measures
cancellation during submission, followed by real successful publication or
refusal before the publication helper is called.

The parent takes one reservation (version 0→4), publishes key 0, increments the
counter and returns. Closing admission changes 4→5; initial copying rejects 16.
CPU 2 successfully compares/increments pending 1→2, marks submission ownership
one and holds before publication. In the first two policies, CPU 1 claims
submission ownership 1→0 and subtracts pending 2→1. It leaves key 0 active and
access held. Copying while the producer is held rejects 16.

Publishing anyway now inserts key 1 successfully into the capacity-two HASH
map. Its pending contribution was already removed. Key 0 updates the counter,
subtracts pending 1→0 and releases access 5→1 although key 1 is active. Copying
swaps the counter and marker. Key 1 uses its saved old offset, updates the marker
and subtracts pending 0→18446744073709551615. Copying and the wrong-field update
precede the unsigned underflow; wrapping the count did not permit copying.

Claiming publication after the hold instead compares submission ownership
1→2 and receives zero. Cancellation won, so submission rejects 125 before
calling the map helper. Key 1 stays absent. Key 0 completes, releases access and
copying succeeds; attempting the absent second record rejects 125. In the third
policy, the producer claims 1→2 **before** holding. Cancellation's comparison
1→0 receives two and rejects 125 without removing any contribution. Publication
then succeeds. Key 0 subtracts 2→1 and retains access, so intervening copying
rejects 16. Key 1 updates the counter, clears its submission ownership,
subtracts 1→0 and releases; final copying succeeds.

| Policy | Cancellation / publication | Copy between completions | Final result |
|---|---|---|---|
| Publish after cancellation | Cancellation removes contribution; key 1 really inserted | Succeeds with key 1 active | Marker changed, counter missing published update, pending UINT64_MAX |
| Claim after cancellation | Cancellation wins; helper skipped | Succeeds after sole published work finishes | Correct admitted update; pending 0 |
| Claim before cancellation | Cancellation rejects 125; key 1 really inserted | Rejects 16 | Both updates correct; pending 0 |

All sixteen trials per policy per guest follow these transitions. Trial zero
starts at counter 100, marker 1,000, parent +1, key 0 +3 and attempted key 1 +5.
Publishing after cancellation gives counter 104, marker 1,005, key 1 return
1,005 and final read 118 with bias 14. The published +5 should also have reached
the counter. Claiming after cancellation legitimately leaves that record absent:
counter 104, marker 1,000 and read 118. Claiming first preserves both published
updates: counter 109, marker 1,000 and read 123. All finish at ready version two,
with every present record inactive and group/submission ownership zero. Each
trial takes/releases one reservation, including the corrupted cases.
The inherited `descendant_delta` CSV column denotes attempted key 1's increment;
this record is a second submission while key 0 remains pending, not work
published by a completing continuation.

Only attempt: `results/proto-migration-access-publication-success-20261011-01/`.
Each guest executes 48 trials / 576 entries: 48 parents, 48 closures, 48 held
submissions, 48 cancellation attempts (32 wins, sixteen refusals), 48 hold
releases, 96 continuation attempts (80 complete, sixteen missing-record
refusals), 192 copy attempts (48 migrations, 144 refusals) and 48 reads.
All 48 parent publications and all 32 attempted second publications succeed.
Sixteen second submissions skip the helper after a failed ownership claim;
map_status zero there is not evidence of insertion. The report's explicit
publication-attempted field, key absence and published flag distinguish it.
Native/JIT match 96 cases, 1,248 snapshots and 192 actor reports. The extractor
reconstructs every record, count, field and return. First builds, both guests
and first extraction pass; timeouts, recursion misses and unexpected errors
are zero. Source returns 125 and 16 remain distinct from TC return zero and
test syscall success.

Compiled maps hold 48-byte state, two 24-byte HASH records, 32-byte hold control
and two 168-byte reports. Queried properties and all 34 BTF fields/offsets agree.
Native runs the same C body with ordinary state and an actual kernel HASH map.
Its publication adapter calls libbpf's kernel map API; its continuation adapter
reflects the native active-record store back into the map. Adapter writes are
not source publications. Each invocation has its own record snapshot. No
synthetic publication success or record deletion is used. Cancellation is an
explicit fixture operation; it does not cancel a kernel map helper or actual
Linux workqueue item. The inherited bounded diagnostic hold uses stock bpf_loop
and does not truncate source work.

All 48 stock loads admit 507 BPF instructions / 2663 JIT bytes /
2 functions. Verification processes 1679 instructions,
126 total and 172 peak states at unchanged 1,000,000 work limit.
Complete level-two logs are 698475 bytes each within the inherited 16 MiB
logger. Saved translated/JIT bytes and function lengths match queried sizes.
Clang 18.1.3 builds native x86 and BPF `-mcpu=v3` at O2; C++ links the canonical
static libbpf archive in place. Archived [transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py)
changes only its host archive deadline 240→600 seconds as in the earlier
transport retry, without changing verifier or hold limits.

The image is read in place from
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this uses ordinary TC/map/atomic/helper
verifier and JIT paths. Both boots report unstable tracing clocks and switch
to the global clock; notices remain in kernel logs and `boot-notices.json.gz`.
Neither reports WARNING, BUG or Oops. No timing or product-kernel boot claim.
Compressed sources, IR, objects, machine bytes and all logs remain retained.

Cancellation-first prevents publication in the measured claim protocol;
publication-first refuses cancellation and retains accounting until completion.
Failures after a publication claim, retries, multiple simultaneous submissions,
group/ownership-word reuse, owner death, source lock/RCU discipline, generated
continuations, real workqueue drain, whole-call quiescence and code retirement
remain open. Counts are diagnostics, not a product per-call charge. No compiler,
kernel or verifier rule changes.
