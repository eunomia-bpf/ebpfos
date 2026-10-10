# A compiler retry succeeded without explaining the parser crash

A successful retry of a failed compiler invocation establishes that the retry built its target. It does not explain the first crash or establish that parallelism caused it.

## What happened

On October 1, fda8e4bc's whole Z record reports a Clang 18 parser crash while building the new file-flags service object at `results/z-file-flags-build-20261001.log`. A single-job retry succeeded at `results/z-file-flags-build-retry-20261001.log`. The report separately names kernel 0f137cdfc and concurrent block-page changes included from the shared services.c. The lowered eventfd IR verified and emitted an ELF at `results/z-file-flags-20261001/`; it had not been loaded and needed a new L1 guest image. A host object build is the only repaired build outcome asserted here. [Whole dated Z build record](https://github.com/eunomia-bpf/ebpfos/blob/fda8e4bc/experiments/z-componentizer/README.md), [parent commit](https://github.com/eunomia-bpf/ebpfos/commit/fda8e4bc), [kernel service commit](https://github.com/eunomia-bpf/ebpfos-linux/commit/0f137cdfc).

## Root cause

The retained report supplies no diagnosed parser-crash cause. 'Transient' describes the observed retry outcome, not a compiler defect explanation. Inference: the successful single-job invocation is insufficient to attribute the original failure to concurrency, memory pressure or source corruption, especially in a shared source checkout. [Whole dated Z build record](https://github.com/eunomia-bpf/ebpfos/blob/fda8e4bc/experiments/z-componentizer/README.md), [parent commit](https://github.com/eunomia-bpf/ebpfos/commit/fda8e4bc), [kernel service commit](https://github.com/eunomia-bpf/ebpfos-linux/commit/0f137cdfc).

## Options and trade-offs

A single-job retry cheaply recovers a diagnostic build but can increase build time and leave reproducibility unresolved. Retaining the failed command/log and reducing the original input can diagnose the compiler at additional effort; the report records no such reduction. Changing compiler or input may avoid the failure but requires a new stated toolchain and source identity. Hiding the first failure would weaken evidence. None of these host choices changes Linux fidelity or stock acceptance by itself, and no performance gain or guest service execution was measured. [Whole dated Z build record](https://github.com/eunomia-bpf/ebpfos/blob/fda8e4bc/experiments/z-componentizer/README.md), [parent commit](https://github.com/eunomia-bpf/ebpfos/commit/fda8e4bc), [kernel service commit](https://github.com/eunomia-bpf/ebpfos-linux/commit/0f137cdfc).

## Decision and rule location

The historical record kept both failures and the successful retry instead of treating object emission as admission. [AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) owns honest toolchain/failure reporting; [Design Measurement](../design.md) separates emission, stock load and execution. The build recovered; the original crash cause remains **undiagnosed**. The native service prototype is retired. [Whole dated Z build record](https://github.com/eunomia-bpf/ebpfos/blob/fda8e4bc/experiments/z-componentizer/README.md), [parent commit](https://github.com/eunomia-bpf/ebpfos/commit/fda8e4bc), [kernel service commit](https://github.com/eunomia-bpf/ebpfos-linux/commit/0f137cdfc).

## Notice it early

Keep the first compiler error, exact invocation and actual shared-source/compiler identity. State exactly what changed for a retry. Report recovered build and diagnosed cause separately; do not infer a concurrency fix from one serial success. [Whole dated Z build record](https://github.com/eunomia-bpf/ebpfos/blob/fda8e4bc/experiments/z-componentizer/README.md), [parent commit](https://github.com/eunomia-bpf/ebpfos/commit/fda8e4bc), [kernel service commit](https://github.com/eunomia-bpf/ebpfos-linux/commit/0f137cdfc).
