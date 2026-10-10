# Clang 18 BPF v3 could not select acquire/release loads and stores

On 2026-10-10 the [message-publication prototype](../../experiments/proto/message-publication/README.md)
compiled independent acquire-load and release-store controls using Clang
18.1.3, target BPF `-mcpu=v3`. Both failed instruction selection, with
`AtomicLoad` and `AtomicStore` diagnostics and compiler return code 1.
The combined control failed on the acquire load. Retained LLVM IR contains
the source acquire/release ordering, so the failure occurs after those
semantics reach the backend. This is a compiler/configuration fact, not a
claim about later LLVM versions or every BPF instruction-set target.

A separate supported version used volatile message accesses with locked
atomic add-zero before publishing ready and after reading it. LLVM selected
locked OR-zero; the stock verifier admitted 58 instructions and the Linux
JIT emitted 299 bytes. Four-vCPU KVM execution observed no stale payloads in
10,000 ordered trials. This stronger version modifies extra scratch storage
and can impose contention; it does not demonstrate direct source
acquire/release compilation or a generic product lowering.

The useful choice is to expose missing backend support early and preserve
the source ordering obligation. Removing ordering would change source
semantics. A supported atomic or instruction-specific operation needs its
own memory-ordering argument, allowed write fields and measured costs before
it could implement the source idiom. [Design P4](../design.md) owns this
requirement; this prototype adds no verifier policy.

Evidence: compressed `results/px3-message-publication-20261010-03/`, including
three compiler diagnostics, source LLVM IR, disassembly and real KVM logs.
Related: [plain fence selection](llvm-fence.md),
[message-passing controls](x86-message-publication-controls.md).
