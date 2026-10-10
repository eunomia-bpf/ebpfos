# A native diagnostic image linked an unavailable substrate symbol

Enabling an optional kernel substrate can introduce architecture or configuration dependencies absent from a minimal native diagnostic image. The resulting undefined symbol prevents the oracle from booting before its measurement begins.

## What happened

On 2026-08-24 kernel [508092fe](https://github.com/eunomia-bpf/ebpfos-linux/commit/508092fe903af37fe1d407b2aac2207edc03fdaf) guarded `ebpfos_prog_identity_put()` in ordinary BPF program destruction with `CONFIG_EBPFOS`. The old call was unconditional. The [kernel build selection](https://github.com/eunomia-bpf/ebpfos-linux/blob/508092fe903af37fe1d407b2aac2207edc03fdaf/kernel/Makefile) includes `kernel/ebpfos/` only with that option; its [Kbuild file](https://github.com/eunomia-bpf/ebpfos-linux/blob/508092fe903af37fe1d407b2aac2207edc03fdaf/kernel/ebpfos/Makefile) then includes the admission object defining the release function. Inference: compiling BPF core with the feature disabled left a reference to a definition absent from that build. No original linker stderr or measured pre-fix build failure was recovered here.

Parent [96be08b8](https://github.com/eunomia-bpf/ebpfos/commit/96be08b879cd258c34e63c0be2d1fc97644b827d) pins that repair and adds a tiny native target with `CONFIG_EBPFOS=n` while retaining BPF syscall/JIT/BTF. Its whole new build/run scripts and init explicitly label the boot diagnostic-only, role closure unclaimed and handoff unperformed. The runner would require a four-vCPU KVM marker and no warnings/BUG/Oops; those source checks are not an independently recovered passing run. No image, BTF or canonical input was copied by this history audit.

On October 1 E2’s full image link failed on `asm_ebpfos_runtime_irq_vector`. Its successful instrumented native guest disabled CONFIG_EBPFOS only in that diagnostic build, retaining tracing, tmpfs and debug information. Separately, [dfe1300b](https://github.com/eunomia-bpf/ebpfos/commit/dfe1300b) records a tinyconfig BusyBox image passing without eBPFOS but L1 services failing to link without CONFIG_NET. The E2 final raw output is `results/e2-kvm-20261001T081017Z/`; the reports do not establish that disabling the substrate repaired its product implementation. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).

## Root cause

Optional service/assembly dependencies were not closed in those selected configurations. These are distinct missing-symbol cases with the same build-closure problem; a complete internal dependency diagnosis for the IRQ symbol is not claimed. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).

The August failure mechanism is a configuration boundary in ordinary destruction, not a missing field declaration: the inspected auxiliary structure still carries the identity pointer. The guard aligns the call with the build that supplies its service. [Guard patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/508092fe903af37fe1d407b2aac2207edc03fdaf), [auxiliary type](https://github.com/eunomia-bpf/ebpfos-linux/blob/508092fe903af37fe1d407b2aac2207edc03fdaf/include/linux/bpf.h), [defining admission source](https://github.com/eunomia-bpf/ebpfos-linux/blob/508092fe903af37fe1d407b2aac2207edc03fdaf/kernel/ebpfos/admission.c).

## Options and trade-offs

Using a separately configured native oracle lets source observation continue and preserves native Linux behavior, but gives no compiled-runtime credit. Enabling all required configurations may restore linking but changes the tested environment and increases footprint. Correct dependency declarations or policy-free L1 implementation is the product repair, at greater effort. Substituting a stub could change interrupts or networking and would require source-semantic justification. No admission or speed result follows from linking. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).

For the August case, compiling the release call only when its service is built costs one configuration condition and preserves the enabled path. Providing an unconditional empty stub is another build option only if no owned identity can exist in that disabled configuration; silently dropping a live release would leak its reference. Forcing eBPFOS into every native target defeats the diagnostic's explicitly chosen scope. None establishes stock-verifier admission, Linux behavioral equivalence or measured performance. [Guard](https://github.com/eunomia-bpf/ebpfos-linux/commit/508092fe903af37fe1d407b2aac2207edc03fdaf), [diagnostic configuration and scripts](https://github.com/eunomia-bpf/ebpfos/commit/96be08b879cd258c34e63c0be2d1fc97644b827d).

## Decision and rule location

E2 used a clearly identified native diagnostic configuration. [Design](../design.md) requires native Linux separately as oracle and only policy-free single-instruction substrate for the compiled kernel. [AGENTS.md](../../AGENTS.md) owns honest build/execution scope; current complete boot closure remains open. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).

## Notice it early

Link a minimal intended configuration early and inspect each undefined symbol’s defining source and configuration dependency. State diagnostic-only configuration changes beside their results. [E2 whole era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/README.md), [E2 status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/e2-ownership/STATUS.md).
