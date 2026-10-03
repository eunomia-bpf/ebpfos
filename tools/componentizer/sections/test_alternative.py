#!/usr/bin/env python3
"""Exercise x86 alt_instr feature and inverted-feature selection natively."""
from pathlib import Path
import os
import subprocess
import tempfile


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
    assert f'movl $${expected},$0' in selected
    assert 'u.original.asm' in selected
    (folder / "harness.c").write_text(HARNESS.replace("EXPECT", str(expected)))
    subprocess.run(["clang", "-w", str(folder / "selected.ll"),
                    str(folder / "harness.c"), "-o", str(folder / "run")], check=True)
    subprocess.run([str(folder / "run")], check=True)


def main():
    with tempfile.TemporaryDirectory(prefix="alt-instr-") as temporary:
        folder = Path(temporary)
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes"],
            text=True).split()
        plugin = folder / "sections.so"
        subprocess.run(["clang++", "-fPIC", "-shared", str(SOURCE),
                        "-o", str(plugin), *flags, "-Wl,-z,defs"], check=True)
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
    print("alt_instr single and nested feature selection native execution: match")


if __name__ == "__main__":
    main()
