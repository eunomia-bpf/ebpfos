# A lifecycle test released its call before observing retirement

A test of draining or replacing active code can fail to test that property if its held call completes before gate closure or retirement is observed. Timing failures then look like a runtime regression even on unchanged code.

## What happened

On 2026-10-06 [b51e4ddd](https://github.com/eunomia-bpf/ebpfos/commit/b51e4ddd) retained three candidate failures: hold observation, owned-retirement observation, and a 141.360-ms drain below the required 150 ms. The unchanged control also failed owned hold observation. The [contemporaneous report](https://github.com/eunomia-bpf/ebpfos/blob/b51e4ddd/experiments/s-composed-perf/README.md#hold-drain-and-rebind-until-explicit-release-2026-10-06) records the fix: explicitly arm the held call, have another CPU observe closure, wait 200 ms, then release; inspect retirement before releasing rebind tests. Completion by the five-second diagnostic timeout is a failure. The restored runtime passed two four-vCPU KVM suites, each with 50 positive loads and seven expected rejections. All 22 guest attempts and four failures remain in `results/s-borrowed-pointer-capture-20261006.tar.gz`.

The borrowed-pointer capture optimization tested alongside this repair was fully reverted. Its mean of timing medians increased 60.719→64.210 ns with overlapping distributions, establishing no improvement. Only the fixture repair remained; coverage stayed 985/1,031 and no BusyBox gain was claimed in that report.

## Root cause

The fixture's automatic completion did not establish that the operation remained active throughout the observation window. Failure on the unchanged control separated this measurement defect from the candidate production change.

## Options and trade-offs

Weakening the drain threshold would remove the observed requirement. A longer blind sleep still depends on scheduling. Explicit observation followed by release costs a test protocol and another worker but exercises the real gate and retirement ordering; a bounded timeout prevents a broken test from hanging. It changes neither Linux behavior nor stock verifier rules. Bounded stress can expose retirement bugs but cannot prove every concurrent schedule. Today's compiled epoch switching needs the same observation discipline; the historical native lease API must remain retired. Timing an optimization separately prevents a useful fixture repair from lending it unsupported performance credit.

## Decision and rule location

[Design component switching](../../docs/design.md) owns quiescence and code/data retirement; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest claims from KVM evidence. The historical decision retained explicit test release and original production capture, without adding production hooks or relaxing assertions.

## Notice it early

Run the unchanged control and verify that a call is active when retirement starts. Assert both the observed state and explicit release reason. Preserve early-completion failures and include them in interpreting any candidate result.

## BusyBox wait-entry publication, 2026-10-14

The [four-component runtime check/CSVs](../archive/experiments/rt-component-runtime/native-entry/wait-analysis.md)
repeats this failure with a bounded BPF diagnostic delay. The preliminary
pair completes eight switches, but the expanded workload loses overlap in
`results/rt-busybox-wait-20261014-03/` and `-04/`. The latter's exact failed
record has successful update, matching version markers, epoch 5 and unchanged
other journals; `held_in_flight=0`. The old call finished before the publisher
was scheduled. This is a failed overlap test, not evidence of a mixed call.

The corrected diagnostic starts publication on another thread and releases
the held call only after observing its compiled journal in UPDATING. The gate
uses a bounded BPF loop; expiry or an already completed call still fails the
overlap assertion. It is test instrumentation, not a new ordinary-call
runtime gate or an unbounded wait. The separate-native selector, child-status
and single-reaping checks remain. Finite completed trials establish their
observed overlap, not progress for every schedule.

The first explicit gate attempts also retain their failures: `-05/` correctly
refuses an external write to owned map storage, `-06/` needs the explicit
`signal_struct` header from actual BTF, and `-07/` still loses overlap. Source
review shows the child wake runs under its parent's signal lock, while thread
creation and signalling that parent can need the same lock. The final test
pre-creates the publisher and makes each held child belong to a separate
waiter process. It reads a separate blocked real-time signal bit in the
controller for each trial. Sending that release and observing the journal
therefore do not require the held waiting parent's signal lock. The loop
return distinguishes explicit release from exhaustion. These context dependencies belong in the test's
progress argument; increasing the blind delay does not remove them.

Attempts `-08/` and `-10/` show why an independent release process alone is
insufficient: the observer is still the held child's waiting parent. The
latter's trace records correct task ancestry and mask, pending 0, bound expiry
and no release observation; `/proc` records the signal only after expiry.
The final process family separates that waiting parent from the controller.
The trace itself needs volatile stores: `-09/` loses its store-only static
record during optimization and the controller cannot locate its map. These
are diagnostic failures, with no new source-body or verifier rejection.

Attempt `-11/` still lacks CPU isolation, and `-12/` pins the observer to the
patching thread's CPU: all eight gates reach their bound. The source patching
path performs cross-CPU text synchronization while the old child callback
runs with interrupts disabled. The observer therefore needs a CPU separate
from both. `-13/` passes with publisher 0/child 1/observer 2; `-14/` also pins and
records the waiting parent on 3. All eight final calls observe their distinct
release signal and return after 447–1,240 callbacks, below the
diagnostic bound of 8,388,608, with no expiry counts. The compiled runtime and
ordinary source predicate need no new gate or kernel rule.

The [resumable publication follow-up/CSVs](../archive/experiments/rt-component-runtime/native-entry/stepped-analysis.md)
adds an interval between group begin and the actual entry update. The wait
diagnostic therefore observes both the group UPDATING state and the binding's
UPDATING state before signalling release. Group reservation alone would allow
the old call to finish before any L1 update starts. All eight explicit release
records still require an in-flight old call, matching whole-call versions and
completion before loop expiry. Ordinary component calls gain no journal test.
