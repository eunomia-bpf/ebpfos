# Available dependencies were incompatible with the historical workload

A package name or successful configure step does not establish that old workload code, generated bindings and runtime libraries use compatible APIs and ABIs.

## What happened

June 30–July 2 external workload builds mixed incompatible Thrift, C++ library, MPI, plotting and client APIs; some adapted subsets passed while the full original workloads remained unclosed. The [published dependency record](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/docs/lessons/third-party-dependency-abi-drift.md) retains the source reports and raw paths. Those workload details are now covered by [historical workload reproduction](historical-workload-oracles.md); this lesson retains the directly relevant shared compiler-loader/libbpf failures below.

On 2026-10-05 the [V field-recovery census](https://github.com/eunomia-bpf/ebpfos/blob/8bcda900/experiments/v-verifier/TYPE-FIELD-RECOVERY.md) encountered six pre-boot link failures after another lane changed the shared loader to call an API absent from its frozen libbpf. Replaying those batches with the original harness/loader source snapshot completed all 892 loads and reproduced 222 admissions. The failed link attempts are retained separately under `full-load/preboot-failures/` in `results/v-type-flow-20261005.tar.gz`; none is a verifier rejection. Inference: freezing the library without its consumer left the dependency interface unfrozen. Snapshot the small consumer source and compatible library together, retaining canonical images in place; compatibility isolation is orchestration effort, with no Linux semantic or runtime performance change.

The same boundary failed twice more on 2026-10-06. The [scalar-write pilot report at 5b940a3c](https://github.com/eunomia-bpf/ebpfos/blob/5b940a3c/experiments/m2-busybox-set/WRITE-PILOTS.md) records a field-declaration setter absent from the canonical libbpf archive. Building libbpf from the same pinned kernel source supplied that existing API; the image already implemented it. The loader returned `EOPNOTSUPP` when declarations were requested without the API, while an old-library guest still reached both no-grant store rejections. Final paired guests retained the same permissions and source bodies: exact 8-byte grants admitted both writers; absent or wrong-width grants admitted neither. Raw: `results/m2-write-pilots-20261006.tar.gz`. The [source-return report at 661439bd](https://github.com/eunomia-bpf/ebpfos/blob/661439bd/experiments/v-verifier/SOURCE-RETURN-CONTAINER-PILOTS.md) separately retains a pre-boot link failure when concurrent M2 edits made the shared C loader call that API against an older pinned archive. A private small snapshot of the committed `e7a2882a` consumer repaired the link without staging M2's edits. Raw: `results/v-source-return-containers-2d3e88d-20261006.tar.gz`. Matching the consumer to its library and rebuilding the library for an intentionally used API were two different repairs to the same interface mismatch; neither supplies permission, pointer trust or closure-complete credit. Native caller substitution is retired in today's [design](../design.md).

## Root cause

The selected packages changed interface generations or mixed independently installed library sets. The report distinguishes the systemic Thrift port from a missing-header fix.

## Options and trade-offs

A compatible historical toolchain reduces source changes but costs maintenance and reproducible setup effort. A declared port can restore functionality at substantial effort and needs new oracle results. Substituting another implementation is easier but changes the measured system. Isolating the actual matching library set repairs loader selection without inventing an ABI. These userspace failures are not stock verifier rejections; current Linux-source compilation and its native oracle must preserve their own configured source/toolchain identities. No benchmark performance claim survived these build failures.

## Decision and rule location

The report retained compatibility flags and limited each reproduction claim; the original full IndexFS RPC workload was not credited. [Design P4/Measurement](../design.md) and [AGENTS.md real identities and raw failures](../../AGENTS.md) own this scope. These retired workload dependencies are not blockers for the current compiler.

## Notice it early

Read the first actual compiler/linker error and inspect the libraries the executable resolves. Check generated pointer types and runtime library families before treating another missing-header shim as a completed port. For an undefined libbpf symbol, check both the consumer snapshot and the actual archive’s exported API; a current header alone does not supply the symbol, as the October 6 reports show.
