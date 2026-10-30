# Native-sequence object format, version 1

C6 carries x86 inline assembly through the LLVM BPF backend. These programs
require privileged trusted loading: the normal verifier must reject a native
sequence because it does not reason about its bytes. Repository and tier rules
are in [AGENTS.md](../../AGENTS.md) and [the staged plan](../../docs/design/staged-plan.md).

One sequence occupies one eight-byte BPF instruction: `code=0x85`
(`BPF_JMP|BPF_CALL`), `dst_reg=0`, `src_reg=5`
(`BPF_PSEUDO_NATIVE_SEQ`), `off=0`, and `imm` is the unsigned byte offset
of its record in `.bpf.native`. It is neither a call nor a BPF subprogram.
There are no inline payload slots. All integers below are little endian.
`.bpf.native` is a non-allocated `SHT_PROGBITS` section, aligned to eight.
Records are contiguous, padded to eight bytes, and start with this 64-byte header:

| Offset | Type | Meaning |
|---:|---|---|
| 0 | u32 | Magic `0x3151534e` (`NSQ1`) |
| 4 | u32 | Complete record size, including padding |
| 8 | u16 | Version, 1 |
| 10 | u16 | Header size, 64 |
| 12 | u32 | Flags: bit 0 side effects, 1 memory clobber, 2 flags clobber, 3 align stack |
| 16 | u32 | Embedded x86 ELF offset, relative to this record |
| 20 | u32 | Embedded x86 ELF byte size |
| 24 | u32 | Operand binding table offset, relative to this record |
| 28 | u32 | Operand binding count |
| 32 | u32 | Goto target table offset, relative to this record |
| 36 | u32 | Goto target count |
| 40 | u16 | BPF register read mask |
| 42 | u16 | BPF register write mask, including mapped clobbers |
| 44 | u16 | Physical x86 GPR clobber mask |
| 46 | u16 | Physical x86 scratch save/restore mask |
| 48 | u32[4] | Reserved, zero |

An operand binding is eight bytes: `u16 operand, u8 bpf_reg, u8 width,
u16 flags, u16 reserved`. `operand` is its LLVM inline-asm operand number;
width is in bits. A legalized multi-register integer has one row per register
part, ordered from its low word to its high word, repeating the operand number;
width describes that part. An indirect memory operand binds its address register.
Flags are input=1, output=2, tied=4, early-clobber=8,
address=16, fixed-register=32. A tied operand can have both input and output.
Immediate and symbol operands are already assembled and have no binding row.
Floating-point and fixed-vector values use bit-pattern carriers in these same
rows. Vector parts are packed into contiguous integer words, independent of
the source lane width. The embedded native moves transfer those words to the
selected SIMD register and capture its outputs on every exit; wider transfers
use ordinary private LLVM spill storage. These are operand transfers, with no
change to the record layout or the ordinary function-entry ABI.
x87 operands use these same rows, with their extended width retained while
LLVM uses padded carriers. Native stack inputs are loaded and distinct
outputs captured at extended precision; typed aliases round independently.
Tied/popped inputs and unused stack entries are consumed on every exit.
Source FPU-context obligations remain unchanged.
BPF masks use register numbers as bit positions. The mapping is
`0:rax, 1:rdi, 2:rsi, 3:rdx, 4:rcx, 5:r8, 6:rbx, 7:r13,
8:r14, 9:r15, 10:rbp, 11:rsp, 12:r9, 14:rbp`. Registers 11/14
are explicit native stack-ABI operands, reserved from ordinary allocation.
Register 13 is reserved for verifier argument typing, never an assembly operand.
Native RBP/EBP bindings use register 14. Register 10 describes the local frame,
which the JIT can remap when it aligns the stack. The compiler materializes
aligned local addresses into ordinary allocated GPRs before a native sequence
and keeps those address carriers live through result captures. The native
fragment therefore does not embed that remapped local-frame register.
Physical masks
use the x86 encoding order `rax,rcx,rdx,rbx,rsp,rbp,rsi,rdi,r8..r15`.
The compiler declares mapped clobbers to register allocation. The JIT includes
the read/write masks in its ordinary register-use accounting and function-entry
preservation of mapped callee-saved registers. The JIT saves and restores
clobbered scratch registers (r10/r11/r12) on every exit,
including goto exits; scratch preservation must not change flags or the
stack address seen by the source bytes (use reserved spill slots when needed). RBP and
RSP retain the surrounding function's frame and stack on every exit.
Compiler output adaptation, including flag outputs, finishes on every exit
before the JIT restores its scratch registers.

Native non-GPR clobbers are checked by the same x86 MC register parser as the
statement. They have no GPR mask bits: the BPF compiler has no values allocated
in those registers. Their source bytes remain unchanged, and their execution
uses the original source's FPU and machine-state context discipline.

A goto target is eight bytes: `u32 ordinal, s32 delta`. The target is the
BPF instruction at `sequence_instruction_index + 1 + delta`, in the same
BPF code section. The embedded ELF refers to it as the undefined symbol
`__bpf_native_goto_<ordinal>`. Deltas use the final BPF layout, after register
allocation and instruction expansion. A loader must adjust them when it
rewrites BPF instruction positions, just as it adjusts ordinary branches.

The embedded object is ordinary ELF64 `ET_REL`, `EM_X86_64`, produced by
LLVM's x86 assembler. Its `.text` is the sequence's fallthrough code, entered
at byte zero, with no added call or return. Other executable sections,
`.altinstructions`, `.altinstr_replacement`, `__jump_table`, `__ex_table`,
local symbols, undefined native symbols and all their `SHT_RELA` records
are retained with their normal x86 meanings. LLVM's assembler resolves local
branches and chooses their widths. References to BPF goto labels remain
relocations. Ordinary undefined symbols resolve through the native linker.
No native address or source-function instruction offset is frozen into it.

The loader copies records into its load request and resolves their native
symbols; it preserves the records through BPF fixups. The x86 JIT emits the
`.text` bytes at the sequence position and resolves relocation fields against
the emitted sections and final goto addresses. Runtime loading registers the
patch and exception tables for the emitted text. A1 export carries the same
sections, symbols and relocations into its x86 output object, rebasing them
onto the new JIT locations. Neither route drops unknown allocated sections;
an actually unsupported relocation/section is a JIT failure retaining the
whole function native. No check runs on the function's ordinary call path.

The small fixture is generated by
`python3 runtime/tests/fixtures/native_sequence_object.py OUTPUT.o`.
It contains a static-key goto, an alternative, an exception fixup, a barrier
and a bound register operand. It is an object-format control, not execution
or verification evidence. Its source and the format test are committed with
this document; the generated object is reproducible and also supplied as
`runtime/tests/fixtures/native-sequence-v1.bpf.elf`.
