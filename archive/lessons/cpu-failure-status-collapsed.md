# The CPU handoff replaced its real failure status with -1

A CPU entry bridge discarded the executor's returned error and stored a generic -1 in its per-CPU publication field. That recorded failure, but lost the distinction between the runtime checks that had actually refused progress.

## What happened

On 2026-09-21 [2e6241f5](https://github.com/eunomia-bpf/ebpfos/commit/2e6241f5f9ff073291defc934ee89d69c33353ce) changed the generated x86 handoff: after calling `__ebpfos_successor_cpu_component_executor`, it sign-extended the returned int from EAX and stored that value in the CPU's publication field. The old sequence unconditionally stored -1. The field was also made volatile. Its source-text regression required `movslq %eax, %rax` and the returned-value store and excluded the old immediate store. The commit identifies no executed failure code, named raw run or passing KVM rerun; this is an inspected bridge/diagnostic repair.

The [cold-entry lesson](cold-entry-on-online-cpu.md) records the separate CPU lifecycle fixes from the same day. An entry argument or lifecycle defect can yield a real refusal; preserving that refusal's identity does not itself repair the underlying OS state.

## Root cause

The handoff encoded every returned status as the same constant. The assembly boundary needed the C function's signed result, not a generic failure marker. Making the field volatile addresses compiler-visible accesses in this old implementation; it supplies no proof of atomicity, memory ordering or a complete SMP publication protocol. [Source patch and regression](https://github.com/eunomia-bpf/ebpfos/commit/2e6241f5f9ff073291defc934ee89d69c33353ce).

## Options and trade-offs

A generic -1 is simple and can distinguish some failure from readiness, but prevents diagnosis by actual status. Storing the correctly extended result adds minimal bridge work and preserves the executor's distinction; any consumer must still interpret that result according to its contract. Adding a separate status field can separate progress from error at more layout/protocol effort, but this patch did not demonstrate such a redesign. No choice supplies a stock-verifier verdict, Linux bootstrap equivalence or measured speed. [Historical repair](https://github.com/eunomia-bpf/ebpfos/commit/2e6241f5f9ff073291defc934ee89d69c33353ce).

Today's [P4/P7/P8 design](../../docs/design.md) requires compiled runtime state and faithful machine-entry semantics. The relevant obligation is preserving actual source results and CPU context; the native executor/interpreter route is retired. Real synchronization must follow the source protocol, rather than treating volatile as an admission or ordering primitive.

## Decision and rule location

The historical bridge retained the signed returned status instead of -1. [Design Compilation, Execution and Bootstrap](../../docs/design.md) owns current compiled entry behavior; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failures. **Open:** actual compiled CPU bootstrap and failure handling; this source regression establishes no completed handoff.

## Notice it early

Trace result width and signedness across every assembly/C entry boundary. Proposed controls should inject distinct negative statuses and check the exact per-CPU value, while keeping progress, visibility and synchronization separate. Those controls are derived from the [repair](https://github.com/eunomia-bpf/ebpfos/commit/2e6241f5f9ff073291defc934ee89d69c33353ce), not newly executed tests.

## Related lessons

[Cold entry on online CPUs](cold-entry-on-online-cpu.md), [entry rejection status](entry-rejection-status.md), [failed launch state](failed-launch-marked-started.md).
