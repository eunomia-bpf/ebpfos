# Nested assembly calls retained, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The file-assembly compiler now lowers a direct x86 call when the linked
source supplies a nonvariadic, nullary, void C prototype. It keeps the real
callee as an ordinary LLVM call. The original RCU scheduling thunk reaches
the direction-flag binding failure instead of the previous blanket nested-call
rejection. **The RCU read-side closure remains incomplete.**

The compiler fixture passes **100,000 native host comparisons** and
**2,048 paired four-vCPU KVM comparisons**, with zero differences. The KVM
oracle executes the original assembly and C in a separate native guest;
the eBPF guest executes their compiler output. This fixture is not Linux
RCU code and adds no configured Linux function or pilot coverage. Confirmed
lane totals remain **25 accepted/running functions, eight traced, 44,096
paired cases**. The offset-bound fix is complete; the requested RCU
read-side and user-memory transfer pilots remain unfinished.

LLVM MC identifies `CALL64pcrel32`. ELF relocations identify the entry only
when their addend and instruction-end bias resolve to that entry, rather
than a byte offset inside it. The source module must supply the C prototype;
the compiler does not manufacture one from the symbol's spelling. Arguments,
results, custom calling conventions, indirect transfers and missing
prototypes remain unsupported by this lowering. Existing tail-transfer
selection is unchanged.

A nested call retains memory, scheduling and other effects in the original
callee. SysV caller-saved general registers, arithmetic flags and SIMD lanes
become frozen unknown values. Source instructions or stack restores must
define every subsequently observed value; live unknowns stop compilation
before LLVM optimization can choose their value. Callee-saved registers and
the abstract save stack remain. Direction-flag state must be clear at a C
call or return. There is no native call import, body replacement, verifier
change, budget increase or post-codegen bytecode rewrite.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-asm-calls-20261007/final-unit`, `results/v-asm-calls-kvm-20261007`, [results/v-asm-calls-archive-readback-20261007.json (record)](../../archive/history/data/v-asm-calls-archive-readback-20261007.json.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-rcu-calls).
