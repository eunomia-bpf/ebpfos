# The stock private-stack guard skipped every same-program NMI call

The [NMI private-stack prototype](../../experiments/proto/private-stack-nmi/README.md)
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

Memory preservation and completion of required NMI work are separate
properties. This guard achieves the former for the shared instance by
omitting all nested compiled work. Separate instances answer this bounded
task/NMI question, with extra code and private storage; they do not establish
a general kernel entry strategy. [Design P4/P7/P8](../design.md) owns faithful
entry/context semantics; [AGENTS.md](../../AGENTS.md) owns safety and evidence.
No product gate, verifier change or runtime implementation is introduced.

The NMI interrupts native request code while BPF words remain live, not a
random JIT instruction. NMI-to-NMI nesting, private storage in nested BPF
subprograms, cross-CPU overlap and latency remain open. This extends the
[hard-timer control](private-stack-entry-guard.md) with deterministic NMI
delivery rather than supplying a proof for every entry context.

Evidence: final `results/px3-private-stack-nmi-20261010-03/`, analyzed by
the prototype README and its neighboring
[18-record CSV](../../experiments/proto/private-stack-nmi/measurements.csv),
which also covers the two preceding setup failures. Linux KVM test image
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, 2026-10-03 23:25:12 UTC;
GCC 13.3.0, Clang 18.1.3, QEMU 8.2.2. No image copy or whole-image run.
