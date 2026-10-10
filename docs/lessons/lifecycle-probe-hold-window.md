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

[Design component switching](../design.md) owns quiescence and code/data retirement; [AGENTS.md](../../AGENTS.md) owns honest claims from KVM evidence. The historical decision retained explicit test release and original production capture, without adding production hooks or relaxing assertions.

## Notice it early

Run the unchanged control and verify that a call is active when retirement starts. Assert both the observed state and explicit release reason. Preserve early-completion failures and include them in interpreting any candidate result.
