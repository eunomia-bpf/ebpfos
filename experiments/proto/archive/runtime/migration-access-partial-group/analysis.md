# A failed sibling contributed completion work that did not exist

The [sibling test](../migration-access-siblings/README.md) stored both children
successfully and measured when their shared reservation could release. The
[earlier publication failure](../migration-access-publish-failure/README.md)
used two parents with separate reservations: releasing the failed parent's own
reservation preserved the other parent's access. Here one parent takes one
reservation for a group, successfully submits one child and fails to submit the
other. Releasing that group on failure also releases the successful child's
protection. These are different ownership cases.

The common C body reserves access, records one or two expected completions,
publishes key 0 and increments the counter. A second publication into the real
capacity-one HASH map fails -7. The three failure policies leave remaining=2,
subtract the failed child's contribution and release the entire reservation,
or subtract that contribution while retaining the reservation. The successful
continuation updates its saved counter offset, clears its active record and
subtracts one completion. It releases the group only on the last completion
and only if the group still owns its reservation. That ownership flag prevents
a second release in the intentionally premature-release policy; no count
underflow or wrap supplies the result.

| Policy | After publication failure | Early copy | After stored child completes |
|---|---|---|---|
| One-child control | No second attempt; remaining 1, access 4 | Rejects 16 after close=5 | remaining 0; release 5→1, copy succeeds |
| Keep failed child counted | remaining 2, access 4 | Rejects 16 | remaining 1; no active record, access 4 retained; copy/read reject 16 |
| Remove failed child and release group | remaining 1, access 0 | Close 0→1; copy succeeds, ready=2 | Saved offset increments marker; no second release |
| Remove failed child only | remaining 1, access 4 | Rejects 16 | remaining 0; release 5→1, copy/read match control |

Each policy has sixteen trials in each guest. All 48 second publications per
guest fail with actual helper/syscall status -E2BIG=-7, leave key 1 absent and
leave key 0 intact. The first publication and parent increment remain committed
even though the parent returns source error 7. No second child's increment is
expected: its record was never stored. Trial zero starts at counter 100 and
marker 1,000; parent +1 and successful child +3 should produce counter 104,
marker 1,000 and read 118 with bias 14. Keeping failed work counted preserves
those fields but blocks reading. Releasing the group early produces counter
101, marker 1,003, child return 1,003 and read 115. Failed-child-only cleanup
preserves the control's fields, child return and read despite the parent's
reported partial-submission error.

CPU 1 executes six separate entries per trial, returning between them: parent,
close, early copy, continuation, late copy and read. There are no diagnostic
holds or body loops. Native's `record_publish` uses the libbpf map-update syscall
wrapper; BPF uses the ordinary map-update helper. Both operate on actual fresh
kernel HASH maps, not injected failure values or a host model. Native executes
the same C body against native shared storage, reads the stored continuation
into its local buffer and reflects its completed direct record store through
the kernel map API. Compiled execution writes directly through the map value.
This serialized storage adapter does not implement the source operations or
supply native execution for a BPF step.

Each guest completes 64 trials / 384 entries, 64 successful publications,
48 failed publications and 64 stored continuations. It takes 64 reservations,
releases 48 and retains sixteen in the failed-count cases. There are 128 copy
attempts: 48 migrate and 80 reject; sixteen reads reject. Extra native adapter
updates are not source publications. The independent extractor reconstructs
all 768 events, record presence, counts and returns and compares exact
native/JIT histories. TC return zero and syscall success remain separate from
source errors 7/16. Actual map information records HASH key/value/capacity
4/24/1 in both guests, plus compiled ARRAY state/report values of 40/96 bytes.
All twenty BTF fields and offsets match their extents.

Only attempt: `results/proto-migration-access-partial-group-20261011-01/`.
Clang 18.1.3 compiles the body at O2 for native x86 and BPF `-mcpu=v3`; C++
links the canonical static libbpf archive in place. Separate Linux KVM guests
reuse [transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py) and the image at
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` (SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`).
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42; QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this fixture uses ordinary TC/map/atomic
verifier and JIT paths. Neither boot reports WARNING, BUG, Oops or unstable-clock notices. No timing or product-kernel boot claim
is made.

All 64 loads admit 273 BPF instructions / 1346 JIT bytes /
1 function; verification processes 412 instructions with
26 total and 26 peak states at the unchanged
1,000,000 work limit. Level-two logs are 100328 bytes each within the
inherited 16 MiB logger. Actual translated/JIT bytes and function lengths agree
with queried sizes. First builds, both guests and first extraction pass;
unexpected errors and recursion misses are zero. Executed sources, IR, objects,
machine bytes, identities, guest/verifier logs and extraction output remain
compressed and untracked.

This measures one real storage-capacity failure with serialized submission and
completion. It supplies neither an allocator-failure result nor concurrent
submission, cancellation, owner-death recovery, generated continuations, source
lock/RCU discipline, whole-call quiescence or code retirement. Two blocked copy
attempts are observed, not an infinite-hang claim. The group count is diagnostic;
no product per-call charge, compiler, kernel or verifier rule is changed.
