# A 32-bit test-run result could not carry a 64-bit sentinel

An experiment can always fail when its observation channel is narrower than the expected value. The BPF test-run return field did not carry the full 64-bit arena sentinel, so equality against that sentinel was not a valid coherence oracle.

## What happened

On 2026-09-19 [4ec6c54c](https://github.com/eunomia-bpf/ebpfos/commit/4ec6c54c) found that `BPF_PROG_TEST_RUN` exposed a 32-bit `retval` while the probe compared it with `0x1111111111111111`. The repair observes the full word via shared memory and compares retval at its actual width. The final KVM record showed `read64=1111111111111111` and `retval32=11111111`; see `results/arena-echo-corrected-kvm-20260919-v2/`. The original invalid and intermediate records remain in the commit’s cited paths. This lane reran none.

## Root cause

The observation ABI truncated the return value; the oracle expected more bits than that field could represent.

## Options and trade-offs

Reducing the sentinel alone can hide high-word corruption. Using full-width shared memory plus a correctly narrowed return check preserves both observations with little harness work. The historical arena route is not a current product representation, and test-run support/admission must still be reported separately. This concerns measurement fidelity rather than verifier relaxation or runtime speed.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) owns accurate execution claims; the probe owns an oracle matching the actual syscall ABI. [Design Measurement](../design.md) requires complete observable comparisons.

## Notice it early

Write down each output channel’s width before choosing sentinels, and test values with distinct upper and lower words.

## Related lessons

[test run not execution](test-run-not-execution.md), [arena probe address origin](arena-probe-address-origin.md), [workload oracle boundaries](workload-oracle-boundaries.md).
