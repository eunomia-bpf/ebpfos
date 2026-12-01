# A legacy replacement fixture failed in both control and candidate

A failing regression in both a candidate and its same-image restoration control cannot be attributed to the candidate optimization. If the fixture also lacks its intended exit mechanism, its timeout must stay separate from its earlier observed error.

## What happened

On October 4 S retained `runtime replace errno=5` from the old sleepable tests/component-runtime-replace fixture with both observable-state initialization and s_zero_scope=1 restoring former clearing. Its ISA debug-exit operation was unavailable (errno=38) on the selected canonical configuration; the guest then timed out. Raw `results/s-scope-entry-20261004/sleepable-{replace,control}/`. The report explicitly makes no passing regression claim for these attempts. A separate composed replacement oracle passed, but is not a substitute result for the failing sleepable fixture. [whole S scope-initialization comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/s-composed-perf/README.md).

## Root cause

The reason for the shared runtime-replace errno=5 was not established in this comparison. The missing ISA debug-exit capability explains the later inability to exit through that mechanism, not the earlier replacement failure. No causal blame is assigned to selective initialization. [whole S scope-initialization comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/s-composed-perf/README.md).

## Options and trade-offs

Retaining matched failed controls prevents a false regression attribution at small evidence cost. Repairing the legacy fixture requires diagnosing its own error and actual exit capability; restoring blanket clearing did not fix it. Using the passing composed oracle supplies evidence only for that distinct path. Removing the fixture without preserving its failure would hide a scope limitation. No stock rule changed and no general Linux replacement, sleepable correctness or performance claim follows. Today’s compiled runtime still needs faithful context and replacement behavior. [whole S scope-initialization comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/s-composed-perf/README.md).

## Decision and rule location

The S report preserved both errors and excluded the fixture from passing claims. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution limits; [design execution and switching](../../docs/design.md) own current obligations. The native route is retired; this historical fixture’s error remains undiagnosed. [whole S scope-initialization comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/s-composed-perf/README.md).

## Notice it early

Run the restoration control on the same image and retain the first error separately from shutdown/timeout. Check the configured guest-exit capability before scheduling a long regression. [whole S scope-initialization comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/s-composed-perf/README.md).
