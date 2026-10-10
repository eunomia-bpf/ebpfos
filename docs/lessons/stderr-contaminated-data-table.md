# BTF diagnostics entered the numeric operation-ID table

Merging a tool's diagnostic stream into machine-readable numeric output can corrupt a compiler input table. A retained error message belongs in the raw log, not as an apparent operation-ID row.

## What happened

The 2026-10-05 c775 handoff records a temporary BTF driver mixing reader stderr into the operation-ID TSV. The replacement measure-pin.py separated reader stderr into its raw log while existing C/libbpf tools produced IDs and C++ tools produced code. The complete report retains actual refresh/reload outcomes independently of this reporting repair. Raw snapshots and output: results/m2-repin-c775-20261005.tar.gz; PRODUCT-PYTHON.md and REPIN.md identify the observed failure. [Whole canonical handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [Python boundary record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/PRODUCT-PYTHON.md).

## Root cause

The records identify mixed reader streams, rather than an invalid BTF operation ID. Inference: convenient combined logging was reused as structured compiler input. [Whole canonical handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [Python boundary record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/PRODUCT-PYTHON.md).

## Options and trade-offs

Separate stdout data and stderr diagnostics is small orchestration effort and preserves both original streams. Dropping stderr hides failures; filtering arbitrary lines from a combined stream risks accepting partial output. Check the producer's exit separately from table parsing. This changes no source semantics, verifier rules or runtime speed; it fits today's C++ product with Python reports/orchestration. [Whole canonical handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [Python boundary record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/PRODUCT-PYTHON.md).

## Decision and rule location

The retained orchestration kept diagnostics outside numeric IDs and restored no Python source/IR/ELF generator. [AGENTS.md honest failures](../../AGENTS.md), [Design Compilation and Measurement](../design.md) and [product generators](product-generators.md) own that boundary. The observed stream contamination was repaired. [Whole canonical handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [Python boundary record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/PRODUCT-PYTHON.md).

## Notice it early

Exercise a reader that writes a diagnostic and exits unsuccessfully while also emitting partial data. Retain its original output and error; neither a parseable prefix nor missing error rows means success. [Whole canonical handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [Python boundary record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/PRODUCT-PYTHON.md).
