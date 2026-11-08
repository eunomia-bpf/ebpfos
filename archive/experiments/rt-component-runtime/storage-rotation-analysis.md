# Rotate owned storage while all component code is absent

The compiled runtime now rotates its independent map descriptor without ending
the object's lifetime. It acquires a replacement before closing the old
descriptor, then publishes the fresh ownership handle under the writer used by
object-associated input acceptance and data removal. This is needed when no
component program or bootstrap descriptor retains the object. The earlier
release-then-acquire fixture remains valid because active code holds another
reference; that sequence alone cannot serve the absent-code case.

Product C implements `ebpfos_storage_rotate` in `storage_arrivals.c`. Its five
arguments supply the inventory, serialized data owner, current reference,
distinct spare reference and expected ownership handle. A stale command refuses
before acquisition. Acquisition failure preserves both references. If the old
close fails, the old reference remains current and the acquired spare remains
explicitly owned, allowing cleanup before retry. Success transfers the spare
into the current reference and clears the spare. No descriptor is left in a
temporary local record on an error return. This acquires descriptor ownership;
it grants no pointer, field or layout authority.

The selected component remains the admitted original Linux `vm_stat_account`,
called by exec, brk, mmap and unmapping. Its private full 1,216-byte `mm_struct`
retains four owned accounting fields. The two source providers are unchanged,
compatible-layout versions with direct source calls and two typed runtime
exports of one Linux function. No new compiler pass, native-set entry,
KOperation, kernel image, verifier rule or budget is introduced.

## Separate KVM test

Primary raw: `results/rt-storage-rotation-20261013-01/`.
Both native and compiled controller/workload return zero. Each guest completes
145 accepted inputs once, 338 original Linux source calls, 17 loads/closes and
16 publications, including actual held old source calls during switching.
All 128 BusyBox-generated requests use registered, object-associated dispatch.

In each of eight absent-code periods, one accepted input is waiting, no source
frame remains, and all component and bootstrap descriptors have closed. The
runtime owns the sole remaining object descriptor. Rotation preserves every
input byte, execution-record byte and complete object byte at all thirteen
observed boundaries. Fresh compatible code subsequently loads over the same
actual map, retains input through partial registration rollback and completes
that input through original source exactly once.

| Rotation observation per guest | Count |
|---|---:|
| Successful absent-code rotations | 8 |
| Missing-map acquisition / exhausted-handle refusals | 8 / 8 |
| Failed old close with visible owned spare / spare cleanup | 8 / 8 |
| Occupied spare refusals | 8 |
| Stale rotation/release/removal/scan commands | 40 |
| Total independent descriptor acquisitions / releases | 25 / 25 |
| Unexpected failures / unowned map losses | 0 / 0 |

The missing-map and invalid-close controls deliberately alter private copies of
the current reference. They exercise real kernel ENOENT/EBADF returns while the
actual current reference stays intact. Capacity uses an exhausted private owner
copy. These are explicit failure inputs, not naturally occurring failures of
valid live metadata or new Linux entry contracts. Failed close consumes one
fresh handle and retains its acquired descriptor in the spare. An occupied
spare refuses overwrite; explicit release closes it, and duplicate cleanup
refuses. The subsequent successful rotation has another fresh handle and closes
the actual old descriptor only after acquisition. Both current and spare map
IDs are checked through the actual kernel descriptor interface.

Old ownership handles cannot close the replacement. A saved data scan names the
previous ownership handle and refuses even when supplied the fresh handle.
A new complete scan still sees the pending input and refuses destruction.
All actual map IDs remain constant within each guest. Numeric descriptors are
recorded separately; full source-state comparisons exclude timing and
kernel-assigned identities from the outset, rather than projecting a failed
comparison. The independent client input at the end retains data after its
source frame and code have ended. Completion without source replay permits a
fresh final data removal. Final counters remain 190/13/17/108.

Regression raw: `results/rt-storage-rotation-layout-20261013-01/`.
Separate native/eBPF guests pass 292 original allocator calls, 11 loads/closes,
ten publications and ten registered inputs. Both generated 32/40-byte BTF
layout directions, two pending-input handoffs, two copy cancellations, partial
registration rollback and unsupported inverse refusal pass. The journal retains
eight held aborts, eight held publications and 64 competing refusals. All sixteen
compared allocator lifecycle streams, including the main verdict, match
`results/rt-pcpu-registered-direct-20261013-01/` byte-for-byte.

[Fifty-one complete-stream comparisons](storage-rotation-differential.csv)
comprise 35 fresh native/eBPF comparisons and sixteen preceding allocator
comparisons. [Results](storage-rotation-results.csv),
[104 rotation observations](storage-rotation-stages.csv),
[87 broader lifetime observations](storage-rotation-lifetime.csv),
[128 workload requests](storage-rotation-workload.csv),
[input records](storage-rotation-inputs.csv),
[registered entries](storage-rotation-entries.csv),
[actual metadata](storage-rotation-programs.csv),
[owned state](storage-rotation-owned.csv) and
[source field offsets](storage-rotation-layout.csv) retain the evidence.
Other extracts retain [source cases](storage-rotation-cases.csv),
[policy](storage-rotation-policy.csv), [effects](storage-rotation-effects.csv),
[held calls](storage-rotation-inflight.csv),
[allocator migrations](storage-rotation-allocator-migrations.csv),
[allocator handoff](storage-rotation-allocator-handoff.csv) and
[journal retention](storage-rotation-allocator-retention.csv).
Every CSV is below 1 MB. Both builds, guest pairs and extraction pass on their
first attempt; no failure or counterexample is withdrawn.

## Admission and measurements

The in-place L1 image is Linux 7.1.8 #6 SMP PREEMPT, clang/LLD 18.1.3,
four CPUs / 1 GiB, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`, at
`.build/p-native-source-prototypes-20261013/image`. The frozen project compiler
has seven lowering stages and 23 plugins, restored from selected retained
members. Configured headers and libbpf are read in place from
`.build/v-container-kernel-check-20261012`. No canonical IR, BTF or image is
copied. [Context](storage-rotation-context.csv),
[provider equality](storage-rotation-providers.csv) and
[actual admission](storage-rotation-verifier.csv) record the inputs and logs.
Primary manager work is 7,710 instructions; source roots remain 371/359.
Allocator manager work remains 11,668. Every recorded limit is 1,000,000.

[Native/compiled primary timing medians](storage-rotation-timings.csv):
rotation 1.455/2.865 us; publication 0.260/1.500 us;
closed-to-publication 351.998/386.584 us;
old retirement 83.243/72.612 us; absent activation 0.275/1.530 us.
[Ordinary intervals](storage-rotation-ordinary.csv) are 31.946/43.501 us,
including input acceptance, selection, completion, transport, full state reads
and reporting. Rotation runs only on the owner's descriptor-management path;
it adds no lookup or bookkeeping to the original source calls. These whole-entry
intervals do not isolate ordinary-call overhead or establish latency bounds.
Allocator publication timings include retained-journal diagnostic holds.

[Native workload traces](storage-rotation-trace.csv) describe BusyBox paths
separately from the private compiled source executions. This bounded test does
not discover real Linux aliases, external producers, contexts or layout users,
prove general reclamation or patch live Linux entry sites. WK admission and live
BusyBox replacement gain remain zero for this runtime step. Complete source
closure and live entry publication remain open. Raw outputs stay compressed
under both cited roots; the runner never launches a whole-image batch.

```sh
python3 archive/experiments/rt-component-runtime/run_load.py --storage-rotation \
  --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a \
  --out results/NEW-ROTATION
python3 archive/experiments/rt-component-runtime/run_load.py --registered-direct \
  --registered-handoff --program-retention \
  --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a \
  --out results/NEW-ALLOCATOR-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_storage_rotation.py \
  --run results/NEW-ROTATION --regression results/NEW-ALLOCATOR-REGRESSION
```
