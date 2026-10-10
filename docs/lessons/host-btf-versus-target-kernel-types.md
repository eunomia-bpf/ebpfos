# Readable host BTF was preferred over the target kernel's types

A cross-kernel build can find usable BTF on the build host while needing the types of a different kernel selected for the guest. Availability of the host file does not establish the target's declarations, configuration or callable interfaces. The August builder selected host BTF first even when the target's vmlinux already existed. [Before/after repair](https://github.com/eunomia-bpf/ebpfos/commit/b5e7e1a856deb7ae71e460b4b21d4d6c9a164229).

## What happened

On 2026-08-14 [b5e7e1a](https://github.com/eunomia-bpf/ebpfos/commit/b5e7e1a856deb7ae71e460b4b21d4d6c9a164229) reversed the native BPF builder's type-source order: generate vmlinux.h from the selected VMLINUX if present, then fall back to /sys/kernel/btf/vmlinux. The [complete previous builder](https://github.com/eunomia-bpf/ebpfos/blob/c08bf1b85d590c9a7de205de145074685bea31c2/scripts/build-native-bpf.sh) preferred the host file. The [complete repaired builder](https://github.com/eunomia-bpf/ebpfos/blob/b991d19d9c9f61626fa5aa149a2129f2f05b5c34/scripts/build-native-bpf.sh) combines the resulting header with the selected kernel's sched_ext and BPF selftest headers. Its [scheduler source](https://github.com/eunomia-bpf/ebpfos/blob/b991d19d9c9f61626fa5aa149a2129f2f05b5c34/components/scheduler/sched_ext.bpf.c) uses task_struct, scx_exit_info, struct_ops and scheduler kfuncs; its [LSM source](https://github.com/eunomia-bpf/ebpfos/blob/b991d19d9c9f61626fa5aa149a2129f2f05b5c34/components/security/lsm.bpf.c) includes the generated header directly.

Minutes later [b991d19d](https://github.com/eunomia-bpf/ebpfos/commit/b991d19d9c9f61626fa5aa149a2129f2f05b5c34) made CI pass its built .build/kernel-x86_64/vmlinux explicitly and use bpftool built from the Linux 7.1.8 tree. The [whole workflow](https://github.com/eunomia-bpf/ebpfos/blob/b991d19d9c9f61626fa5aa149a2129f2f05b5c34/.github/workflows/ci.yml) checks emitted objects and requests a TCG boot, with results/github-qemu/stdout.log as its intended output. Neither repair body supplies a CI stderr or a retained result establishing which type was missing or wrong, or whether that workflow passed. A configured TCG job is not a KVM observation.

The August 15 [bootstrap commit](https://github.com/eunomia-bpf/ebpfos/commit/cc08ab005963cfcec43128773bf779e22f97c959) removed that workflow and the duplicated overlay/rewriters, retaining target-first type selection in the builder. The [whole contemporary design](https://github.com/eunomia-bpf/ebpfos/blob/cc08ab005963cfcec43128773bf779e22f97c959/docs/design.md) explicitly treats subsystem hooks as temporary adapters; its [whole status](https://github.com/eunomia-bpf/ebpfos/blob/cc08ab005963cfcec43128773bf779e22f97c959/docs/implementation.md) separately attributes KVM bootstrap and bounded CELL runs. Those native-hook observations are not admission of an automatically compiled Linux kernel.

## Root cause

The source chose the first available type file rather than the types of the chosen execution kernel. Inference: a readable host sysfs file could silently override the built guest declarations and combine types from one kernel with headers/interfaces from another. The retained evidence diagnoses that selection rule, not an observed field corruption or a specific CO-RE failure. The repaired fallback still permits host types if the target file is absent; it does not establish compatibility in that case. [Selection and fallback](https://github.com/eunomia-bpf/ebpfos/commit/b5e7e1a856deb7ae71e460b4b21d4d6c9a164229).

## Options and trade-offs

Using the host file is cheap for a program intentionally targeting that host. Reading the existing target vmlinux in place costs type extraction and preserves the intended declarations without copying canonical BTF or images. Refusing an absent target is clearer for an exact-kernel build but removes the old script's convenience fallback. Deliberately portable BPF code needs an actual compatibility argument for the types and interfaces it uses; file readability supplies none. These choices affect preparation effort and Linux fidelity, leave stock verifier semantics unchanged and have no measured runtime-performance result here. [Historical builder](https://github.com/eunomia-bpf/ebpfos/blob/b991d19d9c9f61626fa5aa149a2129f2f05b5c34/scripts/build-native-bpf.sh), [current compilation and type versions](../design.md#compilation).

## Decision and rule location

The historical repair preferred the target's type file and made CI select it explicitly. Today's [Design Compilation](../design.md#compilation) takes the configured Linux LTO build with exact source layouts; [component type versions](../design.md#components-data-and-versions) require users of a shared layout to agree. Native struct_ops/LSM substitution remains retired under [Not part of the design](../design.md#not-part-of-the-design). [AGENTS.md](../../AGENTS.md#safety-invariant) owns truthful identities and failures. No additional signature or runtime provenance gate is justified by this lesson; the unreported old CI outcome remains historically open.

## Notice it early

Inspect which file actually generated the header before diagnosing a missing type or callback. Compare the chosen target's configuration and interface with the consumer, and distinguish type extraction, C/BPF compilation, load and execution. An object being nonempty does not establish admission. These checks address the source-selection defect directly and require no canonical-asset copy. [Complete builder and CI](https://github.com/eunomia-bpf/ebpfos/commit/b991d19d9c9f61626fa5aa149a2129f2f05b5c34).

## Related lessons

[Numeric descriptor drift](descriptor-id-drift.md), [observer member offsets](probe-module-image-member-offsets.md), [guest BTF discovery](px2-guest-btf-sysfs.md), [build dependencies](guest-image-without-build-tools.md).
