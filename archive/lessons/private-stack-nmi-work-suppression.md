# The stock private-stack guard skipped every same-program NMI call

Preserved private-stack words do not establish that required nested work ran. A stock entry guard can protect an active program by skipping its nested invocation entirely; a kernel entry strategy must account for both storage safety and completion of the source work.

## What happened

The 2026-10-10 [e6b47f92](https://github.com/eunomia-bpf/ebpfos/commit/e6b47f92) commit records the following control.

The [NMI private-stack prototype](../../experiments/proto/archive/native-abi/private-stack-nmi/analysis.md)
delivers 768 actual APIC NMIs across native, same-program and distinct-program
controls. Every NMI interrupts a task function with sixteen volatile stack
words live across the native NMI-request call. Task IRQs are disabled; the
NMI handler observes real NMI context and checks IRQ/preemption/RCU state.

All 256 same-program NMIs reach the native handler, but its raw-tracepoint
entry skips the already-active compiled program. The stock recursion-miss
counter rises by 256; the program reports zero NMI body calls. All 256 outer
calls retain their values. A separately loaded instance executes all 256
NMI bodies with no recursion misses or value errors, as does the native
call-local-storage control. All measured context boundaries are preserved.

The two stock-admitted instances have 215 instructions, 1,093 JIT bytes and
a 344-byte BPF frame after spills. Both have private-stack allocation; the
retained JIT shows their per-program frame base combined with the GS CPU
offset. Each verifier processes 531 instructions under the unchanged limit.
The [raw-tracepoint entry](../../kernel/kernel/trace/bpf_trace.c) checks the
[program's recursion context](../../kernel/include/linux/bpf.h) before
invocation and records a miss when it skips. No guard is bypassed here.

The NMI interrupts native request code while BPF words remain live, not a
random JIT instruction. NMI-to-NMI nesting, private storage in nested BPF
subprograms, cross-CPU overlap and latency remain open. This extends the
[hard-timer control](private-stack-entry-guard.md) with deterministic NMI
delivery rather than supplying a proof for every entry context.

Evidence: final `results/px3-private-stack-nmi-20261010-03/`, analyzed by
the prototype README and its neighboring
[18-record CSV](../../experiments/proto/archive/native-abi/private-stack-nmi/measurements.csv),
which also covers the two preceding setup failures. Linux KVM test image
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, 2026-10-03 23:25:12 UTC;
GCC 13.3.0, Clang 18.1.3, QEMU 8.2.2. No image copy or whole-image run.

## Root cause

The measured raw-tracepoint path checks per-program recursion before executing the compiled body. Actual hardware delivery and the native handler therefore succeed while the same compiled program contributes no inner work. Its zero value errors are consistent with suppressed execution, not a demonstration of safe simultaneous use of one private frame. The [probe, controller and exact JIT analysis](../../experiments/proto/archive/native-abi/private-stack-nmi/analysis.md) distinguish handler fires, body calls and misses. The source array is 128 bytes, while compiler spills produce the measured 344-byte frame; source-local size alone does not describe the storage at risk.

## Options and trade-offs

Keeping the guard preserves stock storage safety but drops all nested compiled work in this control, failing Linux fidelity if that work is required. Bypassing it is not a supported repair: the [earlier hard-timer negative](private-stack-entry-guard.md) demonstrates corruption, and stock semantics remain unchanged. Separate admitted instances execute the tested task/NMI overlap with extra JIT text and per-program private storage. They do not establish arbitrary NMI nesting, nested subprogram storage, cross-CPU overlap or a complete OS entry protocol. A compiler/runtime entry design covering those contexts requires more analysis and measured controls; no latency trade-off is isolated here. These obligations follow [Design P4/P7/P8](../../docs/design.md), rather than a new native/BPF coexistence mechanism.

## Decision and rule location

The [prototype README](../../experiments/proto/archive/native-abi/private-stack-nmi/analysis.md) and CSV retain the observed suppression and separate-instance control. [Design execution/context](../../docs/design.md) owns faithful compiled entry; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged stock safety and honest evidence. No runtime implementation or product policy is selected. The [implementation's PX3 questions](../history/2026-10-25-implementation-before-organization.md#px3-prototypes) retain deeper nesting and subprogram storage as open work.

## Notice it early

Count requested interrupts, actual handler fires, compiled body executions and recursion misses separately. Keep outer storage live across the interruption and inspect the actual private allocation and JIT frame, including spills. A successful outer value comparison with zero inner body calls is evidence of omission. Record the actual interrupted code: this NMI arrives inside a native request kfunc with BPF locals live, not at a random JIT instruction. The [retained 18-record extract](../../experiments/proto/archive/native-abi/private-stack-nmi/measurements.csv) preserves the two failed setups as well as final success.

## Related lessons

[Private-stack timer guard](private-stack-entry-guard.md), [recursion misses and omitted work](recursion-guard-skipped-work.md), [queued IST reuse](nmi-queued-ist-reuse.md), [exception-return live stack](gs-and-nmi-entry-state.md#nmi-exception-return-live-stack), [APIC request setup](x2apic-self-ipi-nmi-request.md).
