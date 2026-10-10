# Cleaning a partially admitted package did not make its program grant reusable

A multi-role admission can consume one role before the next fails. Cleanup must release the partial candidate and preserve the old publication, while retry must respect the already consumed program's one-shot admission state.

## What happened

On 2026-10-02, aca204b0 retained a runtime guest injecting second-role seal failure after the first succeeded. Candidate cleanup closed the first grant; the handle stayed at epoch zero without a route. The same program FD could not be sealed again after grant closure, returning EALREADY. Freshly loaded provider programs then admitted and published both roles. Real KVM tests exercised runtime and control publication; the native admission route is now retired. Raw: results/kvm-test-20261002T195703Z/ as recorded in the dated status. [Whole runtime replacement record](../history/runtime-before-end-state/README.md), [cleanup commit](https://github.com/eunomia-bpf/ebpfos/commit/aca204b0), [dated KVM status](https://github.com/eunomia-bpf/ebpfos/blob/aca204b0/runtime/STATUS.md).

## Root cause

The runtime record identifies partial resource acquisition and persistent one-shot seal state. Inference: releasing a grant was assumed to reverse the program's consumed admission history. [Whole runtime replacement record](../history/runtime-before-end-state/README.md), [cleanup commit](https://github.com/eunomia-bpf/ebpfos/commit/aca204b0), [dated KVM status](https://github.com/eunomia-bpf/ebpfos/blob/aca204b0/runtime/STATUS.md).

## Options and trade-offs

Closing every acquired grant and retrying with fresh verified programs costs reload work but preserves one-shot lifetime and the old epoch. Reusing a consumed FD avoids that effort but was rejected. Weakening admission to reset state would require a separate lifetime safety argument and was not the repair. Today's compiled runtime still needs atomic preparation/publication and complete cleanup under unchanged stock admission; this test supplies no performance gain. [Whole runtime replacement record](../history/runtime-before-end-state/README.md), [cleanup commit](https://github.com/eunomia-bpf/ebpfos/commit/aca204b0), [dated KVM status](https://github.com/eunomia-bpf/ebpfos/blob/aca204b0/runtime/STATUS.md).

## Decision and rule location

The runtime cleaned every rejected candidate and used new loads for retry. [Design Loading and linking and Safety](../design.md), [switching rollback](switching-rollback-state.md) and [AGENTS.md](../../AGENTS.md) own failure cleanup and committed epochs. The historical cleanup defect was fixed; complete compiled package switching remains **open**. [Whole runtime replacement record](../history/runtime-before-end-state/README.md), [cleanup commit](https://github.com/eunomia-bpf/ebpfos/commit/aca204b0), [dated KVM status](https://github.com/eunomia-bpf/ebpfos/blob/aca204b0/runtime/STATUS.md).

## Notice it early

Fail admission after each acquisition step, observe the old handle/epoch and released resources, and retry both the consumed FD and a fresh load. A successful cleanup need not mean the original object is reusable. [Whole runtime replacement record](../history/runtime-before-end-state/README.md), [cleanup commit](https://github.com/eunomia-bpf/ebpfos/commit/aca204b0), [dated KVM status](https://github.com/eunomia-bpf/ebpfos/blob/aca204b0/runtime/STATUS.md).
