# A dead declaration still created a native data BTF relocation

A source declaration with no reachable IR use can survive in debug/BTF metadata and become a loader dependency. Treating that metadata-only relocation as a live source import adds a false binding requirement.

## What happened

On 2026-10-05, 8ad2560d inspected 24 missing-variable-BTF first failures in the 784-object original cut. The symbols lacked executable relocations; DCE and the C++ unused-extern pass removed 21. Three retained IR uses until instcombine removed a tautological-assumption load and unreachable/dead constant users were pruned. All 24 reported relocations then disappeared, but two four-vCPU KVM rounds each admitted zero of 24 and exposed later faults/variables/container access. The full cohort was not rerun. Raw: results/u-unused-extern-20261005/ and results/u-unused-extern-2-20261005/. [Whole dead-extern report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/UNUSED-EXTERNS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8ad2560d).

## Root cause

The complete unused-extern report locates dead declarations, unreachable uses and a tautological assumption keeping metadata dependencies alive. Inference: declaration retention was confused with reachable source work. [Whole dead-extern report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/UNUSED-EXTERNS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8ad2560d).

## Options and trade-offs

Normal IR optimization followed by removing only declarations without users preserves actual live/volatile accesses with compiler effort. Deleting externs by name or dropping unresolved relocations from ELF can hide real source accesses and is excluded. Keeping every dead declaration is faithful to source text but creates unnecessary load failures. Today's compiled dependency closure must follow actual reachable source operations under stock checking; no performance/admission gain was measured. [Whole dead-extern report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/UNUSED-EXTERNS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8ad2560d).

## Decision and rule location

The C++ lowering removed only proven unused declarations after ordinary IR cleanup; live and volatile negative controls stayed intact. [Design Compilation](../design.md), [retained local closure](retained-local-closure.md) and [AGENTS.md](../../AGENTS.md) keep real bodies/dependencies and forbid ELF repair. The false relocation defect was fixed. [Whole dead-extern report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/UNUSED-EXTERNS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8ad2560d).

## Notice it early

Compare executable and BTF/debug relocations, then inspect actual reachable IR users. Keep one live and one volatile negative control while testing dead, unreachable and assumption-only declarations. [Whole dead-extern report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/UNUSED-EXTERNS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8ad2560d).
