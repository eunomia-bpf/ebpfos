#!/usr/bin/env python3
"""Differential test for the section-convention pass (U).

Three rewrites of the pass are exercised:

* metadata stripping (`.smp_locks`, `.discard.*`) while keeping the executable
  text;
* alternative selection (`.altinstructions` feature vector -> old or new
  variant, including `ALT_FLAG_NOT` inversion);
* exception-table fault loads (`.pushsection __ex_table`), lowered to the two
  stock nofault readers and a fault edge.

The first two run the *original* template and the *pass-processed* template
natively in userspace on the same random memory values and compare the observed
effect, so a strip that drops/reorders an instruction or a selection that picks
the wrong variant is reported with its failing input.  The fault-load rewrite
binds fixed kernel helper addresses (page 0 is unmappable here), so it is
asserted on the lowered IR shape instead.
"""
from pathlib import Path
import os
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "tools/componentizer/sections/pass.cpp"
FIXTURE = r'''
source_filename = "sections.c"
target triple = "x86_64-unknown-linux-gnu"
define void @lift_lock_dec(ptr %p) {
entry:
  call void asm sideeffect ".pushsection .smp_locks,\22a\22\0A.balign 4\0A.long 671f - .\0A.popsection\0A671:\0A\09lock decl $0", "=*m,*m,~{memory}"(ptr elementtype(i32) %p, ptr elementtype(i32) %p)
  ret void
}
define void @lift_annotated_inc(ptr %p) {
entry:
  call void asm sideeffect "911: .pushsection .discard.annotate_insn, \22M\22, @progbits, 8; .long 911b - ., 1; .popsection\0A\09incl $0", "=*m,*m,~{memory}"(ptr elementtype(i32) %p, ptr elementtype(i32) %p)
  ret void
}
define void @lift_plain_add(ptr %p) {
entry:
  call void asm sideeffect "addl $$7, $0", "=*m,*m,~{memory}"(ptr elementtype(i32) %p, ptr elementtype(i32) %p)
  ret void
}
'''


def ir_asm(text):
    """Escape a template into the LLVM inline-asm string form."""
    return (text.replace("\\", "\\\\").replace('"', '\\"')
            .replace("\n", "\\0A").replace("\t", "\\09"))


def alt_body(encoded, old, new):
    """The exact shape `selectAlternative` parses out of an ALTERNATIVE()."""
    return "\n".join([
        "# ALT: oldinstr",
        "771:",
        "\t" + old,
        "772:",
        ".pushsection .altinstructions",
        " .long 771b - .",
        " .long 774f - .",
        ".4byte " + encoded,
        " .byte 772b-771b",
        " .byte 775f-774f",
        ".popsection",
        ".pushsection .altinstr_replacement",
        "# ALT: replacement",
        "774:",
        "\t" + new,
        "775:",
        ".popsection",
    ])


# cpuid 200 present -> new; 201 absent (plain) -> old; 202 absent but the
# entry carries ALT_FLAG_NOT -> new; 999 unknown -> template left intact.
ALT_CASES = [
    ("present", alt_body("200", "addl $$1, $0", "subl $$1, $0")),
    ("absent", alt_body("201", "addl $$1, $0", "subl $$1, $0")),
    ("not", alt_body("65536 + 202", "addl $$1, $0", "subl $$1, $0")),
    ("unknown", alt_body("999", "addl $$1, $0", "subl $$1, $0")),
]


def alt_module(name_prefix):
    defs = []
    for case, body in ALT_CASES:
        defs.append(
            f'define void @{name_prefix}_alt_{case}(ptr %p) {{\n'
            f'entry:\n'
            f'  call void asm sideeffect "{ir_asm(body)}", '
            f'"=*m,*m,~{{memory}}"(ptr elementtype(i32) %p, '
            f'ptr elementtype(i32) %p)\n'
            f'  ret void\n'
            f'}}\n')
    return ('source_filename = "sections.c"\n'
            'target triple = "x86_64-unknown-linux-gnu"\n' + "\n".join(defs))


ALT_FIXTURE = alt_module("lift")
# Native twins: the variant each case must select. The unknown case keeps the
# mainline (old) text; the replacement section's code is not in the .text path.
ALT_NATIVE = '\n'.join([
    'source_filename = "sections.c"',
    'target triple = "x86_64-unknown-linux-gnu"',
    'define void @native_alt_present(ptr %p) {',
    'entry:',
    '  call void asm sideeffect "subl $$1, $0", "=*m,*m,~{memory}"(ptr elementtype(i32) %p, ptr elementtype(i32) %p)',
    '  ret void',
    '}',
    'define void @native_alt_absent(ptr %p) {',
    'entry:',
    '  call void asm sideeffect "addl $$1, $0", "=*m,*m,~{memory}"(ptr elementtype(i32) %p, ptr elementtype(i32) %p)',
    '  ret void',
    '}',
    'define void @native_alt_not(ptr %p) {',
    'entry:',
    '  call void asm sideeffect "subl $$1, $0", "=*m,*m,~{memory}"(ptr elementtype(i32) %p, ptr elementtype(i32) %p)',
    '  ret void',
    '}',
    'define void @native_alt_unknown(ptr %p) {',
    'entry:',
    '  call void asm sideeffect "addl $$1, $0", "=*m,*m,~{memory}"(ptr elementtype(i32) %p, ptr elementtype(i32) %p)',
    '  ret void',
    '}',
    ''])


# lowerFaultLoad rewrites a `callbr` scalar load guarded by an `__ex_table`
# fixup into sequential calls to the stock nofault readers at fixed kernel helper
# addresses (112/113) plus the fault edge.  The helpers are called
# through absolute low addresses, and page 0 is unmappable on the host, so this
# fixture is checked by lowered shape rather than executed.  The last case has
# the wrong fixup constant, which `faultLoadWidth` must reject.
FAULT_WIDTHS = [("b", 8, 1, "=q", "3"), ("w", 16, 2, "=r", "3"),
                ("l", 32, 4, "=r", "3"), ("q", 64, 8, "=r", "3"),
                ("l_bad", 32, 4, "=r", "4")]


def fault_module():
    defs = []
    for suffix, bits, length, out, fixup in FAULT_WIDTHS:
        asm = (f"1: mov{suffix[0]} $1,$0\\0A.pushsection __ex_table\\0A"
               f".long (1b) - .\\0A.long (${{2:l}}) - .\\0A.long {fixup}\\0A"
               f".popsection")
        defs.append(
            f'define i{bits} @lift_fault_{suffix}(ptr %src) {{\n'
            f'entry:\n'
            f'  %v = callbr i{bits} asm sideeffect "{asm}", '
            f'"{out},*m,!i,~{{memory}}"(ptr elementtype(i{bits}) %src) '
            f'to label %ok [label %fault]\n'
            f'ok:\n  ret i{bits} %v\n'
            f'fault:\n  ret i{bits} -1\n'
            f'}}\n')
    return ('source_filename = "sections.c"\n'
            'target triple = "x86_64-unknown-linux-gnu"\n' + "\n".join(defs))

HARNESS = r'''
#include <stdio.h>
extern void lift_lock_dec(int *), native_lock_dec(int *);
extern void lift_annotated_inc(int *), native_annotated_inc(int *);
extern void lift_plain_add(int *), native_plain_add(int *);
extern void lift_alt_present(int *), native_alt_present(int *);
extern void lift_alt_absent(int *), native_alt_absent(int *);
extern void lift_alt_not(int *), native_alt_not(int *);
extern void lift_alt_unknown(int *), native_alt_unknown(int *);
static unsigned long long seed = 0x9e3779b97f4a7c15ULL;
static unsigned long long random_word(void) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed;
}
static int check(const char *name, void (*lifted)(int *), void (*native)(int *)) {
  int in = (int)random_word(), a = in, b = in;
  lifted(&a); native(&b);
  if (a != b) {
    fprintf(stderr, "%s mismatch: in=0x%08x lift=0x%08x native=0x%08x\n",
            name, (unsigned)in, (unsigned)a, (unsigned)b);
    return 1;
  }
  return 0;
}
int main(void) {
  for (unsigned i = 0; i < 100000; ++i) {
    if (check("lock_dec", lift_lock_dec, native_lock_dec)) return 1;
    if (check("annotated_inc", lift_annotated_inc, native_annotated_inc)) return 1;
    if (check("plain_add", lift_plain_add, native_plain_add)) return 1;
    if (check("alt_present", lift_alt_present, native_alt_present)) return 1;
    if (check("alt_absent", lift_alt_absent, native_alt_absent)) return 1;
    if (check("alt_not", lift_alt_not, native_alt_not)) return 1;
    if (check("alt_unknown", lift_alt_unknown, native_alt_unknown)) return 1;
  }
   puts("3 section-convention templates + 4 alternative selections "
        "x 100000 inputs: match");
  puts("4 exception-table fault loads lowered to the nofault "
       "helper pair + fault edge: shape match");
}
'''


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    with tempfile.TemporaryDirectory(prefix="sections-") as folder:
        folder = Path(folder)
        plugin = folder / "sections.so"
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes"],
            text=True).split()
        run("clang++", "-fPIC", "-shared", SOURCE, "-o", plugin,
            *flags, "-Wl,-z,defs")
        (folder / "fixture.ll").write_text(FIXTURE)
        # Native side: the identical template with the function renamed and no
        # pass applied, so any divergence is the pass dropping semantics.
        (folder / "native.ll").write_text(FIXTURE.replace("@lift_", "@native_"))
        (folder / "alt.ll").write_text(ALT_FIXTURE)
        (folder / "alt-native.ll").write_text(ALT_NATIVE)
        features = folder / "features.txt"
        features.write_text("200 1\n201 0\n202 0\n")
        env = {**os.environ, "U_SECTION_FEATURES": str(features)}
        lifted = subprocess.check_output([
            "opt", "-load-pass-plugin=" + str(plugin),
            "-passes=u-section-conventions,verify", "-S", str(folder / "fixture.ll"),
            "-o", "-"], text=True)
        (folder / "lifted.ll").write_text(lifted)
        # The pass must strip metadata but keep the executable text.
        assert 'call void asm sideeffect "671: \\0A\\09lock decl $0"' in lifted
        assert 'call void asm sideeffect "911: \\09incl $0"' in lifted
        assert "!u.original.asm" in lifted
        assert lifted.count(".smp_locks") == 1  # saved original metadata only
        assert lifted.count(".discard.annotate_insn") == 1
        alt_lifted = subprocess.check_output([
            "opt", "-load-pass-plugin=" + str(plugin),
            "-passes=u-section-conventions,verify", "-S", str(folder / "alt.ll"),
            "-o", "-"], text=True, env=env)
        (folder / "alt-lifted.ll").write_text(alt_lifted)
        # Selection must pick the variant the feature vector names.
        chunks = {}
        for part in alt_lifted.split("define void @"):
            name = part.split("(")[0].strip()
            if name:
                chunks[name] = part
        assert 'asm sideeffect "subl $$1, $0"' in chunks["lift_alt_present"]
        assert 'asm sideeffect "addl $$1, $0"' in chunks["lift_alt_absent"]
        assert 'asm sideeffect "subl $$1, $0"' in chunks["lift_alt_not"]
        assert 'asm sideeffect "# ALT: oldinstr' in chunks["lift_alt_unknown"]
        (folder / "fault.ll").write_text(fault_module())
        fault = subprocess.run([
            "opt", "-load-pass-plugin=" + str(plugin),
            "-passes=u-section-conventions,verify", "-S",
            str(folder / "fault.ll"), "-o", "-"], text=True, check=True,
            capture_output=True, env={**os.environ, "U_SECTION_EARLY": "1"})
        (folder / "fault-selected.ll").write_text(fault.stdout)
        # Every matching width must lower, and the wrong-fixup control must not.
        assert "U_SECTION_EX_LOWERED=4" in fault.stderr
        parts = {}
        for part in fault.stdout.split("define ")[1:]:
            parts[part.split("(")[0].split()[-1]] = part
        for suffix, bits, length, out, fixup in FAULT_WIDTHS:
            chunk = parts[f"@lift_fault_{suffix}"]
            if fixup != "3":
                assert "callbr" in chunk and "inttoptr (i64 112" not in chunk
                continue
            assert "callbr" not in chunk
            assert "inttoptr (i64 112 to ptr)" in chunk
            assert "inttoptr (i64 113 to ptr)" in chunk
            assert f"i32 {length}, ptr %src)" in chunk
            assert "label %u.read.done, label %u.kernel.read" in chunk
            assert "label %ok, label %fault" in chunk
            assert f"phi i{bits}" in chunk
            assert "phi i1" in chunk
        # Substitute host functions for the two BPF helper addresses and
        # exercise success, fallback success, and the original fault edge.
        run("llvm-extract", "--func=lift_fault_b", "-S",
            folder / "fault-selected.ll", "-o", folder / "fault-byte.ll")
        host_ir = (folder / "fault-byte.ll").read_text()
        host_ir = host_ir.replace("inttoptr (i64 112 to ptr)", "@mock_user")
        host_ir = host_ir.replace("inttoptr (i64 113 to ptr)", "@mock_kernel")
        host_ir += "\ndeclare i64 @mock_user(ptr, i32, ptr)\n"
        host_ir += "declare i64 @mock_kernel(ptr, i32, ptr)\n"
        (folder / "fault-host.ll").write_text(host_ir)
        (folder / "fault-host.c").write_text('''
extern unsigned char lift_fault_b(void *);
static int mode, user_calls, kernel_calls;
long mock_user(void *out, int size, void *source) {
  ++user_calls;
  if (mode) return -1;
  *(unsigned char *)out = 0x12;
  return 0;
}
long mock_kernel(void *out, int size, void *source) {
  ++kernel_calls;
  if (mode != 1) return -1;
  *(unsigned char *)out = 0x34;
  return 0;
}
int main(void) {
  if (lift_fault_b(0) != 0x12 || user_calls != 1 || kernel_calls != 0)
    return 1;
  mode = 1; user_calls = kernel_calls = 0;
  if (lift_fault_b(0) != 0x34 || user_calls != 1 || kernel_calls != 1)
    return 2;
  mode = 2; user_calls = kernel_calls = 0;
  if (lift_fault_b(0) != 255 || user_calls != 1 || kernel_calls != 1)
    return 3;
  return 0;
}
''')
        run("clang", "-Wno-override-module", folder / "fault-host.ll", folder / "fault-host.c",
            "-o", folder / "fault-host")
        run(folder / "fault-host")
        print("fault load helper fallback and fixup native execution: match")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            folder / "native.ll", "-o", folder / "native.o")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            folder / "lifted.ll", "-o", folder / "lifted.o")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            folder / "alt-native.ll", "-o", folder / "alt-native.o")
        run("llc", "-mtriple=x86_64-pc-linux-gnu", "-filetype=obj",
            folder / "alt-lifted.ll", "-o", folder / "alt-lifted.o")
        (folder / "harness.c").write_text(HARNESS)
        run("clang", "-O2", folder / "harness.c", folder / "native.o",
            folder / "lifted.o", folder / "alt-native.o", folder / "alt-lifted.o",
            "-o", folder / "compare")
        run(folder / "compare")


if __name__ == "__main__":
    main()
