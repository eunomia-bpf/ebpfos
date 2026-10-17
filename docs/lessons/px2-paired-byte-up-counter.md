# An admitted byte-source loop actually used a widened 64-bit counter

The source counter type does not identify the progress value that the stock verifier sees after optimization. An admitted source-byte loop can have a wider emitted counter, so its result cannot answer whether a retained byte-width loop admits.

## What happened

On 2026-10-10 [cf2a02b8](https://github.com/eunomia-bpf/ebpfos/commit/cf2a02b8) published the
[Prototype and analysis](../../experiments/proto/archive/native-abi/paired-byte-up-counter/README.md),
[eight-row CSV](../../experiments/proto/archive/native-abi/paired-byte-up-counter/results.csv), raw
`results/proto-paired-byte-up-counter-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

The earlier [byte countdown](px2-paired-byte-counter.md) retained an i8
counter, emitted a masked temporary for the zero test and exhausted the
stock pending-path budget. This follow-up counts upward with
`completed < pairs`, where the source bound is unsigned 32-bit and 0–31.
Only the source counter changes between unsigned byte and unsigned 32-bit.
Both run the same paired 64-bit recurrence and odd tail. All eight programs
loaded and matched 32,768 native cases, including odd/even/zero counts and
large raw inputs.

In the optimized byte-source callee, LLVM widened both the loop-carried
counter and comparison bound to i64. The u32-source callee retained i32.
Both emitted loops test the actual carried counter directly, without the
byte mask/copy. They have 19 callee slots and 81 whole-program slots; the
byte-source JIT is 414 bytes versus 408 for u32 source. Caller bytes stayed
equal across source widths before relocation, and loaded callee bytes
matched emitted bytes. The arithmetic and two scalar arguments stayed
64-bit. These observations identify the final optimized form, not which
individual LLVM pass performed the widening.

Proof statistics were identical across source widths: ascending static
430 processed instructions, 23/22 total/peak states, maximum four
states/instruction; descending static 382, 17/17, maximum four;
independent globals 245, 11/11, maximum two with either mask assignment.
All four named globals verified independently. No stock limit was reached;
cycles and verification time were unmeasured.

## Root cause

The upward source version avoids the previous rejection after an ordinary
LLVM transformation changed the progress representation. It therefore
cannot establish that the verifier bounds a retained byte-width upward
loop, nor isolate loop direction from width. A source-level comparison
must report the actual optimized integer widths and tested registers.
The bounded source range permits widening here; this is no generic Linux
rewrite, product rule or WK admission gain.

## Options and trade-offs

Changing direction is valid for this closed pure recurrence but does not isolate source width because optimization changes the byte counter too. Forcing retained-width progress provides a different control and can increase proof work. Reading optimized IR and final registers costs host analysis but preserves the actual comparison. Wider arithmetic may cost JIT bytes without changing stock proof counters; no cycles were measured. Generic Linux rewrites must preserve every intermediate effect, fault and exit, as [Design P2–P4](../design.md) requires; no stock budget change is justified.

## Decision and rule location

The prototype records source and optimized widths separately. [Design Compilation/Measurement](../design.md) owns faithful lowering and admission scope, and [AGENTS.md](../../AGENTS.md) owns unchanged verifier semantics. There is no product rewrite from this control.

## Notice it early

Compare source widths, loop PHIs, comparison widths and actual carried/tested BPF registers before attributing admission to a byte counter. Retain the same bounded source work, native comparison and linkage/caller controls.

## Related lessons

[Byte countdown](px2-paired-byte-counter.md), [retained byte equality](px2-paired-byte-equality.md), [counter width](px2-paired-counter-width.md).
