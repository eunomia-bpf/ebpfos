# A copied transfer record could close a queued lease and an unrelated resource

The shared cold delegation API now rejects a transfer record copied within its
creating thread, before either descriptor release or acknowledgement I/O. The
old code checked only the creator TID. A shallow copy therefore owned the same
numeric descriptor twice: releasing the copy closed the original outgoing
lease; after descriptor reuse, releasing the original closed an unrelated file.
The host and actual KVM component-lease controls both reproduce this failure.
[Alias outcomes](../../archive/experiments/rt-live/transfer-alias-20261019-01-data/aliases.csv),
[host reproduction](../../archive/experiments/rt-live/transfer-alias-20261019-01-data/host-aliases.csv).

**Four KVM boots: two diagnostic old-code boots and two accepted fixed-code
boots.** The fixed separate-native/compiled SQLite pair passes 20 CLI batches /
1,080 query results, with two concurrent process groups sharing one actual inode.
Twenty transfer checks pass over four real outgoing component leases. Existing
runtime exports stay **2**, new linked names **0**, per-call cost **unmeasured**.
Full PoCs 5/6 remain unaccepted. This repairs a real ownership failure in the
shared framework; it does not close the native lower-VM writer or establish a
new application benefit. [Summary](../../archive/experiments/rt-live/transfer-alias-20261019-01-data/summary.csv).

## Actual failure and the generic repair

The host control uses a real memfd and private pipe, with no BPF execution.
Before: copied release returns 0, the original pin disappears, a second memfd
reuses its number, and original release closes that unrelated resource too.
After: copied release returns EXDEV, the pin survives, original release succeeds,
and the unrelated resource survives. Nine delegation controls include same-thread
release, same-thread acknowledgement consumption, stale copies after reuse,
cross-thread/fork ownership, pending trials, malformed messages and closed peers.

The private outgoing record now carries its begin address as well as its creator
TID. Both finish and release validate those before touching a descriptor or
reading an acknowledgement. The address check protects the observed descriptor
ownership bug; it is not a program provenance or verifier-admission mechanism.
The original record retains the outgoing lease until valid acknowledgement or
explicit post-drain release. A copy remains invalid even after the original
record is released and its descriptor number is reused.

This private cold C record grows **8→16 bytes** on the x86-64 clients. Clients
must rebuild and initialize fresh records; a live record must remain at its begin
address through release. There is no live-record migration or old-layout
interoperation claim. The 20-byte task-selection owner, offer/ack wire records,
kernel state layouts and ordinary component-call path are unchanged. The API's
existing serialized-owner/no-asynchronous-cancellation preconditions remain.
No verifier rule, budget, native permission, registration or KOperation changes.

## KVM reproduction on a real component graph

Both workload binaries contain identical new fault controls and use the same
retained image, original/eager component objects, controller, managers, database
and CLI. The only source difference between them is the outgoing-lease header.
The common `tools/rt.py run` command loads and checks the complete catalogues,
links fresh versions after process launch and uses ordinary `offer_view`.
The existing SQLite plan adds `--transfer-alias`; no alternate runner or
per-function adapter is introduced.

For the old-code compiled guest, the root queues a real component-view descriptor
for a blocked worker. The copied record closes that lease; the original then
closes the unrelated memfd at the reused number. The worker is never released
to import that broken queued capability. The workload exits 99 before application
batches. The controller's subsequent offer returns EPIPE, then ENOTCONN; join
reports its real failed status. The public checker rejects the run. These two
boots, including their completed native arm, receive no accepted application,
benefit or repaired ownership credit. Other roots still retain the code graph;
this is not an observation of physical code reclamation or execution through
an invalid capability.

The failure path still restores native selection, drains descendants, releases
its one retained controller offer lease and observes all eight candidate program
IDs absent. Keeping those successful cleanup observations does not relabel the
failed workload a pass. [Both final lifetime sets](../../archive/experiments/rt-live/transfer-alias-20261019-01-data/lifetimes.csv),
[boot census](../../archive/experiments/rt-live/transfer-alias-20261019-01-data/boots.csv).

In the fixed compiled guest, each of four transfers checks:

- A copied record cannot release the queued outgoing lease.
- Once the worker imports it, a copied record cannot consume its real ACK.
- The original finish consumes that ACK and releases its private pin.
- A stale copy cannot release an unrelated memfd at the reused number.
- A stale copy cannot read the already-completed acknowledgement channel.

All 20 checks pass. Native Linux performs the same real application workload in
a separate boot; its alias-control table is empty because it publishes no BPF
view. No native synthetic handle receives compiled component-execution credit.

## Real callers and bounded shared-state checks

Both persistent SQLite groups retain the same 67,268,608-byte read-only inode
within each guest and run the packaged CLI unchanged. Fresh original/eager
versions 3/4 contain both mmap and munmap exports. The root closes its own view
owner; the controller unlinks, commits and retires all eight producer candidates
before releasing CLI batches. Independent receiver leases retain the graphs.
Final join drains the complete owned tree and all eight program-ID lookups
return ENOENT. This checks reference release, not physical JIT-page reclamation.
[Shared journal](../../archive/experiments/rt-live/transfer-alias-20261019-01-data/live/named-commands.csv).

The accepted pair passes **20 CLI batches / 1,080 query results**, 64 compatibility
checks, 36 unmap checks, 64 failed-open/retry checks, eight worker offer/trial rows,
four exact stdout/hash comparisons and ten positive paired overlap windows.
The compiled guest records **1,208 compiled calls**, including **1,136 ordinary
CLI/loader calls**, through both exports, both groups and actual versions 3/4.
Initial prepared versions 1/2 remain separately attributed to setup/worker
controls. [Checks](../../archive/experiments/rt-live/transfer-alias-20261019-01-data/checks.csv),
[actual entries](../../archive/experiments/rt-live/transfer-alias-20261019-01-data/entry-attribution.csv).

Representation and source prototypes remain checked on the real image. Native
lower VM code still supplies mutable locking, ownership, callbacks and final
reference handling. Selection remains cooperative at idle worker boundaries.
Kernel-worker/IRQ interleavings, arbitrary held compiled frames, automatic
layout migration, joint shared-write inversion and two independent compiled
mutable algorithms remain unaccepted. The earlier 4.88%/5.37% bounded benefit is
a separate cohort; there is no new price or per-call timing study here.

## Inputs, host controls and replay

Raw: `results/rt-transfer-alias-20261019-01/`. The image remains SHA256
`353d4ca3cbd1408864b5ea2d4334862bf906579ec82a4960ff2138ff0789f2b2`,
Linux 7.1.8/kernel `28f4a530b0`, FILE_LOCKING=y, CONFIG_NET=n, with the unchanged
inherited 2,048-subprogram ceiling versus upstream 256. Component programs and
entry tools are retained matching-image artifacts originally built with the
frozen `9155326fe` compiler; no new source admission is inferred from reusing them.
The two native C applications are rebuilt with Clang 18.1.3 and the same retained
libbpf. Their SDK tools headers remain kernel `3280041e0`; complete retained
runtime UAPI headers are recorded separately from the running image.

An initial application build selected `tools/include/uapi`, whose asm facade
referenced absent `tools/arch` headers. Its actual build failure starts no guest.
Using the complete retained runtime UAPI include tree repairs that packaging
input. Both final builds use that same tree. All **48 selected host controls run:
47 pass, one skips** because its historical fixed-path manager ELF was retired.
The skipped host layout test is not a pass; actual manager load and shape checks
run in KVM. Exact commands, build diagnostics, source forms, binaries, images,
SDK/library inputs and all four serial streams are retained.

```sh
python3 experiments/rt-live/transfer-alias/analyze.py \
  --raw results/rt-transfer-alias-20261019-01 --out /tmp/rt-transfer-alias-readback
```

Input/output archives and every core CSV receive SHA/CRC and exact reader
readbacks before scratch retirement. Output replay uses no guest or compiler;
each CSV stays below 1 MB.

Landed runtime/evidence: `80ba5c027`. After push, retired 7,590
own regular files/4 symlinks (226,785,545 logical bytes).
All 20 core CSVs reproduce exactly from SHA/CRC-checked outputs.zip before and
after deletion with zero new compiler/KVM calls. Input/output bundles remain;
two RT roots remain, each below 3GB. The largest inactive RT output archive,
prior groups-writers outputs.zip (2,136,733 bytes), was
also retired after 12 exact core CSV readbacks. Its inputs.zip,analysis and
extract remain; complete prior raw-output replay is no longer available.
[Retirement](../../archive/experiments/rt-live/transfer-alias-20261019-01-data/retirement.csv).
