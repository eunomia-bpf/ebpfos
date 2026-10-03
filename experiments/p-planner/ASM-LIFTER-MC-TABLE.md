# MC form classification (2026-10-03)

The pinned MC form probe constructs each scalar inline-asm call from the inventory signature, binds constraints through the same code as P, parses the expansion with LLVM's X86 assembler, and asks the IR lifter whether the complete `MCInst` stream is supported. The generator marks only accepted forms `ir_mc_lift` before preflight. The canonical runner builds the probe from the same committed P revision. Section directives remain with U.

Against the 958-form matching-image table, four forms are accepted: one `BSR32rr`, two `BSR64rr`, and one `BSF32rr`. These are the former exact-text scan forms. The old and new tables differ only at those four IDs (278, 279, 690, 861); all were already ready. The 32 native differential fixtures passed on 100,000 seeded inputs each, including the scan forms. The latest paired 999-function KVM set remains **250 compiled / 80 stock admitted** on both arms; this table step releases no additional preflight function (+0/+0 expected). Raw paired evidence: `results/p-asm-lifter-20261003/full/`; MC probe and table checks: `.build/p-asm-lifter-20261003/`.

The unlifted opcode inventory below uses the resulting lowering table and the 999 selected roots' direct-call closures. It excludes section templates and already lowered forms. Operand substitution for non-scalar forms is heuristic, so `<unparsed>` and MC names are diagnostic; counts are reachable sites, **not** mutually exclusive first failures. Full raw table: `results/p-asm-lifter-20261003/residue/unlifted-opcodes.tsv`.

| Opcode | Sites | Affected BusyBox functions |
| --- | ---: | ---: |
| CALL64pcrel32 | 12 | 641 |
| MOV32rs | 9 | 642 |
| LEA64r | 8 | 66 |
| MOV64rd | 6 | 641 |
| INC64m | 6 | 646 |
| CMPXCHG64rm | 6 | 646 |
| OR16mr | 5 | 642 |
| MOV32mr | 5 | 642 |

Next: bind memory and segment-relative operands with typed provenance, then lower their MC opcodes with canonical BPF atomics and L1 per-CPU services. The probe deliberately rejects unsupported forms; a table label alone never makes an opcode executable.

## Defined bit counts

The MC lifter also lowers `TZCNT32rr`, `TZCNT64rr`, `LZCNT32rr`, and `LZCNT64rr` to fixed-width IR. Zero yields the operand width, matching native x86. The 64-bit TZCNT inventory form (ID 298) now receives `ir_mc_lift` instead of the old exact-text KOperation label; the preflight clear set remains unchanged. All 43 differential fixtures passed 100,000 random inputs each and the four new bit-count forms passed explicit zero-input checks; BPF codegen passed. The current canonical rerun will test whether replacing the KOperation changes stock-verifier admission.
