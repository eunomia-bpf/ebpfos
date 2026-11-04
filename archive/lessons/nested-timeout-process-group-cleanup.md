# A nested timeout left two completed QEMU guests alive

Terminating the shell's process group does not necessarily stop a child that a timeout command placed in another group. A completed guest can therefore keep consuming shared resources after its experiment appears finished.

## What happened

The 2026-10-05 parameter-graph record reports two focused guests surviving shell-group termination because timeout created another child process group. Cleanup was restricted to processes carrying that batch's exact initramfs argument after guest completion. The experiment retained 857 actual complete loads, comprising 73 focused and 784 full loads; shutdown status was not used to infer an incomplete case or a verdict. Raw: results/v-btf-parameter-20261005.tar.xz. [Complete parameter-graph report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).

## Root cause

The report identifies the nested process-group boundary, not an unresponsive verifier. Inference: cleanup assumed every descendant remained in the launching shell's group. [Complete parameter-graph report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).

## Options and trade-offs

Owning the actual guest process or matching its exact batch argument avoids killing another lane's QEMU, with orchestration effort. Broad process-name killing is cheap and unsafe in the shared checkout. A process-group design can work if nested timeout behavior is accounted for. These choices protect resource ownership and evidence; they affect neither Linux semantics nor stock admission and supply no runtime speedup. [Complete parameter-graph report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).

## Decision and rule location

The historical harness cleaned only its own completed guest. [AGENTS.md shared-work and execution rules](../../AGENTS.md) and [Design Measurement](../../docs/design.md) retain actual completed case evidence separately from shutdown. The observed process leak was repaired. [Complete parameter-graph report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).

## Notice it early

Inspect child PIDs and process groups when a timeout wrapper is used. Confirm the owned QEMU exited after completed evidence is collected; preserve partial case output if termination happens earlier. [Complete parameter-graph report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).
