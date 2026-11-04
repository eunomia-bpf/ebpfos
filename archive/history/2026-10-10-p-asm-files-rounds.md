# p-asm-files — retained report and round record

Archived on 2026-10-10. These are historical snapshots; current work follows [the implementation plan](../../docs/implementation.md). No technical sections were removed. Paths in commands retain their original repository working-directory meaning; Markdown links are rebased.

<a id="census"></a>

## Original report: `experiments/p-asm-files/CENSUS.md`

<a id="census-configured-image-functions-without-ir-bodies"></a>
# Configured-image functions without IR bodies

Canonical BusyBox image: `20261006-2d3e88d9f`, Linux `2d3e88d9f`, LLVM 18.1.3.

The read-only C++ census covers all 497 missing bodies in the original 21,462-function M2 denominator. 69 have matching assembled-object source candidates. The lane started with 66 assembled-source matches and 54 decoded but unattributed extents; their 120 rows remain ranked below by the number of original-IR image closures that reach each body. Counts overlap. Inline-assembly callers are reported separately because M2's headline graph does not include those edges. Intrinsic memory operations also do not add ordinary C call edges.

The 374 `__SCT__*` entries belong to lane SC. Under `docs/design.md` (commit `3ccb12e3`) they compile to typed runtime bindings; their trampoline bytes are not assembly bodies to lift. They remain in the raw 497-row census for denominator accounting and are excluded from the lane ranking below. Two explicit IR aliases (`cpu_show_ghostwrite`, `sched_clock_noinstr`) and the one zero-size extent are also accounted separately.

LLVM MC identifies 47 of the originally unattributed extents as weak module-assembly aliases of an existing C IR definition. Each alias and its target have exactly the same address and size in the saved image. These are additional names for existing code, not 47 distinct assembly implementations. They remain explicit rows and are not inferred admitted. LLVM MC also identifies 4 non-trampoline module-assembly labels; three in `arch/x86/kernel/alternative.c` have reconstructed object bytes matching the saved image. `int3_selftest_asm` needs its exception context; `int3_selftest_callee` and `nop_func` are plain computation. Neither a label nor an assignment supplies a calling convention.

The persistent canonical `vmlinux` has changed. Code and special sections below come from the ELF extracted from the original pinned `image.bzImage`, with addresses and exact extents from its saved LLD map. The stripped ELF has no symbol table. Ordinary object input uses ELF symbols and relocations. Source attribution compares every non-relocation byte and exact symbol size with the image; a candidate that differs is retained as unconfirmed. It is never used as an image replacement.

Rows without a matching object remain explicitly unresolved. No source filename or ABI is inferred from an entry name. An unattributed extent is not asserted to originate in a `.S` file: boot-time C code outside the linked IR and compiler-generated code also need source attribution.

Section records use the x86 Linux layouts: 14-byte `alt_instr`, 12-byte `exception_table_entry`, and 16-byte `jump_entry`, with each signed relative address based on its own field. The configured jump table is empty. The opcode histogram describes the original pre-boot bytes, including unreachable instructions and padding inside symbol extents; it does not claim that alternatives have been applied. Full records, caller constraints and blocked root names are in raw JSON.

Decode results: 496 complete symbol extents, 0 decoding failures, 1 missing sized extents (`ftrace_ops_list_func`, zero-size in the saved map).

Raw: `results/p-asm-files-20261007/` (`census.json`, `objects.tsv`, extracted `image.elf`, build/census/extraction logs). Tool: `tools/componentizer/plan/asm_file_census.cpp`; shared decoder: `asm_object.h`.

The module-assembly attribution update is in `results/p-asm-attribution-20261007/census-with-module.json`. `asm_module_symbols.h` records MC labels, weak attributes and single-symbol assignments; expressions with offsets are not alias definitions. `asm_module_object.cpp` assembles unchanged original module assembly through MC, including its symbols, code sections and relocations. The `alternative.c` compilation unit supplies its own source filename. The module parser completes with zero diagnostics; an incomplete parse remains reported explicitly.

This read-only census establishes no KVM execution or stock admission and removes no unavailable-body barrier. Compilation batches and their measured headlines are in [STATUS.md](../../experiments/p-asm-files/STATUS.md); the shared headline belongs to M2.

| Function | Original closures blocked | Inline callers | Source / attribution | Bytes | Caller ABI | Sections | MC opcodes (count) |
| --- | ---: | ---: | --- | ---: | --- | --- | --- |
| `copy_mc_enhanced_fast_string` | 8643 | 0 | arch/x86/lib/copy_mc_64.S | 15 | i64 (ptr, ptr, i32) | __ex_table | MOV64rr:3, MOVSB:1, RET64:2, XOR32rr:1 |
| `__switch_to_asm` | 8639 | 0 | arch/x86/entry/entry_64.S | 70 | ptr (ptr, ptr) | .altinstructions | JMP_1:1, JMP_4:1, MOV64mr:1, MOV64rm:1, NOOP:29, POP64r:6, PUSH64r:6 |
| `blake2s_compress_avx512` | 355 | 0 | lib/crypto/x86/blake2s-core.S | 368 | void (ptr, ptr, i64, i32) | none observed | ADD64ri8:2, DEC64r:1, DEC8r:1, JCC_4:2, JMP_1:1, LEA64r:1, MOV8ri:1, NOOPL:1, NOOPW:2, RET64:1, VEXTRACTI128rr:2, VMOVDI2PDIrr:1, VMOVDQAYrr_REV:2, VMOVDQArm:2, VMOVDQArr:2, VMOVDQArr_REV:1, VMOVDQUYrm:2, VMOVDQUmr:2, VMOVDQUrm:3, VMOVPQI2QImr:1, VPADDDrr:12, VPADDQrr:1, VPERMI2DZ256rr:2, VPMOVZXBDYrm:2, VPRORDZ128ri:8, VPSHUFDri:6, VPTERNLOGDZ128rri:2, VPXORrr:9, VZEROUPPER:1 |
| `blake2s_compress_ssse3` | 355 | 0 | lib/crypto/x86/blake2s-core.S | 576 | void (ptr, ptr, i64, i32) | none observed | ADD64ri8:2, CMP64rr:1, DEC64r:1, JCC_4:2, JMP_1:1, LEA64r:2, MOVDI2PDIrm:16, MOVDI2PDIrr:1, MOVDQArm:3, MOVDQArr:7, MOVDQUmr:2, MOVDQUrm:3, MOVPQI2QImr:1, MOVZX32rm8:16, NOOPL:1, NOOPW:1, PADDDrr:12, PADDQrr:1, PORrr:4, PSHUFBrr:4, PSHUFDri:6, PSLLDri:4, PSRLDri:4, PUNPCKLDQrr:8, PUNPCKLQDQrr:4, PXORrm:1, PXORrr:12, RET64:1 |
| `asm_load_gs_index` | 81 | 0 | arch/x86/entry/entry_64.S | 28 | void (i16) | .altinstructions, __ex_table | JMP_1:1, MOV32sr:2, NOOP:10, RET64:1, SWAPGS:3, XOR32rr:1 |
| `ibt_selftest` | 9 | 0 | arch/x86/kernel/ibt_selftest.S | 9 | i32 () | none observed | JMP64r:1, LEA64r:1 |
| `int3_selftest_asm` | 6 | 0 | arch/x86/kernel/alternative.c | 6 | void (ptr) | none observed | INT3:1, NOOP:4, RET64:1 |
| `copy_to_nontemporal` | 3 | 0 | arch/x86/lib/copy_user_uncached_64.S | 327 | i64 (ptr, ptr, i64) | __ex_table | ADD64ri8:14, CMP32ri8:5, DEC32r:2, INC64r:2, JCC_1:11, JCC_4:2, JMP_1:1, JMP_4:2, MOV16mr:2, MOV16rm:2, MOV32rm:3, MOV32rr:3, MOV64rm:9, MOV8mr:2, MOV8rm:2, MOVNTI_64mr:9, MOVNTImr:3, NOOP:1, RET64:3, SFENCE:2, SUB32ri8:15, TEST32rr:1, TEST8ri:7 |
| `csum_partial_copy_generic` | 3 | 0 | arch/x86/lib/csum-copy_64.S | 467 | i32 (ptr, ptr, i32) | __ex_table | ADC32rr:4, ADC64rr:11, ADD32rr:2, ADD64ri8:1, ADD64rr:3, AND32ri8:2, CLC:3, CMP32ri8:1, DEC32r:3, JCC_1:9, JCC_4:4, JMP_1:2, JMP_4:3, LEA64r:13, MOV16mr:2, MOV16rm:2, MOV32mr:1, MOV32ri:2, MOV32rm:1, MOV32rr:5, MOV64mr:14, MOV64rm:14, MOV64rr:1, MOV8mr:2, MOV8rm:2, NOOP:1, NOOPL:2, NOOPW:2, PREFETCHT0:1, RET64:1, ROL32ri:1, ROR64r1:1, SHL32ri:1, SHR32r1:1, SHR32ri:1, SHR64ri:2, SUB64ri8:3, TEST64rr:1, TEST8ri:5, XOR32rr:5 |
| `asm_acpi_mp_play_dead` | 2 | 0 | arch/x86/kernel/acpi/madt_playdead.S | 18 | void (i64, i64) | none observed | AND64ri32:1, JMP64r:1, MOV64cr:2, MOV64rc:1 |
| `rdmsr_safe_regs` | 2 | 0 | arch/x86/lib/msr-reg.S | 78 | i32 (ptr) | __ex_table | ENDBR64:1, JMP_1:1, MOV32mr:7, MOV32ri:1, MOV32rm:7, MOV32rr:1, MOV64rr:1, POP64r:2, PUSH64r:2, RDMSR:1, RET64:1, XOR32rr:1 |
| `wrmsr_safe_regs` | 2 | 0 | arch/x86/lib/msr-reg.S | 78 | i32 (ptr) | __ex_table | ENDBR64:1, JMP_1:1, MOV32mr:7, MOV32ri:1, MOV32rm:7, MOV32rr:1, MOV64rr:1, POP64r:2, PUSH64r:2, RET64:1, WRMSR:1, XOR32rr:1 |
| `__memcpy` | 1 | 0 | arch/x86/lib/memcpy_64.S | 15 | ptr (ptr, ptr, i64) | .altinstructions | ENDBR64:1, JMP_1:1, MOV64rr:2, MOVSB:1, RET64:1 |
| `__pi_startup_64_load_idt` | 1 | 0 | unresolved | 92 | void (ptr) | none observed | ADD64ri8:1, ENDBR64:1, JCC_1:1, LEA64r:1, LIDT64m:1, MOV16mi:1, MOV16mr:2, MOV32mi:2, MOV32mr:1, MOV32rr:1, MOV64mr:1, MOV64rr:1, RET64:1, SHR32ri:1, SHR64ri:1, SUB64ri8:1, TEST64rr:1 |
| `copy_page` | 1 | 0 | arch/x86/lib/copy_page_64.S | 15 | void (ptr, ptr) | .altinstructions | ENDBR64:1, JMP_1:1, MOV32ri:1, MOVSQ:1, RET64:1 |
| `sha256_ni_finup2x` | 1 | 0 | lib/crypto/x86/sha256-ni-asm.S | 2391 | void (ptr, ptr, ptr, i32, ptr, ptr) | none observed | ADD32ri8:1, ADD32rr:1, ADD64ri8:2, AND32ri8:1, AND64ri8:1, BSWAP64r:1, CMP32ri8:2, JCC_1:1, JCC_4:5, JMP_1:3, JMP_4:2, LEA64r:2, MOV32ri:6, MOV32rr:1, MOV64mr:1, MOV64rm:1, MOV64rr:2, MOV64toPQIrr:1, MOVDI2PDIrr:2, MOVDQAmr:20, MOVDQArm:25, MOVDQArr:81, MOVDQUmr:12, MOVDQUrm:38, PADDDrm:4, PADDDrr:56, PALIGNRrri:24, POP64r:2, PSHUFBrr:12, PSHUFDri:38, PSLLDQri:1, PUNPCKHQDQrr:3, PUNPCKLQDQrr:3, PUSH64r:2, PXORrr:6, RET64:1, ROR64ri:1, SHA256MSG1rr:24, SHA256MSG2rr:24, SHA256RNDS2rr:64, SHL64ri:1, SUB32ri8:2, SUB32rr:1, SUB64ri32:1, SUB64ri8:1, SUB64rr:4, XOR32rr:1 |
| `sha256_ni_transform` | 1 | 0 | lib/crypto/x86/sha256-ni-asm.S | 761 | void (ptr, ptr, i64) | none observed | ADD64ri8:1, ADD64rr:1, CMP64rr:1, JCC_4:1, LEA64r:1, MOVDQArm:17, MOVDQArr:16, MOVDQUmr:2, MOVDQUrm:6, PADDDrr:30, PALIGNRrri:12, PSHUFBrr:4, PSHUFDri:4, PUNPCKHQDQrr:18, PUNPCKLQDQrr:2, RET64:1, SHA256MSG1rr:12, SHA256MSG2rr:12, SHA256RNDS2rr:32, SHL64ri:1 |
| `sha256_transform_avx` | 1 | 0 | lib/crypto/x86/sha256-avx-asm.S | 3236 | void (ptr, ptr, i64) | none observed | ADD32rm:32, ADD32rr:120, ADD64ri8:3, ADD64rr:1, AND32rr:72, AND64ri8:1, CMP64rm:1, JCC_4:3, LEA64r:1, MOV32mr:8, MOV32rm:8, MOV32rr:120, MOV64mr:2, MOV64ri32:2, MOV64rm:1, MOV64rr:2, NOOPL:1, OR32rr:48, POP64r:6, PUSH64r:6, RET64:1, SHL64ri:1, SHLD32rri8:144, SUB64ri8:3, VMOVDQAmr:6, VMOVDQArm:3, VMOVDQArr:2, VMOVDQUrm:4, VPADDDrm:6, VPADDDrr:16, VPALIGNRrri:8, VPORrr:4, VPSHUFBrr:12, VPSHUFDri:8, VPSLLDri:8, VPSRLDri:20, VPSRLQri:16, VPXORrr:28, XOR32rr:144 |
| `sha256_transform_rorx` | 1 | 0 | lib/crypto/x86/sha256-avx2-asm.S | 4343 | void (ptr, ptr, i64) | none observed | ADD32rm:48, ADD32rr:192, ADD64ri32:1, ADD64ri8:4, AND32rr:96, AND64ri8:1, CMP64ri32:3, CMP64rm:2, CMP64rr:1, JCC_1:1, JCC_4:6, JMP_1:1, JMP_4:1, LEA64r:7, MOV32mr:16, MOV32rm:16, MOV32rr:96, MOV64mr:4, MOV64rm:4, MOV64rr:2, NOOP:1, NOOPL:1, OR32rr:64, POP64r:6, PUSH64r:6, RET64:1, RORX32ri:192, SHL64ri:1, SUB64ri32:1, VMOVDQAYmr:6, VMOVDQAYrm:6, VMOVDQAYrr:2, VMOVDQUYrm:4, VMOVDQUrm:4, VPADDDYrm:6, VPADDDYrr:16, VPALIGNRYrri:8, VPERM2I128rr:4, VPORYrr:4, VPSHUFBYrr:12, VPSHUFBrr:4, VPSHUFDYri:8, VPSLLDYri:8, VPSRLDYri:20, VPSRLQYri:16, VPXORYrr:28, VZEROUPPER:1, XOR32rr:192, XOR64rr:2 |
| `sha256_transform_ssse3` | 1 | 0 | lib/crypto/x86/sha256-ssse3-asm.S | 3328 | void (ptr, ptr, i64) | none observed | ADD32rm:32, ADD32rr:120, ADD64ri8:3, ADD64rr:1, AND32rr:72, AND64ri8:1, CMP64rm:1, JCC_4:3, LEA64r:1, MOV32mr:8, MOV32rm:8, MOV32rr:120, MOV64mr:2, MOV64ri32:2, MOV64rm:1, MOV64rr:2, MOVDQAmr:6, MOVDQArm:7, MOVDQArr:42, MOVDQUrm:4, NOOP:1, NOOPW:1, OR32rr:48, PADDDrm:2, PADDDrr:20, PALIGNRrri:8, POP64r:6, PORrr:4, PSHUFBrr:12, PSHUFDri:8, PSLLDri:8, PSRLDri:20, PSRLQri:16, PUSH64r:6, PXORrr:28, RET64:1, ROR32ri:144, SHL64ri:1, SUB64ri8:3, XOR32rr:144 |
| `write_ibpb` | 1 | 6 | arch/x86/entry/entry.S | 47 | void (); ={rsp},{rsp},~{rax},~{rcx},~{rdx},~{memory},~{dirflag},~{fpsr},~{flags} | .altinstructions | JMP_1:1, MOV32ri:1, MOV32rm:1, NOOP:29, RET64:1, WRMSR:1, XOR32rr:1 |
| `__WARN_trap` | 0 | 0 | arch/x86/entry/entry.S | 6 | void (ptr, ...) | none observed | RET64:1, UD1Qm:1 |
| `__clear_pages_unrolled` | 0 | 6 | arch/x86/lib/clear_page_64.S | 58 | ={cx},={di},={rsp},{ax},0,1,{rsp},~{cc},~{memory},~{dirflag},~{fpsr},~{flags} | none observed | DEC64r:1, ENDBR64:1, JCC_1:1, LEA64r:1, MOV64mr:8, NOOP:1, NOOPL:1, RET64:1, SHR64ri:1 |
| `__fentry__` | 0 | 0 | arch/x86/kernel/ftrace_64.S | 1 | void () | none observed | RET64:1 |
| `__get_user_1` | 0 | 0 | arch/x86/lib/getuser.S | 29 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | CMOV64rr:1, CMP64rr:1, MOV64ri:1, MOVZX32rm8:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__get_user_2` | 0 | 0 | arch/x86/lib/getuser.S | 29 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | CMOV64rr:1, CMP64rr:1, MOV64ri:1, MOVZX32rm16:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__get_user_4` | 0 | 0 | arch/x86/lib/getuser.S | 28 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | CMOV64rr:1, CMP64rr:1, MOV32rm:1, MOV64ri:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__get_user_8` | 0 | 0 | arch/x86/lib/getuser.S | 29 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | CMOV64rr:1, CMP64rr:1, MOV64ri:1, MOV64rm:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__get_user_nocheck_1` | 0 | 0 | arch/x86/lib/getuser.S | 15 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOVZX32rm8:1, NOOP:9, RET64:1, XOR32rr:1 |
| `__get_user_nocheck_2` | 0 | 0 | arch/x86/lib/getuser.S | 15 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOVZX32rm16:1, NOOP:9, RET64:1, XOR32rr:1 |
| `__get_user_nocheck_4` | 0 | 0 | arch/x86/lib/getuser.S | 14 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV32rm:1, NOOP:9, RET64:1, XOR32rr:1 |
| `__get_user_nocheck_8` | 0 | 0 | arch/x86/lib/getuser.S | 15 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV64rm:1, NOOP:9, RET64:1, XOR32rr:1 |
| `__memmove` | 0 | 0 | arch/x86/lib/memmove_64.S | 425 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ADD64ri8:2, ADD64rr:3, CLD:1, CMP64ri32:2, CMP64ri8:7, CMP64rr:2, CMP8rr:2, ENDBR64:1, JCC_1:13, JCC_4:2, JMP_1:4, JMP_4:3, LEA64r:7, MOV16mr:2, MOV16rm:2, MOV32mr:2, MOV32rm:2, MOV64mr:16, MOV64rm:16, MOV64rr:5, MOV8mr:1, MOV8rm:1, MOVSQ:2, NOOP:7, NOOPL:2, NOOPW:2, RET64:1, SHR64ri:2, STD:1, SUB64ri8:4, SUB64rr:2 |
| `__memset` | 0 | 0 | arch/x86/lib/memset_64.S | 21 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ENDBR64:1, JMP_1:1, MOV64rr:3, MOV8rr:1, RET64:1, STOSB:1 |
| `__pi___startup_64` | 0 | 0 | unresolved | 711 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ADD32ri:1, ADD32rr:1, ADD64i32:1, ADD64mr:5, ADD64ri8:2, ADD64rr:2, AND32i32:2, AND32ri:5, AND32rr:2, AND8mi:2, BT32ri8:3, CDQE:1, CMOV32rr:3, CMP32ri:2, CMP64i32:1, CMP64ri32:1, CMP64rr:3, DEC32r:1, DEC64r:1, DIV32m:2, ENDBR64:3, INC32r:5, INC64r:2, JCC_1:14, JMP_1:5, JMP_4:1, LEA64_32r:5, LEA64r:12, MOV32mi:5, MOV32ri:5, MOV32rr:3, MOV64mr:12, MOV64rc:1, MOV64ri32:2, MOV64rm:1, MOV64rr:11, MOV8rm:4, MOVSX64rr32:6, NEG32r:1, OR64ri8:1, POP64r:3, PUSH64r:3, RET64:1, SHL64ri:1, SHR32ri:2, SHR64rCL:5, SHR64ri:4, SUB32rr:2, SUB64rr:3, TEST32ri:1, TEST32rr:3, TEST64rr:1, TEST8ri:1, XOR32rr:7 |
| `__pi_memcpy` | 0 | 0 | arch/x86/lib/memcpy_64.S | 15 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ENDBR64:1, JMP_1:1, MOV64rr:2, MOVSB:1, RET64:1 |
| `__pi_memset` | 0 | 0 | arch/x86/lib/memset_64.S | 21 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ENDBR64:1, JMP_1:1, MOV64rr:3, MOV8rr:1, RET64:1, STOSB:1 |
| `__pi_startup_64_setup_gdt_idt` | 0 | 0 | unresolved | 70 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ADD64ri8:1, ENDBR64:1, LEA64r:2, LGDT64m:1, LIDT64m:1, MOV16mi:2, MOV32ri:1, MOV32sr:3, MOV64mr:2, RET64:1, SUB64ri8:1 |
| `__put_user_1` | 0 | 0 | arch/x86/lib/putuser.S | 21 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV64rr:1, MOV8mr:1, NOOP:6, OR64rr:1, RET64:1, SAR64ri:1, XOR32rr:1 |
| `__put_user_2` | 0 | 0 | arch/x86/lib/putuser.S | 22 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV16mr:1, MOV64rr:1, NOOP:6, OR64rr:1, RET64:1, SAR64ri:1, XOR32rr:1 |
| `__put_user_4` | 0 | 0 | arch/x86/lib/putuser.S | 21 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV32mr:1, MOV64rr:1, NOOP:6, OR64rr:1, RET64:1, SAR64ri:1, XOR32rr:1 |
| `__put_user_8` | 0 | 0 | arch/x86/lib/putuser.S | 22 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV64mr:1, MOV64rr:1, NOOP:6, OR64rr:1, RET64:1, SAR64ri:1, XOR32rr:1 |
| `__put_user_nocheck_1` | 0 | 0 | arch/x86/lib/putuser.S | 11 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV8mr:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__put_user_nocheck_2` | 0 | 0 | arch/x86/lib/putuser.S | 12 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV16mr:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__put_user_nocheck_4` | 0 | 0 | arch/x86/lib/putuser.S | 11 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV32mr:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__put_user_nocheck_8` | 0 | 0 | arch/x86/lib/putuser.S | 12 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV64mr:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__static_call_return` | 0 | 0 | original module assembly (compilation unit unresolved) | 2 | void () | none observed | INT3:1, RET64:1 |
| `__sw_hweight32` | 0 | 10 | arch/x86/lib/hweight.S | 56 | ={ax},={rsp},{di},{rsp},~{dirflag},~{fpsr},~{flags} | none observed | ADD32rr:2, AND32i32:2, AND32ri:2, IMUL32rri:1, MOV32rr:4, POP64r:1, PUSH64r:1, RET64:1, SHR32r1:1, SHR32ri:3, SUB32rr:1 |
| `__sw_hweight64` | 0 | 72 | arch/x86/lib/hweight.S | 94 | ={ax},={rsp},{di},{rsp},~{dirflag},~{fpsr},~{flags} | none observed | ADD64rr:2, AND64rr:4, IMUL64rr:1, MOV64ri:4, MOV64rr:3, POP64r:2, PUSH64r:2, RET64:1, SHR64r1:1, SHR64ri:3, SUB64rr:1 |
| `arch_bpf_timed_may_goto` | 0 | 0 | arch/x86/net/bpf_timed_may_goto.S | 36 | i64 () | none observed | CALL64pcrel32:1, LEA64r:1, LEAVE64:1, MOV64rr:3, POP64r:6, PUSH64r:7, RET64:1 |
| `clear_bhb_loop` | 0 | 0 | arch/x86/entry/entry_64.S | 166 | void () | none observed | CALL64pcrel32:2, INT3:117, JCC_1:2, JMP_1:1, JMP_4:1, LFENCE:1, MOV32ri:2, MOV64rr:1, NOOP:1, POP64r:1, PUSH64r:1, RET64:3, SUB32ri8:2 |
| `compat_sys_epoll_pwait` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_epoll_pwait2` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_fadvise64_64` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_fanotify_mark` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_get_robust_list` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_getitimer` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_getsockopt` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_io_pgetevents` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_io_pgetevents_time64` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_io_setup` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_io_submit` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_ipc` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_kexec_load` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_keyctl` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_mq_getsetattr` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_mq_notify` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_mq_open` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_msgctl` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_msgrcv` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_msgsnd` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_old_msgctl` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_old_semctl` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_old_shmctl` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_open_by_handle_at` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_ppoll_time32` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_process_vm_readv` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_process_vm_writev` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_pselect6_time32` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_recv` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_recvfrom` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_recvmmsg_time32` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_recvmmsg_time64` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_recvmsg` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_rt_sigtimedwait_time32` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_s390_ipc` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_semctl` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_sendmmsg` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_sendmsg` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_set_robust_list` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_setitimer` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_setsockopt` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_shmat` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_shmctl` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_signalfd` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_signalfd4` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_socketcall` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_timer_create` | 0 | 0 | kernel/sys_ni.c (MC weak alias to `sys_ni_syscall`, same image extent) | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `copy_page_regs` | 0 | 0 | arch/x86/lib/copy_page_64.S | 216 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ADD64ri8:1, DEC32r:1, DEC64r:1, JCC_1:2, LEA64r:4, MOV32ri:2, MOV64mr:18, MOV64rm:18, NOOPL:1, NOOPW:2, PREFETCHT0:1, RET64:1, SUB64ri8:1 |
| `ftrace_caller` | 0 | 0 | arch/x86/kernel/ftrace_64.S | 195 | void () | none observed | ADD64ri32:1, CALL64pcrel32:1, LEA64r:2, MOV64mi32:2, MOV64mr:11, MOV64rm:12, MOV64rr:1, RET64:1, SUB64ri32:1, SUB64ri8:1 |
| `ftrace_regs_caller` | 0 | 0 | arch/x86/kernel/ftrace_64.S | 477 | void () | .altinstructions | ADD64ri32:3, ADD64ri8:1, AND64ri8:1, CALL64pcrel32:2, INT3:1, JCC_1:2, LEA64r:2, MOV64mi32:1, MOV64mr:26, MOV64ri32:2, MOV64rm:38, MOV64rr:1, NOOP:1, POPF64:3, PUSHF64:1, RET64:3, SUB64ri32:1, SUB64ri8:1, TEST64rr:1, TEST8i8:1 |
| `ftrace_stub` | 0 | 0 | arch/x86/kernel/ftrace_64.S | 5 | void (i64, i64, ptr, ptr) | none observed | ENDBR64:1, RET64:1 |
| `ftrace_stub_direct_tramp` | 0 | 0 | arch/x86/kernel/ftrace_64.S | 1 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | RET64:1 |
| `ftrace_stub_graph` | 0 | 0 | arch/x86/kernel/ftrace_64.S | 5 | void (ptr, ptr, ptr) | none observed | ENDBR64:1, RET64:1 |
| `int3_selftest_callee` | 0 | 0 | arch/x86/kernel/alternative.c | 7 | void (ptr) | none observed | MOV32mi:1, RET64:1 |
| `memcpy` | 0 | 0 | arch/x86/lib/memcpy_64.S | 15 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ENDBR64:1, JMP_1:1, MOV64rr:2, MOVSB:1, RET64:1 |
| `memcpy_orig` | 0 | 0 | arch/x86/lib/memcpy_64.S | 271 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ADD32ri8:2, ADD64rr:2, CMP32ri8:3, CMP64ri8:1, CMP8rr:1, JCC_1:9, JMP_1:1, LEA64r:4, MOV32mr:2, MOV32rm:2, MOV64mr:14, MOV64rm:14, MOV64rr:1, MOV8mr:3, MOVZX32rm8:1, MOVZX64rm8:2, NOOP:2, NOOPL:1, NOOPW:2, RET64:4, SUB32ri8:1, SUB64ri8:4, SUB64rr:2 |
| `memmove` | 0 | 0 | arch/x86/lib/memmove_64.S | 425 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ADD64ri8:2, ADD64rr:3, CLD:1, CMP64ri32:2, CMP64ri8:7, CMP64rr:2, CMP8rr:2, ENDBR64:1, JCC_1:13, JCC_4:2, JMP_1:4, JMP_4:3, LEA64r:7, MOV16mr:2, MOV16rm:2, MOV32mr:2, MOV32rm:2, MOV64mr:16, MOV64rm:16, MOV64rr:5, MOV8mr:1, MOV8rm:1, MOVSQ:2, NOOP:7, NOOPL:2, NOOPW:2, RET64:1, SHR64ri:2, STD:1, SUB64ri8:4, SUB64rr:2 |
| `memset` | 0 | 0 | arch/x86/lib/memset_64.S | 21 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ENDBR64:1, JMP_1:1, MOV64rr:3, MOV8rr:1, RET64:1, STOSB:1 |
| `memset_orig` | 0 | 0 | arch/x86/lib/memset_64.S | 172 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ADD64rr:1, AND32ri8:3, CMP64ri8:1, DEC32r:2, DEC64r:1, IMUL64rr:1, JCC_1:8, JMP_4:1, LEA64r:3, MOV32rr:2, MOV64mr:10, MOV64ri:1, MOV64ri32:1, MOV64rr:3, MOV8mr:1, MOVZX32rr8:1, NOOPL:1, NOOPW:2, RET64:1, SHR32ri:1, SHR64ri:1, SUB64rr:2 |
| `native_save_fl` | 0 | 0 | arch/x86/kernel/irqflags.S | 7 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, POP64r:1, PUSHF64:1, RET64:1 |
| `nop_func` | 0 | 0 | arch/x86/kernel/alternative.c | 5 | void () | none observed | ENDBR64:1, RET64:1 |
| `preempt_schedule_notrace_thunk` | 0 | 462 | arch/x86/entry/thunk.S | 37 | ={rsp},{rsp},~{dirflag},~{fpsr},~{flags} | none observed | CALL64pcrel32:1, MOV64rr:1, POP64r:10, PUSH64r:10, RET64:1 |
| `preempt_schedule_thunk` | 0 | 812 | arch/x86/entry/thunk.S | 37 | ={rsp},{rsp},~{dirflag},~{fpsr},~{flags} | none observed | CALL64pcrel32:1, MOV64rr:1, POP64r:10, PUSH64r:10, RET64:1 |
| `rep_movs_alternative` | 0 | 156 | arch/x86/lib/copy_user_64.S | 113 | ={cx},={di},={si},={rsp},0,1,2,{rsp},~{memory},~{rax},~{dirflag},~{fpsr},~{flags} | .altinstructions, __ex_table | ADD64ri8:2, ADD64rr:2, AND32ri8:1, AND64ri8:1, CMP32ri8:2, CMP64ri8:1, DEC64r:1, INC64r:2, JCC_1:7, JMP_1:3, LEA64r:2, MOV32rr:1, MOV64mr:2, MOV64rm:2, MOV64rr:1, MOV8mr:1, MOV8rm:1, MOVSQ:1, NOOP:1, RET64:3, SHR64ri:1, SUB32ri8:1, SUB64rr:2, TEST32rr:2 |
| `rep_stos_alternative` | 0 | 9 | arch/x86/lib/clear_page_64.S | 103 | ={cx},={di},={rsp},{ax},0,1,{rsp},~{dirflag},~{fpsr},~{flags} | __ex_table | ADD64ri8:2, CMP32ri8:3, CMP64ri8:2, DEC64r:1, INC64r:1, JCC_1:9, JMP_1:1, MOV64mr:9, MOV8mr:1, NOOPL:1, RET64:2, SUB32ri8:1, SUB64ri8:1, TEST32rr:2 |
| `sev_verify_cbit` | 0 | 0 | arch/x86/kernel/head_64.S | 4 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | MOV64rr:1, RET64:1 |
| `this_cpu_cmpxchg16b_emu` | 0 | 0 | arch/x86/lib/cmpxchg16b_emu.S | 45 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | AND32mi8:1, CLI:1, CMP64rm:2, JCC_1:2, MOV64mr:2, MOV64rm:2, OR32mi8:1, POPF64:2, PUSHF64:1, RET64:2 |
| `verify_cpu` | 0 | 0 | arch/x86/boot/compressed/head_64.S<br>arch/x86/kernel/head_64.S | 241 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | AND32i32:1, AND32ri:4, BTR32ri8:2, CMP32i32:1, CMP32ri:7, CMP32ri8:3, CPUID:6, JCC_1:15, JCC_4:1, JMP_1:2, MOV16ri:1, MOV32ri:9, MOV32rr:1, POPF64:3, PUSH64i8:1, PUSHF64:1, RDMSR:2, RET64:2, SHR32ri:2, TEST16rr:1, WRMSR:2, XOR16rr:2, XOR32ri:2, XOR32rr:1 |
| `warn_thunk_thunk` | 0 | 0 | arch/x86/entry/entry.S | 37 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | CALL64pcrel32:1, MOV64rr:1, POP64r:10, PUSH64r:10, RET64:1 |

Entry/context-switch obligations remain P7/P8 work: saved architectural state and stack types, IRQ/NMI/task/boot context, exception delivery, return-to-user state and one-opcode KOperations for privileged instructions. An unsupported instruction or context remains a compile error/open problem; this census supplies no native fallback.

<a id="hubs"></a>

## Original report: `experiments/p-asm-files/HUBS.md`

<a id="hubs-core-assembly-hubs"></a>
# Core assembly hubs

The generic exception-load rule now compiles `sized_strscpy` in the normal WK
pipeline. Its independent stock check rejects nullable-pointer arithmetic (V).
Admission and closure gains await WK’s next full run.
Blocking counts overlap (WK's completed ranking); they are not gains.

| Rule or remaining requirement | Functions newly admitted | Differential test |
| --- | --- | --- |
| MC PREFETCHT0, Linux type 1 fallthrough recovery (`csum_partial_copy_generic`) | 0 measured; newly lifts and compiles (695 BPF instructions). Scoped stock load rejects incomplete pointer BTF before body verification (V); WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; following null read and plain null hint reject. Exception occurrence/cache timing unmeasured. Raw: `results/p-prefetch-20261009.tar.gz`, `results/p-prefetch-kvm-20261009.tar.gz` |
| MC MOVNTI32/64 + SFENCE (`copy_to_nontemporal`) | 0 measured; newly lifted and compiled. Stock load stops before body checking at incomplete pointer BTF (V); WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; undersized/null destination rejection. Actual faults/concurrent ordering untested. Raw: `results/p-stream-20261009.tar.gz` |
| MC MOV8/16/32/64mr, Linux exception types 1/3: exact destination footprints and recovery CFG (`copy_to_kernel_nofault`) | 0 in the scoped check; all four stores lift, remaining GS load needs U; WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; three undersized destinations and null rejected. Fault recovery untested. Raw: `results/p-stores-20261009.tar.gz` |
| MC MOV64rm, Linux exception type 20: typed eight-byte source, original zero-padding handler (`sized_strscpy`, 8,938 blocked) | 0 in the quick check; compiles, then rejects `R2 pointer arithmetic on mem_or_null prohibited` (V) | 65 host controls; 1,024 separate native/eBPF KVM pairs, zero differences; stock seven-byte-map and null-source rejection |
| MC MOV8/16/32/64rm, type 3: register result and recovery successor (`copy_from_kernel_nofault`, 8,920 blocked) | All four output-only MOV results are stored on recovery; type 3 preserves an incoming register value absent from the constraints (P7 context). GS needs U. WK source/diagnostics: `results/p-fault-observation-20261009.tar.gz`. Multi-instruction/file bodies now retain incoming registers on recovery and update aliases only on success; WK pending | Combined MOV family: 1,024 separate native/eBPF KVM pairs, zero differences; eight undersized/null source/destination controls reject. Actual faults untested. Raw: `results/p-mov-cfg-20261009.tar.gz` |
| GS MOV32rm with typed CPU storage (`_prb_read_valid`, 8,917 blocked) | Pending; U owns GS semantics | U's differential tests |
| REP MOVSB, Linux exception types 3/14: remaining count, pointer progress and recovery CFG (`copy_mc_enhanced_fast_string`) | WK pending. Full-register caller lifts; canonical i32 C input still has unbound RDX high bits; native C callers forward that register without defining its upper half (`results/p-frame-ranges-20261009.tar.gz`, `native-count-callers.txt`) | 1,024 separate native/eBPF KVM pairs, zero differences; source and destination bounds rejection. Partial-fault/MCE recovery untested. Raw: `results/p-rep-20261009.tar.gz` |

Stock typed memory checks require a readable/writable source footprint.
Eight load-only KVM controls admit the exact 1/2/4/8-byte MOV footprints and
reject undersized/null sources: `results/p-fault-bounds-20261009.tar.gz`.
Unknown kernel addresses, actual recovery, readonly sources and P7 context
remain open. The native null-address SMAP failure is retained; the typed
proof rejects that address. No probe-read substitution is used.

All 120 file rows now have 31 lifted, 47 C-body alias obligations and 42
unavailable; `csum_partial_copy_generic` is newly lifted, with no losses.
Full-image admission is pending; no closure gain is claimed.
Raw compiler replay, KVM logs and prior failures:
`results/p-fault-loads-20261009.tar.gz`.

The stock privileged loader also permits uninitialized stack reads
(`CAP_PERFMON`); an extra initialization guard was discarded. The restored
proof repeated 1,024 KVM pairs with zero differences and both rejection
controls. Diagnostic raw: `results/p-fault-init-20261009.tar.gz`.

The three-hub quick check uses WK’s normal compiler and load-only driver:
`results/p-core-20261009.tar.gz`. WK is the only full-image runner.
The MOV load/store, MOVNTI/SFENCE and REP rules require kernel commit
`8ec9354cb`; matching BTF/image are `.build/p-stream-image-20261009/vmlinux` and
`.build/p-stream-image-20261009/arch/x86/boot/bzImage`
(image SHA256 `d0c7ef3e857d`). WK can select it with
`--kernel-build .build/p-stream-image-20261009`; P does not start a full run.
This image includes the separate native family oracle, enabled only by the
`fault_store_native` test-boot parameter; normal admission boots leave it idle.
The canonical image lacks these descriptors. GS semantics remain U’s; observed fault outputs with
no incoming binding remain open rather than choosing a register value.

The protected PREFETCHT0 proof additionally requires `c944c124a`; WK’s
matching image selection is in [BATCH.md](../../experiments/p-asm-files/BATCH.md).

<a id="readme"></a>

## Original report: `experiments/p-asm-files/README.md`

<a id="readme-file-assembly-compilation"></a>
# File-assembly compilation

Architecture: [`docs/design.md`](../../docs/design.md); repository workflow:
[`AGENTS.md`](../../AGENTS.md). Current census: [CENSUS.md](#census).

The C++ tools read assembled x86-64 ELF functions, with LLVM MC decoding and
ELF relocations. `asm_file_lift.cpp` injects LLVM definitions into its input
module. It infers the ABI from an existing C declaration or the original
inline-assembly callers' fixed-register constraints. A complete single CALL
can bind directly to its lifted definition. Partial templates, alternatives
and extra caller instructions are retained until their semantics are handled.

```sh
sh tools/componentizer/plan/build-asm-files.sh .build/p-asm-files
python3 tools/componentizer/plan/test_asm_files.py
.build/p-asm-files/lift input.bc assembled.o symbols.txt lifted.bc report.json
.build/p-asm-files/lift input.bc assembled.o symbols.txt lifted.bc report.json \
  --features /workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv
```

`symbols.txt` selects compilation units, one ELF symbol per line. It does not
select replacement implementations. Every accepted body comes from decoded
instructions. `--no-inline` retains subprograms for measurement; normal
compilation may inline them. Output is ordinary LLVM IR for the existing
idiom passes, component linker, BPF backend and stock admission.

The `--features` input selects Linux alternatives for the configured machine.
The C++ reader resolves the packed section fields through ELF PC32/PC64
relocations, retains section coordinates, applies inverted feature tests and
chooses the last eligible record at each site with the largest original span.
Replacement instructions keep their logical code addresses; control transfers
are resolved before rebuilding the CFG. Missing features, unsupported direct
call alternatives and overlapping sites remain errors. No host CPUID default
or instruction-text match determines the selection.

MOVS/STOS are decoded instructions lowered to element loops, with REP count,
pointer updates, zero count and ascending/descending direction preserved.
Their ordinary memory effects have an IR meaning and need no KOperation.
The C ABI supplies a clear direction flag on entry and requires it on return;
raw register callers need their own bound state or an explicit CLD. Arithmetic
flags are preserved by these instructions. Register aliases retain overlapping
byte/word state without inventing their unused high bits. Faultable string
instructions still need the recorded Linux exception recovery semantics.

The census additionally accepts the saved M2 JSON graph, a machine ELF, an
LLD map, the MC inline-call observations, an object/source TSV, and original
IR. The pinned boot image can supply a stripped machine ELF when the original
unstripped `vmlinux` is unavailable. The symbol extents still come from the
saved map. Its output retains uncertain source attribution and caller ABIs.

Module-level assembly labels and weak aliases are read through LLVM MC.
Assignments to a single symbol are recorded as possible aliases; the census
also checks whether alias and target have the same saved image extent and
whether the target has a C IR body. This is attribution, not admission.
`module-object` assembles the unchanged module assembly into an ordinary ELF
object with symbols and relocations; the census can compare its bodies with
the original image, then the same whole-function lifter consumes it.

```sh
.build/p-asm-files/module-object input.bc module.o module-report.json
python3 tools/componentizer/plan/test_asm_module_object.py
```

The module-assembly report does not guess a prototype or the compilation unit
of assembly in the merged LTO module. A per-unit bitcode input supplies its
own source filename. Weak aliases can be overridden by linking and require
the configured image match before being attributed to their target.

```sh
.build/p-asm-files/census M2.json image.elf linker.map assembly-calls.json \
  objects.tsv original.bc census.json
python3 experiments/p-asm-files/report-census.py census.json \
  experiments/p-asm-files/CENSUS.md
```

The differential runner links the actual Linux `.S` object into a native
oracle and its lifted IR into a separate BPF object. They run in separate KVM
guests. It uses the existing libbpf C runner, retains raw stock logs and checks
loaded function records. Native code generation of lifted IR is an optional
instruction-semantics diagnostic, never an eBPF result. `measure.py` joins the
C++ emitted source graph and the measured assembly admissions with M2.

Direct assembly tail transfers use symbol/relocation targets and forward the
current argument registers through the caller's C ABI. The separately lifted
callee must satisfy that ABI and remains an ordinary linked-body obligation.
Incompatible declarations, undefined targets, interior labels, conditional
external branches and transfers with saved registers still on the stack are
errors. Ordinary assembly CALLs and raw-register tail ABIs remain open.

Local PC-relative references to allocated, read-only ELF sections become
private LLVM constant byte arrays with the section's alignment. References in
different lifted functions share the same array and retain their offsets.
Mutable, external and executable symbols require typed data/code bindings;
constant sections containing relocations also remain binding obligations.

SSE integer moves, packed dword/qword arithmetic, bitwise operations, byte
and dword shuffles, shifts and low-lane unpacking use scalar IR lanes. Reads
precede overlapping writes; legacy writes preserve upper vector-register
state. These operations preserve integer flags. Aligned memory loads require
an existing alignment fact. Narrow ABI inputs bind only their supplied bits;
SSA carries later register definitions across branches and rejects any live
unknown high bits at a join. Native host diagnostics cover randomized shuffle
masks, carry, out-of-range shifts, flag preservation and register definitions.

Immediate memory stores use the same MC memory-address operands as register
stores. `MOV8mi`, `MOV16mi` and `MOV32mi` store their decoded-width constant;
`MOV64mi32` stores the sign-extended 32-bit immediate as 64 bits. They preserve
the flags and other register state. Native fixture diagnostics cover unaligned
addresses, guard bytes, sign extension and condition flags.

The image-matching module-assembly helper is tested with `--pilot module`
and `.build/p-asm-files/alternative-module.o`. The native oracle exposes its
local symbol and keeps the original code sections, dropping unrelated export
and initcall records with undefined C symbols. The completed differential run
is `results/p-asm-module-store-20261007/`; its driver checks every byte of a
32-byte stack buffer over 1,024 cases. `nop_func` is available as lifted IR,
but its empty call is optimized away in the retained control; this fixture
does not qualify it. The caller that triggers INT3 remains a P7 exception
context obligation.

Unsupported instructions, live unbound state, unresolved external/indirect
branches and architectural stack accesses remain compile errors. Exception
records report their instruction, recovery target and type/data; jump-label
records require mutable key bindings. Those semantics remain open. There is no native fallback or synthetic
KOperation declaration. [STATUS.md](../../experiments/p-asm-files/STATUS.md) records the remaining work.

The page-copy batch is reproducible with:

```sh
python3 experiments/p-asm-files/run-weights.py --pilot page \
  --lifter .build/p-asm-files/lift \
  --object .build/u-endstate-kernel/arch/x86/lib/copy_page_64.o \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --test-image .build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage \
  --build .build/p-asm-page --results results/p-asm-page-20261007
python3 experiments/p-asm-files/measure.py \
  --census .build/p-asm-files/m2-census.json \
  --emitted-graph results/p-asm-page-20261007/canonical-source-graph.tsv \
  --outcomes results/p-asm-page-20261007/m2-outcomes-snapshot.json \
  --run results/p-asm-weights-final-20261007 --run results/p-asm-page-20261007 \
  --output results/p-asm-page-20261007/closure-measurement.json
```

`native_alternatives.cpp` is oracle support, not product code. It reads resolved
Linux records linked into the native executable and applies the saved machine
features. These pilots select empty replacements; nonempty/native direct-call
patches are rejected until oracle relocation support is implemented. This keeps
the native oracle's configured instruction choice aligned with the lifter
without replacing a function. Guest execution and verifier logs are compressed
only for serial transport and restored unchanged into each raw run directory.

The SSE Blake2s batch uses `--pilot blake` with the original
`.build/u-endstate-kernel/lib/crypto/x86/blake2s-core.o`, build directory
`.build/p-asm-blake-counted` and raw directory
`results/p-asm-blake-counted-20261007`. Its driver retains the complete private
state and input arrays. `--diagnose-native-lift` additionally checks native
code generated from the lifted IR, with LLVM constant initializers retained.
`blake_review.py` is an independent bounded test, not product code.

The runner applies the C++ `ebpfos-constant-loop-counts` pass after ordinary
optimization and before BPF code generation. It expresses exact constant loop
counts from ScalarEvolution as scalar induction variables. It preserves body
effects and leaves unknown/multiple-exit loops unchanged. The soundness
argument and observed pointer-loop failure are in
[constant-loop-counts.md](../idioms/constant-loop-counts.md).
The compiler diagnostic is `python3 tools/componentizer/idioms/test_constant_loop_counts.py`.

The runner then applies LLVM complete unrolling to exact loops with at most
16 iterations (IR cost threshold 100,000), recovers integral constant pointer
offsets, and optimizes again. Constant-pointer recovery turns integer address
round trips into non-inbounds byte GEPs, including expressions nested beneath
constant GEPs. LLVM can consequently fold the original read-only permutation
table. Remaining exact loop counts are expressed again after O2. The rule and
limits are in [constant-pointer-offsets.md](../idioms/constant-pointer-offsets.md);
its diagnostic is `python3 tools/componentizer/idioms/test_constant_pointer_offsets.py`.
The successful SSE regression with this pipeline is
`results/p-asm-blake-sse-folded-20261007/`.

`--pointer-state` enables pointer-register SSA recovery, exact private-call
address projections, scaled nonzero guards, guarded narrowing identities,
pointer identities and coupled pointer/count induction. The pipeline retains
scalar-derived loop addresses with `llc -disable-lsr` and uses the existing
dynamic memory-loop expansion after optimization. Each rule has a soundness
argument in `docs/idioms/`; the compiler diagnostics are:

```sh
python3 tools/componentizer/idioms/test_pointer_register_state.py
python3 tools/componentizer/idioms/test_pointer_argument_bits.py
python3 tools/componentizer/idioms/test_scaled_nonzero_guards.py
python3 tools/componentizer/idioms/test_guarded_integer_roundtrips.py
python3 tools/componentizer/idioms/test_pointer_identities.py
python3 tools/componentizer/idioms/test_pointer_induction.py
```

The completed original copy/fill batch is reproducible with:

```sh
python3 experiments/p-asm-files/run-weights.py --pilot memory \
  --memory-alignment 256 --pointer-state --diagnose-native-lift \
  --lifter .build/p-asm-files/lift-immediate \
  --object .build/u-endstate-kernel/arch/x86/lib/memcpy_64.o \
  --set-object .build/u-endstate-kernel/arch/x86/lib/memset_64.o \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --test-image .build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage \
  --build .build/p-asm-memory-narrow-count \
  --results results/p-asm-memory-narrow-count-20261007
```

Both native and eBPF fixtures use actual aligned allocations. The data globals
retain their BTF linkage so libbpf selects a page-aligned mmapable map; the C++
allocation observer records the actual flags and rejects a missing allocation
guarantee for the requested alignment. This catches the observed static-map
allocation bug without changing the assembly body. The batch compares 512
copy and 512 fill cases, full buffers and return values, and separately loads
the BPF program in the original canonical guest. See [STATUS.md](../../experiments/p-asm-files/STATUS.md)
for its scope, retained negative controls and closure remeasurement.

The original local fill entry is isolated by `--memory-set-only`. Both request
tags test it on the same 512-seed input series, retaining every destination and
source byte. Its declaration is an explicit standard C ABI test boundary; it
does not infer original caller constraints where none are observed.

```sh
python3 experiments/p-asm-files/run-weights.py --pilot memory \
  --memory-set-only --pointer-state --diagnose-native-lift \
  --lifter .build/p-asm-files/lift \
  --object .build/u-endstate-kernel/arch/x86/lib/memset_64.o \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --test-image .build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage \
  --build .build/p-asm-set-scaled --results results/p-asm-set-scaled-20261007
```

The success run retains original native/eBPF differential output and canonical
stock admission. It qualifies this bounded private fixture; original kernel
callers and larger lengths have separate compilation/context obligations.

The SHA-NI batch uses the same whole-function lifter and pipeline:

```sh
python3 tools/componentizer/plan/test_asm_sha256.py
python3 tools/componentizer/idioms/test_exact_loop_counts.py
python3 experiments/p-asm-files/test_sha256_review.py
python3 experiments/p-asm-files/run-weights.py --pilot sha256 \
  --scheduler source --pointer-state --diagnose-native-lift \
  --lifter .build/p-asm-sha-ni/lift \
  --object .build/u-endstate-kernel/lib/crypto/x86/sha256-ni-asm.o \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --test-image .build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage \
  --build .build/p-asm-sha-ni-exact \
  --results results/p-asm-sha-ni-exact-20261007
```

SHA instruction opcodes lower to scalar lanes; no compression implementation
replaces the source body. `--scheduler source` selects LLVM's source-order
schedule to reduce spills. The runner applies `ebpfos-exact-loop-counts`
after pointer recovery, expressing only exact counts proved by
ScalarEvolution. The [opcode rules](../idioms/assembly-sha256.md) and
[loop proof](../idioms/exact-loop-counts.md) describe their limits.
The completed batch retains 1,024 separate native/eBPF pairs, full private
state guards and input bytes, independent numerical review and original
canonical stock admission. Counts are one or two blocks; zero blocks and
original kernel caller contexts remain unmeasured.

`--pilot blake --blake-symbol blake2s_compress_avx512` selects the other original
ELF body. It uses the same private state/input fixtures and independent test
review. The runner preserves native diagnostics even when BPF code generation
fails, and never executes a stale object from that failure. The current KVM
CPU rejects the original AVX512 oracle with an illegal instruction. The
constant-table pipeline now generates BPF within the stock stack limit and
passes a canonical stock load plus 1,024 eBPF arithmetic-review cases in
`results/p-asm-blake-avx-folded-20261007/`. When the native oracle fails, the
runner preserves these independent BPF diagnostics in `bpf-control.json`,
returns failure, and creates no qualified differential `summary.json`.

AVX/EVEX vector writes zero upper register lanes; the opcode emitter models
rotations, byte extension, extraction, permutation indices and immediate
ternary truth tables with scalar IR. Instruction definitions follow Intel's
[instruction-set reference](https://www.intel.com/content/dam/develop/external/us/en/documents/319433-024-697869.pdf),
including VPERMI2D (section 5-590) and VPTERNLOGD (section 5-883). Host EVEX
checks compare the emitted IR to bounded mathematics; native AVX2 fixtures
additionally check overlapping register writes and VZEROUPPER effects.


## Carry batch report before condensation

# Assembly batch

WK owns the only full-image run. Last completed `wk-20261009T212020Z`:
**13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**.
Active `wk-20261010T001808Z`: **13,851 compiled**, admission pending.
Its 58 GS compilation losses include eight previously admitted and five
previously closed bodies. Scoped replay recreates their retired CPU arrays;
restoring that representation would violate the design. Routing is now U.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| MC unlocked BTS/BTR64 returns CF and inverted CF, including nonvolatile memory-clobber sites | **0 scoped admissions; 4/4 newly compiled:** `xas_set_mark`, `xas_clear_mark`, `do_clear_cpu_cap`, `vt_kdskbsent`. XArray next rejects a nullable parameter read at instruction 10 (V); the others stop before body verification at recursion and unresolved `strlen`. WK gain pending | **1,024 separate native/eBPF KVM pairs, zero differences**; signed indices, immediate wrapping, aligned/unaligned words and neighboring bytes. Stock out-of-bounds control rejects; six bit tests and real-BTF binding controls pass |
| Initialized, padding-free global byte/short arrays supply the containing word for MC LOCK AND/OR/XOR8 | **3 scoped original bodies:** `native_calibrate_tsc` (80 instructions), `rfds_apply_mitigation` (19), `tsa_apply_mitigation` (41). **21/23 newly compiled**; 18 loads stop at unresolved callees; two still need a pointer span. WK full-run gain pending | **1,024 separate native/eBPF KVM pairs, zero differences**; SF/ZF, all array bytes and surrounding guards; seven host controls pass |
| Route missing typed CPU/storage contracts to U; retain other MC/recovery failures with P | **0.** All eight prior admissions remain blocked. Eleven original-function checks distinguish retired preparation from current GS requirements; 44 report tests pass | No instruction semantics changed; no new differential execution |
| Existing MOV64 exception lowering, tested on the highest core hub | **0.** `sized_strscpy` compiles with existing L1 `fa4111f7e`; stock KVM rejects its named body at instruction 21: arithmetic on `mem_or_null` (V) | Load only; no execution claim |

Evidence: `results/p-bitword-20261010.tar.gz`: selected original units,
paired compiler outputs, raw stock loads and the array family differential.
Final compiler output equals the executed family object byte for byte.
This is a sequential differential, not a concurrency stress proof.
`results/p-regression-routing-20261010.tar.gz`: selected source units,
CPU-array replay, compiler identities, matching-L1 comparison and raw KVM load.
Canonical BTF lacks `fault_mov64` (25 bindings); matching L1 supplies it
(59 bindings). WK must select its matching image/BTF explicitly to measure
these existing lowerings; this scoped result does not change its canonical headline.
`copy_from_kernel_nofault` and `_prb_read_valid` still first reach GS (U);
the former also retains its incoming fault-result context obligation (P7).

`results/p-local-carry-20261010.tar.gz`: paired four-function compiler outputs,
raw stock loads, family differential and all-120 lift overlay/report. L1
`c8da94d59` adds `local_bit64_carry`; the old void and locked contracts remain.
Matching image/BTF: `.build/p-local-carry-kernel-20261010/` (60 bindings).
Canonical BTF lacks the carry descriptor: all four controls remain unmapped.
WK must select a matching image/BTF explicitly; this is no canonical headline gain.

Refreshed all-120 MC run (matching L1 `c8da94d59`):
**34 lifted / 47 weak C-body alias obligations / 39 unavailable**, zero losses.
Active WK's frozen compiler/canonical BTF: **29 / 47 / 44**, not the same inputs.
SC owns trampolines. Prior configured-branch family: 1,024 separate native/eBPF
KVM pairs, zero differences; eleven CFG/register and ten batch host controls.
Evidence: `results/p-inert-ex-20261010.tar.gz`.

Execution-context/stack state remains P7/P8. Verifier semantics and limits
are unchanged. All-eBPF boot and BusyBox remain untested.


## Core RMW report before condensation

# Assembly batch

WK alone runs the full image. Completed `wk-20261009T212020Z`:
**13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**.
Active `wk-20261010T001808Z`: **13,851 compiled**, admission pending.
Its 58 GS losses include eight previously admitted/five closed bodies.
Scoped replay restores retired CPU arrays, contrary to the design; U owns routing.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Use the lifter's MC/constraint checks to name missing memory KOperation bindings; rank the first emitted assembly failure | **0; semantics unchanged.** Four core bodies already compile on matching L1: `rb_commit`, `rb_move_tail`, `perf_swevent_event`, `perf_swevent_set_period`. Canonical lacks `local_add64`/`local_cmpxchg64`. Pointer-valued exchanges in `wake_q_add`/`mark_oom_victim` need V's storage/alignment facts. Read-only WK log reclassification corrects 238 owners, including `copy_from_kernel_nofault` → U | Ten host memory-family controls and 48 report tests pass. Four paired objects byte-identical; stock KVM: two nullable-pointer rejections, one unresolved IRQ binding, one entry complexity failure (not an own-body verdict). No new instruction semantics or execution claim |
| MC unlocked BTS/BTR64 returns CF and inverted CF, including nonvolatile memory-clobber sites | **0 scoped admissions; 4/4 newly compiled:** `xas_set_mark`, `xas_clear_mark`, `do_clear_cpu_cap`, `vt_kdskbsent`. XArray next rejects a nullable parameter read at instruction 10 (V); the others stop before body verification at recursion and unresolved `strlen`. WK gain pending | **1,024 separate native/eBPF KVM pairs, zero differences**; signed indices, immediate wrapping, aligned/unaligned words and neighboring bytes. Stock out-of-bounds control rejects; six bit tests and real-BTF binding controls pass |
| Initialized, padding-free global byte/short arrays supply the containing word for MC LOCK AND/OR/XOR8 | **3 scoped original bodies:** `native_calibrate_tsc` (80 instructions), `rfds_apply_mitigation` (19), `tsa_apply_mitigation` (41). **21/23 newly compiled**; 18 loads stop at unresolved callees; two still need a pointer span. WK full-run gain pending | **1,024 separate native/eBPF KVM pairs, zero differences**; SF/ZF, all array bytes and surrounding guards; seven host controls pass |
| Route missing typed CPU/storage contracts to U; retain other MC/recovery failures with P | **0.** All eight prior admissions remain blocked. Eleven original-function checks distinguish retired preparation from current GS requirements; 44 report tests pass | No instruction semantics changed; no new differential execution |
| Existing MOV64 exception lowering, tested on the highest core hub | **0.** `sized_strscpy` compiles with existing L1 `fa4111f7e`; stock KVM rejects its named body at instruction 21: arithmetic on `mem_or_null` (V) | Load only; no execution claim |

**Evidence/open:** [bitword](../../results/p-bitword-20261010.tar.gz): selected
original units, paired outputs, raw stock loads and array differential.
Final compiler output byte-identical to executed family object; sequential
comparison, not concurrency proof.
[Regression routing](../../results/p-regression-routing-20261010.tar.gz): selected
source units, CPU-array replay, compiler identities, matching-L1 comparison,
raw KVM load. Canonical BTF lacks `fault_mov64` (25 bindings); matching L1
supplies it (59). WK must explicitly select matching image/BTF to measure
existing lowerings; canonical headline unchanged.
The [six-core check](../../results/p-core-rmw-20261010.tar.gz) retains paired
compiler outputs, raw KVM loads and read-only diagnostic reclassification.
WK alone can measure whole-image admission with matching L1; its next run
must compile against that image's BTF with
`--kernel-build .build/p-local-carry-kernel-20261010`; canonical objects have
different numeric descriptor IDs and cannot be replayed on that image.
`copy_from_kernel_nofault`/`_prb_read_valid` first reach GS (U); former also
retains incoming fault-result context obligation (P7).

[Local carry](../../results/p-local-carry-20261010.tar.gz): paired four-function
outputs, raw stock loads, family differential, all-120 lift overlay/report.
L1 `c8da94d59` adds `local_bit64_carry`; old void/locked contracts remain.
Matching image/BTF: `.build/p-local-carry-kernel-20261010/` (60 bindings).
Canonical BTF lacks carry descriptor: four controls unmapped. WK must explicitly
select matching image/BTF; no canonical headline gain.

Matching-L1 `c8da94d59` all-120 MC refresh: **34 lifted / 47 weak C-body alias
obligations / 39 unavailable**, zero losses. Active WK frozen compiler/canonical
BTF: **29 / 47 / 44**; different inputs. SC owns trampolines.
Prior configured-branch family: 1,024 separate native/eBPF KVM pairs, zero
differences; eleven CFG/register and ten batch host controls.
[Evidence](../../results/p-inert-ex-20261010.tar.gz).

Execution-context/stack state remains P7/P8; verifier semantics/limits unchanged.
All-eBPF boot/BusyBox untested.
[Full report/rounds](2026-10-10-p-asm-files-rounds.md#carry-batch-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-p-asm-carry-batch-20261010.tar.gz).


## Hardware random report before condensation

# Assembly batch

WK alone runs the full image. Completed `wk-20261009T212020Z`:
**13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**.
Active `wk-20261010T001808Z`: **13,851 compiled**, admission pending.
Its 58 GS losses include eight previously admitted/five closed bodies.
Scoped replay restores retired CPU arrays, contrary to the design; U owns routing.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| MC RDRAND/RDSEED64 register and flag results; one-byte SETCCm stores; distinct RDRAND KOperation | **1 scoped admission:** `bpf_ebpfos_x86_rdseed64` (24 instructions). **4/4 newly compiled**, including `extract_entropy` (175 reached closures). Other three unmeasured: unresolved `do_clear_cpu_cap`, `_raw_spin_lock_irqsave`, `blake2s_update`. Canonical compiles only the RDSEED wrapper; WK full-run gain pending | **1,024 separate native/eBPF KVM pairs**, zero flag/value-relationship failures; register/memory SETcc and all defined condition flags. Stock rejects a one-byte store past its map. Random words/availability are independent. No hardware failures observed, so failure-return path untested. Five host constraint tests/three descriptor tests pass |
| Classify missing memory KOperations with MC/constraints; rank first assembly failure | **0; semantics unchanged.** Four already-compiled core bodies on matching L1: `rb_commit`, `rb_move_tail`, `perf_swevent_event`, `perf_swevent_set_period`. Canonical lacks `local_add64`/`local_cmpxchg64`; pointer exchanges `wake_q_add`/`mark_oom_victim` need V storage/alignment. Read-only WK classification corrects 238 owners, including `copy_from_kernel_nofault` → U | Ten host memory-family/48 report tests pass; four paired objects byte-identical. Stock KVM: two nullable-pointer rejections, one unresolved IRQ binding, one entry complexity failure (no own-body verdict). No instruction semantics change/execution |
| Unlocked BTS/BTR64: CF/inverted CF, including nonvolatile memory-clobber sites | **0 scoped admissions; 4/4 newly compiled:** `xas_set_mark`, `xas_clear_mark`, `do_clear_cpu_cap`, `vt_kdskbsent`. XArray rejects nullable parameter read at instruction 10 (V); others unmeasured: recursion/unresolved `strlen`. WK gain pending | **1,024 separate native/eBPF KVM pairs, zero differences**; signed indices/immediate wrap/aligned/unaligned words/neighbor bytes. Stock out-of-bounds control rejects; six bit tests and real-BTF binding controls pass |
| Initialized padding-free byte/short global arrays: MC LOCK AND/OR/XOR8 word spans | **3 scoped original bodies:** `native_calibrate_tsc` (80 instructions), `rfds_apply_mitigation` (19), `tsa_apply_mitigation` (41). **21/23 newly compiled**; 18 loads stop at unresolved callees; two still need a pointer span. WK full-run gain pending | **1,024 separate native/eBPF KVM pairs, zero differences**; SF/ZF, all array bytes and surrounding guards; seven host controls pass |
| Route missing typed CPU/storage contracts to U; retain other MC/recovery failures with P | **0.** All eight prior admissions remain blocked. Eleven original-function checks distinguish retired preparation from current GS requirements; 44 report tests pass | No instruction semantics changed; no new differential execution |
| Existing MOV64 exception lowering, tested on the highest core hub | **0.** `sized_strscpy` compiles with existing L1 `fa4111f7e`; stock KVM rejects its named body at instruction 21: arithmetic on `mem_or_null` (V) | Load only; no execution claim |

**Evidence/open:** [bitword](../../results/p-bitword-20261010.tar.gz),
[random/flags](../../results/p-rng-20261010.tar.gz),
[routing](../../results/p-regression-routing-20261010.tar.gz),
[six-core check](../../results/p-core-rmw-20261010.tar.gz),
[local carry](../../results/p-local-carry-20261010.tar.gz): raw loads/outputs/differentials. Executed family object byte-identical
to final compiler output; sequential comparison, not concurrency proof.

Canonical lacks `fault_mov64` (25 bindings); matching L1 supplies it (59).
L1 `c8da94d59` adds `local_bit64_carry`; old void/locked contracts remain.
RDRAND adds one descriptor; matching image/BTF:
`.build/p-rng-kernel-20261010/` (61 bindings).
Canonical lacks carry: four controls unmapped. WK alone measures whole-image
gains; explicitly select matching image/BTF via
`--kernel-build .build/p-rng-kernel-20261010`.
Canonical objects' numeric descriptor IDs differ: no replay on matching image;
no canonical headline gain.
`copy_from_kernel_nofault`/`_prb_read_valid` first reach GS (U); former also
retains incoming fault-result context (P7).

Matching-L1 all-120 MC: **34 lifted / 47 weak C-body alias obligations /
39 unavailable**, zero losses. Active WK frozen compiler/canonical BTF:
**29 / 47 / 44**, different inputs. SC owns trampolines.
Refreshed MC-only overlay/report: `assembly.bc`/`assembly-report.json` in the
random/flags archive; no full image codegen batch. The
[flags lesson](../lessons/machine-flags-and-atomicity.md) records the
hardware-random comparison's limits.
[Configured-branch evidence](../../results/p-inert-ex-20261010.tar.gz):
1,024 separate native/eBPF KVM pairs, zero differences; eleven CFG/register,
ten batch host controls.
P7/P8 execution-context/stack obligations; verifier semantics/limits unchanged;
all-eBPF boot/BusyBox untested.
[Full report/rounds](2026-10-10-p-asm-files-rounds.md#core-rmw-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-p-core-rmw-report-20261010.tar.gz).


## BTC report before condensation

# Assembly batch

Completed `001808`: **13,851/20,965 compiled; 2,813 own-body admitted; 2,605 closure-complete**. Scoped gains unattributed; full WK gains pending. Pairs below use separate native/BPF KVM. Retired CPU arrays violate design; U owns routing.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Unlocked BTC64 register/immediate memory updates; CF/inverted CF or ignored result; image-bound `local_btc64` | **0 new original-body admissions; 1 newly compiled:** `input_handle_event` (439 instructions; 81 reached closures). Load unmeasured: unresolved `input_handle_abs_event`. Canonical lacks the descriptor. WK gain pending | **1,024 matching KVM pairs**, zero differences; signed offsets, immediate wrapping, aligned/unaligned words, guards and ignored CF. Stock rejects bit 256 outside its 8-byte map. Three host constraints, 21 real-BTF controls and two descriptor tests pass |
| RDRAND/RDSEED64 register/flags; one-byte SETCCm; RDRAND KOperation | **1 scoped admission:** `bpf_ebpfos_x86_rdseed64` (24 instructions). **4/4 newly compiled**, including `extract_entropy` (175 reached closures). Other three unmeasured: unresolved `do_clear_cpu_cap`, `_raw_spin_lock_irqsave`, `blake2s_update`. Canonical: only RDSEED wrapper compiles; gain pending | **1,024 pairs**, zero flag/value-relationship failures; register/memory SETcc and all defined condition flags. Stock rejects a one-byte store past its map. Random words/availability are independent. No hardware failures; failure-return path untested. Five host constraint tests/three descriptor tests pass |
| MC/constraint memory-KOperation classification; first-failure rank | **0; unchanged.** Four already-compiled matching-L1 core bodies: `rb_commit`, `rb_move_tail`, `perf_swevent_event`, `perf_swevent_set_period`. Canonical lacks `local_add64`/`local_cmpxchg64`; pointer exchanges `wake_q_add`/`mark_oom_victim` need V storage/alignment. Read-only WK classification corrects 238 owners, including `copy_from_kernel_nofault` → U | Ten host memory-family/48 report tests pass; four paired objects byte-identical. Stock KVM: two nullable-pointer rejections, one unresolved IRQ binding, one entry complexity failure (no own-body verdict). Semantics unchanged; unexecuted |
| Unlocked BTS/BTR64: CF/inverted CF, including nonvolatile memory-clobber sites | **0 scoped admissions; 4/4 newly compiled:** `xas_set_mark`, `xas_clear_mark`, `do_clear_cpu_cap`, `vt_kdskbsent`. XArray rejects nullable parameter read at instruction 10 (V); others unmeasured: recursion/unresolved `strlen`. full gain pending | **1,024 matching pairs**; signed indices/immediate wrap/aligned/unaligned words/neighbor bytes. Stock out-of-bounds control rejects; six bit tests and real-BTF binding controls pass |
| Padding-free initialized byte/short arrays: LOCK AND/OR/XOR8 word spans | **3 scoped original bodies:** `native_calibrate_tsc` (80 instructions), `rfds_apply_mitigation` (19), `tsa_apply_mitigation` (41). **21/23 newly compiled**; 18 loads stop at unresolved callees; two still need a pointer span. full gain pending | **1,024 matching pairs**; SF/ZF, all array bytes and surrounding guards; seven host controls pass |
| Typed CPU/storage contracts → U; other MC/recovery failures → P | **0.** Eight prior admissions blocked. Eleven original-function checks distinguish retired preparation from current GS requirements; 44 report tests pass | Semantics unchanged; differential unrun |
| Existing MOV64 exception lowering/highest core hub | **0.** `sized_strscpy` compiles with existing L1 `fa4111f7e`; stock KVM rejects its named body at instruction 21: arithmetic on `mem_or_null` (V) | Load only; no execution claim |

**Evidence/open:** [BTC](../../results/p-btc-20261010.tar.gz) / [key data](../../experiments/p-asm-files/btc-20261010.csv): one original body, frozen WK `033216` passes; all-120 MC unchanged **34/47/39**, no losses. No P-owned losses among WK's 53 prior admission losses. Legacy unbounded private-bit test rejects identically before/after (12 unmapped); no execution evidence from that host check. Initial mismatched-image family load rejected before execution and is retained.

**Evidence/open:** [bitword](../../results/p-bitword-20261010.tar.gz),
[random/flags](../../results/p-rng-20261010.tar.gz),
[routing](../../results/p-regression-routing-20261010.tar.gz),
[six-core check](../../results/p-core-rmw-20261010.tar.gz),
[local carry](../../results/p-local-carry-20261010.tar.gz): loads/outputs/differentials. Executed family object matches final bytes; sequential comparison, no concurrency proof.

Canonical lacks `fault_mov64` (25 bindings); matching L1 has 59. `c8da94d59` adds `local_bit64_carry`, retaining void/locked contracts; RDRAND adds descriptor. Matching image/BTF: `.build/p-btc-kernel-20261010/` (62 bindings), adding `local_btc64` to the prior 61; WK needs `--kernel-build .build/p-btc-kernel-20261010` and fresh compilation against that BTF. Canonical carry controls: four unmapped; numeric IDs differ, no replay/headline gain. `copy_from_kernel_nofault`/`_prb_read_valid` first reach GS (U); former retains P7 fault-result context.

Matching-L1 all-120 MC: **34 lifted/47 weak aliases/39 unavailable**, zero losses; frozen canonical WK **29/47/44**, different inputs. SC owns trampolines. Random archive retains MC-only `assembly.bc`/report; no full-image codegen. [Flags limits](../lessons/machine-flags-and-atomicity.md). [Configured branches](../../results/p-inert-ex-20261010.tar.gz): 1,024 separate native/BPF pairs, zero differences; eleven CFG/register/ten batch controls. P7/P8 context/stack open; verifier unchanged; boot/BusyBox untested.

[Full report/rounds](2026-10-10-p-asm-files-rounds.md#hardware-random-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-p-hardware-random-report-20261010.tar.gz).
[Cleanup CSV](../../experiments/p-asm-files/cleanup-p-hardware-random-report.csv).

## Archived narrative (before the 2026-10-12 p-asm-files condense)

[Original IRQ flags boundary/CSV](native-irq-flags-20261012.md) registers
`native_save_fl` using its existing seven-byte `.noinstr.text` body and actual
image prototype. Registration compilation and original-header import/codegen
pass. The source table has fourteen entries; SC/WK's registered-image KVM and
caller counts remain pending. No new lifting or KOperation is added.

[Prototype guest repair/CSVs](../p-inline-asm/guest-prototypes-20261012.md)
closes the earlier 91-name cohort: 90 repairs and one already owned, plus a
retired timeout-only transport. Twelve exception paths and twenty completion
loops are repaired. Eight host lifecycle/six collection controls pass; no new
KVM workload or original admission is claimed.

[Original CR4 read differential/CSVs](native-cr4-differential-20261012.md)
matches all 4,096 pairs across four CPU affinities using separate guests of SC's
existing thirteen-entry image. Actual-image imports and full-width caller
arithmetic execute; no CR4 write or new original admission is claimed. The
shared family transport requests power-off and always reclaims its guests.

[Source-boundary plugin/CSV](native-source-20261012.md) preserves selected calls
before source inlining, using the shared native list. Two original Linux TUs
gain 182 sites in 34 callers; 73 host controls pass, including frontend LTO,
no-list byte identity and unchanged precursor instruction graphs. Checked
imports must precede module merging; canonical IR still needs SC frame recovery.
No new registration, KVM execution or WK admission is claimed.

[Legacy guest review/CSV](../p-inline-asm/guest-legacy-20261012.md) repairs six
M2/U/test Python controllers and ten shell launchers with the existing owned
helper. Eight host lifecycle/four collection controls pass; no new KVM workload.
The coordinator handoff names 91 remaining prototype raw-launch sites in the
289-file source scan; those findings remain separate from observed orphans.

[Remaining source emission/CSV](native-private-20261012.md) covers three fence
macros and private TLB/SHA functions in one configured build. All five bodies
and prototypes emit; 46 scoped host checks pass. Together with the prior 86,
the 91-name source-emission cohort is covered. Caller imports before inlining,
single original-unit state, context contracts and SHA's six-argument ABI remain
SC work. No new registration, KVM execution or WK admission is claimed.

[Original inline-body emission/CSV](native-bodies-20261012.md) emits all 86
selected header functions across 21 source families in one configured object,
with native bodies and BTF prototypes. No source body or assembly is rewritten.
Caller imports before inlining, actual-image contracts/registration and WK
measurement remain pending; macro/private-source emission is covered above.

[Original declaration capture/CSV](native-prototypes-20261012.md) supplies 15
source prototypes for 12 distinct native boundaries plus three memory aliases
in one configured build. BTF/LLVM widths and relocations agree; these are
diagnostic VAR roots, not registrations. Span, return and context contracts
remain SC/WK work; no new original admission or KVM execution is claimed.

[Guest-consumer repair/CSV](../p-inline-asm/guest-consumers-20261012.md) closes
the named U/V/SC and typed-memory/store lifecycle gaps in ten launchers.
Independent timeout, parent-death ownership, guest power-off and group cleanup
are shared. Seven host and three transport KVM controls pass; no compiler
workload or new original admission. Remaining prototype gaps are listed above.

[Memory selection correction/CSV](native-memory-selection-20261012.md) applies
the source-proved aliases and local fallback finding to the live list:
174 → 169 declared functions; the three public dispatchers retain their
original bodies and CPU alternatives. SC has landed the first six imports;
memory prototypes/return contracts and WK measurement remain pending.

[Selected-symbol readback/CSV](native-symbols-20261012.md) checks all 172
declared names: each retained image has 62 bodies/prototypes, 19 prototype
gaps and 91 source-emission gaps. Memory aliases and local fallback boundaries
are corrected in the inventory. Native-set registration remains SC/WK work.

[FPU handoff/CSV](native-fpu-boundaries-20261012.md) covers six original
interfaces, including WK's leading BusyBox save/begin/restore blockers.
Canonical and L1 signatures agree; dynamic save-area extent and balanced CPU
ownership remain required. No new registration or admission is claimed.

[BusyBox priority/CSV](native-priority-20261012.md) hands off all ten ranked
P entries with exact prototypes and smaller original leaves. User pathname
and exec strings come first; GS keeps its `noinstr` window, and offline halt
retains its nonreturning context. Saved dependency reach is diagnostic;
registration, admission and differential tests remain SC/WK work.

## Archived narrative (before the 2026-10-13 p-asm-files condense)

[Native declaration repair/CSVs](native-declarations-20261013.md): 179 callers
lose their local BTF import during extraction; their earlier missing compiled
dependencies remain the primary WK barrier. Both extractors now
retain 215 declarations across all 179 affected originals; LLVM instruction
bodies agree. Two boundary controls and 4,096 separate-native comparisons
pass; four guests reclaimed. Original WK admission/closure gains pending.

[Bulk native handoff/CSVs](native-bulk-20261013.md): all 182 declarations
processed in one step; 116 register (79 additional), 66 preparation failures
listed. One image boots and registration returns zero; guest reclaimed. WK
next-boundary image is `55dc6d5a6721`. WK's primary caller ranking is missing compiled dependencies (179/297), then
unresolved indirect targets (44); the extraction repair addresses the later
object-opening metadata loss.

[Original I/O delay/CSVs](native-io-delay-20261013.md): declared `native_io_delay`
registered with its original zero-argument interface and boot-selected strategy.
All 14 callers import; twelve compile and two retain indirect-call stops. Four
strategies match 16,384 compiled/4,096 separate native cases; three permission
controls pass and eight guests are reclaimed. WK dependency/admission gains pending.

[IRQ family repair/CSVs](irq-family-20261013.md): all 128 original CLI/STI
blockers and 11 callbacks checked together. Five originals/four callbacks
add compilation after the matcher fix; 98 originals/11 callbacks now have
products, with zero IRQ refusals. Fresh 4,096 comparisons and 28 host controls
pass; both guests reclaimed. Code landed in shared SC `108723b46`; WK gains pending.

[GS register envelopes/CSVs](native-gsbase-20261013.md): three original IRQ/CPU
feature envelopes registered. One family matches 4,096 compiled/1,024 native
cases; eight contract controls pass and both guests are reclaimed. Writer
bounds reject noncanonical/unbounded scalars. WK gain pending; the private
`__switch_to` calls retain their source-context obligation for SC.

[Idle hardware boundary/CSVs](native-idle-20261013.md): original `default_idle`
is registered, retaining buffer clearing and STI/HLT adjacency. One IRQ/idle
family matches 4,096 compiled/1,024 native cases; three direct contract controls
pass and both guests are reclaimed. WK gain pending; SC's smaller inline-frame
recovery remains. Prior IRQ image's reported import count is corrected to 26.

[Queued-image copy contracts/CSV](copy-contracts-20261013.md): 11 existing
copy/REP controls pass. Nonzero NULL and wrong-space inputs reject; empty
copies admit. Shared family preparation and internal-map loader setup avoid
per-control guests/ownership stops. No new KOperation or original gain.

[IRQ-enable boundary/CSVs](native-irq-enable-20261013.md): original primitive
registered; three originals (two BusyBox paths) move from STI refusal to
compilation. Balanced regions match 4,096 candidate/1,024 native cases; both
permission controls reject and both guests are reclaimed. WK admission pending.

[TRAP boundary readback/CSV](native-trap-boundaries-20261013.md): original
BUG/WARN declarations captured. `BUG_func` imports with zero calls; its
alternative-patching address remains an obligation. WARN's varargs frame and
architectural exception entry remain SC work. No new registration or execution.

[Unchecked MSR follow-up/CSVs](native-msr-apic-20261012.md): original `__rdmsr`
is registered; one combined family matches all 4,096 safe/unchecked read pairs.
Unsupported canonical frames now refuse unchanged instead of aborting; 54 host
groups pass. Both guests reclaimed. SC frame recovery and WK admission pending.

[Safe MSR boundary/CSVs](native-msr-20261012.md): the original header body is
registered; 4,096 read/status pairs match and three invalid output contracts
reject in KVM. Generic source-address retention preserves the call ABI; a shared
retry-archive path bug is fixed. Four guests reclaimed; WK callers pending.

[IRQ flags differential/CSVs](native-irq-differential-20261012.md): 4,096 complete
snapshots and IF outputs match in separate four-CPU KVM guests. The shared
fourteen-entry image reuses existing objects in place and regenerates link
metadata; thirteen old contracts and default CR4 instructions are unchanged.
Both guests are reclaimed. WK original caller counts remain pending.

[Boundary handoff/CSV](native-boundaries-20261012.md): 183 source records across
50 families, including 69 source-associated WK assembly symbols. Custom
register, FPU, user-address and architectural-entry obligations are explicit;
no new admission or execution is claimed.

## Archived narrative (before the 2026-10-13 p-asm-files second condense)

[Fixed native scalar effects/CSV](native-scalar-effects-20261013.md): complete
retained bodies supply fixed nonescaping parameter accesses; every caller
storage domain still checks. Scoped 60-caller feedback removes 110 opaque
calls and 440 private-slot writes across 57 bodies, with no new unknown site.
45 host controls pass and caller instructions match; other writes keep fields
open. No new KVM, native-entry test, registration or original admission;
SC/WK consume the generic source-effect repair at their next boundary.

[Native caller dependencies/CSV](native-caller-dependencies-20261013.md):
1,663 missing dependencies reach the 179 waiting callers. Unresolved indirect
targets lead: 1,144 dependencies / 178 callers; xattr blocks 176 callers and
845 BusyBox paths in separately labelled later WK context. The repair remains
SC's source writer/effect closure. WK now retains automatic caller/path ranks;
27 host reporting controls pass, no new admission or KVM. Per-entry native
tests stopped; further registration is bulk only.

[Caller scalar output slots/CSVs](pointer-native-frames-20261013.md): 110
imports restored across 57 of 60 scoped Linux callers; 22 frames unchanged.
The completed 4,096 observations match separate native Linux. No new entry,
image or KOperation; original admission remains WK. Next: rank and repair the
179 native callers' uncompiled dependencies; bulk-only further registration.

[Constant native-frame arguments/CSVs](constant-native-frames-20261013.md):
the same 344-caller cohort gains 94 imports across 58 callers, with no prior
native-call-count loss. Restored frames total 796; 254 refusals remain.
4,096 separate-native observations match after constant fault writes and a
discarded fault read. No new KOperation/image; original admission remains WK.

[Scalar native-frame arguments/CSVs](scalar-native-frames-20261013.md): one
cohort covers 344 callers; 702 complete effect frames restored across 262.
Computational lowering remains. 4,096 separate-native MSR observations match,
including 1,024 fault-zero recoveries; 64 host groups pass. No new KOperation,
registration or image. Retired WK backend artifacts leave caller codegen and
admission for the next batch; existing image `1cebc9028178` remains the handoff.

[Checked user-copy boundary/CSVs](native-user-copy-20261013.md): original
`_copy_to_user` registered, 125 total / 187 declared, 62 preparation failures.
42 separate-native block-copy observations match; three valid/three refused
load contracts. Checked source import precedes LTO; saved canonical sysinfo
still needs the early boundary. WK image `1cebc9028178`; original admission pending.

[Checked user-read ABI/CSVs](native-user-read-20261013.md): four original
Linux macro boundaries registered, 124 total / 187 declared; all nine saved
syscall/exec callers now compile. Three valid/nine total ABI controls and
1,408 separate-native cases pass. No new KOperation; WK admission pending.
Next-boundary image and failure list are in the report; 63 preparation
failures remain. Both successful guests exit; one failed setup guest is retained.

[Source prototype repair/CSVs](native-source-prototypes-20261013.md): all 183
declarations processed; 120 register, three additional original assembly
functions. The remaining 63 preparation failures are listed. Actual C
prototypes supply ABI; array-decayed pointers retain extent refusals. Generic
host controls and one owned registration boot pass; guest reclaimed. WK
next-boundary image is `533673dfcfd0`; admission and closure gains pending.

[Private GS writer/CSVs](native-gs-writer-20261013.md): all 183 declarations
processed; 117 register, one additional, and the same 66 preparation failures
remain. Original 12-byte body and both swaps are unchanged; low-canonical
scalar/destructive contracts retained, caller IRQ/CPU context still required.
One registration boot returns zero and is reclaimed. WK next-boundary image
is `e1949e02a1e8`; admission and BusyBox deltas remain pending.

## Archived narrative (before the 2026-10-13 p-asm-files third condense)

[Scalar extern binding/CSV](native-global-reads-20261013.md): three original callers clear extern
opening; **0 newly admitted**. Repaired image `f8f116a8505e` retains
143 native registrations and all 234 previous VAR names. Twenty compiler
controls and three paired KVM loads pass their recorded checks. U retry and
V buffer-argument failures remain. Priority correction: the earlier 838 is
reverse source-graph reach, not a current WK BusyBox blocker count. Stop that
cohort; take only BusyBox-ranked extern/native-boundary failures next.

[PMU source callers/CSV](native-pmu-callers-20261013.md): existing early boundary
preservation/import adds 45 native sites in 26 originals; `x86_perf_event_update`
newly compiles, no scoped compilation loss. Sixteen controls pass. Its real
KVM load stops before verification at the live `x86_pmu` data extern; admissions
0 measured. Source module `.build/p-native-pmu-callers-20261013/native.bc` uses
image `75764d09c4ff`; 838 saved BusyBox paths, containing WK acceptance pending.

[APIC register bulk/CSVs](native-apic-registers-20261013.md): all 200 declarations /
143 registered / 57 failures, image `75764d09c4ff`; original EOI/MMIO/I/O-APIC
reads carry the existing checked scalar bounds. Registration boot passes;
33 source-reference roots retain identical output and zero new direct imports.
SC: EOI code-value/dispatch obligations remain; V: hardware accesses are native.
No native-entry differentials or new KOperations; WK caller acceptance pending.

[BusyBox APIC boundaries/CSVs](native-busybox-ipi-20261013.md): destination-field,
shortcut, ICR wait/timeout and MMIO write join the native set. All 197 declared /
140 registered / 57 failures; six direct IPI callers gain six checked native
sites. Final image `36307174e694` includes U's existing-service registration
repair; registration boots pass, caller admission remains WK work.
V: hardware-body scalar accesses are native; caller argument/lifetime/IRQ
contracts remain checked. Priority follows 838–840 saved BusyBox paths.

[Checked user stores/CSVs](native-user-write-20261013.md): 14 additional native
imports in six callers; `bpf_task_fd_query_copy` and `__x64_sys_sendfile` newly
compile, zero original admissions measured. Thirty caller controls and nine
read-regression controls pass. Bulk 192 declarations / 135 registered / 57
failures; one bounded registration boot, no native-entry differentials.
WK next-boundary image `7d62b346d571`; remaining ordinary dependencies stay open.

[Self-IRET callers/CSVs](native-iret-callers-20261013.md): existing exact-frame
import clears all seven PUSH compilation failures; original `do_sync_core`
newly admits in scoped KVM. Two further native-only callers stop at an unsupported
`boot_cpu_data` extern; four retain ordinary dependencies. Bulk 188 declarations /
131 registered / 57 preparation failures; no native-entry differential, new
matcher or KOperation. WK image `1efb1060a403`; whole-image acceptance pending.
Next SC/P: IRQ-stack callback contract, 22 callers; `do_softirq` and
`page_fault_oops` reach 838 overlapping recorded BusyBox paths.

[Bulk opaque records/CSVs](native-objects-20261013.md): all 187 declarations
processed, 130 registered (+5), 57 preparation failures. Existing kernel-BTF
object checks retain trust, identity and NULL obligations; untyped buffers stay
refused. Eleven retained caller bodies gain 12 native sites in a scoped check;
seven host controls and one owned registration boot pass. No per-entry
differential or original admission claimed. WK next-boundary image `85e24419e96b`;
the largest P FPU dependency is registered, remaining caller closure stays open.

## Archived narrative (before the 2026-10-14 p-asm-files condense)

[BusyBox returning-call stack facts/CSV](native-stack-facts-20261013.md): **841 overlapping
BusyBox closures**, P-owned losses 0. Source `do_arch_prctl_64` newly compiles;
**0 new admissions**: actual named-body KVM check reaches a maybe-NULL task-field
store at 29 processed instructions (V/U). Existing frame proofs persist per call;
20 effect calls/four stores remain, four RSP reads/one restore close. One generic
KVM family differential passes 8,192 cases; 15 host controls pass, no Linux entry
execution. Same 153-entry image and `.build/p-native-stack-facts-20261013/source-unit/native.bc`
are ready for WK source joining; no new hardware lifting or KOperation.

[BusyBox source extern declarations/CSV](native-extern-debug-20261013.md): **841 overlapping
BusyBox closures**, P-owned losses 0. **1 source-profile original FS-reader named body admits**
in paired KVM loads (open -2 → load 0, 105 processed); entry uninvoked.
Complete source types and matching VAR metadata are retained before extraction;
33 host controls pass, pointer/write authority unchanged. V: `boot_cpu_data` resolves.
WK same 153-entry image and `.build/p-native-extern-debug-20261013/source-unit/native.bc`
are ready before source linking; whole-run/canonical admission remains pending.

[BusyBox CPU-context boundaries/CSV](native-cpu-getters-20261013.md): **841 overlapping BusyBox
closures**, P-owned losses 0. Bulk **210 / 153 / 57**, image `de7f6a7f825d`.
Source `x86_fsbase_read_task` newly compiles; **0 admits**: KVM open stops on
`boot_cpu_data` object VAR metadata, while the image VAR exists (V).
Three getter sites bind with original pointer type and nullable contract.
Canonical pointer frames/DF/CPU storage remain; source syscall reaches a named
register backend stop. Three controls and registration boot pass; the same-config source-unit replay
is ready before linking at `.build/p-native-cpu-getters-20261013/source-unit/native.bc`.

[BusyBox native-call declarations/CSV](native-call-declarations-20261013.md): **841 overlapping BusyBox
closures**, P-owned WK losses 0. Boolean ABI preparation abort repaired;
two source-profile preemption CALLs now bind through existing checked lowering.
**0 admissions**: canonical DF/CPU storage and source GS storage remain.
Twenty host controls pass; no guest or native-entry differential. V/U/SC:
prototype availability supplies no CPU state or DF fact; WK image unchanged.

[BusyBox debug/preemption boundaries/CSV](native-core-boundaries-20261013.md): WK `140427Z`
ranks this class at **841 overlapping BusyBox closures**; P-owned losses 0.
Bulk **207 declared / 150 registered / 57 unavailable**, image `278cb70f36ce`.
Two original callers gain ten checked imports; `__show_regs` newly compiles,
**0 admissions measured**. Sixteen compiler controls and registration boot pass.
V/SC: inline thunk register ABI and ordinary caller dependencies remain;
WK takes the image at its next boundary. No native-entry differentials.

[BusyBox status conversion/CSV](native-status-shifts-20261013.md): completed WK
`140427Z` ranks `do_arch_prctl_64` at **841 BusyBox closures**; P-owned losses 0.
Two original user-store sites now bind (canonical native calls 6→8);
53 paired host controls pass. **0 newly admitted**: CPU storage and preemption
call ABI remain; no source body emits or KVM fixture is substituted.
V/SC: the two original preemption thunks are next, at 841 closures each.

[BusyBox FPU caller binding/CSV](native-fpu-callers-20261013.md): save/restore boundaries
rank **839 / 838 overlapping BusyBox closures**, each with 613 waiting native
callers in completed WK `084455Z`. Nine affected originals gain ten imports;
45 host controls pass. Original object binding clears the caller's data extern;
**0 newly admitted**: KVM rejects `init_fpstate` with “R1 must be referenced or
trusted”. V: native pointee/type binding supplies no trust or FPU ownership.
Current 201 / 144 / 57 image stays `9cd3b57d8af9`; WK full effect pending.

[BusyBox GS boundary/CSV](native-gs-boundary-20261013.md): WK `084455Z` ranks the native
selector boundary at **839 BusyBox closures / 614 waiting native-set callers**.
Bulk 201 declared / 144 registered / 57 unavailable; five real callers gain
nine checked imports. `load_gs_index` admits in scoped KVM; other three assembly
stops remain. Image `9cd3b57d8af9` is ready for WK's next boundary.
V: original scalar ABI and caller CPU/IRQ/pointer obligations remain checked;
no native-entry differential or new KOperation.

## Archived narrative (before the 2026-10-14 second p-asm-files condense)

[BusyBox binding-target bulk/CSV](binding-target-bulk-20261014.md): **841
 overlapping BusyBox paths each**, **four newly provided bindings**; all
 **245 / 186 / 59**, image `b7928a4c3dfb`, ready for WK. Exact original
FUNC prototypes and ELF keys; 23 generic metadata controls and one bounded
registration boot pass. Seven source callers pass ABI import (0→6 marked
calls); own-body admission unmeasured. P owns binding availability, SC keeps
indirect sets, V retains NULL update-argument contracts. Deleted thin-archive
inputs recovered in place; current verifier/BTF kept. No entry differential.

[BusyBox binding bulk/CSV](native-binding-bulk-20261013.md): **841 overlapping
BusyBox paths each**, 27 original PMU/APIC declarations → **25 registered**;
all **241 / 182 / 59**, image `9c2866817e64`, ready for WK. Paired 28-caller
check: 21 compile per arm, 42 KVM loads, **0 new admissions**; six loads reach
the verifier, then retain pointer contracts (V/U) or existing bit64 registration
(U). P owns import/extern/direct-binding availability across 248 greedy_80
bindings; SC keeps indirect target sets. No per-entry differential or execution.

[BusyBox scalar extern metadata/CSV](native-extern-members-20261013.md): **841 overlapping
BusyBox closures**, P-owned losses 0. The existing scalar interface now retains
VAR metadata with unread incomplete pointees; 21 new/33 existing host controls
pass, source instructions and seven native imports unchanged. Paired actual
xstate loads clear `__tracepoint_write_msr` VAR BTF, then retain the real
`do_trace_write_msr` dependency (SC/V); **0 admissions**, no entry execution.
Same 157-entry image and `.build/p-native-extern-members-20261013/source-unit/native.bc`
are ready for WK source joining; no new native entry or KOperation.

[BusyBox CR4 dependency bulk/CSV](native-cr4-update-20261013.md): **841 overlapping
BusyBox closures**, P-owned losses 0 in WK `184705Z`. All **214 / 157 / 57**,
image `4c2f896b38d4`; original `cr4_update_irqsoff` added through bulk BTF selection.
Fixed-input source imports 6→7; both source/canonical arms emit, **0 admissions**.
Paired actual source loads clear the ordinary CR4 dependency and expose missing
caller BTF for `__tracepoint_write_msr` (V/P); canonical control retains its real
trace callee. No entry differential or Linux entry execution. WK image and
`.build/p-native-cr4-update-20261013/source-units/xstate.native.bc` are ready.

[BusyBox debug-register/XCR bulk/CSV](native-xcr-debug-20261013.md): **841 overlapping
BusyBox closures each**, P-owned losses 0 in WK `184705Z`. All **213 / 156 / 57**,
image `c7a04cb694ad`; three unchanged scalar header boundaries added in one bulk.
Source imports 8→16, canonical 5→7; source debug restore/xstate init and canonical
xstate init newly emit, **0 admissions**. Real loads expose existing per-CPU
KOperation registration (U) and `cr4_update_irqsoff` native dependency (P/V).
No entry differential or Linux entry execution; registration boot passes.
WK image and `.build/p-native-xcr-debug-20261013/source-units/` are ready.

## Archived narrative (before the 2026-10-14 third p-asm-files condense)

[Original-source ABI retention/CSVs](native-body-retention-20261014.md): **25 new
native entries**, **1,408 / 1,480 provided**, **72 unavailable**; 16 original
units cover 39 distinct BusyBox paths. Generic ABI/BTF controls pass, one
owned KVM boot registers 1,549 IDs (return 0). Four interfaces retain >5-argument
call stops. **Own-body admissions unmeasured**, no entry differential.
WK next scoped image: `.build/p-native-body-retention-20261014/image`;
SC keeps indirect sets, V keeps pointer contracts. P regressions 0.

[Boundary reasons/CSV](boundary-reasons-20261014.md): all **97 unavailable**
entries lack exact BTF prototypes; 61 also lack code and 15 also need aliases.
Generic host controls pass; generated definition and image unchanged, **no
new registration or admission claim**. WK's 1,012-function check remains pending.

[Open BusyBox boundary/CSV](busybox-open-20261014.md): **1,480 requested**, **1,383
provided** (1,338 new / 45 existing), **97 unavailable** with reasons. One image
registers 1,524 distinct IDs in bounded, owned KVM. Generic allocation supports
thousands of ordinary kfuncs; prototypes, filters and per-program limits remain.
WK scoped handoff: `.build/p-busybox-open-20261014/image` and
`busybox-open-20261014.def`. **Caller admissions unmeasured**, 1,012-function
check before full adoption. No per-entry differential; 248 bindings paused,
SC keeps indirect target closure.

[BusyBox binding availability/CSV](binding-availability-20261014.md): **841
overlapping BusyBox paths each**, seven scoped callers; **one new body
admission: `x86_pmu_disable`**. Generic native extern import permits complete
scalar reads and pointer-versus-NULL comparisons only, with no callable or
pointee capability. 67 host controls pass; paired KVM uses identical real
compiler-derived write authority and unchanged executable IR. P owns binding
availability across all 248 greedy_80 targets; SC keeps indirect sets. Same
182-entry image, no per-entry differential or new KOperation; WK pending.

## Archived narrative (before the 2026-10-14 fourth p-asm-files condense)

[Identical helper aliases/CSVs](native-equivalent-aliases-20261014.md): **15
aliases on 16 BusyBox paths → 2 new bindings on 2 paths**, **1,410 / 1,480
provided**, 70 unavailable. Complete body/global/callee and logical source
comparisons; 11 generic controls and four scoped image-ABI checks pass.
Two affected callers gain one native call each. **Own-body admissions
unmeasured**; same 1,549-ID image, no new guest or native-entry differential.
WK compiler definition: `native-equivalent-aliases-20261014.def`; SC keeps
indirect sets, V keeps pointer/extent contracts.

[Native C ABI entry/CSVs](native-physical-abi-20261014.md): largest native ABI
stop, **22 BusyBox caller roots → 12 newly compile**, admissions for WK.
One generic C entry calls the actual optimized original body; missing values
are never invented. 13 generic controls/4,096 host comparisons, 22 paired
imports and owned KVM registration pass. Image **1,549 IDs, return 0**;
availability **1,410 / 1,480** stays. Six indirect stops go to SC; four other
native prototypes remain P/V work. WK image:
`.build/p-native-physical-abi-20261014/image`, `native-physical-abi-20261014.def`.
No native-entry differential, verifier change or new KOperation.

[Native count ABI bulk/CSVs](native-count-bulk-20261014.md): remaining **35
BusyBox roots / 23 interfaces**, 12 interfaces exported together; **12 of
19 affected roots newly compile** (before 0), admissions for WK. Eleven
interfaces retain refusal reasons. All 1,430 original functions/declarations
in ten modules unchanged; one owned KVM boot registers **1,549 IDs, return 0**.
No new compiler rule or entry differential. WK next image:
`.build/p-native-count-bulk-20261014/image`, `native-count-bulk-20261014.def`.
Seven affected roots retain other ABI stops, including a promoted byte
versus native pointer for V; SC keeps indirect sets. Availability **1,410 / 1,480** stays.

[Retained ABI regression recovery/CSVs](native-unused-formals-20261014.md):
9 interfaces behind20 BusyBox compilation losses processed together;4 native
live-formal exports recover12/12 affected roots from0, admission WK pending.
Five interfaces remain refused on8 roots. Original1086 functions/declarations
stay intact;13 generic controls/4096 host comparisons and owned KVM1549-ID
registration pass. WK image `.build/p-regression-native-20261014/image`,
`native-unused-formals-20261014.def`; prior mutex/count exports kept.
V owns live pointer/layout contracts; SC keeps indirect targets.

[Native-formal regression follow-up/CSVs](native-unused-followup-20261014.md):
2 interfaces on5 BusyBox roots exported together; readonly unused effects and
exact Boolean debug conversion recover5/5 compilations from0. Together with
the preceding step, focused checks recover17/20 losses;3 live stops remain.
397 existing functions/declarations stay intact;18 generic controls and8192
new host Boolean comparisons pass. Owned KVM1549-ID registration succeeds;
**admission WK pending**. Image `.build/p-native-unused-followup-20261014/image`,
`native-unused-followup-20261014.def`; prior exports stay. V keeps live pointer
contracts; SC keeps indirect sets.

## Archived narrative (before the 2026-10-14 fifth p-asm-files condense)

[Bulk unused native formals/CSVs](native-unused-bulk-20261014.md): 56 native
interfaces on79 BusyBox roots examined;2 exports affect3 roots, compilation0→1,
no losses. Linux admission WK pending; no per-entry tests or new rule.
KVM1,595 IDs/register0, existing load controls pass. WK next
`.build/p-native-unused-bulk-20261014/image`, `native-unused-bulk-20261014.def`.
P takes native addresses in fair_sched_class; V keeps perf_event_stop/live ABI;
SC keeps indirect target sets. All54 export refusals and later stops are listed.

[Fixed-prefix formatted calls/CSVs](formatted-prefix-20261014.md): 11 BusyBox
roots censused,3 affected;7 new native bindings, compilation1→1/losses0,
admission WK pending. Generic8,192 host pairs match; KVM1,595 IDs/register0,
existing load controls0/−13 and0/−22. WK next
`.build/p-formatted-prefix-20261014/image-final`, `formatted-prefix-20261014.def`.
V keeps nullable string prefixes and ps2pp_cmd/trackpoint_sync ABI; SC indirects.

[Unified P/V native bindings/CSVs](unified-native-20261014.md): 37 affected
BusyBox callers;11 scalar-record exports and25 format bindings in one image.
Paired compilation13→28, gain15/loss0; Linux admission WK pending. KVM1,588
IDs/register0, string loads0/−13, typed-store loads0/−22; no entry executes.
WK next `.build/p-unified-native-20261014/image`, `unified-native-20261014.def`,
checker215e4ffe8. SC keeps indirect targets; V keeps caller type/provenance.

[Formatted native bindings/CSVs](formatted-bindings-20261014.md): 40 BusyBox
roots /58 calls;25 new call bindings on21 roots. Guarded literal formats and
stock `__str`; 4096 host pairs match. Owned KVM1588 IDs; string load0/−13.
40-root compilation23→23, no losses; admission WK pending. Next image
`.build/p-formatted-bindings-20261014/image`, `formatted-bindings-20261014.def`.
SC retains callbacks/indirect targets; V caller types and pointer profiles.

[Current-checker frontier/CSV](native-strict-frontier-20261014.md):
owned KVM registers **1,563 IDs**, all prototype graphs unchanged; existing
load-only controls **0 / -22**. WK next image
`.build/p-native-strict-frontier-20261014/image` with
`native-source-frontier-20261014.def`, checker `215e4ffe8`.
Availability1420/1480 stays; caller admission pending. V owns caller types,
SC indirect targets. Earlier image below has the historical checker.

## Archived narrative (before the 2026-10-14 sixth p-asm-files condense)

[Remaining native bindings/CSVs](remaining-bindings-bulk-20261014.md): complete
40-name screen;2 register,31 lack original BTF FUNC,7 other bindings wait at
zero paths. The2 each reach173 overlapping paths.18 direct callers add32 native
calls, compile16→16; no executed-root/admission gain claimed. KVM1,780 IDs/
register0, all1,778 prior graphs unchanged;21 generic controls, no entry tests.
WK next `.build/p-remaining-bindings-bulk-20261014/image` SHAfd75117ab8d1,
`remaining-bindings-bulk-20261014.def`; previous verified P type plugin.
SC keeps target sets/stored values, V keeps SHA buffer/caller contracts.

[Bulk tracepoint bindings/CSVs](trace-bindings-bulk-20261014.md): 178 original
trampolines registered; owned KVM1,778 IDs/register0, all1,600 old BTF graphs
unchanged. Seven BusyBox direct callers compile3→3; initializer deferral recovers
all3 initial losses, no new caller admission measured.112 import/18 selector
controls. No per-entry tests. SC keeps targets/stored values; V call contracts.
WK next `.build/p-trace-bindings-bulk-20261014/image` SHA1a673131a445,
`trace-bindings-bulk-20261014.def`, candidate compiler in the same build directory.

[Original hardware bulk/CSVs](native-hardware-bulk-20261014.md): five new
bindings; owned KVM1,600 IDs/register0, all1,595 old prototype graphs unchanged.
Three source callers (185/184/183 overlapping paths) gain10 native calls but
compile0→0; TLB needs U CPU/context storage, FPU retains FNINIT. No new rule
or per-entry test. WK image `.build/p-native-hardware-bulk-20261014/image`,
`native-hardware-bulk-20261014.def`; capture list separately preserves headers.
V keeps caller types and SC target sets; proposed reconstruction is withdrawn.

[Native status transports/CSVs](native-status-transports-20261014.md): two
checked-store callers on183 overlapping paths each; six-caller scope0→1 compiled,
`kernel_clone`201 slots, no losses. Linux admission WK pending.49 controls,
14 read regressions and4,096 modeled host pairs pass; no new guest/native entry.
WK candidate `.build/p-native-assembly-frontier-20261014/types.so`, current
1,595-entry unused-bulk image/definition. V keeps caller types, SC target sets.

[Native operations-table diagnostic/CSV](native-ops-census-20261014.md): six
selected callers/41 table instances, physical storage matches but complete
type graphs do not. Broad escaping import withheld; new admissions0, no guest.
Latest WK rank183 overlapping paths for three roots; SC keeps indirect targets,
V caller types. Non-emitted witness extraction is a separate in-progress change.

## Archived narrative (before the 2026-10-14 sixth p-asm-files condense)

[Remaining native bindings/CSVs](remaining-bindings-bulk-20261014.md): complete
40-name screen;2 register,31 lack original BTF FUNC,7 other bindings wait at
zero paths. The2 each reach173 overlapping paths.18 direct callers add32 native
calls, compile16→16; no executed-root/admission gain claimed. KVM1,780 IDs/
register0, all1,778 prior graphs unchanged;21 generic controls, no entry tests.
WK next `.build/p-remaining-bindings-bulk-20261014/image` SHAfd75117ab8d1,
`remaining-bindings-bulk-20261014.def`; previous verified P type plugin.
SC keeps target sets/stored values, V keeps SHA buffer/caller contracts.

[Bulk tracepoint bindings/CSVs](trace-bindings-bulk-20261014.md): 178 original
trampolines registered; owned KVM1,778 IDs/register0, all1,600 old BTF graphs
unchanged. Seven BusyBox direct callers compile3→3; initializer deferral recovers
all3 initial losses, no new caller admission measured.112 import/18 selector
controls. No per-entry tests. SC keeps targets/stored values; V call contracts.
WK next `.build/p-trace-bindings-bulk-20261014/image` SHA1a673131a445,
`trace-bindings-bulk-20261014.def`, candidate compiler in the same build directory.

[Original hardware bulk/CSVs](native-hardware-bulk-20261014.md): five new
bindings; owned KVM1,600 IDs/register0, all1,595 old prototype graphs unchanged.
Three source callers (185/184/183 overlapping paths) gain10 native calls but
compile0→0; TLB needs U CPU/context storage, FPU retains FNINIT. No new rule
or per-entry test. WK image `.build/p-native-hardware-bulk-20261014/image`,
`native-hardware-bulk-20261014.def`; capture list separately preserves headers.
V keeps caller types and SC target sets; proposed reconstruction is withdrawn.

[Native status transports/CSVs](native-status-transports-20261014.md): two
checked-store callers on183 overlapping paths each; six-caller scope0→1 compiled,
`kernel_clone`201 slots, no losses. Linux admission WK pending.49 controls,
14 read regressions and4,096 modeled host pairs pass; no new guest/native entry.
WK candidate `.build/p-native-assembly-frontier-20261014/types.so`, current
1,595-entry unused-bulk image/definition. V keeps caller types, SC target sets.

## Archived narrative (before the 2026-10-14 seventh p-asm-files condense)

[Original private C providers/CSVs](native-source-alias-bulk-20261014.md):
whole232-name group,73 C candidates/40 units;8 providers in5 retained members,
224 refusals listed. Leading group124 overlapping paths. Owning-unit/file/line
checks pass8 controls; original bodies/ABI retained. KVM5,534 IDs/register0,
all5,526 old graphs unchanged; new word ABIs match, linked FWD completion differs.
No direct callers or predicted compilation gain; no entry tests/program loads.
WK next `.build/p-native-source-alias-bulk-20261014/image` SHA351475e5dc93,
`native-source-alias-bulk-20261014.def`; SC keeps code values/targets, V contracts.

[Current-image refusal correction/CSVs](native-next-layer-bulk-20261014.md):
all4,142 entries re-read with the current selector:3,746 existing,396 refused,
new admissions0. All26 dotted-name cases on124 overlapping paths also lack exact
BTF FUNC/code; the cached selector's first reason did not prove those conditions.
Name-only registration is withdrawn; exact owning-source identities remain.
Generic5,009-row controls pass. The5,526-ID image/definitions stay unchanged;
SC keeps target sets/stored values, V caller contracts, closure WK pending.

[Deeper generated native boundary/CSVs](native-next-layer-bulk-20261014.md):
all4,142 WK uncompiled dependencies outside roots/admitted support/current mappings;
3,746 register,396 refusals listed. Leading entries159 overlapping paths; no
new direct executed-root caller or predicted compilation gain. KVM5,526 IDs/
registration0; all1,780 old and3,746 new BTF graphs unchanged. No entry tests,
program loads or separate batch. WK next `.build/p-native-next-layer-bulk-20261014/image`
SHA51a53f1c3344, `native-next-layer-bulk-20261014.def`; capture separate.
SC keeps indirect targets/stored values; V keeps caller contracts. Closure WK pending.

## Archived narrative (before the 2026-10-14 eighth p-asm-files condense)

[Native ABI export composition/CSVs](native-adapter-compose-20261014.md):
17 interfaces (15 packets/2 results),10 current members/993 original functions
unchanged. Leading entries125 overlapping WK181433Z BusyBox paths;
36 affected roots compile1→8 (+7), no losses; admissions WK pending.
KVM5,594 IDs/register0/script0; all5,577 prior and17 contributed graphs match.
Existing V differential families reused; no entry tests or new KOperation.
WK `.build/p-native-adapter-compose-20261014/image` SHAa7dcea679b9c,
`native-adapter-compose-20261014.def`; capture preserves previous registrations.
P owns167 unresolved bindings/63 ABI stops; SC keeps indirect targets.

[Unused formals in retained providers/CSVs](native-live-retain-20261014.md):
complete11-entry group on124 overlapping WK181433Z BusyBox paths;
3 usable interfaces,8 ABI barriers. Four callers compile4→4, gain/loss0,
with4 new checked native calls. Existing rule,18 generic controls/12,288 host
comparisons; no native entry tests. KVM5,577 IDs/register0/script0;
all5,574 previous graphs unchanged. Admission/closure WK pending.
WK `.build/p-native-live-retain-20261014/image` SHA0d117f37078a,
`native-live-retain-20261014.def`; includes the preceding37-provider image.
SC keeps code values/indirect sets; V/P keep the eight remaining ABI barriers.

[Original C retention bulk/CSVs](native-retain-frontier-20261014.md):62 candidates,
37 new native providers;26 ABI-ready aliases,11 self-only/ABI barriers,25 refusals.
Leading group124 overlapping paths. Owned KVM5,574 IDs/register0/script0;
all5,537 prior graphs unchanged,37 new word ABIs unchanged;13 generic controls.
30 affected callers compile25→25, all20 initial losses recover; admission WK pending.
WK `.build/p-native-retain-frontier-20261014/image-usable` SHA177602bd52b6,
`native-retain-frontier-20261014.def`; capture separate. SC keeps code values/
indirect sets; V/P keep source ABI/extent work. No per-entry test or new KOperation.

[Retained-member provider bulk/CSVs](native-retained-aliases-20261014.md):
complete9-name/5-unit group on124 overlapping WK163005Z BusyBox paths;
3 complete original providers register,6 refusals stay. Owned KVM5,537 IDs/
registration0/script0; all5,534 prior graphs unchanged,3 new word ABIs unchanged.
No direct callers in borrowed WK181433Z IR, no root compilation/admission claim.
WK next `.build/p-native-retained-aliases-20261014/image`
SHAd86933ba9d51, `native-retained-aliases-20261014.def`;
capture separate. SC keeps callable values/targets, V caller contracts.

## Archived 20261015/retained 20261014 experiment narrative (before the 2026-10-15 ninth P condense)

[Native value ABI bulk/CSVs](native-abi-bulk-20261015.md): 4 interfaces/5 BusyBox
callers, leading 244 overlapping paths. Fixed integer-array records join the existing
record/packet exports; compilation 0→3/no losses, admission WK pending. KVM 5,639
IDs/register 0; all5,635 old FUNC graphs/26,122 old payloads preserved. One generic
8,192-pair family/44 host controls pass; no native-entry tests or new KOperations.
WK image `.build/p-native-binding-bulk-20261014/abi-bulk/image`, SHA 5b663475275d;
`native-abi-bulk-20261015.def`. SC keeps the two exposed native function-address
stops; V keeps pointer contracts. `do_brk_flags` still lacks a source-register map.

[Registered packet markers/CSVs](native-packet-markers-20261015.md):7 registered
interfaces/10 BusyBox callers; leading243 overlapping paths. Reuse the existing
registration-marker classification; compilation0→7/no losses, admission WK pending.
One ABI family matches8,192 KVM result/store pairs including4,096 alias cases;
17 controls retain contract/pointee/ABI refusals. Image/definition unchanged.
SC keeps the exposed indirect stop; P keeps the record/overwide bindings.

[Ignored native pointer results/CSVs](native-ignored-pointer-20261015.md):1
interface/1 BusyBox root,244 overlapping paths. `schedule_tail` newly compiles
0→1 at29 instructions with current type passes; admission remains WK pending.
One ABI family matches8,192 KVM result/store pairs;24 compiler controls pass.
WK needs the new extractor and importer, unchanged native-data image/definition.
SC keeps code values/indirect sets; V keeps caller/pointee contracts.

[Native-boundary applicability/CSVs](native-boundary-screen-20261015.md):63
old ABI roots checked in current prepared source;39 pass native-boundary stage,
24 refuse (no whole-body/admission claim).21 variadic roots/39 calls include9
existing mappings; pointer/width contracts remain. The243-path `path_mount`
pointer-field candidate is withdrawn: full graph reaches `file`168 with
`f_ebpfos_route` at160, but matching image has160. V keeps this layout/caller
obligation; SC keeps code values/indirect sets. No product/image/KVM change.

[Native data descriptions/CSVs](native-data-20261015.md):2 symbols/13 roots;
leading blockers244 overlapping BusyBox paths. Seven new checked `.ksyms`
imports; compilation11→11/no losses, admission WK pending. KVM5,635 IDs,
all prior FUNC graphs/26,122 machine payloads unchanged; generic8,192-pair C
family/19 host controls pass. Loader-only program resolves both readonly VARs;
no original body or BPF execution claim. WK image
`.build/p-native-binding-bulk-20261014/native-data/image`, SHA7141de957149;
existing `native-field-projections-20261015.def`; new caller pass reads image
BTF automatically. SC keeps code-value/indirect bindings; V/U keep array and
caller/storage contracts. No new KOperations or entry tests.

[Promoted integer fields/CSVs](native-field-projections-20261015.md):1 binding/1
caller; `path_openat` blocks243 overlapping BusyBox paths. Its native ABI stop
clears, then SC's indirect-target stop remains:0 newly compiled, admission WK
pending. KVM5,635 IDs/all5,634 previous BTF graphs and26,122 machine payloads
unchanged; one generic16,384-pair family and27 host controls pass. WK image
`.build/p-native-binding-bulk-20261014/promoted-fields/image`,
SHA20bbcdd04882; `native-field-projections-20261015.def`. V keeps caller types;
SC keeps indirect closure. No new KOperations or per-entry tests.

[Erased uncontracted pointer inputs/CSVs](native-erased-pointers-20261015.md):4
bindings/5 BusyBox callers, compilation0→2/no losses; leading lookup blocker243
paths. All five initial ABI stops clear. KVM5,634 IDs/all5,630 previous BTF graphs
unchanged; generic C ABI family8,192 pairs and38 host controls pass. No per-entry
tests; admission WK pending. WK image
`.build/p-native-binding-bulk-20261014/erased-pointers/image`,
`native-erased-pointers-20261015.def`; use concrete-formal compiler or successor.
V keeps caller/pointee typing;SC keeps indirect/target closure.

[Scalar-record/packet composition/CSVs](native-record-packets-20261014.md):2 bindings/3
BusyBox callers, compilation0→1/no losses; leading vmalloc blocker243 paths.
KVM5,630 IDs register/all5,628 old BTF graphs unchanged; one generic C ABI
family8,192 pairs,44 host controls. Admission WK pending; no entry tests.
WK image `.build/p-native-binding-bulk-20261014/record-packets/image`,
`native-record-packets-20261014.def`; compiler unchanged from concrete formals.
V keeps caller/pointee typing;SC keeps code-value/indirect closure.

[Retained scalar-formal bulk/CSVs](native-live-inputs-20261014.md):3 exports/3 BusyBox
callers, compilation0→2/no losses; leading blocker244 paths. KVM5,628 IDs
register, all5,625 prior BTF graphs/native payloads unchanged. No per-entry
differentials;29 generic host controls. Admission WK pending. WK image
`.build/p-native-binding-bulk-20261014/live-inputs/image`,
`native-live-inputs-20261014.def`; use queued concrete-formal compiler.
V keeps caller/pointee typing;SC keeps code-value/indirect closure.

[Constant native formals/CSVs](native-constant-formals-20261014.md):13 complete source
interfaces/17 BusyBox callers, compilation0→7/no losses; leading crng path244.
One generic ABI family24,576 KVM pairs/24 host controls pass; admission WK pending.
Concrete integers/NULL/global addresses survive normalization and extraction;
missing/poison/callback/special-ABI/type mismatches refuse. Image/native bodies
unchanged: WK new compiler, existing5,625-ID `scalar-loads/image` SHA4ea1f49743d1,
`native-projected-loads-20261014.def`; regenerate prepared source.
V keeps pointee/caller types;SC keeps indirect/code-value closure.

[Native scalar-load projection/CSVs](native-projected-loads-20261014.md):5 interfaces,
3 exports cover4 callers, compilation0→4/no losses; admission WK pending.
Leading `free_to_partial_list` blocks245 overlapping BusyBox paths.
KVM5,625 IDs/all registration0; one generic family16,384 pairs/11 host controls.
342 originals/26,113 allocated payloads/all5,622 previous BTF graphs unchanged.
WK image `.build/p-native-binding-bulk-20261014/scalar-loads/image`,
SHA4ea1f49743d1; `native-projected-loads-20261014.def`.
V keeps caller typing;SC keeps indirect/code-value closure. P owns ABI/bindings.


[Native nullable results/CSVs](native-nullable-results-20261015.md): 2 interfaces,
4 call instances, 3 roots: advanced 3, admitted WK pending, lost 0; all 3 newly
compile. One generic KVM family 8,192 pairs/zero differences; 21 controls.
Same 5,639-ID image/definition. The next priority is the operator's whole-class
BTF adapter generator and extern bindings; SC keeps checked indirect dispatch.

## Archived 20261014 blocks (before the 2026-10-15 tenth P condense)

[Ignored scalar return ABI/CSVs](discarded-native-result-20261014.md):5 interfaces/
6 BusyBox callers; leading dependencies243 overlapping paths. All six ABI
stops clear, compilation0→1 (`perf_event_exec`),0 losses; admission WK pending.
Generic native/rewritten ABI8,192 KVM pairs match,16 host controls pass; six
source bodies unchanged. Same5,622-ID image/definition, no new entry/KOperation
or verifier change. WK use this compiler with `native-record-abi-20261014.def`;
SC keeps the five later native-address/indirect-call barriers. P retains ABI.

[Build retirement/CSVs](build-retirement-20261014.md):19→2 P build trees.
Ten queued image inputs retain four files each through WK-owned filesystem
links; old paths and queued hashes remain valid. No canonical data copies,
raw deletion, compiler/KVM run or admission change.

[Remaining original native bindings/CSVs](native-binding-bulk-20261014.md):
27 missing original functions register in bulk,44 affected roots; leading
worklist dependency370 overlapping BusyBox paths. KVM5,622 IDs (5,594+1+27),
all return0/all5,622 complete BTF graphs match. New source marking caused21
compilation losses and is withheld; old definition restores44 verdicts,32→32.
No per-entry tests. Complete167-root census distinguishes60 already registered,
44 new-registration roots and63 other cases; resolution/admission WK pending.
WK `.build/p-native-binding-bulk-20261014/image` SHA3d0f16bc679a,
unchanged `native-record-abi-20261014.def`, capture separate. P keeps bindings/ABI;
SC keeps native code values/indirect sets. The split-record rule +2 compilation
gain awaits WK. Completed5,526 run:0 new admissions/0 admission losses,
93 own/78 closures of1,012. Former167:88 unresolved/74 earlier native-address
stops/5 verifier rejections;63 ABI stops remain.

[Split scalar record ABI/CSVs](native-record-abi-20261014.md):1 interface/10 roots,
841 historical overlapping BusyBox paths. Compile3→5 (+2), no losses;
189 original functions/all5,594 prior complete BTF graphs unchanged.
KVM5,595 IDs (5,594+1), both register0; generic16,384 scalar-family pairs
agree.24 host controls; no native entry tests. Admission among1,012 WK pending.
WK `.build/p-native-record-abi-20261014/image-machine` SHA039a293b1d2f,
`native-record-abi-20261014.def`; capture separate. P owns bindings/ABI;
SC keeps indirect sets. Shared cleanup recovery uses the prior complete machine
object in place and unchanged registration implementation; no kernel change.

[Native operations-table diagnostic/CSV](native-ops-census-20261014.md): six
selected callers/41 table instances, physical storage matches but complete
type graphs do not. Broad escaping import withheld; new admissions0, no guest.
Latest WK rank183 overlapping paths for three roots; SC keeps indirect targets,
V caller types. Non-emitted witness extraction is a separate in-progress change.

[Remaining native source frontier/CSVs](native-source-frontier-20261014.md):
all70 unavailable entries examined (129 overlapping BusyBox memberships).
14 original C providers across11 units add10 usable bindings; availability
1420/1480,60 remain.15 caller checks preserve8 compilations, gain/loss0;
admission WK pending. Owned KVM registers1563 IDs;1549 old BTF graphs identical.
WK image `.build/p-native-source-frontier-20261014/image-final`,
`native-source-frontier-20261014.def`. Four live-specialized aliases remain
unavailable. V keeps caller ABI/type work; SC keeps indirect target closure.
