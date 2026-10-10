# The FUSE control needed a feature absent from the guest kernel

A host filesystem control can work while the guest lacks its kernel implementation. Installing userspace libraries does not provide a kernel module when the VM launches without module loading.

## What happened

The [June 15 FUSE baseline implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-eval-osdi-fuse-baseline-implementation.md) records host sanity success, then KVM failure: fuse device not found in `results/eval-osdi/baselines/20260615T-kvm-external-baselines-fuse-smoke-v1/`. CONFIG_FUSE_FS was unset and vng used --skip-modules. The repair built FUSE into the declared kernel config, rebuilt bzImage, and made the image depend on .config. The v2 KVM smoke passed five baselines with one real FUSE mount and zero failures. The Docker dependencies were declared but no Docker build/smoke was executed in that step.

## Root cause

The guest kernel configuration lacked FUSE, and the launch mode supplied no module path. The report directly identifies both conditions; the successful host run used a different capability environment.

## Options and trade-offs

Building the needed diagnostic filesystem into a native-oracle guest is straightforward but increases that image’s scope. Packaging and loading matching modules supports a modular guest at more setup effort. Dropping the declared baseline or marking it passed would conceal the observed missing capability. This old modified-native-kernel control is not current eBPF-kernel evidence; today’s product must compile required Linux closures without adding native policy. Comparisons need equivalent available functionality before timings matter.

## Decision and rule location

The historical diagnostic kernel enabled built-in FUSE and represented config changes in its build graph. [Design P4/Measurement](../design.md) owns the separate native oracle and matching experiments; [AGENTS.md Product architecture](../../AGENTS.md) owns the compiled product boundary.

## Notice it early

Inspect the guest’s actual config, device and module-loading mode before interpreting a userspace mount failure. A host pass and installed libfuse do not establish guest kernel support.
