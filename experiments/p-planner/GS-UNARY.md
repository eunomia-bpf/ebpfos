# Parsed per-CPU INC/DEC (2026-10-04)

The MC lifter now accepts parsed `INC32m`, `DEC32m`, `INC64m`, and `DEC64m`
when `%gs` addresses a naturally aligned, named per-CPU object. It resolves
the current-CPU pointer through BPF helper 154 and emits one sequentially
consistent atomic add or subtract. A tied `={@cce}` or `={@ccz}` output is
computed from the updated value. The same zero-flag rule also covers ordinary
memory ADD/SUB; unsupported flags and untyped per-CPU pointers still fail
closed. U's preemption-specific lowering remains before P.

The original x86 templates and lifted IR matched on 100,000 seeded inputs
per fixture for INC/DEC at both widths and DEC with equality output. Explicit
zero, one, and maximum-word cases cover flag and wraparound boundaries. The
lifted fixtures emit BPF ELF with LLVM 18. An untyped pointer and `%fs`
operand remain inline asm. The existing ordinary memory RMW,
memory-flag, and per-CPU GS differential suites still pass. Raw logs:
`results/p-asm-lifter-20261004/gs-unary/`.

The matching-image 1,031-root MC probe newly accepts nine forms (IDs 280–285,
853, 855, 858; 380 whole-image source sites). U's machine table already marks
all nine exact forms ready,
so the paired preflight is unchanged: 1,130 direct unmapped functions, 12,590
blocked closures, and **737/1,031** selected roots blocked. There are **zero**
preflight-cleared roots and zero changes in first blocking callee. The dentry
hubs `___d_drop` and `__d_lookup` still stop first on the runtime-patched
`shrl` convention, which belongs to U's section pass. `refill_sheaf` still
requires a 128-bit compare-exchange KOperation, and `extract_entropy` still
requires random-instruction KOperations; Q owns those effects.

The current cohort's remaining non-section MC residue is diagnostic: counts
are reachable sites and nonexclusive selected-root closures, not first
failures. The full raw table is
`results/p-asm-lifter-20261004/gs-unary/unlifted-opcodes.tsv`.

| Unlifted opcode | Sites | Affected BusyBox roots |
| --- | ---: | ---: |
| `STI` | 143 | 716 |
| `CLI` | 117 | 716 |
| `PUSHF64` | 114 | 706 |
| `POP64r` | 113 | 706 |
| `CALL64pcrel32` | 12 | 662 |
| `MOV32rs` | 9 | 663 |
| `LEA64r` | 8 | 70 |
| `MOV64rd` | 6 | 662 |

The full same-image 1,031-function KVM round emits **265 BPF objects and
admits 95 with the stock verifier**, versus the preceding ordinary baseline
**265/95**: **+0 compiled / +0 admitted**. The compiled and admitted function
sets are identical, and all three guest batches reached `F_GUEST_END`.
`___task_rq_lock` advances from an invalid inline-asm register diagnostic to
LLVM 18's `Not supported instr: <MCInst 26>` backend error; its P log changes
from 16 to 18 lifted calls. It still emits no BPF object. Raw paired coverage:
`results/m2-canonical-f696-20261004/standard-b691/coverage.tsv` and
`results/p-asm-lifter-20261004/gs-unary/canonical/coverage.tsv`.
