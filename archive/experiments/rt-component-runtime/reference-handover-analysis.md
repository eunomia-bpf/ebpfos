# Replace the accounting runtime while it owns waiting input and data

The actual compiled reference-management program can now be replaced while
the accounting component has no code loaded, one input waits and the runtime
owns the sole remaining object descriptor. Separate native/eBPF KVM passes eight
runtime replacements without changing any waiting-input, execution-record or
complete accounting-object byte. The replacement runtime then rotates the
descriptor, loads fresh source code, handles publication rollback and completes
the retained input once.

This applies the existing independent compiled handover to the original Linux
`vm_stat_account` component. It extends the preceding [storage rotation
step](storage-rotation-analysis.md), which kept its management program loaded,
and the earlier [allocator runtime replacement](percpu-runtime-analysis.md).
The generic product C loading, execution, drain, publication and removal
algorithms need no change. C fixtures compose those APIs; C++ prepares and
observes objects through libbpf's C API; Python orchestrates and extracts.

## Code, interfaces and retained ownership

The independent compiled owner loads each replacement's real instruction and
function descriptions, retains its descriptor, checks the BTF symbol/prototype
and supplied storage versions, closes entry admission, inspects the complete
runtime execution inventory, publishes and closes the old descriptor. Its
code and state are outside the graph being replaced. It contains no reference
to the changing manager's implementation or state map. The changing graph
contains the complete source-component reference, registration, input, storage
and descriptor-rotation policies.

Both runtime variants have the same actual BTF entry prototype and storage
layouts. Preparation reuses the existing manager state and diagnostic-hold
maps. The contract explicitly includes `rt_reference_data`,
`rt_reference_request` and `rt_runtime_hold`; both serialized contracts are
identical. This step changes code with compatible runtime storage, not the
runtime's own layout. The source component retains its separate BTF contract
and full private 1,216-byte `mm_struct`. Original provider objects are
byte-identical to the preceding admitted accounting/allocator providers.

Private per-invocation before/after markers verify which actual runtime variant
executes each management command, including the held call. They introduce no
shared reply field or source-body lookup. Every management command has an
execution reservation in the independent owner, ending after its actual return.
The original Linux source calls remain direct subprogram calls.

The C++ preparation wrapper now supports the accounting manager's two maps and
entry declaration as well as the allocator manager's existing map set. Native
oracle variants use the same C protocol with native syscall adapters. Compiled
execution invokes the actual descriptors loaded, published and closed by the
independent C owner. No native Linux entry bridge, new KOperation, compiler
pass, native-set declaration, verifier rule or budget is introduced.

## Separate KVM runs

Primary raw: `results/rt-reference-handover-20261013-02/`.
Native and compiled controller/workload return zero. Each guest performs:

| Observation | Count |
|---|---:|
| Actual runtime loads / closes / publications including bootstrap | 9 / 9 / 9 |
| Held runtime calls / replacements | 8 / 8 |
| Runtime drain/publication/entry/retirement refusals | 64 |
| Accounting component loads / closes / publications | 17 / 17 / 16 |
| Accepted / completed inputs | 145 / 145 |
| Original Linux source calls | 338 |
| Unexpected failures / unowned map losses | 0 / 0 |

Each trial first removes all accounting component and bootstrap descriptors,
then accepts one object-associated input with no source frame. Preparation
loads a compatible second runtime over the same state map. An actual old
runtime syscall is held on an affined worker. Closing its admission refuses drain,
publication, current-code retirement and new entry. After that syscall returns,
a fresh scan permits publication; a deliberately invalidated zero scan refuses.
A pending new-runtime reservation invalidates the old retirement scan but does
not execute old code. Another fresh scan permits closing the actual old runtime
descriptor. The new runtime remains callable and owns the same waiting input,
object descriptor and completed accounting.

The existing descriptor-rotation controls subsequently execute through that
replacement. Fresh source code loads over the same actual map, retains input
through partial registration rollback and commits the accepted pages once.
All 128 BusyBox-generated requests use object-associated registered dispatch.
The final claimed client input still retains data after its source frame and
component code end; independent completion permits final data removal without
source replay. Final counters remain 190/13/17/108. All nine management program
descriptors eventually close through the independent owner.

Regression raw: `results/rt-reference-runtime-layout-20261013-01/`.
Both guests pass 160 original allocator entries / 320 Linux calls, 26 source
entry loads/closes, nine complete source publications and nine runtime
loads/closes/publications. Four runtime replacements wait for held calls;
four wait for actual saved transaction continuations. Both generated allocator
layout directions, copy cancellation, registration rollback, unsupported
inverse refusal and pending-input handoff pass. The journal retains eight
held aborts/publications and sixteen refusals in each of its four command
categories. Every one of twenty-nine complete lifecycle streams matches
`results/rt-retention-runtime-20261013-02/` byte-for-byte.

[Eighty-one comparisons](reference-handover-differential.csv) comprise 52 fresh
native/eBPF stream comparisons and twenty-nine preceding allocator comparisons.
Source bytes and input/execution records compare in full. The existing runtime
control stream explicitly normalizes kernel-assigned descriptor fields; actual
descriptor/program/map identities remain in [metadata](reference-handover-metadata.csv).
Within each compiled primary guest, the manager-state map ID and source-object
map ID each remain constant across all runtime replacements. The native oracle's
manager state is its native C object and has no corresponding BPF state-map ID.

[Results](reference-handover-results.csv),
[32 retained-ownership observations](reference-handover-stages.csv),
[34 independent-owner observations](reference-handover-runtime.csv),
[owned source state](reference-handover-owned.csv),
[lifetime boundaries](reference-handover-lifetime.csv),
[descriptor rotations](reference-handover-rotations.csv),
[128 workload inputs](reference-handover-workload.csv),
[input records](reference-handover-inputs.csv) and
[registered entries](reference-handover-entries.csv) retain the key data.
Other extracts retain [cases](reference-handover-cases.csv),
[policy](reference-handover-policy.csv), [effects](reference-handover-effects.csv),
[held source calls](reference-handover-inflight.csv),
[allocator migrations](reference-handover-allocator-migrations.csv),
[allocator handover](reference-handover-allocator-handoff.csv),
[allocator runtime](reference-handover-allocator-runtime.csv),
[allocator journal](reference-handover-allocator-retention.csv) and
[CPU calls](reference-handover-allocator-cpu.csv).
Each of the twenty-eight CSVs is below 1 MB.

## Preparation and report recovery

Host attempt `results/rt-reference-handover-20261013-01/` builds the BPF units
but stops while compiling the controller: its new runtime owner/failure counter
was not initialized. [Attempt](reference-handover-attempts.csv) and compressed
compiler/failure logs retain the error. Controller initialization and the
unused legacy map helper are corrected before any guest in the successful run.
This is a host preparation failure, not a verifier rejection.

The allocator runner still named the previously deleted compiler/source pilot.
It now accepts compiler/component run options and restores only the selected
providers, native objects, contracts, named bitcode and workload from recent
retained work. The 130-request single-program workload is restored to this
runner's existing 128-request contract. No canonical input is copied or
whole-image batch reconstructed. Frozen compiler records and original provider
bytes remain unchanged; the twenty-nine preceding lifecycle streams still match.

An initial extraction assumed every verdict had a `failures` column. The
allocator registration report instead gives `residual_targets`. The corrected
extractor checks that field explicitly and retains the other full comparisons.
`report-error-01.log.gz` records the failed assumption. No guest rerun is needed.
Successful work archives stay compressed; the failed host work is archived and
its contents checked before expanded files are retired after publication.

## Admission, timing and scope

Both pairs use the in-place L1 Linux 7.1.8 #6 SMP PREEMPT image, clang/LLD
18.1.3, four CPUs / 1 GiB, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`, at
`.build/p-native-source-prototypes-20261013/image`. Frozen compilation uses
seven lowering stages and 23 plugins. Configured headers and libbpf are read
in place from `.build/v-container-kernel-check-20261012`.
[Context](reference-handover-context.csv),
[BTF contracts](reference-handover-contracts.csv),
[provider equality](reference-handover-providers.csv) and
[actual verifier logs](reference-handover-verifier.csv) retain the identities.
Both primary management variants process 7,993 instructions, source roots
371/359, independent owner 1,404. Regression management variants process
13,352/13,354. Every recorded work limit remains 1,000,000.

[Primary native/compiled medians](reference-handover-timings.csv): runtime
preparation 148.950/140.252 ms, publication 24.720/6.581 us, retirement
109.410/33.566 us. Source-component publication is 26.790/20.756 us and its
closed interval 509.375/709.524 us. These include management-entry reservation
and observation transport. [Ordinary workload intervals](reference-handover-ordinary.csv)
are 90.230/167.571 us, including all input/runtime boundaries, state reads and
reporting. They neither isolate direct source-call cost nor establish a latency
bound. Regression publication/retirement includes different held-continuation
diagnostics; zero source timing fields there mean unmeasured intervals.

[Native workload traces](reference-handover-trace.csv) describe BusyBox's kernel
paths separately from the private compiled source calls. This is a finite
runtime replacement with supplied private inventories and compatible layouts.
It establishes no general quiescence/discovery proof, arbitrary suspended-stack
transfer, complete Linux producer/alias closure, live entry patching or all-eBPF
boot. WK original admission and live BusyBox replacement gain stay zero for this
step. Raw remains compressed under the three cited roots; no whole-image batch
is launched.

```sh
python3 archive/experiments/rt-component-runtime/run_load.py --runtime-handover \
  --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a \
  --out results/NEW-ACCOUNTING-RUNTIME
python3 archive/experiments/rt-component-runtime/run_entry_set.py --runtime-handover \
  --completion-checks --defer-closed --pending-handoff --retention-ownership \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a \
  --out results/NEW-ALLOCATOR-RUNTIME
python3 archive/experiments/rt-component-runtime/extract_reference_handover.py \
  --run results/NEW-ACCOUNTING-RUNTIME --regression results/NEW-ALLOCATOR-RUNTIME \
  --attempt results/rt-reference-handover-20261013-01
```
