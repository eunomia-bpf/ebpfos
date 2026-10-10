# A 32-bit test-run result could not carry a 64-bit sentinel

An experiment can always fail when its observation channel is narrower than the expected value. The BPF test-run return field did not carry the full 64-bit arena sentinel, so equality against that sentinel was not a valid coherence oracle.

## What happened

On 2026-09-19 [4ec6c54c](https://github.com/eunomia-bpf/ebpfos/commit/4ec6c54c) found that `BPF_PROG_TEST_RUN` exposed a 32-bit `retval` while the probe compared it with `0x1111111111111111`. The repair observes the full word via shared memory and compares retval at its actual width. The final KVM record showed `read64=1111111111111111` and `retval32=11111111`; see `results/arena-echo-corrected-kvm-20260919-v2/`. The original invalid and intermediate records remain in the commit’s cited paths. This lane reran none.

A later 2026-09-29 [1aa7fd41 scalar driver](https://github.com/eunomia-bpf/ebpfos/commit/1aa7fd41873d03118b32b8c8629ef1ecd581a790) recognizes that width by refusing expected values above UINT32_MAX. Its complete two-file patch supplies one input word at context byte 40 and compares the syscall's 32-bit `retval` for two requested pairs. It adds no second full-width result channel and names no matching retained run. Inference: an observed low word of seven could also come from a wrong 64-bit result with that low word; refusing an expected value above UINT32_MAX narrows the test's domain, rather than proving a u64 function's upper word. This is an unexecuted oracle limitation, not an observed miscompilation.

The same day's [canonical conversion fixture](https://github.com/eunomia-bpf/ebpfos/blob/513386e6ed3576fa4cb2456ecba4b5d0711d2254/tests/component-call-execution/runner.c) illustrates a separate full-width channel: it copies eight bytes from the returned frame, checks caller outputs 16 and 25, checks provider map state and verifies that input fields return unchanged. Its source is not a generic repair of the scalar driver's return domain. The retained two-input modified-kernel execution and its scope are recorded in [load versus execution](test-run-not-execution.md); neither diagnostic establishes the full input/result domain of the Linux function.

## Root cause

The observation ABI truncated the return value; the oracle expected more bits than that field could represent.

## Options and trade-offs

Restricting expected results to u32 is inexpensive and honest for a declared low-word diagnostic, but limits what it observes. Preserving a full-width source result in an explicit frame or supported shared-memory output adds wrapper/driver effort and must retain the actual Linux ABI and context; widening only the userspace expected variable cannot widen the syscall field. Two low-valued inputs can distinguish a constant answer without detecting every upper-word defect. Neither option changes stock admission or demonstrates performance. Today's [design Compilation and Measurement](../design.md) requires the comparison to cover the claimed source behavior. [Scalar driver and actual return channel](https://github.com/eunomia-bpf/ebpfos/commit/1aa7fd41873d03118b32b8c8629ef1ecd581a790).

Reducing the sentinel alone can hide high-word corruption. Using full-width shared memory plus a correctly narrowed return check preserves both observations with little harness work. The historical arena route is not a current product representation, and test-run support/admission must still be reported separately. This concerns measurement fidelity rather than verifier relaxation or runtime speed.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) owns accurate execution claims; the probe owns an oracle matching the actual syscall ABI. [Design Measurement](../design.md) requires complete observable comparisons.

## Notice it early

A proposed u64 diagnostic should include results with the same low word and different high words, and assert the full-width channel independently. Confirm the wrapper's field offsets, context size and copied-back bytes before interpreting its PASS label. The September scalar helper supplies only argument zero; a different/multi-argument root needs its actual ABI, not an assumption that this 48-byte context covers it. These are proposed source/host controls, not new executions. [Authored helper](https://github.com/eunomia-bpf/ebpfos/commit/1aa7fd41873d03118b32b8c8629ef1ecd581a790).

Write down each output channel’s width before choosing sentinels, and test values with distinct upper and lower words.

## Related lessons

[test run not execution](test-run-not-execution.md), [arena probe address origin](arena-probe-address-origin.md), [workload oracle boundaries](workload-oracle-boundaries.md).
