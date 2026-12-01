# Disabled task IRQs did not reproduce hard-interrupt user stores

IRQ flags and interrupt context are separate facts. A task with IRQs disabled can use an admitted user-write helper successfully, while the same component at a real hard interrupt refuses a resident user destination that native nofault copying writes. Matching address space, current task and verifier admission therefore do not establish the source's copy contract. [Context control](../../experiments/proto/archive/native-abi/user-store-interrupt-context/analysis.md).

## What happened

On 2026-10-10 [b13cfa9f](https://github.com/eunomia-bpf/ebpfos/commit/b13cfa9fb5d77c500418af70f7e2238b1026f668) published separate native/BPF four-vCPU KVM guests with 576 calls, including 192 actual hard-timer entries. Three contexts are an ioctl task with preemption disabled, that task with local IRQs disabled, and a pinned hard hrtimer while the same user task waits. Destinations are resident RW, NULL or eight writable bytes before a resident RO page; each resets sixteen bytes to `0x55`. Both arms retain the waiting task and a present mm. [585-record CSV including failed setup](../../experiments/proto/archive/native-abi/user-store-interrupt-context/measurements.csv).

All 192 paired task observations agree on status and destination bytes. All 96 paired hard-interrupt observations differ on status: native `copy_to_user_nofault` succeeds on RW or returns EFAULT on NULL/crossing, retaining the eight-byte crossing prefix; `bpf_probe_write_user` returns EPERM and writes nothing in every hard case. Native hard calls write 768 bytes in total, BPF zero. Boundary IRQ/preemption/RCU/page-fault fields are unchanged; hard preemption counts retain their actual differing values. These snapshots do not inspect transient helper state. [Analysis](../../experiments/proto/archive/native-abi/user-store-interrupt-context/analysis.md).

One RAW_TRACEPOINT component is loaded once and reused across contexts: 22 BPF instructions/128 JIT bytes, nineteen processed with unchanged stock limits. The image is #63 Linux `7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0/GNU ld 2.42, Clang 18.1.3 O2/BPF v3 and QEMU 8.2.2 KVM. Raw `results/px3-user-store-interrupt-context-20261010-03/` retains separate guest output and admission. Runs 01/02 are failed host builds with no guest/admission, for the known tracepoint suffix and POSIX `link` collision. No NMI, temporary mm, exiting-task, arbitrary user-access lifetime or timing result follows. [Complete scope and raw paths](../../experiments/proto/archive/native-abi/user-store-interrupt-context/analysis.md).

## Root cause

The helper's existing `in_interrupt()` check returns before address copying. It distinguishes real interrupt context from disabled IRQ flags; valid resident user memory removes the earlier kernel-destination confound. Inference: using flags or presence of a user task as a proxy for context would select a lowering with different errno and completed stores. [Source explanation and observed contexts](../../experiments/proto/archive/native-abi/user-store-interrupt-context/analysis.md).

## Options and trade-offs

Reusing the helper is compact and stock-admissible for these task observations, but substituting it in hard context changes Linux's bytes and errors. Treating all disabled-IRQ entries as forbidden loses valid task behavior. Compiling Linux's actual nofault copy and exception/context closure costs more compiler work under unchanged verifier contracts and preserves source effects. Widening helper policy or trusting a scalar address does not establish that closure's safety. [Design P3/P4/P7](../../docs/design.md) requires both source semantics and correct typed context; runtime refusal is not semantic equivalence or a new path to admission. No latency or general pointer/lifetime property was measured. [Control and limits](../../experiments/proto/archive/native-abi/user-store-interrupt-context/analysis.md).

## Decision and rule location

[Design Execution contexts](../../docs/design.md) owns task/interrupt/NMI distinctions and [user-copy idiom](../history/idioms/user-copies.md) owns byte/error preservation. Linux's helper contract remains in [bpf_trace.c](../../kernel/kernel/trace/bpf_trace.c); the prototype changes no product, helper or verifier policy. The existing [kernel-destination lesson](user-write-helper-kernel-destination.md) is a different address-space mismatch. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns actual execution attribution.

## Notice it early

Pair an IRQ-disabled task with a real interrupt on the same waiting task and resident user mappings. Record actual interrupt state, current mm, errors and every requested destination byte, including fault prefixes. Separate host build failures, admission and executed contexts; a LOAD success cannot answer the runtime semantic question. [Retained matrix](../../experiments/proto/archive/native-abi/user-store-interrupt-context/measurements.csv).

## Related lessons

[Kernel-destination helper mismatch](user-write-helper-kernel-destination.md), [execution contexts](../../docs/dev/lessons/execution-context.md), [store-prefix effects](nofault-store-prefix-effects.md), [user residency and sleeping](user-memory-residency-and-sleeping.md), [POSIX name collision](prototype-posix-link-name-collision.md).
