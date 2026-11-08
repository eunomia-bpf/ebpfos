# Accept work while the accounting runtime is closed

A stable compiled C entry now accepts object-associated scalar operations while
the reference-management runtime is closed and an actual old runtime call remains
in flight. It shares the existing typed input inventory and calls the product
`ebpfos_storage_arrival_accept` directly, without entering either replaceable
manager. The new manager subsequently loads fresh accounting code, handles
registration rollback and completes each parked operation once through original
Linux `vm_stat_account`.

This extends [runtime replacement](reference-handover-analysis.md), whose
requests arrived through open runtime admission. The generic product acceptance,
execution, publication and storage algorithms need no change. The new C fixture
provides the stable syscall test boundary; C++ prepares and observes its object
through libbpf; Python builds and reports. Original source calls remain direct
subprogram calls. No native entry bridge, new KOperation, compiler pass,
native-set declaration, kernel image or verifier rule/budget is introduced.

## Ownership through the closed interval

Before runtime replacement, the accounting component has no code loaded and its
independent descriptor retains completed state in the same private 1,216-byte
`mm_struct`. Input zero is already waiting. Prepare the new management program,
hold an actual old management call and close runtime admission. A new management
reservation returns EAGAIN; the stable entry accepts input one anyway, with its
operation, flags, page count and unique acceptance retained under the source
inventory writer. A duplicate offer returns EBUSY and preserves that record.

The stable entry and both managers share the actual state map. C++ BTF extraction
records their shared `rt_reference_data` layout; orchestration checks that version
before guest loading. The entry holds the state map independently of retired
manager objects. It holds no pointer to an old implementation and creates no
second accounting object. A runtime layout change would have to include this
entry among its users; this step keeps that layout fixed.

After the held call returns, the independent compiled owner publishes the new
runtime and closes the old descriptor. Both inputs and completed accounting
remain intact. A complete fresh data scan sees two pending inputs with zero
source frames and refuses destruction. Descriptor rotation, fresh source loading,
partial registration rollback and activation preserve the parked record.

The new manager first completes input zero. A fresh scan still sees input one.
Registered dispatch selects the new source program and obtains a fresh shared
input/execution ticket. Original Linux code commits its pages once, returns,
and bound completion finishes the input and execution record together. Duplicate
completion refuses without repeating source. After final data removal, the
stable entry returns ENODEV without changing the last completed input. The
scripted producer then stops and its entry closes.

These are eight additional scripted scalar operations during runtime closure.
The surrounding 128 acknowledged requests come from BusyBox workloads; the test
does not redirect BusyBox's actual Linux entry sites.

## KVM results and regression

Primary raw: `results/rt-runtime-parking-20261013-02/`.
Separate native and compiled controller/workload return zero. Per guest:

| Observation | Result |
|---|---:|
| Parked inputs accepted / completed | 8 / 8 |
| Total inputs accepted / completed | 153 / 153 |
| Original Linux source calls | 354 |
| Actual runtime loads / closes / publications | 9 / 9 / 9 |
| Source program loads / closes / publications | 17 / 17 / 16 |
| Closed-runtime / occupied-record refusals | 8 / 8 |
| Data destruction / post-end acceptance refusals | 16 / 1 |
| Unexpected failures / unowned map losses | 0 / 0 |

The additional eight inputs commit 36 pages. Final total/exec/stack/data counters
are 226/13/17/144, preserving all earlier completed work. Actual parking-program
and state-map IDs stay constant within the compiled guest; every state-map
observation equals the current manager's map ID. Native parking executes the
same C function over its native C object, with no BPF parking-map identity.

Fresh regression: `results/rt-runtime-parking-regression-20261013-01/`.
Both guests pass the previous case with parking disabled: 145 completed inputs,
338 original Linux calls, eight held runtime replacements and nine actual
runtime loads/closes. All twenty-three complete lifecycle streams match
`results/rt-reference-handover-20261013-02/` byte-for-byte, including the old
single-waiter rotation checks and default held-call behavior.

Retained allocator evidence, without another guest run:
`results/rt-reference-runtime-layout-20261013-01/`. Its twenty-nine native/eBPF
streams still match, covering 320 original calls, both generated layout
directions, held/saved runtime continuations, cancellation and rollback.

[114 comparisons](runtime-parking-differential.csv) comprise 48 fresh
native/eBPF streams, 29 retained allocator streams, 23 preceding accounting
comparisons and 14 completed native histories from the initial failed run.
Source bytes and input/execution records compare in full. Existing independent
runtime control streams explicitly normalize kernel-assigned descriptor fields;
actual identities remain in [metadata](runtime-parking-metadata.csv).
[Results](runtime-parking-results.csv),
[105 parking observations](runtime-parking-stages.csv),
[lifetime boundaries](runtime-parking-lifetime.csv),
[owned state](runtime-parking-owned.csv),
[source field offsets](runtime-parking-layout.csv),
[128 workload requests](runtime-parking-workload.csv),
[input records](runtime-parking-inputs.csv),
[registered entries](runtime-parking-entries.csv),
[runtime states](runtime-parking-runtime.csv) and
[rotation states](runtime-parking-rotations.csv) retain key data.
Other extracts retain [cases](runtime-parking-cases.csv),
[policy](runtime-parking-policy.csv), [effects](runtime-parking-effects.csv),
[held source calls](runtime-parking-inflight.csv),
[retained allocator migrations](runtime-parking-allocator-migrations.csv),
[handover](runtime-parking-allocator-handoff.csv) and
[journal](runtime-parking-allocator-retention.csv).
All twenty-seven CSVs are below 1 MB.

## Counterexample to the fixture's waiter count

Initial raw: `results/rt-runtime-parking-20261013-01/`.
Native completes all 153 inputs and 354 source calls but returns 13 with eight
test failures. The existing rotation fixture expected one pending input. The
complete scan correctly reports two after stable acceptance, once per trial.
Compiled execution is not started in that failed attempt.

The fixture now expects two for the parking mode and retains one for the
preceding mode. Both fresh guest pairs pass. Fourteen complete native histories
are unchanged by the correction; [attempt](runtime-parking-attempts.csv) retains
the failed verdict rather than treating it as a product or verifier failure.
Expanded failed work is archived and byte-checked after publication; all raw
remains compressed under the cited roots.

## Admission, measurements and remaining scope

Both fresh pairs read the same L1 image in place: Linux 7.1.8 #6 SMP PREEMPT,
clang/LLD 18.1.3, four CPUs / 1 GiB, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`, at
`.build/p-native-source-prototypes-20261013/image`. Frozen compilation uses
seven lowering stages and 23 plugins. Configured headers/libbpf are read in
place from `.build/v-container-kernel-check-20261012`. No canonical IR, BTF or
image is copied and no whole-image batch is launched.
[Context](runtime-parking-context.csv), [BTF contracts](runtime-parking-contracts.csv),
[provider equality](runtime-parking-providers.csv) and
[actual admission](runtime-parking-verifier.csv) record the evidence.
The new stable entry processes 113 instructions. Both management variants remain
7,993, the independent owner 1,404 and source roots 371/359. Every recorded limit
remains 1,000,000. Original provider bytes and frozen compiler records match.

[Primary native/compiled timing medians](runtime-parking-timings.csv): stable
acceptance 1.070/3.260 us; runtime publication 1.445/6.645 us;
runtime retirement 88.562/27.981 us; source closed interval
446.841/777.228 us. These include entry transport and observation work.
[Ordinary workload intervals](runtime-parking-ordinary.csv) are 72.947/149.384 us,
including all management/input reservations, state reads and reporting; they
do not isolate direct source-call overhead or establish latency bounds.

[Native workload traces](runtime-parking-trace.csv) remain separate from the
private compiled source calls. Real Linux producer/alias closure, live caller
rebinding, arbitrary runtime layout changes and all-eBPF boot remain open.
WK original admission and live BusyBox replacement gain stay zero for this step.
The complete supplied inventory and fixed shared layout establish this finite
case, not general discovery or switching correctness.

```sh
python3 archive/experiments/rt-component-runtime/run_load.py --runtime-parking \
  --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a \
  --out results/NEW-PARKING
python3 archive/experiments/rt-component-runtime/run_load.py --runtime-handover \
  --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a \
  --out results/NEW-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_runtime_parking.py \
  --run results/NEW-PARKING --regression results/NEW-REGRESSION \
  --attempt results/rt-runtime-parking-20261013-01
```
