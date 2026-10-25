# Cancellation after an export change

The compiled migration runtime now reverses the transaction's applied export
changes before cancellation releases its inventory writer. An inverse that
cannot be applied leaves the old graph closed and the writer reserved. The
compiled migration driver also cancels its prepared candidate after a
publication validation error, including an error after all object copies.

## Observed counterexample and change

`results/rt-migration-cancellation-20261012-01/` runs the previous cancellation
implementation in separate native and eBPF KVM guests. Two original min/max
callers finish while admission is closed. All three current objects are copied
into inactive storage. The real compiled `ebpfos_effect_apply` changes the first
export, then returns ESTALE on the second export's deliberately stale saved
value. The owner cancels through `ebpfos_migration_abort`.

The previous abort marks the cursor aborted and releases the writer without
inspecting the ledger. Both guests reopen the old graph with the first export
still naming the candidate. An old min entry returns ESTALE; an old max entry
executes two original Linux calls. The six complete observations and six source
calls match. `unsafe_reopens=1` is the expected counterexample, not a successful
replacement claim. The combined publication path already reversed this failure;
the observed gap is its public cancellation path after a separately returned
ledger failure.

`runtime/link/compiled/migration.c` now takes the transaction's ledger and migration
domain in abort. Under the still-reserved writer it validates and reverses the
applied ledger prefix. Only successful reversal, or an already reversed ledger,
permits the cursor to become aborted and the writer to be released. No source
object is restored from an earlier snapshot. The API remains within five BPF
arguments. Its owner must supply the exact transaction ledger; this interface
does not discover the owner or recover a dead owner.

The compiled driver uses the same abort on copy failures and on publication
validation failures. If publication cannot reverse an applied effect, another
cancellation attempt also refuses; returning an error does not reopen the graph.
Incomplete publication through the lower-level API still retains the reservation
so its owner can finish missing copies or cancel explicitly.

## Fixed execution

`results/rt-migration-cancellation-20261012-02/` prepares the same two resident
code/type graphs and performs eight alternating forward and reverse trials.
Each trial drains two held original-source callers, copies three current objects,
and executes a first-export write followed by second-export refusal. A test-only
change to that applied record's expected target makes its inverse unavailable.
Cancellation, publication and reopening refuse while the writer remains odd and
admission remains closed. Eight denied entries leave all observed bytes unchanged.

The test repairs only its injected journal word. Cancellation then reverses the
actual first export, retains active post-drain objects, releases the writer and
keeps admission closed. A stale cancellation refuses. Both old min and old max
execute after explicit reopening. A subsequent compiled driver invocation copies
all objects but supplies the predecessor's publication ledger: validation refuses,
and the driver cancels the actual prepared candidate. A fresh attempt copies the
current state and publishes the new code, layout and exports in one epoch.

Per guest:

| Measurement | Count |
| --- | ---: |
| Complete storage observations | 81 |
| Per-object observations | 243 |
| Original Linux source calls | 112 |
| Explicit cancellations with reversal | 8 |
| Unavailable-inverse refusals | 8 |
| Publication validation aborts | 8 |
| Successful later publications | 8 |
| Denied entries | 192 |
| Unsafe reopenings / unexpected failures | 0 / 0 |

Native and eBPF match every normalized control, journal and source-storage byte.
Only actual loaded program/export identifiers are replaced with their prepared
version/member names. The independent extractor checks current active fields
across cancellation, reservation during failed undo, all retained fields before
new calls, and whole-version source-call tags.

Both syscall roots admit on the existing L1 Linux 7.1.8 image with LLVM 18.1.3
and the frozen 23-stage project pipeline. The manager processes 5,736 instructions;
the worker processes 5,776, each at the unchanged 1,000,000 limit. The worker
remains 1,583 BPF instructions and 7,004 JIT bytes, the same as the preceding
layout measurement. This change adds no checks inside the original ordinary
min/max bodies. It does not remeasure ordinary-call timing.

| Eight-sample elapsed time, ns | Native min / median / max | eBPF min / median / max |
| --- | --- | --- |
| Successful cancellation including inverse | 60 / 65 / 130 | 330 / 375 / 380 |
| Fresh three-object migration and publication | 140 / 160 / 200 | 450 / 475 / 540 |

The compiled measurements include a BPF test-run syscall; native measurements
invoke compiled C directly. These are small fixture samples, not latency bounds
or a comparison of complete native/eBPF kernel services.

## Regression and scope

`results/rt-migration-cancellation-20261012-03/` repeats the preceding layout
history with the changed runtime: eight publications, 97 complete observations,
112 source calls, sixteen copy/publication aborts, four checked-inverse refusals
and 256 denied entries match native, with no unexpected failures. The real
old-layout caller importing a new-layout export still refuses typed ELF linking.

The guests use the existing image in place:
`.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
Raw inputs, verifier output, serial logs, state tables, timings and work archives
are compressed under the three cited runs. The native guest executes the original
selected Linux functions in a test process; canonical NET=n excludes the actual
TCP/RxRPC callers. The eBPF guest executes only admitted BPF roots, with no native
fallback. All runtime policy is project-compiled C. No kernel change, whole-image
batch, canonical image/IR/BTF copy, verifier budget change or call-path rewriting
is used.

This remains a private three-object, pointer-free layout domain with explicitly
known task entries. The damaged inverse is fault injection into a real applied
journal; the test does not establish arbitrary asynchronous interruption or
owner-death recovery. Min/max has no source callback/timer/work registrations.
General reference rebasing, all-context integration, independently published
cross-program direct calls, code/storage retirement and source registration
idiom coverage remain open. Both code and storage versions remain allocated.

The [README](README.md) gives reproduction commands. [Key data](cancellation.csv),
[object state](cancellation-cases.csv), [complete storage](cancellation-storage.csv)
and [timings](cancellation-timings.csv) are committed extracts; raw stays untracked.
