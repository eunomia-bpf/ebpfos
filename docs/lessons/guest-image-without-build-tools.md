# An available tool environment lacked its build dependencies

A guest or development image can contain runnable tools while lacking the build programs, headers or libraries needed by its actual consumer. Host-installed tools do not fill a guest dependency, and an LLVM command-line installation does not establish that the C++ analyzer can be built. [Guest reports below](#what-happened), [September 9 development-image repair](https://github.com/eunomia-bpf/ebpfos/commit/5ed27d83e0182327c3a1a5f64816f168bec16e5b).

## What happened

The July 1 [public-artifact attempt](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-yolofs-public-artifact-reproduction-update.md) reached a VM that lacked make. The July 2 [compat retry](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-yolofs-compat-e2e-vm-reproduction.md) again passed readiness but failed for missing make, then installed make, gcc, linux-headers-6.8.0-124-generic and libcap2-bin inside the guest. After separately fixing generated module-source pollution, the guest built/loaded the module and passed 593 tests. Raw: `results/reproduction/2026-07-02-official-workloads/yolofs-compat-e2e-vm/guest-build-deps.log` and attempt/final logs.

On 2026-09-09 [5ed27d83](https://github.com/eunomia-bpf/ebpfos/commit/5ed27d83e0182327c3a1a5f64816f168bec16e5b) added llvm-18-dev to the development container for cold state extraction. The [whole Dockerfile](https://github.com/eunomia-bpf/ebpfos/blob/5ed27d83e0182327c3a1a5f64816f168bec16e5b/.devcontainer/Dockerfile) already installed clang, llvm and lld. The [whole analyzer orchestration](https://github.com/eunomia-bpf/ebpfos/blob/5ed27d83e0182327c3a1a5f64816f168bec16e5b/tools/component-gen/cold_initializer.py) actually builds a C++ executable using clang++-18, llvm-config's compile/link flags and libLLVM.so.18.1. Its [C++ source](https://github.com/eunomia-bpf/ebpfos/blob/5ed27d83e0182327c3a1a5f64816f168bec16e5b/tools/component-gen/ebpfos_cold_initializer.cpp) includes LLVM IR, IRReader and Support headers. The commit names the required-header repair but retains no failing compiler stderr, image-build output or successful analyzer invocation; no such run is claimed here.

## Root cause

The minimal Ubuntu image lacked the upstream target’s guest build prerequisites. The report directly identifies missing make and the installed matching dependency set.

The September consumer needed LLVM's development interface as well as its executable tools. Inference from its build command and [package repair](https://github.com/eunomia-bpf/ebpfos/commit/5ed27d83e0182327c3a1a5f64816f168bec16e5b): checking only that clang or llvm-config was on PATH did not cover the header dependency. This does not establish which particular include failed or that every installed LLVM binary/library version matched.

## Options and trade-offs

Preparing the existing guest preserves the upstream build location at modest package/setup cost. Shipping a prebuilt module reduces guest build work but must match the guest kernel and changes the reproduced build scope. Building on the host can diagnose source errors but cannot stand in for the guest run. Dependency installation does not alter stock BPF acceptance or prove this project’s Linux equivalence; setup time must remain distinct from workload performance.

Installing the matching development package supports building the real C++ consumer with extra image size and setup time. Depending on a warm, prebuilt analyzer avoids that build but can conceal an incomplete environment or an outdated executable. Copying isolated headers without their matching library/version creates another compatibility problem; a clean build of the actual consumer is more informative than checking a command exists. These choices protect compiler preparation, leave stock verifier semantics unchanged and supply no OS runtime speed measurement. [Historical build command](https://github.com/eunomia-bpf/ebpfos/blob/5ed27d83e0182327c3a1a5f64816f168bec16e5b/tools/component-gen/cold_initializer.py), [Design Compilation](../design.md).

## Decision and rule location

The historical guest dependencies were installed, and the later compat run completed. [AGENTS.md Execution evidence](../../AGENTS.md) owns real guest execution; [design Measurement](../design.md) owns build and execution scope.

The September image added the concrete analyzer dependency. The old frozen-state serializer is historical; [Design Not part of the design](../design.md) excludes restoring its generated runtime route. Current product passes still require a usable C++ LLVM/libbpf build environment, with truthful diagnostics under [AGENTS.md](../../AGENTS.md#safety-invariant). The package addition is not proof of current whole-image compilation or stock admission.

## Notice it early

Check prerequisites from inside the intended guest, including its matching kernel headers. Keep readiness, build and test failures as separate stages.

Build the actual C++ consumer once in a clean environment, using its real include/library flags, before treating available LLVM commands as sufficient preparation. Keep missing headers, library/version mismatches and source errors separate. No canonical IR, BTF or image copy is needed for that dependency check. [Retained analyzer build](https://github.com/eunomia-bpf/ebpfos/blob/5ed27d83e0182327c3a1a5f64816f168bec16e5b/tools/component-gen/cold_initializer.py), [disk policy](../implementation.md).
