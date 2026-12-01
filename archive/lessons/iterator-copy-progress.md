# The copy adapter consumed bytes without advancing the iterator count

A copy adapter must update both the bytes delivered and the source iterator's progress state. Returning a copied length while leaving iov_iter.count unchanged makes later source progress checks reject a successful copy.

## What happened

The 2026-10-01 E1 record retains execute-smoke/guest.log returning EPROTO because its synthetic count did not decrease after the native copy service. l1_effects.h kept the count consistent; execute-count-fix/guest.log then recorded a real four-vCPU KVM routed write/read of five bytes, both returning five and preserving hello. This smoke test did not cover live-pipe migration, poll, close, blocking waits or wraparound. Raw: results/e1-lease-20261001/; 1109882e records the phase status. [Whole E1 execution record](../history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md), [era status commit](https://github.com/eunomia-bpf/ebpfos/commit/1109882e).

## Root cause

The E1 record identifies inconsistent synthetic iterator state. Inference: the adapter implemented a byte-transfer result while omitting the iterator's coupled state transition. [Whole E1 execution record](../history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md), [era status commit](https://github.com/eunomia-bpf/ebpfos/commit/1109882e).

## Options and trade-offs

Updating the complete iterator state preserves the evidenced progress contract with adapter effort; ignoring the source check or substituting a count would hide the defect. The native copy service and arena carrier added boundary cost and did not establish verifier proof of original Linux memory. They are retired today; compiling the source iterator and copy effects under stock checks is more work and preserves the whole contract. No performance gain was measured. [Whole E1 execution record](../history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md), [era status commit](https://github.com/eunomia-bpf/ebpfos/commit/1109882e).

## Decision and rule location

The historical adapter corrected count progress. [Design Compilation and source fidelity](../../docs/design.md), [user-copy idiom](../history/idioms/user-copies.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) require actual source operations; the five-byte result supplies no end-state credit. Complete compiled iterator/copy behavior remains **open**. [Whole E1 execution record](../history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md), [era status commit](https://github.com/eunomia-bpf/ebpfos/commit/1109882e).

## Notice it early

Compare returned byte count, remaining count, offset and next operation after each copy. Include partial copies, empty input and faults before promoting a smoke test to full I/O coverage. [Whole E1 execution record](../history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md), [era status commit](https://github.com/eunomia-bpf/ebpfos/commit/1109882e).
