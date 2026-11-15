#!/usr/bin/env python3
"""Preserve x86 boot alternatives and execute the original auxiliary test."""
from tools import toolchain
from pathlib import Path
import os
import struct
import subprocess

from tools.aot.elf import ELF
from tests.compiler.run_case import case_directory


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "tools/componentizer/sections/pass.cpp"
TEMPLATE = '''# ALT: oldinstr
771:
\tmovl $$11,$0
772:
# ALT: padding
.skip -(((775f-774f)-(772b-771b)) > 0) * ((775f-774f)-(772b-771b)),0x90
773:
.pushsection .altinstructions, "aM", @progbits, 14
 .long 771b - .
 .long 774f - .
 .4byte {feature}
 .byte 773b-771b
 .byte 775f-774f
.popsection
.pushsection .altinstr_replacement, "ax"
# ALT: replacement
774:
\tmovl $$22,$0
775:
.popsection
'''
NESTED_TEMPLATE = '''# ALT: oldinstr
771:
	# ALT: oldinstr
771:
	movl $$11,$0
772:
# ALT: padding
.skip -(((775f-774f)-(772b-771b)) > 0) * ((775f-774f)-(772b-771b)),0x90
773:
.pushsection .altinstructions, "aM", @progbits, 14
 .long 771b - .
 .long 774f - .
 .4byte {feature}
 .byte 773b-771b
 .byte 775f-774f
.popsection
.pushsection .altinstr_replacement, "ax"
# ALT: replacement
774:
	movl $$22,$0
775:
.popsection

772:
# ALT: padding
.skip -(((775f-774f)-(772b-771b)) > 0) * ((775f-774f)-(772b-771b)),0x90
773:
.pushsection .altinstructions, "aM", @progbits, 14
 .long 771b - .
 .long 774f - .
 .4byte (4*32+24)
 .byte 773b-771b
 .byte 775f-774f
.popsection
.pushsection .altinstr_replacement, "ax"
# ALT: replacement
774:
	movl $$33,$0
775:
.popsection
'''
AUX_TEMPLATE = '''# ALT: oldinstr
771:
	# ALT: oldinstr
771:
	jmp 6f
772:
# ALT: padding
.skip -(((775f-774f)-(772b-771b)) > 0) * ((775f-774f)-(772b-771b)),0x90
773:
.pushsection .altinstructions, "aM", @progbits, 14
 .long 771b - .
 .long 774f - .
 .4byte (3*32+21)
 .byte 773b-771b
 .byte 775f-774f
.popsection
.pushsection .altinstr_replacement, "ax"
# ALT: replacement
774:
	jmp ${{4:l}}
775:
.popsection
772:
# ALT: padding
.skip -(((775f-774f)-(772b-771b)) > 0) * ((775f-774f)-(772b-771b)),0x90
773:
.pushsection .altinstructions, "aM", @progbits, 14
 .long 771b - .
 .long 774f - .
 .4byte ${{0:c}}
 .byte 773b-771b
 .byte 775f-774f
.popsection
.pushsection .altinstr_replacement, "ax"
# ALT: replacement
774:

775:
.popsection
.pushsection .altinstr_aux,"ax"
6:
 testb $1, ${{2:a}}
 jnz ${{3:l}}
 jmp ${{4:l}}
.popsection
'''
EXCEPTION_TEMPLATE = ('''1:
''' + TEMPLATE + '''2:
.pushsection __ex_table, "aM", @progbits, 12
 .balign 4
 .long (1b) - .
 .long (2b) - .
 .long 3
.popsection
''')
HARNESS = 'extern int variant(void); int main(void) { return variant() != EXPECT; }\n'


def run_case(folder, plugin, feature, present, expected,
             template=TEMPLATE, second_present=None):
    assembly = template.format(feature=feature)
    escaped = "".join(f"\\{ord(char):02X}" if char in '\n"\\' else char
                      for char in assembly)
    source = ('source_filename = "alt.c"\n'
              'target triple = "x86_64-unknown-linux-gnu"\n'
              'define i32 @variant() {\nentry:\n'
              f'  %x = call i32 asm sideeffect "{escaped}", "=r"()\n'
              '  ret i32 %x\n}\n')
    (folder / "input.ll").write_text(source)
    vector = "" if present is None else f"151\t{present}\tfirst\n"
    if second_present is not None:
        vector += f"152\t{second_present}\tsecond\n"
    (folder / "features.tsv").write_text(vector)
    with (folder / "selected.ll").open("w") as output:
        subprocess.run(["opt", "-load-pass-plugin=" + str(plugin),
                        "-passes=u-section-conventions,verify", "-S",
                        str(folder / "input.ll"), "-o", "-"],
                       env={**os.environ, "U_SECTION_FEATURES": str(folder / "features.tsv")},
                       stdout=output, check=True)
    selected = (folder / "selected.ll").read_text()
    assert 'movl $$11,$0' in selected and 'movl $$22,$0' in selected
    assert selected.count('.pushsection .altinstructions') == assembly.count('.pushsection .altinstructions')
    assert 'u.original.asm' not in selected
    if template is EXCEPTION_TEMPLATE:
        active = next(line for line in selected.splitlines()
                      if '%x = call i32 asm sideeffect' in line)
        assert '__ex_table' in active
        assert '.long (1b) - .' in active and '.long (2b) - .' in active
    (folder / "harness.c").write_text(HARNESS.replace("EXPECT", "11"))
    subprocess.run(["clang", "-w", str(folder / "selected.ll"),
                    str(folder / "harness.c"), "-o", str(folder / "run")], check=True)
    subprocess.run([str(folder / "run")], check=True)


def run_aux_case(folder, plugin, present, pic=False):
    assembly = AUX_TEMPLATE.format()
    escaped = "".join(f"\\{ord(char):02X}" if char in '\n"\\' else char
                      for char in assembly)
    source = ('source_filename = "alt_aux.c"\n'
              'target triple = "x86_64-unknown-linux-gnu"\n'
              '@feature_byte = dso_local global i8 0\n'
              'define void @set_feature(i8 %v) {\n store i8 %v, ptr @feature_byte\n ret void\n}\n'
              'define i32 @variant() {\nentry:\n'
              f'  callbr void asm sideeffect "{escaped}", '
              '"i,i,i,!i,!i,~{dirflag},~{fpsr},~{flags}"'
              '(i16 151, i32 128, ptr @feature_byte) '
              'to label %yes [label %yes, label %no]\n'
              'yes:\n  ret i32 1\nno:\n  ret i32 0\n}\n')
    if pic:
        source += '!llvm.module.flags = !{!0}\n!0 = !{i32 8, !"PIC Level", i32 2}\n'
    (folder / "aux.ll").write_text(source)
    (folder / "features.tsv").write_text(
        "" if present is None else f"151\t{present}\tfeature\n")
    subprocess.run(["opt", "-load-pass-plugin=" + str(plugin),
                    "-passes=u-section-conventions,verify", "-S",
                    str(folder / "aux.ll"), "-o", str(folder / "aux-selected.ll")],
                   env={**os.environ, "U_SECTION_FEATURES": str(folder / "features.tsv")},
                   check=True)
    selected = (folder / "aux-selected.ll").read_text()
    assert 'callbr void asm' in selected
    assert '.altinstr_aux' in selected
    harness = ('extern int variant(void); extern void set_feature(unsigned char); '
               'int main(void) { set_feature(0); if (variant()!=0) return 1; '
               'set_feature(128); return variant()!=1; }\n')
    (folder / "aux-harness.c").write_text(harness)
    flags = ['-fPIC', '-pie'] if pic else ['-fno-pic', '-fno-pie', '-no-pie']
    subprocess.run(["clang", "-w", *flags, str(folder / "aux-selected.ll"),
                    str(folder / "aux-harness.c"),
                    "-o", str(folder / "aux-run")], check=True)
    subprocess.run([str(folder / "aux-run")], check=True)
    # Compare the real x86 object with the BPF backend's embedded native
    # object. A host-only test misses an address-printing error in transport.
    native = folder/'aux-native.o'
    subprocess.run(['clang', '-w', *flags, '-c', folder/'aux-selected.ll', '-o', native],
                   check=True)
    lowered = folder/'aux-bpf.bc'
    subprocess.run([toolchain.path('inlineasm-retarget'), folder/'aux-selected.ll', lowered],
                   check=True)
    compiled = folder/'aux-bpf.o'
    subprocess.run([toolchain.path('bpf-codegen'), '--source-invariants',
                    lowered, '-o', compiled], check=True)

    def data_relocations(image):
        reference = next((symbol for symbol in image.symbols
                          if image.symbol_name(symbol) == 'feature_byte'), None)
        result = []
        for index, section in enumerate(image.sections):
            if section.name != '.rela.altinstr_aux':
                continue
            for _, info, addend in image.relocation_entries(index):
                symbol = image.symbols[info >> 32]
                if image.symbol_name(symbol) == 'feature_byte':
                    result.append((info & 0xffffffff, addend))
                elif reference is not None and reference[3] and symbol[3] == reference[3]:
                    # Native PIC may bind a local data alias/section symbol.
                    result.append((info & 0xffffffff, addend+symbol[4]-reference[4]))
        return result

    expected = data_relocations(ELF(native))
    image = ELF(compiled, machine=247)
    records = next(section.data for section in image.sections if section.name == '.bpf.native')
    cursor, actual = 0, []
    while cursor < len(records):
        header = struct.unpack_from('<IIHH7I4H4I', records, cursor)
        size, offset, length = header[1], header[5], header[6]
        actual.extend(data_relocations(ELF(records[cursor+offset:cursor+offset+length])))
        cursor += size
    assert expected and actual == expected, (pic, expected, actual)


def main():
    with case_directory() as folder:
        plugin = toolchain.path('legacy-sections.so')
        run_case(folder, plugin, "(4*32+23)", 1, 22)
        run_case(folder, plugin, "(4*32+23)", 0, 11)
        run_case(folder, plugin, "(((1 << 0) << 16) $| ((4*32+23)))", 0, 22)
        run_case(folder, plugin, "(4*32+23)", 0, 11,
                 NESTED_TEMPLATE, second_present=0)
        run_case(folder, plugin, "(4*32+23)", 1, 22,
                 NESTED_TEMPLATE, second_present=0)
        run_case(folder, plugin, "(4*32+23)", 1, 33,
                 NESTED_TEMPLATE, second_present=1)
        run_case(folder, plugin, "(4*32+23)", None, 33,
                 NESTED_TEMPLATE, second_present=1)
        run_case(folder, plugin, "(4*32+23)", 0, 11,
                 EXCEPTION_TEMPLATE)
        run_case(folder, plugin, "(4*32+23)", 1, 22,
                 EXCEPTION_TEMPLATE)
        for pic in (False, True):
            for present in (0, 1, None):
                run_aux_case(folder, plugin, present, pic)
    print("boot alternatives retained; original auxiliary execution and PIC addressing match native")
