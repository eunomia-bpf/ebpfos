# A booted diagnostic guest had no serial console

A KVM launch without the configured serial console cannot deliver the evidence expected by its runner. Missing output is an infrastructure failure, not a failed Linux operation or a verifier verdict.

## What happened

The October 1 E2 sequence records an initial image-link failure, then a first KVM run without a serial console. After console configuration, a second guest exposed a separate missing trace-format problem. The third guest retained workload output and 300/300 trace entries under `results/e2-kvm-20261001T081017Z/`. It used four vCPUs, 2 GiB RAM and an instrumented native image with serial console enabled. The record does not identify a completed workload or admission verdict for the silent first guest. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).

## Root cause

The diagnostic image/console setup did not supply the serial output path. More detail about the exact missing configuration symbol is not retained in this report and is not inferred. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).

## Options and trade-offs

Repeating the silent guest unchanged spends time without restoring evidence. Enabling the expected serial console repairs the diagnostic with small configuration effort; another output channel needs additional harness work. Rebuilding product code or changing verifier rules cannot fix a missing console. Console instrumentation can affect timings, so this repair establishes evidence transport, not performance. Today’s native oracle remains separate from compiled-kernel execution. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).

## Decision and rule location

The E2 diagnostic enabled serial console and retained the blocker sequence. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns real KVM evidence; [design native comparison](../../docs/design.md) keeps the oracle separate. The recorded console setup was repaired, without a new compilation claim. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).

## Notice it early

Check actual image console configuration and the runner’s console arguments before interpreting a silent guest. Keep no-output, boot failure and source mismatch as separate observations. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).
