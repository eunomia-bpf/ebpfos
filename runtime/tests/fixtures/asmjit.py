"""Small C6 JIT/ELF fixtures; no production instruction selection."""
import struct
import subprocess

ASSEMBLY = [
    '''.text
movabs $0xfeedface12345678, %r12
.Lkey:
.byte 0x0f,0x1f,0x44,0,0
.pushsection __jump_table,"aw"
.balign 8
.long .Lkey-.
.long __bpf_native_goto_0-.
.quad asmjit_test_key-.
.popsection
''',
    '''.text
.Lold:
mov $1,%eax
.Lend:
.pushsection .altinstr_replacement,"ax"
.Lnew:
mov $2,%eax
.Lnewend:
.popsection
.pushsection .altinstructions,"a"
.long .Lold-.
.long .Lnew-.
.long 117
.byte .Lend-.Lold
.byte .Lnewend-.Lnew
.popsection
''',
    '''.text
.Lbarrier:
mfence
lea 7(%rdi,%rdi,2),%rax
.reloc .Lbarrier,R_X86_64_NONE,.text
''',
    '''.text
pushfq
pop %rax
cli
pushfq
pop %rcx
push %rax
popfq
and $512,%ecx
mov %ecx,%eax
''',
    '''.text
.Lfault:
mov (%rdi),%rax
.Lend:
.pushsection .fixup,"ax"
.Lfixup:
mov $-14,%rax
jmp .Lend
.popsection
.pushsection __ex_table,"a"
.balign 4
.long .Lfault-.
.long .Lfixup-.
.long 1
.popsection
''',
]


def make_records(output):
    output.mkdir(parents=True, exist_ok=True)
    for pattern, assembly in enumerate(ASSEMBLY):
        source = output / f'{pattern}.s'
        binary = output / f'{pattern}.x86.o'
        source.write_text(assembly)
        subprocess.run(['llvm-mc-18', '-triple=x86_64-linux-gnu', '-filetype=obj',
                        str(source), '-o', str(binary)], check=True)
        elf = binary.read_bytes()
        targets = struct.pack('<Ii', 0, 4) if pattern == 0 else b''
        elf_offset = 64 + len(targets)
        size = (elf_offset + len(elf) + 7) & ~7
        scratch = 1 << 12 if pattern == 0 else 0
        header = struct.pack('<IIHH7I4H4I', 0x3151534e, size, 1, 64, 7,
                             elf_offset, len(elf), 64, 0, 64, int(pattern == 0),
                             2 if pattern in (2, 4) else 0, 1 | (16 if pattern == 3 else 0),
                             scratch | 1 | (2 if pattern == 3 else 0), scratch, 0, 0, 0, 0)
        (output / f'{pattern}.records').write_bytes((header + targets + elf).ljust(size, b'\0'))
        marker = bytes.fromhex('8550000000000000')
        exit_insn = bytes.fromhex('9500000000000000')
        if pattern == 0:
            # Reuse one record at two markers. DIV expansion between each
            # marker and its goto target must adjust their private deltas.
            block = bytes.fromhex('b70000000b000000b7020000010000003f20000000000000') + exit_insn
            code = marker + block + marker + block
            code += bytes.fromhex('b700000016000000') + exit_insn
        else:
            code = marker + exit_insn
        (output / f'{pattern}.insns').write_bytes(code)


# Two independent MC objects share one symbol. Unknown data-section names and
# auxiliary code must follow normal ELF rules, just like named patch records.
GENERIC_ASSEMBLY = [
    '''.text
.Lnative_reachable:
mfence
.pushsection .discard.reachable
.long .Lnative_reachable
.popsection
.pushsection .asmjit.state,"aw",@nobits
.balign 64
.globl asmjit_sequence_state
asmjit_sequence_state: .zero 8
.popsection
.pushsection .asmjit.opaque,"ao",@progbits,.text
.long asmjit_test_key-.
.popsection
''',
    '''.text
jmp .Lhelper
.Lend:
.pushsection .text.asmjit.helper,"ax"
.balign 16
.Lhelper:
mov asmjit_sequence_state(%rip),%rax
inc %rax
mov %rax,asmjit_sequence_state(%rip)
add %rdi,%rax
jmp .Lend
.popsection
''',
]


def make_generic_records(output):
    records = bytearray()
    code = bytearray()
    for index, assembly in enumerate(GENERIC_ASSEMBLY):
        source = output / f'generic{index}.s'
        binary = output / f'generic{index}.x86.o'
        source.write_text(assembly)
        subprocess.run(['llvm-mc-18', '-triple=x86_64-linux-gnu', '-filetype=obj',
                        str(source), '-o', str(binary)], check=True)
        elf = binary.read_bytes()
        size = (64 + len(elf) + 7) & ~7
        header = struct.pack('<IIHH7I4H4I', 0x3151534e, size, 1, 64, 7,
                             64, len(elf), 64, 0, 64, 0, 2, 1, 1, 0, 0, 0, 0, 0)
        code += struct.pack('<BBhi', 0x85, 0x50, 0, len(records))
        records += (header + elf).ljust(size, b'\0')
    (output / '5.records').write_bytes(records)
    (output / '5.insns').write_bytes(code + bytes.fromhex('9500000000000000'))
