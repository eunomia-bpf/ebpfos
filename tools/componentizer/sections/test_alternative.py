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
    assert f'movl $${expected},$0' in selected
    assert 'u.original.asm' in selected
    if template is EXCEPTION_TEMPLATE:
        active = next(line for line in selected.splitlines()
                      if '%x = call i32 asm sideeffect' in line)
        assert '__ex_table' in active
        assert '.long (1b) - .' in active and '.long (2b) - .' in active
    (folder / "harness.c").write_text(HARNESS.replace("EXPECT", str(expected)))
    subprocess.run(["clang", "-w", str(folder / "selected.ll"),
                    str(folder / "harness.c"), "-o", str(folder / "run")], check=True)
    subprocess.run([str(folder / "run")], check=True)


def run_aux_case(folder, plugin, present):
    assembly = AUX_TEMPLATE.format()
    escaped = "".join(f"\\{ord(char):02X}" if char in '\n"\\' else char
                      for char in assembly)
    source = ('source_filename = "alt_aux.c"\n'
              'target triple = "x86_64-unknown-linux-gnu"\n'
              'define i32 @variant() {\nentry:\n'
              f'  callbr void asm sideeffect "{escaped}", '
              '"i,i,i,!i,!i,~{dirflag},~{fpsr},~{flags}"'
              '(i16 151, i32 128, i32 0) '
              'to label %yes [label %yes, label %no]\n'
              'yes:\n  ret i32 1\nno:\n  ret i32 0\n}\n')
    (folder / "aux.ll").write_text(source)
    (folder / "features.tsv").write_text(
        "" if present is None else f"151\t{present}\tfeature\n")
    subprocess.run(["opt", "-load-pass-plugin=" + str(plugin),
                    "-passes=u-section-conventions,verify", "-S",
                    str(folder / "aux.ll"), "-o", str(folder / "aux-selected.ll")],
                   env={**os.environ, "U_SECTION_FEATURES": str(folder / "features.tsv")},
                   check=True)
    selected = (folder / "aux-selected.ll").read_text()
    if present is None:
        assert 'callbr void asm' in selected
        return
    assert 'callbr void asm' not in selected
    harness = ('extern int variant(void); '
               f'int main(void) {{ return variant() != {present}; }}\n')
    (folder / "aux-harness.c").write_text(harness)
    subprocess.run(["clang", "-w", "-no-pie", str(folder / "aux-selected.ll"),
                    str(folder / "aux-harness.c"),
                    "-o", str(folder / "aux-run")], check=True)
    subprocess.run([str(folder / "aux-run")], check=True)


def run_feature_effect_case(folder, plugin, present):
    # This is the ordering observed in arch_set_user_pkey_access: machine
    # imports have already replaced the feature callbr, leaving a WRPKRU
    # branch that must disappear only when the image says OSPKE is absent.
    source = '''target triple = "bpf"
declare i32 @bpf_ebpfos_effect_cpu_feature(i32) section ".ksyms"
define i32 @feature_gate() {
  %enabled = call i32 @bpf_ebpfos_effect_cpu_feature(i32 516)
  %yes = icmp ne i32 %enabled, 0
  br i1 %yes, label %pkru, label %absent
pkru:
  call void asm sideeffect "wrpkru", "{ax},{cx},{dx}"(i32 0, i32 0, i32 0)
  ret i32 0
absent:
  ret i32 -22
}
define i32 @unknown_feature() {
  %value = call i32 @bpf_ebpfos_effect_cpu_feature(i32 999)
  ret i32 %value
}
define i32 @dynamic_feature(i32 %feature) {
  %value = call i32 @bpf_ebpfos_effect_cpu_feature(i32 %feature)
  ret i32 %value
}
'''
    (folder / "effect.ll").write_text(source)
    (folder / "features.tsv").write_text(
        "" if present is None else f"516\t{present}\tOSPKE\n")
    selected_path = folder / "effect-selected.ll"
    subprocess.run(["opt", "-load-pass-plugin=" + str(plugin),
                    "-passes=u-section-conventions,instcombine,simplifycfg,adce,verify", "-S",
                    str(folder / "effect.ll"), "-o", str(selected_path)],
                   env={**os.environ, "U_SECTION_FEATURES": str(folder / "features.tsv")},
                   check=True)
    selected = selected_path.read_text()
    assert ('asm sideeffect "wrpkru"' in selected) == (present != 0)
    assert 'call i32 @bpf_ebpfos_effect_cpu_feature(i32 999)' in selected
    assert 'call i32 @bpf_ebpfos_effect_cpu_feature(i32 %feature)' in selected
    assert ('call i32 @bpf_ebpfos_effect_cpu_feature(i32 516)' in selected) == (present is None)
    if present == 0:
        assert 'ret i32 -22' in selected
        subprocess.run(["llc", "-mtriple=bpf", "-filetype=obj", str(selected_path),
                        "-o", str(folder / "effect.o")], check=True)
        # A local definition with this spelling does not have the imported
        # boot-feature service's contract and must retain its call.
        (folder / "effect-defined.ll").write_text(source.replace(
            'declare i32 @bpf_ebpfos_effect_cpu_feature(i32) section ".ksyms"',
            'define i32 @bpf_ebpfos_effect_cpu_feature(i32 %bit) { ret i32 1 }'))
        defined = subprocess.check_output(
            ["opt", "-load-pass-plugin=" + str(plugin),
             "-passes=u-section-conventions,verify", "-S",
             str(folder / "effect-defined.ll"), "-o", "-"],
            env={**os.environ, "U_SECTION_FEATURES": str(folder / "features.tsv")},
            text=True)
        assert 'call i32 @bpf_ebpfos_effect_cpu_feature(i32 516)' in defined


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
        run_case(folder, plugin, "(4*32+23)", 0, 11,
                 EXCEPTION_TEMPLATE)
        run_case(folder, plugin, "(4*32+23)", 1, 22,
                 EXCEPTION_TEMPLATE)
        run_aux_case(folder, plugin, 0)
        run_aux_case(folder, plugin, 1)
        run_aux_case(folder, plugin, None)
        run_feature_effect_case(folder, plugin, 0)
        run_feature_effect_case(folder, plugin, 1)
        run_feature_effect_case(folder, plugin, None)
    print("alt_instr single, nested, exception-spanning, and auxiliary selection native execution: match; lowered boot-feature specialization: pass")


if __name__ == "__main__":
    main()
