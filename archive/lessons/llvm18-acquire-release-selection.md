# Clang 18 BPF v3 could not select acquire/release loads and stores

Source acquire/release ordering can reach LLVM IR intact and still lack an instruction selector in a particular BPF backend. A stronger supported diagnostic sequence does not establish a faithful general lowering for those source operations.

## What happened

The [2026-10-11 byte-address ABI control](../../experiments/v-verifier/BYTE-ADDRESS-ARITHMETIC-20261011.md)
also reaches `Cannot select ... AtomicStore` for a sequentially consistent
store with LLVM 18 BPF v3. The retained `host-atomic-store-attempt/` is a
backend failure, not a verifier verdict. The exclusion test uses a supported
sequentially consistent atomic XOR instead; product ordering and instructions
are unchanged. This does not establish direct atomic-store support.

On 2026-10-10 the [message-publication prototype](../../experiments/proto/archive/native-abi/message-publication/analysis.md), retained by [3f9943f9](https://github.com/eunomia-bpf/ebpfos/commit/3f9943f9),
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

## Root cause

The retained acquire/release IR and selector diagnostics locate the failure in Clang 18.1.3 BPF v3 instruction selection. They do not establish a failure in other LLVM versions or targets.

## Options and trade-offs

The useful choice is to expose missing backend support early and preserve
the source ordering obligation. Removing ordering would change source
semantics. A supported atomic or instruction-specific operation needs its
own memory-ordering argument, allowed write fields and measured costs before
it could implement the source idiom. [Design P4](../../docs/design.md) owns this
requirement; this prototype adds no verifier policy.

The locked scratch sequence costs extra writes and possible contention; it needs write authority and an ordering argument. A source-instruction KOperation would require its own faithful proof and emission support. Both require compiler work, and neither earns a performance claim from this coordinated native-carrier test. Dropping ordering is low effort but violates Linux semantics. These choices fit Design P1/P3/P4 only with their complete obligations.

## Decision and rule location

Direct acquire/release lowering remains open. [Design Compilation and P4](../../docs/design.md) owns the generic source-ordering requirement; the supported control is diagnostic evidence and changes no stock-verifier rule.

## Notice it early

Compile acquire loads and release stores independently with the actual LLVM and BPF target. Inspect ordering in IR and the emitted instruction or first selector error before treating a successful substitute as source support.

## Related lessons

Evidence: compressed `results/px3-message-publication-20261010-03/`, including
three compiler diagnostics, source LLVM IR, disassembly and real KVM logs.
[Plain fence selection](llvm-fence.md),
[message-passing controls](x86-message-publication-controls.md).
