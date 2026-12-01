# A 32-bit test-run result could not carry a 64-bit sentinel

An experiment can always fail when its observation channel is narrower than the expected value. The BPF test-run return field did not carry the full 64-bit arena sentinel, so equality against that sentinel was not a valid coherence oracle.

## What happened

On 2026-09-19 [4ec6c54c](https://github.com/eunomia-bpf/ebpfos/commit/4ec6c54c) found that `BPF_PROG_TEST_RUN` exposed a 32-bit `retval` while the probe compared it with `0x1111111111111111`. The repair observes the full word via shared memory and compares retval at its actual width. The final KVM record showed `read64=1111111111111111` and `retval32=11111111`; see `results/arena-echo-corrected-kvm-20260919-v2/`. The original invalid and intermediate records remain in the commit’s cited paths. This workstream reran none.

The complete [September probe source](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/tests/may-goto-loop-bound/probe_arena_echo.c) implements both observations from the same P1 load: r0 receives the eight-byte arena word, BPF writes that r0 to word 1, and the test-run ABI supplies its low 32 bits. Userspace first zeros word 1, then checks the copied-back u64 against SENT1 and separately compares `(unsigned)retval` against `(unsigned)SENT1`. Widening the API field into the local `unsigned long v` does not recover discarded bits. P2 separately resets word 0 and checks its full stored sentinel; its defined r0 is not used as a store oracle. These are exact source observations, not a newly executed width control.

The [intermediate serial](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/results/arena-echo-corrected-kvm-20260919/stdout.txt) already has the full P1 word and its narrowed return correct; it then rejects P2 before execution for unreadable r0. The [final serial](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/results/arena-echo-corrected-kvm-20260919-v2/stdout.txt) adds the successful full P2 word. Thus the final PASS cannot be assigned to width correction alone: address construction and a separate entry-return definition were also repaired. The original invalid run is attributed to the commit body, while these two streams are directly retained in Git. Both describe modified Linux `7.1.8+`, four online KVM CPUs and two sequential one-shot programs, not concurrency or full Linux-function differential coverage. [Input-origin lesson](../history/lessons/arena-probe-address-origin.md), [return-definition lesson](probe-defined-return-register.md).

A later 2026-09-29 [1aa7fd41 scalar driver](https://github.com/eunomia-bpf/ebpfos/commit/1aa7fd41873d03118b32b8c8629ef1ecd581a790) recognizes that width by refusing expected values above UINT32_MAX. Its complete two-file patch supplies one input word at context byte 40 and compares the syscall's 32-bit `retval` for two requested pairs. It adds no second full-width result channel and names no matching retained run. Inference: an observed low word of seven could also come from a wrong 64-bit result with that low word; refusing an expected value above UINT32_MAX narrows the test's domain, rather than proving a u64 function's upper word. This is an unexecuted oracle limitation, not an observed miscompilation.

The same day's [canonical conversion fixture](https://github.com/eunomia-bpf/ebpfos/blob/513386e6ed3576fa4cb2456ecba4b5d0711d2254/tests/component-call-execution/runner.c) illustrates a separate full-width channel: it copies eight bytes from the returned frame, checks caller outputs 16 and 25, checks provider map state and verifies that input fields return unchanged. Its source is not a generic repair of the scalar driver's return domain. The retained two-input modified-kernel execution and its scope are recorded in [load versus execution](test-run-not-execution.md); neither diagnostic establishes the full input/result domain of the Linux function.

## Root cause

The observation ABI truncated the return value; the oracle expected more bits than that field could represent.

## Options and trade-offs

Restricting expected results to u32 is inexpensive and honest for a declared low-word diagnostic, but limits what it observes. Preserving a full-width source result in an explicit frame or supported shared-memory output adds wrapper/driver effort and must retain the actual Linux ABI and context; widening only the userspace expected variable cannot widen the syscall field. Two low-valued inputs can distinguish a constant answer without detecting every upper-word defect. Neither option changes stock admission or demonstrates performance. Today's [design Compilation and Measurement](../../docs/design.md) requires the comparison to cover the claimed source behavior. [Scalar driver and actual return channel](https://github.com/eunomia-bpf/ebpfos/commit/1aa7fd41873d03118b32b8c8629ef1ecd581a790).

Reducing the sentinel alone can hide high-word corruption. Using full-width shared memory plus a correctly narrowed return check preserves both observations with little harness work. The historical arena route is not a current product representation, and test-run support/admission must still be reported separately. This concerns measurement fidelity rather than verifier relaxation or runtime speed. In this fixture the two P1 output channels share the same source load, so they check transmission width and the observed value rather than independently implementing the computation. Source-function differential work needs a separate native Linux oracle as required by [Design P4/Measurement](../../docs/design.md); full-width transport does not provide it by itself. [Actual shared-load outputs](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/tests/may-goto-loop-bound/probe_arena_echo.c).

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) owns accurate execution claims; the probe owns an oracle matching the actual syscall ABI. [Design Measurement](../../docs/design.md) requires complete observable comparisons.

## Notice it early

A proposed u64 diagnostic should include results with the same low word and different high words, and assert the full-width channel independently. Confirm the wrapper's field offsets, context size and copied-back bytes before interpreting its PASS label. The September scalar helper supplies only argument zero; a different/multi-argument root needs its actual ABI, not an assumption that this 48-byte context covers it. These are proposed source/host controls, not new executions. [Authored helper](https://github.com/eunomia-bpf/ebpfos/commit/1aa7fd41873d03118b32b8c8629ef1ecd581a790).

Write down each output channel’s width before choosing sentinels, and test values with distinct upper and lower words. Clear the destination before each run and distinguish whether the full-width output and low-word return came from the same operation. The retained September sentinel repeats one word in both halves; using distinct halves is a proposed stronger width control, not an executed control in that probe. [Actual sentinel and assertions](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/tests/may-goto-loop-bound/probe_arena_echo.c).

## Related lessons

[test run not execution](test-run-not-execution.md), [arena probe address origin](../history/lessons/arena-probe-address-origin.md), [workload oracle boundaries](workload-oracle-boundaries.md).

## Low words agreed after a wrong signed widening, 2026-10-12

The [signed-callee prototype](../../experiments/proto/archive/loops/continuation-signed-result/README.md)
provides a concrete compiler control with equal low words and unequal full
results. Real Linux `bpf_strncmp` sign-extends its real `strncmp` callee's i32
return. Suspending the callee saves its low bits in a u64 record. Correct
reconstruction restores i32 before the source's signed widening; bypassing
that widening returns `0x00000000ffffffff` in place of
`0xffffffffffffffff`. All four forms independently verify with unchanged
limits, and all 10,316 low-word/read-stream/call-tuple comparisons agree.
Full-width map results expose 2,558 expected wrong negative-control results.
All 5,158 correct-form comparisons preserve full values, 707,504 reads and
5,158 call tuples through up to 255 child pending returns.

The test-run retval carries only resume status; source results are observed
as complete 64-bit map words. The actual Linux callee returns only -1/0/1,
so this does not establish arbitrary signed results, typed string lifetime or
compiled re-entry. Raw `results/proto-continuation-signed-result-20261012-02/`;
`-01/` retains the separate native reference mistake, where no BPF guest ran.
A smaller admitted object with matching low bits did not preserve the source
return.
