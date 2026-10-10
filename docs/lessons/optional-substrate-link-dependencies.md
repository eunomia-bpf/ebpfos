# A native diagnostic image linked an unavailable substrate symbol

Enabling an optional kernel substrate can introduce architecture or configuration dependencies absent from a minimal native diagnostic image. The resulting undefined symbol prevents the oracle from booting before its measurement begins.

## What happened

On October 1 E2’s full image link failed on `asm_ebpfos_runtime_irq_vector`. Its successful instrumented native guest disabled CONFIG_EBPFOS only in that diagnostic build, retaining tracing, tmpfs and debug information. Separately, [dfe1300b](https://github.com/eunomia-bpf/ebpfos/commit/dfe1300b) records a tinyconfig BusyBox image passing without eBPFOS but L1 services failing to link without CONFIG_NET. The E2 final raw output is `results/e2-kvm-20261001T081017Z/`; the reports do not establish that disabling the substrate repaired its product implementation. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).

## Root cause

Optional service/assembly dependencies were not closed in those selected configurations. These are distinct missing-symbol cases with the same build-closure problem; a complete internal dependency diagnosis for the IRQ symbol is not claimed. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).

## Options and trade-offs

Using a separately configured native oracle lets source observation continue and preserves native Linux behavior, but gives no compiled-runtime credit. Enabling all required configurations may restore linking but changes the tested environment and increases footprint. Correct dependency declarations or policy-free L1 implementation is the product repair, at greater effort. Substituting a stub could change interrupts or networking and would require source-semantic justification. No admission or speed result follows from linking. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).

## Decision and rule location

E2 used a clearly identified native diagnostic configuration. [Design](../design.md) requires native Linux separately as oracle and only policy-free single-instruction substrate for the compiled kernel. [AGENTS.md](../../AGENTS.md) owns honest build/execution scope; current complete boot closure remains open. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).

## Notice it early

Link a minimal intended configuration early and inspect each undefined symbol’s defining source and configuration dependency. State diagnostic-only configuration changes beside their results. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).
