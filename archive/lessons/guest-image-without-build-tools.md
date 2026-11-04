# An available tool environment lacked its build dependencies

A guest or development image can contain runnable tools while lacking the build programs, headers or libraries needed by its actual consumer. Host-installed tools do not fill a guest dependency, and an LLVM command-line installation does not establish that the C++ analyzer can be built. [Guest reports below](#what-happened), [September 9 development-image repair](https://github.com/eunomia-bpf/ebpfos/commit/5ed27d83e0182327c3a1a5f64816f168bec16e5b).

## What happened

The July 1 [public-artifact attempt](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-yolofs-public-artifact-reproduction-update.md) reached a VM that lacked make. The July 2 [compat retry](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-yolofs-compat-e2e-vm-reproduction.md) again passed readiness but failed for missing make, then installed make, gcc, linux-headers-6.8.0-124-generic and libcap2-bin inside the guest. After separately fixing generated module-source pollution, the guest built/loaded the module and passed 593 tests. Raw: `results/reproduction/2026-07-02-official-workloads/yolofs-compat-e2e-vm/guest-build-deps.log` and attempt/final logs.

On 2026-09-09 [5ed27d83](https://github.com/eunomia-bpf/ebpfos/commit/5ed27d83e0182327c3a1a5f64816f168bec16e5b) added llvm-18-dev to the development container for cold state extraction. The [whole Dockerfile](https://github.com/eunomia-bpf/ebpfos/blob/5ed27d83e0182327c3a1a5f64816f168bec16e5b/.devcontainer/Dockerfile) already installed clang, llvm and lld. The [whole analyzer orchestration](https://github.com/eunomia-bpf/ebpfos/blob/5ed27d83e0182327c3a1a5f64816f168bec16e5b/tools/component-gen/cold_initializer.py) actually builds a C++ executable using clang++-18, llvm-config's compile/link flags and libLLVM.so.18.1. Its [C++ source](https://github.com/eunomia-bpf/ebpfos/blob/5ed27d83e0182327c3a1a5f64816f168bec16e5b/tools/component-gen/ebpfos_cold_initializer.cpp) includes LLVM IR, IRReader and Support headers. The commit names the required-header repair but retains no failing compiler stderr, image-build output or successful analyzer invocation; no such run is claimed here.

On 2026-08-14 the initial [CI workflow](https://github.com/eunomia-bpf/ebpfos/commit/1e9d979e8551a4d57a5ac97a614d21a1f4d794b7) requested a package named bpftool. [224df0ca](https://github.com/eunomia-bpf/ebpfos/commit/224df0caa9d0bea67e759dbb47d0ebb03849e30a) replaced it with linux-tools-common, [c08bf1b8](https://github.com/eunomia-bpf/ebpfos/commit/c08bf1b85d590c9a7de205de145074685bea31c2) added runner-kernel tools with an Azure fallback, and [b991d19d](https://github.com/eunomia-bpf/ebpfos/commit/b991d19d9c9f61626fa5aa149a2129f2f05b5c34) replaced that sequence with a source build from the selected Linux 7.1.8 tree, adding libcap-dev and passing the resulting executable explicitly. These whole repair patches establish successive provider changes, not which package lookup or wrapper invocation actually failed: no CI stderr or completed run is cited. The job requests TCG, so its intended results/github-qemu/ path is not a KVM result. The separate [target-BTF lesson](host-btf-versus-target-kernel-types.md) covers declaration selection rather than tool availability.

The August 15 [bootstrap builder](https://github.com/eunomia-bpf/ebpfos/blob/cc08ab005963cfcec43128773bf779e22f97c959/scripts/build-native-bpf.sh) additionally requires bpftool-generated libbpf/include/bpf/bpf_helper_defs.h before compiling sched_ext/LSM and adds its include directory. Its explicit error says to build bpftool first. This inspected build-order dependency has no named failing include diagnostic; it is not evidence of a new successful guest load.

On 2026-09-03 [fb1aad28](https://github.com/eunomia-bpf/ebpfos/commit/fb1aad28836e6247836a9373ceec611408bda71d) removed another implicit provider assumption. The runtime-image script had called `/usr/local/sbin/bpftool` directly; it now selects an overridable `BPFTOOL` defaulting to `kernel/tools/bpf/bpftool/bpftool` and checks executability before dumping the target BTF. The load-image generator's default and its C++ regression wrapper likewise changed to the repository executable; the Make recipe explicitly passes its selected `BPFTOOL`. The [whole contemporary Compose file](https://github.com/eunomia-bpf/ebpfos/blob/9c3f5da346c831ed1426c1cd3123f8a72bdf1231/.devcontainer/compose.yaml) mounted an externally selected binary at the old absolute path. That documents how the old path could be supplied, without proving it existed in every Workspace build. The four-file repair names no failing tool stderr, version incompatibility, build result or KVM observation. [Complete provider change](https://github.com/eunomia-bpf/ebpfos/commit/fb1aad28836e6247836a9373ceec611408bda71d).

## Root cause

The minimal Ubuntu image lacked the upstream target’s guest build prerequisites. The report directly identifies missing make and the installed matching dependency set.

The September consumer needed LLVM's development interface as well as its executable tools. Inference from its build command and [package repair](https://github.com/eunomia-bpf/ebpfos/commit/5ed27d83e0182327c3a1a5f64816f168bec16e5b): checking only that clang or llvm-config was on PATH did not cover the header dependency. This does not establish which particular include failed or that every installed LLVM binary/library version matched.

The August workflow successively changed a package name, its runner-specific provider and the actual executable build; the bootstrap then named a generated-header prerequisite. Inference: a command on PATH was insufficient evidence that the required provider, headers and BPF consumer were usable. The patches do not establish a particular Ubuntu wrapper error, a universal requirement to match bpftool's release to the runtime, or which CI attempt ran. [Provider sequence](https://github.com/eunomia-bpf/ebpfos/commit/b991d19d9c9f61626fa5aa149a2129f2f05b5c34), [generated-header check](https://github.com/eunomia-bpf/ebpfos/blob/cc08ab005963cfcec43128773bf779e22f97c959/scripts/build-native-bpf.sh).

Inference: an absolute tool path backed by a particular external mount had become an implicit compiler prerequisite. The September fix made the selected executable explicit at the consumers and used an existing repository build as the default. The patch does not establish that the old tool had incorrect BTF semantics, or that a release mismatch caused a failure. Tool availability and the [target BTF selection](host-btf-versus-target-kernel-types.md) are separate issues. [Exact prior/new invocations](https://github.com/eunomia-bpf/ebpfos/commit/fb1aad28836e6247836a9373ceec611408bda71d).

## Options and trade-offs

Preparing the existing guest preserves the upstream build location at modest package/setup cost. Shipping a prebuilt module reduces guest build work but must match the guest kernel and changes the reproduced build scope. Building on the host can diagnose source errors but cannot stand in for the guest run. Dependency installation does not alter stock BPF acceptance or prove this project’s Linux equivalence; setup time must remain distinct from workload performance.

Installing the matching development package supports building the real C++ consumer with extra image size and setup time. Depending on a warm, prebuilt analyzer avoids that build but can conceal an incomplete environment or an outdated executable. Copying isolated headers without their matching library/version creates another compatibility problem; a clean build of the actual consumer is more informative than checking a command exists. These choices protect compiler preparation, leave stock verifier semantics unchanged and supply no OS runtime speed measurement. [Historical build command](https://github.com/eunomia-bpf/ebpfos/blob/5ed27d83e0182327c3a1a5f64816f168bec16e5b/tools/component-gen/cold_initializer.py), [Design Compilation](../../docs/design.md).

An appropriate distribution package saves tool build time, but a package or wrapper name alone does not demonstrate that the requested invocation works. Building the executable and generated headers from the chosen source tree costs dependency installation and compilation while making the concrete consumer available. A prebuilt compatible tool is another option if its actual BTF/build interface works; requiring every tool to share the kernel's release without a concrete incompatibility would add a needless constraint. None of these preparation choices changes Linux semantics, stock verifier rules or measured kernel performance. [Whole workflow](https://github.com/eunomia-bpf/ebpfos/blob/b991d19d9c9f61626fa5aa149a2129f2f05b5c34/.github/workflows/ci.yml), [current compiler build scope](../../docs/design.md#compilation).

An externally mounted compatible executable avoids a local tool build but makes that mount part of Workspace preparation. Building and selecting the repository executable costs host build time and dependencies while reducing reliance on that mount. Retaining an explicit override supports a compatible prebuilt tool without requiring every tool to match the kernel release by name. Executability and a successful BTF dump diagnose preparation; they do not establish Linux semantics, stock admission or runtime performance. No cost comparison was measured. [Actual override and consumers](https://github.com/eunomia-bpf/ebpfos/commit/fb1aad28836e6247836a9373ceec611408bda71d), [current C++ LLVM/libbpf product path](../../docs/design.md#compilation).

## Decision and rule location

The historical guest dependencies were installed, and the later compat run completed. [AGENTS.md Execution evidence](../../AGENTS.md) owns real guest execution; [design Measurement](../../docs/design.md) owns build and execution scope.

The September image added the concrete analyzer dependency. The old frozen-state serializer is historical; [Design Not part of the design](../../docs/design.md) excludes restoring its generated runtime route. Current product passes still require a usable C++ LLVM/libbpf build environment, with truthful diagnostics under [AGENTS.md](../../AGENTS.md#safety-invariant). The package addition is not proof of current whole-image compilation or stock admission.

The August path selected a source-built executable and checked its generated include before compiling the consumer. Its old native-hook CI was removed in [cc08ab00](https://github.com/eunomia-bpf/ebpfos/commit/cc08ab005963cfcec43128773bf779e22f97c959); this does not establish that any earlier installation succeeded. Today's [Design Compilation](../../docs/design.md#compilation) keeps product code in C++ LLVM passes and libbpf's C API; [AGENTS.md](../../AGENTS.md#execution-evidence) keeps host preparation distinct from real KVM evidence. The exact earlier CI failure/outcome remains unreported.

The September consumers chose the repository tool by default and passed the selected path explicitly; no new image/result witness is retained in that patch. Today's compiler environment must support its actual C++ LLVM/libbpf consumers under [Design Compilation](../../docs/design.md#compilation), and [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence) separates preparation from KVM results. The unreported historical tool/build outcome remains **open**, without adding a tool-version gate. [Historical repair](https://github.com/eunomia-bpf/ebpfos/commit/fb1aad28836e6247836a9373ceec611408bda71d).

## Notice it early

Check prerequisites from inside the intended guest, including its matching kernel headers. Keep readiness, build and test failures as separate stages.

Build the actual C++ consumer once in a clean environment, using its real include/library flags, before treating available LLVM commands as sufficient preparation. Keep missing headers, library/version mismatches and source errors separate. No canonical IR, BTF or image copy is needed for that dependency check. [Retained analyzer build](https://github.com/eunomia-bpf/ebpfos/blob/5ed27d83e0182327c3a1a5f64816f168bec16e5b/tools/component-gen/cold_initializer.py), [disk policy](../../docs/implementation.md).

Exercise the intended tool invocation and then compile its actual consumer, including generated headers, before calling an image prepared. Preserve package, wrapper, header and backend failures as their own preparation stages instead of treating any as a verifier verdict. [Historical prerequisite and consumer](https://github.com/eunomia-bpf/ebpfos/blob/cc08ab005963cfcec43128773bf779e22f97c959/scripts/build-native-bpf.sh).

Check the exact executable selected by each Make, shell and fixture consumer, including whether its external mount exists in the actual Workspace. Invoke that executable on the intended BTF file before interpreting absence or wrapper failures as compiler/verifier failures. The proposed missing-mount/explicit-override controls were not executed by this audit. [Recorded consumers and wrapper](https://github.com/eunomia-bpf/ebpfos/commit/fb1aad28836e6247836a9373ceec611408bda71d).

## FORMAL guest selected a directory instead of the build target, 2026-10-28

The first FORMAL recipes unpacked a self-contained `formal/` directory into
`/proof`, then ran `make formal` in `/proof`. With no Makefile there, Make
considered the directory named `formal` up to date and returned success without
running Lake. `results/formal-f3/instances/formal-build.log.gz` contains that
message. The F2 archive had the same prefix, so its zero status also did not establish
guest proof checking. F1 used an archive with files at its root: its `/proof`
working directory was correct, and its retained log shows actual Lake builds.
Host Lake builds and repository tests were separate real invocations.

The recipes now enter `/proof/formal`, where `Makefile` defines the phony
`formal` target and invokes `lake build --wfail`. The retained F2 source archive is rerun with that correction, preserving the
earlier raw output. F1 keeps its original correct recipe; applying the prefixed
recipe to that root archive failed with a missing directory, also retained.
The distributed example also needed the guest loopback device brought up
before TCP connections; the first guest log records `Network is unreachable`.
This is guest preparation, not a protocol or proof failure. The fixes use the
existing Make target and network setup; no product-path checks were added.
