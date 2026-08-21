# Reversible split-v2 hot-publication result review

Date: 2026-08-21

## Verdict and bounded hypothesis

Independent result review accepted clean run
`split-hot-publish-final-20260821a` and the narrow hypothesis it tests.  For
one already-open tmpfs file on a four-vCPU real-KVM guest, a verified staged
split-v2 reader/writer pair can replace the active split-v1 pair in one new
component-graph epoch while two dedicated harness child processes continue to
complete ordinary `write(2)` and `pread(2)` calls.  The same transaction has a
reversible pre-commit failure cell that burns both candidate grants without
changing the active graph, source state, or counters.

This is decisive mechanism-correspondence evidence for the current RQ1
atomic-publication and concurrent-continuity obligation.  For RQ2 it is only a
single-file component-mechanism slice.  It is not whole-OS replacement,
cross-subsystem generality, retired-provider extinction under RQ3, a
third-party production-application result, or a performance result.

## Exact revisions and retained evidence

The accepted run records clean source trees at their already-pushed revisions:

- eBPFOS parent: `c10ff5cebbc8c2092721b1fc72627271018232cc`;
- ebpfos-linux submodule: `d06761cef8b7343b65db692e935a6f5ae2587428`;
- kernel release: `7.1.8-gd06761cef8b7`.

Raw evidence is retained at
`results/split-hot-publish-final-20260821a/`.  `status.json` records
`completed` with exit code zero.  The four-vCPU command is preserved in
`command.txt`.  Artifact and log identities are:

- kernel image SHA-256:
  `7b62fd58e6206e6d4ae02d512b4735f7aa5be44417c4f0abbb358b8b905e4dde`;
- initramfs SHA-256:
  `e9d2ad86a621a6193a8461ee3a27a2263e379a6766cb483c01be14b60b8b6cd1`;
- stdout SHA-256:
  `241dd9061bde4b29700454141647bd4c12222aec3eabf5d63c6d50c8acba0429`;
- empty stderr SHA-256:
  `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.

Clean committed preflight `split-hot-publish-preflight-20260821b` records the
same exact parent and kernel revisions and independently completed the same
gate.  It is retained corroboration, not a replacement identity for the
accepted final run.  No additional run was made for this review.

The earlier `split-hot-publish-preflight-20260821a` is a preserved host-build
failure.  It never entered KVM: its first and only failure was Make overriding
an environment-supplied `KERNEL_OUT`, which selected output stamped for a
different admission profile.  It contributes no runtime evidence.

## Transaction and linearization rule

The input-only publication request has no fallible userspace copy after its
linearization point.  Before that point the kernel closes the route gate,
drains admitted calls, refreshes the two private target images from the final
synchronized split-v1 source, and rechecks all transaction inputs: stable
route and graph identity, source epoch and frontier, source Alpha image, sealed
adapter, exact target program/map identities, target Alpha images, and each
role's exact least authority.  The unique linearization point is the serialized
commit that consumes both grants, installs both typed bindings, advances the
common graph epoch, records the publication frontier, and reopens admission.
There is no representable committed state containing one old and one new role.

Formal parent commit `818fd718ff664fd8d826e63cfe4d19acfe381f2c`
models the same transaction.  TLC 2.19 exhaustively checked the abstract trace
property and all 37 invariants over 528,204 generated and 227,232 distinct
states at depth 26.  Its hot-publication witness reaches rollback, explicit
candidate-ID close, source delta plus drain/refresh, one all-role commit,
old-role retirement, and new-role dispatch.  Seven reachability witnesses and
all 29 premise-removal mutants pass their expected gates.  In particular,
mutants reject partial-role publication, authority amplification, publication
without the final recheck, reopening before commit, and retirement before
drain.

## Failure and success observations

The pre-commit failure candidate is fully converted and Alpha-equivalent, then
the transaction returns `ECANCELED`.  The independent before/after oracles
require both grants `BURNED`, unchanged source-map hashes, graph epoch 4,
unchanged source route identities, frontiers, application-visible file state,
operation and dispatch counters, and an open acquisition gate.  The kernel
burns publication authority and releases its references; it does not destroy
the candidate program/map images while userspace owns their FDs.  The harness
then explicitly closes those FDs and observes all four candidate BPF IDs
retire with `ENOENT`.

On success both grants become `CONSUMED` and the complete reader/writer pair
moves from source epoch 4 to target epoch 5.  Publication occurs at frontier
16,458.  The final covered state is 18,449,248 exact bytes at frontier 18,452,
with split-v2 reader program/map ID 12/12 and writer program/map ID 13/13.  Both
2 KiB role maps reconstruct the same exact byte history and sequence under the
previously checked Alpha function; the synchronized 1 KiB split-v1 images
remain exact at the captured publication frontier.

Two dedicated `fork(2)` workers share the already-open file descriptor.  The
append worker completes 1,024 ordinary 96-byte `write(2)` calls and the read
worker completes 1,024 ordinary 96-byte `pread(2)` calls.  Each worker starts
before the publication ioctl begins and finishes after it returns.  The final
file-status oracle checks exact visible bytes and sequence plus exact read and
write call/byte deltas; the target-map Alpha oracle checks the same accumulated
byte history.  Absolute final dispatch snapshots are old reader/writer
`17,980/43` and new reader/writer `1,994/985`.  After userspace closes the old
role FDs, all four old split-v1 BPF IDs return `ENOENT`; one later ordinary read
and append leave the old snapshots exactly unchanged while new dispatch grows
by `2/1`.  Native read/write body counters have zero delta over the covered
interval.

The accepted end-of-test summaries are:

```text
EBPFOS_SPLIT_HOT_PRECOMMIT_ROLLBACK_PASS result=ECANCELED grants=BURNED,BURNED alpha_exact=1 source_maps_mutated=0 graph_epoch=4 graph_mutated=0 counters_mutated=0 gate=BPF_OPEN reader_prog=20 reader_map=20 writer_prog=21 writer_map=21 user_closed_fds=1 ids_destroyed=4
EBPFOS_SPLIT_HOT_PUBLISH_PASS source_epoch=4 target_epoch=5 publish_frontier=16458 final_frontier=18452 bytes=18449248 grants=CONSUMED,CONSUMED reader_prog=12 reader_map=12 writer_prog=13 writer_map=13 drained=0 pair_swap=atomic mixed_roles=0
EBPFOS_SPLIT_HOT_CONTINUITY_PASS append_ops=1024 read_ops=1024 exact_bytes=1 exact_accounting=1 append_span=1 read_span=1 publish_ns=831986870 append_max_ns=831952580 read_max_ns=831810490 old_dispatch=17980,43 new_dispatch=1994,985 old_ids=ENOENT zero_later_old_calls=1 native_delta=0
```

These are end-of-test summaries of assertions already performed in userspace,
not a per-call event trace.  In particular, `mixed_roles=0` is a constant
verdict field.  Atomicity rests on the checked admission-lock/epoch mechanism,
the input-only commit semantics, and exact before/after graph and role oracles;
the marker is not independent runtime evidence that tags every call with its
observed role epoch.

The historical E3 forensic marker is present, recovery completes, and the run
ends with `EBPFOS_TEST_PASS`.  The independent guest TSC/watchdog instability
warning recurs at 4.448647 seconds; no required marker or oracle is absent.

## Required limits on interpretation

Both clean runs report `drained=0`; the corroborating preflight publishes in
813,973,900 ns and the accepted final in 831,986,870 ns.  They therefore do
not exercise a nonzero set of in-flight old-role calls at drain.  The workers'
maximum syscall latencies, 813,771,670/813,777,760 ns in preflight and
831,952,580/831,810,490 ns in final, span essentially the same roughly
0.814--0.832 second gate-closed window.  The supported claim is application
continuity and successful syscall completion across a blocking cutover.  This
is not zero-downtime, no-pause, wait-free, or latency-performance evidence.

The workers are purpose-built harness child processes, not an unmodified
third-party production application.  The experiment covers one tmpfs file and
one split-v1-to-split-v2 reader/writer pair.  `ENOENT` plus unchanged later
dispatch proves retirement and zero subsequent use only for that exact old
role pair over the measured interval.  It does not establish RQ3 extinction,
all-file replacement, another subsystem, or whole-OS completion.

## Boundary and next obligations

The result supports concurrent atomic publication correspondence for the
covered RQ1 transaction and a bounded RQ2 file mechanism; it closes nothing
beyond that boundary.  The immediate engineering obligation is to extract the
verified source/target recheck, gate rollback/burn, pair lifecycle, typed-role
comparison, and all-role epoch commit rules into a shared typed component-graph
publication primitive while preserving this file behavior.

The next new runtime experiment should add evidence absent here, rather than
repeat this run: either deterministically publish with at least one acquired
old-role call that must drain, or record numeric runtime epoch-tagged role
observations.  The smaller, higher-value choice should be selected only after
the shared primitive exposes the relevant state without weakening the unique
linearization point or authority rules.
